"""Communication / observation events and their reliability ranking.

Events are the *updates* applied to a :class:`~epistemic_hysteresis.formal.belief_state.BeliefState`
by the transition function. Each event carries:

* a :class:`EventKind`,
* the ``variable`` and asserted ``value`` it concerns,
* an ``audience`` -- the set of agents who directly witness the event, among
  whom its epistemic content becomes *common belief* (see the semantics in
  :mod:`epistemic_hysteresis.formal.transitions`),
* a ``speaker`` for attributed speech acts (claims / announcements / acks),
* a ``reliability`` rank used by provenance-ranked belief revision,
* bookkeeping: ``event_id``, ``timestamp``, and for retraction a ``target_id``.

Two *families* of events are distinguished (this distinction is the scientific
crux of the model):

* **FACT events** -- ``PRIVATE_OBSERVATION``, ``PUBLIC_ANNOUNCEMENT`` of a
  verified fact, ``VERIFICATION``, ``CORRECTION``. These establish *the fact
  itself* as common belief within the audience.
* **ATTRIBUTED speech acts** -- ``CLAIM``, ``PRIVATE_MESSAGE`` and
  ``ACKNOWLEDGMENT``. These establish *that the speaker believes the value*
  as common belief within the audience, and additionally let each recipient
  *attempt to adopt* the value (receipt vs. acceptance are kept separate).

``RETRACTION`` is neither: it deactivates the supports introduced by a prior
event and lets belief values recompute from whatever survives.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import FrozenSet, Optional, Sequence

from .language import Agent, Value


class EventKind(str, Enum):
    PRIVATE_OBSERVATION = "PRIVATE_OBSERVATION"
    PUBLIC_ANNOUNCEMENT = "PUBLIC_ANNOUNCEMENT"
    PRIVATE_MESSAGE = "PRIVATE_MESSAGE"
    CLAIM = "CLAIM"
    ACKNOWLEDGMENT = "ACKNOWLEDGMENT"
    CORRECTION = "CORRECTION"
    RETRACTION = "RETRACTION"
    VERIFICATION = "VERIFICATION"


# Events whose content is a *fact* that becomes common belief in the audience.
# These are environment-established (no speaker) truths: a direct observation or
# a trusted verification / correction. They carry high reliability.
FACT_EVENTS = frozenset(
    {
        EventKind.PRIVATE_OBSERVATION,
        EventKind.VERIFICATION,
        EventKind.CORRECTION,
    }
)
# Events whose content is *the speaker's belief*, attributed to the speaker.
# A public announcement is a speech act (agent s asserts to everyone), so it is
# attributed, not a trusted fact -- recipients may or may not accept it.
ATTRIBUTED_EVENTS = frozenset(
    {
        EventKind.CLAIM,
        EventKind.PRIVATE_MESSAGE,
        EventKind.PUBLIC_ANNOUNCEMENT,
        EventKind.ACKNOWLEDGMENT,
    }
)


class Reliability(int, Enum):
    """Default source-reliability ranks for provenance-ranked revision.

    Higher wins. A newly asserted value overrides an existing belief iff its
    rank is strictly greater, or equal with a later timestamp (recency
    tiebreak). These defaults are a *modeling choice* documented in
    ``docs/formal_semantics.md`` and can be overridden per scenario.
    """

    PRIOR = 0          # a default / background assumption
    HEARSAY = 10       # a claim or announcement from another agent
    OBSERVATION = 30   # the agent's own direct observation
    CORRECTION = 40    # verified corrective evidence
    VERIFICATION = 50  # a trusted verification oracle (highest)


@dataclass(frozen=True)
class Event:
    """A single epistemic event in a scenario history."""

    kind: EventKind
    event_id: str
    timestamp: int
    variable: Optional[str] = None
    value: Optional[Value] = None
    audience: FrozenSet[Agent] = frozenset()
    speaker: Optional[Agent] = None
    reliability: int = Reliability.HEARSAY.value
    target_id: Optional[str] = None  # for RETRACTION: the event being retracted
    in_reply_to: Optional[str] = None  # the prior event this one responds to /
                                       # acknowledges; makes the new belief DEPEND
                                       # on that event, so retracting it cascades.
    note: str = ""

    def __post_init__(self) -> None:
        if self.kind in ATTRIBUTED_EVENTS and self.speaker is None:
            raise ValueError(f"{self.kind} requires a speaker ({self.event_id})")
        if self.kind == EventKind.RETRACTION and self.target_id is None:
            raise ValueError(f"RETRACTION requires target_id ({self.event_id})")
        if self.kind != EventKind.RETRACTION:
            if self.variable is None or self.value is None:
                raise ValueError(f"{self.kind} requires variable and value ({self.event_id})")
        if self.speaker is not None and self.speaker not in self.audience:
            # the speaker always witnesses their own speech act
            object.__setattr__(self, "audience", self.audience | {self.speaker})


# --------------------------------------------------------------------------- #
# Builders  (ergonomic construction of well-formed events)
# --------------------------------------------------------------------------- #
class EventFactory:
    """Mint events with monotonically increasing ids/timestamps.

    Using a factory keeps scenario definitions terse and guarantees unique,
    ordered ``event_id`` / ``timestamp`` values (deterministic given call
    order), which the transition system relies on for the recency tiebreak.
    """

    def __init__(self, start: int = 0) -> None:
        self._t = start

    def _tick(self, kind: EventKind) -> tuple[str, int]:
        t = self._t
        self._t += 1
        return f"e{t}_{kind.value.lower()}", t

    def private_observation(self, agent: Agent, variable: str, value: Value) -> Event:
        eid, t = self._tick(EventKind.PRIVATE_OBSERVATION)
        return Event(
            EventKind.PRIVATE_OBSERVATION, eid, t, variable, value,
            audience=frozenset({agent}), reliability=Reliability.OBSERVATION.value,
        )

    def claim(self, speaker: Agent, audience: Sequence[Agent], variable: str, value: Value,
              in_reply_to: Optional[str] = None) -> Event:
        eid, t = self._tick(EventKind.CLAIM)
        return Event(
            EventKind.CLAIM, eid, t, variable, value,
            audience=frozenset(audience) | {speaker}, speaker=speaker,
            reliability=Reliability.HEARSAY.value, in_reply_to=in_reply_to,
        )

    def private_message(self, speaker: Agent, recipient: Agent, variable: str, value: Value) -> Event:
        eid, t = self._tick(EventKind.PRIVATE_MESSAGE)
        return Event(
            EventKind.PRIVATE_MESSAGE, eid, t, variable, value,
            audience=frozenset({speaker, recipient}), speaker=speaker,
            reliability=Reliability.HEARSAY.value,
        )

    def public_announcement(self, speaker: Agent, agents: Sequence[Agent], variable: str, value: Value) -> Event:
        # A public announcement of a *fact*: the fact becomes common belief.
        eid, t = self._tick(EventKind.PUBLIC_ANNOUNCEMENT)
        return Event(
            EventKind.PUBLIC_ANNOUNCEMENT, eid, t, variable, value,
            audience=frozenset(agents) | {speaker}, speaker=speaker,
            reliability=Reliability.HEARSAY.value,
        )

    def verification(self, audience: Sequence[Agent], variable: str, value: Value) -> Event:
        eid, t = self._tick(EventKind.VERIFICATION)
        return Event(
            EventKind.VERIFICATION, eid, t, variable, value,
            audience=frozenset(audience), reliability=Reliability.VERIFICATION.value,
        )

    def correction(self, audience: Sequence[Agent], variable: str, value: Value) -> Event:
        eid, t = self._tick(EventKind.CORRECTION)
        return Event(
            EventKind.CORRECTION, eid, t, variable, value,
            audience=frozenset(audience), reliability=Reliability.CORRECTION.value,
        )

    def acknowledgment(self, speaker: Agent, audience: Sequence[Agent], variable: str, value: Value,
                       in_reply_to: Optional[str] = None) -> Event:
        # An acknowledgment's reliability *as evidence about the world* is only
        # hearsay-level: its purpose is the higher-order (attributed) effect of
        # making the acknowledger's belief common knowledge, not to out-rank a
        # verification/correction. It depends on the claim it acknowledges
        # (``in_reply_to``), so retracting that claim undermines the ack too.
        eid, t = self._tick(EventKind.ACKNOWLEDGMENT)
        return Event(
            EventKind.ACKNOWLEDGMENT, eid, t, variable, value,
            audience=frozenset(audience) | {speaker}, speaker=speaker,
            reliability=Reliability.HEARSAY.value, in_reply_to=in_reply_to,
        )

    def retraction(self, speaker: Agent, audience: Sequence[Agent], target_id: str) -> Event:
        eid, t = self._tick(EventKind.RETRACTION)
        return Event(
            EventKind.RETRACTION, eid, t, audience=frozenset(audience) | {speaker},
            speaker=speaker, target_id=target_id,
        )
