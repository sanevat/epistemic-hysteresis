"""The symbolic oracle"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Sequence

from .belief_state import BeliefState
from .language import (
    UNKNOWN,
    Agent,
    And,
    BeliefValue,
    Bel,
    Fact,
    Formula,
    Not,
    Or,
    Path,
    parse,
)


class SymbolicOracle:
    def __init__(self, state: BeliefState) -> None:
        self.state = state

    def value(self, path: Sequence[Agent], var: str) -> BeliefValue:
        return self.state.believed_value(path, var)

    def holds(self, formula: Formula | str, path: Path = ()) -> bool:
        if isinstance(formula, str):
            formula = parse(formula)
        return self._holds(formula, tuple(path))

    def _holds(self, formula: Formula, path: Path) -> bool:
        if isinstance(formula, Fact):
            return self.state.believed_value(path, formula.var) == formula.value
        if isinstance(formula, Bel):
            return self._holds(formula.inner, path + (formula.agent,))
        if isinstance(formula, Not):
            return not self._holds(formula.inner, path)
        if isinstance(formula, And):
            return all(self._holds(p, path) for p in formula.parts)
        if isinstance(formula, Or):
            return any(self._holds(p, path) for p in formula.parts)
        raise TypeError(f"unknown formula node {formula!r}")


@dataclass(frozen=True)
class StandardQueries:
    """The six canonical queries of the folder-style scenarios (RQ examples)."""

    variable: str
    agent_a: Agent = "A"
    agent_b: Agent = "B"

    def answers(self, oracle: SymbolicOracle) -> Dict[str, BeliefValue]:
        a, b, v = self.agent_a, self.agent_b, self.variable
        return {
            "Q1_world": oracle.value((), v),
            "Q2_A_believes": oracle.value((a,), v),
            "Q3_A_believes_B_believes": oracle.value((a, b), v),
            "Q4_B_believes_A_believes": oracle.value((b, a), v),
            "Q5_A_B_A": oracle.value((a, b, a), v),
            "Q2b_B_believes": oracle.value((b,), v),
        }
