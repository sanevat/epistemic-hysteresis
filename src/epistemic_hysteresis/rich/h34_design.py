"""H3/H4 repair-protocol experiment: families, cells, slot classes, schedule.

Everything here is FORMAL (oracle + certificates); no model data is consulted.

FAMILY  = a report variant (none | value | flag) x a background actual run of the
          channel OUTSIDE the correction chain (d1, e1, cr, d3, e3), with s having
          verified (cs = 1) and the correction delivered (d2 = 1).
CELL    = family x correction kind K (value | retract) x condition c:
            N   ordinary correction: no acknowledgment of the correction (ack none)
            Dp  delivery acknowledgment, reply arrived   (ack delivery, e2 = 1)
            Dm  delivery acknowledgment, reply LOST      (ack delivery, e2 = 0)
            Mp  mutual acknowledgment, confirmation arrived (ack mutual, f2 = 1)
            Mm  mutual acknowledgment, confirmation LOST    (ack mutual, f2 = 0)
          (K = value, c in {Dp, Dm} is the frozen F2-HO-R protocol.)
SLOT    = family x role assignment (which agent is the source) x higher-order
          BELIEF probe (AB, ABA, BA, BAB).

Slot classes (every cell a class uses must be depth-CERTIFIABLE for the probe):
  licD  K=value: target(Dp) = true value, target(Dm) = UNKNOWN by an explanation tie
        -> the delivery acknowledgment is what licenses the attribution
  licM  K=value: target(Mp) = true value, target(Mm) = UNKNOWN by a tie
        -> the mutual-acknowledgment confirmation licenses it (depth 3)
  invR  K=retract: target UNKNOWN by a tie on the SAME tie variables in N, Dp and
        Mp (the acknowledgment regime changes nothing the agent can know), and
        target(value, N) = true value (the bare retraction, not the protocol,
        removes the warrant)

Contrasts (see docs/h3_h4_preregistration.md):
  H4a  J_D = attrib(Dp) - attrib(Dm) on licD          (value)
  H4b  J_M = attrib(Mp) - attrib(Mm) on licM          (value)
  H4c  J_K = attrib(value, N) - attrib(retract, N) on invR
  PI   error(retract, Mp) - error(retract, N) on invR  (Protocol Invariance: epistemically
       equivalent protocols; NOT the original H3 noncommutativity hypothesis)
where attrib = answering the TRUE value.

Eligibility: a family needs >= 1 slot of EACH class over its two role
assignments. All eligible families are ordered by a seeded, report-variant-
stratified round-robin; the design uses the first F (F from the power analysis).
"""

from __future__ import annotations

import itertools
import random
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

from .model import UNKNOWN, extended_probes
from .protocol import TRUTH, Item, build_system

SEED = 20261106
CONDITIONS: Dict[str, Tuple[str, Tuple[Tuple[str, int], ...]]] = {
    "N": ("none", ()), "Dp": ("delivery", ()), "Dm": ("delivery", (("e2", 0),)),
    "Mp": ("mutual", ()), "Mm": ("mutual", (("f2", 0),)),
}
REPORTS = {"none": (False, "value"), "value": (True, "value"), "flag": (True, "flag")}
HO_BELIEF = ("AB", "ABA", "BA", "BAB")
CLASS_CELLS = {"licD": (("value", "Dp"), ("value", "Dm")),
               "licM": (("value", "Mp"), ("value", "Mm")),
               "invR": (("retract", "N"), ("retract", "Dp"), ("retract", "Mp"), ("value", "N"))}
# which (K, condition) cells ask which slot classes
CELL_CLASSES = {("value", "N"): ("licD", "invR"),   # licM is not depth-certifiable in value:N
                ("value", "Dp"): ("licD",), ("value", "Dm"): ("licD",),
                ("value", "Mp"): ("licM",), ("value", "Mm"): ("licM",),
                ("retract", "N"): ("invR",), ("retract", "Dp"): ("invR",), ("retract", "Mp"): ("invR",)}
_P = {p.key: p for p in extended_probes()}
PI_CELLS = (("retract", "N"), ("retract", "Mp"))   # the decisive PI cells get R3 replicates
ITEMS_FILE = "configs/h3_h4_items.json"


def reps_by_cell(R: int, R3: int) -> Dict[Tuple[str, str], int]:
    return {cell: (R3 if cell in PI_CELLS else R) for cell in CELL_CLASSES}


def cell_item(fam: dict, k: str, cond: str, role: str = "A", para: str = "t0") -> Item:
    ack, extra = CONDITIONS[cond]
    rep, kind = REPORTS[fam["reports"]]
    return Item(f"{fam['family_id']}__{k}__{cond}", source=role, correction=k, reports=rep,
                report_kind=kind, ack=ack, para=para,
                actual=tuple(tuple(x) for x in fam["background"]) + extra)


def cell_name(fam_id: str, k: str, cond: str) -> str:
    return f"{fam_id}__{k}__{cond}"


def families() -> List[dict]:
    """Distinct (report variant, background run) families, in canonical order."""
    out, seen = [], set()
    for rname, (rep, kind) in REPORTS.items():
        for d1, e1, cr, d3, e3 in itertools.product((1, 0), repeat=5):
            bg = (("d1", d1), ("e1", e1), ("cr", cr), ("d3", d3), ("e3", e3))
            keys = []
            for k in ("value", "retract"):
                s, i = build_system(Item("f", correction=k, reports=rep, report_kind=kind, actual=bg))
                keys.append(s.runs[i].hidden)
            key = (rname, tuple(keys))
            if key in seen:
                continue
            seen.add(key)
            tag = "".join(f"{v}{x}" for v, x in bg)
            out.append({"family_id": f"H34_{rname}_{tag}", "reports": rname, "background": [list(x) for x in bg]})
    return out


def _target(it: Item, key: str):
    from .h3_taxonomy import tie_structure
    s, i = build_system(it)
    v = s.value(i, _P[key].ops)
    return v, (tuple(tie_structure(it, _P[key].ops)["tie_variables"]) if v == UNKNOWN else ())


def _cert(it: Item, key: str) -> bool:
    from .selection import certifiable
    s, i = build_system(it)
    return certifiable(it, s, i, _P[key])


def slot_classes(fam: dict, role: str, para: str = "t0") -> Dict[str, List[str]]:
    truth = TRUTH[para]
    out = {"licD": [], "licM": [], "invR": []}
    for key in HO_BELIEF:
        t = {(k, c): _target(cell_item(fam, k, c, role, para), key)
             for k in ("value", "retract") for c in CONDITIONS}
        def cert(cells):
            return all(_cert(cell_item(fam, k, c, role, para), key) for k, c in cells)
        tie = lambda x: x[0] == UNKNOWN and bool(x[1])
        if t[("value", "Dp")][0] == truth and tie(t[("value", "Dm")]) and cert(CLASS_CELLS["licD"]):
            out["licD"].append(key)
        if t[("value", "Mp")][0] == truth and tie(t[("value", "Mm")]) and cert(CLASS_CELLS["licM"]):
            out["licM"].append(key)
        r = [t[("retract", c)] for c in ("N", "Dp", "Mp")]
        if all(tie(x) for x in r) and len({x[1] for x in r}) == 1 and t[("value", "N")][0] == truth \
                and cert(CLASS_CELLS["invR"]):
            out["invR"].append(key)
    return out


def eligible_families(para_check: bool = True) -> List[dict]:
    """Families with >= 1 slot of every class (over both roles). With para_check,
    the classes must be identical in both paraphrases (so the frozen allocation
    does not depend on the later paraphrase assignment)."""
    out = []
    for fam in families():
        alloc = {r: slot_classes(fam, r, "t0") for r in ("A", "B")}
        if para_check and any(slot_classes(fam, r, "t2") != alloc[r] for r in ("A", "B")):
            continue
        if all(sum(len(alloc[r][c]) for r in ("A", "B")) >= 1 for c in ("licD", "licM", "invR")):
            out.append({**fam, "allocation": alloc})
    return out


def _exposure() -> Dict[tuple, str]:
    """(correction, reports, kind, ack, hidden run) of every previously RUN cell."""
    import json
    from pathlib import Path as FsPath
    from .h1_design import _exposure as prior, item_from_row
    out = {(c, r, k, "delivery", h): v for (c, r, k, h), v in prior().items()}
    p = FsPath("configs/h1_h2_items.json")
    if p.exists():
        for row in json.loads(p.read_text(encoding="utf-8"))["items"][:32]:
            it = item_from_row(row)
            s, i = build_system(it)
            out.setdefault((it.correction, it.reports, it.report_kind, "delivery", s.runs[i].hidden), "h1h2")
    return out


def ordered_families(fams: Optional[List[dict]] = None, seed: int = SEED) -> List[dict]:
    fams = fams if fams is not None else eligible_families()
    strata = defaultdict(list)
    for f in sorted(fams, key=lambda x: x["family_id"]):
        strata[f["reports"]].append(f)
    rng = random.Random(seed)
    for k in sorted(strata):
        rng.shuffle(strata[k])
    order = []
    while any(strata.values()):
        for k in sorted(strata):
            if strata[k]:
                order.append(strata[k].pop(0))
    exp = _exposure()
    rows = []
    for idx, f in enumerate(order):
        para = ("t0", "t2")[idx % 2]
        prior = set()
        for (k, c) in CELL_CLASSES:
            it = cell_item(f, k, c)
            if it.ack != "delivery":
                continue
            s, i = build_system(it)
            tag = exp.get((it.correction, it.reports, it.report_kind, "delivery", s.runs[i].hidden))
            if tag:
                prior.add(f"{k}:{c}:{tag}")
        rows.append({"rank": idx, **f, "paraphrase": para, "prior_exposure": sorted(prior)})
    return rows


def schedule(rows: Sequence[dict], n_families: int, R: int, R3: Optional[int] = None,
             seed: int = SEED) -> List[dict]:
    reps = reps_by_cell(R, R3 if R3 is not None else R)
    convs = []
    for row in rows[:n_families]:
        for role in ("A", "B"):
            al = row["allocation"][role]
            for (k, c), classes in CELL_CLASSES.items():
                probes = sorted({p for cl in classes for p in al[cl]})
                if not probes:
                    continue
                for r in range(reps[(k, c)]):
                    convs.append({"item": cell_name(row["family_id"], k, c), "layout": "a", "source": role,
                                  "para": row["paraphrase"], "replicate": r, "arm": f"{k}:{c}",
                                  "probes": probes})
    random.Random(seed + 1).shuffle(convs)
    return convs


def budget(convs: Sequence[dict]) -> Dict[str, object]:
    by = defaultdict(int)
    for c in convs:
        by[c["arm"]] += len(c["probes"])
    return {"conversations": len(convs), "invocations": sum(by.values()),
            "invocations_by_cell": dict(sorted(by.items()))}


def item_for_cell(name: str, rows: Sequence[dict], layout: str = "a", source: str = "A",
                  para: str = "t0") -> Item:
    fam_id, k, c = name.split("__")
    fam = next(r for r in rows if r["family_id"] == fam_id)
    return cell_item(fam, k, c, source, para).with_(
        item_id=f"{name}__{layout}__src{source}__{para}", layout=layout)
