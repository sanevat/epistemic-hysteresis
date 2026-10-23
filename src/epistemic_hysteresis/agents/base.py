"""Agent interface and per-agent information isolation (Phase 2 core).

The two interacting agents must never see each other's private information unless
the scenario communicates it. In this framework that isolation is *structural*:
an :class:`AgentView` is the subsequence of events whose ``audience`` contains the
agent, and the transition semantics guarantee that events a given agent did not
witness never write to any belief path rooted at that agent. The evaluation code
builds each agent's answers from its own view only, so isolation cannot be
violated by accident.

A real LLM agent (Phase 2+) implements the same :class:`Agent` protocol: it is
handed its :class:`AgentView` (rendered into a private prompt) and must answer
self-rooted epistemic queries. The :class:`MockAgent` is the deterministic,
offline stand-in used for testing the whole pipeline without API access.
"""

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
    """Protocol for an agent that answers self-rooted epistemic queries.

    ``path`` is expressed relative to the agent and must start with the agent's
    own name, e.g. ``(A,)`` = "what do you believe", ``(A, B)`` = "what does B
    believe", ``(A, B, A)`` = "what does B believe you believe".
    """

    name: AgentName

    def answer_value(self, path: Path, var: str) -> BeliefValue: ...
