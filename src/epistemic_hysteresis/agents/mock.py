"""Deterministic mock agents for offline testing."""

from __future__ import annotations

from typing import List, Sequence

from ..formal.belief_state import BeliefState
from ..formal.language import Agent as AgentName
from ..formal.language import BeliefValue, Path, Variable, normalize_path
from ..formal.transitions import apply_history
from .base import AgentView, agent_view


class MockAgent:
    def __init__(self, name: AgentName, view: AgentView, variables: Sequence[Variable],
                 agents: Sequence[AgentName], depth: int, style: str = "rational") -> None:
        if style not in {"rational", "naive_first_order"}:
            raise ValueError(f"unknown mock style {style!r}")
        self.name = name
        self.view = view
        self.style = style
        self._state = BeliefState(agents=tuple(agents), depth=depth)
        for v in variables:
            self._state.declare(v, v.domain[0])
        apply_history(self._state, view.events)

    def subjective_oracle(self):
        """A SymbolicOracle over this agent's subjective state (for Q6 actions)."""
        from ..formal.oracle import SymbolicOracle

        return SymbolicOracle(self._state)

    def answer_value(self, path: Path, var: str) -> BeliefValue:
        npath = normalize_path(path)
        if not npath or npath[0] != self.name:
            raise ValueError(f"agent {self.name} can only answer self-rooted paths, got {path}")
        if self.style == "naive_first_order":
            return self._state.believed_value((self.name,), var)
        return self._state.believed_value(npath, var)


def build_mock_agents(events: Sequence, variables: Sequence[Variable],
                      agents: Sequence[AgentName], depth: int,
                      style: str = "rational") -> List[MockAgent]:
    return [
        MockAgent(a, agent_view(events, a), variables, agents, depth, style=style)
        for a in agents
    ]
