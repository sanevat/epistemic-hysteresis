"""Held-out evaluation set for F2-HO-R: reproducible draw, registry, and
baselines frozen BEFORE any held-out model observation.

Draw procedure (the one used to create configs/f2r_heldout_proposal.json):
  1. candidate pool = ``selection.candidate_items()`` (144 items: actual runs x
     protocol variants in which both agents believe the truth) MINUS the 8
     frozen pilot items (matched by protocol variant + actual hidden run) -> 136;
  2. strata = (correction, report kind or "none"); 6 strata;
  3. ``random.Random(20261103)``; for each stratum in sorted order, sample 2
     items from the stratum sorted by item_id.
``heldout_draw()`` re-implements this and must reproduce the committed set
exactly (tested), which shows the set is a deterministic function of the
stated procedure -- no discretionary choice of items was possible.
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Tuple

from .protocol import Item, build_system

PROPOSAL = "configs/f2r_heldout_proposal.json"
SEED = 20261103


def _frozen_keys() -> set:
    from .items import SELECTED, selected_item
    keys = set()
    for n in SELECTED:
        it = selected_item(n)
        s, i = build_system(it)
        keys.add((it.correction, it.reports, it.report_kind, s.runs[i].hidden))
    return keys


def heldout_draw(seed: int = SEED, per_stratum: int = 2) -> Tuple[List[Item], int]:
    from .selection import candidate_items
    frozen = _frozen_keys()
    pool = []
    for it in candidate_items():
        s, i = build_system(it)
        if (it.correction, it.reports, it.report_kind, s.runs[i].hidden) not in frozen:
            pool.append(it)
    strata = defaultdict(list)
    for it in pool:
        strata[(it.correction, "none" if not it.reports else it.report_kind)].append(it)
    rng = random.Random(seed)
    draw = []
    for key in sorted(strata):
        draw += rng.sample(sorted(strata[key], key=lambda x: x.item_id), per_stratum)
    return draw, len(pool)


def load_heldout(path: str = PROPOSAL) -> Dict[str, Item]:
    spec = json.loads(FsPath(path).read_text(encoding="utf-8"))
    return {d["item_id"]: Item(d["item_id"], correction=d["correction"], reports=d["reports"],
                               report_kind=d["report_kind"],
                               actual=tuple(tuple(x) for x in d["actual"]))
            for d in spec["items"]}


def resolve_item(name: str, layout: str = "a", source: str = "A", para: str = "t0") -> Item:
    """Frozen pilot items by SELECTED name, held-out items by candidate id."""
    from .items import SELECTED, selected_item
    if name in SELECTED:
        return selected_item(name, layout, source, para)
    ho = load_heldout()
    if name not in ho:
        h1 = FsPath("configs/h1_h2_items.json")   # frozen H1/H2 allocation (candidate ids)
        if h1.exists():
            from .h1_design import item_from_row
            rows = {r["item_id"]: r for r in json.loads(h1.read_text(encoding="utf-8"))["items"]}
            if name in rows:
                base = item_from_row(rows[name])
                return base.with_(item_id=f"{name}__{layout}__src{source}__{para}", layout=layout,
                                  source=source, para=para)
        h34 = FsPath("configs/h3_h4_items.json")   # frozen H3/H4 families (cell names)
        if name.startswith("H34_") and h34.exists():
            from .h34_design import item_for_cell
            return item_for_cell(name, json.loads(h34.read_text(encoding="utf-8"))["families"],
                                 layout, source, para)
        h6 = FsPath("configs/h6_families.json")    # frozen H6 families (cell names, own surface)
        if name.startswith("H6_") and h6.exists():
            from .h6_design import item_for_cell as h6_item, load_families
            return h6_item(name, load_families(str(h6)), layout, source, para)
        h8 = FsPath("configs/h8_families.json")    # frozen H8 families (depth ladder, own surface)
        if name.startswith("H8_") and h8.exists():
            from .h8_design import item_for_cell as h8_item
            return h8_item(name, layout, source, para, str(h8))
        raise KeyError(f"unknown F2-HO-R item {name!r}")
    base = ho[name]
    return base.with_(item_id=f"{name}__{layout}__src{source}__{para}", layout=layout,
                      source=source, para=para)


# --------------------------------------------------------------------------- #
# Baselines frozen before the held-out run
# --------------------------------------------------------------------------- #
def _rows(items: List[Item], para: str = "t0") -> List[dict]:
    from .selection import item_rows
    out = []
    for it in items:
        for src in ("A", "B"):
            out += item_rows(it.with_(source=src, para=para))
    return out


def fit_transfer_mixture(train_rows: List[dict]) -> Dict[str, str]:
    """For each (kind, depth), the single listed shallow baseline with the
    highest accuracy on the TRAINING rows (certified probes). Fixed rule,
    applied unchanged to held-out rows."""
    from .selection import SHALLOW
    groups = defaultdict(list)
    for r in train_rows:
        if r["certifiable"]:
            groups[(r["kind"], r["depth"])].append(r)
    rule = {}
    for (kind, depth), rs in sorted(groups.items()):
        rule[f"{kind}/{depth}"] = max(SHALLOW, key=lambda b: (sum(r["answers"][b] == r["target"]
                                                                  for r in rs), b))
    return rule


def apply_mixture(rule: Dict[str, str], row: dict) -> str:
    return row["answers"][rule[f"{row['kind']}/{row['depth']}"]]


def frozen_baselines(para: str = "t0") -> dict:
    """Everything the held-out model results will be compared against,
    computed from targets and baselines only (no model data)."""
    from .selection import SHALLOW, candidate_items, set_scores
    ho = list(load_heldout().values())
    ho_keys = {(it.correction, it.reports, it.report_kind,
                build_system(it)[0].runs[build_system(it)[1]].hidden) for it in ho}
    train = []
    for it in candidate_items():
        s, i = build_system(it)
        if (it.correction, it.reports, it.report_kind, s.runs[i].hidden) not in ho_keys:
            train.append(it)
    train_rows = _rows(train, para)
    rule = fit_transfer_mixture(train_rows)
    ho_rows = _rows(ho, para)
    cert = [r for r in ho_rows if r["certifiable"]]
    scores = set_scores(cert)
    single = {b: scores[b] for b in SHALLOW}
    best_single = max(single, key=lambda b: (single[b], b))
    transfer_acc = sum(apply_mixture(rule, r) == r["target"] for r in cert) / len(cert)
    return {
        "heldout_items": [it.item_id for it in ho], "training_items_for_transfer_rule": len(train),
        "certified_probes": len(cert), "higher_order_probes": len(ho_rows),
        "single_baseline_accuracy_certified": single,
        "best_individual_shallow_baseline": {"name": best_single, "accuracy": single[best_single]},
        "predefined_combined_baseline_transfer": {"rule": rule, "accuracy": transfer_acc,
                                                  "fitted_on": "candidate pool minus held-out"},
        "post_hoc_upper_bounds": {k: scores[k] for k in
                                  ("probe_position_majority", "role_position_majority",
                                   "best_mixture_by_kind", "best_mixture_by_kind_depth")},
        "named": {b: single[b] for b in ("latest_message", "flat_commitment", "legacy_bookkeeping",
                                         "first_order_tracking")},
    }
