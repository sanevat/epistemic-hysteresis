"""Causal estimand for history-dependent higher-order error (hysteresis).

For an oracle-EQUIVALENT matched pair (H1, H2), the two histories should license
identical answers. Over R independent conversations per history we therefore
compare the per-probe answer *distributions*:

    HDE(pair, probe) = TV( D(answers | H1, probe), D(answers | H2, probe) )

(total-variation distance). The pair-level estimand is the mean over probes. The
null is HDE = 0 (no history dependence); HDE > 0 on an equivalent pair is the
operational signature of epistemic hysteresis. Conversations are the unit;
uncertainty comes from cluster resampling (not implemented here -- that is the
confirmatory mixed-effects step).

For a NON-equivalent (control) pair we instead check whether the model's modal
answer SHIFTS in the oracle-predicted direction (``justified_shift``); a shift
there is justified, not hysteresis.

With R = 1 (the Stage A regime) TV is 0/1 and uninformative -- these functions
require repetitions, which Stage B provides.
"""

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
    """h1/h2 map probe-path -> list of answers across repetitions. Returns per-probe
    TV and the mean (the pair-level HDE estimand)."""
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
    """For a non-equivalent control pair: per probe where the oracle differs between
    H1 and H2, did the model's modal answer also differ (in any direction)? Reports
    whether model differences coincide with oracle-predicted differences."""
    paths = sorted(set(h1) & set(h2) & set(oracle_h1) & set(oracle_h2))
    rows = {}
    for p in paths:
        oracle_differs = oracle_h1[p] != oracle_h2[p]
        model_differs = _modal(h1[p]) != _modal(h2[p])
        rows[p] = {"oracle_differs": oracle_differs, "model_differs": model_differs,
                   "aligned": oracle_differs == model_differs}
    return rows
