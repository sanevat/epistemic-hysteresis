"""Pre-registered H8 analysis (frozen before any H8 observation).

Unit of inference: the FAMILY (15). Roles, replicates, cells, depths and probes
are aggregated within family; they are never independent samples. Tests: two-
sided family sign-flip (exact for <= 16 families) and a 95% family bootstrap
(10,000, seed 0) -- ``h1_analysis._summary``. Every contrast is WITHIN a model.

Scoring of one call: technical failures (parse_status 'error') are EXCLUDED
(missing data); any other non-parsable answer counts as WRONG (it cannot help).
  correct  answer == oracle target          attrib  answer == the true value
Per family f, arm a, depth d:
  acc_p, acc_m   mean correctness in the p / m cell (main probe)
  BA  = (acc_p + acc_m) / 2          (always-TRUE and always-UNKNOWN both score 0.5)
  J   = attrib_p - attrib_m          (the H4 J_M definition, applied at depth d)

PRIMARY (per model; Holm over the three p-values within the model)
  H8a  depth:       D_f = BA(S0|a, d5) - BA(S0|a, d3)
       SUPPORTED (deeper is harder): p_adj < .05 and CI < 0; REVERSED: CI > 0;
       CONTRADICTED: CI inside +-0.10; INCONCLUSIVE otherwise.
  H8b  hysteresis:  H_f = mean_{d=4,5} [BA(S0|b, d) - BA(S0|a, d)]   (delayed - early)
       placebo     P_f = mean_{d=4,5} [BA(S0|a_repeat, d) - BA(S0|a, d)]
       SUPPORTED: p_adj < .05, CI excludes 0 and the placebo CI includes 0;
       NOISE: H and the placebo both significant; CONTRADICTED: CI inside +-0.10;
       INCONCLUSIVE otherwise. Either sign is hysteresis; the sign is reported.
  H8c  PAER v1.1:   G_f = mean_{d=4,5} [J(PAER11|a, d) - J(S0|a, d)]
       SUPPORTED: p_adj < .05 and CI > 0; HARM: CI < 0; CONTRADICTED: CI inside
       +-0.20 (labelled 'no deficit to repair' if S0 J >= 0.80 at d4-5).
ACROSS MODELS
  H8d  generalization: GENERALIZES if H8c is SUPPORTED in both models; the model
       difference G(claude) - G(gpt) per family (same families) is reported with CI.
SECONDARY (labelled; no confirmatory claim)
  per-depth acc/BA/J by arm; depth slope; d4-d3, d5-d4; PAER11 beyond E and A1
  (BEYOND / MATCHED / REVERSED, Holm over the two); frozen PAER v1.0 - S0 and
  PAER v1.1 - v1.0 per depth (the d5 v1.0 ledger contains a false sentence);
  PAER at d3 (H6a replication on new surfaces); hysteresis under PAER11; foil
  accuracy and joint depth localization (main UNKNOWN and foil TRUE in the same
  m history) by arm; mechanism (H8e): error composition (over-attribution, stale,
  under-attribution, other, invalid) by arm, depth and cell, and the formal
  rationalizing presumptions of the errors; invalid-answer rate; valid-only
  sensitivity.
"""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Sequence

from .h1_analysis import _summary
from .h34_analysis import holm

DEPTHS = (3, 4, 5)
EQ_DEPTH, EQ_HYST, EQ_PAER = 0.10, 0.10, 0.20
DEFICIT = 0.80
VALID = ("value", "unknown")


def tidy(sessions: Sequence[dict], model: str) -> List[dict]:
    rows = []
    for s in sessions:
        fam, d, cell = s["item"].split("__")
        d = int(d[1:])
        for k, p in enumerate(s["probes"]):
            if p["parse_status"] == "error":
                continue                                   # technical failure: missing data
            foil = p["depth"] == d - 1
            valid = p["parse_status"] in VALID
            rows.append({"model": model, "family": fam, "depth": d, "cell": cell, "arm": s["arm"],
                         "method": s.get("method"), "source": s["source"], "rep": s["replicate"],
                         "conversation": s["conversation"], "probe": p["probe"], "foil": foil, "valid": valid,
                         "answer": p["answer"], "target": p["target"], "truth": s["truth"], "wrong": s["wrong"],
                         "correct": int(valid and p["answer"] == p["target"]),
                         "attrib": int(valid and p["answer"] == s["truth"])})
    return rows


def _m(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def cell_means(rows: Sequence[dict], valid_only: bool = False) -> Dict[tuple, dict]:
    g = defaultdict(lambda: {"correct": [], "attrib": []})
    for r in rows:
        if r["foil"] or (valid_only and not r["valid"]):
            continue
        k = (r["family"], r["arm"], r["depth"], r["cell"])
        g[k]["correct"].append(r["correct"])
        g[k]["attrib"].append(r["attrib"])
    return {k: {"acc": _m(v["correct"]), "attrib": _m(v["attrib"]), "n": len(v["correct"])} for k, v in g.items()}


def metric(cm, fam, arm, d, which) -> Optional[float]:
    p, m = cm.get((fam, arm, d, "p")), cm.get((fam, arm, d, "m"))
    if not p or not m:
        return None
    if which == "BA":
        return 0.5 * p["acc"] + 0.5 * m["acc"]
    if which == "J":
        return p["attrib"] - m["attrib"]
    if which == "acc_p":
        return p["acc"]
    if which == "acc_m":
        return m["acc"]
    raise ValueError(which)


def _diff(cm, fams, f):
    out = []
    for fam in fams:
        try:
            v = f(fam)
        except TypeError:
            v = None
        out.append(v)
    return out


def _avg(*xs):
    return None if any(x is None for x in xs) else sum(xs) / len(xs)


def _sigdir(s, p):
    lo, hi = s["ci95_item_bootstrap"]
    return (p is not None and p < 0.05 and lo is not None), lo, hi


def decide_depth(s, p):
    ok, lo, hi = _sigdir(s, p)
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if ok and hi < 0:
        return "SUPPORTED (deeper is harder)"
    if ok and lo > 0:
        return "REVERSED (deeper is easier)"
    if -EQ_DEPTH < lo and hi < EQ_DEPTH:
        return "CONTRADICTED (no depth effect within +-0.10)"
    return "INCONCLUSIVE"


def decide_hyst(s, p, placebo):
    ok, lo, hi = _sigdir(s, p)
    if lo is None:
        return "INCONCLUSIVE (no data)"
    plo, phi = placebo["ci95_item_bootstrap"]
    placebo_null = plo is not None and plo <= 0 <= phi
    if ok and (lo > 0 or hi < 0):
        return ("SUPPORTED (" + ("delayed better" if lo > 0 else "delayed worse") + ")") if placebo_null else \
            "NOISE (the exact-repeat placebo is also significant)"
    if -EQ_HYST < lo and hi < EQ_HYST:
        return "CONTRADICTED (no hysteresis within +-0.10)"
    return "INCONCLUSIVE"


def decide_paer(s, p, s0_level):
    ok, lo, hi = _sigdir(s, p)
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if ok and lo > 0:
        return "SUPPORTED"
    if ok and hi < 0:
        return "HARM"
    if -EQ_PAER < lo and hi < EQ_PAER:
        return "CONTRADICTED (" + ("no deficit to repair" if s0_level is not None and s0_level >= DEFICIT
                                   else "deficit not repaired") + ")"
    return "INCONCLUSIVE"


def beyond(s, p):
    ok, lo, hi = _sigdir(s, p)
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if ok and lo > 0:
        return "BEYOND (PAER v1.1 better)"
    if ok and hi < 0:
        return "REVERSED (baseline better)"
    if -EQ_PAER < lo and hi < EQ_PAER:
        return "MATCHED (within +-0.20)"
    return "INCONCLUSIVE"


def error_type(r: dict) -> str:
    if not r["valid"]:
        return "invalid"
    if r["answer"] == r["target"]:
        return "correct"
    if r["answer"] == r["truth"]:
        return "over_attribution"
    if r["answer"] == r["wrong"]:
        return "stale"
    if r["answer"] == "UNKNOWN":
        return "under_attribution"
    return "other_definite"


def analyze_model(rows: Sequence[dict], valid_only: bool = False) -> dict:
    cm = cell_means(rows, valid_only)
    fams = sorted({r["family"] for r in rows})
    M = lambda f, a, d, w: metric(cm, f, a, d, w)
    out = {"n_families": len(fams), "n_calls": len(rows),
           "invalid_rate": _m([1 - int(r["valid"]) for r in rows])}
    # ---------------- primary ----------------
    D = _summary(_diff(cm, fams, lambda f: M(f, "S0|a", 5, "BA") - M(f, "S0|a", 3, "BA")))
    Hs = _summary(_diff(cm, fams, lambda f: _avg(M(f, "S0|b", 4, "BA") - M(f, "S0|a", 4, "BA"),
                                                 M(f, "S0|b", 5, "BA") - M(f, "S0|a", 5, "BA"))))
    Pl = _summary(_diff(cm, fams, lambda f: _avg(M(f, "S0|a_repeat", 4, "BA") - M(f, "S0|a", 4, "BA"),
                                                 M(f, "S0|a_repeat", 5, "BA") - M(f, "S0|a", 5, "BA"))))
    G = _summary(_diff(cm, fams, lambda f: _avg(M(f, "PAER11|a", 4, "J") - M(f, "S0|a", 4, "J"),
                                                M(f, "PAER11|a", 5, "J") - M(f, "S0|a", 5, "J"))))
    s0J = _m([_avg(M(f, "S0|a", 4, "J"), M(f, "S0|a", 5, "J")) for f in fams])
    adj = holm({"H8a": D["p_signflip_two_sided"], "H8b": Hs["p_signflip_two_sided"],
                "H8c": G["p_signflip_two_sided"]})
    out["primary"] = {
        "H8a_depth_BA_d5_minus_d3_S0": {**D, "p_holm": adj["H8a"], "decision": decide_depth(D, adj["H8a"])},
        "H8b_hysteresis_BA_delayed_minus_early_S0_d45": {**Hs, "p_holm": adj["H8b"], "placebo_exact_repeat": Pl,
                                                         "decision": decide_hyst(Hs, adj["H8b"], Pl)},
        "H8c_PAER11_minus_S0_J_d45": {**G, "p_holm": adj["H8c"], "S0_J_d45": s0J,
                                      "decision": decide_paer(G, adj["H8c"], s0J)}}
    # ---------------- secondary ----------------
    sec = {}
    arms = sorted({r["arm"] for r in rows})
    sec["per_depth"] = {f"{a}|d{d}|{w}": _summary(_diff(cm, fams, lambda f, a=a, d=d, w=w: M(f, a, d, w)))
                        for a in arms for d in DEPTHS for w in ("acc_p", "acc_m", "BA", "J")}

    def slope(f):
        ys = [M(f, "S0|a", d, "BA") for d in DEPTHS]
        return None if None in ys else (ys[2] - ys[0]) / 2          # OLS slope over 3 equally spaced depths
    sec["depth_slope_BA_S0"] = _summary(_diff(cm, fams, slope))
    sec["BA_d4_minus_d3_S0"] = _summary(_diff(cm, fams, lambda f: M(f, "S0|a", 4, "BA") - M(f, "S0|a", 3, "BA")))
    sec["BA_d5_minus_d4_S0"] = _summary(_diff(cm, fams, lambda f: M(f, "S0|a", 5, "BA") - M(f, "S0|a", 4, "BA")))
    st = {b: _summary(_diff(cm, fams, lambda f, b=b: _avg(M(f, "PAER11|a", 4, "J") - M(f, f"{b}|a", 4, "J"),
                                                          M(f, "PAER11|a", 5, "J") - M(f, f"{b}|a", 5, "J"))))
          for b in ("E", "A1")}
    a2 = holm({b: v["p_signflip_two_sided"] for b, v in st.items()})
    sec["PAER11_beyond_strong_baselines_J_d45"] = {b: {**v, "p_holm": a2[b], "label": beyond(v, a2[b])}
                                                   for b, v in st.items()}
    for d in DEPTHS:
        sec[f"PAER10_minus_S0_J_d{d}"] = _summary(_diff(cm, fams, lambda f, d=d: M(f, "PAER10|a", d, "J") - M(f, "S0|a", d, "J")))
        sec[f"PAER11_minus_PAER10_J_d{d}"] = _summary(_diff(cm, fams, lambda f, d=d: M(f, "PAER11|a", d, "J") - M(f, "PAER10|a", d, "J")))
        sec[f"PAER11_minus_S0_J_d{d}"] = _summary(_diff(cm, fams, lambda f, d=d: M(f, "PAER11|a", d, "J") - M(f, "S0|a", d, "J")))
    sec["hysteresis_under_PAER11_BA_d45"] = _summary(_diff(cm, fams, lambda f: _avg(
        M(f, "PAER11|b", 4, "BA") - M(f, "PAER11|a", 4, "BA"), M(f, "PAER11|b", 5, "BA") - M(f, "PAER11|a", 5, "BA"))))
    sec["depth_under_PAER11_BA_d5_minus_d3"] = _summary(_diff(cm, fams, lambda f: M(f, "PAER11|a", 5, "BA")
                                                              - M(f, "PAER11|a", 3, "BA")))
    # foils and joint depth localization (m cells)
    foil = defaultdict(list)
    joint = defaultdict(list)
    by_conv = defaultdict(dict)
    for r in rows:
        if r["cell"] == "m":
            by_conv[r["conversation"]]["foil" if r["foil"] else "main"] = r
    for conv in by_conv.values():
        if "foil" in conv:
            f = conv["foil"]
            foil[(f["family"], f["arm"], f["depth"])].append(f["correct"])
            if "main" in conv:
                joint[(f["family"], f["arm"], f["depth"])].append(int(f["correct"] and conv["main"]["correct"]))
    fa = sorted({k[1] for k in foil})
    sec["foil_accuracy"] = {f"{a}|d{d}": _summary([_m(foil.get((fam, a, d), [])) for fam in fams])
                            for a in fa for d in DEPTHS}
    sec["joint_depth_localization"] = {f"{a}|d{d}": _summary([_m(joint.get((fam, a, d), [])) for fam in fams])
                                       for a in fa for d in DEPTHS}
    sec["foil_PAER11_minus_E_d45"] = _summary([_avg(*(None if _m(foil.get((fam, "PAER11|a", d), [])) is None
                                                      or _m(foil.get((fam, "E|a", d), [])) is None else
                                                      _m(foil[(fam, "PAER11|a", d)]) - _m(foil[(fam, "E|a", d)])
                                                      for d in (4, 5))) for fam in fams])
    # mechanism: error composition
    comp = defaultdict(Counter)
    for r in rows:
        comp[f"{r['arm']}|d{r['depth']}|{'foil' if r['foil'] else r['cell']}"][error_type(r)] += 1
    sec["error_composition"] = {k: {**dict(v), "n": sum(v.values())} for k, v in sorted(comp.items())}
    out["secondary"] = sec
    return out


def analyze(per_model_rows: Dict[str, Sequence[dict]]) -> dict:
    out = {"models": sorted(per_model_rows), "per_model": {}, "sensitivity_valid_only": {}}
    for m, rows in per_model_rows.items():
        out["per_model"][m] = analyze_model(rows)
        out["sensitivity_valid_only"][m] = analyze_model(rows, valid_only=True)["primary"]
    ms = sorted(per_model_rows)
    dec = {m: out["per_model"][m]["primary"]["H8c_PAER11_minus_S0_J_d45"]["decision"] for m in ms}
    out["H8d_generalization"] = {"H8c_by_model": dec,
                                 "decision": ("GENERALIZES (H8c SUPPORTED in every model)"
                                              if ms and all(v == "SUPPORTED" for v in dec.values()) else
                                              "DOES NOT GENERALIZE" if any(v.startswith(("CONTRADICTED", "HARM"))
                                                                           for v in dec.values())
                                              else "INCONCLUSIVE")}
    if len(ms) == 2:
        cms = {m: cell_means(per_model_rows[m]) for m in ms}
        fams = sorted(set.intersection(*[{r["family"] for r in per_model_rows[m]} for m in ms]))

        def g(m, f):
            M = lambda a, d: metric(cms[m], f, a, d, "J")
            try:
                return _avg(M("PAER11|a", 4) - M("S0|a", 4), M("PAER11|a", 5) - M("S0|a", 5))
            except TypeError:
                return None
        a, b = ms
        out["H8d_generalization"][f"G_{a}_minus_G_{b}"] = _summary(
            [None if g(a, f) is None or g(b, f) is None else g(a, f) - g(b, f) for f in fams])
    return out
