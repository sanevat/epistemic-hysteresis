"""H3 simulation-based power analysis (no model data beyond the published anchors).

Generative model (per model, per family f; the family is the unit):
  * every call answers the oracle target with probability
        acc_fk = logistic(logit(anchor) + u_f + v_fk),  u ~ N(0, 0.5), v ~ N(0, 0.3),
    and otherwise one of the two other answers (a fixed 'preferred' error with
    probability 0.8 -- errors are mostly systematic, as observed in H4-H8 --
    else the remaining one). This produces realistic exact-repeat discordance
    (H8 S0 exact repeats: GPT-6 Astra 0.078, Claude Sonnet 5.5 0.05).
  * H3a effect delta: in the commutative partner order oc, each call is
    replaced with probability delta_f = delta * exp(w_f), w ~ N(0, 0.3), by an
    order-driven answer that differs from the call's o0 modal answer.
  * H3b tracking tau: at the contrast probe the call in the noncommutative
    partner order on answers ITS OWN target with probability tau_f (logit-normal
    around tau, sd 0.5) and otherwise the o0 target (order-blind), each further
    corrupted by the accuracy model above with anchor 0.95.
  * H3c gain g: PAER raises the logit of correctness so that the expected joint
    pair-correctness Q rises by about g.
Decisions exactly as ``h3_analysis`` with Holm approximated by alpha = 0.05/3.
Calls per family per model: ``calls_per_family``.
"""

from __future__ import annotations

import math
import random
import statistics
from typing import Dict, List

from .h1_analysis import _boot, _signflip

ANCHORS = {"claude": 0.75, "gpt_astra": 0.85}
ALPHA = 0.05 / 3
PROBES = 3          # asked probes per member (asked agent's chain at depths 1..3)
NAMINGS = 2         # both role/name assignments (source = A, source = B)


def _lg(p):
    return math.log(p / (1 - p))


def _sg(x):
    return 1 / (1 + math.exp(-x))


def calls_per_family(R: int) -> int:
    """S0: 3 members; S0 exact repeat: o0 and oc; PAER: 3 members -- each x namings x probes x R."""
    return (3 + 2 + 3) * NAMINGS * PROBES * R


def _answer(rng, correct_p, target, alts):
    if rng.random() < correct_p:
        return target
    return alts[0] if rng.random() < 0.8 else alts[1]


def _family(rng, anchor, R, delta, tau, gain):
    vals = ("T", "X", "Y")
    u = rng.gauss(0, 0.5)
    df = min(1.0, delta * math.exp(rng.gauss(0, 0.3)))
    tf = _sg(_lg(min(max(tau, 1e-3), 1 - 1e-3)) + rng.gauss(0, 0.5))
    out = {}
    for arm, shift in (("S0", 0.0), ("PAER", gain)):
        disc = rep = n = nr = 0
        qcm = qnc = ncm = nnc = 0
        tr = []
        for k in range(PROBES):
            acc = _sg(_lg(anchor) + u + rng.gauss(0, 0.3) + shift)
            t, alts = vals[0], (vals[1], vals[2])
            for _ in range(NAMINGS * R):
                a0 = _answer(rng, acc, t, alts)
                ac = _answer(rng, acc, t, alts)
                if arm == "S0" and rng.random() < df:
                    ac = alts[0] if a0 == t else t
                disc += a0 != ac
                n += 1
                qcm += (a0 == t) and (ac == t)
                ncm += 1
                if arm == "S0":
                    r0, rc = _answer(rng, acc, t, alts), _answer(rng, acc, t, alts)
                    rep += (a0 != r0) + (ac != rc)
                    nr += 2
        # noncommutative contrast probe: targets differ (t0 = 'T', tn = 'X')
        acc_n = _sg(_lg(0.95) + u + shift)
        tf_arm = _sg(_lg(tf) + (shift if arm == "PAER" else 0.0))
        p0t0 = p_on_t0 = p_on_tn = p0tn = 0
        for _ in range(NAMINGS * R):
            a0 = _answer(rng, acc_n, "T", ("X", "Y"))
            want = "X" if rng.random() < tf_arm else "T"
            an = _answer(rng, acc_n, want, tuple(v for v in vals if v != want))
            p0t0 += a0 == "T"
            p0tn += a0 == "X"
            p_on_t0 += an == "T"
            p_on_tn += an == "X"
            qnc += (a0 == "T") and (an == "X")
            nnc += 1
        m = NAMINGS * R
        out[arm] = {"U": disc / n - (rep / nr if nr else 0.0),
                    "T": 0.5 * (p0t0 - p_on_t0) / m + 0.5 * (p_on_tn - p0tn) / m,
                    "Q": 0.5 * qcm / ncm + 0.5 * qnc / nnc}
    return out


def _dec(d, kind):
    p = _signflip(d, n_perm=1000)
    lo, hi = _boot(d, n_boot=500)
    sig = p is not None and p < ALPHA
    if kind == "a":
        return "S" if sig and lo > 0 else "C" if -0.10 < lo and hi < 0.10 else "I"
    if kind == "b":
        return "S" if sig and hi < 0 else "C" if lo >= 0 else "I"
    return "S" if sig and lo > 0 else "C" if -0.20 < lo and hi < 0.20 else "I"


def simulate(model: str, F: int, R: int, delta: float = 0.0, tau: float = 0.95, gain: float = 0.0,
             n_sim: int = 200, seed: int = 0) -> Dict[str, Dict[str, float]]:
    rng = random.Random(seed)
    res = {"a": {"S": 0, "C": 0, "I": 0}, "b": {"S": 0, "C": 0, "I": 0}, "c": {"S": 0, "C": 0, "I": 0}}
    for _ in range(n_sim):
        fams = [_family(rng, ANCHORS[model], R, delta, tau, gain) for _ in range(F)]
        res["a"][_dec([f["S0"]["U"] for f in fams], "a")] += 1
        res["b"][_dec([f["S0"]["T"] - 0.80 for f in fams], "b")] += 1
        res["c"][_dec([f["PAER"]["Q"] - f["S0"]["Q"] for f in fams], "c")] += 1
    return {k: {o: round(v / n_sim, 3) for o, v in d.items()} for k, d in res.items()}


def grid(n_sim: int = 200, Fs=(12, 16, 20, 24), Rs=(1, 2)) -> dict:
    out = {"_README": __doc__, "anchors": ANCHORS, "n_sim": n_sim, "calls_per_family_by_R":
           {R: calls_per_family(R) for R in Rs}, "points": []}
    for model in ANCHORS:
        for F in Fs:
            for R in Rs:
                pt = {"model": model, "F": F, "R": R, "calls_per_model": F * calls_per_family(R)}
                for delta in (0.0, 0.2, 0.3):
                    pt[f"H3a_delta{delta}"] = simulate(model, F, R, delta=delta, n_sim=n_sim, seed=1)["a"]
                for tau in (0.65, 0.95):
                    pt[f"H3b_tau{tau}"] = simulate(model, F, R, tau=tau, n_sim=n_sim, seed=2)["b"]
                for gain in (0.0, 1.0):
                    r = simulate(model, F, R, gain=gain, n_sim=n_sim, seed=3)
                    pt[f"H3c_logitgain{gain}"] = r["c"]
                out["points"].append(pt)
    return out


def effect_scale(model: str, R: int = 2, n: int = 400, seed: int = 7) -> dict:
    """Expected U for each delta and expected Q gain for each logit gain (calibration of the grid)."""
    rng = random.Random(seed)
    out = {}
    for delta in (0.1, 0.2, 0.3):
        out[f"U_at_delta{delta}"] = round(statistics.fmean(_family(rng, ANCHORS[model], R, delta, 0.95, 0.0)["S0"]["U"]
                                                           for _ in range(n)), 3)
    for g in (0.5, 1.0, 1.5):
        fs = [_family(rng, ANCHORS[model], R, 0.0, 0.95, g) for _ in range(n)]
        out[f"Qgain_at_logit{g}"] = round(statistics.fmean(f["PAER"]["Q"] - f["S0"]["Q"] for f in fs), 3)
    for tau in (0.5, 0.65, 0.95):
        out[f"T_at_tau{tau}"] = round(statistics.fmean(_family(rng, ANCHORS[model], R, 0.0, tau, 0.0)["S0"]["T"]
                                                       for _ in range(n)), 3)
    return out
