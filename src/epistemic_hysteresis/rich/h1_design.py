"""H1/H2 timing experiment: frozen item allocation, probe allocation, schedule.

Item eligibility is FORMAL only (no model data is consulted):
  E1  candidate item (both agents believe the truth; ``selection.candidate_items``)
  E2  >= 2 depth-CERTIFIED tie-UNKNOWN belief probes over the two role
      assignments (the primary question class)
  E3  early (a), delayed (b) and recency (r) layouts globally depth-3 bisimilar
      (checked; required for the causal contrast)

Ordering: the eligible items are split into the 6 strata (correction x report
kind), each stratum is shuffled with a fixed seed, and the strata are
interleaved round-robin. Any prefix of length N is therefore a balanced,
pre-committed design ("take the first N"); N is chosen by the power analysis,
not by data. Paraphrase is allocated alternately along the order (t0, t2, ...),
so it varies BETWEEN items and is balanced in every prefix.

Probe allocation per (item, role):
  primary    certified tie-UNKNOWN belief probes        (asked R times per arm)
  secondary  first-order belief (A, B); certified non-tie higher-order belief;
             the KNOWLEDGE counterparts of the primary probes
             (asked once per arm, in arms A and B only)

Arms (all in the same randomized, contemporaneous schedule):
  A  early correction             (layout a)
  B  delayed correction           (layout b)
  C  exact same-history repeat    (layout a again; independent invocations)
  D  recency control              (layout r)
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from .model import extended_probes
from .protocol import Item, build_system
from .selection import candidate_items, certifiable
from .ties import tie_record

SEED = 20261104
ARM_LAYOUT = {"A": "a", "B": "b", "C": "a", "D": "r"}
REP_OFFSET = {"A": 0, "B": 0, "C": 100, "D": 0}   # C replicate ids are disjoint from A's


def _stratum(it: Item) -> Tuple[str, str]:
    return (it.correction, "none" if not it.reports else it.report_kind)


def probe_allocation(it: Item, role: str) -> Dict[str, List[str]]:
    x = it.with_(source=role)
    s, i = build_system(x)
    P = {p.key: p for p in extended_probes()}
    primary, nontie = [], []
    for k, p in P.items():
        if p.depth < 2 or p.kind != "belief":
            continue
        t = tie_record(x, p)
        if certifiable(x, s, i, p):
            (primary if t["unknown_due_to_tie"] else nontie).append(k)
    secondary = ["A", "B"] + nontie + [f"K{k}" for k in primary]
    return {"primary": primary, "secondary": secondary}


def _exposure() -> Dict[tuple, str]:
    """(variant, hidden run) -> 'frozen8' | 'heldout12' for previously RUN items."""
    from .heldout import load_heldout
    from .items import SELECTED, selected_item
    out = {}
    for n in SELECTED:
        it = selected_item(n)
        s, i = build_system(it)
        out[(it.correction, it.reports, it.report_kind, s.runs[i].hidden)] = "frozen8"
    for it in load_heldout().values():
        s, i = build_system(it)
        out[(it.correction, it.reports, it.report_kind, s.runs[i].hidden)] = "heldout12"
    return out


def eligible_items(check_equivalence: bool = True) -> List[Item]:
    from .validation import layout_equivalence
    out = []
    for it in candidate_items():
        n = sum(len(probe_allocation(it, r)["primary"]) for r in ("A", "B"))
        if n < 2:
            continue
        if check_equivalence:
            ok = all(layout_equivalence(it, it.with_(layout=l))["global_bisimilar_depth"]
                     for l in ("b", "r"))
            if not ok:
                continue
        out.append(it)
    return out


def ordered_items(items: Optional[List[Item]] = None, seed: int = SEED) -> List[dict]:
    items = items if items is not None else eligible_items()
    strata = defaultdict(list)
    for it in sorted(items, key=lambda x: x.item_id):
        strata[_stratum(it)].append(it)
    rng = random.Random(seed)
    keys = sorted(strata)
    for k in keys:
        rng.shuffle(strata[k])
    order = []
    while any(strata[k] for k in keys):
        for k in keys:
            if strata[k]:
                order.append(strata[k].pop(0))
    exp = _exposure()
    rows = []
    for idx, it in enumerate(order):
        s, i = build_system(it)
        rows.append({"rank": idx, "item_id": it.item_id, "stratum": "/".join(_stratum(it)),
                     "paraphrase": "t0" if idx % 2 == 0 else "t2",
                     "correction": it.correction, "reports": it.reports, "report_kind": it.report_kind,
                     "actual": [list(x) for x in it.actual],
                     "prior_exposure": exp.get((it.correction, it.reports, it.report_kind,
                                                s.runs[i].hidden), "none"),
                     "allocation": {r: probe_allocation(it, r) for r in ("A", "B")}})
    return rows


def item_from_row(row: dict) -> Item:
    return Item(row["item_id"], correction=row["correction"], reports=row["reports"],
                report_kind=row["report_kind"], actual=tuple(tuple(x) for x in row["actual"]))


def schedule(rows: List[dict], n_items: int, reps: int, seed: int = SEED) -> List[dict]:
    """Every conversation of the design, in a fully randomized execution order
    (all arms interleaved over time: contemporaneous controls)."""
    convs = []
    for row in rows[:n_items]:
        para = row["paraphrase"]
        for role in ("A", "B"):
            al = row["allocation"][role]
            for arm in ("A", "B", "C", "D"):
                for r in range(reps):
                    probes = list(al["primary"])
                    if r == 0 and arm in ("A", "B"):
                        probes += al["secondary"]
                    if not probes:
                        continue
                    convs.append({"item": row["item_id"], "layout": ARM_LAYOUT[arm], "source": role,
                                  "para": para, "replicate": REP_OFFSET[arm] + r, "arm": arm,
                                  "probes": probes})
    rng = random.Random(seed + 1)
    rng.shuffle(convs)
    return convs


def budget(convs: List[dict]) -> Dict[str, object]:
    by_arm = defaultdict(int)
    prim = sec = 0
    for c in convs:
        by_arm[c["arm"]] += len(c["probes"])
    return {"conversations": len(convs), "invocations": sum(by_arm.values()),
            "invocations_by_arm": dict(sorted(by_arm.items()))}
