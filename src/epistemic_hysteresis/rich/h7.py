"""H7 -- memory and epistemic hysteresis in live two-agent sessions."""

from __future__ import annotations

import itertools
import random
import statistics
from collections import defaultdict
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from . import live as L
from .h6_design import LIVE_CELLS, SEED
from .runner import item_wrong

H7_SEED = SEED + 700
ARMS = ("S", "M")
REPLICATES = 2
CELL_WEIGHT = {"Mp": 0.5, "Mm": 0.25, "Me": 0.25}
MARGIN = 0.20                                             # equivalence margin, as H6
N_BOOT = 20000
METHODS = L.LIVE_METHODS                                  # S0, PAER


def test_families(fams: Sequence[dict], live_design: dict) -> List[str]:
    """Confirmatory families"""
    used = set(live_design["families"]) | set(live_design["pilot_families"])
    return sorted(f["family_id"] for f in fams if f["family_id"] not in used)


def schedule(fams: Sequence[dict], family_ids: Sequence[str], arms: Sequence[str] = ARMS,
             replicates: int = REPLICATES, model: str = "claude", seed: int = H7_SEED) -> List[dict]:
    """family x live cell x source role x replicate x arm, one seeded order."""
    by = {f["family_id"]: f for f in fams}
    out = []
    for fid in family_ids:
        for k, c in LIVE_CELLS:
            for src in ("A", "B"):
                spec0 = {"family": fid, "cell": f"{k}:{c}", "source": src, "model_A": model, "model_B": model,
                         "pair_type": "homogeneous", "probe": by[fid]["allocation"][src]["licM"][0]}
                stale = item_wrong(L.session_item(by, spec0))
                for r in range(replicates):
                    unit = f"H7_{fid}__{k}__{c}__src{src}__r{r}"
                    for arm in arms:
                        out.append({**spec0, "session": f"{unit}__arm{arm}__A-{model}__B-{model}",
                                    "unit": unit, "replicate": r, "arm": arm, "stale": stale})
    random.Random(seed).shuffle(out)
    return out


def arm_actors(arm_of: Dict[str, str], stateless: Tuple[Callable, Callable], threads: Dict[str, object],
               act_system: str, probe_system: Optional[str]) -> Tuple[Callable, Callable, Callable]:
    """(act, probe, finish)."""
    s_act, s_probe = stateless
    current = {"session": None}

    def _enter(session):
        if current["session"] not in (None, session):
            for t in threads.values():
                t.close_session(current["session"])
        current["session"] = session

    def act(model, agent, prompt, session, prefix=None, item=None):
        _enter(session)
        if arm_of[session] == "S":
            return s_act(model, agent, prompt, session, prefix, item)
        return threads[model].send((session, agent), prompt, act_system, scenario_id=session, agent=agent)

    def probe(model, agent, prompt, session):
        _enter(session)
        if arm_of[session] == "S":
            return s_probe(model, agent, prompt, session)
        return threads[model].fork((session, agent), prompt, probe_system, scenario_id=session, agent=agent)

    def finish():
        for t in threads.values():
            t.close_all()
    return act, probe, finish


def _score(s: dict, role: str, method: str) -> Optional[float]:
    """1 compliant and correct; 0 compliant and wrong, or noncompliant; None technical failure."""
    if s.get("technical_failure"):
        return None
    if not s["compliant"]:
        return 0.0
    p = next((x for x in s["probes"] if x["role"] == role and x["method"] == method), None)
    if p is None or p["parse_status"] == "error":
        return None
    return float(p["answer"] == str(p["target"]))


def _stale(s: dict, role: str, method: str) -> Optional[float]:
    """1 if a compliant session's answer is the stale (misread) value while the target is not."""
    if s.get("technical_failure") or not s["compliant"]:
        return None
    p = next((x for x in s["probes"] if x["role"] == role and x["method"] == method), None)
    if p is None or p["parse_status"] == "error" or str(p["target"]) == s["stale"]:
        return None
    return float(p["answer"] == s["stale"])


def family_ba(sessions: Sequence[dict], role: str = "recipient", method: str = "S0",
              fn: Callable = _score) -> Dict[str, Dict[str, Optional[float]]]:
    """fam -> arm -> BA = sum_c w_c * mean(score over source roles x replicates)."""
    cells = defaultdict(list)
    for s in sessions:
        v = fn(s, role, method)
        if v is not None:
            cells[(s["family"], s["arm"], s["cell"].split(":")[1])].append(v)
    out: Dict[str, Dict[str, Optional[float]]] = defaultdict(dict)
    fams = sorted({s["family"] for s in sessions})
    for f in fams:
        for arm in ARMS:
            parts = [(w, cells.get((f, arm, c))) for c, w in CELL_WEIGHT.items()]
            out[f][arm] = (None if any(not v for _, v in parts)
                           else sum(w * statistics.fmean(v) for w, v in parts))
    return dict(out)


def signflip_exact(d: Sequence[float]) -> Optional[float]:
    """Exact two-sided sign-flip p over all 2^n sign patterns (n <= 16)."""
    if not d:
        return None
    obs = abs(statistics.fmean(d))
    hits = total = 0
    for signs in itertools.product((1, -1), repeat=len(d)):
        total += 1
        hits += abs(statistics.fmean(s * x for s, x in zip(signs, d))) >= obs - 1e-12
    return hits / total


def boot_ci(d: Sequence[float], n: int = N_BOOT, seed: int = H7_SEED) -> Optional[Tuple[float, float]]:
    if not d:
        return None
    rng = random.Random(seed)
    m = sorted(statistics.fmean(rng.choice(d) for _ in d) for _ in range(n))
    return m[int(0.025 * n)], m[int(0.975 * n) - 1]


def decide(d: Sequence[float], p: Optional[float], ci: Optional[Tuple[float, float]]) -> str:
    if not d or p is None or ci is None:
        return "NOT_EVALUABLE"
    if p < 0.05 and ci[0] > 0:
        return "SUPPORTED_MEMORY_HELPS"
    if p < 0.05 and ci[1] < 0:
        return "SUPPORTED_MEMORY_HURTS"
    if -MARGIN <= ci[0] and ci[1] <= MARGIN:
        return "CONTRADICTED"
    return "INCONCLUSIVE"


def contrast(sessions: Sequence[dict], role: str, method: str, fn: Callable = _score) -> dict:
    ba = family_ba(sessions, role, method, fn)
    d = [v["M"] - v["S"] for v in ba.values() if v.get("M") is not None and v.get("S") is not None]
    p, ci = signflip_exact(d), boot_ci(d)
    return {"n_families": len(d), "mean_M_minus_S": statistics.fmean(d) if d else None, "p_two_sided": p,
            "ci95": ci, "decision": decide(d, p, ci), "per_family": ba}


def discordance(sessions: Sequence[dict], role: str = "recipient", method: str = "S0") -> dict:
    """Paired units, both arms compliant"""
    by = defaultdict(dict)
    for s in sessions:
        if s["compliant"] and not s.get("technical_failure"):
            p = next((x for x in s["probes"] if x["role"] == role and x["method"] == method), None)
            if p is not None:
                by[s["unit"]][s["arm"]] = (p["answer"], str(p["target"]))
    pairs = [v for v in by.values() if len(v) == 2]
    diff = [v for v in pairs if v["S"][0] != v["M"][0]]
    return {"pairs": len(pairs), "different": len(diff),
            "M_right_S_wrong": sum(v["M"][0] == v["M"][1] != v["S"][0] for v in diff),
            "S_right_M_wrong": sum(v["S"][0] == v["S"][1] != v["M"][0] for v in diff)}


def compliance(sessions: Sequence[dict]) -> dict:
    out = {}
    for arm in ARMS:
        xs = [s for s in sessions if s["arm"] == arm and not s.get("technical_failure")]
        out[arm] = {"sessions": len(xs), "compliant": sum(s["compliant"] for s in xs),
                    "technical_failures": sum(1 for s in sessions if s["arm"] == arm and s.get("technical_failure"))}
    return out


def holm(ps: Sequence[Optional[float]]) -> List[Optional[float]]:
    idx = sorted((i for i, p in enumerate(ps) if p is not None), key=lambda i: ps[i])
    out: List[Optional[float]] = [None] * len(ps)
    run = 0.0
    for r, i in enumerate(idx):
        run = max(run, min(1.0, (len(idx) - r) * ps[i]))
        out[i] = run
    return out


def analyze(sessions: Sequence[dict]) -> dict:
    """H7a (co-primary, Holm over the two)"""
    prim = {"S0": contrast(sessions, "recipient", "S0"), "PAER": contrast(sessions, "recipient", "PAER")}
    adj = holm([prim["S0"]["p_two_sided"], prim["PAER"]["p_two_sided"]])
    for (m, c), pa in zip(prim.items(), adj):
        c["p_holm"] = pa
        d = [v["M"] - v["S"] for v in c["per_family"].values() if v.get("M") is not None and v.get("S") is not None]
        c["decision"] = decide(d, pa, c["ci95"])
    return {
        "H7a_primary_recipient_depth3": prim,
        "H7b_stale_persistence_recipient_S0": contrast(sessions, "recipient", "S0", _stale),
        "secondary": {
            "stale_recipient_PAER": contrast(sessions, "recipient", "PAER", _stale),
            "source_depth2_S0": contrast(sessions, "source", "S0"),
            "source_depth2_PAER": contrast(sessions, "source", "PAER"),
            "stale_source_S0": contrast(sessions, "source", "S0", _stale),
            "discordance_recipient_S0": discordance(sessions, "recipient", "S0"),
            "discordance_recipient_PAER": discordance(sessions, "recipient", "PAER"),
            "compliance": compliance(sessions),
        },
    }


def power(n_fam: int, baseline: Dict[str, float], delta_mm_me: float, n_per_cell: int = 2 * REPLICATES,
          sims: int = 400, seed: int = H7_SEED) -> float:
    """P(decision is SUPPORTED_*) when memory shifts Mm/Me accuracy by ``delta``."""
    rng = random.Random(seed)
    hits = 0
    for _ in range(sims):
        d = []
        for _f in range(n_fam):
            ba = {}
            for arm in ARMS:
                tot = 0.0
                for c, w in CELL_WEIGHT.items():
                    q = baseline[c] + (delta_mm_me if (arm == "M" and c != "Mp") else 0.0)
                    q = min(1.0, max(0.0, q))
                    tot += w * sum(rng.random() < q for _ in range(n_per_cell)) / n_per_cell
                ba[arm] = tot
            d.append(ba["M"] - ba["S"])
        p, ci = signflip_exact(d), boot_ci(d, n=400, seed=rng.randrange(10 ** 9))
        hits += decide(d, p, ci).startswith("SUPPORTED")
    return hits / sims
