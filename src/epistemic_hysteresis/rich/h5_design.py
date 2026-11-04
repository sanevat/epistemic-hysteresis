"""H5 (PAER) evaluation design: family-level dev/test split, cells, schedule.

Families, slots and cells are the frozen H4 ones (``configs/h3_h4_items.json``);
oracle targets, certificates and slot classes are unchanged. Only the prompting
METHOD varies (``rich/paer.py``).

Split (formal, seeded, done once and frozen): within each report variant
(none / value / flag; 6 families each), 2 families are drawn for DEVELOPMENT and
4 are kept for the confirmatory TEST (6 dev / 12 test). PAER may be revised at
most once, using dev data only, under the pre-registered revision rule; test
families are never used for development.

Cells per family (one certified slot per role per class):
  licM  value:Mp, value:Mm    J_M (principal)
  licD  value:Dp, value:Dm    J_D (monitored)
  invR  value:N,  retract:N   J_K (monitored)

Stage A (development, dev families): methods U, C, PAER (S0 on these exact
prompts exists from H4); licM cells with R_dev_M replicates, licD/invR with R_dev_o.
Stage B (confirmatory, test families, one randomized contemporaneous order):
methods S0, U, C, PAER on all six cells (R_M on licM, R_o on licD/invR) and the
ablations A1-A4 on the licM cells (R_M).
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

from .h34_design import cell_name

SEED = 20261108
MAIN = ("S0", "U", "C", "PAER")
ABLATIONS = ("A1", "A2", "A3", "A4")
DEV_METHODS = ("U", "C", "PAER")
CELLS = {"licM": (("value", "Mp"), ("value", "Mm")),
         "licD": (("value", "Dp"), ("value", "Dm")),
         "invR": (("value", "N"), ("retract", "N"))}


def split(fams: Sequence[dict], seed: int = SEED, n_dev_per_stratum: int = 2) -> Dict[str, List[str]]:
    strata = defaultdict(list)
    for f in sorted(fams, key=lambda x: x["family_id"]):
        strata[f["reports"]].append(f["family_id"])
    rng = random.Random(seed)
    dev, test = [], []
    for k in sorted(strata):
        ids = list(strata[k])
        rng.shuffle(ids)
        dev += sorted(ids[:n_dev_per_stratum])
        test += sorted(ids[n_dev_per_stratum:])
    return {"dev": dev, "test": test}


def _convs(fam: dict, method: str, classes: Sequence[str], reps: Dict[str, int]) -> List[dict]:
    out = []
    for role in ("A", "B"):
        for cl in classes:
            for k, c in CELLS[cl]:
                for key in fam["allocation"][role][cl]:
                    for r in range(reps[cl]):
                        out.append({"item": cell_name(fam["family_id"], k, c), "layout": "a", "source": role,
                                    "para": fam["paraphrase"], "replicate": r, "arm": f"{method}|{cl}|{k}:{c}",
                                    "probes": [key], "method": method})
    return out


def schedule(fams: Sequence[dict], ids: Sequence[str], stage: str, R_M: int, R_o: int,
             seed: int = SEED) -> List[dict]:
    by = {f["family_id"]: f for f in fams}
    reps = {"licM": R_M, "licD": R_o, "invR": R_o}
    convs = []
    for fid in ids:
        fam = by[fid]
        if stage == "dev":
            for m in DEV_METHODS:
                convs += _convs(fam, m, ("licM", "licD", "invR"), reps)
        else:
            for m in MAIN:
                convs += _convs(fam, m, ("licM", "licD", "invR"), reps)
            for m in ABLATIONS:
                convs += _convs(fam, m, ("licM",), reps)
    random.Random(seed + (1 if stage == "dev" else 2)).shuffle(convs)
    return convs


def budget(convs: Sequence[dict]) -> Dict[str, object]:
    by_m, by_cell = defaultdict(int), defaultdict(int)
    for c in convs:
        m, cl, cell = c["arm"].split("|")
        by_m[m] += len(c["probes"])
        by_cell[f"{cl}|{cell}"] += len(c["probes"])
    return {"conversations": len(convs), "invocations": sum(by_m.values()),
            "invocations_by_method": dict(sorted(by_m.items())),
            "invocations_by_cell": dict(sorted(by_cell.items()))}


def invocations(n_fam: int, stage: str, R_M: int, R_o: int) -> int:
    """Per family and method: licM 4 slot-cells, licD 4, invR 4 (2 roles x 2 cells)."""
    if stage == "dev":
        return n_fam * len(DEV_METHODS) * (4 * R_M + 8 * R_o)
    return n_fam * (len(MAIN) * (4 * R_M + 8 * R_o) + len(ABLATIONS) * 4 * R_M)
