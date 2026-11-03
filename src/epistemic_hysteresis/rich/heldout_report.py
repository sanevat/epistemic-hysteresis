"""Held-out generalization report for F2-HO-R (analysis fixed before any
held-out model observation; see docs/f2r_heldout_stability_prereg.md).

Clustering: the 12 held-out ITEMS are the independent units (each item is run
in both role assignments; the two conversations share a scenario and are not
independent). All CIs are item-cluster bootstrap intervals; model-vs-baseline
differences also get an exact two-sided sign-flip test over the 12 per-item
differences. Conversation-level summaries are reported only descriptively.

Three quantities are kept apart:
* warrant      answer == oracle target (justified given the agent's information)
* veridical    answer == the ACTUAL state the question is about (e.g. for X.Y,
               what Y actually believes) -- a warranted answer can be non-veridical
* prediction   X's answer about Y == Y's own elicited answer in the same
               conversation (behavioural prediction of the model by itself)
"""

from __future__ import annotations

import itertools
import random
import statistics
from collections import defaultdict
from typing import Callable, Dict, List, Optional, Sequence

from .heldout import apply_mixture, resolve_item
from .model import PROBE_SETS
from .ties import tie_record

VALID = ("value", "unknown")


def _rows(sessions: Sequence[dict]) -> List[dict]:
    probes = {p.key: p for ps in PROBE_SETS.values() for p in ps()}
    out = []
    for s in sessions:
        item = resolve_item(s["item"], s["layout"], s["source"], s["para"])
        by_key = {p["probe"]: p for p in s["probes"]}
        for p in s["probes"]:
            pr = probes[p["probe"]]
            tie = tie_record(item, pr)
            trunc = None
            if pr.depth >= 2:
                from .protocol import build_system
                sys, i = build_system(item)
                trunc = sys.value(i, pr.ops[:-1]) == p["target"]
            other = p["probe"][1:] if p["kind"] == "belief" and p["depth"] >= 2 else None
            out.append({**p, "item": s["item"], "source": s["source"],
                        "conversation": s["conversation"], "valid": p["parse_status"] in VALID,
                        "role": "source" if p["agent"] == s["source"] else "recipient",
                        "answers": p["baselines"], "tie": tie, "truncation_gives_target": trunc,
                        "prediction_target": by_key[other]["answer"] if other in by_key else None})
    return out


def _acc(rows, pred=lambda r: True, field="target", who="model", rule=None):
    rs = [r for r in rows if r["valid"] and pred(r)]
    if not rs:
        return None, 0
    if who == "model":
        hits = sum(r["answer"] == r[field] for r in rs)
    elif who == "transfer":
        hits = sum(apply_mixture(rule, r) == r["target"] for r in rs)
    else:
        hits = sum(r["baselines"][who] == r["target"] for r in rs)
    return hits / len(rs), len(rs)


def _item_boot(rows, stat: Callable[[List[dict]], Optional[float]], n_boot=4000, seed=0):
    items = sorted({r["item"] for r in rows})
    by = defaultdict(list)
    for r in rows:
        by[r["item"]].append(r)
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        sample = [x for _ in items for x in by[rng.choice(items)]]
        v = stat(sample)
        if v is not None:
            vals.append(v)
    vals.sort()
    return [vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]] if vals else [None, None]


def _sign_flip_exact(diffs: Sequence[float]) -> Optional[float]:
    d = [x for x in diffs if x is not None]
    if not d:
        return None
    obs = abs(statistics.fmean(d))
    hits = total = 0
    for signs in itertools.product((1, -1), repeat=len(d)):
        total += 1
        hits += abs(statistics.fmean(s * x for s, x in zip(signs, d))) >= obs - 1e-12
    return hits / total


def report(sessions: Sequence[dict], frozen: dict) -> dict:
    rows = _rows(sessions)
    out: Dict[str, object] = {"n_items": len({r["item"] for r in rows}),
                              "n_conversations": len(sessions), "n_probes": len(rows),
                              "cluster_unit": "item"}

    def metric(name, pred, field="target"):
        acc, n = _acc(rows, pred, field)
        out[name] = {"accuracy": acc, "n": n,
                     "ci95_item_cluster": _item_boot(rows, lambda rs: _acc(rs, pred, field)[0])}

    for d in (1, 2, 3):
        metric(f"order{d}_belief", lambda r, d=d: r["depth"] == d and r["kind"] == "belief")
        metric(f"order{d}_knowledge", lambda r, d=d: r["depth"] == d and r["kind"] == "knowledge")
    cert = lambda r: r["depth"] >= 2 and r["certifiable"]
    metric("certified_effective_depth_PRIMARY", cert)
    metric("explanation_tie_probes", lambda r: r["depth"] >= 2 and r["tie"]["unknown_due_to_tie"])
    metric("explanation_tie_belief_probes",
           lambda r: r["depth"] >= 2 and r["kind"] == "belief" and r["tie"]["unknown_due_to_tie"])
    metric("certified_shallower_answer_wrong", lambda r: cert(r) and r["truncation_gives_target"] is False)
    metric("warrant_higher_order", lambda r: r["depth"] >= 2)
    metric("veridical_higher_order", lambda r: r["depth"] >= 2, field="veridical")
    pr = [r for r in rows if r["valid"] and r["prediction_target"] is not None]
    out["behavioural_prediction"] = {
        "accuracy": (sum(r["answer"] == r["prediction_target"] for r in pr) / len(pr)) if pr else None,
        "n": len(pr), "note": "X's answer about Y vs Y's own elicited answer (same conversation)"}

    # comparisons on certified probes, paired per item
    comps = {"latest_message": "latest_message", "flat_commitment": "flat_commitment",
             "first_order_tracking": "first_order_tracking",
             "best_individual_shallow": frozen["best_individual_shallow_baseline"]["name"],
             "recursive_symbolic_oracle": "epistemic_oracle"}
    rule = frozen["predefined_combined_baseline_transfer"]["rule"]
    crs = [r for r in rows if r["valid"] and cert(r)]
    items = sorted({r["item"] for r in crs})

    def per_item_diff(who):
        diffs = []
        for it in items:
            rs = [r for r in crs if r["item"] == it]
            m = _acc(rs)[0]
            b = _acc(rs, who="transfer", rule=rule)[0] if who == "transfer" else _acc(rs, who=who)[0]
            diffs.append(None if m is None or b is None else m - b)
        return diffs

    comp_out = {}
    for label, who in list(comps.items()) + [("predefined_combined_transfer", "transfer")]:
        b_acc = (_acc(crs, who="transfer", rule=rule)[0] if who == "transfer" else _acc(crs, who=who)[0])
        diffs = per_item_diff(who)
        stat = (lambda rs, who=who: (_acc(rs)[0] - (_acc(rs, who="transfer", rule=rule)[0]
                                                    if who == "transfer" else _acc(rs, who=who)[0]))
                if rs else None)
        comp_out[label] = {"baseline": who, "baseline_accuracy": b_acc,
                           "model_minus_baseline": (_acc(crs)[0] - b_acc) if crs else None,
                           "ci95_item_cluster": _item_boot(crs, stat),
                           "exact_sign_flip_p_items": _sign_flip_exact(diffs),
                           "per_item_differences": dict(zip(items, diffs))}
    out["comparisons_certified"] = comp_out
    ub = frozen["post_hoc_upper_bounds"]["best_mixture_by_kind_depth"]
    m, _ = _acc(crs)
    lo = out["certified_effective_depth_PRIMARY"]["ci95_item_cluster"][0]
    out["pre_registered_criterion"] = {
        "statement": "certified accuracy item-cluster CI lower bound > held-out post-hoc best "
                     "shallow mixture (kind x depth)",
        "threshold": ub, "model_accuracy": m, "ci_lower": lo,
        "met": (lo is not None and lo > ub)}
    out["per_item"] = {it: {"certified_accuracy": _acc([r for r in crs if r["item"] == it])[0],
                            "failures": [f"src{r['source']}:{r['probe']} {r['answer']} (target {r['target']})"
                                         for r in rows if r["item"] == it and r["valid"]
                                         and r["answer"] != r["target"]]}
                       for it in sorted({r["item"] for r in rows})}
    tie_rows = [r for r in rows if r["valid"] and r["depth"] >= 2 and r["kind"] == "belief"]
    out["tie_secondary"] = {
        "tie_unknown_belief": _acc(tie_rows, lambda r: r["tie"]["unknown_due_to_tie"]),
        "non_tie_belief": _acc(tie_rows, lambda r: not r["tie"]["unknown_due_to_tie"]),
        "concrete_value_when_tie_requires_unknown": sum(
            r["answer"] != "UNKNOWN" for r in tie_rows if r["tie"]["unknown_due_to_tie"]),
        "n_tie_unknown_belief": sum(r["tie"]["unknown_due_to_tie"] for r in tie_rows)}
    out["parse"] = {"failures": sum(r["parse_status"] == "parse_failure" for r in rows),
                    "errors": sum(r["parse_status"] == "error" for r in rows)}
    from .pilot_report import instability
    out["mirror_and_coherence"] = instability(sessions)
    return out
