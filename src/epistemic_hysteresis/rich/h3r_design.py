"""H3-R: a separately labelled, REDUCED confirmatory execution of the frozen H3 design.

The frozen full design (configs/h3_*.json, results/h3_manifest.json, daaf248) is
NOT changed. H3-R reuses, unchanged:
  * the 24 frozen families (oracle equivalence E1-E2, certified contrast E3,
    recorded depth certification E4, heuristic temptation E5), both name
    assignments, the asked probes at depths 1-3, the frozen prompts (every H3-R
    prompt hash is a frozen H3 manifest prompt hash);
  * the three arms S0, S0rep (exact repeat of o0 and oc) and PAER v1.0;
  * the frozen estimands, decision rules, margins and Holm correction
    (rich/h3_analysis.py) and the frozen run harness.
It differs only in SIZE (see ``DESIGN``): in the noncommutative member ``on`` only
the contrast probe (depth d*) is asked -- the only ``on`` probe any primary test
uses (H3b: T at d*; H3c: Q_nc at d*); the shallower ``on`` probes fed only the
secondary depth-localization check. Its calls are NEW: replicate ids
start at ``REP_BASE`` so that no H3-R observation can be confused or pooled with
a feasibility observation (replicates 0 and 100). The feasibility data are not
part of any H3-R confirmatory estimate.
"""

from __future__ import annotations

import random
from typing import List, Sequence

from . import h3_design as D

REP_BASE = 10                       # feasibility used replicate 0 (S0) and 100 (S0rep)
SEED = D.SEED + 3                   # own call order (the frozen full schedule uses D.SEED + 1)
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
