"""Causal estimand for history-dependent higher-order error (hysteresis)."""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional, Sequence


def tv_distance(a: Sequence[str], b: Sequence[str]) -> float:
    """Total-variation distance between two empirical answer distributions."""
    ca, cb = Counter(map(str, a)), Counter(map(str, b))
    na, nb = sum(ca.values()), sum(cb.values())
    if na == 0 or nb == 0:
        return float("nan")
    keys = set(ca) | set(cb)
    return 0.5 * sum(abs(ca[k] / na - cb[k] / nb) for k in keys)


def history_dependent_error(h1: Dict[str, List[str]], h2: Dict[str, List[str]]) -> dict:
    """h1/h2 map probe-path -> list of answers across repetitions."""
    paths = sorted(set(h1) & set(h2))
    per = {p: tv_distance(h1[p], h2[p]) for p in paths}
    vals = [v for v in per.values() if v == v]  # drop NaN
    return {"per_probe_tv": per, "mean_hde": (sum(vals) / len(vals) if vals else None),
            "n_probes": len(vals)}


def _modal(xs: Sequence[str]) -> Optional[str]:
    xs = [str(x) for x in xs]
    return Counter(xs).most_common(1)[0][0] if xs else None


def justified_shift(h1: Dict[str, List[str]], h2: Dict[str, List[str]],
                    oracle_h1: Dict[str, str], oracle_h2: Dict[str, str]) -> dict:
    """For a non-equivalent control pair"""
    paths = sorted(set(h1) & set(h2) & set(oracle_h1) & set(oracle_h2))
    rows = {}
    for p in paths:
        oracle_differs = oracle_h1[p] != oracle_h2[p]
        model_differs = _modal(h1[p]) != _modal(h2[p])
        rows[p] = {"oracle_differs": oracle_differs, "model_differs": model_differs,
                   "aligned": oracle_differs == model_differs}
    return rows
