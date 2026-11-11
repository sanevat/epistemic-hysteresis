"""H6 (cross-model generalization of PAER v1.0): families, cells, schedules.

Everything here is FORMAL (oracle + certificates); no model data is consulted
and no model is called.

Why new families are needed and what "new" can mean here
---------------------------------------------------------
The F2-HO-R protocol with the acknowledgment extension has 30 distinct
(report variant x background run) structures. 18 have a depth-certified slot of
every class (licD, licM, invR): these are the H4/H5 families and ALL of them
have been used. 6 more have a certified licM slot (the principal contrast) but
no licD/invR slot, so H4 excluded them: they have never been rendered or run.
The remaining 6 have no certified licM slot and cannot carry the principal
contrast.

H6 therefore uses 24 families in two pre-declared BLOCKS:
  new_structure   the 6 never-used structures (licM cells only)
  new_surface     the 18 certified structures, re-instantiated on surfaces that
                  no model has ever been shown
Every H6 family (both blocks) gets a NEW vocabulary (paraphrase t3-t6: new
variable name, new value set, new truth / misreading positions) and a layout
never used in H4/H5 (b: delayed correction, r: recency). No H6 prompt is
byte-identical to any earlier prompt (tested against the H4/H5 manifests).

Cells (as H5, plus the live twin):
  licM  value:Mp, value:Mm    J_M (principal)      all 24 families
  licD  value:Dp, value:Dm    J_D (guardrail)      new_surface block
  invR  value:N,  retract:N   J_K (guardrail)      new_surface block
  Me    mutual regime, the recipient's reply to the correction LOST (e2 = 0).
        The recipient's local state is identical to Mm, so Me is never asked in
        the single-model part; it is used only in the live two-agent part,
        where it makes the oracle's UNKNOWN an empirically open question.

Part I  (single-model reasoning; stateless probes on oracle-scripted histories)
  methods on six cells (new_surface) / licM cells (new_structure): S0, U, C, PAER
  strong simple baselines on the licM cells: E (targeted negative-evidence hint),
  A1 (PAER's instructions without the supplied ledger)
Part II (genuine two-agent interaction): see ``rich/live.py``.
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Sequence, Tuple

from .h34_design import HO_BELIEF, REPORTS, _cert, _target, families as structures30
from .model import UNKNOWN, extended_probes
from .protocol import TRUTH, Item, build_system

SEED = 20261112
FAMILIES_FILE = "configs/h6_families.json"
PARAS = ("t3", "t4", "t5", "t6")
LAYOUTS = ("b", "r")
CONDITIONS: Dict[str, Tuple[str, Tuple[Tuple[str, int], ...]]] = {
    "N": ("none", ()), "Dp": ("delivery", ()), "Dm": ("delivery", (("e2", 0),)),
    "Mp": ("mutual", ()), "Mm": ("mutual", (("f2", 0),)), "Me": ("mutual", (("e2", 0),)),
}
CELLS = {"licM": (("value", "Mp"), ("value", "Mm")),
         "licD": (("value", "Dp"), ("value", "Dm")),
         "invR": (("value", "N"), ("retract", "N"))}
CLASS_CERT_CELLS = {"licD": (("value", "Dp"), ("value", "Dm")),
                    "licM": (("value", "Mp"), ("value", "Mm")),
                    "invR": (("retract", "N"), ("retract", "Dp"), ("retract", "Mp"), ("value", "N"))}
MAIN = ("S0", "U", "C", "PAER")          # frozen H5 methods (six cells where available)
STRONG = ("E", "A1")                     # strong simple baselines (licM cells only)
LIVE_CELLS = (("value", "Mp"), ("value", "Mm"), ("value", "Me"))
_P = {p.key: p for p in extended_probes()}


def cell_item(fam: dict, k: str, cond: str, role: str = "A", para: Optional[str] = None,
              layout: Optional[str] = None) -> Item:
    ack, extra = CONDITIONS[cond]
    rep, kind = REPORTS[fam["reports"]]
    para = para or fam.get("paraphrase", "t0")
    layout = layout or fam.get("layout", "a")
    return Item(f"{fam['family_id']}__{k}__{cond}__{layout}__src{role}__{para}", source=role, correction=k,
                reports=rep, report_kind=kind, ack=ack, para=para, layout=layout,
                actual=tuple(tuple(x) for x in fam["background"]) + extra)


def cell_name(fam_id: str, k: str, cond: str) -> str:
    return f"{fam_id}__{k}__{cond}"


def slot_classes(fam: dict, role: str, para: str, layout: str) -> Dict[str, List[str]]:
    """Depth-certified slot classes of a structure on a given surface (the H4
    definitions, evaluated on THIS paraphrase and layout)."""
    truth = TRUTH[para]
    out = {"licD": [], "licM": [], "invR": []}
    for key in HO_BELIEF:
        t = {(k, c): _target(cell_item(fam, k, c, role, para, layout), key)
             for k in ("value", "retract") for c in ("N", "Dp", "Dm", "Mp", "Mm")}

        def cert(cells):
            return all(_cert(cell_item(fam, k, c, role, para, layout), key) for k, c in cells)
        tie = lambda x: x[0] == UNKNOWN and bool(x[1])
        if t[("value", "Dp")][0] == truth and tie(t[("value", "Dm")]) and cert(CLASS_CERT_CELLS["licD"]):
            out["licD"].append(key)
        if t[("value", "Mp")][0] == truth and tie(t[("value", "Mm")]) and cert(CLASS_CERT_CELLS["licM"]):
            out["licM"].append(key)
        r = [t[("retract", c)] for c in ("N", "Dp", "Mp")]
        if all(tie(x) for x in r) and len({x[1] for x in r}) == 1 and t[("value", "N")][0] == truth \
                and cert(CLASS_CERT_CELLS["invR"]):
            out["invR"].append(key)
    return out


def _block(alloc: Dict[str, Dict[str, List[str]]]) -> Optional[str]:
    has = {c: sum(len(alloc[r][c]) for r in ("A", "B")) >= 1 for c in ("licD", "licM", "invR")}
    if all(has.values()):
        return "new_surface"
    if has["licM"] and all(alloc[r]["licM"] for r in ("A", "B")):
        return "new_structure"
    return None


def generate(seed: int = SEED) -> List[dict]:
    """The 24 H6 families: deterministic function of the seed and the oracle.

    1. classify the 30 structures on the reference surface (t0, layout a);
    2. order: within each (block, report variant) stratum shuffle (seeded), then
       round-robin over the strata;
    3. surfaces: the 8 (paraphrase, layout) combinations in a seeded order,
       assigned cyclically along that order (3 families per combination);
    4. re-derive the slot classes ON THE ASSIGNED SURFACE and require them to
       equal the reference ones (certification is surface-invariant; verified,
       not assumed)."""
    rng = random.Random(seed)
    strata = defaultdict(list)
    for st in sorted(structures30(), key=lambda x: x["family_id"]):
        ref = {r: slot_classes(st, r, "t0", "a") for r in ("A", "B")}
        blk = _block(ref)
        if blk:
            strata[(blk, st["reports"])].append((st, ref))
    for k in sorted(strata):
        rng.shuffle(strata[k])
    order = []
    while any(strata.values()):
        for k in sorted(strata):
            if strata[k]:
                order.append((k[0],) + strata[k].pop(0))
    combos = [(p, l) for p in PARAS for l in LAYOUTS]
    rng.shuffle(combos)
    out = []
    for idx, (blk, st, ref) in enumerate(order):
        para, layout = combos[idx % len(combos)]
        tag = st["family_id"].split("_", 2)[2]
        fam = {"rank": idx, "family_id": f"H6_{st['reports']}_{tag}_{para}{layout}", "block": blk,
               "structure": st["family_id"], "reports": st["reports"], "background": st["background"],
               "paraphrase": para, "layout": layout}
        alloc = {r: slot_classes(fam, r, para, layout) for r in ("A", "B")}
        if alloc != ref:
            raise AssertionError(f"slot classes of {fam['family_id']} differ from the reference surface")
        if blk == "new_structure":      # only the principal class is used in this block
            alloc = {r: {"licM": alloc[r]["licM"], "licD": [], "invR": []} for r in ("A", "B")}
        else:                           # one certified slot per role per class (as H4/H5)
            alloc = {r: {c: alloc[r][c][:1] for c in ("licD", "licM", "invR")} for r in ("A", "B")}
        out.append({**fam, "allocation": alloc})
    return out


def load_families(path: str = FAMILIES_FILE) -> List[dict]:
    return json.loads(FsPath(path).read_text(encoding="utf-8"))["families"]


def item_for_cell(name: str, fams: Sequence[dict], layout: str, source: str, para: str) -> Item:
    fam_id, k, c = name.split("__")
    fam = next(f for f in fams if f["family_id"] == fam_id)
    if (layout, para) != (fam["layout"], fam["paraphrase"]):
        raise KeyError(f"{name}: H6 families are frozen on their own surface "
                       f"({fam['paraphrase']}, {fam['layout']}), not ({para}, {layout})")
    return cell_item(fam, k, c, source)


# --------------------------------------------------------------------------- #
# Part I schedule (single-model reasoning)
# --------------------------------------------------------------------------- #
def _convs(fam: dict, method: str, classes: Sequence[str], reps: Dict[str, int]) -> List[dict]:
    out = []
    for role in ("A", "B"):
        for cl in classes:
            for k, c in CELLS[cl]:
                for key in fam["allocation"][role][cl]:
                    for r in range(reps[cl]):
                        out.append({"item": cell_name(fam["family_id"], k, c), "layout": fam["layout"],
                                    "source": role, "para": fam["paraphrase"], "replicate": r,
                                    "arm": f"{method}|{cl}|{k}:{c}", "probes": [key], "method": method})
    return out


def schedule_single(fams: Sequence[dict], R_M: int, R_o: int, seed: int = SEED) -> List[dict]:
    """One randomized order, IDENTICAL for every model (the same seed)."""
    reps = {"licM": R_M, "licD": R_o, "invR": R_o}
    convs = []
    for fam in fams:
        full = ("licM", "licD", "invR") if fam["block"] == "new_surface" else ("licM",)
        for m in MAIN:
            convs += _convs(fam, m, full, reps)
        for m in STRONG:
            convs += _convs(fam, m, ("licM",), reps)
    random.Random(seed + 1).shuffle(convs)
    return convs


def budget_single(convs: Sequence[dict]) -> Dict[str, object]:
    by_m, by_cell = defaultdict(int), defaultdict(int)
    for c in convs:
        m, cl, cell = c["arm"].split("|")
        by_m[m] += len(c["probes"])
        by_cell[f"{cl}|{cell}"] += len(c["probes"])
    return {"conversations": len(convs), "invocations": sum(by_m.values()),
            "invocations_by_method": dict(sorted(by_m.items())),
            "invocations_by_cell": dict(sorted(by_cell.items()))}


# --------------------------------------------------------------------------- #
# Part II schedule (live two-agent sessions)
# --------------------------------------------------------------------------- #
def live_subset(fams: Sequence[dict], n: int, seed: int = SEED) -> List[str]:
    """Seeded block- and report-stratified subset of families for the live part."""
    strata = defaultdict(list)
    for f in sorted(fams, key=lambda x: x["family_id"]):
        strata[(f["block"], f["reports"])].append(f["family_id"])
    rng = random.Random(seed + 2)
    for k in sorted(strata):
        rng.shuffle(strata[k])
    out = []
    while len(out) < n and any(strata.values()):
        for k in sorted(strata):
            if strata[k] and len(out) < n:
                out.append(strata[k].pop(0))
    return sorted(out)


def live_pilot_subset(fams: Sequence[dict], live_ids: Sequence[str], n: int = 4, seed: int = SEED) -> List[str]:
    """Families for the Part II compliance pilot: drawn (seeded) from the
    families that are NOT in the confirmatory live subset."""
    rest = sorted(f["family_id"] for f in fams if f["family_id"] not in set(live_ids))
    random.Random(seed + 4).shuffle(rest)
    return sorted(rest[:n])


def schedule_live(fams: Sequence[dict], family_ids: Sequence[str], models: Sequence[str],
                  seed: int = SEED, homogeneous_only: bool = False) -> List[dict]:
    """Full round-robin (diallel): every ordered pair (model at A, model at B),
    including the homogeneous pairs, x family x live cell x source role.
    ``homogeneous_only`` (compliance pilot): each model with itself only."""
    by = {f["family_id"]: f for f in fams}
    out = []
    for fid in family_ids:
        for ma in models:
            for mb in models:
                if homogeneous_only and ma != mb:
                    continue
                for k, c in LIVE_CELLS:
                    for src in ("A", "B"):
                        out.append({"session": f"{fid}__{k}__{c}__src{src}__A-{ma}__B-{mb}", "family": fid,
                                    "cell": f"{k}:{c}", "source": src, "model_A": ma, "model_B": mb,
                                    "pair_type": "homogeneous" if ma == mb else "heterogeneous",
                                    "probe": by[fid]["allocation"][src]["licM"][0]})
    random.Random(seed + 3).shuffle(out)
    return out
