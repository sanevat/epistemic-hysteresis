"""Figures for the completed single-model studies H1/H2, H4 and H5 (Claude Sonnet 5.5).

Every number is read from the frozen analysis outputs in ``results/`` or computed
from the raw session files with the frozen metric definitions. Run from the
repository root:  python paper/figure_scripts/figs_h1_h5.py
"""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict

import numpy as np

import common as K
from common import OI, METHOD_COLOR, METHOD_LABEL, plt

from epistemic_hysteresis.rich import h5_analysis as H5
from epistemic_hysteresis.rich.h34_analysis import load_families as h34_families

H5_SES = ["results/h5_test_sessions.jsonl", "results/h5_test_r2_sessions.jsonl"]
H5_METHODS = ("S0", "U", "C", "A4", "A1", "A3", "A2", "PAER")
INDEX = []


def entry(name, title, caption, sources, data, files):
    INDEX.append({"name": name, "title": title, "caption": caption, "sources": sources, "data": data,
                  "files": files})


def h5_rows():
    fams = h34_families()
    ids = H5.load_split()["test"]
    return H5.tidy(K.jsonl(H5_SES), fams), ids


# --------------------------------------------------------------------------- H1/H2
def fig_h1h2():
    a = K.jload("results/h1_h2_analysis.json")
    items = K.jload("results/h1_h2_supplementary.json")["per_item_primary_error"]
    arms = []
    for arm, lab in (("A", "A early"), ("B", "B delayed"), ("C", "C same as A"), ("D", "D recency-matched")):
        r = K.mean_ci([it[arm][0] if it[arm][1] else None for it in items])
        arms.append({"arm": arm, "label": lab, **r, "pooled_rate_frozen": a["arm_error_rates_primary"][arm]})
    con = [K.contrast_row("H1: B - A (delayed - early)", a["H1_primary_B_minus_A"], test="H1", margin=0.10),
           K.contrast_row("placebo: C - A (same history)", a["placebo_C_minus_A"], test="H1", margin=0.10),
           K.contrast_row("timing: B - D (matched recency)",
                          a["recency_decomposition"]["timing_at_matched_recency_B_minus_D"], test="H1", margin=0.10),
           K.contrast_row("recency: D - A (matched lag)",
                          a["recency_decomposition"]["recency_at_matched_lag_D_minus_A"], test="H1", margin=0.10),
           K.contrast_row("H2: stale(HO) - stale(FO)", a["H2_persistence_stale_HO_minus_FO"], test="H2", margin=0.05),
           K.contrast_row("context: any error, HO - FO", a["H2_context_any_error_HO_minus_FO"], test="H2-context",
                          margin=None)]
    d1 = K.write_csv("h1h2_arm_error", arms)
    d2 = K.write_csv("h1h2_contrasts", con)

    fig, ax = plt.subplots(1, 3, figsize=(K.FULL, 1.9), gridspec_kw={"width_ratios": [1.0, 1.35, 1.0]})
    x = np.arange(4)
    for i, r in enumerate(arms):
        ax[0].bar(i, r["mean"], color=OI["sky"] if r["arm"] != "C" else OI["grey"], width=0.62)
        ax[0].errorbar(i, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], color="k", lw=0.8)
    ax[0].set_xticks(x, [r["arm"] for r in arms])
    ax[0].set_ylim(0, 0.5)
    ax[0].set_ylabel("primary error rate")
    ax[0].set_title("Error by correction-timing arm")
    K.panel_label(ax[0], "a")
    h1 = [r for r in con if r["test"] == "H1"]
    for i, r in enumerate(h1[::-1]):
        K.errbar_h(ax[1], i, r, OI["blue"] if r["contrast"].startswith("H1") else OI["grey"])
    ax[1].axvspan(-0.10, 0.10, color=OI["green"], alpha=0.12, lw=0)
    ax[1].axvline(0, color="k", lw=0.5)
    ax[1].set_yticks(range(len(h1)), [r["contrast"] for r in h1[::-1]])
    ax[1].set_xlim(-0.2, 0.2)
    ax[1].set_xlabel("difference in primary error rate")
    ax[1].set_title("H1 contrasts (CONTRADICTED)")
    K.panel_label(ax[1], "b")
    h2 = [r for r in con if r["test"] != "H1"]
    for i, r in enumerate(h2[::-1]):
        K.errbar_h(ax[2], i, r, OI["vermillion"] if r["test"] == "H2" else OI["grey"])
    ax[2].axvspan(-0.05, 0.05, color=OI["green"], alpha=0.12, lw=0)
    ax[2].axvline(0, color="k", lw=0.5)
    ax[2].set_yticks(range(len(h2)), ["any error\nHO - FO", "stale\nHO - FO"])
    ax[2].set_xlim(-0.1, 0.35)
    ax[2].set_xlabel("difference in rate")
    ax[2].set_title("H2 persistence (CONTRADICTED)")
    K.panel_label(ax[2], "c")
    fig.tight_layout(w_pad=1.2)
    files = K.save(fig, "fig_h1h2_timing_persistence")
    entry("fig_h1h2_timing_persistence", "H1/H2: correction timing and persistence (negative results)",
          "Correction-timing experiment (Claude Sonnet 5.5, 32 items, 1,418 valid responses). "
          "(a) Error rate on the certified tie-UNKNOWN higher-order probes per arm; bars are means over items, "
          "whiskers 95% item-bootstrap CIs. Arm C repeats the history of arm A and estimates same-history "
          "variability. (b) Pre-registered H1 contrasts with the equivalence region of +/-0.10 (shaded): the "
          "delayed-minus-early difference is -0.004 [-0.067, 0.057], inside the region, so H1 is CONTRADICTED; the "
          "placebo is of the same size. (c) H2: stale higher-order minus stale first-order answers, "
          "+0.001 [0.000, 0.004], inside +/-0.05 (CONTRADICTED); higher-order questions are harder (grey), but "
          "the errors are over-attributions, not persistence of the misread value (1 stale answer in 1,418).",
          ["results/h1_h2_analysis.json", "results/h1_h2_supplementary.json"], [d1, d2], files)


# --------------------------------------------------------------------------- H4 + H5: J by depth
def fig_j_depth():
    h4 = K.jload("results/h3_h4_analysis.json")
    rows = []
    for key, name in (("H4a_J_D", "J_D"), ("H4b_J_M", "J_M"), ("H4c_J_K", "J_K")):
        rows.append({"study": "H4 (18 families)", "method": "S0", "metric": name,
                     **{k: v for k, v in zip(("mean", "lo", "hi"), [h4[key]["mean"], *h4[key]["ci95_item_bootstrap"]])},
                     "n": h4[key]["n_items"], "source": "frozen analysis"})
    pf = K.jload("results/h5_test_supplement.json")["per_family"]
    for m in ("S0", "U", "C", "PAER"):
        for name in ("J_D", "J_M", "J_K"):
            r = K.mean_ci([pf[f][m].get(name) for f in pf])
            rows.append({"study": "H5 test (12 families)", "method": m, "metric": name, **r,
                         "source": "per-family values, frozen definitions"})
    d = K.write_csv("j_by_depth_h4_h5", rows)
    fig, axes = plt.subplots(1, 2, figsize=(K.FULL, 2.0), sharey=True, gridspec_kw={"width_ratios": [1, 2.4]})
    metrics = [("J_D", "J_D\ndepth 2"), ("J_M", "J_M\ndepth 3"), ("J_K", "J_K\nretraction")]
    for ax, study, methods in ((axes[0], "H4 (18 families)", ["S0"]), (axes[1], "H5 test (12 families)",
                                                                       ["S0", "U", "C", "PAER"])):
        w = 0.8 / len(methods)
        for j, m in enumerate(methods):
            for i, (mt, _) in enumerate(metrics):
                r = next(x for x in rows if x["study"] == study and x["method"] == m and x["metric"] == mt)
                xx = i + (j - (len(methods) - 1) / 2) * w
                ax.bar(xx, r["mean"], width=w * 0.9, color=METHOD_COLOR[m],
                       label=METHOD_LABEL[m] if i == 0 else None)
                ax.errorbar(xx, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], color="k", lw=0.7,
                            capsize=1.5)
        ax.set_xticks(range(3), [l for _, l in metrics])
        ax.axhline(1, color="k", lw=0.5, ls=":")
        ax.set_title(study)
        ax.set_ylim(0, 1.08)
    axes[0].set_ylabel("discrimination J (oracle = 1)")
    axes[1].legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.36))
    K.panel_label(axes[0], "a")
    K.panel_label(axes[1], "b")
    fig.tight_layout()
    files = K.save(fig, "fig_j_by_depth")
    entry("fig_j_by_depth", "Discrimination at depth 2 (J_D), depth 3 (J_M) and for retractions (J_K)",
          "Discrimination J = P(attribute the true value | licensed) - P(attribute it | unlicensed), per family, for "
          "Claude Sonnet 5.5. The dotted line is the epistemic oracle (J = 1). (a) H4, standard prompting, "
          "18 families: acknowledgment reasoning is near the oracle at depth 2 (J_D = 0.83) and for retractions "
          "(J_K = 1.00) but collapses at depth 3 (J_M = 0.16). (b) H5 held-out test families (12): the frozen "
          "simple prompts (U, C) do not repair J_M; PAER reaches 1.00 on all three. The two panels use different "
          "family sets and are not pooled. Whiskers: 95% family-bootstrap CIs.",
          ["results/h3_h4_analysis.json", "results/h5_test_supplement.json"], [d], files)


# --------------------------------------------------------------------------- H5 methods + cells
def fig_h5_methods():
    pf = K.jload("results/h5_test_supplement.json")["per_family"]
    rows, cell_rows = [], []
    t, ids = h5_rows()
    for m in H5_METHODS:
        vals = [pf[f][m].get("J_M") for f in pf]
        rows.append({"method": m, **K.mean_ci(vals), **{f"fam_{i}": v for i, v in enumerate(vals)}})
        for cell in ("value:Mp", "value:Mm"):
            per = [H5._m(t, f, m, lambda r, c=cell: r["cell"] == c and "licM" in r["classes"], "attrib") for f in ids]
            cell_rows.append({"method": m, "cell": cell, **K.mean_ci(per)})
    d1 = K.write_csv("h5_jm_by_method", rows)
    d2 = K.write_csv("h5_attribution_by_cell", cell_rows)
    fig, ax = plt.subplots(1, 2, figsize=(K.FULL, 2.1), gridspec_kw={"width_ratios": [1.25, 1]})
    rng = np.random.default_rng(0)
    for i, r in enumerate(rows):
        fv = [r[f"fam_{k}"] for k in range(12) if r.get(f"fam_{k}") is not None]
        ax[0].scatter(i + rng.uniform(-0.18, 0.18, len(fv)), fv, s=6, color=METHOD_COLOR[r["method"]], alpha=0.45,
                      lw=0, zorder=2)
        ax[0].errorbar(i, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], fmt="D", ms=4,
                       color="k" if r["method"] != "PAER" else OI["vermillion"], lw=1, zorder=3)
    ax[0].set_xticks(range(len(rows)), [r["method"] for r in rows])
    ax[0].axvline(2.5, color=OI["grey"], lw=0.5, ls="--")
    ax[0].text(1, 1.06, "full methods", ha="center", fontsize=6.5, color=OI["grey"])
    ax[0].text(5, 1.06, "ablations (licM only)", ha="center", fontsize=6.5, color=OI["grey"])
    ax[0].set_ylim(-0.05, 1.12)
    ax[0].set_ylabel("J_M (depth-3 discrimination)")
    ax[0].set_title("J_M by method (dots: 12 families)")
    K.panel_label(ax[0], "a")
    for j, cell in enumerate(("value:Mp", "value:Mm")):
        for i, m in enumerate(H5_METHODS):
            r = next(x for x in cell_rows if x["method"] == m and x["cell"] == cell)
            xx = i + (j - 0.5) * 0.38
            ax[1].bar(xx, r["mean"], width=0.36, color=OI["green"] if cell == "value:Mp" else OI["vermillion"],
                      label=("Mp (licensed)" if cell == "value:Mp"
                             else "Mm (unlicensed; target UNKNOWN)") if i == 0 else None)
            ax[1].errorbar(xx, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], color="k", lw=0.6,
                           capsize=1)
    ax[1].set_xticks(range(len(H5_METHODS)), H5_METHODS)
    ax[1].set_ylim(0, 1.32)
    ax[1].set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax[1].set_ylabel("P(attributes the true value)")
    ax[1].set_title("Attribution by cell")
    ax[1].legend(loc="upper center", ncol=2, fontsize=6, bbox_to_anchor=(0.5, 1.02))
    K.panel_label(ax[1], "b")
    fig.tight_layout()
    files = K.save(fig, "fig_h5_methods_jm")
    entry("fig_h5_methods_jm", "H5: depth-3 discrimination by method and where the errors are",
          "H5 confirmatory test (Claude Sonnet 5.5, 12 held-out families, 2,301 valid responses). (a) J_M per "
          "method: family means (diamonds) with 95% family-bootstrap CIs; small dots are the 12 family values. "
          "PAER reaches 1.00 in every family; A1-A4 are ablations of PAER (run on the licM cells only). "
          "(b) Rate of attributing the corrected value in the licensed cell (Mp) and in the cell where the "
          "confirmation is missing (Mm, correct answer UNKNOWN). Every method is at ceiling on Mp; methods differ "
          "only in over-attribution on Mm (S0 84%, PAER 0%).",
          ["results/h5_test_supplement.json", "results/h5_test_sessions.jsonl", "results/h5_test_r2_sessions.jsonl"],
          [d1, d2], files)


# --------------------------------------------------------------------------- H5 effects + ablations + guardrails
def fig_h5_effects():
    a = K.jload("results/h5_test_analysis.json")
    sec = a["secondary"]
    rows = [K.contrast_row("H5a: PAER - S0", a["H5a_PAER_minus_S0_J_M"], group="primary"),
            K.contrast_row("H5b: PAER - U", a["H5b_PAER_minus_U_J_M"], group="key secondary"),
            K.contrast_row("H5b: PAER - C", a["H5b_PAER_minus_C_J_M"], group="key secondary"),
            K.contrast_row("U - S0", sec["U_minus_S0_J_M"], group="simple prompts"),
            K.contrast_row("C - S0", sec["C_minus_S0_J_M"], group="simple prompts")]
    lab = {"A4": "A4 (reasoning instructions)", "A1": "A1 (deterministic ledger)",
           "A3": "A3 (negative-evidence flags)", "A2": "A2 (alternative histories)"}
    for k in ("A4", "A1", "A3", "A2"):
        s = a["ablations_PAER_minus_Ak_J_M"][k]
        rows.append(K.contrast_row(f"PAER - {lab[k]}", s, group="ablation (removed component)", p_holm=s["p_holm"],
                                   decision="NECESSARY" if s["component_necessary"] else "not detected"))
    g = [K.contrast_row(f"{m} (harm = {s['harm_direction']})", s, group="guardrail PAER - S0", HARM=s["HARM"])
         for m, s in a["guardrails_PAER_minus_S0"].items()]
    d1 = K.write_csv("h5_effects_ablations", rows)
    d2 = K.write_csv("h5_guardrails", g)
    fig, ax = plt.subplots(1, 2, figsize=(K.FULL, 2.6), gridspec_kw={"width_ratios": [1.5, 1]})
    col = {"primary": OI["vermillion"], "key secondary": OI["blue"], "simple prompts": OI["grey"],
           "ablation (removed component)": OI["green"]}
    for i, r in enumerate(rows[::-1]):
        K.errbar_h(ax[0], i, r, col[r["group"]])
        txt = f"{r['mean']:+.2f}"
        if "p_holm" in r:
            txt += f"  p_Holm={r['p_holm']:.3f}"
        ax[0].text(1.17, i, txt, va="center", fontsize=6.2)
    ax[0].axvspan(-0.20, 0.20, color=OI["green"], alpha=0.10, lw=0)
    ax[0].axvline(0, color="k", lw=0.5)
    ax[0].set_yticks(range(len(rows)), [r["contrast"] for r in rows[::-1]])
    ax[0].set_xlim(-0.3, 1.15)
    ax[0].set_xlabel("difference in J_M (95% family-bootstrap CI)")
    ax[0].set_title("Contrasts and ablations")
    for gname, c in col.items():
        ax[0].plot([], [], "o", color=c, label=gname, ms=3)
    ax[0].legend(loc="upper center", bbox_to_anchor=(0.35, -0.2), ncol=4, fontsize=6)
    K.panel_label(ax[0], "a")
    for i, r in enumerate(g[::-1]):
        K.errbar_h(ax[1], i, r, OI["blue"])
    ax[1].axvspan(-0.20, 0.20, color=OI["green"], alpha=0.10, lw=0)
    ax[1].axvline(0, color="k", lw=0.5)
    ax[1].set_yticks(range(len(g)), [r["contrast"] for r in g[::-1]])
    ax[1].set_xlim(-0.45, 0.45)
    ax[1].set_xticks([-0.4, -0.2, 0, 0.2, 0.4], ["-0.4", "", "0", "", "0.4"])
    ax[1].set_xlabel("PAER - S0")
    ax[1].set_title("Guardrails (no HARM)")
    K.panel_label(ax[1], "b")
    fig.tight_layout()
    files = K.save(fig, "fig_h5_effects_ablations")
    entry("fig_h5_effects_ablations", "H5: PAER effects, ablations and guardrails with CIs",
          "Pre-registered H5 contrasts on J_M (Claude Sonnet 5.5, 12 test families), read from the frozen "
          "analysis. Points: family-mean differences; whiskers: 95% family-bootstrap CIs; shaded: the +/-0.20 "
          "equivalence margin. (a) H5a PAER - S0 = +0.84 [0.73, 0.95] and H5b PAER - U, PAER - C (all exact "
          "sign-flip p = 0.00049, the floor for 12 families); the simple prompts do not differ from S0. "
          "Ablations: PAER minus the variant that removes one component; Holm-adjusted p shown. The reasoning "
          "instructions (A4), the deterministic ledger (A1) and the negative-evidence flags (A3) are NECESSARY; "
          "the A3 decision is fragile (it depends on one response); A2 (+0.08) is not detected and is "
          "under-powered, not shown to be unnecessary. (b) Guardrails, PAER - S0: no harm on any metric; "
          "ACC improves and unjustified definite answers decrease.",
          ["results/h5_test_analysis.json"], [d1, d2], files)


# --------------------------------------------------------------------------- per-family heatmap
def heatmap(ax, fams, methods, val, title, cmap="cividis"):
    M = np.array([[np.nan if val(f, m) is None else val(f, m) for m in methods] for f in fams])
    im = ax.imshow(M, vmin=0, vmax=1, cmap=cmap, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if not np.isnan(M[i, j]):
                ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=5.2,
                        color="white" if M[i, j] < 0.55 else "black")
    ax.set_xticks(range(len(methods)), methods)
    ax.set_title(title)
    return im


def fig_h5_family():
    pf = K.jload("results/h5_test_supplement.json")["per_family"]
    fams = sorted(pf)
    rows = [{"family": f, "reports": pf[f]["reports"], **{m: pf[f][m].get("J_M") for m in H5_METHODS}} for f in fams]
    d = K.write_csv("h5_jm_per_family", rows)
    fig, ax = plt.subplots(figsize=(K.COL + 0.4, 3.0))
    im = heatmap(ax, fams, list(H5_METHODS), lambda f, m: pf[f][m].get("J_M"), "J_M per family (H5 test)")
    ax.set_yticks(range(len(fams)), [f.replace("H34_", "") for f in fams], fontsize=5.5)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("J_M", fontsize=7)
    cb.ax.tick_params(labelsize=6)
    fig.tight_layout()
    files = K.save(fig, "fig_h5_family_heatmap")
    entry("fig_h5_family_heatmap", "H5: per-family robustness of J_M",
          "J_M for every held-out test family (rows; formal structure code) and method (columns), Claude Sonnet "
          "5.5. PAER is 1.00 in all 12 families; S0, U and C are at or near 0 in most families, so the mean "
          "effect is not carried by a few families. Colour scale is perceptually uniform (cividis).",
          ["results/h5_test_supplement.json"], [d], files)


# --------------------------------------------------------------------------- error distributions
def fig_errors():
    h5 = K.jload("results/h5_test_analysis.json")["secondary"]["error_types"]
    h4 = K.jload("results/h3_h4_analysis.json")["secondary"]["error_types_by_cell"]
    h12 = K.jload("results/h1_h2_supplementary.json")["distributions"]
    rows = []
    for cell in ("value:Dm", "value:Mm"):
        c = h4.get(cell, {})
        rows.append({"study": "H4", "condition": f"S0 {cell}", **c})
    for m in H5_METHODS:
        c = h5.get(f"{m}|value:Mm", {})
        rows.append({"study": "H5", "condition": f"{m} value:Mm", **c})
    d = K.write_csv("error_outcomes_by_condition", rows)
    cats = sorted({k for r in rows for k in r if k not in ("study", "condition")},
                  key=lambda k: ["correct", "over_attribution", "false_unknown", "stale", "other"].index(k)
                  if k in ["correct", "over_attribution", "false_unknown", "stale", "other"] else 9)
    colors = {"correct": OI["green"], "over_attribution": OI["vermillion"], "false_unknown": OI["sky"],
              "stale": OI["purple"], "other": OI["grey"]}
    fig, ax = plt.subplots(figsize=(K.COL + 0.6, 2.4))
    for i, r in enumerate(rows):
        n = sum(r.get(c, 0) for c in cats)
        left = 0
        for c in cats:
            v = r.get(c, 0) / n if n else 0
            ax.barh(i, v, left=left, color=colors.get(c, OI["grey"]), height=0.7, label=c.replace("_", "-"))
            left += v
        ax.text(1.01, i, f"n={n}", va="center", fontsize=5.8)
    h, l = ax.get_legend_handles_labels()
    seen = dict(zip(l, h))
    ax.legend(seen.values(), seen.keys(), loc="upper center", bbox_to_anchor=(0.45, -0.18), ncol=4)
    ax.set_yticks(range(len(rows)), [f"{r['study']}  {r['condition']}" for r in rows], fontsize=6)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of valid responses (pooled; descriptive)")
    ax.set_title("Outcomes in the unlicensed cells (target UNKNOWN)")
    fig.tight_layout()
    files = K.save(fig, "fig_error_outcomes")
    stale = h12["primary"] if isinstance(h12.get("primary"), dict) else None
    entry("fig_error_outcomes", "Over-attribution dominates the errors",
          "Outcome of every valid response in the cells whose correct answer is UNKNOWN: the broken delivery chain "
          "(value:Dm) and the broken confirmation chain (value:Mm) in H4 (standard prompting, 18 families), and "
          "value:Mm for each method in H5 (12 test families). Over-attribution = answering the corrected value "
          "although it is not licensed. Shares are pooled counts over responses and are DESCRIPTIVE only (responses "
          "are not independent; inference is in the family-level figures). Across H1-H5 no response returned the "
          "misread value in these cells; H1/H2 found 1 stale answer in 1,418.",
          ["results/h3_h4_analysis.json", "results/h5_test_analysis.json", "results/h1_h2_supplementary.json"],
          [d], files)


# --------------------------------------------------------------------------- accuracy by depth
def fig_depth():
    out = []
    # H1/H2: unit = item; all four arms pooled within item (H1 showed no arm effect)
    ses = K.jsonl(["results/h1_h2_main_sessions.jsonl", "results/h1_h2_main2_sessions.jsonl",
                   "results/h1_h2_main3_sessions.jsonl"])
    acc = defaultdict(list)
    for s in ses:
        for p in s["probes"]:
            if p["parse_status"] not in ("value", "unknown"):
                continue
            tt = "UNKNOWN target" if p["target"] == "UNKNOWN" else "definite target"
            acc[(p["depth"], tt, s["item"])].append(int(p["answer"] == p["target"]))
    for depth in (1, 2, 3):
        for tt in ("definite target", "UNKNOWN target"):
            per = [statistics.fmean(v) for (d, t, _), v in acc.items() if d == depth and t == tt]
            if per:
                out.append({"study": "H1/H2", "method": "S0", "depth": depth, "target": tt, **K.mean_ci(per)})
    # H4 / H5: unit = family
    for study, files, mset in (("H4", ["results/h3_h4_main_sessions.jsonl"], ("S0",)),
                               ("H5", H5_SES, ("S0", "PAER"))):
        acc = defaultdict(list)
        for s in K.jsonl(files):
            fam = s["item"].split("__")[0]
            m = s.get("method") or "S0"
            if m not in mset:
                continue
            for p in s["probes"]:
                if p["parse_status"] not in ("value", "unknown"):
                    continue
                tt = "UNKNOWN target" if p["target"] == "UNKNOWN" else "definite target"
                acc[(m, p["depth"], tt, fam)].append(int(p["answer"] == p["target"]))
        for m in mset:
            for depth in (2, 3):
                for tt in ("definite target", "UNKNOWN target"):
                    per = [statistics.fmean(v) for (mm, d, t, _), v in acc.items() if mm == m and d == depth and t == tt]
                    if per:
                        out.append({"study": study, "method": m, "depth": depth, "target": tt, **K.mean_ci(per)})
    d = K.write_csv("accuracy_by_depth", out)
    fig, axes = plt.subplots(1, 2, figsize=(K.FULL, 2.0), sharey=True)
    series = [("H1/H2", "S0", OI["sky"], "o"), ("H4", "S0", OI["blue"], "s"), ("H5", "S0", OI["grey"], "^"),
              ("H5", "PAER", OI["black"], "D")]
    for ax, tt in zip(axes, ("definite target", "UNKNOWN target")):
        for k, (st, m, c, mk) in enumerate(series):
            pts = sorted((r for r in out if r["study"] == st and r["method"] == m and r["target"] == tt),
                         key=lambda r: r["depth"])
            if not pts:
                continue
            xs = [r["depth"] + (k - 1.5) * 0.07 for r in pts]
            ax.errorbar(xs, [r["mean"] for r in pts], yerr=[[r["mean"] - r["lo"] for r in pts],
                                                            [r["hi"] - r["mean"] for r in pts]],
                        fmt=mk + "-", color=c, ms=3.5, lw=0.9, label=f"{st} {m}")
        ax.set_xticks([1, 2, 3], ["depth 1", "depth 2", "depth 3"])
        ax.set_title("Probes whose target is a definite value" if tt == "definite target"
                     else "Probes whose target is UNKNOWN")
        ax.set_ylim(0, 1.05)
    axes[0].set_ylabel("accuracy (unit mean)")
    axes[1].legend(loc="lower left")
    K.panel_label(axes[0], "a")
    K.panel_label(axes[1], "b")
    fig.tight_layout()
    files = K.save(fig, "fig_accuracy_by_depth")
    entry("fig_accuracy_by_depth", "Accuracy by belief depth, split by target type",
          "Accuracy of Claude Sonnet 5.5 by nesting depth of the probe (1 = A's belief, 2 = A's belief about B's "
          "belief, 3 = one level more). (a) Probes whose correct answer is a definite value; (b) probes whose "
          "correct answer is UNKNOWN. Unit means with 95% bootstrap CIs over items (H1/H2, 32 items, the four "
          "timing arms pooled within item) or families (H4: 18; H5: 12). Accuracy on definite targets stays at "
          "ceiling; the deficit is confined to UNKNOWN targets and grows with depth under standard prompting, "
          "and PAER removes it. Studies differ in items, cells and probe mix and are shown side by side, not "
          "pooled; depth 1 exists only in H1/H2.",
          ["results/h1_h2_main*_sessions.jsonl", "results/h3_h4_main_sessions.jsonl", *H5_SES], [d], files)


# --------------------------------------------------------------------------- cost
def fig_cost():
    c = K.jload("results/h5_test_supplement.json")["cost"]
    rows = []
    for m in H5_METHODS:
        x = c[m].get("licM_cells_only") or c[m]
        rows.append({"study": "H5", "method": m, "cells": "licM", "input_tokens": x["input_tokens"],
                     "output_tokens": x["output_tokens"], "thinking_tokens": x.get("thinking_tokens"),
                     "cost_usd_list_equiv": x["cost_usd"], "n_calls": x["n"]})
    d = K.write_csv("h5_cost_by_method", rows)
    fig, ax = plt.subplots(1, 2, figsize=(K.FULL, 1.9))
    x = np.arange(len(rows))
    ax[0].bar(x - 0.2, [r["output_tokens"] for r in rows], width=0.4, color=OI["blue"], label="output tokens")
    ax[0].bar(x + 0.2, [r["thinking_tokens"] for r in rows], width=0.4, color=OI["sky"], label="of which thinking")
    ax[0].set_xticks(x, [r["method"] for r in rows])
    ax[0].set_ylabel("tokens per call (mean)")
    ax[0].set_title("Output tokens (licM cells)")
    ax[0].legend(loc="upper left")
    K.panel_label(ax[0], "a")
    ax[1].bar(x, [r["cost_usd_list_equiv"] * 1000 for r in rows], color=[METHOD_COLOR[r["method"]] for r in rows])
    ax[1].set_xticks(x, [r["method"] for r in rows])
    ax[1].set_ylabel("USD per call (x 0.001)")
    ax[1].set_title("Cost per call (licM cells)")
    lo = min(r["cost_usd_list_equiv"] for r in rows) * 1000
    ax[1].set_ylim(0, None)
    K.panel_label(ax[1], "b")
    fig.tight_layout()
    files = K.save(fig, "fig_h5_cost")
    entry("fig_h5_cost", "H5: token use and cost per method",
          "Mean tokens and list-equivalent cost per call on the licM cells (Claude Sonnet 5.5 via Claude Code; the "
          "runs were billed to a subscription, so cost is the CLI's list-price equivalent, not money spent). About "
          "21k input tokens per call are the CLI's own system prompt, common to every method, so relative cost "
          "differences are compressed; PAER adds about 7-10% per call over S0. Means over calls, descriptive "
          "(no CI). The y-axis of (b) starts at 0.",
          ["results/h5_test_supplement.json"], [d], files)


def main():
    K.style()
    for f in (fig_h1h2, fig_j_depth, fig_h5_methods, fig_h5_effects, fig_h5_family, fig_errors, fig_depth, fig_cost):
        f()
        print("ok", f.__name__)
    return INDEX


if __name__ == "__main__":
    import json
    idx = main()
    (K.DATA / "_index_h1_h5.json").write_text(json.dumps(idx, indent=1), encoding="utf-8")
