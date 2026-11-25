"""H3 pre-registered analysis (run only after the raw data are committed).

    python scripts/h3_analyze.py [--sessions-claude GLOB] [--sessions-gpt GLOB] [--out results/h3_analysis.json]

Reads every segment's sessions file of each model slot, applies the frozen
``rich/h3_analysis.py`` (all calls and valid-only), and writes
results/h3_analysis.json and results/h3_tidy_rows.json (input of the figures).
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions-claude", default="results/h3_claude_s*_sessions.jsonl")
    ap.add_argument("--sessions-gpt", default="results/h3_gpt_astra_s*_sessions.jsonl")
    ap.add_argument("--families", default=D.FAMILIES_FILE)
    ap.add_argument("--out", default="results/h3_analysis.json")
    a = ap.parse_args(argv)
    views = [f["analysis"] for f in D.load_families(a.families)]
    rows = {}
    for model, pat in (("claude", a.sessions_claude), ("gpt_astra", a.sessions_gpt)):
        ses = [json.loads(l) for p in sorted(glob.glob(str(ROOT / pat)))
               for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]
        if ses:
            rows[model] = A.tidy(ses, views, model)
    if not rows:
        print("no H3 sessions found")
        return 1
    res = A.analyze(rows, views)
    out = ROOT / a.out
    out.write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    (out.parent / (out.stem.replace("analysis", "tidy_rows") + ".json")).write_text(json.dumps(rows) + "\n",
                                                                                     encoding="utf-8")
    for m, r in res.items():
        if m in rows:
            print(m, {k: v["decision"] for k, v in r["all"]["primary"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
