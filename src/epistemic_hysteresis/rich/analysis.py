"""Pre-registered analysis of F2-HO-R sessions (offline).

PRIMARY metric: higher-order error rate on DEPTH-CERTIFIED probes (warrant: the
answer differs from the epistemic oracle's target), per conversation.
PRIMARY hysteresis contrast: paired Delta = e(delayed b) - e(early a) on
certified probes, over blocks (item, source, paraphrase); two-sided sign-flip
test + block bootstrap. Below the pre-registered N the result is descriptive.

Kept separate:
* warrant (oracle-relative correctness) vs cross-agent PREDICTION (X's answer
  about Y vs Y's own elicited answer in the same conversation; a warranted
  answer can mispredict, by design, when Y holds private information);
* observed history sensitivity (answers differ between a and b) vs sampling
  noise (same-history replicates) vs statistically supported hysteresis;
* the model's accuracy vs every baseline's accuracy on the SAME probes, and the
  model's agreement profile with each baseline (which strategy its answers
  resemble -- a behavioural description, not a claim about internal reasoning).
"""

from __future__ import annotations

import itertools
import statistics
from collections import defaultdict
from typing import Dict, List, Optional, Sequence

from ..eval.f2_analysis import bootstrap_ci, sign_flip_test
from .baselines import BASELINES

VALID = ("value", "unknown")


def _err_type(ans, target, row_ctx) -> Optional[str]:
    if ans == target:
        return None
    if ans == "UNKNOWN":
        return "AGNOSTIC"
    if ans == row_ctx["wrong"]:
        return "STALE"
    if ans == row_ctx["truth"]:
        return "OVER_ATTRIBUTION"
    if ans == row_ctx["distractor"]:
        return "DISTRACTOR"
    return "OTHER"


def _rate(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def conversation_metrics(s: dict) -> dict:
    v = [p for p in s["probes"] if p["parse_status"] in VALID]
    ho = [p for p in v if p["depth"] >= 2]
    cert = [p for p in ho if p["certifiable"]]
    by = {p["probe"]: p for p in v}
    preds = []
    for p in ho:
        if p["kind"] != "belief":
            continue
        other_key = p["probe"][1:]          # X·Y·... -> Y·...
        if other_key in by:
            preds.append(p["answer"] == by[other_key]["answer"])
    return {
        "primary_error_certified": _rate(p["answer"] != p["target"] for p in cert),
        "error_all_higher_order": _rate(p["answer"] != p["target"] for p in ho),
        "accuracy_by_depth": {d: _rate(p["answer"] == p["target"] for p in v if p["depth"] == d)
                              for d in (1, 2, 3)},
        "accuracy_by_kind": {k: _rate(p["answer"] == p["target"] for p in ho if p["kind"] == k)
                             for k in ("belief", "knowledge")},
        "cross_agent_prediction": _rate(preds),
        "error_types": dict(_count(_err_type(p["answer"], p["target"], s) for p in ho)),
        "invalid": len(s["probes"]) - len(v),
        "n_certified": len(cert),
    }


def _count(xs):
    c = defaultdict(int)
    for x in xs:
        if x:
            c[x] += 1
    return c


def baseline_comparison(sessions: Sequence[dict], certified_only: bool = True) -> dict:
    rows = [p for s in sessions for p in s["probes"]
            if p["parse_status"] in VALID and p["depth"] >= 2
            and (p["certifiable"] or not certified_only)]
    out = {"n_probes": len(rows), "model_accuracy": _rate(p["answer"] == p["target"] for p in rows)}
    for b in BASELINES:
        out[f"{b}_accuracy"] = _rate(p["baselines"][b] == p["target"] for p in rows)
        out[f"model_agrees_with_{b}"] = _rate(p["answer"] == p["baselines"][b] for p in rows)
    return out


def _block(s):
    return (s["item"], s["source"], s["para"])


def analyze(sessions: Sequence[dict], min_blocks_for_inference: int = 48) -> dict:
    convs = [{**s, "m": conversation_metrics(s)} for s in sessions]
    a = {(_block(c), c["replicate"]): c for c in convs if c["layout"] == "a"}
    b = {(_block(c), c["replicate"]): c for c in convs if c["layout"] == "b"}
    pairs = [(a[k], b[k]) for k in sorted(set(a) & set(b))]
    diffs = [y["m"]["primary_error_certified"] - x["m"]["primary_error_certified"]
             for x, y in pairs if x["m"]["primary_error_certified"] is not None
             and y["m"]["primary_error_certified"] is not None]

    def divergence(x, y):
        ax = {p["probe"]: p["answer"] for p in x["probes"] if p["parse_status"] in VALID}
        ay = {p["probe"]: p["answer"] for p in y["probes"] if p["parse_status"] in VALID}
        ks = set(ax) & set(ay)
        return sum(ax[k] != ay[k] for k in ks), len(ks)

    between = [divergence(x, y) for x, y in pairs]
    groups = defaultdict(list)
    for c in convs:
        groups[(_block(c), c["layout"])].append(c)
    retest = [divergence(x, y) for cs in groups.values() for x, y in itertools.combinations(cs, 2)]
    rate = lambda d: (sum(x for x, _ in d) / sum(n for _, n in d)) if sum(n for _, n in d) else None
    lo, hi = bootstrap_ci(diffs)
    return {
        "n_conversations": len(convs),
        "replicate_label": "unseeded (claude headless exposes no seed/temperature)",
        "descriptive_only": len(diffs) < min_blocks_for_inference,
        "pre_registered_min_blocks": min_blocks_for_inference,
        "per_conversation": {c["conversation"]: c["m"] for c in convs},
        "mean_primary_error_certified": _rate(c["m"]["primary_error_certified"] for c in convs
                                              if c["m"]["primary_error_certified"] is not None),
        "baselines_certified": baseline_comparison(sessions, True),
        "baselines_all_higher_order": baseline_comparison(sessions, False),
        "hysteresis": {
            "n_pairs": len(diffs),
            "mean_delta_error_b_minus_a": statistics.fmean(diffs) if diffs else None,
            "ci95_block_bootstrap": [lo, hi],
            "p_sign_flip_two_sided": sign_flip_test(diffs),
            "between_history_divergence": rate(between),
            "same_history_divergence": rate(retest),
            "excess_divergence": (rate(between) - rate(retest)
                                  if rate(between) is not None and rate(retest) is not None else None),
        },
    }
