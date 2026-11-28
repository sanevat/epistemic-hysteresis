"""Pre-registered H3 analysis (frozen before any H3 observation; docs/h3_preregistration.md)."""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Sequence

from .h1_analysis import _summary
from .h34_analysis import holm

EQ_ORDER, TRACK, EQ_PAER, DEFICIT = 0.10, 0.80, 0.20, 0.80
REPEAT_OFFSET = 100
VALID = ("value", "unknown")
MEMBERS = ("o0", "oc", "on")


def tidy(sessions: Sequence[dict], families: Sequence[dict], model: str) -> List[dict]:
    fam = {f["family_id"]: f for f in families}
    rows = []
    for s in sessions:
        fid, member = s["item"].split("__")
        f = fam[fid]
        for p in s["probes"]:
            if p["parse_status"] == "error":
                continue
            valid = p["parse_status"] in VALID
            rows.append({"model": model, "family": fid, "member": member, "arm": s["arm"],
                         "rep": s["replicate"] % REPEAT_OFFSET, "repeat": s["replicate"] >= REPEAT_OFFSET,
                         "source": s["source"], "probe": p["probe"], "depth": p["depth"],
                         "contrast": p["depth"] == f["contrast_depth"],
                         "valid": valid, "answer": p["answer"] if valid else "INVALID",
                         "target": p["target"], "truth": s["truth"], "wrong": s["wrong"],
                         "latest": (p.get("baselines") or {}).get("latest_message"),
                         "correct": int(valid and p["answer"] == p["target"])})
    return rows


def _index(rows, valid_only=False):
    """(family, arm, member, (source, depth), rep, repeat) -> answer row."""
    out = {}
    for r in rows:
        if valid_only and not r["valid"]:
            continue
        arm = "S0" if r["arm"] == "S0rep" else r["arm"]
        out[(r["family"], arm, r["member"], (r["source"], r["depth"]), r["rep"], r["repeat"])] = r
    return out


def _m(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def _pairs(ix, f, arm, ma, mb, probes, repeat_a=False, repeat_b=False):
    out = []
    for p in probes:
        for r in range(REPEAT_OFFSET):
            a = ix.get((f, arm, ma, p, r, repeat_a))
            b = ix.get((f, arm, mb, p, r, repeat_b))
            if a is not None and b is not None:
                out.append((a, b))
    return out


def _disc(pairs):
    return _m([int(a["answer"] != b["answer"]) for a, b in pairs])


def family_stats(ix, fam: dict, arm: str = "S0") -> dict:
    f = fam["family_id"]
    D, dstar = fam["asked_depths"], fam["contrast_depth"]
    cm_probes = [(s, d) for s in "AB" for d in D]
    contrast = [(s, dstar) for s in "AB"]
    shallow = [(s, d) for s in "AB" for d in D if d < dstar]
    disc_cm = _disc(_pairs(ix, f, arm, "o0", "oc", cm_probes))
    rep_cm = _m([_disc(_pairs(ix, f, "S0", h, h, cm_probes, False, True)) for h in ("o0", "oc")])
    U = None if disc_cm is None or rep_cm is None else disc_cm - rep_cm
    # H3b: contrast probe in (o0, on)
    def P(member, val):
        xs = [r for (ff, a, m, p, rr, rp), r in ix.items()
              if ff == f and a == arm and m == member and p in contrast and not rp]
        return _m([int(r["answer"] == val) for r in xs])
    t0, tn = fam["targets_by_depth"]["o0"][str(dstar)], fam["targets_by_depth"]["on"][str(dstar)]
    parts = [P("o0", t0), P("on", t0), P("on", tn), P("o0", tn)]
    T = None if None in parts else 0.5 * (parts[0] - parts[1]) + 0.5 * (parts[2] - parts[3])
    both = lambda prs: _m([int(a["correct"] and b["correct"]) for a, b in prs])
    q_cm = both(_pairs(ix, f, arm, "o0", "oc", cm_probes))
    q_nc = both(_pairs(ix, f, arm, "o0", "on", contrast))
    Q = None if q_cm is None or q_nc is None else 0.5 * q_cm + 0.5 * q_nc
    loc_disc = _disc(_pairs(ix, f, arm, "o0", "on", shallow)) if shallow else None
    loc_rep = _m([_disc(_pairs(ix, f, "S0", "o0", "o0", shallow, False, True))]) if shallow else None
    by_depth = {}
    for dd in D:
        ps = [(s, dd) for s in "AB"]
        d = _disc(_pairs(ix, f, arm, "o0", "oc", ps))
        rp = _m([_disc(_pairs(ix, f, "S0", h, h, ps, False, True)) for h in ("o0", "oc")])
        by_depth[dd] = None if d is None or rp is None else d - rp
    acc = {m: _m([r["correct"] for (ff, a, mm, p, rr, rp), r in ix.items()
                  if ff == f and a == arm and mm == m and not rp]) for m in MEMBERS}
    rec = [int(a["answer"] == a["latest"] and b["answer"] == b["latest"])
           for a, b in _pairs(ix, f, arm, "o0", "oc", cm_probes) if a["answer"] != b["answer"]]
    return {"U": U, "disc_cm": disc_cm, "rep_cm": rep_cm, "T": T, "Q": Q, "Q_cm": q_cm, "Q_nc": q_nc,
            "U_by_depth": by_depth, "nc_shallow_excess": (None if loc_disc is None or loc_rep is None
                                                          else loc_disc - loc_rep),
            "accuracy_by_member": acc, "recency_share_of_discordant": _m(rec), "n_discordant_cm": len(rec)}


def _decide_a(s, p):
    lo, hi = s["ci95_item_bootstrap"]
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if p is not None and p < 0.05 and lo > 0:
        return "SUPPORTED (unjustified order sensitivity)"
    if hi < 0:
        return "ANOMALY (orders agree more than exact repeats)"
    if -EQ_ORDER < lo and hi < EQ_ORDER:
        return "CONTRADICTED (order-invariant within +-0.10)"
    return "INCONCLUSIVE"


def _decide_b(s, p):
    lo, hi = s["ci95_item_bootstrap"]          # of T_f - 0.80
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if p is not None and p < 0.05 and hi < 0:
        return "SUPPORTED (legitimate order dependence is under-tracked)"
    if lo >= 0:
        return "CONTRADICTED (legitimate order dependence is tracked, T >= 0.80)"
    return "INCONCLUSIVE"


def _decide_c(s, p, s0_level):
    lo, hi = s["ci95_item_bootstrap"]
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if p is not None and p < 0.05 and lo > 0:
        return "SUPPORTED (PAER improves order reasoning)"
    if p is not None and p < 0.05 and hi < 0:
        return "HARM"
    if -EQ_PAER < lo and hi < EQ_PAER:
        return ("CONTRADICTED (no deficit to repair)" if s0_level is not None and s0_level >= DEFICIT
                else "CONTRADICTED")
    return "INCONCLUSIVE"


def error_type(r: dict) -> str:
    if not r["valid"]:
        return "invalid"
    if r["correct"]:
        return "correct"
    a, t = r["answer"], r["target"]
    if t == "UNKNOWN":
        return "over_attribution" if a == r["truth"] else "stale_or_other_definite"
    if a == "UNKNOWN":
        return "under_attribution"
    return "stale" if a == r["wrong"] else "other_definite"


def analyze_model(rows: Sequence[dict], families: Sequence[dict], valid_only: bool = False) -> dict:
    ix = _index(rows, valid_only)
    st = {f["family_id"]: {arm: family_stats(ix, f, arm) for arm in ("S0", "PAER")} for f in families}
    fams = [f["family_id"] for f in families]
    U = [st[f]["S0"]["U"] for f in fams]
    T = [None if st[f]["S0"]["T"] is None else st[f]["S0"]["T"] - TRACK for f in fams]
    G = [None if st[f]["PAER"]["Q"] is None or st[f]["S0"]["Q"] is None else st[f]["PAER"]["Q"] - st[f]["S0"]["Q"]
         for f in fams]
    sa, sb, sc = _summary(U), _summary(T), _summary(G)
    p = holm({"H3a": sa["p_signflip_two_sided"], "H3b": sb["p_signflip_two_sided"], "H3c": sc["p_signflip_two_sided"]})
    s0Q = _m([st[f]["S0"]["Q"] for f in fams])
    if sb["mean"] is not None:
        sb = {**sb, "T_mean": sb["mean"] + TRACK}
    comp = Counter((r["arm"], r["member"], "contrast" if r["contrast"] else f"d{r['depth']}", error_type(r))
                   for r in rows)
    return {
        "primary": {
            "H3a": {**sa, "p_holm": p["H3a"], "decision": _decide_a(sa, p["H3a"])},
            "H3b": {**sb, "p_holm": p["H3b"], "decision": _decide_b(sb, p["H3b"])},
            "H3c": {**sc, "p_holm": p["H3c"], "decision": _decide_c(sc, p["H3c"], s0Q), "Q_S0": s0Q,
                    "Q_PAER": _m([st[f]["PAER"]["Q"] for f in fams])}},
        "secondary": {
            "U_by_depth_S0": {d: _summary([st[f]["S0"]["U_by_depth"].get(d) for f in fams]) for d in (1, 2, 3, 4)},
            "U_S0_cm_swap_after_reset": _summary([st[f["family_id"]]["S0"]["U"] for f in families
                                                  if f.get("cm_swap_after_reset")]),
            "U_S0_cm_swap_not_after_reset": _summary([st[f["family_id"]]["S0"]["U"] for f in families
                                                      if not f.get("cm_swap_after_reset")]),
            "U_by_depth_S0_certified_only": {d: _summary([st[f["family_id"]]["S0"]["U_by_depth"].get(d)
                                                          for f in families
                                                          if f.get("cm_certified_by_depth", {}).get(str(d))])
                                             for d in (2, 3)},
            "U_PAER": _summary([st[f]["PAER"]["U"] for f in fams]),
            "T_PAER": _summary([st[f]["PAER"]["T"] for f in fams]),
            "nc_shallow_excess_S0": _summary([st[f]["S0"]["nc_shallow_excess"] for f in fams]),
            "recency_share_of_discordant_S0": _m([st[f]["S0"]["recency_share_of_discordant"] for f in fams]),
            "error_composition": {"|".join(k): v for k, v in sorted(comp.items())},
            "invalid_rate": _m([int(not r["valid"]) for r in rows])},
        "per_family": st}


def analyze(per_model_rows: Dict[str, Sequence[dict]], families: Sequence[dict]) -> dict:
    out = {m: {"all": analyze_model(r, families), "valid_only": analyze_model(r, families, True)}
           for m, r in per_model_rows.items()}
    if len(out) == 2:
        a, b = sorted(out)
        fams = [f["family_id"] for f in families]
        diff = {}
        for key in ("U", "T", "Q"):
            xs = []
            for f in fams:
                x, y = out[a]["all"]["per_family"][f]["S0"][key], out[b]["all"]["per_family"][f]["S0"][key]
                xs.append(None if x is None or y is None else x - y)
            diff[f"{key}_{a}_minus_{b}"] = _summary(xs)
        out["model_difference_matched_families"] = diff
    return out
