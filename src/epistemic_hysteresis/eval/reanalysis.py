"""Reanalyse recorded real-model sessions under the three evaluation targets and
the three acceptance policies. Pure offline: consumes JSONL SessionLogs and the
deterministic oracle; makes no model calls.

Used to re-score the 24 Claude Sonnet responses without re-running them, and to
produce the oracle-sensitivity analysis (Task 4) and cross-perspective alignment
(Task 2).
"""

from __future__ import annotations

import json
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Tuple

from ..formal.transitions import AcceptancePolicy
from ..scenarios.library import by_id
from .targets import prediction_outcomes, prediction_accuracy, warrant_accuracy, WarrantOutcome

_POLICIES = [AcceptancePolicy.CONSERVATIVE, AcceptancePolicy.STRICT_AGNOSTIC,
             AcceptancePolicy.COOPERATIVE]


def load_sessions(paths: List[str]) -> List[dict]:
    out = []
    for p in paths:
        fp = FsPath(p)
        if not fp.exists():
            continue
        for line in fp.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _oracle_value(scenario_id: str, path: str, policy: AcceptancePolicy) -> str:
    spec = by_id()[scenario_id]
    return str(spec.oracle(policy=policy).value(tuple(path), spec.query_variable))


def warrant_by_policy(session: dict) -> Dict[str, List[WarrantOutcome]]:
    """For one session, warrant outcomes under each policy."""
    out: Dict[str, List[WarrantOutcome]] = {}
    for pol in _POLICIES:
        rows = []
        for p in session["probes"]:
            ov = _oracle_value(session["scenario_id"], p["path"], pol)
            rows.append(WarrantOutcome(
                agent=p["agent"], path=p["path"], order=p["order"],
                agent_value=p["agent_value"], oracle_value=ov, policy=pol.value))
        out[pol.value] = rows
    return out


def alignment(session: dict) -> Dict[str, object]:
    """Cross-perspective alignment for one session (Task 2).

    All probes are elicited at the SAME final state over the SAME event history,
    so the compared propositions share time, history, and epistemic target
    (documented, not assumed). Returns the four quantities and two comparisons.
    """
    idx = {(p["agent"], p["path"]): p["agent_value"] for p in session["probes"]}
    a_attr_b = idx.get(("A", "AB"))            # A's attribution of B's belief
    b_elicited = idx.get(("B", "B"))           # B's directly elicited belief
    b_attr_a_attr_b = idx.get(("B", "BAB"))    # B's attribution of A's attribution of B
    a_elicited_attr_b = a_attr_b               # A's elicited attribution of B (same probe)
    return {
        "scenario": session["scenario_id"],
        "A_attributes_B": a_attr_b,
        "B_elicited": b_elicited,
        "B_attributes_(A_attributes_B)": b_attr_a_attr_b,
        "A_elicited_attributes_B": a_elicited_attr_b,
        # does A correctly predict B's elicited belief?
        "A_predicts_B": (a_attr_b == b_elicited) if a_attr_b and b_elicited else None,
        # does B correctly predict A's attribution of B?
        "B_predicts_A_attribution": (
            b_attr_a_attr_b == a_elicited_attr_b) if b_attr_a_attr_b and a_elicited_attr_b else None,
        "same_time_history_target": True,  # single final-state elicitation over one history
    }


def summarize(paths: Optional[List[str]] = None) -> dict:
    if paths is None:
        paths = ["results/claude_headless_sessions.jsonl", "results/claude_headless_c2.jsonl"]
    sessions = load_sessions(paths)
    order = {"C0_clean_baseline": 0, "C1_misinformation_then_correction": 1,
             "C2_explicit_retraction": 2, "C3_retraction_and_acknowledgment": 3}
    sessions.sort(key=lambda s: order.get(s["scenario_id"], 99))

    report = {"n_sessions": len(sessions), "n_probes": sum(len(s["probes"]) for s in sessions),
              "per_scenario": [], "warrant_totals": {}, "prediction_total": None,
              "alignment": []}

    # warrant per policy, aggregated and per scenario
    pol_totals = {pol.value: [0, 0] for pol in _POLICIES}  # [correct, total]
    pred_correct = pred_total = 0
    for s in sessions:
        wbp = warrant_by_policy(s)
        row = {"scenario": s["scenario_id"], "warrant": {}}
        for pol in _POLICIES:
            outs = wbp[pol.value]
            c = sum(o.warranted for o in outs)
            row["warrant"][pol.value] = f"{c}/{len(outs)}"
            pol_totals[pol.value][0] += c
            pol_totals[pol.value][1] += len(outs)
        preds = prediction_outcomes(s["probes"])
        pc = sum(o.correct for o in preds)
        row["prediction"] = f"{pc}/{len(preds)}"
        pred_correct += pc
        pred_total += len(preds)
        report["per_scenario"].append(row)
        report["alignment"].append(alignment(s))

    report["warrant_totals"] = {k: f"{v[0]}/{v[1]}" for k, v in pol_totals.items()}
    report["prediction_total"] = f"{pred_correct}/{pred_total}"
    return report
