"""Agent interface and per-agent information isolation (Phase 2 core)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Protocol, Sequence

from ..formal.events import Event
from ..formal.language import Agent as AgentName
from ..formal.language import BeliefValue, Path


@dataclass(frozen=True)
class AgentView:
    """The events a single agent witnessed, in order."""

    agent: AgentName
    events: List[Event]


def agent_view(events: Sequence[Event], agent: AgentName) -> AgentView:
    """Filter a history to the events ``agent`` witnessed (is in the audience of)."""
    seen = [e for e in events if agent in e.audience]
    return AgentView(agent=agent, events=seen)


class Agent(Protocol):
    """Protocol for an agent that answers self-rooted epistemic queries."""

    name: AgentName

    def answer_value(self, path: Path, var: str) -> BeliefValue: ...
