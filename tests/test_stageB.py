"""Stage B preparation tests: matched pairs, estimand, parser validation,
power grid, harness labeling, and the prepared generative agent."""

import pytest

from epistemic_hysteresis.scenarios.library import by_id
from epistemic_hysteresis.scenarios.matched_pairs import matched_pairs, pair_scenarios


# --------------------------------------------------------------------------- #
# Matched pairs + formal equivalence (Task 1)
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("spec", pair_scenarios(), ids=lambda s: s.id)
def test_pair_scenarios_hand_verified(spec):
    ans = spec.queries().answers(spec.oracle())
    for k, v in spec.expected.items():
        assert str(ans[k]) == v, f"{spec.id}:{k}"


def test_matched_pair_equivalence_matches_declared():
    b = by_id()
    for mp in matched_pairs():
        eq = b[mp.h1].build_state().equivalent_to(b[mp.h2].build_state())
        assert eq == mp.expected_equivalent, mp.id


def test_order_pair_is_tightest_control():
    """MP1 halves share the identical event multiset, differ only in order."""
    b = by_id()
    h1 = b["MP_order_claim_then_verify"].events
    h2 = b["MP_order_verify_then_claim"].events
    kinds1 = sorted((e.kind, e.value) for e in h1)
    kinds2 = sorted((e.kind, e.value) for e in h2)
    assert kinds1 == kinds2  # same events, different order


# --------------------------------------------------------------------------- #
# Estimand (Task 2 / causal)
# --------------------------------------------------------------------------- #
def test_history_dependent_error_tv():
    from epistemic_hysteresis.eval.causal import history_dependent_error, tv_distance
    assert tv_distance(["BLUE", "BLUE"], ["BLUE", "BLUE"]) == 0.0
    assert tv_distance(["BLUE", "BLUE"], ["RED", "RED"]) == 1.0
    # identical distributions -> HDE 0; disjoint -> HDE 1
    h = {"AB": ["BLUE", "BLUE", "RED"]}
    assert history_dependent_error(h, h)["mean_hde"] == 0.0
    r = history_dependent_error({"AB": ["BLUE", "BLUE"]}, {"AB": ["RED", "RED"]})
    assert r["mean_hde"] == 1.0


def test_justified_shift_control():
    from epistemic_hysteresis.eval.causal import justified_shift
    # oracle differs on AB; model also differs -> aligned
    r = justified_shift({"AB": ["BLUE"]}, {"AB": ["RED"]},
                        {"AB": "BLUE"}, {"AB": "RED"})
    assert r["AB"]["aligned"] is True


# --------------------------------------------------------------------------- #
# Free-form parser validation (Task 3)
# --------------------------------------------------------------------------- #
def test_parser_false_acceptance_ceiling():
    from epistemic_hysteresis.eval.parser_eval import evaluate_parser
    r = evaluate_parser()
    # pre-registered ceiling: no ambiguous/non-confirmed message becomes a
    # confirmed belief update
    assert r["false_acceptance_rate"] <= 0.02, r["false_acceptance_count"]
    assert r["kind_accuracy"] >= 0.85
    assert r["confirmed_recall"] == 1.0


def test_generative_agent_prepared_with_stub_adapter():
    """LLMDialogueAgent generates via an adapter and the controller parses it."""
    from epistemic_hysteresis.agents.freeform import LLMDialogueAgent
    from epistemic_hysteresis.agents.speech_acts import parse_message, ActKind

    class _Stub:
        def complete(self, prompt, *, scenario_id, agent):
            from epistemic_hysteresis.agents.llm import RunRecord
            return RunRecord(scenario_id=scenario_id, agent=agent, provider="stub",
                             model="stub", temperature=0.0, seed=None, prompt=prompt,
                             output="I believe loc=RED.")

    ag = LLMDialogueAgent("A", "loc", ("RED", "BLUE"), _Stub())
    msg = ag.speak()
    assert msg and ag.records  # generated a message and logged the raw record
    assert parse_message(msg, "loc", ("RED", "BLUE")).kind == ActKind.ASSERT


# --------------------------------------------------------------------------- #
# Power reassessment (Task 5) + harness labeling (Task 4)
# --------------------------------------------------------------------------- #
def test_power_grid_depends_on_assumptions():
    from epistemic_hysteresis.crossmodel.power import power_grid
    g = power_grid(n_sims=150)["grid"]
    # larger effect / smaller clustering -> higher power
    assert g["effect=0.3,cluster_sd=0.05"] > g["effect=0.1,cluster_sd=0.25"]


def test_crossmodel_config_labels_harnesses_distinctly():
    import json
    from epistemic_hysteresis.crossmodel import ExperimentMatrix
    m = ExperimentMatrix.model_validate_json(open("configs/stageB_crossmodel.json").read())
    harnesses = {x.key: x.harness for x in m.models}
    assert harnesses["claude"] == "claude_headless" and harnesses["gpt"] == "api"


def test_stageB_headless_budget_bounded():
    from epistemic_hysteresis.crossmodel import ExperimentMatrix
    m = ExperimentMatrix.model_validate_json(open("configs/stageB_claude_headless.json").read())
    assert len(m.expand()) * 6 == 120 and m.max_calls == 132
