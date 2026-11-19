"""H6 Part II (Stage II-B) preparation for the two models that passed the Part I
gates: the frozen live schedule, the exact invocation budget, power and the
model-limit plan. NO MODEL IS CALLED.

    python scripts/h6_part2_prepare.py            # writes the two files below
    python scripts/h6_part2_prepare.py --check    # verifies they are up to date

Outputs
  configs/h6_live_schedule_k2.json   the 288 sessions in the frozen seeded order
                                     (h6_design.schedule_live over the gated
                                     models, seed 20261112) + run settings
  results/h6_part2_plan.json         budget, per-model / per-pair counts, power,
                                     limits and timing estimates

Nothing here changes the frozen design: sessions, cells, probes, methods, the
stop rule, scoring and analysis are those of configs/h6_live_design.json,
rich/live.py and rich/h6_analysis.py. The only design input chosen now is the
list of models, which the pre-registration fixes as "the Part I models whose
invalid-response rate is <= 10%".
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h6_design as D           # noqa: E402
from epistemic_hysteresis.rich import h6_power as PW            # noqa: E402
from epistemic_hysteresis.rich import h6_prepare as P           # noqa: E402
from epistemic_hysteresis.rich import live as L                 # noqa: E402
from epistemic_hysteresis.rich.h5_power import _ci              # noqa: E402

SCHEDULE_OUT = "configs/h6_live_schedule_k2.json"
PLAN_OUT = "results/h6_part2_plan.json"
MODELS_FILE = "configs/h6_models_codex.json"          # pins both slots (claude, gpt_astra)
SLOTS = ["claude", "gpt_astra"]
AUTH = "h6-live-claude-gpt_astra"
GATE = 0.10                                           # Part I invalid-rate gate (pre-registered)

# Observed in Part I (results/h6_part1_analysis.json) and the II-A pilots
# (docs/h6_deviation_log.md); used ONLY for the calibrated power scenario.
PART1_ATTRIB_MM_S0 = {"claude": 0.901, "gpt_astra": 0.354}     # over-attribution, licM Mm, S0
PILOT_SESSION_COMPLIANCE = {"claude": (24 + 23) / 48, "gpt_astra": (24 + 24) / 48}


def schedule(fams, design):
    sch = D.schedule_live(fams, design["families"], SLOTS)
    return sch


def counts(sch, by):
    c = {"sessions": len(sch), "action_calls_max": 0, "probe_calls_max": 0,
         "by_model": Counter(), "by_model_kind": Counter(), "by_ordered_pair": defaultdict(Counter),
         "sessions_by_cell": Counter(), "sessions_by_pair_type": Counter(), "sessions_by_block": Counter()}
    fams = by
    for s in sch:
        item = L.session_item(by, s)
        sys_, i = L.build_system(item)
        model = {"A": s["model_A"], "B": s["model_B"]}
        for a in ("A", "B"):
            n = len(L.decision_points(sys_.runs[i].local(a)))
            c["by_model"][model[a]] += n
            c["by_model_kind"][f"{model[a]}|act"] += n
            c["action_calls_max"] += n
            c["by_ordered_pair"][f"A-{s['model_A']}|B-{s['model_B']}"]["act"] += n
        # probes: recipient and source, each under S0 and PAER
        for a in (item.recipient, item.source):
            c["by_model"][model[a]] += len(L.LIVE_METHODS)
            c["by_model_kind"][f"{model[a]}|probe"] += len(L.LIVE_METHODS)
        c["probe_calls_max"] += 2 * len(L.LIVE_METHODS)
        c["by_ordered_pair"][f"A-{s['model_A']}|B-{s['model_B']}"]["probe"] += 2 * len(L.LIVE_METHODS)
        c["sessions_by_cell"][s["cell"]] += 1
        c["sessions_by_pair_type"][s["pair_type"]] += 1
        c["sessions_by_block"][fams[s["family"]]["block"]] += 1
    c["invocations_max"] = c["action_calls_max"] + c["probe_calls_max"]
    c["hard_cap_attempts"] = int(c["invocations_max"] * P.CAP_FACTOR)
    return {k: (dict(v) if isinstance(v, Counter) else {kk: dict(vv) for kk, vv in v.items()}
                if isinstance(v, defaultdict) else v) for k, v in c.items()}


def calibrated_power(n_sims: int = 400, seed: int = 7) -> dict:
    """Frozen estimand / test / decision (h6_power._live_once + sign-flip), with
    recipient success and compliance set to the observed Part I / pilot values."""
    types = [(1.0, 1 - PART1_ATTRIB_MM_S0["claude"]), (1.0, 1 - PART1_ATTRIB_MM_S0["gpt_astra"])]
    # per-agent probability of executing all its acts, from session compliance c_A*c_B
    comp = [PILOT_SESSION_COMPLIANCE["claude"] ** 0.5, PILOT_SESSION_COMPLIANCE["gpt_astra"] ** 0.5]
    out = {}
    for delta in (0.0, -0.05, -0.10, -0.15, -0.20, -0.30):
        rng = random.Random(seed + int(abs(delta) * 100))
        sup = con = 0
        for _ in range(n_sims):
            d = PW._live_once(2, 12, delta, comp, types, 0.10, rng)
            lo, hi = _ci(d)
            if statistics.pstdev(d) == 0:
                sup += d[0] != 0
                con += abs(d[0]) < 0.20
                continue
            p = PW._signflip(d, rng, 199)
            sup += p < 0.05 and (lo > 0 or hi < 0)
            con += -0.20 < lo and hi < 0.20
        out[f"delta {delta:+.2f}"] = {"p_supported": sup / n_sims, "p_contradicted_within_0.20": con / n_sims}
    return {"types_success_Mp_unlicensed": types, "per_agent_compliance": comp, "sigma_family": 0.10,
            "n_sims": n_sims, "results": out}


def build():
    fams = json.loads((ROOT / P.FAMILIES).read_text(encoding="utf-8"))["families"]
    by = {f["family_id"]: f for f in fams}
    design = json.loads((ROOT / "configs/h6_live_design.json").read_text(encoding="utf-8"))
    ana = json.loads((ROOT / "results/h6_part1_analysis.json").read_text(encoding="utf-8"))["part1"]
    gate = {m: ana["across_models"]["models"][m]["invalid_rate"] for m in SLOTS}
    assert all(v <= GATE for v in gate.values()), gate
    models = json.loads((ROOT / MODELS_FILE).read_text(encoding="utf-8"))
    sched1 = json.loads((ROOT / P.SCHEDULE).read_text(encoding="utf-8"))
    cfgs = {m: P.model_config(m, models, sched1) for m in SLOTS}
    sch = schedule(fams, design)
    cnt = counts(sch, by)
    assert not set(design["families"]) & set(design["pilot_families"])
    sched_obj = {
        "_README": ("FROZEN H6 Part II (Stage II-B) schedule for the two gated models. Generated by "
                    "scripts/h6_part2_prepare.py from configs/h6_live_design.json (seed %d): every ordered pair "
                    "(claude, gpt_astra)^2 x 12 live families x 3 cells x 2 source roles, in the seeded order of "
                    "h6_design.schedule_live. Moves use rich/live.ACT_SYSTEM; probes use each slot's Part I config "
                    "unchanged. No call has been made." % design["seed"]),
        "models": SLOTS, "models_file": MODELS_FILE,
        "expected_models": {m: cfgs[m]["expected_model"] for m in SLOTS},
        "expected_cli_versions": {m: cfgs[m].get("expected_cli_version") for m in SLOTS},
        "slot_models": {m: cfgs[m]["model"] for m in SLOTS},
        "authorization_id": AUTH, "planned_invocations_max": cnt["invocations_max"],
        "authorized_max_attempts": cnt["hard_cap_attempts"],
        "part1_invalid_rate_gate": {"threshold": GATE, "observed": gate},
        "live_design_sha256": hashlib.sha256((ROOT / "configs/h6_live_design.json").read_bytes()).hexdigest(),
        "sessions": sch}
    frozen_power = PW.part2(2, 12, n_sims=400, seed=0)
    lat = {"claude": 8.0, "gpt_astra": 8.5}   # median s/call, Part I (incl. CLI start)
    hours = {m: cnt["by_model"][m] * lat[m] / 3600 for m in SLOTS}
    plan = {
        "_README": "H6 Part II execution plan (no model calls). See docs/h6_part2_execution_plan.md.",
        "authorization_id": AUTH, "models": SLOTS,
        "families": {"live": design["families"], "pilot_excluded": design["pilot_families"],
                     "blocks": dict(Counter(by[f]["block"] for f in design["families"]))},
        "budget": cnt,
        "budget_note": ("Maxima: a session ends at its first deviation (no probes then), so the realised count is "
                        "lower. Probes: recipient depth-3 licM probe and source depth-2 counterpart, each under S0 "
                        "and PAER = 4 per compliant session. Hard cap = 1.10 x maximum, shared by both adapters."),
        "timing_estimate_hours_sequential": {"by_model": hours, "total": sum(hours.values()),
                                             "assumed_median_latency_s": lat},
        "limits": {
            "claude": ("Claude Code subscription: in Part I the usage limit stopped runs after 932, 767 and 1,066 "
                       "calls (windows partly shared with interactive use). Expected 1-2 stops for <= %d Claude "
                       "calls." % cnt["by_model"]["claude"]),
            "gpt_astra": "Codex CLI subscription: no usage limit reached in 3,456 Part I calls + 480 pilot calls.",
            "loss_per_stop": ("With the 3-failure watcher a usage-limit stop leaves <= 2 sessions excluded (technical "
                              "failure; not re-run) and re-runs the third, which made no logged call.")},
        "power_frozen_function_k2": frozen_power,
        "power_calibrated_k2": calibrated_power(),
        "stat_unit": ("Episodes (sessions) are the independent units of observation: each is a fresh pair of "
                      "stateless agents, used once. The pre-registered unit of inference is the family (12): "
                      "D_f aggregates the 24 episodes of family f; a session-level stratified permutation test is a "
                      "pre-registered sensitivity analysis (docs/h6_part2_addendum_preregistration.md)."),
        "schedule_sha256": None}
    return sched_obj, plan


def dump(o) -> str:
    return json.dumps(o, indent=1, ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    sched_obj, plan = build()
    s_txt = dump(sched_obj)
    plan["schedule_sha256"] = hashlib.sha256(s_txt.encode("utf-8")).hexdigest()
    p_txt = dump(plan)
    if a.check:
        same = ((ROOT / SCHEDULE_OUT).read_text(encoding="utf-8") == s_txt
                and json.loads((ROOT / PLAN_OUT).read_text(encoding="utf-8"))["budget"] == plan["budget"])
        print("schedule and budget up to date" if same else "OUT OF DATE")
        return 0 if same else 1
    (ROOT / SCHEDULE_OUT).write_text(s_txt, encoding="utf-8")
    (ROOT / PLAN_OUT).write_text(p_txt, encoding="utf-8")
    b = plan["budget"]
    print(f"{b['sessions']} sessions; <= {b['action_calls_max']} action + {b['probe_calls_max']} probe = "
          f"{b['invocations_max']} calls; hard cap {b['hard_cap_attempts']}")
    print("by model:", b["by_model"])
    print("by ordered pair:", b["by_ordered_pair"])
    print("time (h):", {k: round(v, 1) for k, v in plan["timing_estimate_hours_sequential"]["by_model"].items()})
    for k, v in plan["power_calibrated_k2"]["results"].items():
        print("calibrated power", k, v)
    return 0


if __name__ == "__main__":
    sys.exit(main())
