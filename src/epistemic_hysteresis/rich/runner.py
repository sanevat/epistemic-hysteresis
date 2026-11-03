"""F2-HO-R pilot runner: plan, dry run, and (only with explicit approval) real
execution. Each probe is one stateless model invocation over the asked agent's
fixed local state, so probes cannot modify the conversation.

Config (JSON):
    name, model {LLMConfig fields}, mock_policy (baseline name, mock only),
    conversations [{item, layout, source, para, replicate}], max_calls,
    cost_limit_usd

Outputs (never appended across runs): <prefix>_sessions.jsonl (one row per
conversation: answers, oracle targets, every baseline's answers, certifiability),
<prefix>_raw.jsonl (one row per invocation: full prompt, full output, raw CLI
payload, attempts, latency, tokens), <prefix>_manifest.json, <prefix>_analysis.json.
"""

from __future__ import annotations

import json
import time
from pathlib import Path as FsPath
from typing import Callable, Dict, List, Optional

from pydantic import BaseModel, Field

from ..agents.headless import BudgetExceeded
from ..agents.llm import LLMConfig, RunRecord
from ..agents.prompting import parse_answer
from .baselines import all_answers
from .items import selected_item
from .model import standard_probes
from .protocol import DOMAINS, build_system
from .render import render_prompt
from .selection import certifiable

# Stage A observed 5.8-8.0 s per headless call (mean 6.5 s). Planning factors only.
LATENCY_S = {"low": 5.8, "mean": 6.5, "high": 8.0}


class Conversation(BaseModel):
    item: str
    layout: str = "a"
    source: str = "A"
    para: str = "t0"
    replicate: int = 0

    @property
    def conv_id(self) -> str:
        return f"{self.item}__{self.layout}__src{self.source}__{self.para}__r{self.replicate}"


class RichConfig(BaseModel):
    name: str
    model: LLMConfig = Field(default_factory=LLMConfig)
    mock_policy: str = "epistemic_oracle"
    conversations: List[Conversation]
    max_calls: Optional[int] = None
    cost_limit_usd: float = 0.0

    def is_mock(self) -> bool:
        return self.model.provider in ("mock", "echo")


def plan(cfg: RichConfig) -> dict:
    n_probes = len(standard_probes())
    calls = len(cfg.conversations) * n_probes
    worst = calls * cfg.model.max_retries
    cap = cfg.max_calls
    return {
        "name": cfg.name, "conversations": len(cfg.conversations), "probes_per_conversation": n_probes,
        "planned_invocations": calls, "max_attempts_per_probe": cfg.model.max_retries,
        "worst_case_attempts_uncapped": worst, "hard_cap_attempts": cap,
        "maximum_real_invocations": min(worst, cap) if cap else worst,
        "duration_s_expected": {k: round(calls * v) for k, v in LATENCY_S.items()},
        "duration_s_upper_bound": (cap or worst) * float(cfg.model.extra.get("timeout_s", 120)),
        "replicate_label": "unseeded (claude headless exposes no seed/temperature)",
        "order": [c.conv_id for c in cfg.conversations],
    }


def _mock_record(item, probe, conv, policy, sys, i, prompt) -> RunRecord:
    ans = all_answers(item, probe, sys, i)[policy]
    return RunRecord(scenario_id=conv.conv_id, agent=probe.agent, provider="mock", model=policy,
                     temperature=0.0, seed=None, prompt=prompt, output=f"ANSWER: {ans}")


def run(cfg: RichConfig, prefix: str, approve_spend: bool = False,
        adapter_factory: Optional[Callable[[LLMConfig], object]] = None) -> dict:
    if not cfg.is_mock():
        if cfg.cost_limit_usd <= 0:
            raise RuntimeError("real provider but cost_limit_usd <= 0; set a budget.")
        if not approve_spend:
            raise RuntimeError("real provider; refusing to spend without explicit approval (--execute).")
    paths = {k: f"{prefix}_{k}" for k in ("sessions.jsonl", "raw.jsonl")}
    for p in paths.values():
        if FsPath(p).exists():
            raise RuntimeError(f"output {p} exists; never mix runs (choose another prefix).")
        FsPath(p).parent.mkdir(parents=True, exist_ok=True)
    adapter = None
    if not cfg.is_mock():
        from ..agents.headless import GLOBAL_BUDGET
        from ..agents.llm import make_adapter
        GLOBAL_BUDGET.reset(cfg.max_calls)
        adapter = (adapter_factory or make_adapter)(cfg.model)
    probes = standard_probes()
    calls = attempts = 0
    cost = 0.0
    stopped = ""
    t0 = time.time()
    for conv in cfg.conversations:
        if cost >= cfg.cost_limit_usd > 0:
            stopped = f"cost_limit_usd {cfg.cost_limit_usd} reached"
            break
        item = selected_item(conv.item, conv.layout, conv.source, conv.para)
        sys, i = build_system(item)
        rows = []
        for p in probes:
            local = sys.runs[i].local(p.agent)
            prompt = render_prompt(item, local, p)
            try:
                rec = (_mock_record(item, p, conv, cfg.mock_policy, sys, i, prompt) if adapter is None
                       else adapter.complete(prompt, scenario_id=conv.conv_id, agent=p.agent))
            except BudgetExceeded as exc:   # hard attempt cap: stop cleanly, keep logs
                stopped = f"attempt cap reached: {exc}"
                break
            calls += 1
            attempts += int(getattr(rec, "attempts", 1) or 1)
            cost += float(rec.cost_usd or 0.0)
            value, status = ("UNKNOWN", "error") if rec.error else parse_answer(rec.output, DOMAINS[item.para])
            with open(paths["raw.jsonl"], "a", encoding="utf-8") as fh:
                # runner fields LAST so the adapter record cannot overwrite them
                # (before the 160-call pilot, the adapter's default parse_status
                # "value" overwrote the runner's; `parsed` and sessions were correct)
                fh.write(json.dumps({**rec.to_json_dict(), "adapter_parse_status": rec.parse_status,
                                     "conversation": conv.conv_id, "probe": p.key,
                                     "parsed": str(value), "parse_status": status},
                                    ensure_ascii=False) + "\n")
            ans = all_answers(item, p, sys, i)
            rows.append({"probe": p.key, "agent": p.agent, "kind": p.kind, "depth": p.depth,
                         "answer": str(value), "parse_status": status,
                         "target": ans["epistemic_oracle"], "baselines": ans,
                         "certifiable": certifiable(item, sys, i, p) if p.depth >= 2 else None})
        with open(paths["sessions.jsonl"], "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"conversation": conv.conv_id, **conv.model_dump(),
                                 "item_id": item.item_id, "wrong": item_wrong(item),
                                 "truth": sys.runs[i].fact(sys.var),
                                 "distractor": item_distractor(item), "probes": rows,
                                 "complete": len(rows) == len(probes)},
                                ensure_ascii=False) + "\n")
        if stopped:
            break
    budget_used = None
    if adapter is not None:
        from ..agents.headless import GLOBAL_BUDGET
        budget_used = GLOBAL_BUDGET.used
    return {"invocations": calls, "subprocess_attempts": attempts, "budget_charged": budget_used,
            "cost_usd": cost,
            "elapsed_s": round(time.time() - t0, 1), "stopped": stopped, **paths}


def item_wrong(item):
    from .protocol import WRONG
    return WRONG[item.para]


def item_distractor(item):
    from .protocol import TRUTH, WRONG
    return next(v for v in DOMAINS[item.para] if v not in (TRUTH[item.para], WRONG[item.para]))


def load(path: str) -> RichConfig:
    return RichConfig.model_validate_json(FsPath(path).read_text(encoding="utf-8"))


def preflight(cfg: RichConfig) -> dict:
    """Offline pre-execution checks for every planned invocation: oracle target,
    certificate status (re-verified), information isolation of the exact prompt,
    and a SHA-256 per prompt so executed prompts can be checked against it."""
    import hashlib

    from .validation import accessibility, certificate, semantic_checks, verify_certificate

    out = {"conversations": [], "n_prompts": 0, "all_ok": True}
    probes = standard_probes()
    for conv in cfg.conversations:
        item = selected_item(conv.item, conv.layout, conv.source, conv.para)
        sys, i = build_system(item)
        sem = all(semantic_checks(item).values())
        acc = accessibility(item)
        rows = []
        for p in probes:
            me = p.agent
            other = "B" if me == "A" else "A"
            local = sys.runs[i].local(me)
            prompt = render_prompt(item, local, p)
            # isolation: no observation of the OTHER agent's local state that is not
            # also in mine may appear, and private-event phrasings of the other's
            # perspective ("You read the display", the other's verification) must not
            mine = {o.text for o in local}
            leaked = [o.text for o in sys.runs[i].local(other)
                      if o.text not in mine and o.text in prompt]
            cert = certificate(item, p) if p.depth >= 2 else None
            cert_ok = (cert is None or cert["status"] == "NONE" or verify_certificate(item, cert))
            rows.append({"probe": p.key, "target": sys.value(i, p.ops),
                         "certificate": None if cert is None else cert["status"],
                         "certificate_verified": cert_ok, "isolation_leaks": leaked,
                         "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest()})
            out["n_prompts"] += 1
            out["all_ok"] &= cert_ok and not leaked
        ok = sem and acc["target_constant_on_cells"] and acc["rendering_injective"]
        out["all_ok"] &= ok
        out["conversations"].append({"conversation": conv.conv_id, "semantics": sem,
                                     "accessibility": acc, "probes": rows})
    return out
