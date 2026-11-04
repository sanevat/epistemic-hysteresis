"""Baselines for the H3/H4 repair-protocol experiment.

Kept separate from ``baselines.BASELINES`` so that earlier frozen analyses (which
iterate over that registry) are unchanged.

Shallow (see ``baselines``): always_unknown, world_truth (a fixed delivery
presumption at the surface: the other agent believes the truth), latest_message,
flat_commitment, recursive_perspective (every message seen), recursive_pessimistic
(a message counts as seen only if its "received" reply arrived: the strongest
acknowledgment-aware shallow heuristic).

Structured (full interpreted-system reasoning with one systematic deviation):
  credulous_oracle       the oracle semantics, except that where the minimal-
                         normality explanations disagree, a value is returned if
                         ANY explanation yields the true value (credulous instead
                         of skeptical belief). This is the deviation that every
                         existing over-attribution error is consistent with
                         (results/h3_h4_overattribution_taxonomy.json).
  presumptive_content_delivery   the oracle semantics with an extra default
                         presumption that every CONTENT message (m1, correction,
                         report) was delivered (``Item.presume``; replies not
                         presumed): the asymmetric single presumptions found by
                         the taxonomy.
  egocentric_collapse    the oracle value of the chain WITHOUT its innermost
                         operator (depth k answered as depth k-1: "the other
                         believes what I believe ..."), a bounded-depth reasoner.
  epistemic_oracle       reference.
"""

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
