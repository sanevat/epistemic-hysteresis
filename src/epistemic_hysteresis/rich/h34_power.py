"""Simulation-based power for the H3/H4 repair-protocol experiment (pure stdlib).

Unit of inference: the FAMILY (F families). Each family has exactly 2 slots per
class (one per role assignment; frozen allocation), each asked R times per cell.

Generative model per family f and cell x of a contrast (x, y):
    p_fx = clip(mu_x + u_f + w_fx + v_fxs),  u_f ~ N(0, sigma_fam)   shared family difficulty
                                              w_fx ~ N(0, sigma_cell) family x cell
                                              v_fxs ~ N(0, sigma_slot) slot (role)
    response ~ Bernoulli(p_fx) independently given p (supported by the H1/H2
    and stability calibrations: same-history agreement = i.i.d. Bernoulli).
Estimator d_f = mean_x - mean_y over the family's responses; test = two-sided
sign-flip over families (Monte Carlo), alpha 0.05; decision intervals use the
normal approximation mean +- 1.96 sd / sqrt(F) (the analysis uses the item
bootstrap; the two agree closely at these sizes).

Quantities (all in "attribution of the TRUE value" or "error" units):
  H4a J_D  = attrib(Dp) - attrib(Dm)  mu = (1 - miss, FA_D)
  H4b J_M  = attrib(Mp) - attrib(Mm)  mu = (1 - miss, FA_M)
  H4c J_K  = attrib(value N) - attrib(retract N)  mu = (1 - miss, FA_R)
  H3       error(retract Mp) - error(retract N)    mu = (FA_R + Delta, FA_R)
  H4d      J_D - J_M (both from the same family)
"""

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
# calibrated from the existing records (rich/h3_taxonomy, results/h3_h4_overattribution_taxonomy.json)
RATES = {"miss": 0.06,     # value-target higher-order belief error (depth 2-3): 17/294
         "FA_D": 0.09,     # depth-2 correction-chain ties: 37/423
         "FA_M": 0.45,     # depth-3 confirmation ties: no data; depth-3 delivery ties 0.27-0.63
         "FA_R": 0.03}     # retraction / verification ties at depth 2: 0/60 (prior-rounded up)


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
    """reps = R or (R_x, R_y); rho = correlation of the family effect between the
    two cells (1: same difficulty, e.g. two protocols on the same slot and target;
    0.5: the two cells of a J contrast, whose targets differ)."""
    rx, ry = reps if isinstance(reps, tuple) else (reps, reps)
    d = []
    for _ in range(F):
        u = rng.gauss(0, sc["sigma_fam"])
        uy = rho * u + math.sqrt(max(0.0, 1 - rho * rho)) * rng.gauss(0, sc["sigma_fam"])
        d.append(_fam_rate(rng, mu_x, u, sc, rx) - _fam_rate(rng, mu_y, uy, sc, ry))
    return d


def simulate_dd(F, reps, j1, j2, sc, rng):
    """H4d: per family J_D - J_M (two independent 2-cell contrasts)."""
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
    """Operating characteristics of one design: R replicates in the value cells
    and retract:Dp, R3 replicates in the H3 cells retract:N and retract:Mp."""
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
            out[f"H3 base {base} delta {dl}"] = operating(F, R3, "paired", base + dl, base, scenario=scenario,
                                                          n_sims=n_sims, seed=seed + 5 + int(100 * (dl + base)))
    out["H3 placebo (replicate split)"] = operating(F, R3 // 2, "paired", r["FA_R"], r["FA_R"], scenario=scenario,
                                                    n_sims=n_sims, seed=seed + 99)
    for g in (0.0, 0.15, 0.25, 0.40):
        out[f"H4d J_D - J_M = {g}"] = operating(F, R, "dd", sesoi=0.15, scenario=scenario, n_sims=n_sims,
                                                seed=seed + 50 + int(100 * g),
                                                j1=(1 - r["miss"], r["FA_D"]), j2=(1 - r["miss"], r["FA_D"] + g))
    return out


def invocations(F: int, R: int, R3: int) -> int:
    """Per family: value N 2 probes, value Dp/Dm/Mp/Mm 2 each, retract Dp 2 (all R);
    retract N and Mp 2 each (R3)."""
    return F * ((2 + 8 + 2) * R + 4 * R3)
