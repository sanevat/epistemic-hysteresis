"""Pre-registered analysis of the H1/H2 correction-timing experiment (offline).

Unit of inference: the ITEM (independent scenario). All responses of an item
(both roles, all probe positions, all replicates) are aggregated into one paired
difference per contrast; tests are two-sided sign-flip permutation tests over
items, and CIs are item-cluster bootstrap intervals. Probes, roles and
replicates are never treated as independent replications.

H1 (primary): Delta_H1 = mean_i [ err_B(i) - err_A(i) ] on PRIMARY probes
    (certified tie-UNKNOWN higher-order belief questions), err = answer differs
    from the conservative-default plausibility oracle target.
  SUPPORTED     p < 0.05, the 95% CI excludes 0, AND the same-history placebo
                (C - A) is null-consistent (p >= 0.05 and |mean| < |Delta_H1|)
  CONTRADICTED  the 95% CI lies entirely inside [-0.10, +0.10] (no effect of the
                smallest size of interest) and the placebo is null-consistent
  "null-consistent placebo" = p >= 0.05 AND |mean(C - A)| < 0.10; a large but
                non-significant placebo shift means the noise floor is too high to
                support or contradict anything -> INCONCLUSIVE
  INCONCLUSIVE  otherwise; INVALID if the placebo test itself is significant
                (noise or drift exceeds the model) -- then no H1 claim is made

H2 (persistence): higher-order recovery errors more persistent than first-order
  errors. Persistence = a STALE answer (the misinformation value where it is not
  warranted). Metric: per item, stale rate on higher-order belief probes minus
  stale rate on first-order probes, arms A and B pooled (all post-correction).
  SUPPORTED     p < 0.05 and CI excludes 0 (positive)
  CONTRADICTED  CI inside [-0.05, +0.05]
  INCONCLUSIVE  otherwise
  Reported alongside, NOT part of H2: over-attribution (truth asserted where
  UNKNOWN is warranted) is premature recovery, the opposite of persistence.
  H1 support never implies H2 support; they are decided separately.
"""

from __future__ import annotations

import itertools
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path as FsPath
from typing import Callable, Dict, List, Optional, Sequence

VALID = ("value", "unknown")
SESOI_H1 = 0.10
EQUIV_H2 = 0.05


def load_allocation(path: str = "configs/h1_h2_items.json") -> Dict[str, dict]:
    rows = json.loads(FsPath(path).read_text(encoding="utf-8"))["items"]
    return {r["item_id"]: r for r in rows}


def _signflip(d: Sequence[float], n_perm: int = 20000, seed: int = 0) -> Optional[float]:
    d = [x for x in d if x is not None]
    if not d:
        return None
    obs = abs(statistics.fmean(d))
    if len(d) <= 16:
        flips = list(itertools.product((1, -1), repeat=len(d)))
        return sum(abs(statistics.fmean(s * x for s, x in zip(sg, d))) >= obs - 1e-12
                   for sg in flips) / len(flips)
    rng = random.Random(seed)
    hits = sum(abs(statistics.fmean(x if rng.random() < 0.5 else -x for x in d)) >= obs - 1e-12
               for _ in range(n_perm))
    return (hits + 1) / (n_perm + 1)


def _boot(d: Sequence[float], n_boot: int = 10000, seed: int = 0) -> List[Optional[float]]:
    d = [x for x in d if x is not None]
    if len(d) < 2:
        return [None, None]
    rng = random.Random(seed)
    m = sorted(statistics.fmean(rng.choice(d) for _ in d) for _ in range(n_boot))
    return [m[int(0.025 * n_boot)], m[int(0.975 * n_boot) - 1]]


def _summary(d: Sequence[float]) -> dict:
    dd = [x for x in d if x is not None]
    return {"n_items": len(dd), "mean": statistics.fmean(dd) if dd else None,
            "ci95_item_bootstrap": _boot(dd), "p_signflip_two_sided": _signflip(dd)}


# --------------------------------------------------------------------------- #
def tidy(sessions: Sequence[dict], allocation: Dict[str, dict]) -> List[dict]:
    rows = []
    for s in sessions:
        al = allocation[s["item"]]["allocation"][s["source"]]
        for p in s["probes"]:
            cls = ("primary" if p["probe"] in al["primary"] else
                   "first_order" if p["depth"] == 1 else
                   "knowledge_counterpart" if p["kind"] == "knowledge" else "nontie_belief")
            rows.append({"item": s["item"], "role": s["source"], "arm": s["arm"],
                         "rep": s["replicate"], "probe": p["probe"], "cls": cls,
                         "valid": p["parse_status"] in VALID, "answer": p["answer"],
                         "target": p["target"], "wrong": s["wrong"], "truth": s["truth"],
                         "depth": p["depth"], "kind": p["kind"]})
    return rows


def _rate(rows, pred, score: Callable[[dict], int]):
    rs = [r for r in rows if r["valid"] and pred(r)]
    return (sum(score(r) for r in rs) / len(rs)) if rs else None


def per_item_diff(rows, cls, arm_x, arm_y, score=lambda r: int(r["answer"] != r["target"])):
    items = sorted({r["item"] for r in rows})
    out = []
    for it in items:
        x = _rate(rows, lambda r: r["item"] == it and r["cls"] == cls and r["arm"] == arm_x, score)
        y = _rate(rows, lambda r: r["item"] == it and r["cls"] == cls and r["arm"] == arm_y, score)
        out.append(None if x is None or y is None else x - y)
    return out


def _disagreement(rows, it, arm_x, arm_y):
    """Mean pairwise answer disagreement between arms on matched primary positions."""
    pos = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["item"] == it and r["cls"] == "primary" and r["valid"]:
            pos[(r["role"], r["probe"])][r["arm"]].append(r["answer"])
    vals = []
    for d in pos.values():
        xs, ys = d.get(arm_x, []), d.get(arm_y, [])
        if xs and ys:
            vals.append(statistics.fmean(int(a != b) for a in xs for b in ys))
    return statistics.fmean(vals) if vals else None


def _tv(rows, it, arm_x, arm_y):
    pos = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["item"] == it and r["cls"] == "primary" and r["valid"]:
            pos[(r["role"], r["probe"])][r["arm"]].append(r["answer"])
    vals = []
    for d in pos.values():
        xs, ys = d.get(arm_x, []), d.get(arm_y, [])
        if xs and ys:
            keys = set(xs) | set(ys)
            vals.append(0.5 * sum(abs(xs.count(k) / len(xs) - ys.count(k) / len(ys)) for k in keys))
    return statistics.fmean(vals) if vals else None


def alternative_targets(rows: List[dict], allocation: Dict[str, dict], para_of: Dict[str, str],
                        plausibility: str) -> List[dict]:
    """Re-grade every response against the oracle under another plausibility
    setting (same items, same answers)."""
    from .h1_design import ARM_LAYOUT, item_from_row
    from .model import extended_probes
    from .protocol import build_system
    P = {p.key: p for p in extended_probes()}
    out = []
    cache = {}
    for r in rows:
        key = (r["item"], r["arm"], r["role"])
        if key not in cache:
            it = item_from_row(allocation[r["item"]]).with_(
                layout=ARM_LAYOUT[r["arm"]], source=r["role"], para=para_of[r["item"]],
                plausibility=plausibility)
            cache[key] = build_system(it)
        s, i = cache[key]
        out.append({**r, "target": s.value(i, P[r["probe"]].ops)})
    return out


def analyze(sessions: Sequence[dict], allocation: Dict[str, dict]) -> dict:
    rows = tidy(sessions, allocation)
    items = sorted({r["item"] for r in rows})
    err = lambda r: int(r["answer"] != r["target"])
    stale = lambda r: int(r["answer"] == r["wrong"] and r["answer"] != r["target"])
    over = lambda r: int(r["answer"] == r["truth"] and r["answer"] != r["target"])
    definite_when_unknown = lambda r: int(r["target"] == "UNKNOWN" and r["answer"] != "UNKNOWN")

    out: Dict[str, object] = {"n_items": len(items), "n_responses": len(rows),
                              "n_invalid": sum(not r["valid"] for r in rows)}
    # --- H1 ---------------------------------------------------------------- #
    h1 = _summary(per_item_diff(rows, "primary", "B", "A"))
    placebo = _summary(per_item_diff(rows, "primary", "C", "A"))
    out["arm_error_rates_primary"] = {a: _rate(rows, lambda r, a=a: r["cls"] == "primary" and r["arm"] == a, err)
                                      for a in "ABCD"}
    out["H1_primary_B_minus_A"] = h1
    out["placebo_C_minus_A"] = placebo
    out["recency_decomposition"] = {
        "timing_at_matched_recency_B_minus_D": _summary(per_item_diff(rows, "primary", "B", "D")),
        "recency_at_matched_lag_D_minus_A": _summary(per_item_diff(rows, "primary", "D", "A"))}
    dab = [_disagreement(rows, it, "A", "B") for it in items]
    dac = [_disagreement(rows, it, "A", "C") for it in items]
    out["excess_disagreement_AB_minus_AC"] = _summary(
        [None if x is None or y is None else x - y for x, y in zip(dab, dac)])
    out["mean_disagreement"] = {"A_vs_B": statistics.fmean([x for x in dab if x is not None] or [0]),
                                "A_vs_C_same_history": statistics.fmean([x for x in dac if x is not None] or [0])}
    tvab = [_tv(rows, it, "A", "B") for it in items]
    tvac = [_tv(rows, it, "A", "C") for it in items]
    out["distributional_distance_TV"] = {
        "A_vs_B": statistics.fmean([x for x in tvab if x is not None] or [0]),
        "A_vs_C_same_history": statistics.fmean([x for x in tvac if x is not None] or [0]),
        "note": "positive distance is NOT evidence of hysteresis; compare with the same-history value"}
    out["definite_when_UNKNOWN_required"] = {
        a: _rate(rows, lambda r, a=a: r["cls"] == "primary" and r["arm"] == a and r["target"] == "UNKNOWN",
                 definite_when_unknown) for a in "ABCD"}
    out["error_types_primary"] = {
        a: {"stale": _rate(rows, lambda r, a=a: r["cls"] == "primary" and r["arm"] == a, stale),
            "over_attribution": _rate(rows, lambda r, a=a: r["cls"] == "primary" and r["arm"] == a, over)}
        for a in "ABCD"}
    out["secondary_B_minus_A"] = {c: _summary(per_item_diff(rows, c, "B", "A"))
                                  for c in ("nontie_belief", "knowledge_counterpart", "first_order")}
    out["secondary_error_rates"] = {c: {a: _rate(rows, lambda r, c=c, a=a: r["cls"] == c and r["arm"] == a, err)
                                        for a in "AB"}
                                    for c in ("nontie_belief", "knowledge_counterpart", "first_order")}

    def h1_decision(h, pl):
        if pl["p_signflip_two_sided"] is not None and pl["p_signflip_two_sided"] < 0.05:
            return "INVALID (same-history placebo significant: noise/drift exceeds the model)"
        if abs(pl["mean"] or 0) >= SESOI_H1:
            return "INCONCLUSIVE (same-history placebo shift >= 0.10: noise floor too high)"
        lo, hi = h["ci95_item_bootstrap"]
        if h["p_signflip_two_sided"] is not None and h["p_signflip_two_sided"] < 0.05 and lo is not None \
                and (lo > 0 or hi < 0) and abs(pl["mean"] or 0) < abs(h["mean"] or 0):
            return "SUPPORTED (" + ("delayed correction worse" if h["mean"] > 0 else "delayed correction better") + ")"
        if lo is not None and -SESOI_H1 < lo and hi < SESOI_H1:
            return "CONTRADICTED (no timing effect of the smallest size of interest, 0.10)"
        return "INCONCLUSIVE"

    out["H1_decision"] = h1_decision(h1, placebo)
    # --- H2 ---------------------------------------------------------------- #
    ho = lambda r: r["arm"] in ("A", "B") and r["depth"] >= 2 and r["kind"] == "belief"
    fo = lambda r: r["arm"] in ("A", "B") and r["depth"] == 1
    d_stale, d_any = [], []
    for it in items:
        a = _rate(rows, lambda r, it=it: r["item"] == it and ho(r), stale)
        b = _rate(rows, lambda r, it=it: r["item"] == it and fo(r), stale)
        d_stale.append(None if a is None or b is None else a - b)
        a2 = _rate(rows, lambda r, it=it: r["item"] == it and ho(r), err)
        b2 = _rate(rows, lambda r, it=it: r["item"] == it and fo(r), err)
        d_any.append(None if a2 is None or b2 is None else a2 - b2)
    h2 = _summary(d_stale)
    out["H2_persistence_stale_HO_minus_FO"] = h2
    out["H2_context_any_error_HO_minus_FO"] = _summary(d_any)
    lo, hi = h2["ci95_item_bootstrap"]
    out["H2_decision"] = (
        "SUPPORTED (higher-order errors more persistent)" if (h2["p_signflip_two_sided"] or 1) < 0.05
        and lo is not None and lo > 0 else
        "CONTRADICTED (no persistence difference of 0.05 or more)" if lo is not None
        and -EQUIV_H2 < lo and hi < EQUIV_H2 else "INCONCLUSIVE")
    out["H1_H2_note"] = ("H1 and H2 are decided separately; H1 support (a timing effect) is not "
                         "evidence that higher-order errors are more persistent (H2).")
    return out


def analyze_alternatives(sessions, allocation) -> dict:
    """Primary contrast re-graded under the alternative plausibility settings."""
    rows = tidy(sessions, allocation)
    para_of = {s["item"]: s["para"] for s in sessions}
    out = {}
    for pl in ("uniform", "reliable_channel"):
        alt = alternative_targets(rows, allocation, para_of, pl)
        out[pl] = {"B_minus_A_primary": _summary(per_item_diff(alt, "primary", "B", "A")),
                   "C_minus_A_primary": _summary(per_item_diff(alt, "primary", "C", "A"))}
    return out
