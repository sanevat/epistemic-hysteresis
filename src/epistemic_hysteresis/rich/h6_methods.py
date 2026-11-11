"""H6 prompting methods: the frozen H5 methods plus one new strong simple baseline.

PAER v1.0 and every H5 method (S0, U, C, PAER, A1-A4) are rendered by
``rich/paer.py``, which is NOT modified: this module only delegates to it. The
single addition is

  E   targeted negative-evidence hint. One paragraph that states PAER's key
      insight directly -- an expected but unobserved acknowledgment is evidence
      of a loss; do not presume delivery; the other agent can only rely on what
      it has itself observed -- with NO ledger, NO flags computed for the agent
      and NO reasoning procedure. It is the strongest baseline that is still
      "just a prompt sentence": if E matches PAER, the provenance machinery is
      unnecessary for that model.

Like every method, E is a constant string: it cannot depend on hidden state.
"""

from __future__ import annotations

from typing import Sequence

from . import paer
from .model import Obs, Probe
from .protocol import Item
from .render import question, render_prompt

HINT = ("Note: under the rules, a reply or confirmation that is expected but that you have not observed is "
        "evidence that a message, or its reply or confirmation, was lost. Do not assume that a message, reply "
        "or confirmation was delivered unless your own observations show it, and remember that the other agent "
        "can rely only on what it has itself observed. Answer UNKNOWN when no single value is justified.")
EXTRA = {"E": HINT}
METHODS = paer.METHODS + tuple(EXTRA)


def render_method(method: str, item: Item, local: Sequence[Obs], probe: Probe) -> str:
    if method not in EXTRA:
        return paer.render_method(method, item, local, probe)
    base = render_prompt(item, local, probe)
    q = question(item, probe)
    head, sep, tail = base.rpartition("\n\n" + q)
    assert sep, "question not found in the frozen prompt"
    return head + "\n\n" + EXTRA[method] + sep + tail
