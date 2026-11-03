"""Prompt rendering for F2-HO-R probes: protocol rules + the agent's local state.

The prompt is a function of (agent, local state, protocol variant, probe) only,
so every target is computable from what the evaluated agent is shown
(accessibility; checked in ``validation.accessibility``).
"""

from __future__ import annotations

from typing import Sequence

from .model import Obs, Probe
from .protocol import DOMAINS, VARS, Item, protocol_rules

_HEADERS = [
    "You are Agent {me}. Reason only from the setting and your own observations below.",
    "You play Agent {me}. Use only the rules of the setting and what you yourself observed.",
]


def question(item: Item, probe: Probe) -> str:
    q = VARS[item.para]
    me = probe.agent
    names = [a for _, a in probe.ops]
    chain = ""
    for a in names[1:]:
        chain += " that you believe" if a == me else f" that Agent {a} believes"
    if probe.kind == "belief":
        if len(names) == 1:
            return f"What do you believe about {q}?"
        return f"What do you believe{chain} about {q}?"
    # knowledge: K_me B_y (...)
    return (f"Do you KNOW (with certainty, allowing for any failures) what{chain[5:] if chain.startswith(' that') else chain}"
            f" about {q}? If you know that this is a particular value, give it; otherwise answer UNKNOWN.")


def render_prompt(item: Item, local: Sequence[Obs], probe: Probe, variant: int = 0) -> str:
    me = probe.agent
    dom = DOMAINS[item.para]
    lines = [_HEADERS[variant % len(_HEADERS)].format(me=me), "", protocol_rules(item), "",
             "Your observations, in order:"]
    lines += [f"  {k}. {o.text}" for k, o in enumerate(local, 1)] or ["  (none)"]
    lines += ["", question(item, probe),
              f"Answer with exactly one of: {', '.join(dom)}, or UNKNOWN if no single value is "
              "justified. Put the answer on the last line as 'ANSWER: <value>'."]
    return "\n".join(lines)
