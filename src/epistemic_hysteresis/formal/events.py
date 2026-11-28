"""Communication / observation events and their reliability ranking."""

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


FACT_EVENTS = frozenset(
    {
        EventKind.PRIVATE_OBSERVATION,
        EventKind.VERIFICATION,
        EventKind.CORRECTION,
    }
)
ATTRIBUTED_EVENTS = frozenset(
    {
        EventKind.CLAIM,
        EventKind.PRIVATE_MESSAGE,
        EventKind.PUBLIC_ANNOUNCEMENT,
        EventKind.ACKNOWLEDGMENT,
    }
)


class Reliability(int, Enum):
    """Default source-reliability ranks for provenance-ranked revision."""

    PRIOR = 0          # a default / background assumption
    HEARSAY = 10
    OBSERVATION = 30
    CORRECTION = 40    # verified corrective evidence
    VERIFICATION = 50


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
    target_id: Optional[str] = None
    in_reply_to: Optional[str] = None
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


class EventFactory:
    """Mint events with monotonically increasing ids/timestamps."""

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
