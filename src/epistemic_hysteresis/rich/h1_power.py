"""Simulation-based power analysis for the H1 timing experiment (pure stdlib).

Generative model per response (primary tie-UNKNOWN belief questions):
  item i:            p_i = p0 + u_i,            u_i ~ N(0, sigma_item)   [difficulty]
                     + paraphrase offset         ~ N(0, sigma_para)   [between items]
  role r of item i:  + w_ir                      ~ N(0, sigma_role)
  probe position j:  + v_irj                     ~ N(0, sigma_pos)
  arm B (delayed):   + Delta_i,                Delta_i ~ N(Delta, tau) [effect heterogeneity]
  response:          Bernoulli(clip(p)), independent given p (supported by the
                     exact-repeat calibration: same-history agreement matched the
                     i.i.d. Bernoulli prediction).
Arms A and C share the same history and hence the same p (C validates the test's
type-I error under the clustering). The primary-probe counts per (item, role)
are the ACTUAL counts of the frozen allocation.

Test (pre-registered): item-level paired difference d_i = mean error(B) - mean
error(A) over all of item i's primary responses; two-sided sign-flip
permutation test over items (Monte Carlo); alpha = 0.05.
"""

from __future__ import annotations

import random
import statistics
from typing import Dict, List, Sequence, Tuple

SCENARIOS = {
    # calibrated: sigma_item from the existing records (0.26); small within-item terms
    "central":     {"sigma_item": 0.26, "sigma_para": 0.05, "sigma_role": 0.03, "sigma_pos": 0.05, "tau": 0.05},
    "optimistic":  {"sigma_item": 0.15, "sigma_para": 0.0, "sigma_role": 0.0, "sigma_pos": 0.0, "tau": 0.0},
    "pessimistic": {"sigma_item": 0.30, "sigma_para": 0.10, "sigma_role": 0.05, "sigma_pos": 0.10, "tau": 0.10},
}
P0 = 0.337   # tie-UNKNOWN belief error rate (h1_calibration)


def _clip(p: float) -> float:
    return min(0.99, max(0.01, p))


def _signflip_p(d: Sequence[float], rng: random.Random, n_perm: int) -> float:
    obs = abs(statistics.fmean(d))
    hits = 0
    for _ in range(n_perm):
        if abs(statistics.fmean(x if rng.random() < 0.5 else -x for x in d)) >= obs - 1e-12:
            hits += 1
    return (hits + 1) / (n_perm + 1)


def simulate_once(k: Sequence[Tuple[int, int]], reps: int, delta: float, sc: Dict[str, float],
                  rng: random.Random, p0: float = P0, compare: str = "BA") -> List[float]:
    """k = [(primary count role A, primary count role B) per item]. Returns d_i."""
    d = []
    for (ka, kb) in k:
        base = p0 + rng.gauss(0, sc["sigma_item"]) + rng.gauss(0, sc["sigma_para"])
        eff = rng.gauss(delta, sc["tau"]) if delta or sc["tau"] else 0.0
        errs = {"A": [0, 0], "B": [0, 0], "C": [0, 0]}
        for kr in (ka, kb):
            role = base + rng.gauss(0, sc["sigma_role"])
            for _ in range(kr):
                pos = role + rng.gauss(0, sc["sigma_pos"])
                for arm, p in (("A", pos), ("C", pos), ("B", pos + eff)):
                    q = _clip(p)
                    for _ in range(reps):
                        errs[arm][0] += rng.random() < q
                        errs[arm][1] += 1
        x, y = (errs["B"], errs["A"]) if compare == "BA" else (errs["C"], errs["A"])
        d.append(x[0] / x[1] - y[0] / y[1])
    return d


def power(k, reps, delta, scenario="central", n_sims=300, n_perm=199, seed=0, alpha=0.05,
          compare="BA") -> float:
    rng = random.Random(seed)
    sc = SCENARIOS[scenario] if isinstance(scenario, str) else scenario
    hits = 0
    for _ in range(n_sims):
        d = simulate_once(k, reps, delta, sc, rng, compare=compare)
        hits += _signflip_p(d, rng, n_perm) <= alpha
    return hits / n_sims


def grid(rows: List[dict], n_items=(16, 24, 32, 48, 64), reps=(2, 3, 4, 6), deltas=(0.10, 0.15, 0.20),
         scenarios=("central",), n_sims=300, n_perm=199, seed=0) -> dict:
    out = {}
    for sc in scenarios:
        for n in n_items:
            k = [(len(r["allocation"]["A"]["primary"]), len(r["allocation"]["B"]["primary"]))
                 for r in rows[:n]]
            for R in reps:
                for dl in deltas:
                    out[f"{sc}|N={n}|R={R}|delta={dl}"] = power(k, R, dl, sc, n_sims, n_perm, seed)
    return out


def type1(rows: List[dict], n_items: int, reps: int, scenario="central", n_sims=400, seed=1) -> dict:
    """Empirical false-positive rate of the item-level sign-flip test, both for the
    true null (B vs A at delta 0) and the same-history placebo (C vs A)."""
    k = [(len(r["allocation"]["A"]["primary"]), len(r["allocation"]["B"]["primary"]))
         for r in rows[:n_items]]
    return {"BA_null": power(k, reps, 0.0, scenario, n_sims, 199, seed),
            "CA_placebo": power(k, reps, 0.0, scenario, n_sims, 199, seed + 7, compare="CA")}
