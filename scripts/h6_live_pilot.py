"""H6 Stage II-A compliance pilot, one model with itself (homogeneous pair).

Usage:  python scripts/h6_live_pilot.py --slot claude --prefix results/h6_live_pilot_claude [--execute]

* Schedule: the FROZEN k=3 compliance-pilot order (h6_design.schedule_live over
  claude, gemini, gpt with homogeneous_only=True, seed of h6_live_design.json),
  filtered to the sessions of ``--slot``. The relative order is unchanged.
* Model: the slot's own Part I config (h6_prepare.model_config), so probes use
  exactly the Part I adapter settings; moves use ACT_SYSTEM (rich/live.py).
* Ledger: authorization ``h6-live-pilot-<slot>``, hard cap = planned x 1.1.
* Watcher: 3 consecutive technical failures stop the run (as in H5 D1: the Claude
  usage limit shows only as ``exit 1``); a recognised usage limit stops at once.
Without --execute it only prints the plan.
"""

from __future__ import annotations

import argparse
import json
import sys

from epistemic_hysteresis.agents.headless import QuotaExhausted
from epistemic_hysteresis.agents.llm import LLMConfig
from epistemic_hysteresis.rich import h6_design as D
from epistemic_hysteresis.rich import h6_prepare as PREP
from epistemic_hysteresis.rich import live as L

PILOT_SLOTS = ["claude", "gemini", "gpt"]          # the frozen k=3 pilot schedule


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", help="homogeneous pilot of this slot (or use --pair)")
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--models", default=PREP.MODELS)
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--max-consecutive-failures", type=int, default=3)
    ap.add_argument("--pair", help="X,Y: heterogeneous pilot of slots X and Y (both orders); exploratory")
    a = ap.parse_args()
    if a.pair:
        return hetero(a)
    if not a.slot:
        ap.error("--slot or --pair is required")

    fams = json.load(open(PREP.FAMILIES, encoding="utf-8"))
    fams = fams["families"] if isinstance(fams, dict) else fams
    by = {f["family_id"]: f for f in fams}
    design = json.load(open("configs/h6_live_design.json", encoding="utf-8"))
    sch = [s for s in D.schedule_live(fams, design["pilot_families"], PILOT_SLOTS, homogeneous_only=True)
           if s["model_A"] == a.slot or (a.slot.startswith("gpt") and s["model_A"] == "gpt")]
    for s in sch:                                  # a re-pinned GPT slot keeps the gpt sessions' order
        if s["model_A"] != a.slot:
            s.update(model_A=a.slot, model_B=a.slot, session=s["session"].replace("-gpt", f"-{a.slot}"))
    planned = sum(sum(L.planned_calls(by, s).values()) for s in sch)
    cap = int(planned * PREP.CAP_FACTOR)
    models = json.load(open(a.models, encoding="utf-8"))
    sched = json.load(open(PREP.SCHEDULE, encoding="utf-8"))
    cfg = PREP.model_config(a.slot, models, sched)
    mcfg = LLMConfig(**cfg["model"])
    auth = f"h6-live-pilot-{a.slot}"
    print(f"slot {a.slot}: {len(sch)} sessions, <= {planned} calls, hard cap {cap}, authorization {auth}, "
          f"model {mcfg.model} (expected {cfg['expected_model']})")
    if not a.execute:
        print("DRY-RUN: no calls made. Re-run with --execute.")
        return 0

    act, probe = L.adapter_actors({a.slot: mcfg})
    streak = [0]

    def watched(fn):
        def w(*args, **kw):
            rec = fn(*args, **kw)
            streak[0] = streak[0] + 1 if getattr(rec, "error", None) else 0
            if streak[0] >= a.max_consecutive_failures:
                raise QuotaExhausted(f"{streak[0]} consecutive technical failures (watcher): {rec.error}")
            return rec
        return w

    res = L.run_live(sch, fams, a.prefix, watched(act), watched(probe), authorization_id=auth,
                     authorized_max_attempts=cap, real=True, approve_spend=True,
                     max_retries=mcfg.max_retries, expected_models={a.slot: cfg["expected_model"]})
    print(json.dumps(res, indent=1))
    return 0


def _family(slot: str) -> str:
    return "gpt" if slot.startswith("gpt") else slot


def hetero(a) -> int:
    """Heterogeneous pilot (NOT pre-registered; descriptive): both ordered pairs
    of two slots on the 4 compliance-pilot families, in the seeded order of
    ``schedule_live`` over the two model families, heterogeneous sessions only."""
    x, y = a.pair.split(",")
    fams = json.load(open(PREP.FAMILIES, encoding="utf-8"))
    fams = fams["families"] if isinstance(fams, dict) else fams
    by = {f["family_id"]: f for f in fams}
    design = json.load(open("configs/h6_live_design.json", encoding="utf-8"))
    name = {_family(x): x, _family(y): y}
    sch = [s for s in D.schedule_live(fams, design["pilot_families"], [_family(x), _family(y)])
           if s["pair_type"] == "heterogeneous"]
    for s in sch:
        ma, mb = name[s["model_A"]], name[s["model_B"]]
        s.update(model_A=ma, model_B=mb, session=s["session"].split("__A-")[0] + f"__A-{ma}__B-{mb}")
    planned = sum(sum(L.planned_calls(by, s).values()) for s in sch)
    cap = int(planned * PREP.CAP_FACTOR)
    models = json.load(open(a.models, encoding="utf-8"))
    sched = json.load(open(PREP.SCHEDULE, encoding="utf-8"))
    cfgs = {sl: PREP.model_config(sl, models, sched) for sl in (x, y)}
    mcfgs = {sl: LLMConfig(**c["model"]) for sl, c in cfgs.items()}
    auth = f"h6-live-pilot-{x}-{y}"
    print(f"pair {x}<->{y}: {len(sch)} sessions, <= {planned} calls, hard cap {cap}, authorization {auth}; "
          + ", ".join(f"{sl}={m.model}" for sl, m in mcfgs.items()))
    if not a.execute:
        print("DRY-RUN: no calls made. Re-run with --execute.")
        return 0
    act, probe = L.adapter_actors(mcfgs)
    streak = [0]

    def watched(fn):
        def w(*args, **kw):
            rec = fn(*args, **kw)
            streak[0] = streak[0] + 1 if getattr(rec, "error", None) else 0
            if streak[0] >= a.max_consecutive_failures:
                raise QuotaExhausted(f"{streak[0]} consecutive technical failures (watcher): {rec.error}")
            return rec
        return w
    res = L.run_live(sch, fams, a.prefix, watched(act), watched(probe), authorization_id=auth,
                     authorized_max_attempts=cap, real=True, approve_spend=True, max_retries=2,
                     expected_models={sl: c["expected_model"] for sl, c in cfgs.items()})
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
