"""PAER v1.1 -- PAER v1.0 with the provenance ledger generalized to confirmation"""

from __future__ import annotations

from typing import List, Sequence

from . import paer
from .model import Obs, Probe
from .protocol import Item, chain_len
from .render import question, render_prompt

PAER_VERSION = "1.1"
METHODS = ("PAER11",)
_CHAIN_REGIMES = ("mutual2", "mutual3")


def _chain_tail(item: Item, local: Sequence[Obs], idx: int, me_is_source: bool, other: str) -> str:
    """Sentences for the confirmation links after the reply to the correction."""
    C = chain_len(item)
    after = local[idx + 1:]
    got = {int(x.act[3:]) for x in after if x.kind == "recv" and (x.act or "").startswith("ack") and x.act[3:].isdigit()}
    sent = {int(x.act[3:]) for x in after if x.kind == "sent" and (x.act or "").startswith("ack") and x.act[3:].isdigit()}
    out = ""
    for j in range(2, C + 2):
        if j not in sent:
            continue
        what = "that reply" if j == 2 else "that confirmation"
        if j == C + 1:
            out += f" You then confirmed {what}; this last confirmation is not answered, so its delivery is unobservable."
        elif (j + 1) in got:
            out += (f" You then confirmed {what}, and Agent {other} confirms such confirmations: confirmation "
                    "observed: yes, so your confirmation was delivered.")
        else:
            out += (f" You then confirmed {what}, and Agent {other} confirms such confirmations: confirmation "
                    "observed: NO -- EXPECTED BUT NOT OBSERVED.")
    return out


def ledger(item: Item, local: Sequence[Obs], me: str, flags: bool = True) -> List[str]:
    if item.ack not in _CHAIN_REGIMES:
        return paer.ledger(item, local, me, flags)
    other = "B" if me == "A" else "A"
    local = list(local)
    out, n = [], 0
    for idx, o in enumerate(local):
        if not paer._content(o):
            continue
        n += 1
        msg, corr = paer._quoted(o.text), paer._is_correction(o)
        kind = ("correction stating a value" if corr and o.act == "assert" else
                "correction: " + paer._TYPE["retract"] if corr else paer._TYPE[o.act])
        after = local[idx + 1:]
        if o.kind == "sent":
            line = f"M{n}. You -> Agent {other}: \"{msg}\" [{kind}]."
            if flags:
                tag = ("(to your correction)" if corr else "(to your report)" if o.act in ("report", "report_flag")
                       else "(to your message")
                got = any(x.kind == "recv" and x.act == "ack" and tag in x.text for x in after)
                line += (" Reply expected: yes. Reply observed: yes, so it was delivered." if got else
                         " Reply expected: yes. Reply observed: NO -- EXPECTED BUT NOT OBSERVED.")
                if got and corr:
                    line += _chain_tail(item, local, idx, True, other)
        else:
            line = f"M{n}. Agent {other} -> you: \"{msg}\" [{kind}]."
            if flags:
                line += " You replied \"received\"; whether your reply arrived is not directly observable"
                if corr:
                    conf = any(x.kind == "recv" and x.act == "ack2" for x in after)
                    line += (", but Agent " + other + " confirms such replies: confirmation observed: yes, so "
                             "your reply was delivered." if conf else
                             ", but Agent " + other + " confirms such replies: confirmation observed: NO -- "
                             "EXPECTED BUT NOT OBSERVED.")
                    if conf:
                        line += _chain_tail(item, local, idx, False, other)
                else:
                    line += "."
        out.append(line)
    if not out:
        out.append("(You sent and received no messages.)")
    return out


def method_block(item: Item, local: Sequence[Obs], probe: Probe) -> str:
    parts = ["Provenance-aware reasoning procedure (uses only the rules and your own observations above):",
             "Provenance ledger:\n" + "\n".join("  " + x for x in ledger(item, local, probe.agent, flags=True)),
             paer.HISTORIES, paer.NESTED]
    return "\n".join(parts)


def render_method(method: str, item: Item, local: Sequence[Obs], probe: Probe, variant: int = 0) -> str:
    """PAER v1.1"""
    if method != "PAER11":
        raise ValueError(f"unknown PAER v1.1 method {method!r}")
    base = render_prompt(item, local, probe, variant)
    block = method_block(item, local, probe)
    q = question(item, probe)
    head, sep, tail = base.rpartition("\n\n" + q)
    assert sep, "question not found in the frozen prompt"
    return head + "\n\n" + block + sep + tail
