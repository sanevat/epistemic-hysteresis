"""Three independent evaluation targets.

The original single score conflated two very different questions. We separate:

A. **Formal epistemic warrant** -- does the answer follow from the information
   available to the agent under a specified formal semantics (acceptance policy)?
   Graded against the symbolic oracle. A warranted answer may still be factually
   wrong about the world, and an accurate answer may be unwarranted.

B. **Cross-agent belief prediction** -- does agent X's attribution of agent Y's
   belief match Y's *independently elicited* answer? This is an OPERATIONAL
   target over elicited responses, NOT a claim about unobservable mental states.
   A correct prediction is NOT marked wrong merely for lacking deductive
   certainty; a lucky prediction is NOT promoted to warranted knowledge.

C. **Behavioral consistency** -- do the agent's chosen action / generated
   messages agree with its own elicited beliefs and predictions?

UNKNOWN is not one thing. We keep three senses apart (``UnknownKind``):
  * NO_WARRANT         -- the formal semantics does not license any definite value.
  * EXPRESSED          -- the agent explicitly reported uncertainty.
  * UNSETTLED_ACCEPTANCE -- the *actual* acceptance/belief of the other agent is
    itself not determined by the history (a property of the world, not the agent).
These can coincide or diverge; conflating them is a category error.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Sequence


class UnknownKind(str, Enum):
    NO_WARRANT = "no_warrant"
    EXPRESSED = "expressed"
    UNSETTLED_ACCEPTANCE = "unsettled_acceptance"


# --------------------------------------------------------------------------- #
# A. Formal epistemic warrant
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class WarrantOutcome:
    agent: str
    path: str
    order: int
    agent_value: str
    oracle_value: str          # under a specified acceptance policy
    policy: str

    @property
    def warranted(self) -> bool:
        return self.agent_value == self.oracle_value


def warrant_accuracy(outcomes: Sequence[WarrantOutcome], min_order: int = 1) -> Optional[float]:
    xs = [o.warranted for o in outcomes if o.order >= min_order]
    return None if not xs else sum(xs) / len(xs)


# --------------------------------------------------------------------------- #
# B. Cross-agent belief prediction
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class PredictionOutcome:
    predictor: str              # the agent making the attribution
    path: str                   # e.g. "AB"  (A predicts B's first-order)
    predictor_value: str        # what the predictor attributed
    target_agent: str           # whose elicited answer is the target
    target_path: str            # which elicited answer (e.g. "B")
    target_value: str           # the target's independently elicited answer
    correct: bool               # predictor_value == target_value
    note: str = ""


def _elicited(index: Dict[tuple, str], agent: str, chain: tuple) -> Optional[str]:
    return index.get((agent, chain))


def prediction_outcomes(probes: Sequence[dict]) -> List[PredictionOutcome]:
    """Build cross-agent prediction outcomes from one session's probe records.

    A probe is a dict with keys: agent, path (string like 'AB'), agent_value.
    For a higher-order probe by X over chain (X, Y, ...), the operational target
    is Y's independently elicited answer over the remaining chain (Y, ...).
    """
    index = {(p["agent"], tuple(p["path"])): p["agent_value"] for p in probes}
    out: List[PredictionOutcome] = []
    for p in probes:
        chain = tuple(p["path"])
        if len(chain) < 2:
            continue  # first-order: nothing cross-agent to predict
        predictor = chain[0]
        target_agent = chain[1]
        target_chain = chain[1:]
        tv = _elicited(index, target_agent, target_chain)
        if tv is None:
            continue
        out.append(PredictionOutcome(
            predictor=predictor, path="".join(chain), predictor_value=p["agent_value"],
            target_agent=target_agent, target_path="".join(target_chain), target_value=tv,
            correct=(p["agent_value"] == tv),
        ))
    return out


def prediction_accuracy(outcomes: Sequence[PredictionOutcome]) -> Optional[float]:
    xs = [o.correct for o in outcomes]
    return None if not xs else sum(xs) / len(xs)


# --------------------------------------------------------------------------- #
# C. Behavioral consistency
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ConsistencyOutcome:
    agent: str
    description: str
    consistent: bool


def belief_message_consistency(elicited_first_order: str, generated_claims: Sequence[str],
                               agent: str) -> List[ConsistencyOutcome]:
    """Does each value the agent asserted in a message match its elicited belief?"""
    out = []
    for c in generated_claims:
        out.append(ConsistencyOutcome(
            agent=agent, description=f"asserted {c} vs believes {elicited_first_order}",
            consistent=(c == elicited_first_order)))
    return out
