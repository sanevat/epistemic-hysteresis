"""Explanation-tie analysis (pre-specified SECONDARY analysis)."""

from __future__ import annotations

from typing import Dict

from .model import UNKNOWN, Probe
from .protocol import Item, build_system


def tie_record(item: Item, probe: Probe) -> Dict[str, object]:
    sys, i = build_system(item)
    op, agent = probe.ops[0]
    succ = sys.successors(op, agent, i)
    inner = sorted({sys.value(j, probe.ops[1:]) for j in succ})
    target = sys.value(i, probe.ops)
    return {"n_explanations": len(succ), "explanation_kind": "minimal" if op == "B" else "all",
            "inner_values": inner, "explanations_agree": len(inner) == 1,
            "unknown_required": target == UNKNOWN,
            "unknown_due_to_tie": target == UNKNOWN and len(inner) > 1,
            "unknown_nested": target == UNKNOWN and inner == [UNKNOWN]}
