"""Post-run integrity check of Stage II-B (no model call).

    python scripts/h6_part2_integrity.py --segments s1,s2 [--out results/h6_part2_integrity.txt]

Checks: session rows unique; sessions run in the frozen order with no gap (the
union of segments is a prefix of the schedule, minus nothing); every scheduled
session present; every raw call belongs to a scheduled session; every logged
move / probe prompt re-renders exactly from the agent's own prefix (hence
isolation and frozen wording); genuine exchange in compliant sessions; served
model strings as pinned; attempts within the authorized cap.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import h6_part2_verify as V                                           # noqa: E402
from epistemic_hysteresis.rich import h6_prepare as P                 # noqa: E402
from epistemic_hysteresis.rich import runner as R                     # noqa: E402
from epistemic_hysteresis.rich.h6_analysis import load_jsonl          # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--segments", required=True)
    ap.add_argument("--base", default="results/h6_live_k2")
    ap.add_argument("--out", default="results/h6_part2_integrity.txt")
    a = ap.parse_args(argv)
    sch = json.loads((ROOT / "configs/h6_live_schedule_k2.json").read_text(encoding="utf-8"))
    fams = json.loads((ROOT / P.FAMILIES).read_text(encoding="utf-8"))["families"]
    by = {f["family_id"]: f for f in fams}
    pre = [f"{a.base}_{s}" for s in a.segments.split(",")]
    ses = load_jsonl([str(ROOT / f"{p}_sessions.jsonl") for p in pre])
    raw = load_jsonl([str(ROOT / f"{p}_raw.jsonl") for p in pre])
    order = [s["session"] for s in sch["sessions"]]
    ids = [s["session"] for s in ses]
    logged = list(dict.fromkeys([r["conversation"] for r in raw] + ids))
    V.check("session rows unique", len(ids) == len(set(ids)), str(len(ids)))
    V.check("every raw call belongs to a scheduled session", set(logged) <= set(order))
    pos = sorted(order.index(x) for x in logged)
    V.check("logged sessions = a gap-free prefix of the frozen order", pos == list(range(len(pos))),
            f"{len(pos)} of {len(order)}")
    V.check("all 288 scheduled sessions logged", len(pos) == len(order))
    partial = [x for x in logged if x not in set(ids)]
    V.info(f"sessions with logged calls but no row (killed in progress; excluded): {len(partial)} {partial[:3]}")
    V.info("technical failures (excluded): " + str(sum(bool(s.get("technical_failure")) for s in ses)))
    V.info("compliant sessions: " + str(sum(bool(s["compliant"]) for s in ses)) + f" of {len(ses)}")
    V.pilot(by, files={p: p for p in pre}, tag="Stage II-B")
    used = R.ledger_used(R.LEDGER, sch["authorization_id"], 2)
    V.check("attempts within the authorized cap", used <= sch["authorized_max_attempts"],
            f"charged {used} of {sch['authorized_max_attempts']}")
    V.info("calls by model and kind: " + json.dumps(Counter(f"{r['model_key']}|{r['call_kind']}" for r in raw)))
    V.info("served model strings: " + json.dumps(Counter(r.get("model_version") or r.get("model") for r in raw
                                                         if not r.get("error"))))
    n_fail = sum(l.startswith("FAIL") for l in V.LINES)
    V.LINES.append("ALL PASS" if V.OK[0] else f"{n_fail} CHECK(S) FAILED")
    txt = "\n".join(V.LINES) + "\n"
    print(txt, end="")
    (ROOT / a.out).write_text(txt, encoding="utf-8")
    return 0 if V.OK[0] else 1


if __name__ == "__main__":
    sys.exit(main())
