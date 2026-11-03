"""Sampling-noise calibration for the H1/H2 timing experiment (offline).

Estimates, from the EXISTING Claude Sonnet records only (frozen pilot run 0,
exact-repeat run 1, held-out), the quantities the power simulation needs:

* error rate on tie-UNKNOWN belief questions (the primary class);
* same-history disagreement on that class, and the disagreement expected if
  responses were independent Bernoulli draws with the observed error rate;
* between-probe-position heterogeneity (method of moments from the two
  same-history runs);
* between-item heterogeneity (method of moments across items);
* error rates of the secondary classes (first-order, non-tie belief,
  knowledge) and the overall exact-repeat disagreement.

Probability-scale method-of-moments estimates are crude with 8-20 items; the
power analysis therefore uses them as a central scenario and brackets them.
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path as FsPath
from typing import Dict, List

from .heldout import resolve_item
from .model import PROBE_SETS
from .ties import tie_record

PILOT = ["results/f2r_pilot160_smoke_sessions.jsonl", "results/f2r_pilot160_main_sessions.jsonl"]
REPEAT = ["results/f2r_stability_smoke_GUARDCHECK_sessions.jsonl", "results/f2r_stability_main_sessions.jsonl"]
HELDOUT = ["results/f2r_heldout_smoke_sessions.jsonl", "results/f2r_heldout_main_sessions.jsonl"]


def _load(paths):
    out = []
    for p in paths:
        if FsPath(p).exists():
            out += [json.loads(l) for l in FsPath(p).read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def responses() -> List[dict]:
    probes = {p.key: p for ps in PROBE_SETS.values() for p in ps()}
    rows = []
    for source, run, paths in (("pilot", 0, PILOT), ("pilot", 1, REPEAT), ("heldout", 0, HELDOUT)):
        for s in _load(paths):
            item = resolve_item(s["item"], s["layout"], s["source"], s["para"])
            for p in s["probes"]:
                if p["parse_status"] not in ("value", "unknown"):
                    continue
                pr = probes[p["probe"]]
                t = tie_record(item, pr)
                cls = ("first_order" if pr.depth == 1 else
                       "tie_belief" if (t["unknown_due_to_tie"] and pr.kind == "belief") else
                       "tie_knowledge" if t["unknown_due_to_tie"] else
                       "nontie_belief" if pr.kind == "belief" else "nontie_knowledge")
                rows.append({"dataset": source, "run": run, "item": s["item"], "role": s["source"],
                             "probe": p["probe"], "cls": cls, "error": int(p["answer"] != p["target"]),
                             "answer": p["answer"], "target": p["target"]})
    return rows


def calibrate() -> Dict[str, object]:
    rows = responses()
    out: Dict[str, object] = {"n_responses": len(rows), "sources": {"pilot": PILOT, "repeat": REPEAT,
                                                                    "heldout": HELDOUT}}
    by_cls = defaultdict(list)
    for r in rows:
        by_cls[r["cls"]].append(r["error"])
    out["error_rate_by_class"] = {k: {"errors": sum(v), "n": len(v), "rate": sum(v) / len(v)}
                                  for k, v in sorted(by_cls.items())}
    tie = [r for r in rows if r["cls"] == "tie_belief"]
    p0 = sum(r["error"] for r in tie) / len(tie)
    out["p0_tie_belief_error"] = p0

    # same-history pairs (pilot run 0 vs run 1)
    pos = defaultdict(dict)
    for r in rows:
        if r["dataset"] == "pilot":
            pos[(r["item"], r["role"], r["probe"])][r["run"]] = r
    pairs = [(v[0], v[1]) for v in pos.values() if 0 in v and 1 in v]
    tp = [(a, b) for a, b in pairs if a["cls"] == "tie_belief"]
    dis = sum(a["answer"] != b["answer"] for a, b in tp)
    pt = sum(a["error"] + b["error"] for a, b in tp) / (2 * len(tp))
    out["same_history_tie_belief"] = {
        "pairs": len(tp), "disagreements": dis, "rate": dis / len(tp),
        "error_rate_in_pairs": pt,
        "expected_rate_if_iid_bernoulli": 2 * pt * (1 - pt),
        "both_correct": sum(a["error"] == 0 and b["error"] == 0 for a, b in tp),
        "both_wrong": sum(a["error"] == 1 and b["error"] == 1 for a, b in tp),
        "expected_both_correct_iid": len(tp) * (1 - pt) ** 2,
        "expected_both_wrong_iid": len(tp) * pt ** 2}
    # between-position variance (prob scale): var of position means minus binomial part
    means = [(a["error"] + b["error"]) / 2 for a, b in tp]
    var_obs = statistics.pvariance(means)
    binom = statistics.fmean(m * (1 - m) for m in means) / 1.0  # unbiased: p(1-p)/(n-1) with n=2
    sigma2_pos = max(0.0, var_obs - binom)
    out["sigma_position_prob_scale"] = sigma2_pos ** 0.5
    # between-item variance on the tie-belief class (all datasets)
    it = defaultdict(list)
    for r in tie:
        it[(r["dataset"], r["item"])].append(r["error"])
    im = [(sum(v) / len(v), len(v)) for v in it.values()]
    var_i = statistics.pvariance([m for m, _ in im])
    binom_i = statistics.fmean(p0 * (1 - p0) / n for _, n in im)
    out["sigma_item_prob_scale"] = max(0.0, var_i - binom_i) ** 0.5
    out["items_in_tie_estimate"] = len(im)
    all_pairs = [(a, b) for a, b in pairs]
    out["same_history_all_questions"] = {"pairs": len(all_pairs),
                                         "disagreements": sum(a["answer"] != b["answer"] for a, b in all_pairs)}
    out["note"] = ("Method-of-moments on 8-20 items: rough. Power analysis brackets sigma_item and "
                   "sigma_position and treats paraphrase and role as additional (prior) variance.")
    return out
