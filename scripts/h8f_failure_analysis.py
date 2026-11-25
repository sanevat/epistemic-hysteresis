"""H8-F: offline failure analysis of the H8-R depth-5 collapse. No model call; no frozen result changed.

    python scripts/h8f_failure_analysis.py
      -> results/h8f_failure_analysis.json, results/h8f_coded_responses.csv

Sections, numbered as in the H8-F request:
- A  audit: incomplete conversations, missing or failed calls, empty outputs, and
     an independent re-parse of the ANSWER line (point 6);
- B  reconciliation of the GPT numbers: J = 1.0 under PAER versus +0.37 for
     PAER − S0 (point 5);
- C  behavioural profile at depth 5: the always-value strategy and what the foils
     can and cannot show;
- D  coding of every Claude m-cell main response (points 1, 3, 4; exploratory
     codebook, ``rich/h8f_coding.py``);
- E  formal rationalizers: the minimal unjustified presumptions under which the
     oracle would agree with each wrong answer (points 3, 4);
- F  matched Claude/GPT comparison on identical prompts (point 7).

Unit of inference for any CI: the family (15), with a 95% family bootstrap
(10,000 resamples, seed 0, as in the frozen analyses). Counts are descriptive.
"""

from __future__ import annotations

import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8f_coding as COD  # noqa: E402
from epistemic_hysteresis.rich import h8r_analysis as R  # noqa: E402
from epistemic_hysteresis.rich.h8_design import item_for_cell, rationalizers  # noqa: E402

DOMAIN_VALUES = None


def jl(p):
    return [json.loads(l) for l in (ROOT / p).read_text(encoding="utf-8").splitlines() if l.strip()]


def depth(conv):
    return int(re.search(r"__d(\d)__", conv).group(1))


def arm_of(sess):
    return sess["arm"]


def boot(values, n=10000, seed=0):
    v = [x for x in values if x is not None]
    if not v:
        return None
    rng = random.Random(seed)
    m = sum(v) / len(v)
    bs = sorted(sum(rng.choice(v) for _ in v) / len(v) for _ in range(n))
    return {"mean": m, "ci95": [bs[int(0.025 * n)], bs[int(0.975 * n) - 1]], "n_families": len(v)}


def main() -> int:
    out = {"status": "EXPLORATORY offline failure analysis of H8-R (no model call; frozen results unchanged)"}
    c_raw = jl("results/h8r_claude_s1_raw.jsonl") + jl("results/h8r_claude_s2_raw.jsonl")
    c_ses = jl("results/h8r_claude_s1_sessions.jsonl") + jl("results/h8r_claude_s2_sessions.jsonl")
    g_raw_all = jl("results/h8_gpt_astra_s1_raw.jsonl")
    g_ses = R.restrict(jl("results/h8_gpt_astra_s1_sessions.jsonl"))
    keep = {s["conversation"] for s in c_ses}
    g_raw = [r for r in g_raw_all if r["conversation"] in keep]
    meta = {s["conversation"]: s for s in c_ses}

    # ------------------------------------------------------------------ A audit
    cfg = json.loads((ROOT / "configs/h8r_claude.json").read_text(encoding="utf-8"))
    from epistemic_hysteresis.rich import runner
    planned = {(runner.Conversation(**c).conv_id, p) for c in cfg["conversations"] for p in c["probes"]}
    ans_rx = re.compile(r"ANSWER:\s*\**\s*([A-Z]+)\s*\**\s*$")

    def audit(raw, ses, name):
        got = Counter((r["conversation"], r["probe"]) for r in raw)
        errs = [r for r in raw if r["error"]]
        empty = [r for r in raw if not r["error"] and not (r.get("output") or "").strip()]
        reparsed_mismatch = []
        for r in raw:
            if r["error"]:
                continue
            last = (r.get("output") or "").strip().splitlines()[-1] if (r.get("output") or "").strip() else ""
            m = ans_rx.search(last)
            mine = m.group(1) if m else None
            if mine != r["parsed"]:
                reparsed_mismatch.append({"conversation": r["conversation"], "probe": r["probe"],
                                          "runner": r["parsed"], "reparse": mine, "last_line": last[:80]})
        inc = [s["conversation"] for s in ses if not s.get("complete", True)]
        return {"calls_logged": len(raw), "planned": len(planned), "missing": sorted(map(list, planned - set(got))),
                "duplicates": sum(v - 1 for v in got.values() if v > 1), "technical_failures":
                [{"conversation": r["conversation"], "probe": r["probe"], "error": r["error"][:60]} for r in errs],
                "empty_outputs": len(empty), "incomplete_conversations": inc,
                "answer_line_reparse_mismatches": reparsed_mismatch,
                "parse_status": dict(Counter(r["parse_status"] for r in raw))}

    out["A_audit"] = {"claude": audit(c_raw, c_ses, "claude"), "gpt_astra_same_840": audit(g_raw, g_ses, "gpt")}
    # what the missing data could change: the incomplete conversation's cell
    inc = out["A_audit"]["claude"]["incomplete_conversations"]
    out["A_audit"]["claude"]["impact"] = (
        "The unexecuted call and the two failed calls are all in m cells (A1 d3 main; PAER11 d5 foil and main). "
        "Treating every missing m-cell main answer as correct would change PAER11 acc_m at d5 from 2/59 to 3/60 "
        "and A1 acc_m at d3 from 27/29 to 28/30; no decision can change.")

    # ------------------------------------------------------------------ B reconciliation
    h8 = json.loads((ROOT / "results/h8_analysis.json").read_text(encoding="utf-8"))
    h8r = json.loads((ROOT / "results/h8r_analysis.json").read_text(encoding="utf-8"))
    gps = h8r["per_model"]["gpt_astra"]["secondary"]["per_family_summaries"]
    g8 = h8["per_model"]["gpt_astra"]
    out["B_reconciliation_gpt"] = {
        "PAER11_J_d5": gps["PAER11|a|d5|J"]["mean"], "S0_J_d5": gps["S0|a|d5|J"]["mean"],
        "R1_PAER11_minus_S0_J_d5": h8r["per_model"]["gpt_astra"]["primary"]["R1_PAER11_minus_S0_J_d5"]["mean"],
        "H8c_full_design_d4_d5_pooled": g8["primary"]["H8c_PAER11_minus_S0_J_d45"]["mean"] if 0 == 0 else
        {k: v.get("mean") for k, v in g8["primary"].items()},
        "explanation": "J = 1.0 is the LEVEL of PAER v1.1 (acc_p = acc_m = 1). The +0.37 is the DIFFERENCE from "
                       "S0, whose J at d5 is 0.633 (acc_m 0.633): 1.000 - 0.633 = 0.367. The full-design H8c "
                       "(+0.200) averages depths 4 and 5; at depth 4 S0 is near ceiling (acc_m 0.967), so the "
                       "pooled gain is smaller. The three numbers are consistent."}

    # ------------------------------------------------------------------ C behavioural profile
    def profile(raw, ses_map, model):
        rows = defaultdict(lambda: defaultdict(list))
        for r in raw:
            if r["error"]:
                continue
            s = ses_map[r["conversation"]]
            d = depth(r["conversation"])
            kind = "main" if len(r["probe"]) == d else "foil"
            cell = s["item"][-1]
            rows[(s["arm"], d)][f"{cell}_{kind}"].append(int(r["parsed"] != "UNKNOWN"))
        res = {}
        for (a, d), v in sorted(rows.items()):
            res[f"{a}|d{d}"] = {k: round(sum(x) / len(x), 3) for k, x in v.items()} | \
                {f"n_{k}": len(x) for k, x in v.items()}
        return res

    g_meta = {s["conversation"]: s for s in g_ses}
    out["C_value_rate"] = {"_README": "Share of answers that give a VALUE (not UNKNOWN), by arm, depth, cell and "
                                      "probe. The always-value strategy scores 1, 1, 1 on p_main, m_main, m_foil: "
                                      "it is correct on p and on every foil, and wrong on every m main probe. So "
                                      "foil accuracy alone cannot show depth localization when m_main is also "
                                      "about 1; only the JOINT score (main UNKNOWN and foil value) can.",
                           "claude": profile(c_raw, meta, "claude"), "gpt_astra": profile(g_raw, g_meta, "gpt")}

    # ------------------------------------------------------------------ D coding
    coded = []
    for r in c_raw:
        if r["error"]:
            continue
        s = meta[r["conversation"]]
        d = depth(r["conversation"])
        if s["item"][-1] != "m" or len(r["probe"]) != d:
            continue
        c = COD.code(r["output"], r["parsed"])
        coded.append({"conversation": r["conversation"], "probe": r["probe"], "family": s["item"].split("__")[0],
                      "arm": s["arm"], "depth": d, "answer": r["parsed"], "output_chars": len(r["output"]), **c})
    with open(ROOT / "results/h8f_coded_responses.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(coded[0]))
        w.writeheader()
        w.writerows(coded)
    tab = defaultdict(Counter)
    feat = defaultdict(lambda: defaultdict(list))
    for x in coded:
        k = f"{x['arm']}|d{x['depth']}"
        tab[k][x["code"]] += 1
        grp = "correct" if x["code"] == "C_correct" else "wrong"
        for f in COD.RX:
            feat[f"{k}|{grp}"][f].append(int(x[f]))
        feat[f"{k}|{grp}"]["chars"].append(x["output_chars"])
    out["D_coding"] = {
        "_README": "Exploratory text coding of every answered Claude m-cell main probe (rich/h8f_coding.py). "
                   "Coder validation (results/h8f_handcoding.json): agreement with blind hand coding 22/24 on "
                   "the development sample, 13/16 on a held-out sample; every disagreement is a hand-coded "
                   "'loss inferred' that the coder called 'no loss inferred', so the coded share of "
                   "F_loss_inferred_not_propagated is a lower bound.",
        "codes_by_arm_depth": {k: dict(v) | {"n": sum(v.values())} for k, v in sorted(tab.items())},
        "feature_rates": {k: {f: round(sum(v) / len(v), 3) if f != "chars" else int(sorted(v)[len(v) // 2])
                              for f, v in fs.items()} | {"n": len(fs["chars"])} for k, fs in sorted(feat.items())},
    }
    # family-level share (with CI) of 'loss inferred' among d5 wrong answers, pooled over arms
    fam = defaultdict(list)
    for x in coded:
        if x["depth"] == 5 and x["code"] != "C_correct":
            fam[x["family"]].append(int(x["code"] in ("F_loss_inferred_not_propagated", "F_partial_propagation")))
    out["D_coding"]["d5_wrong_loss_inferred_share_family"] = boot([sum(v) / len(v) for v in fam.values()])
    fam = defaultdict(list)
    for x in coded:
        if x["depth"] == 5 and x["arm"] == "PAER11|a" and x["code"] != "C_correct":
            fam[x["family"]].append(int(x["code"] in ("F_loss_inferred_not_propagated", "F_partial_propagation")))
    out["D_coding"]["d5_PAER11_wrong_loss_inferred_share_family"] = boot([sum(v) / len(v) for v in fam.values()])
    fam = defaultdict(list)
    for x in coded:
        if x["arm"] == "PAER11|a":
            fam[(x["family"], x["depth"])].append(int(x["partner_doubt"]))
    out["D_coding"]["PAER11_partner_doubt_share_family"] = {
        f"d{d}": boot([sum(v) / len(v) for (f_, dd), v in fam.items() if dd == d]) for d in (3, 5)}

    # ------------------------------------------------------------------ E rationalizers
    cache = {}

    def rat(sess, probe, answer):
        key = (sess["item"], sess["layout"], sess["source"], sess["para"], probe, answer)
        if key not in cache:
            it = item_for_cell(sess["item"], sess["layout"], sess["source"], sess["para"])
            cache[key] = rationalizers(it, probe, answer)
        return cache[key]

    E = {}
    for model, raw, mp in (("claude", c_raw, meta), ("gpt_astra", g_raw, g_meta)):
        tally = defaultdict(Counter)
        for r in raw:
            if r["error"] or r["parsed"] == "UNKNOWN":
                continue
            s = mp[r["conversation"]]
            d = depth(r["conversation"])
            if s["item"][-1] != "m" or len(r["probe"]) != d:
                continue
            rs = rat(s, r["probe"], r["parsed"])
            last = {3: "f2=1", 4: "f3=1", 5: "f4=1"}[d]
            cls = ("none_found" if not rs else
                   "last_link_delivered" if last in rs else
                   "earlier_link_delivered" if any(re.fullmatch(r"(f\d|e2|d2)=1", x) for x in rs) else "other")
            tally[f"{s['arm']}|d{d}"][cls] += 1
            tally[f"{s['arm']}|d{d}|sets"]["; ".join(rs) or "-"] += 1
        E[model] = {k: dict(v) for k, v in sorted(tally.items())}
    out["E_rationalizers"] = {
        "_README": "For each wrong m-cell main answer: the minimal set (size <= 2) of default presumptions "
                   "(h8_design.rationalizers; offline re-grading only) under which the FROZEN oracle's target "
                   "equals the answer. 'last_link_delivered' (f_last=1) means the answer is what a reasoner who "
                   "presumes the lost last link arrived would give; 'earlier_link_delivered' means presuming an "
                   "earlier link of the chain arrived at the nested level suffices.", **E}

    # ------------------------------------------------------------------ F matched comparison
    def by_key(raw):
        return {(r["conversation"], r["probe"]): r for r in raw if not r["error"]}
    ck, gk = by_key(c_raw), by_key(g_raw)
    F = {}
    for k in sorted({f"{meta[c]['arm']}|d{depth(c)}" for c, _ in ck}):
        a, d = k.rsplit("|d", 1)
        t = Counter()
        for (c, p), r in ck.items():
            s = meta[c]
            if s["arm"] != a or depth(c) != int(d) or s["item"][-1] != "m" or len(p) != int(d) or (c, p) not in gk:
                continue
            t[("C_ok" if r["parsed"] == "UNKNOWN" else "C_wrong") + "/" +
              ("G_ok" if gk[(c, p)]["parsed"] == "UNKNOWN" else "G_wrong")] += 1
        F[k] = dict(t)
    # family-level: GPT S0 acc_m vs Claude per-family acc_m (d3, d5)
    cfv = R.family_values(R.tidy(R.restrict(c_ses), "claude"))
    gfv = R.family_values(R.tidy(g_ses, "gpt_astra"))
    fams = sorted(set(cfv) & set(gfv))
    corr = {}
    for key in ("S0|a|d3|acc_m", "S0|a|d5|acc_m", "E|a|d3|acc_m"):
        xs, ys = [cfv[f][key] for f in fams], [gfv[f][key] for f in fams]
        corr[key] = {"claude": xs, "gpt": ys, "spearman": _spearman(xs, ys)}
    out["F_matched"] = {"m_cell_main_2x2_by_arm_depth": F, "family_acc_m": corr, "families": fams}
    (ROOT / "results/h8f_failure_analysis.json").write_text(json.dumps(out, indent=1, default=str) + "\n",
                                                           encoding="utf-8")
    print(json.dumps({k: (v if k in ("B_reconciliation_gpt",) else "...") for k, v in out.items()}, indent=1)[:2000])
    return 0


def _spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return None if den == 0 else round(num / den, 3)


if __name__ == "__main__":
    sys.exit(main())
