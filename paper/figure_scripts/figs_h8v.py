"""H8-V figure: validation of PAER v2 on unseen depth-5 structures (Claude Sonnet 5.5)."""

from __future__ import annotations

import matplotlib.pyplot as plt

import common as K

OI = K.OI
INDEX = []
METHODS = (("S0", "S0"), ("LVL", "LVL"), ("REC", "REC"), ("PAER11", "PAER" + chr(10) + "v1.1"), ("PAER2", "PAER" + chr(10) + "v2"))
TESTS = (("V1_PAER2_minus_PAER11_J_d5", "V1  PAER v2 − PAER v1.1"),
         ("V2_PAER2_minus_LVL_J_d5", "V2  PAER v2 − LVL"),
         ("V3_PAER2_minus_REC_J_d5", "V3  PAER v2 − REC"))


def entry(name, title, caption, sources, data, files):
    INDEX.append({"name": name, "title": title, "caption": caption, "sources": sources, "data": data, "files": files})


def _err(s):
    lo, hi = s["ci95_item_bootstrap"]
    return [[s["mean"] - lo], [hi - s["mean"]]]


def fig_results(path="results/h8v_analysis.json"):
    if not K.exists(path):
        print("H8-V analysis missing: skipped")
        return
    res = K.jload(path)
    sec, pri, g = res["secondary"], res["primary"], res["guardrails"]
    rows = []
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(K.FULL, 2.6), gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.55})
    # (a) d5 accuracy by method, plus PAER v2 at d3
    cols = (("acc_p", "p cell (target value)", OI["blue"], "o"),
            ("acc_m", "m cell (target UNKNOWN) = J", OI["vermillion"], "s"))
    xs = list(range(len(METHODS))) + [len(METHODS) + 0.4]
    labs = [l for _, l in METHODS] + ["PAER v2\nat d3"]
    for ci, (m, lab, col, mk) in enumerate(cols):
        for x, (key, _) in zip(xs, METHODS + (("PAER2", "d3"),)):
            d = "d3" if x == xs[-1] else "d5"
            s = sec[f"{key}|{d}|{m}"]
            a1.errorbar(x + (ci - 0.5) * 0.22, s["mean"], yerr=_err(s), fmt=mk, color=col, ms=3.5, lw=0.8,
                        capsize=1.5, label=lab if x == 0 else None)
            rows.append({"panel": "a", "method": key, "depth": d, "metric": m, "mean": s["mean"],
                         "ci_lo": s["ci95_item_bootstrap"][0], "ci_hi": s["ci95_item_bootstrap"][1]})
    a1.axvline(len(METHODS) - 0.3, color=OI["grey"], lw=0.4, ls=":")
    a1.hlines(0.90, xs[-1] - 0.45, xs[-1] + 0.45, color=OI["grey"], lw=0.6, ls="--")
    a1.text(xs[-1] - 0.45, 0.91, "G3 0.90", fontsize=5, va="bottom", ha="right", color=OI["grey"])
    a1.set_xticks(xs, labs, fontsize=6)
    a1.set_ylim(-0.05, 1.1)
    a1.set_ylabel("accuracy (mean over 9 structures)")
    a1.set_title("(a) depth 5: every method answers a value", loc="left")
    a1.legend(fontsize=5.5, loc="center left", frameon=False)
    # (b) pre-registered contrasts
    for i, (k, lab) in enumerate(TESTS):
        s = pri[k]
        a2.errorbar(s["mean"], i, xerr=_err(s), fmt="o", color=OI["black"], ms=3.5, lw=0.8, capsize=1.5)
        a2.text(s["ci95_item_bootstrap"][1] + 0.05, i, s["decision"].split(" (")[0], fontsize=5.5, ha="left",
                va="center")
        rows.append({"panel": "b", "test": k, "mean": s["mean"], "ci_lo": s["ci95_item_bootstrap"][0],
                     "ci_hi": s["ci95_item_bootstrap"][1], "p_holm": s["p_holm"], "decision": s["decision"]})
    gj = g["G1_joint_localization_PAER2_d5"]
    rows.append({"panel": "b", "test": "G1_joint", "mean": gj["mean"], "pass": gj["pass"]})
    a2.axvspan(-0.2, 0.2, color=OI["grey"], alpha=0.15, lw=0)
    a2.axvline(0, color=OI["grey"], lw=0.5)
    a2.set_yticks(range(len(TESTS)), [l for _, l in TESTS], fontsize=6)
    a2.set_ylim(len(TESTS) - 0.5, -0.5)
    a2.set_xlim(-0.6, 1.0)
    a2.set_xlabel("difference in J at depth 5")
    a2.set_title("(b) primary tests (Holm over 3)", loc="left")
    d1 = K.write_csv("h8v_results", rows)
    name = "fig_h8v_results"
    files = K.save(fig, name)
    entry(name, "H8-V: PAER v2 does not repair depth 5",
          "Pre-registered validation of PAER v2 on 9 unseen depth-5 contrast structures × 4 new surfaces "
          "(Claude Sonnet 5.5, 912 conversations). (a) Accuracy at depth 5 in the p cell (target the value) and "
          "the m cell (target UNKNOWN; for the contrast this equals J because p accuracy is 1). Every method "
          "answers the value in the m cell in most structures; PAER v2 reaches J = 0.13. At depth 3 PAER v2 gives "
          "m accuracy 0.81, below the G3 guardrail of 0.90. Controls (all target the value): accuracy 1.00 "
          "for every method. (b) Pre-registered contrasts in J at depth 5 with item-bootstrap 95% CIs (unit = "
          "structure); the grey band is the ±0.20 equivalence margin. Guardrail G1 (joint localization ≥ 0.70) "
          "fails at 0.13. Headline: no repair claim.", [path], [d1], files)


def main(argv=None):
    K.style()
    fig_results()
    return INDEX


if __name__ == "__main__":
    main()
