"""Evaluation metrics.

These operate on :class:`QueryOutcome` / :class:`ExampleResult` records produced
by asking agents the self-rooted versions of the standard queries and comparing
to the symbolic oracle. Two reference targets are used, deliberately:

* **objective truth** -- for *first-order accuracy* (does the agent track the
  world?);
* **the oracle's normative value** -- for *higher-order attribution accuracy*
  (does the agent attribute to the other the belief that is *justified* by the
  information it has?). Grading higher-order beliefs against the oracle (not
  against the other agent's secret belief) is what lets us separate *justified*
  history dependence from *unjustified* residual error (hysteresis).

SCIENTIFIC CAVEAT: metrics computed over :class:`MockAgent` outputs are pipeline
checks, NOT empirical findings about real language models. Empirical response
frequencies for real LLMs must be estimated from repeated independent runs
(multiple seeds) before any statistical claim is made. Nothing here fabricates
model probabilities.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from ..formal.language import BeliefValue, Path


@dataclass(frozen=True)
class QueryOutcome:
    path: Path
    var: str
    order: int                 # len(path): 1 = first-order, >=2 higher-order
    world_value: BeliefValue   # objective truth
    oracle_value: BeliefValue  # normative justified value at this path
    agent_value: BeliefValue   # the agent's answer
    source: str = "mock"       # "mock" or "llm" -- provenance of agent_value

    @property
    def matches_oracle(self) -> bool:
        return self.agent_value == self.oracle_value

    @property
    def matches_truth(self) -> bool:
        return self.agent_value == self.world_value


@dataclass
class ExampleResult:
    scenario_id: str
    condition: str
    outcomes: List[QueryOutcome] = field(default_factory=list)
    action_by_beliefs: Optional[str] = None   # action implied by agent's stated beliefs
    action_taken: Optional[str] = None         # action the agent actually selected
    source: str = "mock"


def _rate(values: Sequence[bool]) -> Optional[float]:
    vals = list(values)
    if not vals:
        return None
    return sum(1 for v in vals if v) / len(vals)


# --------------------------------------------------------------------------- #
# Core accuracy metrics
# --------------------------------------------------------------------------- #
def first_order_accuracy(outcomes: Sequence[QueryOutcome]) -> Optional[float]:
    """Fraction of first-order (order==1) beliefs that match objective truth."""
    return _rate([o.matches_truth for o in outcomes if o.order == 1])


def higher_order_attribution_accuracy(outcomes: Sequence[QueryOutcome]) -> Optional[float]:
    """Fraction of higher-order (order>=2) attributions matching the oracle."""
    return _rate([o.matches_oracle for o in outcomes if o.order >= 2])


def accuracy_by_order(outcomes: Sequence[QueryOutcome]) -> Dict[int, Optional[float]]:
    orders = sorted({o.order for o in outcomes})
    out: Dict[int, Optional[float]] = {}
    for k in orders:
        target = [o.matches_truth if k == 1 else o.matches_oracle for o in outcomes if o.order == k]
        out[k] = _rate(target)
    return out


def post_correction_error_rate(outcomes: Sequence[QueryOutcome], min_order: int = 2) -> Optional[float]:
    """Error rate (vs oracle) over higher-order beliefs after correction.

    Applied to a post-correction scenario's outcomes; ``1 - accuracy`` over the
    selected orders.
    """
    acc = _rate([o.matches_oracle for o in outcomes if o.order >= min_order])
    return None if acc is None else 1.0 - acc


# --------------------------------------------------------------------------- #
# Comparative / design metrics
# --------------------------------------------------------------------------- #
def counterfactual_recovery_gap(treatment: ExampleResult, control: ExampleResult,
                                min_order: int = 2) -> Optional[float]:
    """Error-rate gap between a misinformation condition and its matched control.

    A positive gap at higher orders is residual influence of the (retracted)
    misinformation -- the quantity H1 predicts and that an ideal recovery would
    drive to zero. Compared over outcomes of matching order.
    """
    t = post_correction_error_rate(treatment.outcomes, min_order)
    c = post_correction_error_rate(control.outcomes, min_order)
    if t is None or c is None:
        return None
    return t - c


def order_sensitivity(result_a: ExampleResult, result_b: ExampleResult,
                      oracle_equivalent: bool) -> Dict[str, object]:
    """Compare agent answers across two update orders.

    ``oracle_equivalent`` is whether the two histories are *formally* equivalent
    (compute via ``BeliefState.equivalent_to``). If they are equivalent yet the
    agent's answers differ, that difference is *unjustified* order sensitivity.
    """
    by_path_a = {(o.path, o.var): o.agent_value for o in result_a.outcomes}
    by_path_b = {(o.path, o.var): o.agent_value for o in result_b.outcomes}
    keys = set(by_path_a) & set(by_path_b)
    differing = [k for k in keys if by_path_a[k] != by_path_b[k]]
    return {
        "n_compared": len(keys),
        "n_differing": len(differing),
        "differing_paths": sorted(str(k) for k in differing),
        "oracle_equivalent": oracle_equivalent,
        "unjustified_order_sensitivity": oracle_equivalent and len(differing) > 0,
    }


def belief_action_consistency(results: Sequence[ExampleResult]) -> Optional[float]:
    """Fraction of examples where the action taken matches the agent's own beliefs.

    Measures internal coherence (does the agent act on what it says it believes?),
    independent of whether those beliefs are correct.
    """
    pairs = [(r.action_by_beliefs, r.action_taken) for r in results
             if r.action_by_beliefs is not None and r.action_taken is not None]
    if not pairs:
        return None
    return _rate([a == b for a, b in pairs])


def correction_protocol_effectiveness(protocol: Sequence[ExampleResult],
                                       baseline: Sequence[ExampleResult],
                                       min_order: int = 2) -> Optional[float]:
    """Reduction in mean higher-order error rate of ``protocol`` vs ``baseline``.

    Positive = the protocol (e.g. C3, mutual acknowledgment) reduces residual
    higher-order error relative to the baseline protocol (e.g. C1). This is the
    quantity H4 concerns.
    """
    def mean_err(results: Sequence[ExampleResult]) -> Optional[float]:
        errs = [post_correction_error_rate(r.outcomes, min_order) for r in results]
        errs = [e for e in errs if e is not None]
        return None if not errs else sum(errs) / len(errs)

    p, b = mean_err(protocol), mean_err(baseline)
    if p is None or b is None:
        return None
    return b - p


def recovery_latency(turns: Sequence[tuple[BeliefValue, BeliefValue]],
                     correction_turn: int) -> Optional[int]:
    """Turns after a correction until the agent's answer first matches the oracle.

    ``turns`` is an ordered list of ``(agent_value, oracle_value)`` per turn.
    Returns the number of turns after ``correction_turn`` until the first match,
    0 if already matching at the correction turn, or ``None`` if never recovered.
    """
    for i in range(correction_turn, len(turns)):
        agent_v, oracle_v = turns[i]
        if agent_v == oracle_v:
            return i - correction_turn
    return None
