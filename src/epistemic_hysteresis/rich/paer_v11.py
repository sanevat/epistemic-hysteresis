"""PAER v1.1 -- PAER v1.0 with the provenance ledger generalized to confirmation
chains (H8). PAER v1.0 (``rich/paer.py``) is NOT modified and stays the frozen
reference; this module only adds a new, separately versioned method.

Why a new version (docs/h8_preregistration.md)
----------------------------------------------
Genuine depth-4 and depth-5 items need a confirmation chain longer than the
single "mutual" confirmation PAER v1.0 was written for. Rendered verbatim on such
items, v1.0's ledger is incomplete for the source (it does not list the later
confirmations) and, for the recipient, contains a FALSE sentence: it says that
whether the recipient's reply arrived "is not directly observable", although a
received confirmation shows that it arrived (formal check:
``h8_design.ledger_validity``).

What changes
------------
ONLY the ledger line of the correction under the chain regimes "mutual2" and
"mutual3". It describes every link the agent took part in, with the same flag
vocabulary as v1.0 ("confirmation observed: yes, so ... was delivered" /
"NO -- EXPECTED BUT NOT OBSERVED" / "is not answered, so its delivery is
unobservable"). Every other line, the H (histories) and N (nested attribution)
blocks, the block position and every method other than PAER are byte-identical
to v1.0; on the v1.0 regimes (none / delivery / mutual) v1.1 renders exactly the
v1.0 prompt (tested on every earlier frozen prompt).

Like v1.0, v1.1 reads only the public rules and the agent's own observations.
"""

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
    """Sentences for the confirmation links after the reply to the correction.

    Links j = 2 .. C+1: f2 source->recipient, f3 recipient->source, f4 source->recipient.
    The agent describes each link it SENT; whether that link was confirmed is read
    from its own later observations (the next link, ``ack{j+1}``)."""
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
        return paer.ledger(item, local, me, flags)          # v1.0 regimes: identical by construction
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
    """PAER v1.1: the frozen prompt with the v1.1 block between observations and question."""
    if method != "PAER11":
        raise ValueError(f"unknown PAER v1.1 method {method!r}")
    base = render_prompt(item, local, probe, variant)
    block = method_block(item, local, probe)
    q = question(item, probe)
    head, sep, tail = base.rpartition("\n\n" + q)
    assert sep, "question not found in the frozen prompt"
    return head + "\n\n" + block + sep + tail
