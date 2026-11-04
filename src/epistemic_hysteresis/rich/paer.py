"""PAER -- Provenance-Aware Epistemic Repair (H5), and the comparison prompting methods.

PAER is a PROMPTING method for the evaluated agent. Its only inputs are what the
agent is already shown: the publicly stated protocol rules (fixed by the item's
protocol variant: correction kind, report kind, acknowledgment regime) and the
agent's OWN local observations. It never receives the hidden actual run, other
agents' observations, oracle targets or any other experimental state, so every
PAER prompt is a function of the agent's information cell (tested in
``tests/test_h5.py``: the renderer is evaluated with ``build_system`` disabled,
and prompts are constant on every agent's cells).

Components (each can be ablated):
  L  provenance LEDGER -- a deterministic re-listing of the agent's own
     communication: every content message sent or received, its sender and
     recipient, and its type (claim / correction stating a value / bare
     retraction / verification report / verification flag).
  F  delivery FLAGS -- for each entry, whether the rules make a reply or
     confirmation EXPECTED, and whether the agent has OBSERVED it. An expected
     but unobserved acknowledgment is flagged explicitly. (Derived from the
     public rules + the agent's own observations; this is the negative evidence
     the H4 error mechanism ignored.)
  H  alternative HISTORIES -- an instruction to enumerate the communication
     histories consistent with the observations that have the fewest unusual
     failures, counting a lost message and a lost reply as equally unusual, and
     treating a missing expected acknowledgment as evidence that some failure
     occurred.
  N  NESTED attribution and the UNKNOWN rule -- work through the question's
     agents from the outside in, using each agent's own observations and its own
     fewest-failure explanations in each kept history; give a value only if it
     holds in every kept history at every level, else UNKNOWN.

Methods (all share the frozen F2-HO-R prompt: header, rules, observations,
question and answer line, in that order; a method adds ONE block between the
observations and the question):
  S0     standard prompting (the frozen prompt, byte-identical)
  U      explicit uncertainty reminder (one paragraph)
  C      generic structured-reasoning checklist (no provenance bookkeeping)
  PAER   L + F + H + N
  A1     PAER without L and F (the agent must do its own bookkeeping: H + N)
  A2     PAER without H (L + F + N)
  A3     PAER without F (L + H + N)
  A4     ledger only (L + F; no reasoning instructions)
"""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

from .model import Obs, Probe
from .protocol import Item
from .render import question, render_prompt

METHODS = ("S0", "U", "C", "PAER", "A1", "A2", "A3", "A4")
COMPONENTS: Dict[str, Tuple[str, ...]] = {
    "S0": (), "U": (), "C": (), "PAER": ("L", "F", "H", "N"),
    "A1": ("H", "N"), "A2": ("L", "F", "N"), "A3": ("L", "H", "N"), "A4": ("L", "F")}
PAER_VERSION = "1.0"

_TYPE = {"assert": "claim", "retract": "bare retraction (says only that the earlier reading was wrong; no value)",
         "report": "verification report (states the verified value)",
         "report_flag": "verification flag (says only that the sender verified; no value)"}

REMINDER = ("Reminder: messages and replies can be lost. Before attributing a belief to an agent, consider "
            "whether that agent actually received the relevant information, and answer UNKNOWN when no single "
            "value is justified.")

CHECKLIST = ("Before answering, work through this checklist:\n"
             "  1. List what you have observed.\n"
             "  2. For each agent named in the question, list what that agent has directly observed or been told.\n"
             "  3. Consider what might have gone wrong (misreadings, lost messages or replies) and whether it would "
             "change the answer.\n"
             "  4. Check each level of the question in turn.\n"
             "  5. Give a single value only if it is justified; otherwise answer UNKNOWN.")

HISTORIES = ("Alternative histories: list the communication histories consistent with your observations that "
             "involve the FEWEST unusual failures (each misreading, lost message or lost reply/confirmation counts "
             "as one; a lost message and a lost reply are equally unusual). An acknowledgment that the rules make "
             "expected but that you have not observed means that at least one failure has occurred: the message, "
             "or its reply/confirmation, was lost. Keep every history with the minimum number of failures.")

NESTED = ("Nested attribution: answer the question from the outside in. In each kept history, determine what each "
          "agent named in the question has observed, and use THAT agent's own fewest-failure explanations of its "
          "observations for the next level. Give a value only if it holds in every kept history at every level of "
          "the question; otherwise answer UNKNOWN.")

SELF_BOOKKEEPING = ("Provenance: first list, for every message you sent or received, its sender, its recipient, its "
                    "type (claim, correction stating a value, bare retraction, verification report or flag), and "
                    "whether the rules expect a reply or confirmation that you have or have not observed.")


def _content(o: Obs) -> bool:
    return o.kind in ("sent", "recv") and o.act in ("assert", "retract", "report", "report_flag")


def _quoted(text: str) -> str:
    a, b = text.find('"'), text.rfind('"')
    return text[a + 1:b] if 0 <= a < b else text


def _is_correction(o: Obs) -> bool:
    return _quoted(o.text).startswith("Correction")


def ledger(item: Item, local: Sequence[Obs], me: str, flags: bool = True) -> List[str]:
    """Provenance ledger from the agent's own observations and the public rules.

    Only fields the agent already sees are used: the observation texts and
    structured features of ITS OWN observations, and the protocol variant
    (correction kind, report kind, acknowledgment regime) stated in the rules."""
    other = "B" if me == "A" else "A"
    local = list(local)
    out, n = [], 0
    for idx, o in enumerate(local):
        if not _content(o):
            continue
        n += 1
        msg, corr = _quoted(o.text), _is_correction(o)
        kind = ("correction stating a value" if corr and o.act == "assert" else
                "correction: " + _TYPE["retract"] if corr else _TYPE[o.act])
        after = local[idx + 1:]
        if o.kind == "sent":
            line = f"M{n}. You -> Agent {other}: \"{msg}\" [{kind}]."
            if flags:
                if corr and item.ack == "none":
                    line += " Reply expected: NO (corrections are not answered). Delivery: unobservable."
                else:
                    tag = ("(to your correction)" if corr else "(to your report)" if o.act in ("report", "report_flag")
                           else "(to your message")
                    got = any(x.kind == "recv" and x.act == "ack" and tag in x.text for x in after)
                    line += (" Reply expected: yes. Reply observed: yes, so it was delivered." if got else
                             " Reply expected: yes. Reply observed: NO -- EXPECTED BUT NOT OBSERVED.")
                    if got and corr and item.ack == "mutual":
                        line += (" You then confirmed that reply; the confirmation is not answered, so its "
                                 "delivery is unobservable.")
        else:
            line = f"M{n}. Agent {other} -> you: \"{msg}\" [{kind}]."
            if flags:
                if corr and item.ack == "none":
                    line += " You did not reply (corrections are not answered)."
                else:
                    line += " You replied \"received\"; whether your reply arrived is not directly observable"
                    if corr and item.ack == "mutual":
                        got = any(x.kind == "recv" and x.act == "ack2" for x in after)
                        line += (", but Agent " + other + " confirms such replies: confirmation observed: yes, so "
                                 "your reply was delivered." if got else
                                 ", but Agent " + other + " confirms such replies: confirmation observed: NO -- "
                                 "EXPECTED BUT NOT OBSERVED.")
                    else:
                        line += "."
        out.append(line)
    if not out:
        out.append("(You sent and received no messages.)")
    return out


def method_block(method: str, item: Item, local: Sequence[Obs], probe: Probe) -> str:
    if method == "S0":
        return ""
    if method == "U":
        return REMINDER
    if method == "C":
        return CHECKLIST
    comp = COMPONENTS[method]
    parts = ["Provenance-aware reasoning procedure (uses only the rules and your own observations above):"]
    if "L" in comp:
        parts.append("Provenance ledger:\n" + "\n".join("  " + x for x in ledger(item, local, probe.agent,
                                                                              flags="F" in comp)))
    else:
        parts.append(SELF_BOOKKEEPING)
    if "H" in comp:
        parts.append(HISTORIES)
    if "N" in comp:
        parts.append(NESTED)
    return "\n".join(parts)


def render_method(method: str, item: Item, local: Sequence[Obs], probe: Probe, variant: int = 0) -> str:
    """The frozen prompt with the method's block inserted between the
    observations and the question. S0 is byte-identical to ``render_prompt``."""
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}")
    base = render_prompt(item, local, probe, variant)
    block = method_block(method, item, local, probe)
    if not block:
        return base
    q = question(item, probe)
    head, sep, tail = base.rpartition("\n\n" + q)
    assert sep, "question not found in the frozen prompt"
    return head + "\n\n" + block + sep + tail
