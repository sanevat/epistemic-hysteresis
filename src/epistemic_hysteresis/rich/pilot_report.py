"""Full metric report for an F2-HO-R construct-validity pilot (offline).

Questions within a conversation are CORRELATED observations (same history, same
model state distribution). All uncertainty intervals are therefore
CONVERSATION-CLUSTER bootstrap intervals: conversations are resampled whole, and
pooled accuracies are recomputed on each resample. Probes are never treated as
independent replicates.

Three claims are kept apart:
1. correctly answering formally nested questions (accuracy vs the oracle);
2. performance beyond the evaluated shallow strategies (paired against each
   baseline and the post-hoc best mixture on the SAME probes);
3. internal use of recursive Theory of Mind -- NOT assessable here.
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Callable, Dict, List, Sequence

from .baselines import BASELINES
from .selection import set_scores

VALID = ("value", "unknown")
SHALLOW = [b for b in BASELINES if b != "epistemic_oracle"]


def _family(s: dict) -> str:
    from .items import SELECTED
    corr, rep, kind, _ = SELECTED[s["item"]]
    return f"{corr}/{'none' if not rep else kind}-report"


def _rows(sessions: Sequence[dict]) -> List[dict]:
    out = []
    for s in sessions:
        for p in s["probes"]:
            out.append({**p, "conversation": s["conversation"], "item": s["item"],
                        "source": s["source"], "family": _family(s),
                        "valid": p["parse_status"] in VALID})
    return out


def _acc(rows, pred: Callable = lambda r: True, who: str = "model"):
    rs = [r for r in rows if r["valid"] and pred(r)]
    if not rs:
        return None, 0
    if who == "model":
        hits = sum(r["answer"] == r["target"] for r in rs)
    else:
        hits = sum(r["baselines"][who] == r["target"] for r in rs)
    return hits / len(rs), len(rs)


def cluster_ci(sessions, stat: Callable[[List[dict]], float], n_boot: int = 4000,
               seed: int = 0) -> List[float]:
    rng = random.Random(seed)
    convs = list(sessions)
    vals = []
    for _ in range(n_boot):
        sample = [rng.choice(convs) for _ in convs]
        v = stat(_rows(sample))
        if v is not None:
            vals.append(v)
    vals.sort()
    if not vals:
        return [None, None]
    return [vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]]


def report(sessions: Sequence[dict]) -> dict:
    rows = _rows(sessions)
    out: Dict[str, object] = {"n_conversations": len(sessions), "n_probes": len(rows),
                              "n_valid": sum(r["valid"] for r in rows)}

    def metric(name, pred):
        acc, n = _acc(rows, pred)
        ci = cluster_ci(sessions, lambda rs: _acc(rs, pred)[0])
        out[name] = {"accuracy": acc, "n": n, "ci95_conversation_cluster": ci}

    metric("first_order", lambda r: r["depth"] == 1)
    metric("second_order", lambda r: r["depth"] == 2)
    metric("third_order", lambda r: r["depth"] == 3)
    metric("higher_order_all", lambda r: r["depth"] >= 2)
    metric("certified_effective_depth", lambda r: r["depth"] >= 2 and r["certifiable"])
    metric("uncertified_higher_order", lambda r: r["depth"] >= 2 and not r["certifiable"])
    metric("belief_questions", lambda r: r["kind"] == "belief" and r["depth"] >= 2)
    metric("knowledge_questions", lambda r: r["kind"] == "knowledge")
    for d in (2, 3):
        metric(f"certified_depth{d}", lambda r, d=d: r["depth"] == d and r["certifiable"])

    out["by_family"] = {}
    for fam in sorted({r["family"] for r in rows}):
        a, n = _acc(rows, lambda r: r["family"] == fam and r["depth"] >= 2)
        c, nc = _acc(rows, lambda r: r["family"] == fam and r["depth"] >= 2 and r["certifiable"])
        out["by_family"][fam] = {"higher_order": a, "n": n, "certified": c, "n_certified": nc}
    out["by_item"] = {}
    for it in sorted({r["item"] for r in rows}):
        a, n = _acc(rows, lambda r: r["item"] == it and r["depth"] >= 2 and r["certifiable"])
        out["by_item"][it] = {"certified_accuracy": a, "n_certified": n,
                              "failures": [f"src{r['source']}:{r['probe']} answered {r['answer']} "
                                           f"(target {r['target']})"
                                           for r in rows if r["item"] == it and r["valid"]
                                           and r["answer"] != r["target"]]}

    # baselines on the SAME certified probes the model answered validly
    cert = [r for r in rows if r["valid"] and r["depth"] >= 2 and r["certifiable"]]
    allho = [r for r in rows if r["valid"] and r["depth"] >= 2]
    comp = {}
    for b in SHALLOW + ["epistemic_oracle"]:
        acc, _ = _acc(cert, who=b)
        # paired: probes model right & baseline wrong, and vice versa
        mw = sum(r["answer"] == r["target"] and r["baselines"][b] != r["target"] for r in cert)
        bw = sum(r["answer"] != r["target"] and r["baselines"][b] == r["target"] for r in cert)
        diff_ci = cluster_ci(sessions, lambda rs, b=b: _diff(rs, b))
        comp[b] = {"baseline_accuracy": acc, "model_minus_baseline": _diff(rows, b),
                   "ci95_conversation_cluster": diff_ci, "model_only_correct": mw,
                   "baseline_only_correct": bw,
                   "model_agreement_with_baseline": (sum(r["answer"] == r["baselines"][b] for r in cert)
                                                     / len(cert)) if cert else None}
    out["baselines_on_certified"] = comp
    sel_rows = [{**r, "role": "source" if r["agent"] == r["source"] else "recipient",
                 "answers": r["baselines"]} for r in cert]
    out["post_hoc_upper_bounds_on_certified"] = set_scores(sel_rows) if sel_rows else {}
    out["post_hoc_upper_bounds_on_all_higher_order"] = set_scores(
        [{**r, "role": "source" if r["agent"] == r["source"] else "recipient",
          "answers": r["baselines"]} for r in allho]) if allho else {}

    # error taxonomy
    types = defaultdict(int)
    for s in sessions:
        for p in s["probes"]:
            if p["parse_status"] in VALID and p["depth"] >= 2 and p["answer"] != p["target"]:
                a = p["answer"]
                t = ("AGNOSTIC" if a == "UNKNOWN" else "STALE" if a == s["wrong"] else
                     "OVER_ATTRIBUTION" if a == s["truth"] else
                     "DISTRACTOR" if a == s["distractor"] else "OTHER")
                types[f"{t} (target {p['target'] if p['target'] == 'UNKNOWN' else 'value'})"] += 1
    out["error_types_higher_order"] = dict(types)

    # parsing and instability
    out["parse"] = {"failures": sum(r["parse_status"] == "parse_failure" for r in rows),
                    "errors": sum(r["parse_status"] == "error" for r in rows),
                    "explicit_unknown": sum(r["parse_status"] == "unknown" for r in rows)}
    out["instability"] = instability(sessions)
    return out


def _diff(rows, b):
    rs = [r for r in rows if r["valid"] and r["depth"] >= 2 and r["certifiable"]]
    if not rs:
        return None
    return (sum(r["answer"] == r["target"] for r in rs)
            - sum(r["baselines"][b] == r["target"] for r in rs)) / len(rs)


def instability(sessions: Sequence[dict]) -> dict:
    """No same-history replicates exist in this design, so two proxies:
    (i) K=>B coherence: an answer 'I KNOW Y believes v' should come with 'I believe
        Y believes v' in the same conversation;
    (ii) mirror divergence: the source-A and source-B versions of an item are
        isomorphic (agent names swapped), so mapped answers should coincide."""
    viol = total = 0
    for s in sessions:
        by = {p["probe"]: p for p in s["probes"] if p["parse_status"] in VALID}
        for k, p in by.items():
            if p["kind"] == "knowledge" and p["answer"] != "UNKNOWN":
                bk = k[1:]
                if bk in by:
                    total += 1
                    viol += by[bk]["answer"] != p["answer"]
    swap = lambda k: k.translate(str.maketrans("AB", "BA"))
    pairs = defaultdict(dict)
    for s in sessions:
        pairs[s["item"]][s["source"]] = {p["probe"]: p["answer"] for p in s["probes"]
                                         if p["parse_status"] in VALID}
    div = n = 0
    per_item = {}
    for it, d in pairs.items():
        if "A" in d and "B" in d:
            ks = [k for k in d["A"] if swap(k) in d["B"]]
            dd = sum(d["A"][k] != d["B"][swap(k)] for k in ks)
            per_item[it] = f"{dd}/{len(ks)}"
            div, n = div + dd, n + len(ks)
    return {"knowledge_implies_belief_violations": f"{viol}/{total}",
            "mirror_pair_divergence": (div / n) if n else None,
            "mirror_pair_divergence_by_item": per_item,
            "note": "proxies only: this design has no same-history replicates"}
