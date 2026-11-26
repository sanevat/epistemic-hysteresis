"""H3-R confirmatory analysis (run only after the H3-R raw data are committed).

    python scripts/h3r_analyze.py [--out results/h3r_analysis.json]

Reads ONLY results/h3r_<slot>_s*_sessions.jsonl and refuses any session whose
replicate id is not an H3-R id (feasibility replicates 0/100 can never enter).
Confirmatory: the frozen rich/h3_analysis.py on all 24 families (all calls and
valid-only), Holm over H3a-H3c per model. Secondary (labelled): the same
analysis on the 12 families never run in the feasibility stage, and on the 12
that were.
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h3_analysis as A     # noqa: E402
from epistemic_hysteresis.rich import h3_design as D       # noqa: E402
from epistemic_hysteresis.rich import h3r_design as RD     # noqa: E402

PATTERN = {"claude": "results/h3r_claude_s*_sessions.jsonl", "gpt_astra": "results/h3r_gpt_astra_s*_sessions.jsonl"}
FEAS_FAMILIES = 12     # the feasibility option ran the first 12 frozen families


def load(pattern: str) -> list:
    ses = [json.loads(l) for p in sorted(glob.glob(str(ROOT / pattern)))
           for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]
    bad = [s["replicate"] for s in ses if not RD.is_h3r_replicate(s["replicate"])]
    if bad:
        raise SystemExit(f"REFUSED: {len(bad)} sessions with non-H3-R replicate ids (e.g. {bad[:3]})")
    return ses


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/h3r_analysis.json")
    a = ap.parse_args(argv)
    views = [f["analysis"] for f in D.load_families()]
    rows = {m: A.tidy(s, views, m) for m, pat in PATTERN.items() if (s := load(pat))}
    if not rows:
        print("no H3-R sessions found")
        return 1
    res = {"confirmatory": A.analyze(rows, views),
           "secondary_unseen_families": A.analyze(rows, views[FEAS_FAMILIES:]),
           "secondary_feasibility_families_new_calls": A.analyze(rows, views[:FEAS_FAMILIES])}
    out = ROOT / a.out
    out.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    (out.parent / "h3r_tidy_rows.json").write_text(json.dumps(rows) + "\n", encoding="utf-8")
    for m in rows:
        print(m, {k: v["decision"] for k, v in res["confirmatory"][m]["all"]["primary"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
