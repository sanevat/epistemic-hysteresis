"""Baselines for the H3/H4 repair-protocol experiment."""

from __future__ import annotations

from typing import Dict

from .baselines import all_answers
from .model import UNKNOWN, Probe
from .protocol import TRUTH, Item, build_system

CONTENT = (("d1", 1), ("d2", 1), ("d3", 1))
SHALLOW = ("always_unknown", "world_truth", "latest_message", "flat_commitment",
           "recursive_perspective", "recursive_pessimistic")
STRUCTURED = ("credulous_oracle", "presumptive_content_delivery", "egocentric_collapse")
ALL = SHALLOW + STRUCTURED + ("epistemic_oracle",)


def credulous_value(sys, i: int, chain, truth: str) -> str:
    if not chain:
        return sys.runs[i].fact(sys.var)
    (op, agent), rest = chain[0], tuple(chain[1:])
    vals = {credulous_value(sys, j, rest, truth) for j in sys.successors(op, agent, i)}
    if len(vals) == 1:
        return next(iter(vals))
    return truth if truth in vals else UNKNOWN


def answers(item: Item, probe: Probe) -> Dict[str, str]:
    sys, i = build_system(item)
    base = all_answers(item, probe, sys, i)
    out = {k: base[k] for k in SHALLOW + ("epistemic_oracle",)}
    s2, i2 = build_system(item.with_(presume=CONTENT))
    out["presumptive_content_delivery"] = s2.value(i2, probe.ops)
    out["credulous_oracle"] = credulous_value(sys, i, tuple(probe.ops), TRUTH[item.para])
    out["egocentric_collapse"] = sys.value(i, probe.ops[:-1]) if probe.depth >= 2 else base["epistemic_oracle"]
    return out
