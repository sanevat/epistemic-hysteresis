"""Figures for H6 Part I (single-model reasoning on 24 new families).

Reads the frozen analysis output (``eh h6-analyze``) and the raw session files.
Only models with data are drawn; nothing is imputed. Run from the repo root:

  python paper/figure_scripts/figs_h6.py [--analysis results/h6_part1_analysis.json]
         [--model gpt_astra=results/h6_single_gpt_astra_s*_sessions.jsonl;results/h6_single_gpt_astra_s*_raw.jsonl]
"""

from __future__ import annotations

import argparse
import glob
import json
import statistics
from collections import Counter, defaultdict

import numpy as np

import common as K
from common import OI, METHOD_COLOR, METHOD_LABEL, MODEL_LABEL, plt

from epistemic_hysteresis.rich import h5_analysis as H5
from epistemic_hysteresis.rich.h6_design import load_families
from epistemic_hysteresis.rich.protocol import TRUTH

METHODS = ("S0", "U", "C", "E", "A1", "PAER")
HARNESS = {"claude": "Claude Code (`claude -p`, model alias sonnet -> claude-sonnet-5-5) on a Claude subscription",
           "gpt_astra": "the Codex CLI (gpt-6-astra, reasoning effort medium) on a ChatGPT subscription"}
INPUT_NOTE = {"gpt_astra": "Input tokens (about 10k per call) are dominated by the Codex harness prompt common to "
                           "every method. ",
              "claude": "Input tokens (about 21k per call, counting cache creation and cache reads) are dominated "
                        "by the Claude Code harness prompt common to every method. "}
COST_NOTE = {"gpt_astra": "(no metered cost; the CLI reports 0 USD)",
             "claude": "(subscription; Claude Code reports a notional cost, not billed)"}
INDEX = []
FAMS = {f["family_id"]: f for f in load_families()}


def entry(name, title, caption, sources, data, files):
    INDEX.append({"name": name, "title": title, "caption": caption, "sources": sources, "data": data,
                  "files": files})


def _files(pattern: str):
    out = []
    for p in pattern.split(","):
        out += sorted(glob.glob(str(K.ROOT / p)))
    return [str(K.Path(p).relative_to(K.ROOT)) if K.Path(p).is_relative_to(K.ROOT) else p for p in out]


def load_model(spec: str):
    slot, rest = spec.split("=", 1)
    ses, _, raw = rest.partition(";")
    sf, rf = _files(ses), _files(raw) if raw else []
    sessions, raws = K.jsonl(sf), K.jsonl(rf)
    rows = [r for r in H5.tidy(sessions, FAMS) if r["family"] in FAMS]
    return slot, {"rows": rows, "sessions": sessions, "raw": raws, "files": sf + rf}


def fam_vals(rows, m, name, ids=None):
    ids = ids or sorted(FAMS)
    return [H5.family_metric(rows, f, m, name) for f in ids]


# --------------------------------------------------------------------------- methods
def fig_methods(models):
    out, cells = [], []
    for slot, d in models.items():
        for m in METHODS:
            vals = fam_vals(d["rows"], m, "J_M")
            out.append({"model": slot, "method": m, **K.mean_ci(vals),
                        **{f: v for f, v in zip(sorted(FAMS), vals)}})
            for cell in ("value:Mp", "value:Mm"):
                per = [H5._m(d["rows"], f, m, lambda r, c=cell: r["cell"] == c and "licM" in r["classes"], "attrib")
                       for f in sorted(FAMS)]
                cells.append({"model": slot, "method": m, "cell": cell, **K.mean_ci(per)})
    d1 = K.write_csv("h6_jm_by_method", out)
    d2 = K.write_csv("h6_attribution_by_cell", cells)
    for slot in models:
        fig, ax = plt.subplots(1, 2, figsize=(K.FULL, 2.1), gridspec_kw={"width_ratios": [1.2, 1]})
        rng = np.random.default_rng(0)
        rs = [r for r in out if r["model"] == slot]
        for i, r in enumerate(rs):
            fv = [r[f] for f in sorted(FAMS) if r.get(f) is not None]
            ax[0].scatter(i + rng.uniform(-0.2, 0.2, len(fv)), fv, s=6, color=METHOD_COLOR[r["method"]], alpha=0.45,
                          lw=0, zorder=2)
            if r["mean"] is not None:
                ax[0].errorbar(i, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], fmt="D", ms=4,
                               color=OI["vermillion"] if r["method"] == "PAER" else "k", lw=1, zorder=3)
        ax[0].set_xticks(range(len(rs)), [r["method"] for r in rs])
        ax[0].set_ylim(-1.05, 1.1)
        ax[0].axhline(0, color=OI["grey"], lw=0.5)
        ax[0].set_ylabel("J_M (depth-3 discrimination)")
        ax[0].set_title(f"{MODEL_LABEL.get(slot, slot)}: J_M by method (dots: 24 families)")
        K.panel_label(ax[0], "a")
        for j, cell in enumerate(("value:Mp", "value:Mm")):
            for i, m in enumerate(METHODS):
                r = next(x for x in cells if x["model"] == slot and x["method"] == m and x["cell"] == cell)
                if r["mean"] is None:
                    continue
                xx = i + (j - 0.5) * 0.38
                ax[1].bar(xx, r["mean"], width=0.36, color=OI["green"] if cell == "value:Mp" else OI["vermillion"],
                          label=("Mp (licensed)" if cell == "value:Mp" else "Mm (unlicensed; target UNKNOWN)")
                          if i == 0 else None)
                ax[1].errorbar(xx, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], color="k",
                               lw=0.6, capsize=1)
        ax[1].set_xticks(range(len(METHODS)), METHODS)
        ax[1].set_ylim(0, 1.32)
        ax[1].set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax[1].set_ylabel("P(attributes the true value)")
        ax[1].set_title("Attribution by cell")
        ax[1].legend(loc="upper center", ncol=2, fontsize=6, bbox_to_anchor=(0.5, 1.02))
        K.panel_label(ax[1], "b")
        fig.tight_layout()
        name = f"fig_h6_{slot}_methods_jm"
        files = K.save(fig, name)
        entry(name, f"H6 Part I ({MODEL_LABEL.get(slot, slot)}): J_M by method and attribution by cell",
              f"{MODEL_LABEL.get(slot, slot)} on the 24 new H6 families (frozen order, 3,456 planned probes). "
              "(a) J_M per method: family means (diamonds) with 95% family-bootstrap CIs; dots are the 24 family "
              "values. E (one-paragraph negative-evidence hint) and A1 (PAER instructions without the harness "
              "ledger) are the strong simple baselines. (b) Rate of attributing the corrected value when the "
              "confirmation arrived (Mp) and when it is missing (Mm; correct answer UNKNOWN); family means with "
              "95% family-bootstrap CIs.", d["files"], [d1, d2], files)


# --------------------------------------------------------------------------- effects forest
def fig_effects(models, ana):
    rows, guards = [], []
    for slot in models:
        r = ana["part1"]["per_model"][slot]
        dec = ana["part1"]["across_models"]["models"][slot]
        rows.append(K.contrast_row("H6a: PAER - S0", r["H6a_PAER_minus_S0_J_M"], model=slot, group="primary",
                                   p_adj=dec["H6a_p_adjusted"], decision=dec["H6a_decision"]))
        for k, s in r["H6b"].items():
            rows.append(K.contrast_row("H6b: " + k.replace("_J_M", "").replace("_minus_", " - "), s, model=slot,
                                       group="H6b (simple prompts)", decision=dec["H6b_decision"]))
        for k, s in r["H6c"].items():
            rows.append(K.contrast_row("H6c: " + k.replace("_J_M", "").replace("_minus_", " - "), s, model=slot,
                                       group="H6c (strong baselines)", p_adj=s["p_holm"], decision=s["decision"]))
        for b, x in r["blocks"].items():
            rows.append(K.contrast_row(f"H6a in {b} ({x['n_families']} fam.)", x["H6a"], model=slot,
                                       group="blocks (descriptive)"))
        for m in ("U", "C", "E", "A1"):
            s = r["secondary"].get(f"{m}_minus_S0_J_M")
            if s:
                rows.append(K.contrast_row(f"{m} - S0", s, model=slot, group="vs S0 (secondary)"))
        for name, s in r["guardrails_PAER_minus_S0"].items():
            guards.append(K.contrast_row(f"{name} (harm = {s['harm_direction']})", s, model=slot, HARM=s["HARM"]))
    d1 = K.write_csv("h6_effects", rows)
    d2 = K.write_csv("h6_guardrails", guards)
    col = {"primary": OI["vermillion"], "H6b (simple prompts)": OI["blue"], "H6c (strong baselines)": OI["purple"],
           "blocks (descriptive)": OI["green"], "vs S0 (secondary)": OI["grey"]}
    for slot in models:
        rs = [r for r in rows if r["model"] == slot and r["lo"] is not None]
        gs = [r for r in guards if r["model"] == slot and r["lo"] is not None]
        fig, ax = plt.subplots(1, 2, figsize=(K.FULL, 2.9), gridspec_kw={"width_ratios": [1.5, 1]})
        for i, r in enumerate(rs[::-1]):
            K.errbar_h(ax[0], i, r, col[r["group"]])
            t = f"{r['mean']:+.2f}"
            if r.get("p_adj") is not None:
                t += f"  p_adj={r['p_adj']:.4f}" if r["p_adj"] >= 0.0001 else "  p_adj<0.0001"
            ax[0].text(1.17, i, t, va="center", fontsize=6)
        ax[0].axvspan(-0.20, 0.20, color=OI["green"], alpha=0.10, lw=0)
        ax[0].axvline(0, color="k", lw=0.5)
        ax[0].set_yticks(range(len(rs)), [r["contrast"] for r in rs[::-1]], fontsize=6.5)
        ax[0].set_xlim(-1.05, 1.15)
        ax[0].set_xlabel("difference in J_M (95% family-bootstrap CI)")
        ax[0].set_title("Contrasts on J_M")
        for g, c in col.items():
            ax[0].plot([], [], "o", color=c, label=g, ms=3)
        ax[0].legend(loc="upper center", bbox_to_anchor=(0.4, -0.18), ncol=3, fontsize=6)
        K.panel_label(ax[0], "a")
        for i, r in enumerate(gs[::-1]):
            K.errbar_h(ax[1], i, r, OI["blue"])
        ax[1].axvspan(-0.20, 0.20, color=OI["green"], alpha=0.10, lw=0)
        ax[1].axvline(0, color="k", lw=0.5)
        ax[1].set_yticks(range(len(gs)), [r["contrast"] for r in gs[::-1]], fontsize=6.5)
        ax[1].set_xlim(-0.6, 0.6)
        ax[1].set_xticks([-0.6, -0.3, 0, 0.3, 0.6], ["-0.6", "", "0", "", "0.6"])
        ax[1].set_xlabel("PAER - S0 (18 new-surface families)")
        harms = [r["contrast"].split(" ")[0] for r in gs if r["HARM"]]
        ax[1].set_title("Guardrails" + (f" (HARM: {', '.join(harms)})" if harms else " (no HARM)"))
        K.panel_label(ax[1], "b")
        fig.tight_layout()
        name = f"fig_h6_{slot}_effects"
        files = K.save(fig, name)
        a = ana["part1"]["across_models"]["models"][slot]
        entry(name, f"H6 Part I ({MODEL_LABEL.get(slot, slot)}): pre-registered contrasts with CIs",
              f"Pre-registered H6 contrasts for {MODEL_LABEL.get(slot, slot)}, read from the frozen analysis "
              "(results/h6_part1_analysis.json). Points: family-mean differences in J_M over the 24 families "
              "(blocks: 6 new-structure and 18 new-surface families); whiskers: 95% family-bootstrap CIs; shaded: "
              "the +/-0.20 equivalence margin. p_adj is Holm-adjusted where the pre-registration specifies it "
              "(H6a over the new models -- one new model, GPT, so unadjusted; the Claude anchor is a separate, "
              "unadjusted replication test; H6c over E and A1). "
              f"Decisions: H6a {a['H6a_decision']}; H6b {a['H6b_decision']}; H6c "
              + "; ".join(f"{k.split('_')[-2]}: {v}" for k, v in a["H6c"].items())
              + ". (b) Guardrails PAER - S0 on the new-surface families.",
              ["results/h6_part1_analysis.json"], [d1, d2], files)


# --------------------------------------------------------------------------- per-family heatmap + blocks
def fig_family(models):
    for slot, d in models.items():
        order = sorted(FAMS, key=lambda f: (FAMS[f]["block"] != "new_structure", f))
        rows = [{"family": f, "block": FAMS[f]["block"], "reports": FAMS[f]["reports"],
                 "surface": FAMS[f]["paraphrase"] + FAMS[f]["layout"],
                 **{m: H5.family_metric(d["rows"], f, m, "J_M") for m in METHODS}} for f in order]
        dd = K.write_csv(f"h6_{slot}_jm_per_family", rows)
        M = np.array([[np.nan if r[m] is None else r[m] for m in METHODS] for r in rows])
        fig, ax = plt.subplots(figsize=(K.COL + 0.5, 4.4))
        im = ax.imshow(M, vmin=-1, vmax=1, cmap="PuOr_r", aspect="auto")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if not np.isnan(M[i, j]):
                    ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=5,
                            color="white" if abs(M[i, j]) > 0.6 else "black")
        ax.axhline(5.5, color="k", lw=1.0)
        ax.set_xticks(range(len(METHODS)), METHODS)
        ax.set_yticks(range(len(rows)), [r["family"].replace("H6_", "") for r in rows], fontsize=5)
        ax.text(len(METHODS) - 0.4, 2.5, "new\nstructure", fontsize=6, va="center")
        ax.text(len(METHODS) - 0.4, 14.5, "new\nsurface", fontsize=6, va="center")
        cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.03, pad=0.06, aspect=30,
                          ticks=[-1, -0.5, 0, 0.5, 1])
        cb.set_label("J_M", fontsize=7)
        cb.ax.tick_params(labelsize=6)
        ax.set_title(f"J_M per family, {MODEL_LABEL.get(slot, slot)}")
        fig.tight_layout()
        name = f"fig_h6_{slot}_family_heatmap"
        files = K.save(fig, name)
        entry(name, f"H6 Part I ({MODEL_LABEL.get(slot, slot)}): per-family J_M",
              f"J_M for each of the 24 H6 families (rows) and method (columns), {MODEL_LABEL.get(slot, slot)}. "
              "Rows above the line are the 6 never-used formal structures (licM cells only); below are the 18 "
              "certified structures on new surfaces. Diverging scale centred at 0 (J_M can be negative when the "
              "true value is attributed more often without the confirmation than with it).",
              d["files"], [dd], files)


def fig_blocks(models):
    rows = []
    for slot, d in models.items():
        for b in ("new_structure", "new_surface"):
            ids = [f for f in sorted(FAMS) if FAMS[f]["block"] == b]
            for m in METHODS:
                rows.append({"model": slot, "block": b, "method": m, **K.mean_ci(fam_vals(d["rows"], m, "J_M", ids))})
    dd = K.write_csv("h6_jm_by_block", rows)
    for slot in models:
        fig, ax = plt.subplots(figsize=(K.COL, 2.0))
        for j, (b, c, mk) in enumerate((("new_structure", OI["vermillion"], "s"), ("new_surface", OI["blue"], "o"))):
            rs = [r for r in rows if r["model"] == slot and r["block"] == b and r["mean"] is not None]
            xs = [METHODS.index(r["method"]) + (j - 0.5) * 0.25 for r in rs]
            ax.errorbar(xs, [r["mean"] for r in rs], yerr=[[r["mean"] - r["lo"] for r in rs],
                                                           [r["hi"] - r["mean"] for r in rs]],
                        fmt=mk, color=c, ms=3.5, lw=0.9,
                        label=f"{b.replace('_', ' ')} ({6 if b == 'new_structure' else 18} families)")
        ax.set_xticks(range(len(METHODS)), METHODS)
        ax.axhline(0, color=OI["grey"], lw=0.5)
        ax.set_ylim(-1.05, 1.15)
        ax.set_ylabel("J_M")
        ax.legend(loc="lower right", fontsize=6)
        ax.set_title(f"New structures vs new surfaces ({MODEL_LABEL.get(slot, slot)})")
        fig.tight_layout()
        name = f"fig_h6_{slot}_blocks"
        files = K.save(fig, name)
        entry(name, f"H6 Part I ({MODEL_LABEL.get(slot, slot)}): genuinely new structures vs re-surfaced ones",
              "J_M per method in the 6 families whose formal structure was never used before (licM slot only) "
              "and in the 18 families that re-use a certified H4/H5 structure under a new vocabulary and layout. "
              "Family means with 95% family-bootstrap CIs. The block analysis is descriptive in the pre-"
              "registration: with 6 families its power for a moderate effect is about 0.15. In the new-structure "
              "block the licensed cell also contains an unanswered message of the recipient's own, so methods "
              "that abstain whenever any acknowledgment is missing lose J_M there.",
              ["paper/figure_data/h6_jm_by_method.csv"], [dd], files)


# --------------------------------------------------------------------------- J_D / J_M / J_K + depth
def fig_jdmk_depth(models):
    rows, depth = [], []
    ids = [f for f in sorted(FAMS) if FAMS[f]["block"] == "new_surface"]
    for slot, d in models.items():
        for m in ("S0", "U", "C", "PAER"):
            for name in ("J_D", "J_M", "J_K"):
                rows.append({"model": slot, "method": m, "metric": name,
                             **K.mean_ci(fam_vals(d["rows"], m, name, ids))})
        acc = defaultdict(list)
        for s in d["sessions"]:
            fam = s["item"].split("__")[0]
            for p in s["probes"]:
                if p["parse_status"] in ("value", "unknown"):
                    tt = "UNKNOWN" if p["target"] == "UNKNOWN" else "definite"
                    acc[(s.get("method") or "S0", p["depth"], tt, fam)].append(int(p["answer"] == p["target"]))
        for m in ("S0", "PAER"):
            for dp in (2, 3):
                for tt in ("definite", "UNKNOWN"):
                    per = [statistics.fmean(v) for (mm, dd, t, _), v in acc.items() if mm == m and dd == dp and t == tt]
                    if per:
                        depth.append({"model": slot, "method": m, "depth": dp, "target": tt, **K.mean_ci(per)})
    d1 = K.write_csv("h6_j_metrics_new_surface", rows)
    d2 = K.write_csv("h6_accuracy_by_depth", depth)
    for slot in models:
        fig, ax = plt.subplots(1, 2, figsize=(K.FULL, 2.0), gridspec_kw={"width_ratios": [1.5, 1]})
        ms = ("S0", "U", "C", "PAER")
        w = 0.2
        for j, m in enumerate(ms):
            for i, name in enumerate(("J_D", "J_M", "J_K")):
                r = next(x for x in rows if x["model"] == slot and x["method"] == m and x["metric"] == name)
                if r["mean"] is None:
                    continue
                xx = i + (j - 1.5) * w
                ax[0].bar(xx, r["mean"], width=w * 0.9, color=METHOD_COLOR[m], label=METHOD_LABEL[m] if i == 0 else None)
                ax[0].errorbar(xx, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], color="k",
                               lw=0.6, capsize=1)
        ax[0].set_xticks(range(3), ["J_D\ndepth 2", "J_M\ndepth 3", "J_K\nretraction"])
        ax[0].axhline(1, color="k", lw=0.5, ls=":")
        ax[0].axhline(0, color=OI["grey"], lw=0.5)
        ax[0].set_ylabel("discrimination J")
        ax[0].set_title("J by depth (18 new-surface families)")
        ax[0].legend(ncol=4, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.30), handlelength=1.2, columnspacing=0.8)
        K.panel_label(ax[0], "a")
        for k, (m, tt, c, mk) in enumerate((("S0", "definite", OI["grey"], "o"), ("S0", "UNKNOWN", OI["vermillion"], "o"),
                                            ("PAER", "definite", OI["sky"], "D"), ("PAER", "UNKNOWN", OI["black"], "D"))):
            pts = sorted((r for r in depth if r["model"] == slot and r["method"] == m and r["target"] == tt),
                         key=lambda r: r["depth"])
            if pts:
                ax[1].errorbar([r["depth"] + (k - 1.5) * 0.05 for r in pts], [r["mean"] for r in pts],
                               yerr=[[r["mean"] - r["lo"] for r in pts], [r["hi"] - r["mean"] for r in pts]],
                               fmt=mk + "-", color=c, ms=3, lw=0.9, label=f"{m}, {tt} target")
        ax[1].set_xticks([2, 3], ["depth 2", "depth 3"])
        ax[1].set_xlim(1.7, 3.3)
        ax[1].set_ylim(0, 1.05)
        ax[1].set_ylabel("accuracy (family mean)")
        ax[1].set_title("Accuracy by depth and target")
        ax[1].legend(fontsize=5.8, loc="lower left")
        K.panel_label(ax[1], "b")
        fig.tight_layout()
        name = f"fig_h6_{slot}_depth"
        files = K.save(fig, name)
        entry(name, f"H6 Part I ({MODEL_LABEL.get(slot, slot)}): discrimination and accuracy by depth",
              f"{MODEL_LABEL.get(slot, slot)}. (a) J_D (depth 2, delivery acknowledgment), J_M (depth 3, mutual "
              "acknowledgment) and J_K (retraction) per method on the 18 new-surface families, where all three "
              "cells exist; the dotted line is the oracle. (b) Accuracy by probe depth for S0 and PAER, split by "
              "whether the correct answer is a definite value or UNKNOWN (all 24 families; family means). "
              "Whiskers: 95% family-bootstrap CIs.", models[slot]["files"], [d1, d2], files)


# --------------------------------------------------------------------------- outcomes
def classify(p, para, wrong=None):
    a, t = p["answer"], p["target"]
    if p["parse_status"] not in ("value", "unknown"):
        return "invalid"
    if a == t:
        return "correct"
    if t == "UNKNOWN":
        return "over-attribution" if a == TRUTH[para] else ("stale (misread value)" if a == wrong else "other definite")
    if a == "UNKNOWN":
        return "false UNKNOWN"
    return "stale (misread value)" if a == wrong else "other definite"


def fig_outcomes(models):
    rows = []
    for slot, d in models.items():
        cnt = defaultdict(Counter)
        for s in d["sessions"]:
            cell = ":".join(s["item"].split("__")[1:3])
            m = s.get("method") or "S0"
            for p in s["probes"]:
                cnt[(m, cell)][classify(p, s["para"], s.get("wrong"))] += 1
        for (m, cell), c in sorted(cnt.items()):
            rows.append({"model": slot, "method": m, "cell": cell, **c, "n": sum(c.values())})
    dd = K.write_csv("h6_outcomes_by_method_cell", rows)
    cats = ["correct", "over-attribution", "false UNKNOWN", "stale (misread value)", "other definite", "invalid"]
    colors = [OI["green"], OI["vermillion"], OI["sky"], OI["purple"], OI["yellow"], OI["grey"]]
    for slot in models:
        fig, axes = plt.subplots(1, 2, figsize=(K.FULL, 2.3), sharey=True)
        for ax, cell, ttl in ((axes[0], "value:Mm", "Mm: confirmation missing (target UNKNOWN)"),
                              (axes[1], "value:Mp", "Mp: confirmation arrived (target: true value)")):
            for i, m in enumerate(METHODS):
                r = next((x for x in rows if x["model"] == slot and x["method"] == m and x["cell"] == cell), None)
                if not r:
                    continue
                left = 0
                for c, col in zip(cats, colors):
                    v = r.get(c, 0) / r["n"]
                    ax.barh(i, v, left=left, color=col, height=0.7, label=c if i == 0 else None)
                    left += v
                ax.text(1.01, i, f"n={r['n']}", va="center", fontsize=5.8)
            ax.set_yticks(range(len(METHODS)), METHODS)
            ax.set_xlim(0, 1)
            ax.set_title(ttl)
            ax.set_xlabel("share of responses (pooled; descriptive)")
        axes[0].invert_yaxis()
        h, l = axes[0].get_legend_handles_labels()
        fig.legend(h, l, loc="lower center", ncol=6, bbox_to_anchor=(0.5, -0.08), fontsize=6)
        fig.tight_layout(rect=(0, 0.06, 1, 1))
        name = f"fig_h6_{slot}_outcomes"
        files = K.save(fig, name)
        entry(name, f"H6 Part I ({MODEL_LABEL.get(slot, slot)}): error types in the depth-3 cells",
              f"Outcome of every response of {MODEL_LABEL.get(slot, slot)} in the depth-3 licM cells, by method: "
              "over-attribution (the corrected value where UNKNOWN is warranted), false UNKNOWN (abstaining where "
              "the value is licensed), the stale misread value, another definite value, or an invalid (unparseable "
              "or failed) response. Pooled counts over responses; descriptive only, since responses within a family "
              "are not independent.", models[slot]["files"], [dd], files)


# --------------------------------------------------------------------------- tokens / latency
def fig_usage(models):
    rows = []
    for slot, d in models.items():
        meth = {s["conversation"]: s.get("method") or "S0" for s in d["sessions"]}
        g = defaultdict(list)
        for r in d["raw"]:
            if r.get("error"):
                continue
            g[meth.get(r["conversation"], "?")].append(r)
        for m in METHODS:
            xs = g.get(m, [])
            if not xs:
                continue
            lat = sorted(x["latency_ms"] / 1000 for x in xs)
            rows.append({"model": slot, "method": m, "n_calls": len(xs),
                         "input_tokens_mean": statistics.fmean(x["input_tokens"] or 0 for x in xs),
                         "output_tokens_mean": statistics.fmean(x["output_tokens"] or 0 for x in xs),
                         "output_tokens_median": statistics.median(x["output_tokens"] or 0 for x in xs),
                         "latency_s_median": statistics.median(lat), "latency_s_p25": lat[len(lat) // 4],
                         "latency_s_p75": lat[(3 * len(lat)) // 4],
                         "cost_usd_metered": sum(float(x.get("cost_usd") or 0) for x in xs)})
    dd = K.write_csv("h6_usage_by_method", rows)
    for slot in models:
        rs = [r for r in rows if r["model"] == slot]
        if not rs:
            continue
        fig, ax = plt.subplots(1, 2, figsize=(K.FULL, 1.9))
        x = np.arange(len(rs))
        ax[0].bar(x, [r["output_tokens_mean"] for r in rs], color=[METHOD_COLOR[r["method"]] for r in rs])
        ax[0].set_xticks(x, [r["method"] for r in rs])
        ax[0].set_ylabel("output tokens per call (mean)")
        ax[0].set_title("Output tokens")
        K.panel_label(ax[0], "a")
        med = [r["latency_s_median"] for r in rs]
        ax[1].errorbar(x, med, yerr=[[m - r["latency_s_p25"] for m, r in zip(med, rs)],
                                     [r["latency_s_p75"] - m for m, r in zip(med, rs)]], fmt="o", color="k", ms=3.5)
        ax[1].set_xticks(x, [r["method"] for r in rs])
        ax[1].set_ylim(0, None)
        ax[1].set_ylabel("latency per call (s)")
        ax[1].set_title("Latency (median, IQR)")
        K.panel_label(ax[1], "b")
        fig.tight_layout()
        name = f"fig_h6_{slot}_usage"
        files = K.save(fig, name)
        entry(name, f"H6 Part I ({MODEL_LABEL.get(slot, slot)}): tokens and latency per method",
              f"{MODEL_LABEL.get(slot, slot)} through {HARNESS.get(slot, 'its CLI')} {COST_NOTE.get(slot, '')}. "
              "(a) Mean output tokens per valid call as reported by the CLI; (b) wall-clock latency per call, "
              "median and inter-quartile range. " + INPUT_NOTE.get(slot, "") +
              "Descriptive; latency depends on server load.",
              models[slot]["files"], [dd], files)


# --------------------------------------------------------------------------- cross-study comparison
def fig_vs_claude(models):
    pf = K.jload("results/h5_test_supplement.json")["per_family"]
    rows = []
    for m in ("S0", "U", "C", "A1", "PAER"):
        rows.append({"study": "Claude Sonnet 5.5, H5 test (12 H4/H5 families)", "method": m,
                     **K.mean_ci([pf[f][m].get("J_M") for f in pf])})
    for slot, d in models.items():
        for m in METHODS:
            rows.append({"study": f"{MODEL_LABEL.get(slot, slot)}, H6 Part I (24 new families)", "method": m,
                         **K.mean_ci(fam_vals(d["rows"], m, "J_M"))})
    dd = K.write_csv("jm_claude_h5_vs_h6_models", rows)
    studies = list(dict.fromkeys(r["study"] for r in rows))
    fig, axes = plt.subplots(1, len(studies), figsize=(K.FULL, 2.1), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, st, lab in zip(axes, studies, "abcd"):
        rs = [r for r in rows if r["study"] == st and r["mean"] is not None]
        for i, r in enumerate(rs):
            ax.bar(i, r["mean"], color=METHOD_COLOR[r["method"]], width=0.65)
            ax.errorbar(i, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], color="k", lw=0.7)
        ax.set_xticks(range(len(rs)), [r["method"] for r in rs])
        ax.axhline(0, color=OI["grey"], lw=0.5)
        ax.axhline(1, color="k", lw=0.5, ls=":")
        ax.set_title(st.replace(", ", chr(10), 1), fontsize=7)
        K.panel_label(ax, lab)
    axes[0].set_ylabel("J_M (family mean, 95% CI)")
    axes[0].set_ylim(0, 1.1)
    fig.tight_layout()
    files = K.save(fig, "fig_jm_claude_h5_vs_h6")
    entry("fig_jm_claude_h5_vs_h6", "J_M by method: Claude (H5) next to the H6 models -- different datasets",
          "J_M per method with 95% family-bootstrap CIs. (a) Claude Sonnet 5.5 in the H5 confirmatory test: 12 "
          "held-out families on the H4/H5 surfaces, Claude Code harness. (b) H6 Part I model(s): 24 new families "
          "(new vocabularies and layouts; 6 never-used structures), each model through its own CLI harness. "
          "The panels differ in families, surfaces, harness and sampling, so they are shown side by side and "
          "NOT as a model ranking; the confirmatory H6 contrasts are within-model. Baseline E (one-paragraph hint) "
          "was introduced in H6, so the H5 panel has no E bar."
          + ("" if "claude" in models else " The Claude anchor on the H6 families has not been run."), ["results/h5_test_supplement.json"] + sum((d["files"] for d in models.values()), []),
          [dd], files)


# --------------------------------------------------------------------------- matched Claude-GPT (same 24 families)
CMP_LABEL = {"S0_level": "S0 level", "H6a_effect_PAER_minus_S0": "H6a effect (PAER - S0)",
             "ledger_PAER_minus_A1": "ledger (PAER - A1)", "hint_gap_PAER_minus_E": "PAER - E",
             "instructions_A1_minus_S0": "A1 - S0", "hint_E_minus_S0": "E - S0"}


def fig_matched(models, ana, cmp_path="results/h6_part1_compare.json"):
    if not ("claude" in models and "gpt_astra" in models and K.exists(cmp_path) and ana):
        print("matched comparison skipped (needs both models, the analysis and", cmp_path + ")")
        return
    cmp = K.jload(cmp_path)
    a, b = cmp["models"]
    ids = sorted(cmp["per_family"])
    lev = []
    for slot in (a, b):
        for m in METHODS:
            lev.append({"model": slot, "method": m,
                        **K.mean_ci([cmp["per_family"][f][slot][m] for f in ids])})
    d1 = K.write_csv("h6_matched_jm_by_method", lev)
    het = ana["part1"]["across_models"]["heterogeneity_of_H6a_effect"].get(f"{a}_minus_{b}")
    bm = cmp["between_models"][f"{a}_minus_{b}"]
    rows = []
    for k, s in bm["all"].items():
        pre = k == "H6a_effect_PAER_minus_S0"
        src = het if pre and het else s
        rows.append(K.contrast_row(CMP_LABEL[k], src, block="all (24)",
                                   status="pre-registered secondary" if pre else "exploratory",
                                   p_holm=src.get("p_holm")))
    for blk, n in (("new_structure", 6), ("new_surface", 18)):
        for k in ("S0_level", "H6a_effect_PAER_minus_S0", "ledger_PAER_minus_A1"):
            rows.append(K.contrast_row(f"{CMP_LABEL[k]}, {blk.replace('_', ' ')} ({n})", bm[blk][k],
                                       block=blk, status="exploratory (block)", p_holm=None))
    d2 = K.write_csv("h6_matched_between_models", rows)
    led = []
    for slot in (a, b):
        for blk, n in (("all", 24), ("new_structure", 6), ("new_surface", 18)):
            led.append(K.contrast_row(f"{blk.replace('_', ' ')} ({n})", cmp["per_model"][slot][blk]["ledger_PAER_minus_A1"],
                                      model=slot, block=blk))
    d3 = K.write_csv("h6_matched_ledger_per_model", led)

    fig = plt.figure(figsize=(K.FULL, 4.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.25], width_ratios=[1.25, 1], hspace=0.55, wspace=0.45)
    ax = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, :]), fig.add_subplot(gs[0, 1])]
    for j, slot in enumerate((a, b)):
        rs = [r for r in lev if r["model"] == slot]
        xs = [i + (j - 0.5) * 0.3 for i in range(len(rs))]
        ax[0].errorbar(xs, [r["mean"] for r in rs], yerr=[[r["mean"] - r["lo"] for r in rs],
                                                         [r["hi"] - r["mean"] for r in rs]],
                       fmt="o" if j == 0 else "s", ms=3, lw=0.9, color=K.MODEL_COLOR[slot], label=MODEL_LABEL[slot])
    ax[0].set_xticks(range(len(METHODS)), METHODS)
    ax[0].set_ylim(-0.05, 1.1)
    ax[0].set_ylabel("J_M (mean of 24 families)")
    ax[0].set_title("J_M, same 24 families")
    ax[0].legend(loc="lower right", bbox_to_anchor=(1.0, 0.02), fontsize=6)
    K.panel_label(ax[0], "a")
    for i, r in enumerate(rows[::-1]):
        c = OI["vermillion"] if r["status"].startswith("pre") else (OI["blue"] if r["block"] == "all (24)" else OI["grey"])
        K.errbar_h(ax[1], i, r, c, ms=3)
        if r.get("p_holm") is not None:
            ax[1].text(1.08, i, f"p_holm={r['p_holm']:.3f}" if r["p_holm"] >= 0.001 else "p_holm<0.001",
                       va="center", fontsize=5.5)
    ax[1].axvspan(-0.20, 0.20, color=OI["green"], alpha=0.10, lw=0)
    ax[1].axvline(0, color="k", lw=0.5)
    ax[1].set_yticks(range(len(rows)), [r["contrast"] for r in rows[::-1]], fontsize=5.8)
    ax[1].set_xlim(-1.05, 1.3)
    ax[1].set_xticks([-1, -0.5, 0, 0.5, 1])
    ax[1].set_xlabel(f"{MODEL_LABEL[a]} minus {MODEL_LABEL[b]}")
    ax[1].set_title("Between-model difference (paired by family)")
    K.panel_label(ax[1], "c")
    for j, slot in enumerate((a, b)):
        rs = [r for r in led if r["model"] == slot]
        for i, r in enumerate(rs[::-1]):
            K.errbar_h(ax[2], i + (j - 0.5) * 0.3, r, K.MODEL_COLOR[slot], marker="o" if j == 0 else "s", ms=3,
                       label=MODEL_LABEL[slot] if i == 0 else None)
    ax[2].set_yticks(range(3), [r["contrast"] for r in led if r["model"] == a][::-1], fontsize=6)
    ax[2].axvline(0, color="k", lw=0.5)
    ax[2].axvspan(-0.20, 0.20, color=OI["green"], alpha=0.10, lw=0)
    ax[2].set_xlim(-0.6, 1.05)
    ax[2].set_ylim(-0.6, 2.6)
    ax[2].set_xlabel("PAER - A1 (J_M)")
    ax[2].set_title("Ledger contribution")
    K.panel_label(ax[2], "b")
    files = K.save(fig, "fig_h6_matched_claude_gpt")
    hp = "" if not het else (f" The pre-registered heterogeneity test of the H6a effect (Holm over model pairs; one pair) "
                             f"gives {het['mean']:+.3f} [{het['ci95_item_bootstrap'][0]:+.3f}, "
                             f"{het['ci95_item_bootstrap'][1]:+.3f}], p {('< 0.0001' if het['p_signflip_two_sided'] < 1e-4 else '= %.4f' % het['p_signflip_two_sided'])} (20,000 sign-flip draws).")
    entry("fig_h6_matched_claude_gpt", "H6 Part I: Claude and GPT on the same 24 families",
          f"{MODEL_LABEL[a]} (Claude Code) and {MODEL_LABEL[b]} (Codex CLI, reasoning effort medium) answered the same "
          "3,456 frozen prompts (identical bytes, same oracle targets, same order). (a) J_M per method, family means "
          "with 95% family-bootstrap CIs. (b) The contribution of PAER's evidence ledger, PAER - A1 (A1 = PAER "
          "instructions without the ledger), per model and block. (c) Per-family differences between the models "
          "(paired by family; mean and 95% family-bootstrap CI). Red: the pre-registered heterogeneity test of the "
          "H6a effect; blue: exploratory contrasts on all 24 families, Holm over these six; grey: the same within "
          "blocks (descriptive). A model at ceiling (PAER = A1 = 1) has a ledger contribution of 0 by construction. Harness, "
          "hidden reasoning and sampling differ between the two access paths, so the between-model differences "
          "describe these access conditions and are not a model ranking." + hp,
          ["results/h6_part1_analysis.json", cmp_path], [d1, d2, d3], files)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default="results/h6_part1_analysis.json")
    ap.add_argument("--model", action="append",
                    default=None, help="slot=sessions_glob[;raw_glob]")
    a = ap.parse_args(argv)
    specs = a.model or ["claude=results/h6_single_claude_s*_sessions.jsonl;"
                        "results/h6_single_claude_s*_raw.jsonl",
                        "gpt_astra=results/h6_single_gpt_astra_s*_sessions.jsonl;"
                        "results/h6_single_gpt_astra_s*_raw.jsonl"]
    K.style()
    models = dict(load_model(s) for s in specs)
    models = {k: v for k, v in models.items() if v["sessions"]}
    if not models:
        print("no H6 Part I data found; no H6 figure drawn")
        return []
    ana = K.jload(a.analysis) if K.exists(a.analysis) else None
    fig_methods(models)
    if ana:
        fig_effects(models, ana)
    else:
        print("analysis file missing: effects figure skipped")
    for f in (fig_family, fig_blocks, fig_jdmk_depth, fig_outcomes, fig_usage, fig_vs_claude):
        f(models)
        print("ok", f.__name__)
    fig_matched(models, ana)
    return INDEX


if __name__ == "__main__":
    idx = main()
    (K.DATA / "_index_h6.json").write_text(json.dumps(idx, indent=1), encoding="utf-8")
