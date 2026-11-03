"""Full pre-specified exact-repeat stability report.

Written and committed BEFORE the repeat run was executed. Extends
``stability.py`` with the outcomes requested by the stability authorization:
disagreement by order / certified depth / kind / tie, accuracy and
UNKNOWN<->definite transitions, per-item and per-conversation instability,
item- and conversation-cluster bootstrap CIs, a paired item-level comparison of
role-mirror divergence against exact-repeat divergence, and a drift section.

Claude Code headless exposes no seed or temperature control: this measures
sampling variability under byte-identical inputs, not seeded reproducibility.
"""

from __future__ import annotations

import itertools
import json
import random
import statistics
from collections import defaultdict
from typing import Dict, List, Optional, Sequence

from .heldout import resolve_item
from .model import PROBE_SETS
from .stability import VALID, _base, _load, pair_runs
from .ties import tie_record


def _boot_rate(rows, pred, unit, n_boot=4000, seed=2):
    keys = sorted({r[unit] for r in rows})
    by = defaultdict(list)
    for r in rows:
        by[r[unit]].append(r)
    rng = random.Random(seed)
    vals = []
    for _ in range(n_boot):
        sample = [x for _ in keys for x in by[rng.choice(keys)] if pred(x)]
        if sample:
            vals.append(sum(x["changed"] for x in sample) / len(sample))
    vals.sort()
    if not vals:
        return [None, None]
    return [vals[int(0.025 * len(vals))], vals[min(len(vals) - 1, int(0.975 * len(vals)))]]


def mirror_by_item(sessions: Sequence[dict]) -> Dict[str, List[int]]:
    """Role-mirror divergence per item within ONE run: source-A vs source-B
    answers under the agent-name swap (isomorphic, not identical, prompts)."""
    table = str.maketrans("AB", "BA")
    pairs = defaultdict(dict)
    for s in sessions:
        pairs[s["item"]][s["source"]] = {p["probe"]: p["answer"] for p in s["probes"]
                                         if p["parse_status"] in VALID}
    out = {}
    for it, d in pairs.items():
        if "A" in d and "B" in d:
            ks = [k for k in d["A"] if k.translate(table) in d["B"]]
            out[it] = [sum(d["A"][k] != d["B"][k.translate(table)] for k in ks), len(ks)]
    return out


def _exact_sign_flip(diffs: Sequence[float]) -> Optional[float]:
    if not diffs:
        return None
    obs = abs(statistics.fmean(diffs))
    flips = list(itertools.product((1, -1), repeat=len(diffs)))
    return sum(abs(statistics.fmean(s * d for s, d in zip(sg, diffs))) >= obs - 1e-12
               for sg in flips) / len(flips)


def full_report(orig_raw_paths, rep_raw_paths, orig_sessions_paths, rep_sessions_paths,
                heldout_mirror_rate: Optional[float] = None) -> dict:
    orig_raw, rep_raw = _load(orig_raw_paths), _load(rep_raw_paths)
    pairs = pair_runs(orig_raw, rep_raw)
    o_ses, r_ses = _load(orig_sessions_paths), _load(rep_sessions_paths)
    sess = {(_base(s["conversation"]), p["probe"]): p for s in o_ses for p in s["probes"]}
    sess_rep = {(_base(s["conversation"]), p["probe"]): p for s in r_ses for p in s["probes"]}
    probes = {p.key: p for ps in PROBE_SETS.values() for p in ps()}
    rows, invalid = [], 0
    for pr in pairs:
        k = pr["key"]
        a, b = sess.get(k), sess_rep.get(k)
        if not a or not b or a["parse_status"] not in VALID or b["parse_status"] not in VALID:
            invalid += 1
            continue
        parts = k[0].split("__")
        item = resolve_item(parts[0], parts[1], parts[2][3], parts[3])
        tie = tie_record(item, probes[k[1]])
        rows.append({"item": parts[0], "conversation": k[0], "probe": k[1], "depth": a["depth"],
                     "kind": a["kind"], "certified": bool(a["certifiable"]),
                     "tie": tie["unknown_due_to_tie"], "first": a["answer"], "repeat": b["answer"],
                     "target": a["target"], "changed": int(a["answer"] != b["answer"]),
                     "first_correct": a["answer"] == a["target"],
                     "repeat_correct": b["answer"] == b["target"]})

    def stat(pred):
        rs = [r for r in rows if pred(r)]
        ch = sum(r["changed"] for r in rs)
        return {"changed": ch, "n": len(rs),
                "agreement": (1 - ch / len(rs)) if rs else None,
                "disagreement": (ch / len(rs)) if rs else None,
                "ci95_item": _boot_rate(rows, pred, "item"),
                "ci95_conversation": _boot_rate(rows, pred, "conversation")}

    specs = {
        "overall": lambda r: True,
        "first_order": lambda r: r["depth"] == 1,
        "second_order": lambda r: r["depth"] == 2,
        "third_order": lambda r: r["depth"] == 3,
        "certified_depth": lambda r: r["depth"] >= 2 and r["certified"],
        "uncertified_higher_order": lambda r: r["depth"] >= 2 and not r["certified"],
        "belief": lambda r: r["kind"] == "belief",
        "knowledge": lambda r: r["kind"] == "knowledge",
        "tie_unknown": lambda r: r["tie"],
        "non_tie": lambda r: not r["tie"],
        "tie_unknown_belief": lambda r: r["tie"] and r["kind"] == "belief",
        "non_tie_belief_higher_order": lambda r: (not r["tie"]) and r["kind"] == "belief"
        and r["depth"] >= 2,
    }
    out: Dict[str, object] = {"n_pairs_hash_verified": len(pairs), "n_valid_pairs": len(rows),
                              "invalid_pairs": invalid,
                              "disagreement": {k: stat(p) for k, p in specs.items()}}
    unk = lambda x: x == "UNKNOWN"
    out["transitions"] = {
        "correct_to_incorrect": sum(r["first_correct"] and not r["repeat_correct"] for r in rows),
        "incorrect_to_correct": sum((not r["first_correct"]) and r["repeat_correct"] for r in rows),
        "incorrect_to_different_incorrect": sum((not r["first_correct"]) and (not r["repeat_correct"])
                                                and bool(r["changed"]) for r in rows),
        "unknown_to_definite": sum(unk(r["first"]) and not unk(r["repeat"]) for r in rows),
        "definite_to_unknown": sum((not unk(r["first"])) and unk(r["repeat"]) for r in rows),
        "definite_to_other_definite": sum((not unk(r["first"])) and (not unk(r["repeat"]))
                                          and bool(r["changed"]) for r in rows)}
    cert = [r for r in rows if r["depth"] >= 2 and r["certified"]]
    out["accuracy"] = {"original": [sum(r["first_correct"] for r in rows), len(rows)],
                       "repeat": [sum(r["repeat_correct"] for r in rows), len(rows)],
                       "certified_original": [sum(r["first_correct"] for r in cert), len(cert)],
                       "certified_repeat": [sum(r["repeat_correct"] for r in cert), len(cert)]}
    by_item, by_conv = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for r in rows:
        by_item[r["item"]][0] += r["changed"]
        by_item[r["item"]][1] += 1
        by_conv[r["conversation"]][0] += r["changed"]
        by_conv[r["conversation"]][1] += 1
    out["per_item"] = {k: f"{v[0]}/{v[1]}" for k, v in sorted(by_item.items())}
    out["per_conversation"] = {k: f"{v[0]}/{v[1]}" for k, v in sorted(by_conv.items())}
    out["changed_pairs"] = [f"{r['conversation']}:{r['probe']} {r['first']} -> {r['repeat']} "
                            f"(target {r['target']}; tie={r['tie']}; certified={r['certified']})"
                            for r in rows if r["changed"]]

    # role-mirror vs exact-repeat, paired per item
    m0, m1 = mirror_by_item(o_ses), mirror_by_item(r_ses)
    items = sorted(set(m0) & set(m1) & set(by_item))
    mirror = {it: (m0[it][0] + m1[it][0]) / (m0[it][1] + m1[it][1]) for it in items}
    repeat = {it: by_item[it][0] / by_item[it][1] for it in items}
    diffs = [mirror[it] - repeat[it] for it in items]
    out["role_mirror_vs_exact_repeat"] = {
        "mirror_divergence_original_run": [sum(v[0] for v in m0.values()), sum(v[1] for v in m0.values())],
        "mirror_divergence_repeat_run": [sum(v[0] for v in m1.values()), sum(v[1] for v in m1.values())],
        "exact_repeat_divergence": [sum(r["changed"] for r in rows), len(rows)],
        "per_item_mirror_minus_repeat": dict(zip(items, diffs)),
        "mean_item_difference": statistics.fmean(diffs) if diffs else None,
        "exact_sign_flip_p_items": _exact_sign_flip(diffs),
        "heldout_mirror_rate_reference": heldout_mirror_rate,
        "note": ("Mirror divergence compares DIFFERENT (isomorphic) prompts; exact-repeat divergence "
                 "compares IDENTICAL prompts. Role sensitivity is indicated only if mirror divergence "
                 "exceeds exact-repeat divergence in this paired item-level comparison. The held-out "
                 "mirror rate is on different items: a descriptive reference only.")}

    def span(raw):
        ts = [r.get("timestamp") for r in raw if r.get("timestamp")]
        return [min(ts), max(ts)] if ts else None

    def models(raw):
        found = set()
        for r in raw:
            try:
                e = next(iter(json.loads(r["raw_response"])["modelUsage"].values()))
                found.add(f"{e.get('canonicalModel')}|{e.get('provider')}")
            except Exception:
                found.add(f"{r.get('model_version')}|?")
        return sorted(found)

    out["drift"] = {
        "original_time_span": span(orig_raw), "repeat_time_span": span(rep_raw),
        "original_models": models(orig_raw), "repeat_models": models(rep_raw),
        "original_cli": "2.1.317 (executed binary; see results/f2r_pilot160_manifest_correction.json)",
        "repeat_cli": sorted({str(r.get("cli_version")) for r in rep_raw}),
        "note": "Same model id and CLI version are necessary, not sufficient, for an unchanged backend."}
    out["seed_note"] = ("Claude Code headless exposes no seed or temperature control: this measures "
                        "sampling variability under byte-identical inputs, not seeded reproducibility.")
    return out
