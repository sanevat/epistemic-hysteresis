"""H8-R (reduced Claude H8) simulation-based power analysis. No model call.

Generative model, per family f, depth d, arm a, cell c in {p, m}, role k and
replicate r (a replicate is an exact repeat of the SAME frozen prompt):

    logit P = logit(base[a, c] + effect) + u_f + v_{f,d} + h_{f,a} + w_{f,d,a,c,k}
    u_f ~ N(0, 0.5)        family heterogeneity           (as in h8_power)
    v_{f,d} ~ N(0, 0.3)    family x depth                  (as in h8_power)
    h_{f,a} ~ N(0, 0.3)    family x method (effect heterogeneity)
    w ~ N(0, SD_PROMPT)    prompt-level heterogeneity, SHARED by the replicates of a prompt
    answer ~ Bernoulli(P)  independently per call         -> model instability

So repeated questions are not independent (they share u, v, h and w), and
replicates of one prompt disagree only through the Bernoulli draw.

**Instability calibration** (data from completed, committed runs, not H8 Claude):
- Claude Sonnet 5.5, H6 Part I: identical prompts asked 2–4 times disagree in
  8.9% of pairs. The observed-scale replicate ICC within (method, target)
  strata is 1 − disagreement / (2 p̄ (1 − p̄)), pair-weighted:
  - 0.478 overall;
  - 0.20 for the E stratum, the lowest.
- GPT-6 Astra, H8 S0: ICC 0.347.
- SD_PROMPT is chosen by grid search so that the simulated ICC matches 0.478
  ("calibrated").
- A "high instability" sensitivity matches ICC 0.20, which means more
  call-to-call randomness.

**Claude anchors** (H6 Part I Claude, depth 3, committed eab6512; acc_p 0.99 in every arm):

| method | acc_m | source |
|---|---|---|
| S0 | 0.10 | H6 Part I, standard prompting |
| PAER | 0.99 | — |
| E | 0.49 | PAER − E on J = +0.505 |
| A1 | 0.895 | PAER − A1 on J = +0.095 |

Tests mirror ``h8r_analysis``:
- two-sided family sign-flip, using 2,000 Monte Carlo sign vectors;
- 95% percentile family bootstrap, using 1,000 resamples.

Holm over the four reduced primary tests is approximated conservatively by
alpha = 0.05/4. The 95% CI half-width is reported as the median simulated
(hi − lo) / 2.
"""

from __future__ import annotations

import math
import zlib
from typing import Dict, Sequence

import numpy as np

from .h8_power import _decide, _logit, _test

SD_FAMILY, SD_DEPTH, SD_ARM = 0.5, 0.3, 0.3
ALPHA = 0.05 / 4
ANCHOR = {"S0": {"p": 0.99, "m": 0.10}, "PAER11": {"p": 0.99, "m": 0.99},
          "E": {"p": 0.99, "m": 0.49}, "A1": {"p": 0.99, "m": 0.895}}
ICC_TARGET = {"claude_h6_part1": 0.478, "claude_h6_lowest_stratum_E": 0.20, "gpt_h8_s0": 0.347}
F = 15


def _sig(x):
    return 1 / (1 + np.exp(-x))


def icc(sd_prompt: float, n_fam: int = 4000, reps: int = 4, seed: int = 1) -> float:
    """Observed-scale replicate ICC within (method, cell) strata, as measured on the data:
    1 - pair disagreement / (2 pbar (1 - pbar)), pair-weighted over strata with 2 pbar (1 - pbar) > 0.02."""
    rng = np.random.default_rng(seed)
    num = den = 0.0
    for a in ANCHOR:
        for c in ("p", "m"):
            base = ANCHOR[a][c]
            lp = (_logit(base) + rng.normal(0, SD_FAMILY, n_fam) + rng.normal(0, SD_DEPTH, n_fam)
                  + rng.normal(0, SD_ARM, n_fam) + rng.normal(0, sd_prompt, n_fam))
            x = rng.random((n_fam, reps)) < _sig(lp)[:, None]
            k = x.sum(axis=1)
            dis = float(np.mean(2 * k * (reps - k) / (reps * (reps - 1))))
            pbar = float(x.mean())
            exp = 2 * pbar * (1 - pbar)
            if exp > 0.02:
                num += 1 - dis / exp
                den += 1
    return num / den


def calibrate(target: float = ICC_TARGET["claude_h6_part1"]):
    grid = np.round(np.arange(0.0, 4.01, 0.25), 2)
    vals = {float(s): icc(float(s)) for s in grid}
    return min(vals, key=lambda s: abs(vals[s] - target)), vals


def _arm_scores(rng, base_p, base_m, u, v, h, sd_prompt, R):
    """Family-level (acc_p, acc_m, attrib_p, attrib_m) for one arm at one depth: 2 roles x R replicates."""
    out = {}
    for c, base in (("p", base_p), ("m", base_m)):
        w = rng.normal(0, sd_prompt, (len(u), 2))                       # prompt = family x role (x arm, depth, cell)
        pr = _sig(_logit(base) + u[:, None] + v[:, None] + h[:, None] + w)
        x = rng.random((len(u), 2, R)) < pr[:, :, None]
        out[c] = x.reshape(len(u), -1).mean(axis=1)
    return out["p"], out["m"]


def simulate(design: Dict[str, int], effect: Dict[str, float], sd_prompt: float, n_sim: int = 400,
             seed: int = 0, hyst_R: int = 0) -> dict:
    """design: replicates per arm at d3 and d5 (S0, PAER11, E, A1).
    effect: depth  (S0 BA change d5 vs d3, split over acc_p and acc_m),
            paer   (PAER11 - S0 J at d5: S0 acc_m set to PAER acc_m - paer, else the anchor),
            vs_E / vs_A1 (PAER11 - E / A1 J at d5: baseline acc_m = PAER acc_m - effect),
            hyst   (S0|b - S0|a BA at d5; only if hyst_R > 0).
    """
    rng = np.random.default_rng(seed)
    keys = ("paer", "depth", "vs_E", "vs_A1", "paer_pooled", "vs_E_pooled", "vs_A1_pooled")         + (("hyst",) if hyst_R else ())
    dec = {k: [] for k in keys}
    half = {k: [] for k in keys}
    pa = ANCHOR["PAER11"]["m"]
    for _ in range(n_sim):
        u = rng.normal(0, SD_FAMILY, F)
        v = {d: rng.normal(0, SD_DEPTH, F) for d in (3, 5)}
        h = {a: rng.normal(0, SD_ARM, F) for a in ("S0", "PAER11", "E", "A1", "S0b")}
        J, BA = {}, {}
        for d in (3, 5):
            dp = effect.get("depth", 0.0) if d == 5 else 0.0
            for a, R in design.items():
                bp, bm = ANCHOR[a]["p"], ANCHOR[a]["m"]
                if a == "S0":
                    bp, bm = bp + dp / 1, bm + dp / 1
                    if "paer" in effect:
                        bm = pa - effect["paer"]
                if a == "E" and "vs_E" in effect:
                    bm = pa - effect["vs_E"]
                if a == "A1" and "vs_A1" in effect:
                    bm = pa - effect["vs_A1"]
                bp, bm = min(max(bp, 0.001), 0.999), min(max(bm, 0.001), 0.999)
                xp, xm = _arm_scores(rng, bp, bm, u, v[d], h[a], sd_prompt, R)
                BA[(a, d)], J[(a, d)] = (xp + xm) / 2, xp - (1 - xm)
            if hyst_R and d == 5:
                bp = min(max(ANCHOR["S0"]["p"] + dp + effect.get("hyst", 0), 0.001), 0.999)
                bm = min(max(ANCHOR["S0"]["m"] + dp + effect.get("hyst", 0), 0.001), 0.999)
                xp, xm = _arm_scores(rng, bp, bm, u, v[d], h["S0b"], sd_prompt, hyst_R)
                BA[("S0b", d)] = (xp + xm) / 2
        tests = {"paer": (J[("PAER11", 5)] - J[("S0", 5)], 0.20),
                 "depth": (BA[("S0", 5)] - BA[("S0", 3)], 0.10),
                 "vs_E": (J[("PAER11", 5)] - J[("E", 5)], 0.20),
                 "vs_A1": (J[("PAER11", 5)] - J[("A1", 5)], 0.20)}
        pool = lambda a, b: (J[(a, 3)] + J[(a, 5)]) / 2 - (J[(b, 3)] + J[(b, 5)]) / 2
        tests.update({"paer_pooled": (pool("PAER11", "S0"), 0.20), "vs_E_pooled": (pool("PAER11", "E"), 0.20),
                      "vs_A1_pooled": (pool("PAER11", "A1"), 0.20)})
        if hyst_R:
            tests["hyst"] = (BA[("S0b", 5)] - BA[("S0", 5)], 0.10)
        for k, (dl, eq) in tests.items():
            p, lo, hi = _test(dl, rng)
            dec[k].append(_decide(p, lo, hi, eq, alpha=ALPHA))
            half[k].append((hi - lo) / 2)
    res = {}
    for k in keys:
        res[k] = {lab: round(dec[k].count(lab) / n_sim, 3) for lab in ("pos", "neg", "null", "inconclusive")}
        res[k]["ci_halfwidth_median"] = round(float(np.median(half[k])), 3)
    return res


DESIGNS = {
    "R1_all": {"S0": 1, "PAER11": 1, "E": 1, "A1": 1},                 # 720 calls (+120 hysteresis)
    "R2_S0_PAER__R1_E_A1": {"S0": 2, "PAER11": 2, "E": 1, "A1": 1},    # 1,080 (+120) <- chosen
    "R2_S0_A1__R1_PAER_E": {"S0": 2, "PAER11": 1, "E": 1, "A1": 2},    # 1,080 (+120)
    "R2_all": {"S0": 2, "PAER11": 2, "E": 2, "A1": 2},                 # 1,440 (+120)
    "R3_S0_PAER__R2_E_A1": {"S0": 3, "PAER11": 3, "E": 2, "A1": 2},    # 1,800: the full H8 arms at d3/d5
}
SCENARIOS = {
    "null": {},
    "anchor (H6 Claude)": {"_anchor": 1},
    "paer+0.10": {"paer": 0.10}, "paer+0.20": {"paer": 0.20}, "paer+0.30": {"paer": 0.30},
    "depth-0.10": {"depth": -0.10}, "depth-0.15": {"depth": -0.15}, "depth-0.20": {"depth": -0.20},
    "vsE+0.10": {"vs_E": 0.10}, "vsE+0.20": {"vs_E": 0.20}, "vsE+0.30": {"vs_E": 0.30},
    "vsA1+0.10": {"vs_A1": 0.10}, "vsA1+0.20": {"vs_A1": 0.20}, "vsA1+0.30": {"vs_A1": 0.30},
    "hyst-0.10": {"hyst": -0.10}, "hyst-0.15": {"hyst": -0.15}, "hyst-0.20": {"hyst": -0.20},
}


def _null_effect():
    """Every arm at the same rate (S0 = E = A1 = PAER11 at acc_m 0.99): zero for every contrast."""
    return {"paer": 0.0, "vs_E": 0.0, "vs_A1": 0.0}


def grid(n_sim: int = 400, hyst_R: int = 1) -> dict:
    sd_cal, curve = calibrate()
    sd_hi, _ = calibrate(ICC_TARGET["claude_h6_lowest_stratum_E"])
    out = {}
    for inst, sd in (("calibrated", sd_cal), ("high_instability", sd_hi)):
        for dn, des in DESIGNS.items():
            for sn, eff in SCENARIOS.items():
                if sn == "null":
                    e = _null_effect()
                elif sn.startswith("anchor"):
                    e = {}
                elif sn.startswith("depth") or sn.startswith("hyst"):
                    e = dict(eff)
                else:
                    e = {**_null_effect(), **eff}
                key = f"{inst}|{dn}|{sn}"
                out[key] = simulate(des, e, sd, n_sim=n_sim, seed=zlib.crc32(key.encode()), hyst_R=hyst_R)
    return {"model": "see module docstring", "anchors": ANCHOR, "sd_family": SD_FAMILY, "sd_depth": SD_DEPTH,
            "sd_arm": SD_ARM, "sd_prompt_calibrated": sd_cal, "sd_prompt_high_instability": sd_hi,
            "icc_targets": ICC_TARGET,
            "icc_curve": {str(k): round(v, 4) for k, v in curve.items()},
            "alpha_holm_first": ALPHA, "families": F, "n_sim": n_sim, "hyst_R": hyst_R,
            "designs": DESIGNS, "results": out}
