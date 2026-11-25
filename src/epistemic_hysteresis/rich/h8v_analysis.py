"""H8-V analysis (frozen with the design, before any H8-V call).

**Unit of inference:** the structure (9 contrast structures). All surfaces and
both roles of a structure are averaged inside it. Statistics are the frozen H8
routines:
- two-sided family sign-flip test;
- 95% family bootstrap (10,000 resamples, seed 0);
- Holm correction over V1–V3.

Technical failures are missing data. Any other non-parsable answer counts as
wrong.

**Metrics**
- attrib = the answer is the true value; correct = the answer equals the
  oracle target.
- J(arm, d) = attrib(p, main) − attrib(m, main).
- joint(arm, d) = share of m conversations in which the main probe is correct
  (UNKNOWN) AND the foil is correct (the value).
- control accuracy = share of correct answers (the value) on the control
  families, main and foil probes.

**Primary tests** (J at depth 5)

| test | contrast | decision rule |
|---|---|---|
| V1 | PAER2 − PAER11 | SUPPORTED / HARM / CONTRADICTED (CI inside ±0.20) / INCONCLUSIVE |
| V2 | PAER2 − LVL | BEYOND / REVERSED / MATCHED (±0.20) / INCONCLUSIVE |
| V3 | PAER2 − REC | same as V2 |

**Guardrails.** All must hold before PAER2 may be said to repair depth 5.

| guardrail | condition | protects against |
|---|---|---|
| G1 | joint(PAER2, d5) ≥ 0.70 | blanket UNKNOWN |
| G2 | control accuracy of PAER2 ≥ 0.80, and ≥ that of S0 − 0.10 | the counting shortcut |
| G3 | PAER2 at d3: acc_p ≥ 0.95 and acc_m ≥ 0.90 | regression where v1.1 works |

The headline is "PAER2 repairs depth 5 [H8-V]" iff V1 = SUPPORTED and G1, G2
and G3 all hold. Every other combination is reported as it is.
"""

from __future__ import annotations

import re
import statistics
from collections import defaultdict
from typing import Dict, List, Optional, Sequence

from .h1_analysis import _summary
from .h34_analysis import holm

EQ = 0.20
G1_MIN, G2_MIN, G2_MAX_DROP, G3_P, G3_M = 0.70, 0.80, 0.10, 0.95, 0.90
VALID = ("value", "unknown")


def _m(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def tidy(sessions: Sequence[dict]) -> List[dict]:
    rows = []
    for s in sessions:
        fam, d, cell = s["item"].split("__")
        d = int(d[1:])
        kind = "contrast" if fam.startswith("H8V_ctr_") else "control"
        structure = re.sub(r"_t\d+$", "", fam.split("_", 2)[2])
        for p in s["probes"]:
            if p["parse_status"] == "error":
                continue
            valid = p["parse_status"] in VALID
            rows.append({"family": fam, "structure": structure, "kind": kind, "surface": s["para"],
                         "depth": d, "cell": cell, "method": s["method"], "source": s["source"],
                         "conversation": s["conversation"], "probe": p["probe"], "foil": p["depth"] == d - 1,
                         "valid": valid, "answer": p["answer"], "target": p["target"], "truth": s["truth"],
                         "correct": int(valid and p["answer"] == p["target"]),
                         "attrib": int(valid and p["answer"] == s["truth"]),
                         "unknown": int(valid and p["answer"] == "UNKNOWN")})
    return rows


def structure_values(rows: Sequence[dict]) -> Dict[str, Dict[str, Optional[float]]]:
    acc = defaultdict(lambda: defaultdict(list))
    joint = defaultdict(lambda: defaultdict(list))
    conv = defaultdict(dict)
    for r in rows:
        st, m, d = r["structure"], r["method"], r["depth"]
        if r["kind"] == "contrast":
            if not r["foil"]:
                acc[st][f"{m}|d{d}|attrib_{r['cell']}"].append(r["attrib"])
                acc[st][f"{m}|d{d}|acc_{r['cell']}"].append(r["correct"])
                acc[st][f"{m}|d{d}|unknown_{r['cell']}"].append(r["unknown"])
            else:
                acc[st][f"{m}|d{d}|foil_acc"].append(r["correct"])
            if r["cell"] == "m":
                conv[r["conversation"]]["foil" if r["foil"] else "main"] = r
        else:
            acc[st][f"{m}|control_acc"].append(r["correct"])
            acc[st][f"{m}|control_unknown"].append(r["unknown"])
    for c in conv.values():
        if "main" in c and "foil" in c:
            r = c["main"]
            joint[r["structure"]][f"{r['method']}|d{r['depth']}|joint"].append(int(r["correct"] and c["foil"]["correct"]))
    out = {}
    for st in sorted(set(acc) | set(joint)):
        v = {k: _m(x) for k, x in {**acc[st], **joint[st]}.items()}
        for key in [k for k in v if k.endswith("|attrib_p")]:
            base = key[:-len("attrib_p")]
            if v.get(base + "attrib_m") is not None:
                v[base + "J"] = v[key] - v[base + "attrib_m"]
        out[st] = v
    return out


def _vals(sv, key, kind_structs):
    return [sv[s].get(key) for s in kind_structs]


def _diff(sv, structs, a, b):
    return [None if sv[s].get(a) is None or sv[s].get(b) is None else sv[s][a] - sv[s][b] for s in structs]


def _decide_v1(s, p):
    lo, hi = s["ci95_item_bootstrap"]
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if p is not None and p < 0.05 and lo > 0:
        return "SUPPORTED (PAER v2 better than v1.1)"
    if p is not None and p < 0.05 and hi < 0:
        return "HARM (PAER v2 worse than v1.1)"
    if -EQ < lo and hi < EQ:
        return "CONTRADICTED (no difference within +-0.20)"
    return "INCONCLUSIVE"


def _decide_beyond(s, p, other):
    lo, hi = s["ci95_item_bootstrap"]
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if p is not None and p < 0.05 and lo > 0:
        return f"BEYOND (PAER v2 better than {other})"
    if p is not None and p < 0.05 and hi < 0:
        return f"REVERSED ({other} better)"
    if -EQ < lo and hi < EQ:
        return "MATCHED (within +-0.20)"
    return "INCONCLUSIVE"


def analyze(sessions: Sequence[dict]) -> dict:
    rows = tidy(sessions)
    sv = structure_values(rows)
    contrast = sorted({r["structure"] for r in rows if r["kind"] == "contrast"})
    control = sorted({r["structure"] for r in rows if r["kind"] == "control"})
    S = {"V1_PAER2_minus_PAER11_J_d5": _summary(_diff(sv, contrast, "PAER2|d5|J", "PAER11|d5|J")),
         "V2_PAER2_minus_LVL_J_d5": _summary(_diff(sv, contrast, "PAER2|d5|J", "LVL|d5|J")),
         "V3_PAER2_minus_REC_J_d5": _summary(_diff(sv, contrast, "PAER2|d5|J", "REC|d5|J"))}
    adj = holm({k: v["p_signflip_two_sided"] for k, v in S.items()})
    prim = {
        "V1_PAER2_minus_PAER11_J_d5": {**S["V1_PAER2_minus_PAER11_J_d5"], "p_holm": adj["V1_PAER2_minus_PAER11_J_d5"],
                                       "decision": _decide_v1(S["V1_PAER2_minus_PAER11_J_d5"],
                                                              adj["V1_PAER2_minus_PAER11_J_d5"])},
        "V2_PAER2_minus_LVL_J_d5": {**S["V2_PAER2_minus_LVL_J_d5"], "p_holm": adj["V2_PAER2_minus_LVL_J_d5"],
                                    "decision": _decide_beyond(S["V2_PAER2_minus_LVL_J_d5"],
                                                               adj["V2_PAER2_minus_LVL_J_d5"], "LVL")},
        "V3_PAER2_minus_REC_J_d5": {**S["V3_PAER2_minus_REC_J_d5"], "p_holm": adj["V3_PAER2_minus_REC_J_d5"],
                                    "decision": _decide_beyond(S["V3_PAER2_minus_REC_J_d5"],
                                                               adj["V3_PAER2_minus_REC_J_d5"], "REC")},
    }
    g1 = _summary(_vals(sv, "PAER2|d5|joint", contrast))
    g2 = _summary(_vals(sv, "PAER2|control_acc", control))
    g2s0 = _summary(_vals(sv, "S0|control_acc", control))
    g3p = _summary(_vals(sv, "PAER2|d3|acc_p", contrast))
    g3m = _summary(_vals(sv, "PAER2|d3|acc_m", contrast))
    ok = lambda s, t: s["mean"] is not None and s["mean"] >= t
    guard = {
        "G1_joint_localization_PAER2_d5": {**g1, "threshold": G1_MIN, "pass": ok(g1, G1_MIN)},
        "G2_control_accuracy_PAER2": {**g2, "S0": g2s0, "threshold": G2_MIN, "max_drop_vs_S0": G2_MAX_DROP,
                                      "pass": ok(g2, G2_MIN) and g2s0["mean"] is not None
                                      and g2["mean"] >= g2s0["mean"] - G2_MAX_DROP},
        "G3_PAER2_d3": {"acc_p": g3p, "acc_m": g3m, "pass": ok(g3p, G3_P) and ok(g3m, G3_M)},
    }
    headline = ("PAER v2 repairs depth 5 [H8-V]" if prim["V1_PAER2_minus_PAER11_J_d5"]["decision"].startswith("SUPPORTED")
                and all(g["pass"] for g in guard.values()) else "no repair claim (see primary and guardrails)")
    keys = sorted({k for v in sv.values() for k in v})
    secondary = {k: _summary([sv[s].get(k) for s in (control if "control" in k else contrast)]) for k in keys}
    by_surface = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["kind"] == "contrast" and not r["foil"] and r["depth"] == 5:
            by_surface[f"{r['method']}|{r['surface']}"][r["cell"]].append(r["attrib"])
    secondary["J_d5_by_method_surface_pooled_descriptive"] = {
        k: (_m(v["p"]) - _m(v["m"])) if v["p"] and v["m"] else None for k, v in sorted(by_surface.items())}
    return {"status": "H8-V frozen analysis", "n_rows": len(rows), "contrast_structures": contrast,
            "control_structures": control, "invalid_rate": _m([1 - r["valid"] for r in rows]),
            "primary": prim, "guardrails": guard, "headline": headline, "secondary": secondary}
