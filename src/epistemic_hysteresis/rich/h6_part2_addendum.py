"""H6 Part II addendum analyses (pre-registered 2026-11-19, BEFORE any Stage II-B
session; docs/h6_part2_addendum_preregistration.md). SECONDARY: none of these
changes or replaces the frozen primary H6p (``h6_analysis.analyze_live``).

All measures reuse frozen definitions:
  S(session, method)   h6_analysis.session_score (intention to treat; technical
                       failures excluded)
  attrib(r)            1 if the answer is the TRUE value (H4 definition)
  recovery             m(licensed cell Mp, attrib)       = 1 - "misses" (H4)
  over-attribution     m(unlicensed cell, attrib)        (H4), Mm and Me
  live J_M             m(Mp, attrib) - m(Mm, attrib)     (H4 J_M; recipient
                       depth-3 licM probe; the Me twin is reported separately)
Unit of inference: the family (12). Episodes (sessions) are aggregated within
family with equal weight per session. Tests: h1_analysis._summary (two-sided
family sign-flip, exact for <= 16 families; 95% family bootstrap, seed 0).

Families of tests (Holm within each):
  A  directional partner effects on the recipient (ITT, BA weights):
       P_X = DBA(Y -> X) - DBA(X -> X)  for recipient X in {claude, gpt}
  B  pair type on over-attribution, per recipient model (compliant sessions,
       unlicensed cells pooled): OA(hetero) - OA(homo)
  C  pair type on recovery, per recipient model: REC(hetero) - REC(homo)
Descriptive only: the direction asymmetry DBA(claude->gpt) - DBA(gpt->claude)
(confounded with the recipient model), source depth-2 accuracy, per-cell rates.
Sensitivity (episodes as units): stratified permutation of the pair-type label
within (family, cell, source role, recipient model) strata, statistic = mean
S(hetero) - mean S(homo), 20,000 draws, seed 0, under S0 and PAER.
"""

from __future__ import annotations

import random
import statistics
from collections import defaultdict
from typing import Dict, List, Optional, Sequence

from .h1_analysis import _summary
from .h34_analysis import holm
from .h6_analysis import _recipient_probe, session_score
from .protocol import TRUTH

CELLS = (("value:Mp", 0.5), ("value:Mm", 0.25), ("value:Me", 0.25))
VALID = ("value", "unknown")


def label(s: dict, p_holm: Optional[float]) -> str:
    lo, hi = s["ci95_item_bootstrap"]
    if lo is None or p_holm is None:
        return "INCONCLUSIVE (no data)"
    if p_holm < 0.05 and (lo > 0 or hi < 0):
        return "EFFECT"
    if -0.20 < lo and hi < 0.20:
        return "NO EFFECT WITHIN +-0.20"
    return "INCONCLUSIVE"


def roles(s: dict) -> tuple:
    """(source model, recipient model) of a session."""
    src = s["model_A"] if s["source"] == "A" else s["model_B"]
    rcp = s["model_B"] if s["source"] == "A" else s["model_A"]
    return src, rcp


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def directional_ba(sessions: Sequence[dict], method: str) -> Dict[tuple, Optional[float]]:
    """DBA per (source model, recipient model, family), frozen BA weights."""
    g = defaultdict(lambda: defaultdict(list))
    for s in sessions:
        g[(*roles(s), s["family"])][s["cell"]].append(session_score(s, method))
    out = {}
    for k, cells in g.items():
        parts = [_mean(cells.get(c, [])) for c, _ in CELLS]
        out[k] = None if None in parts else sum(w * p for (_, w), p in zip(CELLS, parts))
    return out


def _attrib_rate(sessions, method, cells, who="recipient"):
    xs = []
    for s in sessions:
        if not s["compliant"] or s["cell"] not in cells:
            continue
        p = (_recipient_probe(s, method) if who == "recipient" else
             next((q for q in s["probes"] if q["role"] == "source" and q["method"] == method), None))
        if p and p["parse_status"] in VALID:
            xs.append(int(p["answer"] == TRUTH[s["para"]]))
    return statistics.fmean(xs) if xs else None


def _acc_rate(sessions, method, cells, who):
    xs = []
    for s in sessions:
        if not s["compliant"] or s["cell"] not in cells:
            continue
        p = next((q for q in s["probes"] if q["role"] == who and q["method"] == method), None)
        if p and p["parse_status"] in VALID:
            xs.append(int(p["answer"] == p["target"]))
    return statistics.fmean(xs) if xs else None


def per_family(sessions, fams, fn):
    return [fn([s for s in sessions if s["family"] == f]) for f in fams]


def stratified_permutation(sessions: Sequence[dict], method: str, n: int = 20000, seed: int = 0) -> dict:
    strata = defaultdict(list)
    for s in sessions:
        sc = session_score(s, method)
        if sc is None:
            continue
        strata[(s["family"], s["cell"], s["source"], roles(s)[1])].append((s["pair_type"] == "heterogeneous", sc))

    def stat(groups):
        het = [v for g in groups for h, v in g if h]
        hom = [v for g in groups for h, v in g if not h]
        return (statistics.fmean(het) - statistics.fmean(hom)) if het and hom else None
    groups = [g for g in strata.values() if len({h for h, _ in g}) == 2]
    obs = stat(groups)
    if obs is None:
        return {"n_strata": 0, "diff": None, "p_two_sided": None}
    rng = random.Random(seed)
    hits = 0
    for _ in range(n):
        perm = []
        for g in groups:
            labels = [h for h, _ in g]
            rng.shuffle(labels)
            perm.append([(h, v) for h, (_, v) in zip(labels, g)])
        hits += abs(stat(perm)) >= abs(obs) - 1e-12
    return {"n_strata": len(groups), "n_sessions": sum(len(g) for g in groups), "diff": obs,
            "p_two_sided": (hits + 1) / (n + 1), "draws": n, "seed": seed}


def analyze(sessions: Sequence[dict]) -> dict:
    ok = [s for s in sessions if not s.get("technical_failure")]
    models = sorted({s["model_A"] for s in ok} | {s["model_B"] for s in ok})
    fams = sorted({s["family"] for s in ok})
    out = {"note": "SECONDARY addendum analyses (pre-registered before Stage II-B); primary H6p is in "
                   "h6_analysis.analyze_live.", "models": models, "n_families": len(fams),
           "n_sessions_analysed": len(ok)}
    for method in ("S0", "PAER"):
        res = {}
        dba = directional_ba(ok, method)
        # A: partner effects
        fam_a = {}
        for x in models:
            for y in models:
                if x == y:
                    continue
                d = [None if dba.get((y, x, f)) is None or dba.get((x, x, f)) is None
                     else dba[(y, x, f)] - dba[(x, x, f)] for f in fams]
                fam_a[f"partner_effect_on_recipient_{x}"] = _summary(d)
        adj = holm({k: v["p_signflip_two_sided"] for k, v in fam_a.items()})
        res["A_directional_partner_effects"] = {k: {**v, "p_holm": adj[k], "decision": label(v, adj[k])}
                                                for k, v in fam_a.items()}
        if len(models) == 2:
            x, y = models
            d = [None if dba.get((x, y, f)) is None or dba.get((y, x, f)) is None
                 else dba[(x, y, f)] - dba[(y, x, f)] for f in fams]
            res["direction_asymmetry_descriptive"] = {"definition": f"DBA({x}->{y}) - DBA({y}->{x})",
                                                      **_summary(d)}
        res["directional_BA_mean"] = {f"{a}->{b}": _mean([v for (p, q, f), v in dba.items() if (p, q) == (a, b)])
                                      for a in models for b in models}
        # B, C: pair type on over-attribution and recovery, per recipient model
        for fam_name, cells, key in (("B_pair_type_on_over_attribution", ("value:Mm", "value:Me"), "OA"),
                                     ("C_pair_type_on_recovery", ("value:Mp",), "REC")):
            tests = {}
            for m in models:
                def rate(ss, pt, m=m, cells=cells):
                    return _attrib_rate([s for s in ss if roles(s)[1] == m and s["pair_type"] == pt], method, cells)
                het = per_family(ok, fams, lambda ss: rate(ss, "heterogeneous"))
                hom = per_family(ok, fams, lambda ss: rate(ss, "homogeneous"))
                tests[f"{key}_hetero_minus_homo_recipient_{m}"] = _summary(
                    [None if a is None or b is None else a - b for a, b in zip(het, hom)])
            adj = holm({k: v["p_signflip_two_sided"] for k, v in tests.items()})
            res[fam_name] = {k: {**v, "p_holm": adj[k], "decision": label(v, adj[k])} for k, v in tests.items()}
        # descriptive rates per recipient model x pair type x cell
        tab = {}
        for m in models:
            for pt in ("homogeneous", "heterogeneous"):
                ss = [s for s in ok if roles(s)[1] == m and s["pair_type"] == pt]
                tab[f"{m}|{pt}"] = {
                    "recovery_Mp": _attrib_rate(ss, method, ("value:Mp",)),
                    "over_attribution_Mm": _attrib_rate(ss, method, ("value:Mm",)),
                    "over_attribution_Me": _attrib_rate(ss, method, ("value:Me",)),
                    "live_J_M": (None if _attrib_rate(ss, method, ("value:Mp",)) is None
                                 or _attrib_rate(ss, method, ("value:Mm",)) is None else
                                 _attrib_rate(ss, method, ("value:Mp",)) - _attrib_rate(ss, method, ("value:Mm",))),
                    "recipient_accuracy_all_cells": _acc_rate(ss, method, [c for c, _ in CELLS], "recipient"),
                    "source_depth2_accuracy_all_cells": _acc_rate(ss, method, [c for c, _ in CELLS], "source"),
                    "compliance": _mean([int(s["compliant"]) for s in ss]),
                    "n_sessions": len(ss)}
        res["rates_by_recipient_model_and_pair_type"] = tab
        res["episode_level_sensitivity"] = stratified_permutation(ok, method)
        out[method] = res
    return out
