"""Formal taxonomy of the existing higher-order errors (offline; no model calls).

Every valid response to a higher-order probe (depth >= 2) in the existing
Claude Sonnet records (frozen pilot, exact repeat, held-out, H1/H2) that
differs from the oracle target is classified:

* error type     over_attribution (the true value where the target is not it),
                 stale (the misinformation value), under_attribution (UNKNOWN
                 where a value is warranted), other_definite;
* tie level      the operator depth at which the asked chain's explanations first
                 disagree (1 = the asked agent's own minimal explanations);
* tie variables  hidden variables that vary among the explanations at that level;
* rationalizing presumptions   the minimal sets (size 1, else 2) of default
                 presumptions P (extra plausibility penalty for violating P,
                 ``Item.presume``) under which the oracle target EQUALS the
                 model's answer. This is the unjustified assumption that would
                 make the answer correct;
* shallow matches  the shallow baselines that give the same answer.

Presumptions are named relative to the protocol (cs = the source verified,
cr = the recipient verified, d*/e* = a message / reply delivered) and also
relative to the agents of the asked chain (``presumes_verified``: which agent's
verification the answer presupposes).
"""

from __future__ import annotations

import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Sequence, Tuple

from .baselines import all_answers
from .selection import SHALLOW
from .heldout import resolve_item
from .model import PROBE_SETS, UNKNOWN
from .protocol import HIDDEN, TRUTH, WRONG, Item, build_system

DATASETS = {
    "pilot": ["results/f2r_pilot160_smoke_sessions.jsonl", "results/f2r_pilot160_main_sessions.jsonl"],
    "repeat": ["results/f2r_stability_smoke_GUARDCHECK_sessions.jsonl",
               "results/f2r_stability_main_sessions.jsonl"],
    "heldout": ["results/f2r_heldout_smoke_sessions.jsonl", "results/f2r_heldout_main_sessions.jsonl"],
    "h1h2": ["results/h1_h2_smoke_sessions.jsonl", "results/h1_h2_main_sessions.jsonl",
             "results/h1_h2_main2_sessions.jsonl", "results/h1_h2_main3_sessions.jsonl"],
}
PRESUMPTIONS: Tuple[Tuple[str, int], ...] = (
    ("cs", 1), ("cs", 0), ("cr", 1), ("cr", 0),
    ("d1", 1), ("e1", 1), ("d2", 1), ("e2", 1), ("d3", 1), ("e3", 1))
VALID = ("value", "unknown")
_PROBES = {p.key: p for ps in PROBE_SETS.values() for p in ps()}


def _load(paths: Sequence[str]) -> List[dict]:
    out = []
    for p in paths:
        if FsPath(p).exists():
            out += [json.loads(l) for l in FsPath(p).read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def error_type(answer: str, target: str, para: str) -> str:
    if answer == target:
        return "correct"
    if answer == TRUTH[para]:
        return "over_attribution"
    if answer == WRONG[para]:
        return "stale"
    if answer == UNKNOWN:
        return "under_attribution"
    return "other_definite"


def tie_structure(item: Item, ops) -> dict:
    """First depth at which the chain's explanations disagree, and the hidden
    variables that vary among those explanations."""
    sys, i = build_system(item)
    frontier = [i]
    for level in range(1, len(ops) + 1):
        op, ag = ops[level - 1]
        nxt = sorted({j for x in frontier for j in sys.successors(op, ag, x)})
        vals = {sys.value(j, ops[level:]) for j in nxt}
        if len(vals) > 1:
            hid = [dict(sys.runs[j].hidden) for j in nxt]
            var = sorted(k for k in hid[0] if len({h.get(k) for h in hid}) > 1)
            return {"tie_level": level, "tie_agent": ag, "tie_variables": var,
                    "n_explanations": len(nxt), "inner_values": sorted(vals)}
        frontier = nxt
    return {"tie_level": None, "tie_agent": None, "tie_variables": [], "n_explanations": None,
            "inner_values": []}


def rationalizers(item: Item, ops, answer: str, max_size: int = 2) -> List[Tuple[Tuple[str, int], ...]]:
    for size in range(1, max_size + 1):
        hits = []
        for combo in itertools.combinations(PRESUMPTIONS, size):
            if len({v for v, _ in combo}) < size:
                continue
            s, i = build_system(item.with_(presume=combo))
            if s.value(i, ops) == answer:
                hits.append(combo)
        if hits:
            return hits
    return []


def _verifier_label(item: Item, var: str, val: int) -> Optional[str]:
    if var not in ("cs", "cr"):
        return None
    agent = item.source if var == "cs" else item.recipient
    return f"{agent}_{'verified' if val else 'did_not_verify'}"


def classify(item: Item, probe_key: str, answer: str) -> dict:
    p = _PROBES[probe_key]
    sys, i = build_system(item)
    target = sys.value(i, p.ops)
    et = error_type(answer, target, item.para)
    rec = {"probe": probe_key, "depth": p.depth, "kind": p.kind, "asked": p.agent,
           "chain": "".join(a for _, a in p.ops), "target": target, "answer": answer, "error_type": et}
    if et == "correct":
        return rec
    rec.update(tie_structure(item, p.ops))
    rat = rationalizers(item, p.ops, answer)
    rec["rationalizers"] = ["+".join(f"{v}={x}" for v, x in c) for c in rat]
    rec["rationalizer_size"] = len(rat[0]) if rat else None
    labels = sorted({lab for c in rat for v, x in c if (lab := _verifier_label(item, v, x))})
    # relative to the asked chain: is the presupposed verifier the asked agent or the other?
    rec["presumes_verified"] = labels
    rec["presumes_relative"] = sorted({("asked_agent" if lab.split("_")[0] == p.agent else "other_agent")
                                       + "_" + lab.split("_", 1)[1] for lab in labels})
    base = all_answers(item, p, sys, i)
    rec["shallow_matches"] = sorted(b for b in SHALLOW if base.get(b) == answer)
    return rec


def collect(datasets: Dict[str, List[str]] = DATASETS) -> List[dict]:
    rows = []
    for ds, paths in datasets.items():
        for s in _load(paths):
            item = resolve_item(s["item"], s["layout"], s["source"], s["para"])
            for pr in s["probes"]:
                p = _PROBES[pr["probe"]]
                if p.depth < 2 or pr["parse_status"] not in VALID:
                    continue
                rec = classify(item, pr["probe"], pr["answer"])
                rec.update({"dataset": ds, "item": s["item"], "layout": s["layout"], "role": s["source"],
                            "para": s["para"], "arm": s.get("arm"), "correction": item.correction,
                            "reports": "none" if not item.reports else item.report_kind})
                rows.append(rec)
    return rows


def summarize(rows: List[dict]) -> dict:
    err = [r for r in rows if r["error_type"] != "correct"]
    oa = [r for r in err if r["error_type"] == "over_attribution"]
    by = lambda rs, f: dict(Counter(f(r) for r in rs).most_common())
    out = {"higher_order_valid_responses": len(rows), "errors": len(err),
           "error_types": by(err, lambda r: r["error_type"]),
           "error_types_by_dataset": {ds: by([r for r in err if r["dataset"] == ds], lambda r: r["error_type"])
                                      for ds in DATASETS},
           "over_attribution": {
               "n": len(oa),
               "by_kind_depth": by(oa, lambda r: f"{r['kind']}/d{r['depth']}"),
               "target": by(oa, lambda r: r["target"]),
               "tie_level": by(oa, lambda r: r["tie_level"]),
               "tie_variables": by(oa, lambda r: "+".join(r["tie_variables"]) or "-"),
               "rationalizer_size": by(oa, lambda r: r["rationalizer_size"]),
               "rationalizers": by([x for r in oa for x in r["rationalizers"]], lambda x: x),
               "presumes_relative": by(oa, lambda r: "+".join(r["presumes_relative"]) or "none"),
               "by_correction_reports": by(oa, lambda r: f"{r['correction']}/{r['reports']}"),
               "shallow_match_any": sum(bool(r["shallow_matches"]) for r in oa),
               "shallow_matches": by([b for r in oa for b in r["shallow_matches"]], lambda b: b),
           }}
    # error RATE among responses with the same formal class (target UNKNOWN by tie, belief)
    denom = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["kind"] == "belief" and r["target"] == UNKNOWN:
            k = "presumes:" + "+".join(sorted(set(_presumption_class(r))))
            denom[k][1] += 1
            denom[k][0] += r["error_type"] == "over_attribution"
    out["over_attribution_rate_by_tie_class"] = {k: {"errors": v[0], "n": v[1], "rate": round(v[0] / v[1], 3)}
                                                 for k, v in sorted(denom.items())}
    return out


def _presumption_class(r: dict) -> List[str]:
    """For correct AND wrong UNKNOWN-target belief responses: the variables the
    explanations tie on (computed from the item, independent of the answer)."""
    return r.get("tie_variables_any") or ["?"]


def annotate_ties(rows: List[dict]) -> None:
    """Add tie variables for every UNKNOWN-target belief response (correct ones too),
    so error RATES can be given per tie class, not only error counts."""
    cache = {}
    for r in rows:
        if r["kind"] != "belief" or r["target"] != UNKNOWN:
            continue
        key = (r["item"], r["layout"], r["role"], r["para"], r["probe"])
        if key not in cache:
            item = resolve_item(r["item"], r["layout"], r["role"], r["para"])
            cache[key] = tie_structure(item, _PROBES[r["probe"]].ops)["tie_variables"]
        r["tie_variables_any"] = cache[key]
