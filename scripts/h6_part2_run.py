"""H6 Part II (Stage II-B) live runner: automatic resume, failure watcher, drift guards.

Usage:
  python scripts/h6_part2_run.py --prefix results/h6_live_k2_s1             # dry run (default): plan only
  python scripts/h6_part2_run.py --prefix results/h6_live_k2_s1 --execute   # ONLY after explicit authorization

* Schedule: configs/h6_live_schedule_k2.json (frozen seeded order; 288 sessions).
  No change to prompts, ACT_SYSTEM, PAER, probes, stop rule, parser or scoring:
  this only drives ``rich.live.run_live``.
* Resume: sessions already logged under the authorization (complete, partial or
  technically failed) are never re-run. The run continues the frozen order from
  the first session not in the ledger; the remaining attempt budget comes from
  the crash-safe ledger (a killed segment is charged from its raw log + retries).
  Each segment needs a NEW prefix (_s1, _s2, ...).
* Watcher (as Part I): 3 consecutive technical failures stop the run (the Claude
  usage limit shows only as ``exit 1``). A failure ends its session (frozen:
  excluded, not re-run); the third failing call is raised before it is logged,
  so its session has no logged call and runs on resume. A recognised usage limit
  (Codex) stops at once. A session in progress when the process is killed keeps
  its logged calls and is excluded (no complete row; not re-run).
* Drift guards: CLI version of each slot checked before the first call; the
  served model string of every call is compared with the pinned one.
No model is called without --execute.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.agents.headless import QuotaExhausted        # noqa: E402
from epistemic_hysteresis.agents.llm import LLMConfig                   # noqa: E402
from epistemic_hysteresis.rich import h6_prepare as P                   # noqa: E402
from epistemic_hysteresis.rich import live as L                         # noqa: E402
from epistemic_hysteresis.rich import runner as R                       # noqa: E402

SCHEDULE = "configs/h6_live_schedule_k2.json"


def remaining(sessions, ledger, auth):
    done = R.ledger_conversations(ledger, auth)
    ids = [s["session"] for s in sessions]
    start = next((k for k, sid in enumerate(ids) if sid not in done), len(ids))
    later = [sid for sid in ids[start:] if sid in done]
    if later:
        raise RuntimeError(f"ledger is not a prefix of the frozen order: {later[:3]} ... already logged")
    return start, sessions[start:]


def cli_version(provider: str):
    if provider == "codex_headless":
        from epistemic_hysteresis.agents.codex_headless import codex_cli_version
        return codex_cli_version()
    from epistemic_hysteresis.eval.manifest import _claude_cli_version
    return _claude_cli_version()


def watched(fn, limit, streak):
    """``streak`` is shared by the action and probe adapters of both models."""
    def w(*args, **kw):
        rec = fn(*args, **kw)
        streak[0] = streak[0] + 1 if getattr(rec, "error", None) else 0
        if streak[0] >= limit:
            raise QuotaExhausted(f"{streak[0]} consecutive technical failures (watcher): {rec.error}")
        return rec
    return w


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--schedule", default=SCHEDULE)
    ap.add_argument("--ledger", default=R.LEDGER)
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--max-consecutive-failures", type=int, default=3)
    a = ap.parse_args(argv)

    sch = json.loads((ROOT / a.schedule).read_text(encoding="utf-8"))
    fams = json.loads((ROOT / P.FAMILIES).read_text(encoding="utf-8"))["families"]
    auth, cap = sch["authorization_id"], sch["authorized_max_attempts"]
    start, todo = remaining(sch["sessions"], a.ledger, auth)
    used = R.ledger_used(a.ledger, auth, 2)
    mcfgs = {m: LLMConfig(**c) for m, c in sch["slot_models"].items()}
    print(f"H6 Part II k=2 {sch['models']}: authorization {auth}, cap {cap}, charged {used}, left {cap - used}")
    print(f"frozen order: {len(sch['sessions'])} sessions; resume at index {start}; {len(todo)} to run")
    for m, c in mcfgs.items():
        print(f"  {m}: {c.provider} {c.model} (expected {sch['expected_models'][m]}, "
              f"CLI {sch['expected_cli_versions'][m]})")
    if not todo:
        print("nothing left to run.")
        return 0
    print(f"first: {todo[0]['session']}")
    if not a.execute:
        print("DRY-RUN: no calls made. Re-run with --execute (only after authorization).")
        return 0

    for m, c in mcfgs.items():
        want = sch["expected_cli_versions"].get(m)
        got = cli_version(c.provider)
        if want and (not got or want not in got):
            raise RuntimeError(f"CLI version drift for {m}: expected {want}, found {got}. Refusing to run.")
    act, probe = L.adapter_actors(mcfgs)
    streak = [0]
    res = L.run_live(todo, fams, a.prefix, watched(act, a.max_consecutive_failures, streak),
                     watched(probe, a.max_consecutive_failures, streak), authorization_id=auth,
                     authorized_max_attempts=cap, ledger_path=a.ledger, real=True, approve_spend=True,
                     max_retries=2, expected_models=sch["expected_models"])
    res["resumed_at_index"] = start
    Path(f"{a.prefix}_summary.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
