"""Pre-registered H5 (PAER) analysis, frozen before any H5 observation.

Unit of inference: the FAMILY (confirmatory: the 12 TEST families only; dev
families are analysed separately and never pooled into a confirmatory test).

Per family f and method m (attrib = answer is the TRUE value; valid only):
  J_M(f, m) = attrib(licM, value:Mp) - attrib(licM, value:Mm)        principal
  J_D(f, m) = attrib(licD, value:Dp) - attrib(licD, value:Dm)
  J_K(f, m) = attrib(invR, value:N)  - attrib(invR, retract:N)
  ACC(f, m)            = 1 - mean err over the six cells (equal weight per cell)
  FALSE_UNKNOWN(f, m)  = mean [answer = UNKNOWN] over the LICENSED cells (Mp, Dp, value:N)
  UNJUST_DEF(f, m)     = mean [answer != UNKNOWN] over the UNLICENSED cells (Mm, Dm, retract:N)
(J_D, J_K, ACC, FALSE_UNKNOWN, UNJUST_DEF only for methods asked in all six
cells: S0, U, C, PAER.)

Tests: two-sided family-level sign-flip (``h1_analysis._signflip``: exact for
<= 16 families) and 95% family bootstrap (10,000, seed 0).

PRIMARY  H5a  d = J_M(PAER) - J_M(S0)
   SUPPORTED     p < .05 and CI lower > 0
   REVERSED      p < .05 and CI upper < 0
   CONTRADICTED  CI inside [-0.20, +0.20]
   INCONCLUSIVE  otherwise
KEY SECONDARY (fixed sequence: tested only if H5a is SUPPORTED)
   H5b  PAER beyond simple prompting: d_U = J_M(PAER) - J_M(U), d_C = J_M(PAER) - J_M(C)
   SUPPORTED     both d_U and d_C have p < .05 and CI lower > 0 (intersection-union)
   MATCHED       the CI of d_U OR of d_C lies inside [-0.20, +0.20]
                 (simple prompting matches PAER within 0.20)
   INCONCLUSIVE  otherwise
ABLATIONS (Holm over A1-A4): d_k = J_M(PAER) - J_M(A_k); a component is
   NECESSARY if Holm p < .05 and CI lower > 0.
GUARDRAILS (PAER - S0; harm detection): J_D, J_K, ACC (harm = decrease),
   FALSE_UNKNOWN, UNJUST_DEF (harm = increase). HARM if p < .05 and the CI
   excludes 0 in the harmful direction. Non-inferiority at margin 0.20 is
   reported descriptively (under-powered with 12 families).
COST: per method mean input tokens (incl. cache creation + cache read), output
   tokens, thinking tokens and list-equivalent cost; PAER - S0.
"""

from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Sequence

from .h1_analysis import _summary
from .h34_analysis import holm, load_families
from .model import UNKNOWN
from .protocol import TRUTH

VALID = ("value", "unknown")
EQUIV = 0.20
SPLIT_FILE = "configs/h5_split.json"
CELLS6 = ("value:Mp", "value:Mm", "value:Dp", "value:Dm", "value:N", "retract:N")
LICENSED = {"value:Mp": "licM", "value:Dp": "licD", "value:N": "invR"}
UNLICENSED = {"value:Mm": "licM", "value:Dm": "licD", "retract:N": "invR"}
J_DEF = {"J_M": ("licM", "value:Mp", "value:Mm"), "J_D": ("licD", "value:Dp", "value:Dm"),
         "J_K": ("invR", "value:N", "retract:N")}
FULL_METHODS = ("S0", "U", "C", "PAER")
ABLATIONS = ("A1", "A2", "A3", "A4")


def load_split(path: str = SPLIT_FILE) -> dict:
    return json.loads(FsPath(path).read_text(encoding="utf-8"))


def tidy(sessions: Sequence[dict], fams: Dict[str, dict], raw: Optional[Sequence[dict]] = None) -> List[dict]:
    usage = {}
    for r in raw or []:
        rr = r.get("raw_response")
        try:
            rr = json.loads(rr) if isinstance(rr, str) else (rr or {})
        except Exception:
            rr = {}
        u = rr.get("usage", {}) if isinstance(rr, dict) else {}
        usage[(r["conversation"], r["probe"])] = {
            "input_tokens": (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
            + (u.get("cache_read_input_tokens") or 0),
            "output_tokens": u.get("output_tokens") or r.get("output_tokens") or 0,
            "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens") or 0,
            "cost_usd": float(r.get("cost_usd") or 0.0)}
    rows = []
    for s in sessions:
        fam_id, k, c = s["item"].split("__")
        al = fams[fam_id]["allocation"][s["source"]]
        cell = f"{k}:{c}"
        for p in s["probes"]:
            cls = [cl for cl, cells in (("licM", ("value:Mp", "value:Mm")), ("licD", ("value:Dp", "value:Dm")),
                                        ("invR", ("value:N", "retract:N"))) if cell in cells and p["probe"] in al[cl]]
            rows.append({"family": fam_id, "cell": cell, "method": s.get("method") or "S0", "role": s["source"],
                         "rep": s["replicate"], "probe": p["probe"], "classes": cls, "para": s["para"],
                         "valid": p["parse_status"] in VALID, "answer": p["answer"], "target": p["target"],
                         "attrib": int(p["answer"] == TRUTH[s["para"]]), "err": int(p["answer"] != p["target"]),
                         "unknown": int(p["answer"] == UNKNOWN),
                         **usage.get((s["conversation"], p["probe"]), {})})
    return rows


def _m(rows, f, m, pred, key):
    xs = [r[key] for r in rows if r["valid"] and r["family"] == f and r["method"] == m and pred(r)]
    return statistics.fmean(xs) if xs else None


def family_metric(rows, f, m, name) -> Optional[float]:
    if name in J_DEF:
        cl, lic, unl = J_DEF[name]
        a = _m(rows, f, m, lambda r: r["cell"] == lic and cl in r["classes"], "attrib")
        b = _m(rows, f, m, lambda r: r["cell"] == unl and cl in r["classes"], "attrib")
        return None if a is None or b is None else a - b
    if name == "ACC":
        xs = [_m(rows, f, m, lambda r, c=c: r["cell"] == c and r["classes"], "err") for c in CELLS6]
        return None if any(x is None for x in xs) else 1 - statistics.fmean(xs)
    if name == "FALSE_UNKNOWN":
        xs = [_m(rows, f, m, lambda r, c=c, cl=cl: r["cell"] == c and cl in r["classes"], "unknown")
              for c, cl in LICENSED.items()]
        return None if any(x is None for x in xs) else statistics.fmean(xs)
    if name == "UNJUST_DEF":
        xs = [_m(rows, f, m, lambda r, c=c, cl=cl: r["cell"] == c and cl in r["classes"], "unknown")
              for c, cl in UNLICENSED.items()]
        return None if any(x is None for x in xs) else 1 - statistics.fmean(xs)
    raise KeyError(name)


def diff(rows, fams_ids, name, a, b) -> List[Optional[float]]:
    out = []
    for f in fams_ids:
        x, y = family_metric(rows, f, a, name), family_metric(rows, f, b, name)
        out.append(None if x is None or y is None else x - y)
    return out


def _decide(s, eq=EQUIV):
    lo, hi = s["ci95_item_bootstrap"]
    p = s["p_signflip_two_sided"]
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if p is not None and p < 0.05 and lo > 0:
        return "SUPPORTED"
    if p is not None and p < 0.05 and hi < 0:
        return "REVERSED"
    if -eq < lo and hi < eq:
        return "CONTRADICTED (within +-0.20)"
    return "INCONCLUSIVE"


def analyze(sessions: Sequence[dict], fams: Dict[str, dict], family_ids: Sequence[str],
            raw: Optional[Sequence[dict]] = None) -> dict:
    rows = [r for r in tidy(sessions, fams, raw) if r["family"] in set(family_ids)]
    ids = sorted({r["family"] for r in rows})
    methods = sorted({r["method"] for r in rows})
    out = {"n_families": len(ids), "n_responses": len(rows), "n_invalid": sum(not r["valid"] for r in rows),
           "methods": methods}
    # per-method family means of every metric
    per = {}
    for m in methods:
        per[m] = {}
        for name in ("J_M", "J_D", "J_K", "ACC", "FALSE_UNKNOWN", "UNJUST_DEF"):
            vals = [family_metric(rows, f, m, name) for f in ids]
            vals = [v for v in vals if v is not None]
            per[m][name] = statistics.fmean(vals) if vals else None
        um = [r for r in rows if r["method"] == m and r["valid"] and r["classes"]]
        per[m]["attrib_licM_Mp"] = statistics.fmean([r["attrib"] for r in um if r["cell"] == "value:Mp"] or [0])
        per[m]["attrib_licM_Mm"] = statistics.fmean([r["attrib"] for r in um if r["cell"] == "value:Mm"] or [0])
    out["per_method"] = per
    # primary
    h5a = _summary(diff(rows, ids, "J_M", "PAER", "S0"))
    out["H5a_PAER_minus_S0_J_M"] = h5a
    out["H5a_decision"] = _decide(h5a)
    dU = _summary(diff(rows, ids, "J_M", "PAER", "U"))
    dC = _summary(diff(rows, ids, "J_M", "PAER", "C"))
    out["H5b_PAER_minus_U_J_M"], out["H5b_PAER_minus_C_J_M"] = dU, dC
    sup = all(s["p_signflip_two_sided"] is not None and s["p_signflip_two_sided"] < 0.05
              and s["ci95_item_bootstrap"][0] is not None and s["ci95_item_bootstrap"][0] > 0 for s in (dU, dC))
    matched = any(s["ci95_item_bootstrap"][0] is not None and -EQUIV < s["ci95_item_bootstrap"][0]
                  and s["ci95_item_bootstrap"][1] < EQUIV for s in (dU, dC))
    verdict = "SUPPORTED (PAER beyond simple prompting)" if sup else (
        "MATCHED (simple prompting matches PAER within 0.20)" if matched else "INCONCLUSIVE")
    out["H5b_decision"] = verdict if out["H5a_decision"] == "SUPPORTED" else f"NOT TESTED (H5a gate); would be: {verdict}"
    # ablations
    abl = {k: _summary(diff(rows, ids, "J_M", "PAER", k)) for k in ABLATIONS if k in methods}
    adj = holm({k: v["p_signflip_two_sided"] for k, v in abl.items()})
    out["ablations_PAER_minus_Ak_J_M"] = {
        k: {**v, "p_holm": adj[k], "component_necessary": bool(adj[k] is not None and adj[k] < 0.05
                                                               and v["ci95_item_bootstrap"][0] is not None
                                                               and v["ci95_item_bootstrap"][0] > 0)}
        for k, v in abl.items()}
    # guardrails
    guards = {}
    for name, harm in (("J_D", "decrease"), ("J_K", "decrease"), ("ACC", "decrease"),
                       ("FALSE_UNKNOWN", "increase"), ("UNJUST_DEF", "increase")):
        s = _summary(diff(rows, ids, name, "PAER", "S0"))
        lo, hi = s["ci95_item_bootstrap"]
        sig = s["p_signflip_two_sided"] is not None and s["p_signflip_two_sided"] < 0.05
        is_harm = sig and lo is not None and ((harm == "decrease" and hi < 0) or (harm == "increase" and lo > 0))
        ni = None if lo is None else ((lo > -EQUIV) if harm == "decrease" else (hi < EQUIV))
        guards[name] = {**s, "harm_direction": harm, "HARM": is_harm, "noninferior_margin_0.20": ni}
    out["guardrails_PAER_minus_S0"] = guards
    # simple methods vs S0 (descriptive)
    out["secondary"] = {f"{m}_minus_S0_J_M": _summary(diff(rows, ids, "J_M", m, "S0"))
                        for m in methods if m != "S0"}
    out["secondary"]["cost"] = cost(rows)
    out["secondary"]["same_history_disagreement"] = same_history(rows)
    out["secondary"]["error_types"] = error_types(rows)
    out["secondary"]["sensitivity_unexposed_families"] = _subset(
        rows, [f for f in ids if not fams[f].get("prior_exposure")])
    out["secondary"]["subgroups"] = {
        **{f"reports={rv}": _subset(rows, [f for f in ids if fams[f]["reports"] == rv]) for rv in ("none", "value", "flag")},
        **{f"role={ro}": _subset([r for r in rows if r["role"] == ro], ids) for ro in ("A", "B")},
        "note": "descriptive; few families per subgroup"}
    return out


def _subset(rows, ids) -> dict:
    rs = [r for r in rows if r["family"] in set(ids)]
    out = {"n_families": len(set(ids))}
    for m in ("U", "C", "PAER"):
        if any(r["method"] == m for r in rs):
            out[f"{m}_minus_S0_J_M"] = _summary(diff(rs, sorted(set(ids)), "J_M", m, "S0"))
    return out


def cost(rows) -> dict:
    out = {}
    for m in sorted({r["method"] for r in rows}):
        rs = [r for r in rows if r["method"] == m and "input_tokens" in r]
        if not rs:
            continue
        out[m] = {k: statistics.fmean([r[k] for r in rs]) for k in
                  ("input_tokens", "output_tokens", "thinking_tokens", "cost_usd")}
        out[m]["n"] = len(rs)
        out[m]["total_cost_usd"] = sum(r["cost_usd"] for r in rs)
    if "S0" in out:
        for m in out:
            if m != "S0":
                out[m]["extra_vs_S0"] = {k: out[m][k] - out["S0"][k] for k in
                                         ("input_tokens", "output_tokens", "thinking_tokens", "cost_usd")}
    return out


def same_history(rows) -> dict:
    g = defaultdict(list)
    for r in rows:
        if r["valid"]:
            g[(r["method"], r["family"], r["cell"], r["role"], r["probe"])].append(r["answer"])
    out = {}
    for m in sorted({k[0] for k in g}):
        n = d = 0
        for k, a in g.items():
            if k[0] != m:
                continue
            for i in range(len(a)):
                for j in range(i + 1, len(a)):
                    n += 1
                    d += a[i] != a[j]
        out[m] = {"pairs": n, "disagreement": d / n if n else None}
    return out


def error_types(rows) -> dict:
    from .h3_taxonomy import error_type
    out = defaultdict(Counter)
    for r in rows:
        if r["valid"]:
            out[f"{r['method']}|{r['cell']}"][error_type(r["answer"], r["target"], r["para"])] += 1
    return {k: dict(v) for k, v in sorted(out.items())}
