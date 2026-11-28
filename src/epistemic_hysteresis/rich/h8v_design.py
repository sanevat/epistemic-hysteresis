"""H8-V"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

import numpy as np

from . import h8f_oracle as O
from .h34_design import families as structures30
from .h8_design import (CELLS, LAST, MAX_PAD, REGIME, cell_item, depth_check, equivalent, foil_key, layout_code,
                        load_families, local_len, probe_key)
from .protocol import DOMAINS, TRUTH, VARS, WRONG, Item

SEED = 20261126
DEPTHS = (3, 5)
ARMS = ("S0", "PAER11", "PAER2", "REC", "LVL")
D5_ARMS_ALL_SURFACES = ("PAER2", "PAER11", "REC", "LVL")
NEW_VOCAB = {
    "t11": ("bay", ("MAROON", "OCHRE", "TEAL"), "TEAL", "MAROON"),
    "t12": ("gate", ("ALDER", "LARCH", "SPRUCE"), "ALDER", "SPRUCE"),
    "t13": ("tier", ("BASALT", "QUARTZ", "SLATE"), "QUARTZ", "SLATE"),
    "t14": ("zone", ("CAIRO", "DUBLIN", "QUITO"), "CAIRO", "QUITO"),
}
NEW_SURFACES = tuple(NEW_VOCAB)
PREFIX = {"contrast": "ctr", "control": "ctl"}
CONTROL_SURFACES = (("t11", "t12"), ("t13", "t14"), ("t11", "t13"), ("t12", "t14"), ("t11", "t14"), ("t12", "t13"))


def register_surfaces() -> None:
    """Add t11-t14 to the protocol vocabularies IN PLACE (idempotent; never overwrites)."""
    for t, (var, dom, truth, wrong) in NEW_VOCAB.items():
        for table, val in ((VARS, var), (DOMAINS, dom), (TRUTH, truth), (WRONG, wrong)):
            if t in table and table[t] != val:
                raise RuntimeError(f"surface {t} already registered differently")
            table[t] = val
    old = {w for t, d in DOMAINS.items() if t not in NEW_VOCAB for w in d}
    new = {w for _, d, _, _ in NEW_VOCAB.values() for w in d}
    assert not old & new, "a new vocabulary word is already used by an earlier surface"


def _pads(fam_or_st, source, para="t0"):
    lens = {d: local_len(fam_or_st, d, source, para) for d in DEPTHS}
    m = max(lens.values())
    return {d: m - lens[d] for d in DEPTHS}


def checks(st: dict, para: str = "t0", pads=None) -> Dict[str, dict]:
    """Formal checks per role and depth on one surface (frozen oracle + independent oracle)."""
    out = {}
    for source in ("A", "B"):
        pd = (pads or {}).get(source) or _pads(st, source, para)
        for d in DEPTHS:
            k = int(pd[d] if d in pd else pd[str(d)])
            la, lb = layout_code("a", k), layout_code("b", k)
            r = depth_check(st, d, source, para, la)
            r["ab_equivalent"] = all(equivalent(cell_item(st, d, c, source, para, la),
                                                cell_item(st, d, c, source, para, lb), d + 1) for c in CELLS)
            r["pad_inert"] = k <= MAX_PAD and all(
                equivalent(cell_item(st, d, c, source, para, la), cell_item(st, d, c, source, para, "a"), 6)
                for c in CELLS)
            M = O.Model(O.Spec(reports=st["reports"], chain=O.DEPTH_CHAIN[d]))
            ind = {}
            for c in CELLS:
                j = O.actual_world(M, st["background"], d, c)
                ind[c] = M.value(j, O.role_chain(probe_key(d, source), source))
                ind[c + "_foil"] = M.value(j, O.role_chain(foil_key(d, source), source))
            r["independent"] = ind
            r["pad"] = k
            out[f"{source}|d{d}"] = r
    return out


def classify(chk: Dict[str, dict]) -> str:
    formal = ("certified", "depth_exact", "ab_equivalent", "pad_inert")
    contrast = all(all(r[k] for k in formal + ("target_p_true", "target_m_unknown", "m_tie"))
                   and r["independent"] == {"p": O.TRUE, "m": O.UNKNOWN, "p_foil": O.TRUE, "m_foil": O.TRUE}
                   for r in chk.values())
    control = all(r["target_p_true"] and not r["target_m_unknown"] and r["ab_equivalent"] and r["pad_inert"]
                  and set(r["independent"].values()) == {O.TRUE} for r in chk.values())
    return "contrast" if contrast else "control" if control else "excluded"


def screen() -> Dict[str, List[dict]]:
    """The 15 structures not used by H8, classified on the neutral surface t0."""
    used = {f["structure"] for f in load_families()}
    out = {"contrast": [], "control": [], "excluded": []}
    for st in structures30():
        if st["family_id"] in used:
            continue
        chk = checks(st)
        out[classify(chk)].append({"structure": st["family_id"], "reports": st["reports"],
                                   "background": st["background"], "checks": chk})
    return out


def families(scr: Dict[str, List[dict]] = None) -> List[dict]:
    """H8-V families"""
    register_surfaces()
    scr = scr or screen()
    out = []
    for kind, surfs in (("contrast", None), ("control", CONTROL_SURFACES)):
        for k, st in enumerate(sorted(scr[kind], key=lambda r: r["structure"])):
            for para in (NEW_SURFACES if surfs is None else surfs[k]):
                tag = st["structure"].split("_", 1)[1]                 # e.g. value_d11e11cr1d31e30
                fam = {"family_id": f"H8V_{PREFIX[kind]}_{tag}_{para}", "structure": st["structure"], "kind": kind,
                       "reports": st["reports"], "background": st["background"], "paraphrase": para}
                fam["pad"] = {s: {str(d): v for d, v in _pads(fam, s, para).items()} for s in ("A", "B")}
                out.append(fam)
    return out


def item_for_cell(name: str, layout: str, source: str, para: str, fams: List[dict]) -> Item:
    fam_id, d, cell = name.split("__")
    fam = next(f for f in fams if f["family_id"] == fam_id)
    d = int(d[1:])
    if para != fam["paraphrase"]:
        raise KeyError(f"{name}: frozen on surface {fam['paraphrase']}, not {para}")
    if (int(layout[1:]) if layout[1:] else 0) != fam["pad"][source][str(d)]:
        raise KeyError(f"{name}: frozen pad for source {source} at depth {d} is {fam['pad'][source][str(d)]}")
    return cell_item(fam, d, cell, source, para, layout)


def _conv(fam, d, cell, source, method):
    pad = fam["pad"][source][str(d)]
    probes = [probe_key(d, source)] + ([foil_key(d, source)] if cell == "m" else [])
    return {"item": f"{fam['family_id']}__d{d}__{cell}", "layout": layout_code("a", pad), "source": source,
            "para": fam["paraphrase"], "replicate": 0, "arm": f"{method}|d{d}|{fam['kind']}",
            "probes": probes, "method": method}


def schedule(fams: List[dict], seed: int = SEED) -> List[dict]:
    rng = random.Random(seed)
    convs = []
    contrast = [f for f in fams if f["kind"] == "contrast"]
    by_struct: Dict[str, List[dict]] = {}
    for f in contrast:
        by_struct.setdefault(f["structure"], []).append(f)
    s0_fams = []
    for st in sorted(by_struct):
        s0_fams += rng.sample(sorted(by_struct[st], key=lambda f: f["paraphrase"]), 2)
    for f in contrast:
        for source in ("A", "B"):
            for cell in CELLS:
                for m in D5_ARMS_ALL_SURFACES:
                    convs.append(_conv(f, 5, cell, source, m))
                convs.append(_conv(f, 3, cell, source, "PAER2"))
                if f in s0_fams:
                    convs.append(_conv(f, 5, cell, source, "S0"))
    for f in (f for f in fams if f["kind"] == "control"):
        for source in ("A", "B"):
            for m in ARMS:
                convs.append(_conv(f, 5, "m", source, m))
    rng.shuffle(convs)
    return convs


def budget(convs: List[dict], cap_factor: float = 1.10, max_retries: int = 2) -> dict:
    by = {}
    for c in convs:
        by[c["arm"]] = by.get(c["arm"], 0) + len(c["probes"])
    calls = sum(by.values())
    main = sum(1 for c in convs for p in c["probes"] if len(p) == int(c["item"].split("__")[1][1:]))
    return {"conversations": len(convs), "invocations": calls, "main_probe_calls": main,
            "foil_probe_calls": calls - main, "by_arm": dict(sorted(by.items())),
            "authorized_max_attempts": int(math.ceil(calls * cap_factor)),
            "worst_case_attempts_without_cap": calls * max_retries}


SD_FAMILY, SD_DEPTH, SD_ARM = 0.5, 0.3, 0.3
SD_PROMPT = {"calibrated": 3.0, "high_instability": 1.5}
FLOOR = 0.033
ALPHA = 0.05 / 3
EQ = 0.20


def _logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def _signflip(x, rng, n=2000):
    x = np.asarray(x)
    obs = abs(x.mean())
    s = rng.choice((-1, 1), size=(n, len(x)))
    return (np.sum(np.abs((s * x).mean(1)) >= obs - 1e-12) + 1) / (n + 1)


def _boot(x, rng, n=1000):
    x = np.asarray(x)
    idx = rng.integers(0, len(x), size=(n, len(x)))
    m = x[idx].mean(1)
    return np.percentile(m, 2.5), np.percentile(m, 97.5)


def simulate(gain: Dict[str, float], n_struct: int = 9, n_prompts: int = 8, sd_prompt: float = 3.0,
             n_sim: int = 500, seed: int = 0) -> dict:
    """Decision probabilities for V1-V3 (PAER2 - X on J at d5, X in PAER11, LVL, REC)."""
    rng = np.random.default_rng(seed)
    arms = ("PAER2", "PAER11", "LVL", "REC")
    res = {k: {"pos": 0, "neg": 0, "equiv": 0} for k in arms[1:]}
    sig = lambda z: 1 / (1 + np.exp(-z))
    for _ in range(n_sim):
        u = rng.normal(0, SD_FAMILY, n_struct) + rng.normal(0, SD_DEPTH, n_struct)
        J = {}
        for a in arms:
            h = rng.normal(0, SD_ARM, n_struct)
            pm = min(0.99, FLOOR + gain.get(a, 0.0))
            acc = {}
            for c, b in (("p", 0.99), ("m", pm)):
                w = rng.normal(0, sd_prompt, (n_struct, n_prompts))
                pr = sig(_logit(b) + (u + h)[:, None] + w)
                acc[c] = rng.binomial(1, pr).mean(1)
            J[a] = acc["p"] - (1 - acc["m"])
        for k in arms[1:]:
            d = J["PAER2"] - J[k]
            p = _signflip(d, rng)
            lo, hi = _boot(d, rng)
            res[k]["pos"] += d.mean() > 0 and p < ALPHA and lo > 0
            res[k]["neg"] += d.mean() < 0 and p < ALPHA and hi < 0
            res[k]["equiv"] += -EQ < lo and hi < EQ
    return {k: {kk: round(v / n_sim, 3) for kk, v in r.items()} for k, r in res.items()}


SCENARIOS = {
    "null: no arm repairs": {},
    "PAER2 +0.3": {"PAER2": 0.3},
    "PAER2 +0.5": {"PAER2": 0.5},
    "PAER2 +0.7": {"PAER2": 0.7},
    "PAER2 full (+0.9)": {"PAER2": 0.9},
    "PAER2 and REC full (ledger unnecessary)": {"PAER2": 0.9, "REC": 0.9},
    "PAER2 full, LVL +0.5": {"PAER2": 0.9, "LVL": 0.5},
}


def power_grid(n_sim: int = 500) -> dict:
    return {f"{inst}|{name}": simulate(g, sd_prompt=sd, n_sim=n_sim, seed=k * 7 + len(inst))
            for inst, sd in SD_PROMPT.items() for k, (name, g) in enumerate(SCENARIOS.items())}
