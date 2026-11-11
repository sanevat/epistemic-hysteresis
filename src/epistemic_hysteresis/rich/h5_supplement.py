"""H5 Stage B supplementary report (written AFTER the confirmatory run).

Nothing here changes a pre-registered decision: those come only from
``rich/h5_analysis.py`` (frozen at 2f7d0b6). This module adds reporting detail
(per-family tables, effect sizes, a global Holm adjustment) and robustness /
sensitivity analyses. Everything not named in ``docs/h5_preregistration.md`` is
labelled ``post_hoc``.

    python -m epistemic_hysteresis.rich.h5_supplement
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path as FsPath

from .h1_analysis import _boot, _signflip, _summary
from .h34_analysis import holm, load_families
from .h5_analysis import ABLATIONS, FULL_METHODS, diff, family_metric, load_split, tidy

PREFIXES = ("results/h5_test_smoke", "results/h5_test", "results/h5_test_r2")
H4 = ("results/h3_h4_smoke_sessions.jsonl", "results/h3_h4_main_sessions.jsonl")
CONTRASTS = [("H5a", "PAER", "S0"), ("H5b_U", "PAER", "U"), ("H5b_C", "PAER", "C")] + \
            [(f"abl_{k}", "PAER", k) for k in ABLATIONS]
METRICS = ("J_M", "J_D", "J_K", "ACC", "FALSE_UNKNOWN", "UNJUST_DEF")


def _rd(path):
    return [json.loads(l) for l in FsPath(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def effect(d):
    d = [x for x in d if x is not None]
    sd = statistics.stdev(d) if len(d) > 1 else None
    return {**_summary(d), "sd_family": sd, "se": None if sd is None else sd / len(d) ** 0.5,
            "cohen_dz": None if not sd else statistics.fmean(d) / sd,
            "families_positive_zero_negative": [sum(x > 1e-12 for x in d), sum(abs(x) <= 1e-12 for x in d),
                                                sum(x < -1e-12 for x in d)],
            "min": min(d), "max": max(d), "median": statistics.median(d),
            "p_floor_exact": 2 / 2 ** len(d)}


def contrasts(rows, ids):
    return {name: effect(diff(rows, ids, "J_M", a, b)) for name, a, b in CONTRASTS}


def main() -> None:
    fams = load_families()
    ids = sorted(load_split()["test"])
    sessions = [s for p in PREFIXES for s in _rd(f"{p}_sessions.jsonl")]
    raw = [r for p in PREFIXES for r in _rd(f"{p}_raw.jsonl")]
    rows = tidy(sessions, fams, raw)
    order = {s["conversation"]: i for i, s in enumerate(sessions)}
    for r, s in zip(rows, sessions):          # one probe per conversation in H5
        r["index"] = order[s["conversation"]]
        r["conversation"] = s["conversation"]
    assert len(rows) == len(sessions) == 2304
    methods = list(FULL_METHODS) + list(ABLATIONS)
    out = {"_README": "Supplementary to results/h5_test_analysis.json. Pre-registered decisions are NOT changed "
                      "here. Blocks marked post_hoc were not pre-registered.",
           "n_responses": len(rows), "n_valid": sum(r["valid"] for r in rows)}

    # ---- per-family table (pre-registered metrics, reporting detail) -------- #
    out["per_family"] = {
        f: {"reports": fams[f]["reports"], "prior_exposure": fams[f].get("prior_exposure") or [],
            **{m: {n: family_metric(rows, f, m, n) for n in (METRICS if m in FULL_METHODS else ("J_M",))}
               for m in methods},
            "attrib_Mm": {m: statistics.fmean(r["attrib"] for r in rows if r["valid"] and r["family"] == f
                                              and r["method"] == m and r["cell"] == "value:Mm")
                          for m in methods},
            "n_valid_licM": {m: sum(r["valid"] and r["family"] == f and r["method"] == m
                                    and r["cell"] in ("value:Mp", "value:Mm") for r in rows) for m in methods}}
        for f in ids}
    out["per_method_family_mean_sd"] = {
        m: {n: (lambda v: {"mean": statistics.fmean(v), "sd": statistics.stdev(v), "min": min(v), "max": max(v),
                           "ci95_family_bootstrap": _boot(v)})(
            [family_metric(rows, f, m, n) for f in ids])
            for n in (METRICS if m in FULL_METHODS else ("J_M",))} for m in methods}

    # ---- effect sizes + adjusted p ------------------------------------------ #
    con = contrasts(rows, ids)
    p = {k: v["p_signflip_two_sided"] for k, v in con.items()}
    pre = {"H5a": p["H5a"], "H5b_U": p["H5b_U"], "H5b_C": p["H5b_C"],
           **holm({k: p[k] for k in p if k.startswith("abl_")})}
    glob = holm(p)
    out["J_M_contrasts"] = {k: {**v, "p_preregistered_procedure": pre[k], "p_holm_all_7_contrasts_post_hoc": glob[k]}
                            for k, v in con.items()}
    out["J_M_contrasts"]["_note"] = (
        "p_preregistered_procedure: H5a unadjusted (single primary); H5b gated behind H5a and intersection-union "
        "(unadjusted, both must hold; the IU p-value is the max of the two); ablations Holm over A1-A4. "
        "p_holm_all_7_contrasts_post_hoc: a stricter global Holm over all seven J_M contrasts. Exact sign-flip "
        "p-floor with 12 families is 2/4096 = 0.000488.")
    out["H5b_intersection_union_p"] = max(p["H5b_U"], p["H5b_C"])
    gp = {n: _summary(diff(rows, ids, n, "PAER", "S0"))["p_signflip_two_sided"]
          for n in ("J_D", "J_K", "ACC", "FALSE_UNKNOWN", "UNJUST_DEF")}
    out["guardrails_PAER_minus_S0"] = {n: {**effect(diff(rows, ids, n, "PAER", "S0")), "p_holm_5_guardrails_post_hoc": h}
                                       for n, h in holm(gp).items()}
    out["simple_methods_all_metrics_vs_S0_post_hoc"] = {
        m: {n: effect(diff(rows, ids, n, m, "S0")) for n in METRICS} for m in ("U", "C")}
    out["ablations_pairwise_post_hoc"] = {
        f"{a}_minus_{b}": effect(diff(rows, ids, "J_M", a, b))
        for i, a in enumerate(ABLATIONS) for b in ABLATIONS[i + 1:]}

    # ---- robustness ---------------------------------------------------------- #
    rob = {}
    # leave-one-family-out
    loo = {}
    for name, a, b in CONTRASTS:
        res = []
        for f in ids:
            s = _summary(diff(rows, [x for x in ids if x != f], "J_M", a, b))
            res.append((s["mean"], s["ci95_item_bootstrap"][0], s["p_signflip_two_sided"]))
        loo[name] = {"mean_range": [min(r[0] for r in res), max(r[0] for r in res)],
                     "min_ci_lower": min(r[1] for r in res), "max_p": max(r[2] for r in res),
                     "p_floor_11_families": 2 / 2 ** 11}
    rob["leave_one_family_out_post_hoc"] = loo
    # worst-case imputation of the three failed calls (D1), against PAER
    imp = [dict(r) for r in rows]
    for r in imp:
        if not r["valid"]:
            r["valid"] = True
            if r["method"] == "PAER":      # PAER Mm: impute an over-attribution
                r.update(attrib=1, err=1, unknown=0)
            else:                           # ablation Mp: impute a correct attribution
                r.update(attrib=1, err=0, unknown=0)
    rob["worst_case_imputation_of_3_failed_calls_post_hoc"] = {
        "rule": "PAER value:Mm failure imputed as over-attribution; A1/A4 value:Mp failures imputed as correct",
        "PAER_J_M": statistics.fmean(family_metric(imp, f, "PAER", "J_M") for f in ids),
        **{k: {x: v[x] for x in ("mean", "ci95_item_bootstrap", "p_signflip_two_sided")}
           for k, v in contrasts(imp, ids).items()}}
    # replicate halves (replicates are unseeded labels; a split-half stability check)
    for lab, keep in (("replicates_0_1", (0, 1)), ("replicates_2_3", (2, 3))):
        sub = [r for r in rows if r["rep"] in keep]
        rob[f"split_half_{lab}_post_hoc"] = {k: {x: v[x] for x in ("mean", "ci95_item_bootstrap", "p_signflip_two_sided")}
                                             for k, v in contrasts(sub, ids).items()}
    # before / after the usage-limit interruption (D1), and schedule quarters
    rob["segments_post_hoc"] = {}
    for lab, lo, hi in (("segment1_before_interruption_idx_0_1665", 0, 1666), ("segment2_after_idx_1666_2303", 1666, 2304),
                        ("quarter1", 0, 576), ("quarter2", 576, 1152), ("quarter3", 1152, 1728), ("quarter4", 1728, 2304)):
        sub = [r for r in rows if lo <= r["index"] < hi and r["valid"]]
        rob["segments_post_hoc"][lab] = {
            m: {"n_Mm": sum(r["method"] == m and r["cell"] == "value:Mm" for r in sub),
                "attrib_Mm": (lambda v: statistics.fmean(v) if v else None)(
                    [r["attrib"] for r in sub if r["method"] == m and r["cell"] == "value:Mm"]),
                "attrib_Mp": (lambda v: statistics.fmean(v) if v else None)(
                    [r["attrib"] for r in sub if r["method"] == m and r["cell"] == "value:Mp"])}
            for m in methods}
    # bootstrap seed sensitivity for the CI lower bounds
    rob["bootstrap_seed_sensitivity_post_hoc"] = {
        name: {"ci_lower_range_seeds_0_9": (lambda v: [min(v), max(v)])(
            [_boot([x for x in diff(rows, ids, "J_M", a, b) if x is not None], seed=s)[0] for s in range(10)])}
        for name, a, b in CONTRASTS}
    # exposure (pre-registered, descriptive) extended to all contrasts
    unexp = [f for f in ids if not fams[f].get("prior_exposure")]
    exp_ = [f for f in ids if fams[f].get("prior_exposure")]
    rob["exposure_sensitivity"] = {
        "unexposed_families": unexp,
        "unexposed_3": {k: {x: v[x] for x in ("mean", "min", "max", "p_signflip_two_sided", "p_floor_exact")}
                        for k, v in contrasts(rows, unexp).items()},
        "exposed_9": {k: {x: v[x] for x in ("mean", "ci95_item_bootstrap", "p_signflip_two_sided")}
                      for k, v in contrasts(rows, exp_).items()}}
    # subgroups extended to all contrasts (pre-registered subgroups; descriptive)
    rob["subgroups_all_contrasts"] = {
        **{f"reports={rv}": {k: {x: v[x] for x in ("mean", "min", "max")} for k, v in
                             contrasts(rows, [f for f in ids if fams[f]["reports"] == rv]).items()}
           for rv in ("none", "value", "flag")},
        **{f"role={ro}": {k: {x: v[x] for x in ("mean", "ci95_item_bootstrap", "p_signflip_two_sided")} for k, v in
                          contrasts([r for r in rows if r["role"] == ro], ids).items()} for ro in ("A", "B")}}
    # S0 replication: contemporaneous Stage B S0 vs the H4 S0 on the same prompts
    h4 = [r for r in tidy([s for p in H4 for s in _rd(p)], fams) if r["family"] in set(ids)]
    h4_jm = [family_metric(h4, f, "S0", "J_M") for f in ids]
    b_jm = [family_metric(rows, f, "S0", "J_M") for f in ids]
    rob["S0_replication_vs_H4_post_hoc"] = {
        "H4_S0_J_M_test_families": statistics.fmean(h4_jm), "stageB_S0_J_M": statistics.fmean(b_jm),
        "stageB_minus_H4": effect([x - y for x, y in zip(b_jm, h4_jm)]),
        "PAER_minus_H4_S0": effect([family_metric(rows, f, "PAER", "J_M") - y for f, y in zip(ids, h4_jm)]),
        "note": "identical prompts, non-contemporaneous H4 reference; H4 used one replicate"}
    out["robustness"] = rob

    # ---- cost ---------------------------------------------------------------- #
    cost = {}
    s0 = [r for r in rows if r["method"] == "S0" and r["valid"]]
    jm = {m: statistics.fmean(family_metric(rows, f, m, "J_M") for f in ids) for m in methods}
    for m in methods:
        for scope, cells in (("all_cells", None), ("licM_cells_only", ("value:Mp", "value:Mm"))):
            rs = [r for r in rows if r["method"] == m and r["valid"] and (cells is None or r["cell"] in cells)]
            if not rs:
                continue
            b = [r for r in s0 if cells is None or r["cell"] in cells]
            d = {k: statistics.fmean(r[k] for r in rs) for k in ("input_tokens", "output_tokens", "thinking_tokens", "cost_usd")}
            d["n"] = len(rs)
            d["total_cost_usd"] = sum(r["cost_usd"] for r in rs)
            if m != "S0":
                d["extra_vs_S0"] = {k: d[k] - statistics.fmean(r[k] for r in b) for k in
                                    ("input_tokens", "output_tokens", "thinking_tokens", "cost_usd")}
                d["relative_cost_vs_S0"] = d["cost_usd"] / statistics.fmean(r["cost_usd"] for r in b)
                gain = jm[m] - jm["S0"]
                d["J_M_gain_vs_S0"] = gain
                d["extra_usd_per_call_per_unit_J_M_gained"] = (d["extra_vs_S0"]["cost_usd"] / gain) if gain > 0.05 else None
            cost.setdefault(m, {})[scope] = d
    cost["_note"] = ("List-equivalent cost reported by the CLI under subscription billing. input_tokens includes "
                     "cache creation + cache read (the ~21k is dominated by the CLI's own system prompt, common to "
                     "all methods). Ablations ran on licM cells only, so compare them within licM_cells_only.")
    cost["total_cost_usd_all_calls"] = sum(r.get("cost_usd", 0.0) for r in rows)
    out["cost"] = cost

    FsPath("results/h5_test_supplement.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print("wrote results/h5_test_supplement.json")


if __name__ == "__main__":
    main()
