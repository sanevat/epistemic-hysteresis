"""Evaluation: metrics and the scenario/agent scoring runner."""

from .metrics import (
    ExampleResult,
    QueryOutcome,
    accuracy_by_order,
    belief_action_consistency,
    correction_protocol_effectiveness,
    counterfactual_recovery_gap,
    first_order_accuracy,
    higher_order_attribution_accuracy,
    order_sensitivity,
    post_correction_error_rate,
    recovery_latency,
)
from .runner import score_scenario, score_with_mocks
from . import targets, reanalysis, robustness, manifest, causal, parser_eval

__all__ = [
    "targets", "reanalysis", "robustness", "manifest", "causal", "parser_eval",
    "QueryOutcome", "ExampleResult",
    "first_order_accuracy", "higher_order_attribution_accuracy", "accuracy_by_order",
    "post_correction_error_rate", "counterfactual_recovery_gap", "order_sensitivity",
    "belief_action_consistency", "correction_protocol_effectiveness", "recovery_latency",
    "score_scenario", "score_with_mocks",
]
