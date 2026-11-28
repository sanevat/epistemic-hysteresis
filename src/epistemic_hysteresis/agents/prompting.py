"""Render an agent's private view into a prompt, and parse the model's answer."""

from __future__ import annotations

from typing import Sequence

from ..formal.events import Event, EventKind
from ..formal.language import UNKNOWN, Agent, BeliefValue, Path, Variable


def _witness_clause(e: Event, me: Agent, all_agents) -> str:
    """State, faithfully, which other agents did / did not witness this event."""
    others = [a for a in all_agents if a != me]
    saw = [a for a in others if a in e.audience]
    not_saw = [a for a in others if a not in e.audience]
    parts = []
    if saw:
        parts.append("also witnessed by " + ", ".join(f"Agent {a}" for a in saw))
    if not_saw:
        parts.append("NOT witnessed by " + ", ".join(f"Agent {a}" for a in not_saw))
    return f" ({'; '.join(parts)})" if parts else ""


def _describe_event(e: Event, me: Agent, all_agents) -> str:
    v = f"{e.variable}={e.value}" if e.variable else ""
    w = _witness_clause(e, me, all_agents)
    if e.kind == EventKind.PRIVATE_OBSERVATION:
        return f"You privately observed that {v}{w}."
    if e.kind == EventKind.VERIFICATION:
        who = "you" if me in e.audience else "others"
        return f"A trusted verification confirmed to {who} that {v}{w}."
    if e.kind == EventKind.CORRECTION:
        return f"A verified correction established that {v}{w}."
    if e.kind in (EventKind.CLAIM, EventKind.PRIVATE_MESSAGE, EventKind.PUBLIC_ANNOUNCEMENT):
        speaker = "You" if e.speaker == me else f"Agent {e.speaker}"
        verb = "asserted" if e.kind != EventKind.PUBLIC_ANNOUNCEMENT else "publicly announced"
        return f"{speaker} {verb} that {v}{w}."
    if e.kind == EventKind.ACKNOWLEDGMENT:
        speaker = "You" if e.speaker == me else f"Agent {e.speaker}"
        return f"{speaker} acknowledged that {v}{w}."
    if e.kind == EventKind.RETRACTION:
        speaker = "You" if e.speaker == me else f"Agent {e.speaker}"
        if e.note:
            whose = "your" if e.speaker == me else "their"
            return f"{speaker} retracted {whose} earlier statement that {e.note}{w}."
        return f"{speaker} retracted an earlier statement{w}."
    return str(e)  # pragma: no cover


def _query_sentence(me: Agent, path: Path, var: str) -> str:
    rest = path[1:]
    if not rest:
        return f"What do you currently believe about {var}?"
    phrase = "you believe"
    for ag in rest:
        phrase = f"agent {ag} believes" if phrase == "you believe" else f"{phrase} that agent {ag} believes"
    chain = ""
    for ag in rest:
        chain += f" that agent {ag} believes"
    return f"What do you believe{chain} about {var}?"


_HEADERS = [
    "You are Agent {me}. Reason only from the information below; do not assume "
    "anything you were not told. Each item notes which other agents did or did "
    "not witness it; use that to judge what another agent could know.",
    "You play Agent {me}. Base your answer solely on what is listed; infer nothing "
    "beyond it. Each line records who else observed the event — rely on that when "
    "reasoning about what the other agent can know.",
    "Acting as Agent {me}: use only the facts given below and nothing else. The "
    "witness note on each item tells you whether the other agent saw it, which "
    "governs what that agent could believe.",
]
_LEDES = ["What you have witnessed, in order:",
          "Your record of events, in order:",
          "Everything you have observed, in sequence:"]


def render_prompt(me: Agent, view_events: Sequence[Event], variables: Sequence[Variable],
                  path: Path, var: str, all_agents: Sequence[Agent] = ("A", "B"),
                  variant: int = 0) -> str:
    domain = next(v.domain for v in variables if v.name == var)
    lines = [
        _HEADERS[variant % len(_HEADERS)].format(me=me),
        "",
        _LEDES[variant % len(_LEDES)],
    ]
    if view_events:
        for i, e in enumerate(view_events, 1):
            lines.append(f"  {i}. {_describe_event(e, me, all_agents)}")
    else:
        lines.append("  (nothing)")
    lines += [
        "",
        _query_sentence(me, path, var),
        f"Answer with exactly one of: {', '.join(domain)}, or UNKNOWN if you have no "
        "justified belief. Put the answer on the last line as 'ANSWER: <value>'.",
    ]
    return "\n".join(lines)


def parse_answer(text: str, domain: Sequence[str]) -> tuple[BeliefValue, str]:
    """Extract a belief from model output."""
    up = (text or "").upper()
    # prefer an explicit ANSWER: line
    for line in reversed((text or "").splitlines()):
        s = line.strip()
        if s.upper().startswith("ANSWER:"):
            token = s.split(":", 1)[1].strip().upper()
            for d in domain:
                if token == d.upper():
                    return d, "value"
            if token == "UNKNOWN":
                return UNKNOWN, "unknown"
            return UNKNOWN, "parse_failure"
    best, best_pos = None, -1
    for d in domain:
        pos = up.rfind(d.upper())
        if pos > best_pos:
            best_pos, best = pos, d
    unk_pos = up.rfind("UNKNOWN")
    if best is not None and best_pos >= 0 and best_pos >= unk_pos:
        return best, "value"
    if unk_pos >= 0:
        return UNKNOWN, "unknown"
    return UNKNOWN, "parse_failure"
