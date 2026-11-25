"""PAER v2 (PROPOSED; NOT FROZEN; NEVER RUN): PAER v1.1 plus explicit recursive
uncertainty propagation.

PAER v1.0 (``rich/paer.py``) and v1.1 (``rich/paer_v11.py``) are frozen and are
NOT modified; this module imports them and only appends a new, separately
versioned block.

Why (docs/h8f_failure_analysis.md)
----------------------------------
In H8-R, Claude Sonnet 5.5 with PAER v1.1 was perfect at depth 3 but wrong in
57 of 59 depth-5 m-cell probes. The failure analysis found two things:
- The ledger did its job for evidence RECOGNITION: most wrong answers mention
  the missing last confirmation, and many infer a loss.
- The doubt was not carried into the other agent's perspective. In only 3 of
  the 57 wrong answers did Claude attribute to the other agent any doubt about
  an earlier link, against 58 of the 60 correct depth-3 answers.

The answers instead evaluated every nested level on the first-order content
("the correction was delivered in every kept history"). They dismissed losses
of acknowledgments as concerning "only who knows what", not the value.

What v2 adds
------------
A constant procedure block, which is the same text for every item and cell
except for the agent names, read off the public question. It asks for a
level-by-level worksheet. Inside EVERY kept history of a level, the next
level's agent's own observations and fewest-failure explanations must be
determined. It states one general propagation rule of the protocol: an
acknowledgment that an agent did not receive is, for that agent, an expected
but unobserved acknowledgment, so a doubt about a late confirmation can become
a doubt about an earlier link a level deeper.

v2 contains no item-specific information beyond v1.1. The new block is a
function of the probe (the question) only. It never states how many levels the
doubt travels or what the answer is. ``tests/test_paer_v2.py`` checks that:
- v1.1 is byte-identical as a prefix;
- the block is cell-invariant;
- the block holds no oracle target and no value of the domain.

Ablations used by the proposed validation (docs/h8v_design.md):
- ``PAER2``: v1.1 + recursive propagation block;
- ``REC``: the recursive block without the ledger, histories or nested blocks
  of PAER;
- ``LVL``: a generic "work level by level" instruction with no carry rule, the
  strong generic baseline.
"""

from __future__ import annotations

from typing import List, Sequence

from . import paer_v11
from .model import Obs, Probe
from .protocol import Item
from .render import question, render_prompt

PAER_VERSION = "2.0-proposed"
METHODS = ("PAER2", "REC", "LVL")

CARRY = ("Carry rule: a history you keep at one level must be passed on to the next level, even if it seems to "
         "concern only an acknowledgment. In a history where some message or acknowledgment was lost, the agent "
         "who did not receive it has an expected-but-unobserved acknowledgment of its own, and that agent's "
         "fewest-failure explanations then include the loss of the earlier message it was waiting to hear about. "
         "So, one level deeper, doubt about a late confirmation can become doubt about an earlier link, and a few "
         "levels deeper it can become doubt about whether the correction itself arrived. Do not dismiss a lost "
         "acknowledgment as irrelevant to the value until you have followed it to the innermost level.")


def _levels(item: Item, probe: Probe) -> List[str]:
    me = probe.agent
    names = [a for _, a in probe.ops]
    out = []
    for k, a in enumerate(names, 1):
        who = "you" if a == me else f"Agent {a}"
        if k == 1:
            out.append(f"  Level 1 -- {who}: list your own fewest-failure histories (as above).")
        else:
            prev = "your" if names[k - 2] == me else f"Agent {names[k - 2]}'s"
            out.append(f"  Level {k} -- {who}, inside EACH history kept at level {k - 1} ({prev} histories): "
                       f"what has {'you' if a == me else 'Agent ' + a} actually observed in that history "
                       "(nothing that was lost on the way to it)? List the fewest-failure histories that "
                       f"{'you' if a == me else 'Agent ' + a} would keep for those observations.")
    out.append(f"  Innermost -- in EACH history kept at level {len(names)}, what does that agent believe about "
               "the value? Give a value only if it is the same in every one of them; otherwise answer UNKNOWN.")
    return out


def rec_block(item: Item, probe: Probe) -> str:
    return "\n".join(["Recursive uncertainty propagation (work through every level; do not skip levels):",
                      *_levels(item, probe), CARRY])


LVL_TEXT = ("Work through the question level by level, from the outside in. At each level, consider what that "
            "agent has itself observed and the explanations it would keep for those observations, and use them for "
            "the next level. Answer UNKNOWN when no single value is justified.")


def method_block(method: str, item: Item, local: Sequence[Obs], probe: Probe) -> str:
    if method == "PAER2":
        return paer_v11.method_block(item, local, probe) + "\n" + rec_block(item, probe)
    if method == "REC":
        return rec_block(item, probe)
    if method == "LVL":
        return LVL_TEXT
    raise ValueError(f"unknown PAER v2 method {method!r}")


def render_method(method: str, item: Item, local: Sequence[Obs], probe: Probe, variant: int = 0) -> str:
    """The frozen prompt with the method block between the observations and the question (as v1.1)."""
    base = render_prompt(item, local, probe, variant)
    q = question(item, probe)
    head, sep, tail = base.rpartition("\n\n" + q)
    assert sep, "question not found in the frozen prompt"
    return head + "\n\n" + method_block(method, item, local, probe) + sep + tail
