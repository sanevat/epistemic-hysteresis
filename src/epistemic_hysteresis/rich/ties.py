"""Explanation-tie analysis (pre-specified SECONDARY analysis).

For a probe O X . rest at the actual run, the "explanations" X entertains are the
successors of its first operator: the kappa-minimal runs of X's cell for belief
(minimal-normality explanations), or the whole cell for knowledge. The probe's
answer is a value iff every explanation yields the same inner value.

Per probe we record:
* n_explanations          number of minimal-normality explanations (belief) or
                          of all explanations (knowledge)
* inner_values            the inner values the explanations yield
* explanations_agree      one inner value across all explanations
* unknown_required        the oracle target is UNKNOWN
* unknown_due_to_tie      UNKNOWN because explanations DISAGREE (vs. because they
                          agree that the inner value is UNKNOWN: nested UNKNOWN)
Model-side fields (concrete value returned; changed under exact repetition) are
filled in by the held-out / stability reports.
"""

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
