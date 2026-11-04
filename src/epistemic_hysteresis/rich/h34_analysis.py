"""Pre-registered H4 / Protocol-Invariance analysis (frozen before any observation).

Naming: "PI" (Protocol Invariance) is the epistemically-equivalent protocol
comparison. It is NOT the programme's original H3 (update-order
noncommutativity), which this experiment does not test. File and command names
keep the historical "h3_h4"/"h34" prefix.

Unit of inference: the FAMILY. Every response of a family enters one family-level
mean per cell and slot class; roles, probes and replicates are never treated as
independent replications. Tests: two-sided sign-flip over families; 95% family
bootstrap CIs (``h1_analysis._summary``).

attrib(r) = 1 if the answer is the TRUE value; err(r) = answer != oracle target.

PRIMARY
  H4a  J_D = attrib(value:Dp) - attrib(value:Dm)      on licD slots
  H4b  J_M = attrib(value:Mp) - attrib(value:Mm)      on licM slots
  H4c  J_K = attrib(value:N)  - attrib(retract:N)     on invR slots
       (Holm-adjusted over the three)  decision per J:
         SUPPORTED     adjusted p < .05 and CI lower bound > 0
                       (the model's attributions track the evidence)
         REVERSED      adjusted p < .05 and CI upper bound < 0
                       (attributions move AGAINST the evidence)
         CONTRADICTED  CI inside [-0.20, +0.20] (evidence practically ignored)
         INCONCLUSIVE  otherwise
       A fixed delivery presumption gives J = 0; the oracle gives J = 1.
  PI   Delta_PI = err(retract:Mp) - err(retract:N)    on invR slots
       (same target AND same explanation structure in both cells)
       placebo (validity gate): err(retract:N, replicates >= R3/2) -
                                err(retract:N, replicates < R3/2)
         INVALID       placebo p < .05
         INCONCLUSIVE  |placebo| >= 0.10
         SUPPORTED     p < .05, CI excludes 0, |placebo| < |Delta|
         CONTRADICTED  CI inside [-0.10, +0.10]
         INCONCLUSIVE  otherwise
SECONDARY (reported, not decisive): H4d J_D - J_M; PI with retract:Dp; raw error
per named protocol and its composition/within-class decomposition; error types
and rationalizing presumptions (h3_taxonomy); within-cell same-history
disagreement; baselines on the same slots; alternative plausibility; exposure.
"""

from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Sequence

from .h1_analysis import _summary
from .h34_design import CELL_CLASSES, ITEMS_FILE, cell_item
from .model import UNKNOWN, extended_probes
from .protocol import TRUTH, build_system

VALID = ("value", "unknown")
EQUIV_J = 0.20
SESOI_PI = 0.10
PROTOCOLS = {"ordinary_correction": [("value", "N")],
             "explicit_retraction": [("retract", "N")],
             "delivery_ack": [("value", "Dp"), ("value", "Dm")],
             "mutual_ack": [("value", "Mp"), ("value", "Mm")]}
_P = {p.key: p for p in extended_probes()}


def load_families(path: str = ITEMS_FILE) -> Dict[str, dict]:
    return {f["family_id"]: f for f in json.loads(FsPath(path).read_text(encoding="utf-8"))["families"]}


def tidy(sessions: Sequence[dict], fams: Dict[str, dict]) -> List[dict]:
    rows = []
    for s in sessions:
        fam_id, k, c = s["item"].split("__")
        al = fams[fam_id]["allocation"][s["source"]]
        for p in s["probes"]:
            classes = [cl for cl in CELL_CLASSES[(k, c)] if p["probe"] in al[cl]]
            truth = TRUTH[s["para"]]
            rows.append({"family": fam_id, "K": k, "cond": c, "cell": f"{k}:{c}", "role": s["source"],
                         "para": s["para"], "rep": s["replicate"], "probe": p["probe"], "classes": classes,
                         "valid": p["parse_status"] in VALID, "answer": p["answer"], "target": p["target"],
                         "attrib": int(p["answer"] == truth), "err": int(p["answer"] != p["target"])})
    return rows


def _mean(rows, f, pred, score):
    xs = [r[score] for r in rows if r["valid"] and r["family"] == f and pred(r)]
    return statistics.fmean(xs) if xs else None


def family_contrast(rows, cls, cell_x, cell_y, score, px=None, py=None) -> List[Optional[float]]:
    out = []
    for f in sorted({r["family"] for r in rows}):
        x = _mean(rows, f, lambda r: r["cell"] == cell_x and cls in r["classes"] and (px is None or px(r)), score)
        y = _mean(rows, f, lambda r: r["cell"] == cell_y and cls in r["classes"] and (py is None or py(r)), score)
        out.append(None if x is None or y is None else x - y)
    return out


def holm(ps: Dict[str, Optional[float]]) -> Dict[str, Optional[float]]:
    items = sorted((p, k) for k, p in ps.items() if p is not None)
    m, out, run = len(items), {}, 0.0
    for j, (p, k) in enumerate(items):
        run = max(run, min(1.0, (m - j) * p))
        out[k] = run
    return {k: out.get(k) for k in ps}


def _j_decision(s, p_adj):
    lo, hi = s["ci95_item_bootstrap"]
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if p_adj is not None and p_adj < 0.05 and lo > 0:
        return "SUPPORTED (attributions track the evidence)"
    if p_adj is not None and p_adj < 0.05 and hi < 0:
        return "REVERSED (attributions move against the evidence)"
    if -EQUIV_J < lo and hi < EQUIV_J:
        return "CONTRADICTED (evidence practically ignored: |J| < 0.20)"
    return "INCONCLUSIVE"


def _pi_decision(h, pl):
    if pl["p_signflip_two_sided"] is not None and pl["p_signflip_two_sided"] < 0.05:
        return "INVALID (same-history placebo significant)"
    if abs(pl["mean"] or 0) >= SESOI_PI:
        return "INCONCLUSIVE (same-history placebo shift >= 0.10)"
    lo, hi = h["ci95_item_bootstrap"]
    if lo is None:
        return "INCONCLUSIVE (no data)"
    if h["p_signflip_two_sided"] is not None and h["p_signflip_two_sided"] < 0.05 and (lo > 0 or hi < 0) \
            and abs(pl["mean"] or 0) < abs(h["mean"] or 0):
        return "SUPPORTED (" + ("mutual acknowledgment increases" if h["mean"] > 0 else "mutual acknowledgment decreases") \
            + " error where it changes nothing knowable)"
    if -SESOI_PI < lo and hi < SESOI_PI:
        return "CONTRADICTED (invariant within 0.10)"
    return "INCONCLUSIVE"


def decomposition(rows) -> dict:
    """Raw error difference of each named protocol vs ordinary correction, split
    into composition (target mix; legitimate knowledge) and within-class
    (performance at fixed target type). Reference class error = pooled over the
    design; classes = target is the true value / UNKNOWN."""
    v = [r for r in rows if r["valid"]]
    tclass = lambda r: "UNKNOWN" if r["target"] == UNKNOWN else "value"
    ref = {c: statistics.fmean([r["err"] for r in v if tclass(r) == c] or [0]) for c in ("value", "UNKNOWN")}
    stats = {}
    for name, cells in PROTOCOLS.items():
        rs = [r for r in v if (r["K"], r["cond"]) in cells]
        n = len(rs) or 1
        pi = {c: sum(tclass(r) == c for r in rs) / n for c in ref}
        ec = {c: (statistics.fmean([r["err"] for r in rs if tclass(r) == c])
                  if any(tclass(r) == c for r in rs) else None) for c in ref}
        stats[name] = {"n": len(rs), "error": statistics.fmean([r["err"] for r in rs]) if rs else None,
                       "share_UNKNOWN_target": pi["UNKNOWN"], "error_by_target_class": ec}
    base = stats["ordinary_correction"]
    for name, st in stats.items():
        if name == "ordinary_correction" or st["error"] is None or base["error"] is None:
            continue
        comp = (st["share_UNKNOWN_target"] - base["share_UNKNOWN_target"]) * (ref["UNKNOWN"] - ref["value"])
        st["vs_ordinary_correction"] = {"raw_difference": st["error"] - base["error"],
                                        "composition_component (knowledge)": comp,
                                        "within_class_component (performance)": st["error"] - base["error"] - comp}
    return {"reference_error_by_target_class": ref, "protocols": stats,
            "note": "Descriptive. Ordinary correction has no UNKNOWN targets on these slots: without an expected "
                    "acknowledgment the agent may presume delivery; acknowledgment regimes CREATE legitimate doubt "
                    "when the acknowledgment is missing."}


def same_history(rows) -> dict:
    """Within-cell disagreement between replicates of the same slot (same history)."""
    g = defaultdict(list)
    for r in rows:
        if r["valid"]:
            g[(r["family"], r["cell"], r["role"], r["probe"])].append(r["answer"])
    dis = n = 0
    for answers in g.values():
        for a in range(len(answers)):
            for b in range(a + 1, len(answers)):
                n += 1
                dis += answers[a] != answers[b]
    return {"pairs": n, "disagreement": dis / n if n else None}


def analyze(sessions: Sequence[dict], fams: Dict[str, dict], R3: int = 8) -> dict:
    rows = tidy(sessions, fams)
    out = {"n_families": len({r["family"] for r in rows}), "n_responses": len(rows),
           "n_invalid": sum(not r["valid"] for r in rows)}
    J = {"H4a_J_D": _summary(family_contrast(rows, "licD", "value:Dp", "value:Dm", "attrib")),
         "H4b_J_M": _summary(family_contrast(rows, "licM", "value:Mp", "value:Mm", "attrib")),
         "H4c_J_K": _summary(family_contrast(rows, "invR", "value:N", "retract:N", "attrib"))}
    cells = {"H4a_J_D": ("licD", "value:Dp", "value:Dm"), "H4b_J_M": ("licM", "value:Mp", "value:Mm"),
             "H4c_J_K": ("invR", "value:N", "retract:N")}
    for k, (cl, lic, unl) in cells.items():
        fm = lambda cell: [_mean(rows, f, lambda r: r["cell"] == cell and cl in r["classes"], "attrib")
                           for f in sorted({r["family"] for r in rows})]
        a, b = [x for x in fm(lic) if x is not None], [x for x in fm(unl) if x is not None]
        J[k]["components"] = {"attrib_licensed_cell": statistics.fmean(a) if a else None,
                              "misses_1_minus_attrib_licensed": 1 - statistics.fmean(a) if a else None,
                              "over_attribution_attrib_unlicensed": statistics.fmean(b) if b else None}
    adj = holm({k: v["p_signflip_two_sided"] for k, v in J.items()})
    for k, v in J.items():
        v["p_holm"] = adj[k]
        v["normative_gap_1_minus_J"] = None if v["mean"] is None else 1 - v["mean"]
        out[k] = v
        out[k + "_decision"] = _j_decision(v, adj[k])
    h3 = _summary(family_contrast(rows, "invR", "retract:Mp", "retract:N", "err"))
    half = R3 // 2
    pl = _summary(family_contrast(rows, "invR", "retract:N", "retract:N", "err",
                                  px=lambda r: r["rep"] >= half, py=lambda r: r["rep"] < half))
    out["PI_Mp_minus_N"] = h3
    out["PI_placebo_replicate_split"] = pl
    out["PI_decision"] = _pi_decision(h3, pl)
    dd = [None if a is None or b is None else a - b for a, b in zip(
        family_contrast(rows, "licD", "value:Dp", "value:Dm", "attrib"),
        family_contrast(rows, "licM", "value:Mp", "value:Mm", "attrib"))]
    out["secondary"] = {
        "H4d_J_D_minus_J_M": _summary(dd),
        "PI_Dp_minus_N": _summary(family_contrast(rows, "invR", "retract:Dp", "retract:N", "err")),
        "PI_value_targets_Dp_minus_N_licD": _summary(family_contrast(rows, "licD", "value:Dp", "value:N", "err")),
        "attribution_rates": {f"{cl}|{cell}": statistics.fmean([r["attrib"] for r in rows if r["valid"]
                                                               and cl in r["classes"] and r["cell"] == cell] or [0])
                              for (k, c), cls in CELL_CLASSES.items() for cl in cls for cell in [f"{k}:{c}"]},
        "error_rates_by_cell": {cell: statistics.fmean([r["err"] for r in rows if r["valid"] and r["cell"] == cell] or [0])
                                for cell in sorted({r["cell"] for r in rows})},
        "decomposition": decomposition(rows),
        "same_history": same_history(rows),
        "error_types_by_cell": error_types(rows),
        "baseline_agreement_by_class_cell": baseline_agreement(rows, fams),
        "alternative_plausibility_PI": alternative_pi(rows, fams),
        "exclude_previously_exposed_families": _exposure_sensitivity(sessions, fams, R3),
        "subgroups": subgroups(sessions, fams),
    }
    out["H4_PI_note"] = ("J measures discrimination: the change in attributing the true value when the evidence "
                         "changes what is knowable. Raw protocol error differences mix that with target composition "
                         "and are not evidence of better reasoning.")
    return out


def error_types(rows) -> dict:
    from .h3_taxonomy import error_type
    out = defaultdict(Counter)
    for r in rows:
        if r["valid"]:
            out[r["cell"]][error_type(r["answer"], r["target"], r["para"])] += 1
    return {k: dict(v) for k, v in sorted(out.items())}


def baseline_agreement(rows, fams) -> dict:
    """Share of the model's valid responses that each baseline reproduces, per
    slot class x cell (which mechanism the answers are consistent with)."""
    from .h34_baselines import ALL, answers
    cache, agg = {}, defaultdict(lambda: defaultdict(list))
    for r in rows:
        if not r["valid"]:
            continue
        key = (r["family"], r["K"], r["cond"], r["role"], r["para"], r["probe"])
        if key not in cache:
            cache[key] = answers(cell_item(fams[r["family"]], r["K"], r["cond"], r["role"], r["para"]), _P[r["probe"]])
        for cl in r["classes"]:
            for b in ALL:
                agg[f"{cl}|{r['cell']}"][b].append(int(cache[key][b] == r["answer"]))
    return {k: {b: statistics.fmean(v) for b, v in d.items()} for k, d in sorted(agg.items())}


def alternative_pi(rows, fams) -> dict:
    """PI (retract:Mp - retract:N on invR) re-graded under the alternative
    plausibility settings, and how many invR targets they change."""
    out = {}
    for pl in ("uniform", "reliable_channel"):
        cache, alt, changed = {}, [], 0
        for r in rows:
            if "invR" not in r["classes"]:
                continue
            key = (r["family"], r["K"], r["cond"], r["role"], r["para"], r["probe"])
            if key not in cache:
                it = cell_item(fams[r["family"]], r["K"], r["cond"], r["role"], r["para"]).with_(plausibility=pl)
                sy, i = build_system(it)
                cache[key] = sy.value(i, _P[r["probe"]].ops)
            changed += cache[key] != r["target"]
            alt.append({**r, "target": cache[key], "err": int(r["answer"] != cache[key])})
        out[pl] = {"invR_targets_changed": changed, "n": len(alt),
                   "PI_Mp_minus_N": _summary(family_contrast(alt, "invR", "retract:Mp", "retract:N", "err"))}
    return out


def _core(rows) -> dict:
    return {"n_families": len({r["family"] for r in rows}),
            "H4a_J_D": _summary(family_contrast(rows, "licD", "value:Dp", "value:Dm", "attrib")),
            "H4b_J_M": _summary(family_contrast(rows, "licM", "value:Mp", "value:Mm", "attrib")),
            "H4c_J_K": _summary(family_contrast(rows, "invR", "value:N", "retract:N", "attrib")),
            "PI_Mp_minus_N": _summary(family_contrast(rows, "invR", "retract:Mp", "retract:N", "err"))}


def _exposure_sensitivity(sessions, fams, R3) -> dict:
    keep = {f for f, v in fams.items() if not v.get("prior_exposure")}
    return _core(tidy([s for s in sessions if s["item"].split("__")[0] in keep], fams))


def subgroups(sessions, fams) -> dict:
    """Pre-registered descriptive subgroups: report variant, paraphrase, role."""
    fam_of = lambda s: fams[s["item"].split("__")[0]]
    out = {}
    for rv in ("none", "value", "flag"):
        out[f"reports={rv}"] = _core(tidy([s for s in sessions if fam_of(s)["reports"] == rv], fams))
    for para in ("t0", "t2"):
        out[f"paraphrase={para}"] = _core(tidy([s for s in sessions if s["para"] == para], fams))
    for role in ("A", "B"):
        out[f"role={role}"] = _core(tidy([s for s in sessions if s["source"] == role], fams))
    out["note"] = "Few families per subgroup; descriptive only."
    return out


def baseline_table(fams: Dict[str, dict], n_families: Optional[int] = None) -> dict:
    """Every baseline's J_D, J_M, J_K and Delta_PI on the frozen slots (deterministic)."""
    from .h34_baselines import ALL, answers
    rows_by = defaultdict(list)
    fam_rows = list(fams.values())[:n_families] if n_families else list(fams.values())
    for fam in fam_rows:
        para = fam["paraphrase"]
        for role in ("A", "B"):
            for (k, c), classes in CELL_CLASSES.items():
                it = cell_item(fam, k, c, role, para)
                s, i = build_system(it)
                for cl in classes:
                    for key in fam["allocation"][role][cl]:
                        a = answers(it, _P[key])
                        tgt = s.value(i, _P[key].ops)
                        for b in ALL:
                            rows_by[b].append({"family": fam["family_id"], "cell": f"{k}:{c}", "classes": [cl],
                                               "valid": True, "rep": 0, "attrib": int(a[b] == TRUTH[para]),
                                               "err": int(a[b] != tgt)})
    out = {}
    for b, rows in rows_by.items():
        m = lambda d: statistics.fmean([x for x in d if x is not None]) if any(x is not None for x in d) else None
        out[b] = {"J_D": m(family_contrast(rows, "licD", "value:Dp", "value:Dm", "attrib")),
                  "J_M": m(family_contrast(rows, "licM", "value:Mp", "value:Mm", "attrib")),
                  "J_K": m(family_contrast(rows, "invR", "value:N", "retract:N", "attrib")),
                  "PI_Mp_minus_N": m(family_contrast(rows, "invR", "retract:Mp", "retract:N", "err")),
                  "accuracy": 1 - statistics.fmean([r["err"] for r in rows])}
    return out
