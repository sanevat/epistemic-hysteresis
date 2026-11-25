"""H8-V analysis (frozen before any H8-V call).

    python scripts/h8v_analyze.py --segments s1[,s2,...]
        -> results/h8v_analysis.json, docs/h8v_tables.md

It reads results/h8v_claude_<seg>_sessions.jsonl and applies
``rich/h8v_analysis.analyze``. The analysis has:
- the primary tests V1–V3, with Holm correction;
- the guardrails G1–G3;
- the headline;
- the secondary summaries.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8v_analysis as A  # noqa: E402


def fmt(s):
    if s.get("mean") is None:
        return "n/a"
    lo, hi = s["ci95_item_bootstrap"]
    return f"{s['mean']:+.3f} [{lo:+.3f}, {hi:+.3f}]"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--segments", default="s1")
    ap.add_argument("--prefix", default="results/h8v_claude")
    ap.add_argument("--out", default="results/h8v_analysis.json")
    ap.add_argument("--tables", default="docs/h8v_tables.md")
    a = ap.parse_args(argv)
    ses = []
    for s in a.segments.split(","):
        p = ROOT / f"{a.prefix}_{s}_sessions.jsonl"
        ses += [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = A.analyze(ses)
    (ROOT / a.out).write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    L = ["# H8-V tables", "", f"Headline: **{res['headline']}**", "",
         "| test | estimate [95% CI] | p | p (Holm) | decision |", "|---|---|---|---|---|"]
    for k, v in res["primary"].items():
        L.append(f"| {k} | {fmt(v)} | {v['p_signflip_two_sided']} | {v['p_holm']} | {v['decision']} |")
    L += ["", "| guardrail | value | pass |", "|---|---|---|"]
    for k, g in res["guardrails"].items():
        val = fmt(g) if "mean" in g else f"acc_p {fmt(g['acc_p'])}, acc_m {fmt(g['acc_m'])}"
        L.append(f"| {k} | {val} | {g['pass']} |")
    (ROOT / a.tables).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
