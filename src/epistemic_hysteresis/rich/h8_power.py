"""H8 simulation-based power analysis (no model calls, no model data beyond the
pre-specified H6 Part I anchors stated below).

Generative model (per model, per family f, depth d, cell c in {p, m}, arm a):
    logit P(correct) = logit(base[c, d, a]) + u_f + v_{f,d}
    u_f ~ N(0, 0.5),  v_{f,d} ~ N(0, 0.3)         (family and family x depth heterogeneity)
    correct answers ~ Binomial(2 roles x R, P)
'Correct' is TRUE in p and UNKNOWN in m (other answers count as wrong), so
    BA = (acc_p + acc_m) / 2,   J = attrib_p - attrib_m = acc_p - (1 - acc_m).

Anchors (H6 Part I, standard prompting, depth 3, licM): Claude acc_p 1.00, acc_m
0.10 (over-attribution 0.90); GPT-6 Astra acc_p 1.00, acc_m 0.65 (0.35). PAER at
depth 3: acc_m about 1.0 for both.

Decisions mirror the analysis (``h8_analysis``): two-sided family sign-flip p
(Monte Carlo, 2,000 sign vectors) and a 95% percentile family bootstrap (1,000)
-- fewer draws than the analysis, for speed; Holm over the three primary tests
is applied as alpha = 0.05/3 for the smallest p (conservative).
"""

from __future__ import annotations

import math
import zlib
from typing import Dict, Sequence

import numpy as np

ANCHOR = {"claude": {"acc_p": 0.99, "acc_m": 0.10}, "gpt": {"acc_p": 0.99, "acc_m": 0.65}}
SD_FAMILY, SD_DEPTH = 0.5, 0.3
ALPHA_HOLM_FIRST = 0.05 / 3


def _logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def _draw(rng, base_logit, u, v, n):
    pr = 1 / (1 + np.exp(-(base_logit + u + v)))
    return rng.binomial(n, pr) / n


def _test(d: np.ndarray, rng, n_sign: int = 2000, n_boot: int = 1000):
    F = len(d)
    signs = rng.choice((-1.0, 1.0), size=(n_sign, F))
    obs = abs(d.mean())
    p = (np.sum(np.abs((signs * d).mean(axis=1)) >= obs - 1e-12) + 1) / (n_sign + 1)
    idx = rng.integers(0, F, size=(n_boot, F))
    bm = d[idx].mean(axis=1)
    return p, float(np.quantile(bm, 0.025)), float(np.quantile(bm, 0.975))


def _decide(p, lo, hi, eq, alpha=ALPHA_HOLM_FIRST):
    if p < alpha and lo > 0:
        return "pos"
    if p < alpha and hi < 0:
        return "neg"
    if -eq < lo and hi < eq:
        return "null"
    return "inconclusive"


def simulate(model: str, F: int, R: int, effect: Dict[str, float], n_sim: int = 400, seed: int = 0) -> dict:
    """effect: depth (BA change d5 vs d3, S0), hyst (BA change b - a at d4-5, S0),
    paer (J gain PAER11 - S0 at d4-5). Depth/hysteresis effects are split equally
    over acc_p and acc_m; the PAER gain is put on acc_m (over-attribution), capped at 1."""
    rng = np.random.default_rng(seed)
    a = ANCHOR[model]
    n = 2 * R
    out = {"depth": [], "hyst": [], "paer": []}
    for _ in range(n_sim):
        u = rng.normal(0, SD_FAMILY, F)
        vd = {d: rng.normal(0, SD_DEPTH, F) for d in (3, 4, 5)}
        ba, J = {}, {}
        for d in (3, 4, 5):
            frac = (d - 3) / 2
            dp = effect.get("depth", 0) * frac
            for arm in ("S0a", "S0b", "PAER"):
                acc_p, acc_m = a["acc_p"] + dp, a["acc_m"] + dp
                if arm == "S0b" and d >= 4:
                    acc_p += effect.get("hyst", 0)
                    acc_m += effect.get("hyst", 0)
                if arm == "PAER" and d >= 4:
                    acc_m = min(acc_m + effect.get("paer", 0), 0.999)
                xp = _draw(rng, _logit(acc_p), u, vd[d], n)
                xm = _draw(rng, _logit(acc_m), u, vd[d], n)
                ba[(arm, d)] = (xp + xm) / 2
                J[(arm, d)] = xp - (1 - xm)
        tests = {"depth": ba[("S0a", 5)] - ba[("S0a", 3)],
                 "hyst": (ba[("S0b", 4)] + ba[("S0b", 5)]) / 2 - (ba[("S0a", 4)] + ba[("S0a", 5)]) / 2,
                 "paer": (J[("PAER", 4)] + J[("PAER", 5)]) / 2 - (J[("S0a", 4)] + J[("S0a", 5)]) / 2}
        eqs = {"depth": 0.10, "hyst": 0.10, "paer": 0.20}
        for k, dlt in tests.items():
            out[k].append(_decide(*_test(dlt, rng), eqs[k]))
    res = {}
    for k, v in out.items():
        res[k] = {lab: round(v.count(lab) / len(v), 3) for lab in ("pos", "neg", "null", "inconclusive")}
    return res


def grid(Fs: Sequence[int] = (8, 12, 15), Rs: Sequence[int] = (1, 2, 3), n_sim: int = 400) -> dict:
    scen = {"null": {}, "depth-0.10": {"depth": -0.10}, "depth-0.15": {"depth": -0.15},
            "depth-0.20": {"depth": -0.20}, "hyst-0.10": {"hyst": -0.10}, "hyst-0.15": {"hyst": -0.15},
            "hyst-0.20": {"hyst": -0.20}, "paer+0.10": {"paer": 0.10}, "paer+0.20": {"paer": 0.20},
            "paer+0.30": {"paer": 0.30}}
    out = {}
    for m in ANCHOR:
        for F in Fs:
            for R in Rs:
                for name, eff in scen.items():
                    out[f"{m}|F{F}|R{R}|{name}"] = simulate(m, F, R, eff, n_sim=n_sim,
                                                            seed=zlib.crc32(f"{m}|{F}|{R}|{name}".encode()))
    return {"model": "see module docstring", "anchors": ANCHOR, "sd_family": SD_FAMILY, "sd_depth": SD_DEPTH,
            "n_sim": n_sim, "results": out}
