"""Adversarial item selection and set-level baseline upper bounds.

Single baselines can be beaten item by item; the meaningful question is whether
a SET of items can be solved by a shallow strategy. Besides each listed baseline
we score three set-level upper bounds:

* probe_position_majority   the most frequent target per probe key, FITTED on
                            the set itself (best possible answer-pattern rule)
* role_position_majority    the same, keyed by (asker is source/recipient, kind,
                            depth) -- robust to the A/B mirror
* best_mixture_by_kind      for each probe kind (belief/knowledge), the best
                            listed baseline for that kind, chosen post hoc
* best_mixture_by_kind_depth  the same per (kind, depth)

Selection (disclosed as adversarial filtering, AFLite-style): greedy + swap local
search over candidate items, minimizing the maximum of all of the above, subject
to both agents believing the truth (same first-order information). The full
candidate space is also reported, so the selection effect is visible.
"""

from __future__ import annotations

import itertools
from collections import Counter, defaultdict
from typing import Dict, List, Sequence, Tuple

from .baselines import BASELINES, all_answers
from .model import standard_probes
from .protocol import Item, build_system

SHALLOW = tuple(b for b in BASELINES if b != "epistemic_oracle")


_GROUPS: Dict[tuple, dict] = {}


def certifiable(item: Item, sys, i: int, probe) -> bool:
    """A lower-depth certificate exists for (run i, probe) iff the runs sharing
    the asked agent's depth-(k-1) signature do not all have the same target.
    (Same existence condition that ``validation.certificate`` searches for.)"""
    from .model import bisim_classes
    key = (item.correction, item.reports, item.report_kind, item.layout, item.para,
           item.source, item.plausibility, item.ack, item.presume, probe.key)
    if key not in _GROUPS:
        cls = bisim_classes([sys], max(0, probe.depth - 2))
        lv = cls[max(0, probe.depth - 2)][0]
        sig = lambda j: tuple(frozenset(lv[x] for x in sys.successors(op, probe.agent, j))
                              for op in ("B", "K"))
        groups = defaultdict(set)
        for j in range(len(sys.runs)):
            groups[sig(j)].add(sys.value(j, probe.ops))
        _GROUPS[key] = {"sig": sig, "groups": groups}
    g = _GROUPS[key]
    return len(g["groups"][g["sig"](i)]) > 1


def item_rows(item: Item) -> List[dict]:
    sys, i = build_system(item)
    out = []
    for p in standard_probes():
        if p.depth < 2:
            continue
        ans = all_answers(item, p, sys, i)
        out.append({"item": item.item_id, "probe": p.key, "kind": p.kind, "depth": p.depth,
                    "role": "source" if p.agent == item.source else "recipient",
                    "target": ans["epistemic_oracle"], "answers": ans,
                    "certifiable": certifiable(item, sys, i, p)})
    return out


def set_scores(rows: Sequence[dict]) -> Dict[str, float]:
    n = len(rows)
    sc = {b: sum(r["answers"][b] == r["target"] for r in rows) / n for b in SHALLOW}

    def fitted_majority(keyf):
        groups = defaultdict(list)
        for r in rows:
            groups[keyf(r)].append(r["target"])
        return sum(Counter(v).most_common(1)[0][1] for v in groups.values()) / n

    sc["probe_position_majority"] = fitted_majority(lambda r: r["probe"])
    sc["role_position_majority"] = fitted_majority(lambda r: (r["role"], r["kind"], r["depth"]))

    def best_mixture(keyf):
        groups = defaultdict(list)
        for r in rows:
            groups[keyf(r)].append(r)
        hits = 0
        for rs in groups.values():
            hits += max(sum(r["answers"][b] == r["target"] for r in rs) for b in SHALLOW)
        return hits / n

    sc["best_mixture_by_kind"] = best_mixture(lambda r: r["kind"])
    sc["best_mixture_by_kind_depth"] = best_mixture(lambda r: (r["kind"], r["depth"]))
    return sc


def candidate_items() -> List[Item]:
    """Distinct actual runs x protocol variants in which both agents believe the truth."""
    out, seen = [], set()
    for corr in ("value", "retract"):
        for rep, kind in ((False, "value"), (True, "value"), (True, "flag")):
            for d1, e1, d2, e2, cr, d3, e3 in itertools.product((1, 0), repeat=7):
                act = (("d1", d1), ("e1", e1), ("cs", 1), ("d2", d2), ("e2", e2), ("cr", cr),
                       ("d3", d3), ("e3", e3))
                it = Item("cand", correction=corr, reports=rep, report_kind=kind, actual=act)
                sys, i = build_system(it)
                key = (corr, rep, kind, sys.runs[i].hidden)
                if key in seen:
                    continue
                seen.add(key)
                if (sys.value(i, (("B", "A"),)), sys.value(i, (("B", "B"),))) != ("BLUE", "BLUE"):
                    continue
                tag = "".join(f"{k}{v}" for k, v in act if k != "cs")
                rtag = "norep" if not rep else ("rep" if kind == "value" else "flag")
                out.append(it.with_(item_id=f"C_{corr}_{rtag}_{tag}"))
    return out


def select(cands: Sequence[Item], size: int = 6, seed_items: Sequence[str] = (),
           iters: int = 3, certified_only: bool = True,
           min_certified: int = 4) -> Tuple[List[Item], Dict[str, float]]:
    """``certified_only``: score only depth-certifiable probes (the primary
    scoring set) and require each item (in BOTH role assignments) to have at
    least ``min_certified`` certifiable higher-order probes."""
    rows = {it.item_id: item_rows(it) for it in cands}
    # mirrored role assignment enters every score
    mirrored = {it.item_id: item_rows(it.with_(source="B", item_id=it.item_id + "__B"))
                for it in cands}

    if certified_only:
        pool_ok = {k for k in rows if sum(r["certifiable"] for r in rows[k]) >= min_certified
                   and sum(r["certifiable"] for r in mirrored[k]) >= min_certified}
    else:
        pool_ok = set(rows)

    def score(ids):
        rs = [r for k in ids for r in rows[k] + mirrored[k]
              if r["certifiable"] or not certified_only]
        s = set_scores(rs)
        classes = {r["target"] for r in rs}
        penalty = 0.0 if {"BLUE", "RED", "UNKNOWN"} <= classes else 1.0
        return max(s.values()) + penalty, s

    ids = list(seed_items)
    pool = [it.item_id for it in cands if it.item_id in pool_ok]
    while len(ids) < size:
        best = min((k for k in pool if k not in ids), key=lambda k: score(ids + [k])[0])
        ids.append(best)
    for _ in range(iters):  # swap local search
        improved = False
        for pos in range(len(ids)):
            if ids[pos] in seed_items:
                continue
            for k in pool:
                if k in ids:
                    continue
                trial = ids[:pos] + [k] + ids[pos + 1:]
                if score(trial)[0] < score(ids)[0] - 1e-12:
                    ids, improved = trial, True
        if not improved:
            break
    by = {it.item_id: it for it in cands}
    return [by[k] for k in ids], score(ids)[1]
