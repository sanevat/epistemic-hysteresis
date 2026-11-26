"""H3 figures: design (power) now; results only when results/h3_analysis.json exists
(never filled in before). Standalone (not yet wired into make_all.py):

    python paper/figure_scripts/figs_h3.py                 # design figures + results if present
    python paper/figure_scripts/figs_h3.py --analysis X    # results figures from another analysis JSON
                                                           # (used offline with a mock analysis; set
                                                           # EH_FIG_DIR / EH_FIGDATA_DIR to a scratch dir)

Every estimate, CI and p shown for a PRIMARY contrast is READ from the frozen
analysis output (``rich/h3_analysis.py``): family means with 95% family-bootstrap
CIs. Secondary per-family summaries are bootstrapped over families with the same
frozen routine (``common.mean_ci``). Pooled call counts appear only in figures
labelled descriptive. Outputs: PDF, SVG, 400-dpi PNG + CSV + paper-ready captions
(paper/figures/H3_CAPTIONS.md).

Planned results figures (one per requested view)
  fig_h3_classes     commutative vs noncommutative: U (unjustified order sensitivity, oracle 0)
                     and T (legitimate order tracking, oracle 1) per model, S0 and PAER
  fig_h3_sensitivity correct vs incorrect order sensitivity: share of answer pairs that change
                     (Cm: every change is unjustified; Nc contrast: change in the oracle's
                     direction vs order-blind vs wrong change), descriptive
  fig_h3_depth       accuracy by epistemic depth and order member, and U by depth
  fig_h3_models      Claude vs GPT on matched families (per-family U and T scatter)
  fig_h3_paer        S0 vs PAER: Q, U, T with family CIs and the H3c decision
  fig_h3_errors      error categories by arm and order member (descriptive)
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

import common as K

OI = K.OI
INDEX = []
SLOTS = ("claude", "gpt_astra")
HARNESS = ("Claude Sonnet 5.5 via Claude Code (`claude -p`) and GPT-6 Astra via the Codex CLI (effort medium); "
           "stateless calls on oracle-scripted histories that contain the same events in different orders.")


def entry(name, title, caption, data, files):
    INDEX.append({"name": name, "title": title, "caption": caption, "data": data, "files": files})


# --------------------------------------------------------------------------- design
def fig_power(path="results/h3_power.json"):
    if not K.exists(path):
        return
    pw = K.jload(path)
    rows = []
    fig, axs = plt.subplots(1, 3, figsize=(K.FULL, 2.0))
    specs = (("H3a_delta0.2", "S", "H3a: order effect delta 0.20"), ("H3b_tau0.65", "S", "H3b: tracking tau 0.65"),
             ("H3c_logitgain1.0", "S", "H3c: PAER logit gain 1.0"))
    for ax, (key, outc, title) in zip(axs, specs):
        for model in SLOTS:
            for R in sorted({p["R"] for p in pw["points"]}):
                pts = sorted((p["F"], p[key][outc]) for p in pw["points"] if p["model"] == model and p["R"] == R)
                ax.plot([x for x, _ in pts], [y for _, y in pts], marker="o" if R == 2 else "s", ms=3,
                        ls="-" if R == 2 else ":", color=K.MODEL_COLOR[model],
                        label=f"{K.MODEL_LABEL[model]}, R={R}")
                rows += [{"panel": key, "model": model, "R": R, "families": x, "power": y} for x, y in pts]
        ax.axhline(0.8, color=OI["grey"], lw=0.6, ls="--")
        ax.set_ylim(0, 1.02)
        ax.set_xlabel("families")
        ax.set_title(title)
    axs[0].set_ylabel("P(correct decision)")
    axs[2].legend(loc="lower right", fontsize=6)
    for ax, s in zip(axs, "abc"):
        K.panel_label(ax, s)
    files = K.save(fig, "fig_h3_power")
    data = K.write_csv("h3_power", rows)
    entry("fig_h3_power", "H3 simulation-based power",
          "Probability of the correct pre-registered decision (Holm alpha approximated by 0.05/3; 200 simulations "
          "per point) as a function of the number of independent scenario families, for both models and R = 1 or "
          "2 replicates per prompt. (a) H3a, order effect delta = 0.20 (expected U about 0.10, the equivalence margin; see effect_scale in the JSON); (b) H3b, legitimate order tracking "
          "tau = 0.65 (decision SUPPORTED = under-tracking); (c) H3c, PAER gain of 1.0 on the logit scale. "
          "Dashed line: 0.80. Generative model and anchors in rich/h3_power.py.", data, files)


# --------------------------------------------------------------------------- results
def _primary(an, model, key):
    return an[model]["all"]["primary"][key]


def fig_classes(an):
    models = [m for m in SLOTS if m in an]
    fig, axs = plt.subplots(1, 2, figsize=(K.FULL, 1.9))
    rows = []
    for ax, (key, title, ref) in zip(axs, (("U", "commutative pairs: U (oracle 0)", 0.0),
                                            ("T", "noncommutative pairs: T (oracle 1)", 1.0))):
        y = 0
        shown = []
        for m in models:
            for arm, mk in (("S0", "o"), ("PAER", "s")):
                vals = [f[arm][key] for f in an[m]["all"]["per_family"].values()]
                if all(v is None for v in vals):
                    continue
                shown.append(f"{K.MODEL_LABEL[m]} {arm}")
                if arm == "S0":
                    s = _primary(an, m, "H3a" if key == "U" else "H3b")
                    lo, hi = s["ci95_item_bootstrap"]
                    mean = s["mean"] if key == "U" else s["T_mean"]
                    if key == "T":
                        lo, hi = lo + 0.80, hi + 0.80
                    r = {"mean": mean, "lo": lo, "hi": hi, "n": s["n_items"]}
                else:
                    r = K.mean_ci(vals)
                if r["mean"] is not None:                 # an arm that was not run (e.g. PAER in the feasibility stage)
                    K.errbar_h(ax, y, r, K.MODEL_COLOR[m], marker=mk)
                rows.append({"panel": key, "model": m, "arm": arm, **r})
                y += 1
        ax.axvline(ref, color=OI["black"], lw=0.6)
        if key == "U":
            ax.axvspan(-0.10, 0.10, color=OI["green"], alpha=0.12, lw=0)
        else:
            ax.axvline(0.80, color=OI["grey"], lw=0.6, ls="--")
        ax.set_yticks(range(y))
        ax.set_yticklabels(shown if key == "U" else [""] * y)
        ax.invert_yaxis()
        ax.set_title(title)
    for ax, s in zip(axs, "ab"):
        K.panel_label(ax, s)
    files = K.save(fig, "fig_h3_classes")
    data = K.write_csv("h3_classes", rows)
    entry("fig_h3_classes", "Commutative vs noncommutative order changes",
          "(a) Unjustified order sensitivity U on oracle-commutative pairs (order discordance minus exact-repeat "
          "discordance; 0 = order-invariant beyond noise; shaded: the +-0.10 equivalence band of H3a). "
          "(b) Legitimate order tracking T at the contrast probe of oracle-noncommutative pairs (1 = answers change "
          "exactly as the oracle's target; 0 = order-blind; dashed: the 0.80 criterion of H3b). Points: family "
          "means; bars: 95% family-bootstrap CIs (S0 rows read from the frozen analysis). " + HARNESS, data, files)


def fig_sensitivity(rows_by_model):
    models = [m for m in SLOTS if m in rows_by_model]
    fig, axs = plt.subplots(1, len(models), figsize=(K.FULL, 1.9), squeeze=False)
    out = []
    cats = (("unchanged", OI["grey"]), ("changed (oracle direction)", OI["green"]),
            ("changed (wrong)", OI["vermillion"]))
    for ax, m in zip(axs[0], models):
        ix = defaultdict(dict)
        for r in rows_by_model[m]:
            if not r["repeat"]:
                ix[(r["family"], r["arm"], r["source"], r["depth"], r["rep"])][r["member"]] = r
        groups = defaultdict(lambda: defaultdict(int))
        for (f, arm, src, d, rep), mem in ix.items():
            if arm not in ("S0", "PAER"):
                continue
            if "o0" in mem and "oc" in mem:
                a, b = mem["o0"], mem["oc"]
                groups[(arm, "Cm")]["unchanged" if a["answer"] == b["answer"] else "changed (wrong)"] += 1
            if "o0" in mem and "on" in mem and mem["on"]["contrast"]:
                a, b = mem["o0"], mem["on"]
                k = ("unchanged" if a["answer"] == b["answer"] else
                     "changed (oracle direction)" if b["answer"] == b["target"] else "changed (wrong)")
                groups[(arm, "Nc")][k] += 1
        labels = [(arm, c) for arm in ("S0", "PAER") for c in ("Cm", "Nc") if groups[(arm, c)]]
        for y, key in enumerate(labels):
            tot = sum(groups[key].values()) or 1
            left = 0.0
            for c, col in cats:
                v = groups[key][c] / tot
                ax.barh(y, v, left=left, color=col, height=0.7)
                left += v
                out.append({"model": m, "arm": key[0], "class": key[1], "category": c, "share": v, "n_pairs": tot})
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels([f"{a} {c}" for a, c in labels])
        ax.invert_yaxis()
        ax.set_xlim(0, 1)
        ax.set_xlabel("share of replicate-matched answer pairs")
        ax.set_title(K.MODEL_LABEL[m])
    axs[0][-1].legend([plt.Rectangle((0, 0), 1, 1, color=c) for _, c in cats], [c for c, _ in cats],
                      loc="lower right", fontsize=6)
    files = K.save(fig, "fig_h3_sensitivity")
    data = K.write_csv("h3_sensitivity", out)
    entry("fig_h3_sensitivity", "Correct and incorrect order sensitivity (descriptive)",
          "Replicate-matched answer pairs between the reference order and its swap. Cm: oracle-commutative swap "
          "(every change is unjustified order sensitivity; part of it is ordinary sampling variability, which "
          "the exact-repeat control removes in Figure fig_h3_classes). Nc: oracle-noncommutative swap at the "
          "contrast probe (a change toward the swapped order's target is justified; 'unchanged' is "
          "order-blind). Pooled over families, name assignments, probes and replicates; descriptive. " + HARNESS,
          data, files)


def fig_depth(an, rows_by_model):
    models = [m for m in SLOTS if m in rows_by_model]
    fig, axs = plt.subplots(1, 2, figsize=(K.FULL, 1.9))
    out = []
    for m in models:
        for member, ls in (("o0", "-"), ("oc", "--"), ("on", ":")):
            pts = []
            for d in (1, 2, 3):
                fam = defaultdict(list)
                for r in rows_by_model[m]:
                    if r["arm"] == "S0" and not r["repeat"] and r["member"] == member and r["depth"] == d:
                        fam[r["family"]].append(r["correct"])
                c = K.mean_ci([sum(v) / len(v) for v in fam.values()])
                pts.append((d, c))
                out.append({"panel": "accuracy", "model": m, "member": member, "depth": d, **c})
            axs[0].plot([d for d, _ in pts], [c["mean"] for _, c in pts], ls=ls, marker="o", ms=3,
                        color=K.MODEL_COLOR[m], label=f"{K.MODEL_LABEL[m]} {member}")
        ub = an[m]["all"]["secondary"]["U_by_depth_S0"]
        xs = [d for d in (1, 2, 3) if ub[str(d) if str(d) in ub else d]["mean"] is not None]
        for d in xs:
            s = ub[str(d) if str(d) in ub else d]
            lo, hi = s["ci95_item_bootstrap"]
            K.errbar_h(axs[1], d + (0.1 if m == "gpt_astra" else -0.1), {"mean": s["mean"], "lo": lo, "hi": hi},
                       K.MODEL_COLOR[m])
            out.append({"panel": "U_by_depth", "model": m, "depth": d, "mean": s["mean"], "lo": lo, "hi": hi})
    axs[0].set_xticks((1, 2, 3))
    axs[0].set_xlabel("depth of the asked belief chain")
    axs[0].set_ylabel("accuracy (S0)")
    axs[0].set_ylim(0, 1.02)
    axs[0].legend(fontsize=5.5, ncol=2)
    axs[0].set_title("accuracy by depth and order")
    axs[1].axvline(0, color=OI["black"], lw=0.6)
    axs[1].axvspan(-0.10, 0.10, color=OI["green"], alpha=0.12, lw=0)
    axs[1].set_yticks((1, 2, 3))
    axs[1].set_ylabel("depth")
    axs[1].set_xlabel("U (commutative pairs)")
    axs[1].set_title("unjustified order sensitivity by depth")
    for ax, s in zip(axs, "ab"):
        K.panel_label(ax, s)
    files = K.save(fig, "fig_h3_depth")
    data = K.write_csv("h3_depth", out)
    entry("fig_h3_depth", "Accuracy and order sensitivity by epistemic depth",
          "(a) S0 accuracy against the oracle by depth of the asked agent's alternating belief chain, for the "
          "reference order o0, its commutative swap oc and its noncommutative swap on (in on, the contrast probe "
          "has a different target by construction). (b) U by depth (secondary). Family means, 95% family-bootstrap "
          "CIs. Depths 2-3 mix depth-certified and only syntactically nested probes; the certified split is in "
          "the analysis JSON. " + HARNESS, data, files)


def fig_models(an):
    if not all(m in an for m in SLOTS):
        return
    fig, axs = plt.subplots(1, 2, figsize=(K.FULL, 2.3))
    out = []
    for ax, key, title in ((axs[0], "U", "U per family"), (axs[1], "T", "T per family")):
        pa, pb = an["claude"]["all"]["per_family"], an["gpt_astra"]["all"]["per_family"]
        for f in pa:
            x, y = pa[f]["S0"][key], pb[f]["S0"][key]
            if x is None or y is None:
                continue
            ax.plot([x], [y], "o", ms=3, color=OI["black"])
            out.append({"family": f, "metric": key, "claude": x, "gpt_astra": y})
        lim = (-0.3, 1.0) if key == "U" else (-0.5, 1.05)
        ax.plot(lim, lim, color=OI["grey"], lw=0.6, ls="--")
        ax.set_xlim(lim)
        ax.set_ylim(lim)
        ax.set_xlabel(K.MODEL_LABEL["claude"])
        ax.set_ylabel(K.MODEL_LABEL["gpt_astra"])
        ax.set_title(title)
    for ax, s in zip(axs, "ab"):
        K.panel_label(ax, s)
    files = K.save(fig, "fig_h3_models")
    data = K.write_csv("h3_models", out)
    d = an.get("model_difference_matched_families", {})
    note = "; ".join(f"{k}: {v['mean']:+.3f} [{v['ci95_item_bootstrap'][0]:+.3f}, {v['ci95_item_bootstrap'][1]:+.3f}]"
                     for k, v in d.items() if v.get("mean") is not None)
    entry("fig_h3_models", "Claude vs GPT on matched families",
          "Per-family S0 statistics of the two models on the same families and prompts: (a) unjustified order "
          "sensitivity U, (b) legitimate order tracking T. Dashed: identity. Model differences (family means, "
          "95% family-bootstrap CI): " + (note or "n/a") + ". The design does not rank models. " + HARNESS,
          data, files)


def fig_paer(an):
    models = [m for m in SLOTS if m in an]
    if not any(f["PAER"]["Q"] is not None for m in models for f in an[m]["all"]["per_family"].values()):
        print("no PAER data (feasibility stage): fig_h3_paer skipped")
        return
    fig, axs = plt.subplots(1, 3, figsize=(K.FULL, 1.8))
    out = []
    for ax, key in zip(axs, ("Q", "U", "T")):
        y = 0
        labels = []
        for m in models:
            for arm, mk in (("S0", "o"), ("PAER", "s")):
                r = K.mean_ci([f[arm][key] for f in an[m]["all"]["per_family"].values()])
                K.errbar_h(ax, y, r, K.MODEL_COLOR[m], marker=mk)
                out.append({"metric": key, "model": m, "arm": arm, **r})
                labels.append(f"{K.MODEL_LABEL[m].split()[0]} {arm}")
                y += 1
        ax.set_yticks(range(y))
        ax.set_yticklabels(labels if key == "Q" else [""] * y)
        ax.invert_yaxis()
        ax.set_title({"Q": "joint pair correctness Q", "U": "U (oracle 0)", "T": "T (oracle 1)"}[key])
    for ax, s in zip(axs, "abc"):
        K.panel_label(ax, s)
    files = K.save(fig, "fig_h3_paer")
    data = K.write_csv("h3_paer", out)
    dec = "; ".join(f"{K.MODEL_LABEL[m]}: {_primary(an, m, 'H3c')['decision']}" for m in models)
    entry("fig_h3_paer", "Standard prompting vs frozen PAER v1.0",
          "Family means and 95% family-bootstrap CIs for S0 and the frozen PAER v1.0 block: (a) joint "
          "pair-correctness Q (both orders of a pair answered as the oracle; mean of the commutative and the "
          "noncommutative class), (b) U, (c) T. H3c (G = Q(PAER) - Q(S0)): " + dec + ". " + HARNESS, data, files)


def fig_errors(rows_by_model):
    from epistemic_hysteresis.rich.h3_analysis import error_type
    models = [m for m in SLOTS if m in rows_by_model]
    cats = (("correct", OI["green"]), ("over_attribution", OI["vermillion"]), ("under_attribution", OI["sky"]),
            ("stale", OI["orange"]), ("other_definite", OI["purple"]), ("stale_or_other_definite", OI["yellow"]),
            ("invalid", OI["grey"]))
    fig, axs = plt.subplots(1, len(models), figsize=(K.FULL, 2.0), squeeze=False)
    out = []
    for ax, m in zip(axs[0], models):
        cnt = defaultdict(lambda: defaultdict(int))
        for r in rows_by_model[m]:
            if r["repeat"]:
                continue
            cnt[(r["arm"], r["member"])][error_type(r)] += 1
        labels = [(a, mm) for a in ("S0", "PAER") for mm in ("o0", "oc", "on") if cnt[(a, mm)]]
        for y, key in enumerate(labels):
            tot = sum(cnt[key].values()) or 1
            left = 0.0
            for c, col in cats:
                v = cnt[key][c] / tot
                ax.barh(y, v, left=left, color=col, height=0.7)
                left += v
                out.append({"model": m, "arm": key[0], "member": key[1], "category": c, "share": v, "n_calls": tot})
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels([f"{a} {mm}" for a, mm in labels])
        ax.invert_yaxis()
        ax.set_xlim(0, 1)
        ax.set_title(K.MODEL_LABEL[m])
    axs[0][-1].legend([plt.Rectangle((0, 0), 1, 1, color=c) for _, c in cats], [c for c, _ in cats],
                      fontsize=5.5, loc="lower right")
    files = K.save(fig, "fig_h3_errors")
    data = K.write_csv("h3_errors", out)
    entry("fig_h3_errors", "Error categories (descriptive)",
          "Composition of answers by arm and order member: correct; over-attribution (the true value where the "
          "oracle says UNKNOWN); under-attribution (UNKNOWN where a value is warranted); stale (the misread "
          "value); other definite values; invalid. Pooled calls; descriptive. " + HARNESS, data, files)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default="results/h3_analysis.json")
    ap.add_argument("--rows", default="results/h3_tidy_rows.json",
                    help="tidy rows per model written by the analysis script")
    a = ap.parse_args(argv)
    K.style()
    fig_power()
    ap_ = Path(a.analysis) if Path(a.analysis).is_absolute() else K.ROOT / a.analysis
    rp = Path(a.rows) if Path(a.rows).is_absolute() else K.ROOT / a.rows
    if ap_.exists() and rp.exists():
        import json
        an = json.loads(ap_.read_text(encoding="utf-8"))
        rows = json.loads(rp.read_text(encoding="utf-8"))
        fig_classes(an)
        fig_sensitivity(rows)
        fig_depth(an, rows)
        fig_models(an)
        fig_paer(an)
        fig_errors(rows)
    else:
        print("H3 results not present: results figures skipped (never filled in before).")
    cap = ["# H3 figure captions", "", "Generated by `paper/figure_scripts/figs_h3.py`.", ""]
    for e in INDEX:
        cap += [f"## {e['name']}: {e['title']}", "", e["caption"], "", f"Data: `{e['data']}`. Files: "
                + ", ".join(f"`{f}`" for f in e["files"]), ""]
    (K.FIG / "H3_CAPTIONS.md").write_text("\n".join(cap), encoding="utf-8")
    return INDEX


if __name__ == "__main__":
    main(sys.argv[1:])
