"""H1/H2 supplementary report (offline): execution accounting, pre-registered
sensitivity analyses (exposure, stratum, paraphrase, role) via the frozen
``analyze``, per-condition answer distributions, segment robustness and full
failure examples. Adds no new test or decision rule."""

import json
from collections import Counter, defaultdict
from typing import Dict, List

from .h1_analysis import analyze, load_allocation, tidy

SEGMENTS = {"smoke": "results/h1_h2_smoke", "main": "results/h1_h2_main",
            "main2": "results/h1_h2_main2", "main3": "results/h1_h2_main3"}


def _jsonl(path: str) -> List[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def load(segments: Dict[str, str] = SEGMENTS):
    sessions, raw = [], []
    for seg, prefix in segments.items():
        for s in _jsonl(prefix + "_sessions.jsonl"):
            sessions.append({**s, "_segment": seg})
        for r in _jsonl(prefix + "_raw.jsonl"):
            raw.append({**r, "_segment": seg})
    return sessions, raw


def accounting(sessions, raw) -> dict:
    with_session = {s["conversation"] for s in sessions}
    return {
        "raw_rows": len(raw), "attempts": sum(r["attempts"] for r in raw),
        "retries": sum(r["attempts"] - 1 for r in raw),
        "failed_responses": sum(r["parse_status"] == "error" for r in raw),
        "raw_rows_without_session (excluded, D2)": sum(r["conversation"] not in with_session for r in raw),
        "conversations_with_session": len(sessions),
        "conversations_by_arm": dict(Counter(s["arm"] for s in sessions)),
        "models": dict(Counter(r["model_version"] for r in raw)),
        "cli_versions": dict(Counter((r.get("cli_version") or "").split(" [")[0] for r in raw)),
        "by_segment": {seg: {"conversations": sum(s["_segment"] == seg for s in sessions),
                             "raw_rows": sum(r["_segment"] == seg for r in raw),
                             "attempts": sum(r["attempts"] for r in raw if r["_segment"] == seg)}
                       for seg in sorted({s["_segment"] for s in sessions})},
    }


def _category(r: dict) -> str:
    if not r["valid"]:
        return "invalid"
    if r["answer"] == r["target"]:
        return "correct"
    if r["answer"] == r["wrong"]:
        return "stale"
    if r["answer"] == r["truth"]:
        return "over_attribution"
    if r["answer"] == "UNKNOWN":
        return "unknown_when_definite"
    return "other_definite"


def distributions(rows) -> dict:
    out = defaultdict(dict)
    for cls in ("primary", "first_order", "nontie_belief", "knowledge_counterpart"):
        for arm in "ABCD":
            rs = [r for r in rows if r["cls"] == cls and r["arm"] == arm]
            if rs:
                out[cls][arm] = {"n": len(rs), **dict(Counter(_category(r) for r in rs))}
    return dict(out)


def per_item_table(rows, allocation) -> List[dict]:
    out = []
    for it in sorted({r["item"] for r in rows}, key=lambda i: allocation[i]["rank"]):
        row = {"rank": allocation[it]["rank"], "item": it, "stratum": allocation[it]["stratum"],
               "paraphrase": allocation[it]["paraphrase"], "exposure": allocation[it]["prior_exposure"]}
        for arm in "ABCD":
            rs = [r for r in rows if r["item"] == it and r["arm"] == arm and r["cls"] == "primary" and r["valid"]]
            row[arm] = (round(sum(r["answer"] != r["target"] for r in rs) / len(rs), 3), len(rs)) if rs else None
        out.append(row)
    return out


def _core(res: dict) -> dict:
    keys = ("n_items", "H1_primary_B_minus_A", "placebo_C_minus_A", "H1_decision",
            "H2_persistence_stale_HO_minus_FO", "H2_decision")
    return {k: res[k] for k in keys}


def sensitivity(sessions, allocation) -> dict:
    def sub(pred):
        return _core(analyze([s for s in sessions if pred(s)], allocation))
    al = allocation
    out = {"exclude_previously_exposed": sub(lambda s: al[s["item"]]["prior_exposure"] == "none")}
    for st in sorted({al[s["item"]]["stratum"] for s in sessions}):
        out[f"stratum={st}"] = sub(lambda s, st=st: al[s["item"]]["stratum"] == st)
    for p in ("t0", "t2"):
        out[f"paraphrase={p}"] = sub(lambda s, p=p: s["para"] == p)
    for role in "AB":
        out[f"role={role}"] = sub(lambda s, role=role: s["source"] == role)
    out["note"] = "Subgroups have few items; descriptive only (no decisions are taken from them)."
    return out


def segment_robustness(rows_by_seg) -> dict:
    """Primary error rate per arm in each execution segment (interruption check)."""
    out = {}
    for seg, rows in rows_by_seg.items():
        out[seg] = {}
        for arm in "ABCD":
            rs = [r for r in rows if r["arm"] == arm and r["cls"] == "primary" and r["valid"]]
            if rs:
                out[seg][arm] = {"n": len(rs), "error": round(sum(r["answer"] != r["target"] for r in rs) / len(rs), 3)}
    return out


def failure_examples(raw, rows, per_cat: int = 2) -> List[dict]:
    """Complete prompt and output for deterministic (first by conversation id)
    failures of each error category on primary/first-order probes, arms A and B."""
    key = {(r["conv"], r["probe"]): r for r in rows}
    raw_by = {(r["conversation"], r["probe"]): r for r in raw}
    picked, out = Counter(), []
    for (conv, probe), r in sorted(key.items()):
        cat = _category(r)
        if cat in ("correct", "invalid") or r["arm"] not in "AB":
            continue
        k = (r["cls"], r["arm"], cat)
        if picked[k] >= per_cat or (conv, probe) not in raw_by:
            continue
        picked[k] += 1
        x = raw_by[(conv, probe)]
        out.append({"class": r["cls"], "arm": r["arm"], "category": cat, "conversation": conv,
                    "probe": probe, "target": r["target"], "answer": r["answer"],
                    "wrong_value": r["wrong"], "true_value": r["truth"],
                    "prompt": x["prompt"], "output": x["output"]})
    return out


def report(segments: Dict[str, str] = SEGMENTS) -> dict:
    allocation = load_allocation()
    sessions, raw = load(segments)
    rows = tidy(sessions, allocation)
    for r, conv in zip(rows, [s["conversation"] for s in sessions for _ in s["probes"]]):
        r["conv"] = conv
    by_seg = {seg: tidy([s for s in sessions if s["_segment"] == seg], allocation) for seg in segments}
    return {"accounting": accounting(sessions, raw),
            "distributions": distributions(rows),
            "per_item_primary_error": per_item_table(rows, allocation),
            "sensitivity": sensitivity(sessions, allocation),
            "segment_robustness": segment_robustness(by_seg),
            "failure_examples": failure_examples(raw, rows)}
