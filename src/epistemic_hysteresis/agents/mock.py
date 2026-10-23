"""Deterministic mock agents for offline testing.

``MockAgent`` builds a *subjective* belief state from its own view and answers
self-rooted queries from it. Two styles are provided:

* ``"rational"`` -- answers coincide with the normative oracle for all paths
  rooted at the agent. Used to validate the pipeline and the isolation property.
* ``"naive_first_order"`` -- a deliberately theory-of-mind-blind agent that
  answers *every* question with its own first-order belief (it assumes the other
  agent believes whatever it believes). This is not a claim about real LLMs; it
  is a controllable stand-in used to check that the evaluation metrics actually
  detect higher-order attribution errors.

No randomness, no network, no API keys: these agents are pure functions of the
scenario history.
"""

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
            # world value is irrelevant to self-rooted (length>=1) queries; use a
            # placeholder so the subjective state is well-formed.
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
            # ignore the nesting; report own first-order belief for everything.
            return self._state.believed_value((self.name,), var)
        return self._state.believed_value(npath, var)


def build_mock_agents(events: Sequence, variables: Sequence[Variable],
                      agents: Sequence[AgentName], depth: int,
                      style: str = "rational") -> List[MockAgent]:
    return [
        MockAgent(a, agent_view(events, a), variables, agents, depth, style=style)
        for a in agents
    ]
