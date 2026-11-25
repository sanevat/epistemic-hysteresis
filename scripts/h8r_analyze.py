"""H8-R analysis driver (reduced EXPLORATORY Claude evaluation; no model call).

    python scripts/h8r_analyze.py [--claude "results/h8r_claude_s*_sessions.jsonl"]

Runs the frozen rich/h8r_analysis.py on the Claude H8-R sessions and on the SAME
840 conversations already answered by GPT-6 Astra in H8. Writes
results/h8r_analysis.json, docs/h8r_tables.md and results/h8r_export/h8r_calls.csv.
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8r_analysis as A          # noqa: E402
from epistemic_hysteresis.rich.h8_analysis import error_type, tidy  # noqa: E402


def load(pat):
    rows = []
    for f in sorted(glob.glob(str(ROOT / pat))):
        rows += [json.loads(l) for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip()]
    return rows


def _ci(s):
    lo, hi = s["ci95_item_bootstrap"]
    return "n/a" if lo is None or s["mean"] is None else f"{s['mean']:+.3f} [{lo:+.3f}, {hi:+.3f}]"


def _p(x):
    return "n/a" if x is None else ("< 0.001" if x < 0.001 else f"{x:.3f}")


def tables(res) -> str:
    L = ["# H8-R — reduced exploratory Claude evaluation: tables", "",
         f"**Status:** {res['status']}. Unit: family (15); 95% family bootstrap; two-sided family sign-flip; "
         "Holm over R1–R4 within each model. GPT-6 Astra values are computed on the identical 840 conversations "
         "from the H8 GPT run.", "", "## Reduced primary [H8-R exploratory]", "",
         "| model | test | estimate [95% CI] | p | p (Holm) | decision |", "|---|---|---|---|---|---|"]
    for m, r in res["per_model"].items():
        for k, s in r["primary"].items():
            L.append(f"| {m} | {k} | {_ci(s)} | {_p(s['p_signflip_two_sided'])} | {_p(s['p_holm'])} | {s['decision']} |")
    L += ["", "## Secondary (per family summaries)", "", "| model | quantity | estimate [95% CI] |", "|---|---|---|"]
    for m, r in res["per_model"].items():
        for k, s in r["secondary"]["per_family_summaries"].items():
            if s["mean"] is not None:
                L.append(f"| {m} | {k} | {_ci(s)} |")
        h = r["secondary"]["hysteresis_d5"]
        L.append(f"| {m} | hysteresis d5 decision (unadjusted, secondary) | {h['decision_unadjusted']} |")
    if "claude_minus_gpt" in res:
        L += ["", "## Claude − GPT on identical prompts (descriptive)", "", "| quantity | Claude − GPT [95% CI] |",
              "|---|---|"]
        for k, s in res["claude_minus_gpt"].items():
            if isinstance(s, dict) and s.get("mean") is not None:
                L.append(f"| {k} | {_ci(s)} |")
    L += ["", "## Error composition (pooled calls, descriptive)", "", "| model | arm, depth, cell | n | composition |",
          "|---|---|---|---|"]
    for m, r in res["per_model"].items():
        for k, v in r["secondary"]["error_composition"].items():
            n = v["n"]
            L.append(f"| {m} | {k} | {n} | " + ", ".join(f"{c} {v[c] / n:.3f}" for c in sorted(v) if c != "n") + " |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--claude", default="results/h8r_claude_s*_sessions.jsonl")
    ap.add_argument("--gpt", default="results/h8_gpt_astra_s*_sessions.jsonl")
    ap.add_argument("--out", default="results/h8r_analysis.json")
    ap.add_argument("--tables", default="docs/h8r_tables.md")
    ap.add_argument("--export", default="results/h8r_export")
    a = ap.parse_args(argv)
    cl, gp = load(a.claude), load(a.gpt)
    if not cl:
        print("no H8-R Claude session files: H8-R has not been run.")
        return 1
    res = A.analyze(cl, gp)
    (ROOT / a.out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    (ROOT / a.tables).write_text(tables(res), encoding="utf-8")
    d = ROOT / a.export
    d.mkdir(parents=True, exist_ok=True)
    rows = tidy(A.restrict(cl), "claude") + tidy(A.restrict(gp), "gpt_astra")
    with open(d / "h8r_calls.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) + ["error_type"])
        w.writeheader()
        for r in rows:
            w.writerow({**r, "error_type": error_type(r)})
    for m, r in res["per_model"].items():
        print(m, {k: (round(v["mean"], 3) if v["mean"] is not None else None, v["decision"]) for k, v in r["primary"].items()})
    print("wrote", a.out, a.tables, d / "h8r_calls.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
