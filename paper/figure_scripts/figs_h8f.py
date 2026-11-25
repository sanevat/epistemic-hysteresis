"""H8-F figures: offline failure analysis of the H8-R depth-5 collapse (exploratory)."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

import common as K

OI = K.OI
INDEX = []
ARMS = (("S0|a", "S0"), ("E|a", "E"), ("A1|a", "A1"), ("PAER11|a", "PAER v1.1"))
CODE_STYLE = (("C_correct", "correct (UNKNOWN)", OI["green"]),
              ("F_partial_propagation", "doubt carried to the other agent, value still given", OI["sky"]),
              ("F_loss_inferred_not_propagated", "loss inferred, then dismissed", OI["orange"]),
              ("F_no_loss_inferred", "no loss inferred", OI["vermillion"]),
              ("F_format", "format", OI["grey"]))


def entry(name, title, caption, sources, data, files):
    INDEX.append({"name": name, "title": title, "caption": caption, "sources": sources, "data": data, "files": files})


def fig_failure(path="results/h8f_failure_analysis.json"):
    if not K.exists(path):
        print("H8-F analysis missing: skipped")
        return
    res = K.jload(path)
    rows = []
    fig = plt.figure(figsize=(K.FULL, 5.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.05], hspace=0.95, wspace=0.3)
    # (a) value rate at depth 5: p main, m main, m foil
    ax = fig.add_subplot(gs[0, 0])
    probes = (("p_main", "p main\n(target value)"), ("m_main", "m main\n(target UNKNOWN)"),
              ("m_foil", "m foil, depth 4\n(target value)"))
    w = 0.1
    for k, (arm, lab) in enumerate(ARMS):
        for mi, (m, mk) in enumerate((("claude", "o"), ("gpt_astra", "s"))):
            v = res["C_value_rate"][m].get(f"{arm}|d5", {})
            xs = [j + (k * 2 + mi - 3.5) * w for j in range(3)]
            ys = [v.get(p) for p, _ in probes]
            ax.plot(xs, ys, mk, color=K.MODEL_COLOR[m], ms=3.2, mfc=K.MODEL_COLOR[m] if mi == 0 else "white",
                    label=(K.MODEL_LABEL[m] if k == 0 else None))
            for p, y in zip(probes, ys):
                rows.append({"panel": "a", "model": m, "arm": arm, "depth": 5, "probe": p[0], "value_rate": y})
    for j in range(3):
        ax.axvline(j + 0.5, color=OI["grey"], lw=0.3) if j < 2 else None
    ax.set_xticks(range(3), [l for _, l in probes], fontsize=6)
    ax.set_ylim(-0.05, 1.08)
    ax.set_ylabel("share answering a value")
    ax.set_title("(a) depth 5: share of value answers", loc="left")
    ax.legend(fontsize=5.6, loc="lower left")
    ax.text(2.0, 0.45, "within each group:\nS0, E, A1, PAER v1.1", fontsize=5, ha="center", color=OI["grey"])
    # (b) code composition, Claude m main
    ax = fig.add_subplot(gs[0, 1])
    cats = [(a, d) for a, _ in ARMS for d in (3, 5)]
    tab = res["D_coding"]["codes_by_arm_depth"]
    bottom = np.zeros(len(cats))
    for code, lab, col in CODE_STYLE:
        vals = np.array([tab.get(f"{a}|d{d}", {}).get(code, 0) / max(tab.get(f"{a}|d{d}", {}).get("n", 1), 1)
                         for a, d in cats])
        ax.bar(range(len(cats)), vals, bottom=bottom, color=col, width=0.75, label=lab, lw=0)
        for (a, d), v in zip(cats, vals):
            rows.append({"panel": "b", "model": "claude", "arm": a, "depth": d, "code": code, "share": float(v),
                         "n": tab.get(f"{a}|d{d}", {}).get("n")})
        bottom += vals
    ax.set_xticks(range(len(cats)), [f"{dict(ARMS)[a].replace('PAER v1.1', 'PAER')}\nd{d}" for a, d in cats], fontsize=5.6)
    ax.set_ylim(0, 1)
    ax.set_ylabel("share of m-cell main answers")
    ax.set_title("(b) Claude: coded reasoning, m cell", loc="left")
    ax.legend(fontsize=5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, frameon=False)
    # (c) PAER v1.1 features: d3 correct vs d5 wrong
    ax = fig.add_subplot(gs[1, 0])
    fr = res["D_coding"]["feature_rates"]
    feats = (("recognized", "mentions the\nmissing last link"), ("forced_loss", "infers a loss"),
             ("dismissed", "declares it\nirrelevant"), ("partner_doubt", "doubt attributed\nto the other agent"),
             ("content_grounding", "levels grounded on\n'correction delivered'"))
    for k, (grp, lab, col) in enumerate((("PAER11|a|d3|correct", "PAER v1.1, d3, correct (n = 60)", OI["green"]),
                                         ("PAER11|a|d5|wrong", "PAER v1.1, d5, wrong (n = 57)", OI["vermillion"]))):
        ys = [fr[grp][f] for f, _ in feats]
        ax.bar(np.arange(len(feats)) + (k - 0.5) * 0.38, ys, width=0.36, color=col, label=lab, lw=0)
        for (f, _), y in zip(feats, ys):
            rows.append({"panel": "c", "group": grp, "feature": f, "rate": y})
    ax.set_xticks(range(len(feats)), [l for _, l in feats], fontsize=5.2, rotation=30, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("share of answers")
    ax.set_title("(c) Claude, PAER v1.1: what the text does", loc="left")
    ax.legend(fontsize=5.4, loc="upper left")
    # (d) matched outcomes on identical prompts, S0 m main
    ax = fig.add_subplot(gs[1, 1])
    F = res["F_matched"]["m_cell_main_2x2_by_arm_depth"]
    keys = [("S0|a|d3", "S0 d3"), ("S0|a|d5", "S0 d5"), ("E|a|d5", "E d5"), ("A1|a|d5", "A1 d5"),
            ("PAER11|a|d5", "PAER v1.1 d5")]
    cells = (("C_ok/G_ok", "both correct", OI["green"]), ("C_wrong/G_ok", "only Claude wrong", OI["orange"]),
             ("C_wrong/G_wrong", "both wrong", OI["vermillion"]), ("C_ok/G_wrong", "only GPT wrong", OI["blue"]))
    bottom = np.zeros(len(keys))
    for c, lab, col in cells:
        vals = np.array([F.get(k, {}).get(c, 0) / max(sum(F.get(k, {}).values()), 1) for k, _ in keys])
        ax.barh(range(len(keys)), vals, left=bottom, color=col, label=lab, height=0.7, lw=0)
        for (k, _), v in zip(keys, vals):
            rows.append({"panel": "d", "cell": k, "outcome": c, "share": float(v), "n": sum(F.get(k, {}).values())})
        bottom += vals
    ax.set_yticks(range(len(keys)), [l for _, l in keys], fontsize=6)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("share of identical m-cell main prompts")
    ax.set_title("(d) Claude vs GPT on identical prompts", loc="left")
    ax.legend(fontsize=5, loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=4, frameon=False)
    d1 = K.write_csv("h8f_failure", rows)
    name = "fig_h8f_failure"
    files = K.save(fig, name)
    entry(name, "H8-F [exploratory]: how Claude fails at depth 5",
          "Offline failure analysis of H8-R (no model call). (a) Share of answers giving a value instead of "
          "UNKNOWN at depth 5, by method (S0, E, A1, PAER v1.1 from left to right in each group), for Claude "
          "Sonnet 5.5 (filled) and GPT-6 Astra (open) on identical prompts. Claude gives a value in about 97% of "
          "m-cell main probes under every method, which is the always-value pattern: it makes the depth-4 foils "
          "and the p cells correct without showing depth localization. (b) Exploratory coding of Claude's written "
          "reasoning on every m-cell main probe (rich/h8f_coding.py; agreement with blind hand coding 22/24 on "
          "the development sample and 13/16 on a held-out sample, all disagreements undercounting 'loss "
          "inferred'). (c) Text features of PAER v1.1 answers: correct at depth 3 against wrong at depth 5. The "
          "marker that separates them is whether doubt is attributed to the other agent (97% against 5%); the "
          "missing link is usually noticed at depth 5. (d) Outcome pairs on the identical m-cell main prompts; "
          "no prompt is answered correctly by Claude and wrongly by GPT. Counts are descriptive (calls, not "
          "families).", [path], [d1], files)


def fig_ladder(path="results/h8f_oracle_verification.json"):
    if not K.exists(path):
        print("H8-F oracle verification missing: skipped")
        return
    fig, axs = plt.subplots(1, 2, figsize=(K.FULL, 2.5), gridspec_kw={"width_ratios": [1, 1.7]})
    links = ["correction", "reply", "conf. 1", "conf. 2", "conf. 3"]
    rows = []
    for ax, d, path_ in ((axs[0], 3, ["reply", "correction"]),
                         (axs[1], 5, ["conf. 2", "conf. 1", "reply", "correction"])):
        n = d
        ax.set_xlim(0.4, n + 0.9)
        ax.set_ylim(-0.6, 4.6 if d == 5 else 2.6)
        ylinks = links[:d] if d == 5 else links[:3]
        ax.set_yticks(range(len(ylinks)), ylinks, fontsize=6)
        for lv in range(1, n + 1):
            ax.axvline(lv, color=OI["grey"], lw=0.3, ls=":")
        ys = [ylinks.index(x) for x in path_]
        xs = list(range(1, len(path_) + 1))
        ax.plot(xs, ys, "o-", color=OI["black"], ms=4, lw=1.2, label="formal: doubted link in the witness history")
        ax.plot([n], [-0.3], "D", color=OI["black"], ms=4)
        ax.annotate("innermost: no correction\nreceived -> UNKNOWN", (n, -0.3), xytext=(n - 0.15, 0.55 if d == 3 else 1.1),
                    fontsize=5.2, ha="right", arrowprops=dict(arrowstyle="-", lw=0.4))
        for x, y in zip(xs, ys):
            rows.append({"depth": d, "level": x, "doubted_link": ylinks[y]})
        if d == 5:
            ax.axvspan(0.5, 1.5, color=OI["vermillion"], alpha=0.12, lw=0)
            ax.text(1.0, 4.35, "Claude's d5 text\nstops here (95%)", fontsize=5.2, ha="center", va="top",
                    color=OI["vermillion"])
        else:
            ax.axvspan(0.5, 2.5, color=OI["green"], alpha=0.10, lw=0)
            ax.text(1.5, 2.4, "Claude PAER v1.1 d3:\ncarried through (97%)", fontsize=5.2, ha="center", va="top",
                    color=OI["green"])
        ax.set_xticks(range(1, n + 1), [f"L{k}\n{'r' if k % 2 else 's'}" for k in range(1, n + 1)], fontsize=6)
        ax.set_xlabel("level of the question (agent: r recipient, s source)")
        ax.set_title(f"({'ab'[d == 5]}) depth {d}, cell m", loc="left")
    axs[0].set_ylabel("link whose delivery is in doubt")
    d1 = K.write_csv("h8f_ladder", rows)
    name = "fig_h8f_ladder"
    files = K.save(fig, name)
    entry(name, "H8-F: the uncertainty-propagation ladder that the depth-5 answer requires",
          "Formal witness, computed by the independent re-implementation of the oracle (rich/h8f_oracle.py; it "
          "agrees with the frozen oracle on all 22,320 compared item-chain pairs). At each level of the question "
          "the agent of that level keeps its fewest-failure histories. Shown is the history that makes the nested "
          "belief fail, and in it the link whose delivery is in doubt. Each perspective shift moves the doubt one "
          "link earlier in the confirmation chain, until the innermost agent, in that history, never received the "
          "correction. Depth 3 needs two such shifts and depth 5 needs four. Shaded: how far Claude's written "
          "reasoning with PAER v1.1 carries the doubt. At depth 3, 97% of correct answers attribute the doubt to "
          "the other agent. At depth 5, 95% of wrong answers stop at the first level and evaluate every deeper "
          "level on the delivered correction (descriptive text coding; Figure fig_h8f_failure).",
          [path, "results/h8f_failure_analysis.json"], [d1], files)


def main(argv=None):
    K.style()
    fig_failure()
    fig_ladder()
    return INDEX


if __name__ == "__main__":
    main()
