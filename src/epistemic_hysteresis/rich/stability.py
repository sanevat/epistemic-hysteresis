"""Exact-repeat stability analysis (byte-identical prompts, same model/config).

Pairs every repeat invocation with the earlier execution of the SAME prompt
(matched by SHA-256 of the prompt text; the pairing is refused if hashes differ)
and reports response instability separately from role-mirror sensitivity.

The Claude Code headless backend exposes no seed or temperature control, so
repeat agreement estimates the backend's sampling variability under identical
inputs; it is not a controlled-seed reproducibility test. Repetitions are
separated in time (different runs), so drift over time is folded into the
estimate and is disclosed as such.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path as FsPath
from typing import Dict, List, Sequence

from .model import PROBE_SETS
from .ties import tie_record
from .heldout import resolve_item

VALID = ("value", "unknown")


def _load(paths: Sequence[str]) -> List[dict]:
    out = []
    for p in paths:
        if FsPath(p).exists():
            out += [json.loads(l) for l in FsPath(p).read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def _base(conv_id: str) -> str:
    return conv_id.rsplit("__r", 1)[0]


def pair_runs(orig_raw: Sequence[dict], rep_raw: Sequence[dict]) -> List[dict]:
    o = {(_base(r["conversation"]), r["probe"]): r for r in orig_raw}
    pairs = []
    for r in rep_raw:
        key = (_base(r["conversation"]), r["probe"])
        if key not in o:
            continue
        a = o[key]
        ha = hashlib.sha256(a["prompt"].encode("utf-8")).hexdigest()
        hb = r.get("prompt_sha256") or hashlib.sha256(r["prompt"].encode("utf-8")).hexdigest()
        if ha != hb:
            raise ValueError(f"prompt hash mismatch for {key}: not an exact repeat")
        pairs.append({"key": key, "prompt_sha256": ha, "first": a, "repeat": r})
    return pairs


def report(orig_raw_paths, rep_raw_paths, orig_sessions_paths, rep_sessions_paths) -> dict:
    orig_raw, rep_raw = _load(orig_raw_paths), _load(rep_raw_paths)
    pairs = pair_runs(orig_raw, rep_raw)
    sess = {(_base(s["conversation"]), p["probe"]): p
            for s in _load(orig_sessions_paths) for p in s["probes"]}
    sess_rep = {(_base(s["conversation"]), p["probe"]): p
                for s in _load(rep_sessions_paths) for p in s["probes"]}
    probes = {p.key: p for ps in PROBE_SETS.values() for p in ps()}
    rows = []
    for pr in pairs:
        k = pr["key"]
        a, b = sess.get(k), sess_rep.get(k)
        if not a or not b or a["parse_status"] not in VALID or b["parse_status"] not in VALID:
            continue
        conv = k[0]
        item_name, layout, src, para = conv.split("__")[0], conv.split("__")[1], conv.split("__src")[1][0], conv.split("__")[3]
        tie = tie_record(resolve_item(item_name, layout, src, para), probes[k[1]])
        rows.append({"key": k, "item": item_name, "depth": a["depth"], "kind": a["kind"],
                     "first": a["answer"], "repeat": b["answer"], "target": a["target"],
                     "changed": a["answer"] != b["answer"], "tie": tie["unknown_due_to_tie"],
                     "first_ts": pr["first"].get("timestamp"), "repeat_ts": pr["repeat"].get("timestamp"),
                     "first_model": pr["first"].get("model_version"),
                     "repeat_model": pr["repeat"].get("model_version")})

    def rate(pred):
        rs = [r for r in rows if pred(r)]
        return {"changed": sum(r["changed"] for r in rs), "n": len(rs),
                "rate": (sum(r["changed"] for r in rs) / len(rs)) if rs else None}

    by_item = defaultdict(lambda: [0, 0])
    for r in rows:
        by_item[r["item"]][0] += r["changed"]
        by_item[r["item"]][1] += 1
    return {
        "n_pairs": len(rows), "hash_verified_pairs": len(pairs),
        "exact_repeat_disagreement": rate(lambda r: True),
        "by_order": {d: rate(lambda r, d=d: r["depth"] == d) for d in (1, 2, 3)},
        "by_kind": {k: rate(lambda r, k=k: r["kind"] == k) for k in ("belief", "knowledge")},
        "tie_unknown_probes": rate(lambda r: r["tie"]),
        "non_tie_probes": rate(lambda r: not r["tie"]),
        "correct_to_wrong": sum(r["first"] == r["target"] and r["repeat"] != r["target"] for r in rows),
        "wrong_to_correct": sum(r["first"] != r["target"] and r["repeat"] == r["target"] for r in rows),
        "accuracy_first_vs_repeat": [
            (sum(r["first"] == r["target"] for r in rows) / len(rows)) if rows else None,
            (sum(r["repeat"] == r["target"] for r in rows) / len(rows)) if rows else None],
        "models": sorted({(r["first_model"], r["repeat_model"]) for r in rows}),
        "by_item": {k: f"{v[0]}/{v[1]}" for k, v in sorted(by_item.items())},
        "changed_pairs": [f"{r['key'][0]}:{r['key'][1]} {r['first']} -> {r['repeat']} (target {r['target']})"
                          for r in rows if r["changed"]],
        "note": ("no seed/temperature control in the headless backend; repetitions are separated "
                 "in time, so temporal drift is folded into this estimate"),
    }
