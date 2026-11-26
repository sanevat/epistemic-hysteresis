"""H3-R: pilot-calibrated (plasmode) power for reduced confirmatory executions of H3.

PLANNING ONLY. The feasibility observations (results/h3f_tidy_rows.json) are used
here to calibrate nuisance structure -- per-family, per-(member, depth) answer
distributions, between-family heterogeneity, exact-repeat noise -- and never as
confirmatory data. Every confirmatory H3-R estimate comes from NEW calls.

Generative model (per model; one simulated data set = one execution):
  * families: F families drawn with replacement from the 12 pilot families
    (the 12 unseen frozen families are assumed exchangeable with them);
  * a call to (family, arm, member, depth) draws an answer from the smoothed
    pilot distribution of that cell: (counts + ALPHA * base) / (n + ALPHA), where
    counts pool both name assignments and S0 + S0rep (identical prompts), and
    base puts the model's pooled accuracy at that (member, depth) on the oracle
    target and spreads the rest uniformly over the other answers of the domain
    (three values + UNKNOWN);
  * H3a scenario delta: under the null (delta = 0) o0 and oc share one cell
    (pooled o0 + oc counts: identical targets, E2); with delta > 0 each simulated
    (family, depth) cell is order-sensitive with probability delta: its oc
    prompt systematically prefers the runner-up answer (the top two answers of
    the cell exchanged, for S0, S0rep and PAER alike -- the effect belongs to the
    prompt), so the effect is clustered and stable under exact repetition, as
    the pilot's order discordance was (it sat in a few families). Scenario 'pilot' keeps o0 and oc as separate cells
    (the observed pilot order difference, inflated by its own sampling noise);
  * H3b scenario T: the contrast cells (o0/oc and on at d*) are mixed toward the
    oracle (T above the pilot value) or the on cell toward the o0 cell
    (order-blind; T below it) with one weight that sets the expected family-mean T;
  * H3c scenario g: PAER = S0 with the logit of the target probability of every
    cell shifted by g (other answers rescaled).
Analysis: the FROZEN estimands (``h3_analysis.family_stats``), the frozen
decision rules (``h3_analysis._decide_a/_b/_c``) and Holm over the three tests;
only the Monte Carlo resolution of the bootstrap / sign-flip is reduced (numpy).
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Sequence

import numpy as np

from . import h3_analysis as A
from .h34_analysis import holm
from .h3_protocol import DOMAINS

UNK = "UNKNOWN"
ALPHA = 1.0
NAMES = "AB"
ALL_ARMS = (("S0", ("o0", "oc", "on")), ("S0rep", ("o0", "oc")), ("PAER", ("o0", "oc", "on")))

# Candidate executions. FULL is the frozen design (unchanged; listed for comparison).
DESIGNS = {
    "FULL":   {"F": 24, "R": 2, "on_probes": "all",      "families": "all"},
    "R2C":    {"F": 24, "R": 2, "on_probes": "contrast", "families": "all"},
    "R1":     {"F": 24, "R": 1, "on_probes": "all",      "families": "all"},
    "R1C":    {"F": 24, "R": 1, "on_probes": "contrast", "families": "all"},
    "U12R2":  {"F": 12, "R": 2, "on_probes": "all",      "families": "unseen"},
}


def calls_per_family(R: int, on_probes: str = "all", arms=ALL_ARMS, depths: int = 3) -> int:
    n = 0
    for _, members in arms:
        for m in members:
            n += depths if (m != "on" or on_probes == "all") else 1
    return n * len(NAMES) * R


def calls(design: dict) -> int:
    return design["F"] * calls_per_family(design["R"], design["on_probes"])


# --------------------------------------------------------------------------- #
# Pilot calibration
# --------------------------------------------------------------------------- #
def _lg(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def _sg(x):
    return 1 / (1 + math.exp(-x))


def calibrate(rows: Sequence[dict], views: Sequence[dict], alpha: float = ALPHA) -> List[dict]:
    """One calibrated family per pilot family with data: domain, targets, smoothed cells."""
    by = {v["family_id"]: v for v in views}
    cnt = defaultdict(Counter)
    glob_ok, glob_n = Counter(), Counter()
    for r in rows:
        if r["arm"] not in ("S0", "S0rep"):
            continue
        cnt[(r["family"], r["member"], r["depth"])][r["answer"]] += 1
        glob_ok[(r["member"], r["depth"])] += r["correct"]
        glob_n[(r["member"], r["depth"])] += 1
    out = []
    for fid in sorted({k[0] for k in cnt}):
        v = by[fid]
        dom = list(DOMAINS[fid.rsplit("_", 1)[1]]) + [UNK]

        def smooth(counter, member, depth):
            tgt = v["targets_by_depth"][member][str(depth)]
            acc = glob_ok[(member, depth)] / glob_n[(member, depth)] if glob_n[(member, depth)] else 0.8
            base = np.array([acc if a == tgt else (1 - acc) / (len(dom) - 1) for a in dom])
            c = np.array([counter.get(a, 0) for a in dom], float)
            return (c + alpha * base) / (c.sum() + alpha)

        cells_sep, cells_pool = {}, {}
        for d in v["asked_depths"]:
            for m in A.MEMBERS:
                cells_sep[(m, d)] = smooth(cnt[(fid, m, d)], m, d)
            pooled = cnt[(fid, "o0", d)] + cnt[(fid, "oc", d)]
            cells_pool[("o0", d)] = cells_pool[("oc", d)] = smooth(pooled, "o0", d)
            cells_pool[("on", d)] = cells_sep[("on", d)]
        out.append({"view": v, "domain": dom, "sep": cells_sep, "pool": cells_pool})
    return out


def _target_ix(fam, member, depth):
    return fam["domain"].index(fam["view"]["targets_by_depth"][member][str(depth)])


def expected_T(fam, cells) -> float:
    v, dom = fam["view"], fam["domain"]
    d = v["contrast_depth"]
    t0, tn = _target_ix(fam, "o0", d), _target_ix(fam, "on", d)
    p0, pn = cells[("o0", d)], cells[("on", d)]
    return 0.5 * (p0[t0] - pn[t0]) + 0.5 * (pn[tn] - p0[tn])


def _mix_T(fam, cells, w):
    """w >= 0: contrast cells toward the oracle; w < 0: on cell toward o0 (order-blind)."""
    v = fam["view"]
    d = v["contrast_depth"]
    c = dict(cells)
    if w >= 0:
        for m in ("o0", "oc", "on"):
            e = np.zeros(len(fam["domain"]))
            e[_target_ix(fam, m, d)] = 1.0
            c[(m, d)] = (1 - w) * cells[(m, d)] + w * e
    else:
        c[("on", d)] = (1 + w) * cells[("on", d)] + (-w) * cells[("o0", d)]
    return c


def cells_for(fam, scenario: dict, w_T: float, rng=None) -> Dict[str, Dict]:
    """Answer distributions per arm: {'S0': {(member, depth): p}, 'PAER': ...}."""
    base = fam["sep"] if scenario.get("pilot_order") else fam["pool"]
    base = _mix_T(fam, base, w_T) if w_T else dict(base)
    delta = scenario.get("delta", 0.0)
    if delta:
        for d in fam["view"]["asked_depths"]:
            p = base[("oc", d)]
            if rng is not None and rng.random() < delta:
                # this (family, depth) cell is order-sensitive: the oc prompt systematically
                # prefers the o0 runner-up (top two answers of the cell exchanged)
                order = np.argsort(-p, kind="stable")
                q = p.copy()
                q[order[0]], q[order[1]] = p[order[1]], p[order[0]]
                base[("oc", d)] = q
    g = scenario.get("g", 0.0)
    paer = {}
    for (m, d), p in base.items():
        t = _target_ix(fam, m, d)
        pt = _sg(_lg(p[t]) + g)
        rest = 1 - p[t]
        q = p * ((1 - pt) / rest) if rest > 1e-12 else np.full(len(p), (1 - pt) / (len(p) - 1))
        q[t] = pt
        paer[(m, d)] = q / q.sum()
    return {"S0": base, "S0rep": base, "PAER": paer}


def solve_w(fams, scenario, T_target: Optional[float]) -> float:
    if T_target is None:
        return 0.0
    base = "sep" if scenario.get("pilot_order") else "pool"
    f = lambda w: float(np.mean([expected_T(x, _mix_T(x, x[base], w)) for x in fams]))
    lo, hi = (0.0, 1.0) if T_target >= f(0.0) else (-1.0, 0.0)
    for _ in range(60):
        mid = (lo + hi) / 2
        if f(mid) < T_target:              # expected T increases with w on both branches
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# --------------------------------------------------------------------------- #
# One simulated execution, analysed with the frozen estimands
# --------------------------------------------------------------------------- #
def _np_summary(d, rng, n_boot, n_perm):
    x = np.array([v for v in d if v is not None], float)
    n = len(x)
    if n < 2:
        return {"n_items": n, "mean": None, "ci95_item_bootstrap": [None, None], "p_signflip_two_sided": None}
    m = np.sort(x[rng.integers(0, n, (n_boot, n))].mean(1))
    obs = abs(x.mean())
    if n <= 16:
        signs = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
        p = float(np.mean(np.abs((signs * x).mean(1)) >= obs - 1e-12))
    else:
        signs = rng.choice((-1.0, 1.0), (n_perm, n))
        p = float((np.sum(np.abs((signs * x).mean(1)) >= obs - 1e-12) + 1) / (n_perm + 1))
    return {"n_items": n, "mean": float(x.mean()),
            "ci95_item_bootstrap": [float(m[int(0.025 * n_boot)]), float(m[int(0.975 * n_boot) - 1])],
            "p_signflip_two_sided": p}


def _family_rows(fam, uid, cells, design, rng):
    v = fam["view"]
    rows = []
    for src in NAMES:
        for arm, members in ALL_ARMS:
            for m in members:
                depths = v["asked_depths"] if (m != "on" or design["on_probes"] == "all") else [v["contrast_depth"]]
                for r in range(design["R"]):
                    for d in depths:
                        p = cells[arm][(m, d)]
                        a = fam["domain"][int(rng.choice(len(p), p=p))]
                        tgt = v["targets_by_depth"][m][str(d)]
                        rows.append({"family": uid, "member": m, "arm": arm, "rep": r, "repeat": arm == "S0rep",
                                     "source": src, "depth": d, "contrast": d == v["contrast_depth"],
                                     "valid": True, "answer": a, "target": tgt, "latest": None,
                                     "correct": int(a == tgt)})
    return rows


def simulate_once(fams, design, scenario, w_T, rng, n_boot=1000, n_perm=1000):
    U, T, G, Q0 = [], [], [], []
    for j, i in enumerate(rng.integers(0, len(fams), design["F"])):
        fam = fams[int(i)]
        uid = f"{fam['view']['family_id']}#{j}"
        view = {**fam["view"], "family_id": uid}
        ix = A._index(_family_rows(fam, uid, cells_for(fam, scenario, w_T, rng), design, rng))
        s0, pa = A.family_stats(ix, view, "S0"), A.family_stats(ix, view, "PAER")
        U.append(s0["U"])
        T.append(None if s0["T"] is None else s0["T"] - A.TRACK)
        G.append(None if pa["Q"] is None or s0["Q"] is None else pa["Q"] - s0["Q"])
        Q0.append(s0["Q"])
    sa, sb, sc = (_np_summary(x, rng, n_boot, n_perm) for x in (U, T, G))
    p = holm({"H3a": sa["p_signflip_two_sided"], "H3b": sb["p_signflip_two_sided"],
              "H3c": sc["p_signflip_two_sided"]})
    q0 = A._m(Q0)
    return {"H3a": A._decide_a(sa, p["H3a"]), "H3b": A._decide_b(sb, p["H3b"]),
            "H3c": A._decide_c(sc, p["H3c"], q0), "U": sa["mean"], "T": None if sb["mean"] is None
            else sb["mean"] + A.TRACK, "G": sc["mean"], "Q_S0": q0}


def _cat(dec: str) -> str:
    return dec.split(" ")[0]


def simulate(fams, design, scenario, n_sim=400, seed=0) -> dict:
    rng = np.random.default_rng(seed)
    w = solve_w(fams, scenario, scenario.get("T"))
    res = defaultdict(Counter)
    means = defaultdict(list)
    for _ in range(n_sim):
        o = simulate_once(fams, design, scenario, w, rng)
        for k in ("H3a", "H3b", "H3c"):
            res[k][_cat(o[k])] += 1
        for k in ("U", "T", "G", "Q_S0"):
            if o[k] is not None:
                means[k].append(o[k])
    out = {k: {c: round(n / n_sim, 3) for c, n in sorted(v.items())} for k, v in res.items()}
    out["expected"] = {k: round(float(np.mean(v)), 3) for k, v in means.items()}
    out["w_T"] = round(w, 3)
    return out


def scenarios(model: str) -> Dict[str, dict]:
    """Joint scenarios (H3a delta, H3b T target, H3c logit gain g); T None = pilot-calibrated."""
    return {
        "null_order__pilotT__g0": {"delta": 0.0, "T": None, "g": 0.0},
        "pilot_order__pilotT__g0": {"pilot_order": True, "T": None, "g": 0.0},
        "delta0.05": {"delta": 0.05, "T": None, "g": 0.0},
        "delta0.10": {"delta": 0.10, "T": None, "g": 0.0},
        "delta0.15": {"delta": 0.15, "T": None, "g": 0.0},
        "T0.50": {"delta": 0.0, "T": 0.50, "g": 0.0},
        "T0.65": {"delta": 0.0, "T": 0.65, "g": 0.0},
        "T0.875": {"delta": 0.0, "T": 0.875, "g": 0.0},
        "T0.95": {"delta": 0.0, "T": 0.95, "g": 0.0},
        "g0.5": {"delta": 0.0, "T": None, "g": 0.5},
        "g1.0": {"delta": 0.0, "T": None, "g": 1.0},
        "g-1.0": {"delta": 0.0, "T": None, "g": -1.0},
    }


def _job(args):
    model, rows, views, sname, sc, k, dname, d, n_sim, seed = args
    fams = calibrate(rows, views)
    r = simulate(fams, d, sc, n_sim=n_sim, seed=seed + 1000 * k + hash_s(sname) + (0 if model == "claude" else 7))
    return {"model": model, "design": dname, "scenario": sname, **r}


def grid(pilot_rows: Dict[str, Sequence[dict]], views, designs=DESIGNS, n_sim=400, seed=0, processes=1) -> dict:
    """Deterministic: every (model, scenario, design) point has its own seed."""
    out = {"_README": __doc__, "alpha": ALPHA, "n_sim": n_sim, "seed": seed, "designs": {}, "points": []}
    for name, d in designs.items():
        out["designs"][name] = {**d, "calls_per_model": calls(d),
                                "calls_per_family": calls_per_family(d["R"], d["on_probes"])}
    jobs = [(model, rows, views, sname, sc, k, dname, d, n_sim, seed)
            for model, rows in pilot_rows.items() for sname, sc in scenarios(model).items()
            for k, (dname, d) in enumerate(designs.items())]
    if processes > 1:
        from multiprocessing import Pool
        with Pool(processes) as pool:
            out["points"] = pool.map(_job, jobs)
    else:
        out["points"] = [_job(j) for j in jobs]
    return out


def hash_s(s: str) -> int:
    return sum((i + 1) * ord(c) for i, c in enumerate(s)) % 997
