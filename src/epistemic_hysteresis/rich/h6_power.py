"""Simulation-based power for H6 (pure stdlib; no model data beyond the H4/H5"""

from __future__ import annotations

import itertools
import math
import random
import statistics
from typing import Dict, List, Sequence, Tuple

from .h5_power import SCENARIOS, _ci, _clip, simulate

S0_REGIMES = {"claude_like": (1.00, 0.84), "mid_deficit": (1.00, 0.50), "no_deficit": (1.00, 0.10)}
PAER_EFFECTS = {"full repair (as Claude)": (1.00, 0.00), "strong partial": (0.97, 0.30),
                "moderate partial": (0.97, 0.50), "weak partial": (0.98, 0.65)}


def _signflip(d: Sequence[float], rng: random.Random, n_perm: int = 499) -> float:
    obs = abs(statistics.fmean(d))
    hits = sum(abs(statistics.fmean(x if rng.random() < 0.5 else -x for x in d)) >= obs - 1e-12
               for _ in range(n_perm))
    return (hits + 1) / (n_perm + 1)


def contrast(F: int, R: int, a, b, scenario: str, alphas: Sequence[float], n_sims: int, seed: int,
             eq: float = 0.20) -> Dict[str, float]:
    rng = random.Random(seed)
    sc = SCENARIOS[scenario]
    sup = {al: 0 for al in alphas}
    con = 0
    for _ in range(n_sims):
        d = simulate(F, R, a, b, sc, rng)
        lo, hi = _ci(d)
        p = _signflip(d, rng)
        for al in alphas:
            sup[al] += p < al and lo > 0
        con += -eq < lo and hi < eq
    out = {f"p_supported_alpha_{al:.4f}": sup[al] / n_sims for al in alphas}
    out["p_contradicted_within_0.20"] = con / n_sims
    out["true_difference"] = (a[0] - a[1]) - (b[0] - b[1])
    return out


def part1(F: int = 24, R_M: int = 2, k_models: int = 3, n_sims: int = 400, seed: int = 0) -> dict:
    alphas = (0.05, 0.05 / k_models)
    out, j = {}, 0
    for scen in ("central", "pessimistic", "near_deterministic"):
        for reg, s0 in S0_REGIMES.items():
            for name, pa in PAER_EFFECTS.items():
                if pa[1] >= s0[1]:
                    continue
                out[f"{scen} | S0 {reg} | PAER {name}"] = contrast(F, R_M, pa, s0, scen, alphas, n_sims, seed + j)
                j += 1
            out[f"{scen} | S0 {reg} | PAER no effect"] = contrast(F, R_M, s0, s0, scen, alphas, n_sims, seed + j)
            j += 1
    return out


def blocks(R_M: int = 2, n_sims: int = 400, seed: int = 100) -> dict:
    """Sensitivity blocks"""
    out = {}
    for F in (6, 18):
        for name in ("full repair (as Claude)", "moderate partial"):
            out[f"F={F} | S0 claude_like | PAER {name}"] = contrast(
                F, R_M, PAER_EFFECTS[name], S0_REGIMES["claude_like"], "near_deterministic", (0.05,), n_sims,
                seed + F)
    return out


def _live_once(k: int, G: int, delta: float, comp: Sequence[float], q: Sequence[Tuple[float, float]],
               sigma_fam: float, rng: random.Random) -> List[float]:
    cells = (("Mp", 0.5, 0), ("Mm", 0.25, 1), ("Me", 0.25, 1))
    D = []
    for _ in range(G):
        u = rng.gauss(0, sigma_fam)
        ba = {}
        for a in range(k):
            for b in range(k):
                tot = 0.0
                for _, w, idx in cells:
                    s = 0
                    for src in (0, 1):
                        rcp = b if src == 0 else a
                        ok = rng.random() < comp[a] * comp[b]
                        p = _clip(q[rcp][idx] + u + (delta if a != b else 0.0))
                        s += ok and rng.random() < p
                    tot += w * s / 2
                ba[(a, b)] = tot
        ds = [(ba[(x, y)] + ba[(y, x)]) / 2 - (ba[(x, x)] + ba[(y, y)]) / 2
              for x, y in itertools.combinations(range(k), 2)]
        D.append(statistics.fmean(ds))
    return D


def part2(k: int, G: int, n_sims: int = 400, seed: int = 0, eq: float = 0.20) -> dict:
    """Recipients modelled on standard prompting"""
    types = [(1.00, 0.16), (1.00, 0.50), (0.95, 0.90), (1.00, 0.16)][:k]
    out = {}
    for cname, comp in (("fully compliant", [1.0] * k), ("compliance 0.95", [0.95] * k),
                        ("one sloppy actor (0.70)", [0.95] * (k - 1) + [0.70])):
        for delta in (0.0, -0.10, -0.20, -0.30):
            rng = random.Random(seed + int(abs(delta) * 100) + len(cname))
            sup = con = 0
            for _ in range(n_sims):
                d = _live_once(k, G, delta, comp, types, 0.10, rng)
                lo, hi = _ci(d)
                if statistics.pstdev(d) == 0:
                    sup += d[0] != 0
                    con += abs(d[0]) < eq
                    continue
                p = _signflip(d, rng, 199)
                sup += p < 0.05 and (lo > 0 or hi < 0)
                con += -eq < lo and hi < eq
            out[f"k={k} G={G} | {cname} | delta {delta:+.2f}"] = {"p_supported": sup / n_sims,
                                                                    "p_contradicted_within_0.20": con / n_sims}
    return out
