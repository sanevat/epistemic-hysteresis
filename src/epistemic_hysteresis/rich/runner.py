"""F2-HO-R runner: plan, preflight, dry run, and (only with explicit approval) real
execution. Each probe is one stateless model invocation over the asked agent's
fixed local state, so probes cannot modify the conversation.

Config (JSON):
    name, model {LLMConfig fields}, mock_policy (baseline name, mock only),
    conversations [{item, layout, source, para, replicate}], probe_set
    (standard | extended), max_calls (per-run attempt cap), cost_limit_usd,
    expected_model / expected_cli_version (drift guards), authorization_id +
    authorized_max_attempts (GLOBAL cap shared by every run of one
    authorization, enforced through a persistent ledger).

Items are resolved by ``heldout.resolve_item``: frozen pilot items by SELECTED
name, held-out items by candidate id.

Outputs (never appended across runs): <prefix>_sessions.jsonl (one row per
conversation: answers, oracle targets, veridical targets, every baseline's
answers, certifiability), <prefix>_raw.jsonl (one row per invocation: full
prompt, full output, raw CLI payload, attempts, latency, tokens, timestamp),
<prefix>_manifest.json, <prefix>_analysis.json.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path as FsPath
from typing import Callable, Dict, List, Optional

from pydantic import BaseModel, Field

from ..agents.headless import BudgetExceeded, QuotaExhausted
from ..agents.llm import LLMConfig, RunRecord
from ..agents.prompting import parse_answer
from .baselines import all_answers
from .heldout import resolve_item
from .model import PROBE_SETS
from .protocol import DOMAINS, build_system
from .render import render_prompt
from .selection import certifiable

# Observed: Stage A 5.8-8.0 s per headless call; the 160-call pilot median 6.5 s.
LATENCY_S = {"low": 5.8, "mean": 6.5, "high": 8.0}
LEDGER = "results/f2r_invocation_ledger.jsonl"


class Conversation(BaseModel):
    item: str
    layout: str = "a"
    source: str = "A"
    para: str = "t0"
    replicate: int = 0
    arm: Optional[str] = None            # experimental arm label (e.g. H1/H2: A/B/C/D)
    probes: Optional[List[str]] = None   # subset of the probe set (stateless probes)
    method: Optional[str] = None         # prompting method (rich/h6_methods.METHODS); None = frozen prompt

    def select(self, all_probes):
        return [p for p in all_probes if self.probes is None or p.key in self.probes]

    @property
    def conv_id(self) -> str:
        base = f"{self.item}__{self.layout}__src{self.source}__{self.para}__r{self.replicate}"
        return base if self.method is None else f"{base}__m{self.method}"

    def render(self, item, local, probe) -> str:
        if self.method is None:
            return render_prompt(item, local, probe)
        if self.method == "PAER11":              # H8: PAER v1.1 (rich/paer_v11.py); v1.0 stays frozen
            from .paer_v11 import render_method as v11
            return v11(self.method, item, local, probe)
        from .h6_methods import render_method   # delegates to the frozen rich/paer.py for H5 methods
        return render_method(self.method, item, local, probe)


class RichConfig(BaseModel):
    name: str
    model: LLMConfig = Field(default_factory=LLMConfig)
    mock_policy: str = "epistemic_oracle"
    conversations: List[Conversation]
    probe_set: str = "standard"
    max_calls: Optional[int] = None
    cost_limit_usd: float = 0.0
    expected_model: Optional[str] = None          # e.g. claude-sonnet-5-5 (canonicalModel)
    expected_cli_version: Optional[str] = None    # e.g. 2.1.317
    authorization_id: Optional[str] = None
    authorized_max_attempts: Optional[int] = None
    ledger_path: str = LEDGER

    def is_mock(self) -> bool:
        return self.model.provider in ("mock", "echo")

    def probes(self):
        return PROBE_SETS[self.probe_set]()


def plan(cfg: RichConfig) -> dict:
    n_probes = len(cfg.probes())
    calls = sum(len(c.select(cfg.probes())) for c in cfg.conversations)
    worst = calls * cfg.model.max_retries
    caps = [c for c in (cfg.max_calls, cfg.authorized_max_attempts) if c]
    cap = min(caps) if caps else None
    return {
        "name": cfg.name, "conversations": len(cfg.conversations), "probe_set": cfg.probe_set,
        "probes_per_conversation": n_probes, "planned_invocations": calls,
        "max_attempts_per_probe": cfg.model.max_retries,
        "worst_case_attempts_uncapped": worst, "hard_cap_attempts": cap,
        "authorization_id": cfg.authorization_id,
        "maximum_real_invocations": min(worst, cap) if cap else worst,
        "duration_s_expected": {k: round(calls * v) for k, v in LATENCY_S.items()},
        "duration_s_upper_bound": (cap or worst) * float(cfg.model.extra.get("timeout_s", 120)),
        "replicate_label": "unseeded (claude headless exposes no seed/temperature)",
        "order": [c.conv_id for c in cfg.conversations],
    }


# --------------------------------------------------------------------------- #
# Global attempt ledger (one hard cap per authorization, across runs)
# --------------------------------------------------------------------------- #
def _ledger_entries(path: str, authorization_id: str) -> List[dict]:
    p = FsPath(path)
    if not p.exists():
        return []
    return [e for e in (json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip())
            if e.get("authorization_id") == authorization_id]


def ledger_used(path: str, authorization_id: str, max_retries: int = 2) -> int:
    """Attempts charged to an authorization, crash-safe.

    Every run writes a ``start`` entry BEFORE its first call and a ``finish``
    entry (with the exact attempt count) at the end. A run with a start but no
    finish (process killed) is charged from its raw log -- the sum of
    ``attempts`` over logged invocations -- PLUS ``max_retries`` for a call that
    may have been in flight when the process died. Over-counting is the safe
    direction: a restart can never exceed the authorized ceiling."""
    entries = _ledger_entries(path, authorization_id)
    finished = {e["prefix"]: e["attempts_charged"] for e in entries if e.get("event") == "finish"}
    used = sum(finished.values())
    for e in entries:
        if e.get("event") == "start" and e["prefix"] not in finished:
            raw = FsPath(f"{e['prefix']}_raw.jsonl")
            logged = 0
            if raw.exists():
                logged = sum(int(json.loads(l).get("attempts", 1) or 1)
                             for l in raw.read_text(encoding="utf-8").splitlines() if l.strip())
            used += logged + max_retries
    return used


def ledger_conversations(path: str, authorization_id: str) -> Dict[str, bool]:
    """conv_id -> complete? for every conversation any earlier run of this
    authorization LOGGED (complete or partial), read from its session and raw
    files. Used to refuse duplicate execution after a restart."""
    out: Dict[str, bool] = {}
    for e in _ledger_entries(path, authorization_id):
        if e.get("event") != "start":
            continue
        ses = FsPath(f"{e['prefix']}_sessions.jsonl")
        raw = FsPath(f"{e['prefix']}_raw.jsonl")
        if raw.exists():
            for l in raw.read_text(encoding="utf-8").splitlines():
                if l.strip():
                    out.setdefault(json.loads(l)["conversation"], False)
        if ses.exists():
            for l in ses.read_text(encoding="utf-8").splitlines():
                if l.strip():
                    s = json.loads(l)
                    out[s["conversation"]] = bool(s.get("complete"))
    return out


def _ledger_append(path: str, entry: dict) -> None:
    FsPath(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")


def _mock_record(item, probe, conv, policy, sys, i, prompt) -> RunRecord:
    ans = all_answers(item, probe, sys, i)[policy]
    return RunRecord(scenario_id=conv.conv_id, agent=probe.agent, provider="mock", model=policy,
                     temperature=0.0, seed=None, prompt=prompt, output=f"ANSWER: {ans}")


def run(cfg: RichConfig, prefix: str, approve_spend: bool = False,
        adapter_factory: Optional[Callable[[LLMConfig], object]] = None,
        cli_version_probe: Optional[Callable[[], Optional[str]]] = None) -> dict:
    if not cfg.is_mock():
        if cfg.cost_limit_usd <= 0:
            raise RuntimeError("real provider but cost_limit_usd <= 0; set a budget.")
        if not approve_spend:
            raise RuntimeError("real provider; refusing to spend without explicit approval (--execute).")
    paths = {k: f"{prefix}_{k}" for k in ("sessions.jsonl", "raw.jsonl")}
    for p in paths.values():
        if FsPath(p).exists():
            raise RuntimeError(f"output {p} exists; never mix runs (choose another prefix).")
    adapter = None
    cli_version = None
    cap = cfg.max_calls
    if not cfg.is_mock():
        from ..agents.headless import GLOBAL_BUDGET
        from ..agents.llm import make_adapter
        from ..eval.manifest import _claude_cli_version
        if cli_version_probe is None and cfg.model.provider == "codex_headless":
            from ..agents.codex_headless import codex_cli_version as cli_version_probe
        cli_version = (cli_version_probe or _claude_cli_version)()
        if cfg.expected_cli_version and (not cli_version or cfg.expected_cli_version not in cli_version):
            raise RuntimeError(f"CLI version drift: expected {cfg.expected_cli_version}, found "
                               f"{cli_version}. Refusing to run (comparability).")
        if cfg.authorization_id and cfg.authorized_max_attempts:
            done = ledger_conversations(cfg.ledger_path, cfg.authorization_id)
            dup = [c.conv_id for c in cfg.conversations if c.conv_id in done]
            if dup:
                raise RuntimeError(f"refusing to re-execute conversations already logged under "
                                   f"{cfg.authorization_id} (complete or partial): {dup}. "
                                   "Use --slice to run only the remaining ones.")
            remaining = cfg.authorized_max_attempts - ledger_used(cfg.ledger_path, cfg.authorization_id,
                                                                  cfg.model.max_retries)
            if remaining <= 0:
                raise RuntimeError(f"authorization {cfg.authorization_id} exhausted "
                                   f"({cfg.authorized_max_attempts} attempts used).")
            cap = remaining if cap is None else min(cap, remaining)
        GLOBAL_BUDGET.reset(cap)
        if cfg.authorization_id:
            _ledger_append(cfg.ledger_path, {"event": "start", "authorization_id": cfg.authorization_id,
                                             "config": cfg.name, "prefix": prefix, "cap": cap,
                                             "conversations": [c.conv_id for c in cfg.conversations],
                                             "started": time.time(), "cli_version": cli_version})
        adapter = (adapter_factory or make_adapter)(cfg.model)
    for p in paths.values():
        FsPath(p).parent.mkdir(parents=True, exist_ok=True)
    probes = cfg.probes()
    calls = attempts = 0
    cost = 0.0
    stopped = ""
    t0 = time.time()
    try:
        for conv in cfg.conversations:
            if cost >= cfg.cost_limit_usd > 0:
                stopped = f"cost_limit_usd {cfg.cost_limit_usd} reached"
                break
            item = resolve_item(conv.item, conv.layout, conv.source, conv.para)
            sys, i = build_system(item)
            rows = []
            selected = conv.select(probes)
            for p in selected:
                local = sys.runs[i].local(p.agent)
                prompt = conv.render(item, local, p)
                try:
                    rec = (_mock_record(item, p, conv, cfg.mock_policy, sys, i, prompt) if adapter is None
                           else adapter.complete(prompt, scenario_id=conv.conv_id, agent=p.agent))
                except BudgetExceeded as exc:   # hard attempt cap: stop cleanly, keep logs
                    stopped = f"attempt cap reached: {exc}"
                    break
                except QuotaExhausted as exc:   # usage limit: stop; resume this conversation after reset
                    stopped = f"usage limit: {exc}"
                    break
                calls += 1
                attempts += int(getattr(rec, "attempts", 1) or 1)
                cost += float(rec.cost_usd or 0.0)
                value, status = ("UNKNOWN", "error") if rec.error else parse_answer(rec.output, DOMAINS[item.para])
                with open(paths["raw.jsonl"], "a", encoding="utf-8") as fh:
                    # runner fields LAST so the adapter record cannot overwrite them
                    fh.write(json.dumps({**rec.to_json_dict(), "adapter_parse_status": rec.parse_status,
                                         "conversation": conv.conv_id, "probe": p.key,
                                         "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                                         "cli_version": cli_version,
                                         "parsed": str(value), "parse_status": status},
                                        ensure_ascii=False) + "\n")
                ans = all_answers(item, p, sys, i)
                rows.append({"probe": p.key, "agent": p.agent, "kind": p.kind, "depth": p.depth,
                             "answer": str(value), "parse_status": status,
                             "target": ans["epistemic_oracle"],
                             "veridical": sys.value(i, p.ops[1:]), "baselines": ans,
                             "certifiable": certifiable(item, sys, i, p) if p.depth >= 2 else None})
                if (adapter is not None and cfg.expected_model and rec.model_version
                        and rec.model_version != cfg.expected_model):
                    stopped = f"model drift: expected {cfg.expected_model}, got {rec.model_version}"
                    break
            if stopped.startswith("usage limit") and not rows:
                break                           # nothing was answered: leave it unlogged (re-runnable)
            with open(paths["sessions.jsonl"], "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"conversation": conv.conv_id, **conv.model_dump(),
                                     "item_id": item.item_id, "probe_set": cfg.probe_set,
                                     "wrong": item_wrong(item), "truth": sys.runs[i].fact(sys.var),
                                     "distractor": item_distractor(item), "probes": rows,
                                     "complete": len(rows) == len(selected)},
                                    ensure_ascii=False) + "\n")
            if stopped:
                break
    finally:
        budget_used = None
        if adapter is not None:
            from ..agents.headless import GLOBAL_BUDGET
            budget_used = GLOBAL_BUDGET.used
            if cfg.authorization_id:
                _ledger_append(cfg.ledger_path, {
                    "event": "finish",
                    "authorization_id": cfg.authorization_id, "config": cfg.name, "prefix": prefix,
                    "attempts_charged": budget_used, "invocations": calls,
                    "started": t0, "finished": time.time(), "cli_version": cli_version,
                    "stopped": stopped})
    return {"invocations": calls, "subprocess_attempts": attempts, "budget_charged": budget_used,
            "cost_usd": cost, "cli_version": cli_version,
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
    from .validation import accessibility, certificate, semantic_checks, verify_certificate

    out = {"conversations": [], "n_prompts": 0, "all_ok": True}
    probes = cfg.probes()
    cache = {}
    for conv in cfg.conversations:
        item = resolve_item(conv.item, conv.layout, conv.source, conv.para)
        sys, i = build_system(item)
        key = (conv.item, conv.layout, conv.source, conv.para)
        if key not in cache:
            acc = accessibility(item)
            cache[key] = (all(semantic_checks(item).values()), acc,
                          {p.key: (certificate(item, p) if p.depth >= 2 else None) for p in probes})
        sem, acc, certs = cache[key]
        rows = []
        for p in conv.select(probes):
            me = p.agent
            other = "B" if me == "A" else "A"
            local = sys.runs[i].local(me)
            prompt = conv.render(item, local, p)
            mine = {o.text for o in local}
            leaked = [o.text for o in sys.runs[i].local(other)
                      if o.text not in mine and o.text in prompt]
            cert = certs[p.key]
            cert_ok = (cert is None or cert["status"] == "NONE" or verify_certificate(item, cert))
            rows.append({"probe": p.key, "target": sys.value(i, p.ops),
                         "veridical": sys.value(i, p.ops[1:]),
                         "certificate": None if cert is None else cert["status"],
                         "certificate_verified": cert_ok, "isolation_leaks": leaked,
                         "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest()})
            out["n_prompts"] += 1
            out["all_ok"] &= cert_ok and not leaked
        ok = sem and acc["target_constant_on_cells"] and acc["rendering_injective"]
        out["all_ok"] &= ok
        out["conversations"].append({"conversation": conv.conv_id, "item": conv.item,
                                     "semantics": sem, "accessibility": acc, "probes": rows})
    return out
