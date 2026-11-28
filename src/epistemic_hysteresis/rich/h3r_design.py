"""H3-R"""

from __future__ import annotations

import random
from typing import List, Sequence

from . import h3_design as D

REP_BASE = 10
SEED = D.SEED + 3
DESIGN = {"label": "H3-R", "F": 24, "R": 2, "on_probes": "contrast"}   # see docs/h3r_execution_plan.md


def probes_for(fam: dict, source: str, member: str, on_probes: str) -> List[str]:
    if member == "on" and on_probes == "contrast":
        return [fam["contrast_probe_by_source"][source]]
    return list(fam["probes_by_source"][source])


def schedule(fams: Sequence[dict], R: int = DESIGN["R"], on_probes: str = DESIGN["on_probes"],
             seed: int = SEED) -> List[dict]:
    convs = []
    for fam in fams:
        for source in "AB":
            for label, method, members, off in D.ARMS:
                for m in members:
                    for r in range(R):
                        convs.append({"item": f"{fam['family_id']}__{m}", "layout": fam["orders"][m],
                                      "source": source, "para": fam["paraphrase"],
                                      "replicate": REP_BASE + r + off, "arm": label, "method": method,
                                      "probes": probes_for(fam, source, m, on_probes)})
    random.Random(seed).shuffle(convs)
    return convs


def is_h3r_replicate(rep: int) -> bool:
    return REP_BASE <= rep % D.REPEAT_OFFSET < REP_BASE + 50
