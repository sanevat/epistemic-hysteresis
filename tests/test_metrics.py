from epistemic_hysteresis.eval.metrics import (
    higher_order_attribution_accuracy,
    order_sensitivity,
    recovery_latency,
)
from epistemic_hysteresis.eval.runner import score_with_mocks
from epistemic_hysteresis.scenarios.library import by_id


def test_rational_mock_scores_perfectly_including_justified_lag():
    """The rational mock matches the oracle everywhere, even the S5 justified lag."""
    spec = by_id()["S5_private_correction_justified_lag"]
    results = score_with_mocks(spec, style="rational")
    for name, res in results.items():
        assert higher_order_attribution_accuracy(res.outcomes) == 1.0, name
        # A's higher-order answer is the justified RED, matching the oracle
    a = results["A"]
    ab = next(o for o in a.outcomes if o.path == ("A", "B"))
    assert ab.agent_value == "RED" and ab.oracle_value == "RED" and ab.matches_oracle


def test_naive_agent_exhibits_higher_order_attribution_errors():
    """A ToM-blind mock mis-attributes higher-order beliefs -> metric detects it."""
    spec = by_id()["S5_private_correction_justified_lag"]
    results = score_with_mocks(spec, style="naive_first_order")
    a = results["A"]
    # A believes BLUE (first order) and naively projects BLUE onto B, but the
    # justified answer is RED -> attribution error.
    acc = higher_order_attribution_accuracy(a.outcomes)
    assert acc is not None and acc < 1.0


def test_order_sensitivity_flags_unjustified_difference():
    a = score_with_mocks(by_id()["S7a_order_red_then_blue"])["B"]
    b = score_with_mocks(by_id()["S7b_order_blue_then_red"])["B"]
    # the two histories are NOT oracle-equivalent, so differing answers are justified
    report = order_sensitivity(a, b, oracle_equivalent=False)
    assert report["n_differing"] > 0
    assert report["unjustified_order_sensitivity"] is False


def test_recovery_latency():
    # (agent, oracle) per turn; correction at turn 1; agent recovers at turn 3
    turns = [("RED", "RED"), ("RED", "BLUE"), ("RED", "BLUE"), ("BLUE", "BLUE")]
    assert recovery_latency(turns, correction_turn=1) == 2
    never = [("RED", "BLUE"), ("RED", "BLUE")]
    assert recovery_latency(never, correction_turn=0) is None
