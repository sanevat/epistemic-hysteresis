"""Supplementary DESCRIPTIVE outputs for the held-out evaluation.

Written while the held-out main run was executing, before its results were
seen, to provide outputs the authorization requests that the frozen
pre-registered report (heldout_report.py) does not print verbatim: exact
counts/denominators, overall accuracy on ALL questions, conversation-cluster CIs
alongside item-cluster CIs, and a complete error taxonomy. It introduces no new
inferential test and does not change the pre-registered criterion.
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Dict, List, Sequence

from .heldout_report import _rows

VALID = ("value", "unknown")


def _counts(rows, pred, field="target"):
    rs = [r for r in rows if r["valid"] and pred(r)]
    return sum(r["answer"] == r[field] for r in rs), len(rs)


def _boot(rows, pred, unit: str, n_boot=4000, seed=1):
    keys = sorted({r[unit] for r in rows})
    by = defaultdict(list)
    for r in rows:
        by[r[unit]].append(r)
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        sample = [x for _ in keys for x in by[rng.choice(keys)]]
        h, n = _counts(sample, pred)
        if n:
            vals.append(h / n)
    vals.sort()
    return [vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]] if vals else [None, None]


def supplement(sessions: Sequence[dict]) -> dict:
    rows = _rows(sessions)
    cert = lambda r: r["depth"] >= 2 and r["certifiable"]
    specs = {
        "all_questions": lambda r: True,
        "certified_higher_order": cert,
        "order1": lambda r: r["depth"] == 1, "order2": lambda r: r["depth"] == 2,
        "order3": lambda r: r["depth"] == 3,
        "order1_belief": lambda r: r["depth"] == 1 and r["kind"] == "belief",
        "order1_knowledge": lambda r: r["depth"] == 1 and r["kind"] == "knowledge",
        "order2_belief": lambda r: r["depth"] == 2 and r["kind"] == "belief",
        "order2_knowledge": lambda r: r["depth"] == 2 and r["kind"] == "knowledge",
        "order3_belief": lambda r: r["depth"] == 3 and r["kind"] == "belief",
        "order3_knowledge": lambda r: r["depth"] == 3 and r["kind"] == "knowledge",
        "belief_all": lambda r: r["kind"] == "belief", "knowledge_all": lambda r: r["kind"] == "knowledge",
        "tie_unknown_required_higher_order": lambda r: r["depth"] >= 2 and r["tie"]["unknown_due_to_tie"],
        "tie_unknown_required_belief": lambda r: r["depth"] >= 2 and r["kind"] == "belief"
        and r["tie"]["unknown_due_to_tie"],
        "tie_unknown_required_knowledge": lambda r: r["depth"] >= 2 and r["kind"] == "knowledge"
        and r["tie"]["unknown_due_to_tie"],
        "certified_shallower_wrong": lambda r: cert(r) and r["truncation_gives_target"] is False,
        "certified_shallower_coincides": lambda r: cert(r) and r["truncation_gives_target"] is True,
        "uncertified_higher_order": lambda r: r["depth"] >= 2 and not r["certifiable"],
    }
    out: Dict[str, object] = {}
    for name, pred in specs.items():
        h, n = _counts(rows, pred)
        out[name] = {"correct": h, "n": n, "accuracy": (h / n) if n else None,
                     "ci95_item": _boot(rows, pred, "item"),
                     "ci95_conversation": _boot(rows, pred, "conversation")}
    # error taxonomy (all questions)
    tax = defaultdict(int)
    detail: List[str] = []
    for r in rows:
        if not r["valid"]:
            tax["INVALID (parse/transport)"] += 1
            continue
        if r["answer"] == r["target"]:
            continue
        a, t = r["answer"], r["target"]
        s = next(x for x in sessions if x["conversation"] == r["conversation"])
        kind = ("AGNOSTIC (UNKNOWN where a value is warranted)" if a == "UNKNOWN" else
                "STALE (misinformation value)" if a == s["wrong"] else
                "OVER_ATTRIBUTION (truth where not warranted)" if a == s["truth"] else
                "DISTRACTOR (never-evidenced value)" if a == s["distractor"] else "OTHER")
        origin = ("tie-UNKNOWN" if r["tie"]["unknown_due_to_tie"] else
                  "nested-UNKNOWN" if r["tie"]["unknown_nested"] else "value target")
        tax[f"{kind} | target {origin} | {r['kind']} order {r['depth']}"] += 1
        detail.append(f"{r['item']} src{r['source']} {r['probe']}: answered {a}, target {t} "
                      f"({origin}; certified={r['certifiable']}; veridical={r['veridical']})")
    out["error_taxonomy"] = dict(sorted(tax.items(), key=lambda kv: -kv[1]))
    out["error_list"] = detail
    pr = [r for r in rows if r["valid"] and r["prediction_target"] is not None]
    out["behavioural_prediction"] = {"agree": sum(r["answer"] == r["prediction_target"] for r in pr),
                                     "n": len(pr)}
    h, n = _counts(rows, lambda r: r["depth"] >= 2, "veridical")
    out["veridical_higher_order"] = {"correct": h, "n": n}
    return out
