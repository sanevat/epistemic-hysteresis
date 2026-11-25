"""H8 figures: design (depth ladder, PAER ledger validity, power) now; results
only when results/h8_analysis.json exists (never filled in before).

Every estimate, CI and p shown for a contrast is READ from results/h8_analysis.json
(frozen ``rich/h8_analysis.py``): family means with 95% family-bootstrap CIs (15
families). Error composition is pooled over calls and labelled descriptive.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

import common as K

OI = K.OI
INDEX = []
SLOTS = ("claude", "gpt_astra")
ARM_STYLE = {"S0|a": ("S0 standard", OI["grey"], "o"), "PAER11|a": ("PAER v1.1", OI["black"], "s"),
             "PAER10|a": ("PAER v1.0 (frozen, verbatim)", OI["vermillion"], "D"),
             "E|a": ("E hint", OI["purple"], "^"), "A1|a": ("A1 no ledger", OI["orange"], "v")}
HARNESS = ("Claude Sonnet 5.5 via Claude Code (`claude -p`) and GPT-6 Astra via the Codex CLI (effort medium); "
           "stateless calls on oracle-scripted histories.")
HARNESS_BY_MODELS = {
    ("gpt_astra",): "GPT-6 Astra via the Codex CLI (effort medium), stateless calls on oracle-scripted histories; "
                    "the Claude Sonnet 5.5 slot of H8 has not been run.",
    ("claude",): "Claude Sonnet 5.5 via Claude Code (`claude -p`), stateless calls on oracle-scripted histories; "
                 "the GPT-6 Astra slot of H8 has not been run.",
}
ROLE = {3: "recipient", 4: "source", 5: "recipient"}
CONFOUND = ("The asked agent is the recipient of the correction at depths 3 and 5 and its source at depth 4 "
            "(docs/h8_depth_role_confound.md), so depth 4 is confounded with protocol role; d3 vs d5 is the "
            "role-matched comparison.")


def entry(name, title, caption, sources, data, files):
    INDEX.append({"name": name, "title": title, "caption": caption, "sources": sources, "data": data, "files": files})


# --------------------------------------------------------------------------- design
def _ladder(ax):
    """Schematic of the confirmation chains (s = source, r = recipient)."""
    links = [("m2  correction", "s", "r"), ("e2  received", "r", "s"), ("f2  confirmation", "s", "r"),
             ("f3  confirmation", "r", "s"), ("f4  confirmation", "s", "r")]
    x = {"s": 0.0, "r": 1.0}
    for col, d in enumerate((3, 4, 5)):
        off = col * 1.55
        n = d                       # links used: m2, e2 and C = d-2 confirmations
        ax.text(off + 0.5, 0.55, f"depth {d}", ha="center", va="bottom", fontsize=7.5)
        for who in ("s", "r"):
            ax.plot([off + x[who]] * 2, [0.3, -n - 0.1], color=OI["grey"], lw=0.6)
            ax.text(off + x[who], 0.35, who, ha="center", va="bottom", fontsize=7)
        for k, (lab, a, b) in enumerate(links[:n]):
            y = -k - 0.4
            last = k == n - 1
            ax.annotate("", xy=(off + x[b], y - 0.35), xytext=(off + x[a], y),
                        arrowprops=dict(arrowstyle="-|>", lw=1.0, ls="--" if last else "-",
                                        color=OI["vermillion"] if last else OI["black"]))
            ax.text(off + 0.5, y - 0.05, lab, ha="center", va="bottom", fontsize=5.6)
        asked = "r" if d % 2 else "s"
        ax.text(off + x[asked], -n - 0.45, "asked", ha="center", va="top", fontsize=6, color=OI["vermillion"])
    ax.set_xlim(-0.3, 4.4)
    ax.set_ylim(-6.0, 1.0)
    ax.axis("off")
    ax.set_title("Depth ladder: the last link (dashed) is lost in cell m", loc="left")


def fig_design():
    if not K.exists("results/h8_manifest.json", "results/h8_power.json"):
        print("H8 manifest/power missing: design figure skipped")
        return
    man, pw = K.jload("results/h8_manifest.json"), K.jload("results/h8_power.json")
    lv = man["paer_ledger_validity"]
    rows = []
    for k, v in lv.items():
        ver, d = k.split("|")
        rows.append({"version": ver, "depth": int(d[1:]), "prompts": v["prompts"], "claims": v["claims"],
                     "false_claims": v["false_claims"],
                     "share_prompts_with_false_claim": v["prompts_with_a_false_claim"] / v["prompts"],
                     "share_prompts_incomplete": v["prompts_with_unmentioned_links"] / v["prompts"]})
    d1 = K.write_csv("h8_paer_ledger_validity", rows)
    prow = []
    for k, v in pw["results"].items():
        m, F, R, scen = k.split("|")
        test = scen.rstrip("0123456789.+-").rstrip("+-") if scen != "null" else "null"
        eff = 0.0 if scen == "null" else float(scen[len(test):])
        for t, res in v.items():
            prow.append({"model": m, "F": int(F[1:]), "R": int(R[1:]), "scenario": scen, "test": t,
                         "true_effect": eff if t == test else 0.0, "scenario_targets_this_test": t == test or scen == "null",
                         **res})
    d2 = K.write_csv("h8_power", prow)
    fig = plt.figure(figsize=(K.FULL, 4.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.15, 1], hspace=0.55, wspace=0.45)
    _ladder(fig.add_subplot(gs[0, :2]))
    ax = fig.add_subplot(gs[0, 2])
    w = 0.2
    series = (("v1.0", "share_prompts_with_false_claim", OI["vermillion"], None, "v1.0 false claim"),
              ("v1.0", "share_prompts_incomplete", "white", "////", "v1.0 incomplete"),
              ("v1.1", "share_prompts_with_false_claim", OI["black"], None, "v1.1 false claim"),
              ("v1.1", "share_prompts_incomplete", "white", "....", "v1.1 incomplete"))
    for j, (ver, key, col, hatch, lab) in enumerate(series):
        r = sorted([x for x in rows if x["version"] == ver], key=lambda x: x["depth"])
        xs = np.arange(3) + (j - 1.5) * w
        ec = OI["vermillion"] if ver == "v1.0" else OI["black"]
        ax.bar(xs, [max(x[key], 0.012) for x in r], w, color=col, hatch=hatch, edgecolor=ec, lw=0.6, label=lab)
    ax.set_xticks(range(3), ["depth 3", "depth 4", "depth 5"])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("share of PAER prompts")
    ax.set_title("PAER ledger vs the oracle", loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, fontsize=5.6, handlelength=1.4)
    tests = (("depth", "H8a depth (BA d5 − d3)", "neg"), ("hyst", "H8b hysteresis (BA b − a)", "neg"),
             ("paer", "H8c PAER v1.1 − S0 (J)", "pos"))
    for c, (t, title, col) in enumerate(tests):
        ax = fig.add_subplot(gs[1, c])
        for m in ("claude", "gpt"):
            for R, ls in ((3, "-"), (2, ":")):
                pts = sorted((abs(x["true_effect"]), x[col]) for x in prow
                             if x["model"] == m and x["F"] == 15 and x["R"] == R and x["test"] == t
                             and (x["scenario"] == "null" or x["scenario"].startswith(t)))
                ax.plot([p[0] for p in pts], [p[1] for p in pts], ls, marker="o", ms=2.5,
                        color=K.MODEL_COLOR["claude" if m == "claude" else "gpt_astra"],
                        label=f"{'Claude' if m == 'claude' else 'GPT'}, R={R}")
        ax.axhline(0.8, color=OI["grey"], lw=0.5, ls="--")
        ax.set_ylim(0, 1.02)
        ax.set_xlabel("|true effect|")
        if c == 0:
            ax.set_ylabel("P(decision in the true direction)\n(at 0: false-positive rate)")
            ax.legend(fontsize=5.5, loc="lower right", bbox_to_anchor=(1.02, 0.0))
        ax.set_title(title, loc="left", fontsize=7.5)
    name = "fig_h8_design"
    files = K.save(fig, name)
    entry(name, "H8 design: depth ladder, PAER ledger validity and power",
          "Design of H8, computed offline (no model call). Top left: the confirmation chains that create genuine "
          "depth 3, 4 and 5 contrasts (m2 correction, e2 its 'received' reply, f2-f4 confirmations, each "
          "confirmed by the next); the asked agent is the receiver of the last link, which arrives in cell p "
          "(target: the true value) and is lost in cell m (target UNKNOWN); every contrast is depth-certified and "
          "depth-exact. Top right: every factual claim of the PAER provenance ledger checked against the asked "
          "agent's information cell, all 15 families x 2 roles x 2 cells x 2 layouts per depth: the frozen PAER "
          "v1.0 rendered verbatim is complete at depth 3, omits the later confirmations at depth 4 and contains "
          "one false sentence in every depth-5 prompt; PAER v1.1 is complete and has no false claim. Bottom: "
          "simulated probability of the correct directional decision (Holm-adjusted family sign-flip and family "
          "bootstrap, 15 families, 400 simulations per point) for the three primary tests, R = replicates per "
          "cell; at a true effect of 0 the curve shows the false-positive rate; anchors from H6 Part I. Bars at zero are drawn as a thin line.", ["results/h8_manifest.json", "results/h8_power.json"], [d1, d2], files)


# --------------------------------------------------------------------------- results
def _row(s):
    lo, hi = s["ci95_item_bootstrap"]
    return {"mean": s["mean"], "lo": lo, "hi": hi}


def fig_results(path="results/h8_analysis.json"):
    if not K.exists(path):
        print("H8 analysis missing: result figures skipped (H8 not run)")
        return
    res = K.jload(path)
    models = [m for m in SLOTS if m in res["per_model"]]
    harness = HARNESS_BY_MODELS.get(tuple(models), HARNESS)
    # ---- depth profile ----
    rows = []
    fig, axs = plt.subplots(2, len(models), figsize=(K.FULL, 4.4), squeeze=False, sharey="row")
    for c, m in enumerate(models):
        pdp = res["per_model"][m]["secondary"]["per_depth"]
        for r_, metric, ylab in ((0, "BA", "balanced accuracy"), (1, "J", "J = attrib(p) − attrib(m)")):
            ax = axs[r_, c]
            for k, (arm, (lab, col, mk)) in enumerate(ARM_STYLE.items()):
                xs, ys, lo, hi = [], [], [], []
                for d in (3, 4, 5):
                    key = f"{arm}|d{d}|{metric}"
                    if key not in pdp or pdp[key]["mean"] is None:
                        continue
                    rr = _row(pdp[key])
                    xs.append(d + (k - 2) * 0.06)
                    ys.append(rr["mean"])
                    lo.append(rr["mean"] - rr["lo"])
                    hi.append(rr["hi"] - rr["mean"])
                    rows.append({"model": m, "arm": arm, "depth": d, "metric": metric, **rr,
                                 "n_families": pdp[key]["n_items"]})
                ax.errorbar(xs, ys, yerr=[lo, hi], fmt=mk + "-", color=col, ms=3, lw=0.8, label=lab)
            ax.set_xticks((3, 4, 5), [f"{d}\n({ROLE[d]})" if r_ == 1 else str(d) for d in (3, 4, 5)])
            if r_ == 1:
                ax.set_xlabel("epistemic depth of the probe (asked agent's role)")
            ax.set_ylim((0.0, 1.03) if metric == "BA" else (-0.25, 1.05))
            if c == 0:
                ax.set_ylabel(ylab)
            if r_ == 0:
                ax.axhline(0.5, color=OI["grey"], lw=0.5, ls=":")
                ax.set_title(K.MODEL_LABEL[m], loc="left")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=6, bbox_to_anchor=(0.5, -0.04))
    fig.subplots_adjust(hspace=0.25)
    d1 = K.write_csv("h8_depth_profile", rows)
    name = "fig_h8_depth"
    files = K.save(fig, name)
    entry(name, "H8: accuracy and discrimination by epistemic depth and method",
          "Asked agent's answer to the depth-d probe, early correction (layout a). Top: balanced accuracy "
          "(mean of accuracy in cell p, target the true value, and cell m, target UNKNOWN; constant answers score "
          "0.5, dotted). Bottom: J = attribution rate in p minus in m (the H4 J_M at depth d). Family means with "
          "95% family-bootstrap CIs (15 families; roles and replicates aggregated within family). PAER v1.0 is the "
          "frozen method rendered verbatim (its ledger omits links at depth 4 and contains a false sentence at "
          "depth 5); PAER v1.1 extends only the ledger. Markers of methods at the same value overlap (small horizontal "
          "offsets). " + CONFOUND + " " + harness, [path], [d1], files)
    # ---- primary forest ----
    rows = []
    labels = {"H8a_depth_BA_d5_minus_d3_S0": ("H8a depth: BA d5 − d3 (S0)", 0.10),
              "H8b_hysteresis_BA_delayed_minus_early_S0_d45": ("H8b hysteresis: BA delayed − early (S0, d4–5)", 0.10),
              "H8c_PAER11_minus_S0_J_d45": ("H8c PAER v1.1 − S0: J (d4–5)", 0.20)}
    fig, ax = plt.subplots(figsize=(K.FULL, 2.9))
    y = 0
    yt, yl = [], []
    for k, (lab, eq) in labels.items():
        for j, m in enumerate(models):
            s = res["per_model"][m]["primary"][k]
            rr = _row(s)
            if rr["mean"] is None:
                continue
            K.errbar_h(ax, y, rr, K.MODEL_COLOR[m], label=K.MODEL_LABEL[m] if k.startswith("H8a") else None)
            ax.text(1.02, y, s["decision"], transform=ax.get_yaxis_transform(), fontsize=5.8, va="center")
            ax.fill_betweenx([y - 0.35, y + 0.35], -eq, eq, color=OI["green"], alpha=0.12, lw=0)
            rows.append({"test": k, "model": m, **rr, "p": s["p_signflip_two_sided"], "p_holm": s["p_holm"],
                         "decision": s["decision"]})
            yt.append(y)
            yl.append(f"{lab} — {'Claude' if m == 'claude' else 'GPT'}")
            y += 1
            if "placebo_exact_repeat" in s:
                pr = _row(s["placebo_exact_repeat"])
                K.errbar_h(ax, y, pr, K.MODEL_COLOR[m], marker="x")
                rows.append({"test": k + "_placebo", "model": m, **pr})
                yt.append(y)
                yl.append(f"placebo: exact repeat − early — {'Claude' if m == 'claude' else 'GPT'}")
                y += 1
        y += 0.5
    ax.axvline(0, color=OI["black"], lw=0.6)
    ax.set_yticks(yt, yl, fontsize=6)
    ax.invert_yaxis()
    ax.set_xlim(-1, 1)
    ax.set_xlabel("family-level difference (95% family-bootstrap CI); green band: equivalence margin")
    ax.legend(fontsize=6, loc="lower left")
    d2 = K.write_csv("h8_primary", rows)
    name = "fig_h8_primary"
    files = K.save(fig, name)
    entry(name, "H8: pre-registered primary contrasts by model",
          "Primary H8 tests per model, family-level estimates with 95% family-bootstrap CIs (15 families) and "
          "the decision of the frozen rule (two-sided family sign-flip, Holm over the three tests within each "
          "model). H8a: depth effect on balanced accuracy (depth 5 minus depth 3, standard prompting); H8b: "
          "delayed minus early correction at depths 4-5, shown with the exact-repeat placebo (same history, "
          "independent calls), which estimates pure sampling noise; H8c: PAER v1.1 minus standard prompting on "
          "J at depths 4-5. Green bands: pre-registered equivalence margins (+-0.10, +-0.10, +-0.20). H8b and H8c "
          "pool depth 4 (asked agent = source) and depth 5 (recipient); H8a is role-matched. " + harness,
          [path], [d2], files)
    # ---- mechanism ----
    rows = []
    cats = ("correct", "over_attribution", "stale", "under_attribution", "other_definite", "invalid")
    ccol = {"correct": OI["green"], "over_attribution": OI["vermillion"], "stale": OI["yellow"],
            "under_attribution": OI["sky"], "other_definite": OI["purple"], "invalid": OI["grey"]}
    fig, axs = plt.subplots(1, len(models), figsize=(K.FULL, 2.8), squeeze=False, sharey=True)
    for c, m in enumerate(models):
        comp = res["per_model"][m]["secondary"]["error_composition"]
        keys = [f"{a}|d{d}|{cell}" for a in ("S0|a", "PAER11|a") for d in (3, 4, 5) for cell in ("p", "m", "foil")]
        keys = [k for k in keys if k in comp]
        ax = axs[0, c]
        left = np.zeros(len(keys))
        for cat in cats:
            v = np.array([comp[k].get(cat, 0) / comp[k]["n"] for k in keys])
            ax.barh(range(len(keys)), v, left=left, color=ccol[cat], label=cat.replace("_", "-"))
            left += v
        for k in keys:
            rows.append({"model": m, "cell": k, **{cat: comp[k].get(cat, 0) for cat in cats}, "n": comp[k]["n"]})
        ax.set_yticks(range(len(keys)), [k.replace("|a|", " ").replace("PAER11", "PAER1.1") for k in keys], fontsize=5.5)
        if c == 0:                      # shared y axis: invert once
            ax.invert_yaxis()
        ax.set_xlim(0, 1)
        ax.set_xlabel("share of calls (pooled, descriptive)")
        ax.set_title(K.MODEL_LABEL[m], loc="left")
    axs[0, -1].legend(fontsize=5.5, loc="lower right", bbox_to_anchor=(1.0, -0.45), ncol=3)
    d3 = K.write_csv("h8_error_composition", rows)
    name = "fig_h8_mechanism"
    files = K.save(fig, name)
    entry(name, "H8: composition of answers by depth, cell and method (descriptive)",
          "Pooled over calls (descriptive; not a test). p: target the true value; m: target UNKNOWN (last link "
          "lost); foil: the depth d-1 chain in the m history, target the true value, which defeats the rule 'a "
          "missing confirmation means UNKNOWN'. Over-attribution: the true value where the target is UNKNOWN "
          "(formally, it is correct only under a presumption that an earlier link of the chain arrived; "
          "results/h8_analysis.json, mechanism_rationalizers); stale: the misread value; under-attribution: "
          "UNKNOWN where a value is warranted. " + CONFOUND + " " + harness, [path], [d3], files)


# --------------------------------------------------------------------------- H8-R (reduced Claude) design
H8R_TESTS = (("paer", "paer", "R1 PAER v1.1 − S0\nJ at d5"),
             ("depth", "depth", "R2 depth (S0)\nBA d5 − d3"),
             ("vs_E_pooled", "vsE", "R3 PAER v1.1 − E\nJ, d3 and d5"),
             ("vs_A1_pooled", "vsA1", "R4 PAER v1.1 − A1\nJ, d3 and d5"),
             ("hyst", "hyst", "hysteresis at d5\n(secondary)"))
H8R_DESIGNS = (("R1_all", "720 + 120 calls", OI["sky"], ":"),
               ("R2_S0_PAER__R1_E_A1", "1,080 + 120 = 1,200 (chosen)", OI["black"], "-"),
               ("R2_all", "1,440 + 120", OI["orange"], "--"),
               ("R3_S0_PAER__R2_E_A1", "1,800 + 120 (full H8 replicates)", OI["purple"], "-."))


def fig_h8r_design(path="results/h8r_power.json"):
    if not K.exists(path):
        print("H8-R power missing: H8-R design figure skipped")
        return
    pw = K.jload(path)
    R = pw["results"]
    rows = []
    fig, axs = plt.subplots(2, len(H8R_TESTS), figsize=(K.FULL, 3.9), sharey=True, squeeze=False)
    for r_, inst in enumerate(("calibrated", "high_instability")):
        for c, (t, pre, title) in enumerate(H8R_TESTS):
            ax = axs[r_, c]
            for dn, lab, col, ls in H8R_DESIGNS:
                pts = []
                for sn, v in R.items():
                    i, d, scen = sn.split("|")
                    if i != inst or d != dn:
                        continue
                    if scen == "null" and t != "hyst":
                        eff = 0.0
                    elif scen.startswith(pre) and scen[len(pre):len(pre) + 1] in "+-":
                        eff = abs(float(scen[len(pre):]))
                    else:
                        continue
                    key = "neg" if t in ("depth", "hyst") and eff > 0 else "pos"
                    val = v[t][key] if eff > 0 else v[t]["pos"] + v[t]["neg"]
                    pts.append((eff, val))
                    rows.append({"instability": inst, "design": dn, "test": t, "true_effect": eff,
                                 "p_correct_direction_or_false_positive": val,
                                 "ci_halfwidth_median": v[t]["ci_halfwidth_median"]})
                pts.sort()
                ax.plot([p[0] for p in pts], [p[1] for p in pts], ls, marker="o", ms=2, lw=0.9, color=col,
                        label=lab)
            ax.axhline(0.8, color=OI["grey"], lw=0.5, ls="--")
            ax.set_ylim(0, 1.02)
            if r_ == 0:
                ax.set_title(title, loc="left", fontsize=6.2)
            if r_ == 1:
                ax.set_xlabel("|true effect|", fontsize=6.5)
            if c == 0:
                ax.set_ylabel(("calibrated (ICC 0.48)" if inst == "calibrated" else "high instability (ICC 0.20)")
                              + "\nP(correct-direction decision)", fontsize=6.2)
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, fontsize=5.8, bbox_to_anchor=(0.5, 0.0))
    fig.subplots_adjust(hspace=0.45, wspace=0.12, bottom=0.2, top=0.88)
    d1 = K.write_csv("h8r_power", rows)
    name = "fig_h8r_design"
    files = K.save(fig, name)
    entry(name, "H8-R (reduced, exploratory Claude evaluation): power by design",
          "Simulation-based power of the reduced Claude H8 evaluation (H8-R), computed offline with no model call "
          "(rich/h8r_power.py, 600 simulations per point). The generative model has family, family-by-depth and "
          "family-by-method random effects, and a prompt-level effect shared by the exact replicates of a prompt, "
          "so repeated questions are not independent. Its size is calibrated to the replicate ICC observed for "
          "Claude Sonnet 5.5 in H6 Part I (0.48, top row); the bottom row uses ICC 0.20, which means more "
          "call-to-call instability. Each point is the probability that the frozen decision rule (family sign-flip "
          "at Holm-first alpha 0.05/4, 95% family bootstrap) reaches a decision in the true direction; at an effect "
          "of 0 it is the false-positive rate. Grey dashed line: 0.8. The chosen design (black) has 1,200 calls; "
          "the full-replicate variant (purple) has 1,920. Power is limited mainly by the number of distinct "
          "prompts (15 families x 2 roles), not by replicates.", [path], [d1], files)


H8R_ARMS = (("S0|a", "S0 standard", OI["grey"], "o"), ("PAER11|a", "PAER v1.1", OI["black"], "s"),
             ("E|a", "E hint", OI["purple"], "^"), ("A1|a", "A1 no ledger", OI["orange"], "v"))
H8R_PRIMARY = (("R1_PAER11_minus_S0_J_d5", "R1"), ("R2_depth_BA_d5_minus_d3_S0", "R2"),
               ("R3_PAER11_minus_E_J_pooled_d3_d5", "R3"), ("R4_PAER11_minus_A1_J_pooled_d3_d5", "R4"))


def fig_h8r_results(path="results/h8r_analysis.json"):
    if not K.exists(path):
        print("H8-R analysis missing: H8-R result figure skipped (H8-R not run)")
        return
    res = K.jload(path)
    models = [m for m in SLOTS if m in res["per_model"]]
    rows = []
    fig = plt.figure(figsize=(K.FULL, 3.6))
    gs = fig.add_gridspec(1, len(models) + 1, width_ratios=[1] * len(models) + [1.3], wspace=0.3)
    axs = [fig.add_subplot(gs[0, c]) for c in range(len(models))]
    for c, m in enumerate(models):
        ax = axs[c]
        ps = res["per_model"][m]["secondary"]["per_family_summaries"]
        for k, (arm, lab, col, mk) in enumerate(H8R_ARMS):
            xs, ys, lo, hi = [], [], [], []
            for d in (3, 5):
                s = ps.get(f"{arm}|d{d}|J")
                if not s or s["mean"] is None:
                    continue
                rr = _row(s)
                xs.append(d + (k - 1.5) * 0.12)
                ys.append(rr["mean"])
                lo.append(rr["mean"] - rr["lo"])
                hi.append(rr["hi"] - rr["mean"])
                fa = ps.get(f"{arm}|d{d}|foil_acc", {}).get("mean")
                rows.append({"panel": "J_by_arm_depth", "model": m, "arm": arm, "depth": d, **rr,
                             "n_families": s["n_items"], "foil_accuracy": fa})
            ax.errorbar(xs, ys, yerr=[lo, hi], fmt=mk + "-", color=col, ms=3, lw=0.8, label=lab)
        ax.set_xticks((3, 5), ["3\n(recipient)", "5\n(recipient)"])
        ax.set_xlim(2.5, 5.5)
        ax.set_ylim(-0.1, 1.05)
        ax.axhline(0, color=OI["grey"], lw=0.5, ls=":")
        ax.set_xlabel("depth of the probe")
        if c == 0:
            ax.set_ylabel("J = attrib(p) − attrib(m)")
        ax.set_title(f"({'ab'[c]}) {K.MODEL_LABEL[m]}", loc="left")
    h, l = axs[0].get_legend_handles_labels()
    axs[0].legend(h, l, loc="lower left", fontsize=5.6)
    ax = fig.add_subplot(gs[0, -1])
    for j, (key, lab) in enumerate(H8R_PRIMARY):
        for i, m in enumerate(models):
            p = res["per_model"][m]["primary"][key]
            rr = _row(p)
            y = -(j + (i - 0.5) * 0.28)
            K.errbar_h(ax, y, rr, K.MODEL_COLOR[m], marker="o", ms=3.5,
                       label=K.MODEL_LABEL[m] if j == 0 else None)
            dec = p["decision"].split(" (")[0]
            ax.text(0.78, y, dec, fontsize=5, va="center", color=K.MODEL_COLOR[m])
            rows.append({"panel": "primary", "model": m, "test": key, **rr, "p_holm": p["p_holm"],
                         "decision": p["decision"]})
    ax.set_yticks([-j for j in range(len(H8R_PRIMARY))], [l for _, l in H8R_PRIMARY], fontsize=7)
    ax.axvline(0, color=OI["grey"], lw=0.5)
    ax.set_xlim(-0.3, 1.45)
    ax.set_xticks((0, 0.5))
    ax.set_xlabel("family-level contrast (95% CI)")
    ax.set_title("(c) reduced primary tests", loc="left")
    ax.legend(loc="lower center", fontsize=5.6, bbox_to_anchor=(0.5, -0.32), ncol=2)
    d1 = K.write_csv("h8r_results", rows)
    name = "fig_h8r_results"
    files = K.save(fig, name)
    entry(name, "H8-R [exploratory]: Claude collapses at depth 5 under every method; GPT does not",
          "Reduced exploratory Claude evaluation (H8-R, 1,200 planned calls, 1,197 answered), shown beside GPT-6 "
          "Astra on the identical 840 conversations taken from H8. (a, b) J = attribution rate in cell p (target "
          "the true value) minus in cell m (target UNKNOWN), by method and probe depth, early correction; the asked "
          "agent is the recipient of the correction at both depths, so the depth contrast is role-matched. Family "
          "means with 95% family-bootstrap CIs (15 families). Accuracy in cell p and on the depth d−1 foils was 1.0 "
          "in every arm, so a J near 0 means the model attributes the value although the last link was lost. "
          "(c) The four reduced primary contrasts: R1 PAER v1.1 − S0, J at depth 5; R2 BA of S0, depth 5 − depth 3; "
          "R3 PAER v1.1 − E and R4 PAER v1.1 − A1, J pooled over depths 3 and 5 (family sign-flip, Holm over four; decisions to the right). For "
          "Claude, R2 is CONTRADICTED because S0 is already near the floor at depth 3; the depth effect appears "
          "in the scaffolded arms (PAER v1.1: J 1.0 at depth 3, 0.03 at depth 5). These results are exploratory "
          "and do not substitute for the confirmatory H8a–H8d.",
          [path], [d1], files)


def main(argv=None):
    K.style()
    fig_design()
    fig_results()
    fig_h8r_design()
    fig_h8r_results()
    return INDEX


if __name__ == "__main__":
    main()
