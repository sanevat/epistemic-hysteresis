"""The symbolic oracle: deterministic ground truth for epistemic queries.

The oracle wraps a :class:`~epistemic_hysteresis.formal.belief_state.BeliefState`
produced by applying a scenario history, and answers two kinds of question:

* ``value(path, var)`` -- *what value* does the agent-stack ``path`` attribute to
  ``var``? (Answers "where is the document?", "what does A believe B believes?")
  Returns a concrete value or :data:`UNKNOWN`.
* ``holds(formula)`` -- does an epistemic *formula* hold? (Boolean entailment
  queries and unit-test assertions.)

The oracle is the *normative reference*: it computes the epistemically
**justified** state given the history. LLM responses are later graded against
it. A divergence between two oracle-equivalent histories is therefore
*unjustified* path dependence (hysteresis); a divergence the oracle itself
predicts is *justified* history dependence. Nothing here is probabilistic and
nothing is learned -- it is a closed-form function of the event history.
"""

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

    # -- value queries ------------------------------------------------------ #
    def value(self, path: Sequence[Agent], var: str) -> BeliefValue:
        return self.state.believed_value(path, var)

    # -- formula queries ---------------------------------------------------- #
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
    """The six canonical queries of the folder-style scenarios (RQ examples).

    Given a variable and the two agent names, produces the oracle's expected
    answers for Q1-Q5 (value queries over increasing belief depth) and leaves
    Q6 (belief->action) to the scenario's own decision rule.
    """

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
