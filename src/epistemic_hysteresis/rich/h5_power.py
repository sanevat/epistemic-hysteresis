"""Simulation-based power for the H5 (PAER) confirmatory test (pure stdlib).

Paired generative model. Every method is asked the SAME slots of the SAME
families, so difficulty is shared across methods:

  p(f, m, x, s) = clip( mu(m, x) + u_f + w_fx + v_fxs + t_fmx )
      u_f   ~ N(0, sigma_fam)    family difficulty           (shared by methods)
      w_fx  ~ N(0, sigma_cell)   family x cell               (shared)
      v_fxs ~ N(0, sigma_slot)   slot (role) within cell     (shared)
      t_fmx ~ N(0, tau)          method-specific deviation   (NOT shared)
  response ~ Bernoulli(p), R replicates per slot and cell (x = licensed /
  unlicensed cell of the contrast; 2 slots per cell per family).

J(f, m) = mean attrib(licensed) - mean attrib(unlicensed); a method contrast is
d_f = J(f, a) - J(f, b). Test = two-sided family-level sign-flip (199
permutations) + normal-approximation 95% CI (the analysis uses the exact /
20,000-draw sign-flip and the family bootstrap).

Scenarios. "near_deterministic" matches H4: within-cell replicate disagreement
was 2.2%, i.e. slot effects dominate and replicates add little information.

Calibration (H4, standard prompting S0, 18 families):
  licM: attrib(Mp) = 1.00, attrib(Mm) = 0.84  (J_M = 0.157)
  licD: attrib(Dp) = 1.00, attrib(Dm) = 0.17  (J_D = 0.833)
"""

from __future__ import annotations

import math
import random
import statistics
from typing import Dict, List, Sequence, Tuple

SCENARIOS = {
    "central":            {"sigma_fam": 0.15, "sigma_cell": 0.05, "sigma_slot": 0.10, "tau": 0.10},
    "pessimistic":        {"sigma_fam": 0.20, "sigma_cell": 0.10, "sigma_slot": 0.15, "tau": 0.15},
    "near_deterministic": {"sigma_fam": 0.15, "sigma_cell": 0.05, "sigma_slot": 0.40, "tau": 0.10},
}
S0_M = (1.00, 0.84)
S0_D = (1.00, 0.17)
PAER_SCENARIOS = {"none (= S0)": (1.00, 0.84), "weak": (0.98, 0.65), "moderate": (0.96, 0.45),
                  "strong": (0.95, 0.25)}
SIMPLE_SCENARIOS = {"no help": (1.00, 0.84), "some help": (0.98, 0.70)}


def _clip(p: float) -> float:
    return min(1.0, max(0.0, p))


def _signflip(d: Sequence[float], rng: random.Random, n_perm: int = 199) -> float:
    obs = abs(statistics.fmean(d))
    hits = sum(abs(statistics.fmean(x if rng.random() < 0.5 else -x for x in d)) >= obs - 1e-12
               for _ in range(n_perm))
    return (hits + 1) / (n_perm + 1)


def _ci(d):
    m = statistics.fmean(d)
    se = statistics.pstdev(d) / math.sqrt(len(d))
    return m - 1.96 * se, m + 1.96 * se


def simulate(F: int, R: int, a: Tuple[float, float], b: Tuple[float, float], sc: Dict[str, float],
             rng: random.Random, slots: int = 2) -> List[float]:
    d = []
    for _ in range(F):
        u = rng.gauss(0, sc["sigma_fam"])
        J = {}
        for name, mu in (("a", a), ("b", b)):
            J[name] = 0.0
        shared = {x: (rng.gauss(0, sc["sigma_cell"]), [rng.gauss(0, sc["sigma_slot"]) for _ in range(slots)])
                  for x in (0, 1)}
        for name, mu in (("a", a), ("b", b)):
            rates = []
            for x in (0, 1):
                w, vs = shared[x]
                t = rng.gauss(0, sc["tau"])
                hits = n = 0
                for v in vs:
                    p = _clip(mu[x] + u + w + v + t)
                    for _ in range(R):
                        hits += rng.random() < p
                        n += 1
                rates.append(hits / n)
            J[name] = rates[0] - rates[1]
        d.append(J["a"] - J["b"])
    return d


def contrast(F: int, R: int, a, b, scenario: str = "central", n_sims: int = 1000, seed: int = 0,
             sesoi: float = 0.10, margin: float = 0.10) -> Dict[str, float]:
    """P(superior: significant and CI > 0), P(equivalent: CI inside +-sesoi),
    P(non-inferior: CI lower bound > -margin) for J(a) - J(b)."""
    rng = random.Random(seed)
    sc = SCENARIOS[scenario]
    sup = eq = ni = 0
    for _ in range(n_sims):
        d = simulate(F, R, a, b, sc, rng)
        lo, hi = _ci(d)
        sup += _signflip(d, rng) < 0.05 and lo > 0
        eq += -sesoi < lo and hi < sesoi
        ni += lo > -margin
    return {"p_superior": sup / n_sims, "p_equivalent": eq / n_sims, "p_noninferior": ni / n_sims}


def evaluate(F: int, R_M: int, R_o: int, scenario: str = "central", n_sims: int = 1000, seed: int = 0) -> dict:
    out, k = {}, 0
    for pn, pa in PAER_SCENARIOS.items():
        out[f"H5a PAER({pn}) vs S0"] = contrast(F, R_M, pa, S0_M, scenario, n_sims, seed + k); k += 1
        for sn, sa in SIMPLE_SCENARIOS.items():
            out[f"H5b PAER({pn}) vs simple({sn})"] = contrast(F, R_M, pa, sa, scenario, n_sims, seed + k); k += 1
    out["ablation PAER(moderate) vs A(half effect)"] = contrast(F, R_M, (0.96, 0.45), (0.98, 0.65), scenario, n_sims, seed + 50)
    out["ablation PAER(moderate) vs A(no effect)"] = contrast(F, R_M, (0.96, 0.45), S0_M, scenario, n_sims, seed + 51)
    out["ablation PAER(moderate) vs A(same)"] = contrast(F, R_M, (0.96, 0.45), (0.96, 0.45), scenario, n_sims, seed + 52)
    out["guard J_D PAER(=S0)"] = contrast(F, R_o, S0_D, S0_D, scenario, n_sims, seed + 60)
    out["guard J_D PAER(misses +0.15)"] = contrast(F, R_o, (0.85, 0.17), S0_D, scenario, n_sims, seed + 61)
    return out
