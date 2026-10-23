"""The deterministic transition function: how events update belief states.

Every event establishes its epistemic content as **common belief within its
audience** ``G`` (the agents who witness it). For a two-agent system this makes
precise the only operative privacy distinction: an event with ``audience = {A}``
is genuinely private to ``A`` (``B`` does not learn it happened), whereas
``audience = {A, B}`` is common between them. (With only two agents a "private
message A->B" and a "public announcement" share the witness set ``{A, B}`` and
therefore the same higher-order footprint; a substantive public/private split
requires >= 3 agents or a sender-only channel. This is documented in
``docs/formal_semantics.md``.)

Two update primitives
---------------------
``_fact_update(G, var, value, ...)`` -- the *fact* ``var = value`` becomes common
belief within ``G``: every normalized path over ``G`` (lengths ``1..D``) receives
a support. Used by observation / verification / correction.

``_attributed_update(G, speaker, var, value, ...)`` -- it becomes common belief
within ``G`` that *the speaker believes* ``var = value``: every normalized path
over ``G`` that ends in ``speaker`` receives a support (the empty prefix gives the
speaker's own belief, i.e. sincerity). Additionally each *other* recipient
``r`` makes a private *adoption attempt* at path ``(r,)`` -- this is where receipt
(the speaker's assertion is registered at ``(r, speaker)``) is kept separate from
acceptance (whether ``r`` adopts the value at ``(r,)`` depends on provenance-ranked
resolution, so a claim that conflicts with a higher-ranked prior belief is
received but not accepted). Used by claims / announcements / acknowledgments.

``RETRACTION`` deactivates the supports introduced by the targeted event (and any
that depend on it); surviving supports then determine the recomputed values.
"""

from __future__ import annotations

from typing import Iterable, Sequence

from .belief_state import BeliefState, Support
from .events import ATTRIBUTED_EVENTS, FACT_EVENTS, Event, EventKind
from .language import Agent, Value, enumerate_paths, normalize_path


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

    # (a) attributed belief: common belief in G that `speaker` believes var=value.
    #     Every normalized path over G ending in `speaker` (prefix length 0..D-1).
    for prefix in enumerate_paths(g, state.depth - 1):
        path = normalize_path(prefix + (speaker,))
        if 1 <= len(path) <= state.depth:
            state.add_support(path, var, support())

    # (b) receipt vs. acceptance: each other recipient privately attempts to
    #     adopt the value at its own first-order path. Whether the adoption
    #     *wins* is decided later by provenance-ranked resolution.
    if adopt:
        for r in g:
            if r == speaker:
                continue
            state.add_support((r,), var, support())


def apply_event(state: BeliefState, event: Event) -> BeliefState:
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
        # Acknowledgments confirm an already-circulating value, so they do not
        # trigger a fresh first-order adoption attempt (adopt=False); they only
        # make the acknowledger's belief common knowledge in the audience.
        adopt = event.kind != EventKind.ACKNOWLEDGMENT
        _attributed_update(
            state, event.audience, event.speaker, event.variable, event.value,
            event.reliability, event.event_id, event.timestamp, depends_on,
            adopt=adopt,
        )
    else:  # pragma: no cover - exhaustive over EventKind
        raise ValueError(f"unhandled event kind {event.kind}")
    return state


def apply_history(state: BeliefState, events: Sequence[Event]) -> BeliefState:
    """Apply a sequence of events in order, in place."""
    for event in events:
        apply_event(state, event)
    return state
