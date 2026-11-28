"""Simulation-based power for the H3/H4 repair-protocol experiment (pure stdlib)."""

from __future__ import annotations

import math
import random
import statistics
from typing import Dict, List, Sequence

SCENARIOS = {
    "central":     {"sigma_fam": 0.20, "sigma_cell": 0.05, "sigma_slot": 0.05},
    "optimistic":  {"sigma_fam": 0.10, "sigma_cell": 0.0, "sigma_slot": 0.0},
    "pessimistic": {"sigma_fam": 0.30, "sigma_cell": 0.10, "sigma_slot": 0.10},
}
RATES = {"miss": 0.06,
         "FA_D": 0.09,
         "FA_M": 0.45,
         "FA_R": 0.03}


def _clip(p: float) -> float:
    return min(0.995, max(0.005, p))


def _fam_rate(rng, mu, u, sc, reps, slots=2):
    w = rng.gauss(0, sc["sigma_cell"])
    hits = n = 0
    for _ in range(slots):
        p = _clip(mu + u + w + rng.gauss(0, sc["sigma_slot"]))
        for _ in range(reps):
            hits += rng.random() < p
            n += 1
    return hits / n


def simulate(F: int, reps, mu_x: float, mu_y: float, sc: Dict[str, float], rng: random.Random,
             rho: float = 1.0) -> List[float]:
    """reps = R or (R_x, R_y); rho = correlation of the family effect between the"""
    rx, ry = reps if isinstance(reps, tuple) else (reps, reps)
    d = []
    for _ in range(F):
        u = rng.gauss(0, sc["sigma_fam"])
        uy = rho * u + math.sqrt(max(0.0, 1 - rho * rho)) * rng.gauss(0, sc["sigma_fam"])
        d.append(_fam_rate(rng, mu_x, u, sc, rx) - _fam_rate(rng, mu_y, uy, sc, ry))
    return d


def simulate_dd(F, reps, j1, j2, sc, rng):
    """H4d"""
    a = simulate(F, reps, *j1, sc, rng, rho=0.5)
    b = simulate(F, reps, *j2, sc, rng, rho=0.5)
    return [x - y for x, y in zip(a, b)]


def _signflip(d: Sequence[float], rng: random.Random, n_perm: int) -> float:
    obs = abs(statistics.fmean(d))
    hits = sum(abs(statistics.fmean(x if rng.random() < 0.5 else -x for x in d)) >= obs - 1e-12
               for _ in range(n_perm))
    return (hits + 1) / (n_perm + 1)


def _ci(d):
    m = statistics.fmean(d)
    se = statistics.pstdev(d) / math.sqrt(len(d)) if len(d) > 1 else 0.0
    return m - 1.96 * se, m + 1.96 * se


def operating(F, reps, kind, mu_x=None, mu_y=None, sesoi=0.10, scenario="central", n_sims=400,
              n_perm=199, seed=0, j1=None, j2=None, rho=None) -> Dict[str, float]:
    """P(significant & CI excludes 0), P(CI inside +-sesoi) for one contrast."""
    rng = random.Random(seed)
    sc = SCENARIOS[scenario] if isinstance(scenario, str) else scenario
    sig = eq = 0
    for _ in range(n_sims):
        r = rho if rho is not None else (0.5 if kind == "J" else 1.0)
        d = simulate_dd(F, reps, j1, j2, sc, rng) if kind == "dd" else simulate(F, reps, mu_x, mu_y, sc, rng, rho=r)
        lo, hi = _ci(d)
        sig += _signflip(d, rng, n_perm) < 0.05 and (lo > 0 or hi < 0)
        eq += -sesoi < lo and hi < sesoi
    return {"p_supported": sig / n_sims, "p_equivalence": eq / n_sims}


def evaluate(F: int, R: int, R3: int, scenario: str = "central", n_sims: int = 1000, seed: int = 0) -> dict:
    """Operating characteristics of one design"""
    r = RATES
    J = lambda mx, my, s, **kw: operating(F, R, "J", mx, my, sesoi=0.20, scenario=scenario, n_sims=n_sims,
                                          seed=s, **kw)
    out = {
        "H4a J_D (true ~0.85)": J(1 - r["miss"], r["FA_D"], seed),
        "H4b J_M (true ~0.49)": J(1 - r["miss"], r["FA_M"], seed + 1),
        "H4b J_M (true 0.25)": J(1 - r["miss"], 0.69, seed + 2),
        "H4b J_M null: confirmation ignored": J(0.55, 0.55, seed + 3, rho=1.0),
        "H4c J_K (true ~0.91)": operating(F, (R, R3), "J", 1 - r["miss"], r["FA_R"], sesoi=0.20,
                                          scenario=scenario, n_sims=n_sims, seed=seed + 4),
    }
    for base in (r["FA_R"], 0.30):
        for dl in (0.0, 0.10, 0.15, 0.20):
            out[f"PI base {base} delta {dl}"] = operating(F, R3, "paired", base + dl, base, scenario=scenario,
                                                          n_sims=n_sims, seed=seed + 5 + int(100 * (dl + base)))
    out["PI placebo (replicate split)"] = operating(F, R3 // 2, "paired", r["FA_R"], r["FA_R"], scenario=scenario,
                                                    n_sims=n_sims, seed=seed + 99)
    for g in (0.0, 0.15, 0.25, 0.40):
        out[f"H4d J_D - J_M = {g}"] = operating(F, R, "dd", sesoi=0.15, scenario=scenario, n_sims=n_sims,
                                                seed=seed + 50 + int(100 * g),
                                                j1=(1 - r["miss"], r["FA_D"]), j2=(1 - r["miss"], r["FA_D"] + g))
    return out


def invocations(F: int, R: int, R3: int) -> int:
    """Per family"""
    return F * ((2 + 8 + 2) * R + 4 * R3)
