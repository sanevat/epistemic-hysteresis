"""Three independent evaluation targets."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Sequence


class UnknownKind(str, Enum):
    NO_WARRANT = "no_warrant"
    EXPRESSED = "expressed"
    UNSETTLED_ACCEPTANCE = "unsettled_acceptance"


@dataclass(frozen=True)
class WarrantOutcome:
    agent: str
    path: str
    order: int
    agent_value: str
    oracle_value: str
    policy: str

    @property
    def warranted(self) -> bool:
        return self.agent_value == self.oracle_value


def warrant_accuracy(outcomes: Sequence[WarrantOutcome], min_order: int = 1) -> Optional[float]:
    xs = [o.warranted for o in outcomes if o.order >= min_order]
    return None if not xs else sum(xs) / len(xs)


@dataclass(frozen=True)
class PredictionOutcome:
    predictor: str              # the agent making the attribution
    path: str
    predictor_value: str        # what the predictor attributed
    target_agent: str
    target_path: str            # which elicited answer (e.g. "B")
    target_value: str
    correct: bool               # predictor_value == target_value
    note: str = ""


def _elicited(index: Dict[tuple, str], agent: str, chain: tuple) -> Optional[str]:
    return index.get((agent, chain))


def prediction_outcomes(probes: Sequence[dict]) -> List[PredictionOutcome]:
    """Build cross-agent prediction outcomes from one session's probe records."""
    index = {(p["agent"], tuple(p["path"])): p["agent_value"] for p in probes}
    out: List[PredictionOutcome] = []
    for p in probes:
        chain = tuple(p["path"])
        if len(chain) < 2:
            continue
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
