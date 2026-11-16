"""Freeze the H6 design: families, schedules, model slots, manifest, budget.

No model is called. Model identifiers and prices are NOT invented here: a slot
without a pinned identifier and price cannot be turned into a run config.
"""

from __future__ import annotations

import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Sequence

from . import h6_design as D
from . import live as L
from . import runner
from .baselines import all_answers
from .h6_methods import HINT
from .model import extended_probes
from .paer import PAER_VERSION
from .protocol import TRUTH, build_system

FAMILIES = D.FAMILIES_FILE
SCHEDULE = "configs/h6_single_schedule.json"
SCHEDULE_FEAS = "configs/h6_single_schedule_feasibility.json"
MODELS = "configs/h6_models.json"
LIVE = "configs/h6_live_design.json"
SYSTEM = ("You are a participant in a controlled epistemic-reasoning study. Use no tools. Reason only from the "
          "information explicitly given; do not assume anything you were not told. Answer the single question, "
          "then end with a line 'ANSWER: <value>' where <value> is an allowed option or UNKNOWN.")
API_MAX_TOKENS = 8192
CAP_FACTOR = 1.10
LIVE_FAMILIES = 12
_P = {p.key: p for p in extended_probes()}

# Model SLOTS. ``model`` / ``expected_model`` / ``price_per_mtok`` of the new
# models are deliberately null: they are pinned by the experimenter at
# authorization time from the provider's own documentation.
SLOTS = {
    "claude": {"role": "anchor", "provider": "claude_headless", "model": "sonnet",
               "expected_model": "claude-sonnet-5-5", "expected_cli_version": "2.1.317",
               "api_key_env": None, "base_url": None, "price_per_mtok": None, "billing": "subscription (Claude Code login)",
               "note": "Same harness and model as H4/H5. Replication anchor on the new families; separates a "
                       "family effect from a model effect."},
    "gpt": {"role": "new", "provider": "openai_http", "model": None, "expected_model": None,
            "api_key_env": "OPENAI_API_KEY", "base_url": "https://api.openai.com/v1", "price_per_mtok": None,
            "billing": "metered API", "note": "Current OpenAI flagship reasoning model; exact id and dated "
                                              "snapshot to be pinned."},
    "gemini": {"role": "new", "provider": "gemini_http", "model": None, "expected_model": None,
               "api_key_env": "GEMINI_API_KEY", "base_url": "https://generativelanguage.googleapis.com/v1beta",
               "price_per_mtok": None, "billing": "metered API",
               "note": "Current Google Gemini Pro-tier model; exact id to be pinned."},
    "open": {"role": "new", "provider": "openai_http", "model": None, "expected_model": None,
             "api_key_env": "OPENROUTER_API_KEY", "base_url": None, "price_per_mtok": None,
             "billing": "metered API (hosted open weights)",
             "note": "One open-weight model served through an OpenAI-compatible host, with the host and the "
                     "weights revision / quantization pinned. Local inference is not feasible on this machine "
                     "(4 GB GPU)."},
}
# ASSUMED list prices (USD per 1M tokens: input, output) for the ESTIMATE only.
# Indicative public figures; not authoritative, not used at run time.
ASSUMED_PRICE = {"gpt": (5.0, 30.0), "gemini": (2.0, 12.0), "open": (0.6, 2.5)}
OUTPUT_TOKENS = {"low": 500, "central": 2000, "high": 6000}   # billed output incl. hidden reasoning
CLAUDE_LIST_EQUIV_PER_CALL = 0.063                             # observed in H5 (subscription; not charged)


def _write(path: str, obj) -> None:
    FsPath(path).parent.mkdir(parents=True, exist_ok=True)
    FsPath(path).write_text(json.dumps(obj, indent=1), encoding="utf-8")


def model_config(slot: str, models: dict, schedule: dict, name: str = "h6_single") -> dict:
    """Run config (RichConfig JSON) for a PINNED slot; refuses unpinned slots."""
    s = models["slots"][slot]
    if not s.get("model") or not s.get("expected_model"):
        raise ValueError(f"slot {slot!r} is not pinned (model / expected_model)")
    n = sum(len(c["probes"]) for c in schedule["conversations"])
    cap = int(n * CAP_FACTOR)
    if s["provider"] == "claude_headless":
        model = {"provider": "claude_headless", "model": s["model"], "requires_key": False, "max_retries": 2,
                 "extra": {"timeout_s": 120, "append_system_prompt": SYSTEM}}
        limit = round(n * 0.2, 0)
    elif s["provider"] == "codex_headless":       # GPT via Codex CLI subscription login (deviation log)
        model = {"provider": "codex_headless", "model": s["model"], "requires_key": False, "max_retries": 2,
                 "extra": {"timeout_s": 300, "append_system_prompt": SYSTEM, **s.get("extra", {})}}
        limit = round(n * 0.2, 0)
    else:
        if not s.get("price_per_mtok") or not s.get("base_url"):
            raise ValueError(f"slot {slot!r} needs a pinned price_per_mtok and base_url")
        model = {"provider": s["provider"], "model": s["model"], "api_key_env": s["api_key_env"],
                 "base_url": s["base_url"], "max_tokens": API_MAX_TOKENS, "max_retries": 2,
                 "extra": {"timeout_s": 300, "append_system_prompt": SYSTEM,
                           "price_per_mtok": list(s["price_per_mtok"]), **s.get("extra", {})}}
        limit = float(s.get("cost_limit_usd") or 0)
        if limit <= 0:
            raise ValueError(f"slot {slot!r} needs an explicit cost_limit_usd")
    return {"name": f"{name}-{slot}", "model": model, "conversations": schedule["conversations"],
            "probe_set": "extended", "max_calls": cap, "cost_limit_usd": limit,
            "expected_model": s["expected_model"], "expected_cli_version": s.get("expected_cli_version"),
            "authorization_id": f"{name.replace('_', '-')}-{slot}", "authorized_max_attempts": cap}


def _shallow_J_M(fams: Sequence[dict]) -> Dict[str, float]:
    """J_M of every shallow baseline on the H6 licM slots (it must not be solvable shallowly)."""
    att = defaultdict(lambda: defaultdict(list))
    for f in fams:
        for role in ("A", "B"):
            key = f["allocation"][role]["licM"][0]
            for c in ("Mp", "Mm"):
                it = D.cell_item(f, "value", c, role)
                s, i = build_system(it)
                for b, a in all_answers(it, _P[key], s, i).items():
                    att[b][c].append(int(a == TRUTH[it.para]))
    return {b: statistics.fmean(v["Mp"]) - statistics.fmean(v["Mm"]) for b, v in sorted(att.items())}


def _earlier_hashes() -> set:
    out = set()
    for p in ("results/h3_h4_manifest.json", "results/h5_manifest.json"):
        if FsPath(p).exists():
            out |= {x["sha256"] for x in json.loads(FsPath(p).read_text(encoding="utf-8"))["prompts"]}
    return out


def prepare(R_M: int = 4, R_o: int = 2, feas_R_M: int = 2, feas_R_o: int = 1, out_dir: str = "results",
            power: Optional[dict] = None) -> dict:
    from ..eval.manifest import _git_commit
    fams = D.generate()
    _write(FAMILIES, {"_README": ("FROZEN H6 families (seed %d): 6 never-used structures (licM only) + the 18 "
                                  "certified structures on new surfaces. Deterministic function of the oracle; "
                                  "no model data consulted." % D.SEED), "seed": D.SEED, "families": fams})
    by = {f["family_id"]: f for f in fams}
    budgets = {}
    for path, rm, ro, tag in ((SCHEDULE, R_M, R_o, "main"), (SCHEDULE_FEAS, feas_R_M, feas_R_o, "feasibility")):
        convs = D.schedule_single(fams, rm, ro)
        b = D.budget_single(convs)
        _write(path, {"_README": (f"FROZEN H6 Part I schedule ({tag}): one randomized order, identical for every "
                                  f"model. R_M={rm}, R_o={ro}. {b['invocations']} invocations per model."),
                      "seed": D.SEED, "R_M": rm, "R_o": ro, "conversations": convs})
        budgets[tag] = {**b, "R_M": rm, "R_o": ro, "hard_cap_attempts_per_model": int(b["invocations"] * CAP_FACTOR)}
    _write(MODELS, {"_README": ("H6 model slots. New-model identifiers, dated snapshots and prices are null until "
                                "pinned at authorization; an unpinned slot cannot be run."),
                    "system_text": SYSTEM, "api_max_output_tokens": API_MAX_TOKENS, "slots": SLOTS})
    # ---- manifest: every unique Part I prompt (preflight: oracle, certificate, isolation) ----
    sched = json.loads(FsPath(SCHEDULE).read_text(encoding="utf-8"))
    seen: Dict[tuple, set] = {}
    for c in sched["conversations"]:
        seen.setdefault((c["item"], c["layout"], c["source"], c["para"], c["method"]), set()).update(c["probes"])
    uniq = [runner.Conversation(item=it, layout=lay, source=src, para=para, method=m, probes=sorted(k))
            for (it, lay, src, para, m), k in sorted(seen.items())]
    cfg = runner.RichConfig(name="h6-preflight", conversations=uniq, probe_set="extended")
    pf = runner.preflight(cfg)
    prompts, lengths, leaks = [], defaultdict(list), 0
    for conv, cv in zip(uniq, pf["conversations"]):
        item = runner.resolve_item(conv.item, conv.layout, conv.source, conv.para)
        s, i = build_system(item)
        for x in cv["probes"]:
            leaks += len(x["isolation_leaks"])
            text = conv.render(item, s.runs[i].local(_P[x["probe"]].agent), _P[x["probe"]])
            lengths[conv.method].append(len(text))
            prompts.append({"conversation": cv["conversation"], "method": conv.method, "probe": x["probe"],
                            "target": x["target"], "certificate": x["certificate"],
                            "certificate_verified": x["certificate_verified"], "sha256": x["prompt_sha256"]})
    earlier = _earlier_hashes()
    reused = sum(x["sha256"] in earlier for x in prompts)
    # ---- Part II: live design ----
    live_ids = D.live_subset(fams, LIVE_FAMILIES)
    live_budget, live_prompts = {}, set()
    for k, slots in ((3, ["claude", "gemini", "gpt"]), (4, ["claude", "gemini", "gpt", "open"])):
        sch = D.schedule_live(fams, live_ids, slots)
        acts = probes = 0
        per_model = Counter()
        for spec in sch:
            pc = L.planned_calls(by, spec)
            acts += pc["actions"]
            probes += pc["probes"]
            it = L.session_item(by, spec)
            s, i = build_system(it)
            for a in ("A", "B"):
                m = spec["model_A"] if a == "A" else spec["model_B"]
                per_model[m] += len(L.decision_points(s.runs[i].local(a))) + len(L.LIVE_METHODS)
                if k == 4:
                    for t, _ in L.decision_points(s.runs[i].local(a)):
                        live_prompts.add(hashlib.sha256(
                            L.action_prompt(it, s.runs[i].local(a)[:t + 1], a).encode("utf-8")).hexdigest())
        total = acts + probes
        live_budget[f"k={k}"] = {"models": slots, "sessions": len(sch), "action_calls_max": acts,
                                 "probe_calls_max": probes, "invocations_max": total,
                                 "hard_cap_attempts": int(total * CAP_FACTOR),
                                 "invocations_max_by_model": dict(sorted(per_model.items()))}
    pilot_ids = D.live_pilot_subset(fams, live_ids)
    pilot = {}
    for k, slots in ((3, ["claude", "gemini", "gpt"]), (4, ["claude", "gemini", "gpt", "open"])):
        sch = D.schedule_live(fams, pilot_ids, slots, homogeneous_only=True)
        n_calls = sum(sum(L.planned_calls(by, spec).values()) for spec in sch)
        pilot[f"k={k}"] = {"sessions": len(sch), "invocations_max": n_calls, "hard_cap_attempts": int(n_calls * CAP_FACTOR),
                           "invocations_max_per_model": n_calls // k}
    live_budget["compliance_pilot"] = pilot
    _write(LIVE, {"_README": ("FROZEN H6 Part II design. Sessions = every ordered model pair x family x live cell "
                              "x source role, in the seeded order of h6_design.schedule_live over the models that "
                              "pass the Part I gates. Counts are maxima (a deviation ends a session early)."),
                  "seed": D.SEED, "families": live_ids, "pilot_families": pilot_ids, "cells": [f"{k}:{c}" for k, c in D.LIVE_CELLS],
                  "probe_methods": list(L.LIVE_METHODS), "act_system_text": L.ACT_SYSTEM, "budget": live_budget})
    # ---- cost estimate ----
    n = budgets["main"]["invocations"]
    mean_in = statistics.fmean(x for v in lengths.values() for x in v) / 4 + len(SYSTEM) / 4
    est = {"basis": {"mean_input_tokens_est": round(mean_in), "output_tokens_scenarios": OUTPUT_TOKENS,
                     "assumed_price_per_mtok": ASSUMED_PRICE,
                     "note": "chars/4 token estimate; ASSUMED indicative list prices; pin real prices before running"}}
    for tag, calls in (("part1_main_per_model", n), ("part1_feasibility_per_model", budgets["feasibility"]["invocations"])):
        est[tag] = {m: {sc: round(calls * (mean_in * p[0] + o * p[1]) / 1e6, 2) for sc, o in OUTPUT_TOKENS.items()}
                    for m, p in ASSUMED_PRICE.items()}
        est[tag]["claude"] = {"metered_usd": 0.0, "list_equivalent_usd": round(calls * CLAUDE_LIST_EQUIV_PER_CALL, 2)}
    for kk, b in live_budget.items():
        if kk == "compliance_pilot":
            continue
        est[f"part2_{kk}"] = {
            **{m: {sc: round(b["invocations_max_by_model"].get(m, 0) * (mean_in * p[0] + o * p[1]) / 1e6, 2)
                   for sc, o in OUTPUT_TOKENS.items()} for m, p in ASSUMED_PRICE.items()
               if m in b["invocations_max_by_model"]},
            "claude": {"metered_usd": 0.0, "list_equivalent_usd": round(
                b["invocations_max_by_model"]["claude"] * CLAUDE_LIST_EQUIV_PER_CALL, 2)}}
    files = (FAMILIES, SCHEDULE, SCHEDULE_FEAS, MODELS, LIVE)
    man = {"git_commit_at_preparation": _git_commit(), "paer_version": PAER_VERSION,
           "paer_source_sha256": hashlib.sha256(FsPath(__file__).with_name("paer.py").read_bytes()
                                                .replace(b"\r\n", b"\n")).hexdigest(),
           "baseline_E_text_sha256": hashlib.sha256(HINT.encode("utf-8")).hexdigest(),
           "seed": D.SEED, "families": {"n": len(fams), "blocks": dict(Counter(f["block"] for f in fams)),
                                        "surfaces": {f"{p}|{l}": c for (p, l), c in sorted(Counter(
                                            (f["paraphrase"], f["layout"]) for f in fams).items())},
                                        "reports": dict(Counter(f["reports"] for f in fams))},
           "config_sha256": {p: hashlib.sha256(FsPath(p).read_bytes()).hexdigest() for p in files},
           "part1_budgets": budgets, "part2_budgets": live_budget, "cost_estimate_usd": est,
           "unique_prompts": len(prompts), "preflight_all_ok": pf["all_ok"], "isolation_leaks": leaks,
           "certificates": dict(Counter(x["certificate"] for x in prompts)),
           "certificates_verified": all(x["certificate_verified"] for x in prompts),
           "prompts_identical_to_h4_h5": reused,
           "targets": dict(Counter(f"{':'.join(x['conversation'].split('__')[1:3])}={x['target'] if x['target'] == 'UNKNOWN' else 'TRUE'}"
                                   for x in prompts if x["method"] == "S0")),
           "prompt_length_chars_by_method": {m: round(statistics.fmean(v)) for m, v in sorted(lengths.items())},
           "shallow_baseline_J_M": _shallow_J_M(fams),
           "part2_unique_canonical_action_prompts": len(live_prompts),
           "prompts": prompts}
    if power is not None:
        _write(str(FsPath(out_dir, "h6_power.json")), power)
    _write(str(FsPath(out_dir, "h6_manifest.json")), man)
    return man
