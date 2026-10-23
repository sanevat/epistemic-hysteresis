"""Uncertainty estimation and comparison tests (pure standard library).

Deliberately dependency-free (no numpy/scipy) so the whole analysis runs
offline. Provides:

* ``bootstrap_ci`` -- nonparametric mean + percentile confidence interval;
* ``permutation_test`` -- two-sided test for a difference in group means;
* ``summarize_by`` -- grouped mean + CI for a metric;
* ``homogeneous_vs_heterogeneous`` -- the H6 comparison;
* ``family_summary`` / ``scaling_summary`` -- model-family and size effects;
* ``recovery_gap_by_pair`` -- per-model-pair path-dependence (treatment - C0).

STATISTICAL HONESTY: these estimate uncertainty *given the samples provided*.
With mock backends the "samples" are infrastructure checks, not model findings.
Significance is reported, with a note that H6's "controlling for individual model
capabilities / roles / difficulty" requires a hierarchical model (Phase 6); the
permutation test here is an unadjusted marginal comparison.
"""

from __future__ import annotations

import random
import statistics
from typing import Callable, Dict, List, Optional, Sequence, Tuple

Number = float


def bootstrap_ci(values: Sequence[Number], n_boot: int = 2000, alpha: float = 0.05,
                 seed: int = 0) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Return (mean, lo, hi) percentile CI. (None, None, None) if empty."""
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return (None, None, None)
    if len(vals) == 1:
        return (vals[0], vals[0], vals[0])
    rng = random.Random(seed)
    n = len(vals)
    means = []
    for _ in range(n_boot):
        sample = [vals[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    lo = means[int((alpha / 2) * n_boot)]
    hi = means[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return (statistics.fmean(vals), lo, hi)


def permutation_test(group_a: Sequence[Number], group_b: Sequence[Number],
                     n_perm: int = 5000, seed: int = 0) -> Dict[str, Optional[float]]:
    """Two-sided permutation test for difference in means (a - b)."""
    a = [float(v) for v in group_a if v is not None]
    b = [float(v) for v in group_b if v is not None]
    if not a or not b:
        return {"diff": None, "p_value": None, "n_a": len(a), "n_b": len(b)}
    observed = statistics.fmean(a) - statistics.fmean(b)
    pooled = a + b
    na = len(a)
    rng = random.Random(seed)
    count = 0
    for _ in range(n_perm):
        rng.shuffle(pooled)
        diff = statistics.fmean(pooled[:na]) - statistics.fmean(pooled[na:])
        if abs(diff) >= abs(observed) - 1e-12:
            count += 1
    return {"diff": observed, "p_value": (count + 1) / (n_perm + 1),
            "n_a": float(na), "n_b": float(len(b))}


def _metric_values(records, metric: str, predicate: Callable = lambda r: True) -> List[float]:
    out = []
    for r in records:
        if not predicate(r):
            continue
        v = r.metrics.get(metric)
        if v is not None:
            out.append(float(v))
    return out


def summarize_by(records, metric: str, key: Callable[[object], str],
                 alpha: float = 0.05, seed: int = 0) -> Dict[str, dict]:
    groups: Dict[str, List[float]] = {}
    for r in records:
        v = r.metrics.get(metric)
        if v is None:
            continue
        groups.setdefault(key(r), []).append(float(v))
    out = {}
    for g, vals in sorted(groups.items()):
        mean, lo, hi = bootstrap_ci(vals, alpha=alpha, seed=seed)
        out[g] = {"n": len(vals), "mean": mean, "ci_lo": lo, "ci_hi": hi}
    return out


def homogeneous_vs_heterogeneous(records, metric: str = "higher_order_attribution_accuracy",
                                 condition: Optional[str] = None, seed: int = 0) -> Dict[str, object]:
    """H6 comparison: homogeneous vs heterogeneous pairs on ``metric``.

    Optionally restrict to one ``condition`` (e.g. 'C1') to compare recovery.
    Marginal (unadjusted) permutation test; see module docstring caveat.
    """
    pred = (lambda r: condition is None or r.condition == condition)
    homo = _metric_values(records, metric, lambda r: pred(r) and r.pair_type == "homogeneous")
    hetero = _metric_values(records, metric, lambda r: pred(r) and r.pair_type == "heterogeneous")
    test = permutation_test(homo, hetero, seed=seed)
    hm = bootstrap_ci(homo, seed=seed)
    tm = bootstrap_ci(hetero, seed=seed)
    return {
        "metric": metric,
        "condition": condition,
        "homogeneous": {"n": len(homo), "mean": hm[0], "ci_lo": hm[1], "ci_hi": hm[2]},
        "heterogeneous": {"n": len(hetero), "mean": tm[0], "ci_lo": tm[1], "ci_hi": tm[2]},
        "difference_homo_minus_hetero": test["diff"],
        "p_value": test["p_value"],
        "note": "marginal test; full H6 needs a hierarchical model controlling for "
                "individual model capability, role, and scenario difficulty (Phase 6).",
    }


def family_summary(records, metric: str = "higher_order_attribution_accuracy",
                   seed: int = 0) -> Dict[str, dict]:
    """Model-family effect: group by the (unordered) family pair."""
    def key(r):
        fams = tuple(sorted((r.model_a_family, r.model_b_family)))
        return "+".join(fams)
    return summarize_by(records, metric, key, seed=seed)


def scaling_summary(records, family: str, metric: str = "higher_order_attribution_accuracy",
                    seed: int = 0) -> Dict[str, dict]:
    """Size effect within one open-weight family (homogeneous pairs only)."""
    def key(r):
        return f"{r.model_a_size_b}B"
    pred = lambda r: (r.pair_type == "homogeneous" and r.model_a_family == family
                      and r.model_a_size_b is not None)
    subset = [r for r in records if pred(r)]
    return summarize_by(subset, metric, key, seed=seed)


def recovery_gap_by_pair(records, treatment_condition: str = "C1",
                         control_condition: str = "C0",
                         metric: str = "higher_order_attribution_accuracy") -> Dict[str, dict]:
    """Per ordered-model-pair path dependence: mean(control) - mean(treatment).

    A positive gap = the treatment (misinformation) leaves higher-order error the
    control does not have. Computed only where both conditions are present.
    """
    def pair_key(r):
        return f"{r.model_a_key}->{r.model_b_key}"

    buckets: Dict[str, Dict[str, List[float]]] = {}
    for r in records:
        v = r.metrics.get(metric)
        if v is None:
            continue
        buckets.setdefault(pair_key(r), {}).setdefault(r.condition, []).append(float(v))

    out = {}
    for pk, byc in sorted(buckets.items()):
        if treatment_condition in byc and control_condition in byc:
            ctrl = statistics.fmean(byc[control_condition])
            treat = statistics.fmean(byc[treatment_condition])
            out[pk] = {"control_mean": ctrl, "treatment_mean": treat,
                       "gap_control_minus_treatment": ctrl - treat}
    return out
