"""Matched Claude-GPT comparison on the same 24 H6 families (EXPLORATORY).

    python scripts/h6_part1_compare.py [--out results/h6_part1_compare.json]

Not part of the pre-registered decisions. The only pre-registered
between-model test is the heterogeneity of the H6a effect, which
``eh h6-analyze`` already computes (``across_models.heterogeneity_of_H6a_effect``).
The contrasts here re-use the frozen metric code without modification:
``rich.h5_analysis.tidy``/``family_metric``/``diff`` and the frozen
``rich.h1_analysis._summary`` (family sign-flip + family bootstrap, seed 0).
No new method, baseline or metric is introduced: all contrasts are built
from the six frozen methods (S0, U, C, E, A1, PAER) and J_M.

Unit of inference: the family (paired across models: the same family under
the same prompt bytes for both models). The probes within a family are never
treated as independent.

Contrasts, per family f, claude minus gpt_astra:
  S0 level         J_M(S0)                       deficit size
  H6a effect       J_M(PAER) - J_M(S0)           (= frozen heterogeneity test)
  ledger           J_M(PAER) - J_M(A1)           what the evidence ledger adds
  hint gap         J_M(PAER) - J_M(E)            what PAER adds over a one-paragraph hint
  instructions     J_M(A1) - J_M(S0)             what PAER's instructions without the ledger recover
  hint             J_M(E) - J_M(S0)
Holm over these six (exploratory family). Each is also given within the
new_structure (6) and new_surface (18) blocks, descriptively.

Caveat stated in the output: a model at ceiling (J_M = 1 for both PAER and A1)
has a ledger contribution of exactly 0 by construction; a between-model
difference then partly reflects where the other model's A1 falls short.
"""

from __future__ import annotations

import argparse
import glob
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich.h1_analysis import _summary          # noqa: E402
from epistemic_hysteresis.rich.h34_analysis import holm             # noqa: E402
from epistemic_hysteresis.rich.h5_analysis import diff, family_metric, tidy   # noqa: E402
from epistemic_hysteresis.rich.h6_analysis import load_jsonl         # noqa: E402
from epistemic_hysteresis.rich.h6_design import load_families        # noqa: E402

CONTRASTS = {  # name: (a, b) -> J_M(a) - J_M(b); b None -> level of a
    "S0_level": ("S0", None),
    "H6a_effect_PAER_minus_S0": ("PAER", "S0"),
    "ledger_PAER_minus_A1": ("PAER", "A1"),
    "hint_gap_PAER_minus_E": ("PAER", "E"),
    "instructions_A1_minus_S0": ("A1", "S0"),
    "hint_E_minus_S0": ("E", "S0"),
}


def per_family(rows, ids, a, b):
    if b is None:
        return [family_metric(rows, f, a, "J_M") for f in ids]
    return diff(rows, ids, "J_M", a, b)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="claude=results/h6_single_claude_s*_sessions.jsonl")
    ap.add_argument("--b", default="gpt_astra=results/h6_single_gpt_astra_s*_sessions.jsonl")
    ap.add_argument("--out", default="results/h6_part1_compare.json")
    a = ap.parse_args(argv)
    fams = {f["family_id"]: f for f in load_families()}
    models = {}
    for spec in (a.a, a.b):
        slot, pat = spec.split("=", 1)
        files = sorted(glob.glob(str(ROOT / pat)))
        if not files:
            print(f"no sessions for {slot}: {pat}")
            return 1
        models[slot] = [r for r in tidy(load_jsonl(files), fams) if r["family"] in fams]
    (ma, ra), (mb, rb) = models.items()
    ids = sorted(set(r["family"] for r in ra) & set(r["family"] for r in rb))
    blocks = {"all": ids, **{b: [f for f in ids if fams[f]["block"] == b] for b in ("new_structure", "new_surface")}}
    out = {"note": "EXPLORATORY, not pre-registered; family-paired; frozen metric code; Holm over the six "
                   "between-model contrasts (all families).",
           "models": [ma, mb], "n_families": len(ids), "per_model": {}, "between_models": {}, "per_family": {}}
    for slot, rows in models.items():
        out["per_model"][slot] = {
            blk: {name: _summary(per_family(rows, fi, x, y)) for name, (x, y) in CONTRASTS.items()}
            for blk, fi in blocks.items()}
        led = out["per_model"][slot]["all"]
        eff = led["H6a_effect_PAER_minus_S0"]["mean"]
        out["per_model"][slot]["ledger_share_of_H6a_effect"] = (
            None if not eff else led["ledger_PAER_minus_A1"]["mean"] / eff)
    for blk, fi in blocks.items():
        res = {}
        for name, (x, y) in CONTRASTS.items():
            da, db = per_family(ra, fi, x, y), per_family(rb, fi, x, y)
            res[name] = _summary([None if p is None or q is None else p - q for p, q in zip(da, db)])
        if blk == "all":
            adj = holm({k: v["p_signflip_two_sided"] for k, v in res.items()})
            res = {k: {**v, "p_holm": adj[k]} for k, v in res.items()}
        out["between_models"][f"{ma}_minus_{mb}"] = out["between_models"].get(f"{ma}_minus_{mb}", {})
        out["between_models"][f"{ma}_minus_{mb}"][blk] = res
    for f in ids:
        out["per_family"][f] = {"block": fams[f]["block"], "reports": fams[f]["reports"],
                                **{slot: {m: family_metric(rows, f, m, "J_M")
                                          for m in ("S0", "U", "C", "E", "A1", "PAER")}
                                   for slot, rows in models.items()}}
    ceil = {slot: sum(1 for f in ids if out["per_family"][f][slot]["A1"] == 1.0
                      and out["per_family"][f][slot]["PAER"] == 1.0) for slot in models}
    out["ceiling_families_PAER_and_A1_equal_1"] = ceil
    out["caveat"] = ("Where a model has PAER = A1 = 1 in a family its ledger contribution is 0 by construction; "
                     "a between-model difference in the ledger contrast then reflects the other model's A1 "
                     "shortfall. Harness, hidden reasoning and sampling differ between the models (Claude Code vs "
                     "Codex CLI), so differences are descriptive of these access conditions, not of the models alone.")
    Path(ROOT / a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    bm = out["between_models"][f"{ma}_minus_{mb}"]["all"]
    for k, v in bm.items():
        lo, hi = v["ci95_item_bootstrap"]
        print(f"{ma}-{mb} {k}: {v['mean']:+.3f} [{lo:+.3f}, {hi:+.3f}] p={v['p_signflip_two_sided']:.4f} "
              f"p_holm={v['p_holm']:.4f}")
    for slot in models:
        print(slot, "ledger share of H6a effect:", out["per_model"][slot]["ledger_share_of_H6a_effect"])
    print("ceiling families:", ceil)
    return 0


if __name__ == "__main__":
    sys.exit(main())
