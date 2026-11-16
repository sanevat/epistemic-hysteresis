"""H7 (memory and hysteresis): freeze, run, analyze.

  python scripts/h7_run.py prepare                      # write schedules + manifest (no model calls)
  python scripts/h7_run.py run --stage dev  [--execute] [--slice a:b] [--prefix P]
  python scripts/h7_run.py run --stage test [--execute] [--slice a:b] [--prefix P]
  python scripts/h7_run.py analyze --sessions f1.jsonl[,f2.jsonl] --out results/h7_results.json

Stages (docs/h7_experiment_protocol.md): dev = memory arm only on the 4 H6
compliance-pilot families (exploratory, checks the memory mechanics); test = both
arms on the 8 H6 families no H6 live stage uses (confirmatory). Each stage has
its own ledger authorization and a hard attempt cap of planned x 1.1.
Watcher: 3 consecutive technical failures stop the run (the Claude usage limit
shows only as ``exit 1``); unrun sessions are resumed with --slice.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from epistemic_hysteresis.agents.headless import QuotaExhausted
from epistemic_hysteresis.agents.llm import LLMConfig
from epistemic_hysteresis.agents.threads import ClaudeThreads
from epistemic_hysteresis.rich import h6_prepare as PREP
from epistemic_hysteresis.rich import h7
from epistemic_hysteresis.rich import live as L

SCHED = {"dev": "configs/h7_schedule_dev.json", "test": "configs/h7_schedule_test.json"}
MANIFEST = "results/h7_manifest.json"
FROZEN_CODE = ["src/epistemic_hysteresis/rich/h7.py", "src/epistemic_hysteresis/agents/threads.py",
               "src/epistemic_hysteresis/rich/live.py", "src/epistemic_hysteresis/rich/paer.py",
               "src/epistemic_hysteresis/rich/h6_methods.py", "scripts/h7_run.py"]


def _sha(p: str) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _fams():
    fams = json.load(open(PREP.FAMILIES, encoding="utf-8"))
    return fams["families"] if isinstance(fams, dict) else fams


def prepare(_a) -> int:
    fams = _fams()
    by = {f["family_id"]: f for f in fams}
    design = json.load(open("configs/h6_live_design.json", encoding="utf-8"))
    stages = {"dev": (design["pilot_families"], ("M",), 1), "test": (h7.test_families(fams, design), h7.ARMS,
                                                                     h7.REPLICATES)}
    man = {"_README": "H7 frozen design. Written by scripts/h7_run.py prepare; no model call.",
           "seed": h7.H7_SEED, "model_slot": "claude", "stages": {}, "code_sha256": {}}
    for st, (ids, arms, reps) in stages.items():
        sch = h7.schedule(fams, ids, arms, reps)
        planned = sum(sum(L.planned_calls(by, s).values()) for s in sch)
        Path(SCHED[st]).write_text(json.dumps({"stage": st, "families": list(ids), "arms": list(arms),
                                               "replicates": reps, "sessions": sch}, indent=1), encoding="utf-8")
        man["stages"][st] = {"schedule": SCHED[st], "schedule_sha256": _sha(SCHED[st]), "families": list(ids),
                             "arms": list(arms), "replicates": reps, "sessions": len(sch),
                             "planned_calls_max": planned, "hard_cap_attempts": int(planned * PREP.CAP_FACTOR),
                             "authorization_id": f"h7-{st}"}
    base = {"Mp": 1.0, "Mm": 0.125, "Me": 0.0}                    # stateless S0, II-A pilot (Claude)
    ceil = {"Mp": 1.0, "Mm": 1.0, "Me": 1.0}                      # stateless PAER, II-A pilot (Claude)
    man["power_unadjusted"] = {
        "assumption": "stateless per-cell accuracy from the II-A Claude pilot; 8 families; 4 obs per cell/arm",
        "S0_memory_helps": {str(dl): h7.power(8, base, dl, sims=300) for dl in (0.25, 0.5)},
        "PAER_memory_hurts": {str(dl): h7.power(8, ceil, dl, sims=300) for dl in (-0.25, -0.5)},
        "false_positive_null_S0": h7.power(8, base, 0.0, sims=300)}
    man["code_sha256"] = {p: _sha(p) for p in FROZEN_CODE}
    Path(MANIFEST).write_text(json.dumps(man, indent=1), encoding="utf-8")
    for st, v in man["stages"].items():
        print(f"{st}: {v['sessions']} sessions, <= {v['planned_calls_max']} calls, cap {v['hard_cap_attempts']}")
    print(f"wrote {SCHED['dev']}, {SCHED['test']}, {MANIFEST}")
    return 0


def run(a) -> int:
    man = json.load(open(MANIFEST, encoding="utf-8"))
    st = man["stages"][a.stage]
    if _sha(st["schedule"]) != st["schedule_sha256"]:
        raise SystemExit("schedule hash differs from the manifest; refusing to run")
    changed = [p for p, h in man["code_sha256"].items() if _sha(p) != h]
    if changed:
        raise SystemExit(f"frozen code changed since the manifest: {changed}; refusing to run")
    sch = json.load(open(st["schedule"], encoding="utf-8"))["sessions"]
    if a.slice:
        lo, hi = (int(x) if x else None for x in a.slice.split(":"))
        sch = sch[lo:hi]
    models = json.load(open(PREP.MODELS, encoding="utf-8"))
    cfg = PREP.model_config("claude", models, json.load(open(PREP.SCHEDULE, encoding="utf-8")))
    mcfg = LLMConfig(**cfg["model"])
    prefix = a.prefix or f"results/h7_{a.stage}"
    print(f"H7 {a.stage}: {len(sch)} sessions (slice {a.slice or 'all'}), authorization {st['authorization_id']}, "
          f"cap {st['hard_cap_attempts']}, model {mcfg.model} -> {cfg['expected_model']}, prefix {prefix}")
    if not a.execute:
        print("DRY-RUN: no calls made. Re-run with --execute.")
        return 0
    s_act, s_probe = L.adapter_actors({"claude": mcfg})
    threads = {"claude": ClaudeThreads(mcfg)}
    act, probe, finish = h7.arm_actors({s["session"]: s["arm"] for s in sch}, (s_act, s_probe), threads,
                                       L.ACT_SYSTEM, PREP.SYSTEM)
    streak = [0]

    def watched(fn):
        def w(*args, **kw):
            rec = fn(*args, **kw)
            streak[0] = streak[0] + 1 if getattr(rec, "error", None) else 0
            if streak[0] >= 3:
                raise QuotaExhausted(f"3 consecutive technical failures (watcher): {rec.error}")
            return rec
        return w
    try:
        res = L.run_live(sch, _fams(), prefix, watched(act), watched(probe), authorization_id=st["authorization_id"],
                         authorized_max_attempts=st["hard_cap_attempts"], real=True, approve_spend=True,
                         max_retries=mcfg.max_retries, expected_models={"claude": cfg["expected_model"]})
    finally:
        finish()
    print(json.dumps(res, indent=1))
    return 0


def analyze(a) -> int:
    rows = []
    for f in a.sessions.split(","):
        rows += [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    out = h7.analyze(rows)
    Path(a.out).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    for m, c in out["H7a_primary_recipient_depth3"].items():
        print(f"H7a {m}: d={c['mean_M_minus_S']} p_holm={c['p_holm']} ci={c['ci95']} -> {c['decision']}")
    b = out["H7b_stale_persistence_recipient_S0"]
    print(f"H7b stale S0: d={b['mean_M_minus_S']} p={b['p_two_sided']} ci={b['ci95']} -> {b['decision']}")
    print("compliance", out["secondary"]["compliance"])
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare")
    r = sub.add_parser("run")
    r.add_argument("--stage", choices=("dev", "test"), required=True)
    r.add_argument("--execute", action="store_true")
    r.add_argument("--slice")
    r.add_argument("--prefix")
    z = sub.add_parser("analyze")
    z.add_argument("--sessions", required=True)
    z.add_argument("--out", required=True)
    a = ap.parse_args()
    return {"prepare": prepare, "run": run, "analyze": analyze}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
