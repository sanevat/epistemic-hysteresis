"""The deterministic transition function"""

from __future__ import annotations

from enum import Enum
from typing import Iterable, Sequence

from .belief_state import BeliefState, Support
from .events import ATTRIBUTED_EVENTS, FACT_EVENTS, Event, EventKind, Reliability
from .language import Agent, Value, enumerate_paths, normalize_path


class AcceptancePolicy(str, Enum):
    """How a speaker's belief about a recipient is affected by its own assertions."""

    CONSERVATIVE = "conservative"
    STRICT_AGNOSTIC = "strict_agnostic"
    COOPERATIVE = "cooperative"


_ASSERTION_KINDS = frozenset(
    {EventKind.CLAIM, EventKind.PRIVATE_MESSAGE, EventKind.PUBLIC_ANNOUNCEMENT}
)


def _fact_update(
    state: BeliefState,
    group: Iterable[Agent],
    var: str,
    value: Value,
    reliability: int,
    event_id: str,
    timestamp: int,
    depends_on: frozenset[str],
) -> None:
    g = tuple(sorted(set(group)))
    witnesses = frozenset(g)
    for path in enumerate_paths(g, state.depth):
        if len(path) == 0:
            continue
        state.add_support(
            path, var,
            Support(value, reliability, timestamp, event_id, witnesses, depends_on),
        )


def _attributed_update(
    state: BeliefState,
    group: Iterable[Agent],
    speaker: Agent,
    var: str,
    value: Value,
    reliability: int,
    event_id: str,
    timestamp: int,
    depends_on: frozenset[str],
    adopt: bool = True,
) -> None:
    g = tuple(sorted(set(group) | {speaker}))
    witnesses = frozenset(g)
    support = lambda: Support(value, reliability, timestamp, event_id, witnesses, depends_on)

    for prefix in enumerate_paths(g, state.depth - 1):
        path = normalize_path(prefix + (speaker,))
        if 1 <= len(path) <= state.depth:
            state.add_support(path, var, support())

    if adopt:
        for r in g:
            if r == speaker:
                continue
            state.add_support((r,), var, support())


def apply_event(state: BeliefState, event: Event,
                policy: AcceptancePolicy = AcceptancePolicy.CONSERVATIVE) -> BeliefState:
    """Apply one event in place and return the (same) state."""
    depends_on = frozenset({event.event_id}) | (
        frozenset({event.in_reply_to}) if event.in_reply_to else frozenset())

    if event.kind == EventKind.RETRACTION:
        assert event.target_id is not None
        state.deactivate_by_event(event.target_id, witnessed_by=event.audience)
        return state

    assert event.variable is not None and event.value is not None

    if event.kind in FACT_EVENTS:
        _fact_update(
            state, event.audience, event.variable, event.value,
            event.reliability, event.event_id, event.timestamp, depends_on,
        )
    elif event.kind in ATTRIBUTED_EVENTS:
        assert event.speaker is not None
        adopt = event.kind != EventKind.ACKNOWLEDGMENT
        _attributed_update(
            state, event.audience, event.speaker, event.variable, event.value,
            event.reliability, event.event_id, event.timestamp, depends_on,
            adopt=adopt,
        )
        if policy != AcceptancePolicy.CONSERVATIVE and event.kind in _ASSERTION_KINDS:
            for r in event.audience:
                if r == event.speaker:
                    continue
                path = normalize_path((event.speaker, r))
                if policy == AcceptancePolicy.STRICT_AGNOSTIC:
                    state.clear_path(path, event.variable)
                elif policy == AcceptancePolicy.COOPERATIVE:
                    state.add_support(path, event.variable, Support(
                        event.value, Reliability.HEARSAY.value, event.timestamp,
                        event.event_id, frozenset(event.audience), depends_on))
    else:  # pragma: no cover - exhaustive over EventKind
        raise ValueError(f"unhandled event kind {event.kind}")
    return state


def apply_history(state: BeliefState, events: Sequence[Event],
                  policy: AcceptancePolicy = AcceptancePolicy.CONSERVATIVE) -> BeliefState:
    """Apply a sequence of events in order, in place."""
    for event in events:
        apply_event(state, event, policy=policy)
    return state
