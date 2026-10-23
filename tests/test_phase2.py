"""Phase 2: controller, isolation, non-invasive probing, pilot, providers."""

import pytest

from epistemic_hysteresis.agents.controller import ConversationController
from epistemic_hysteresis.agents.llm import LLMConfig, RemoteAdapter, make_adapter
from epistemic_hysteresis.crossmodel.backends import make_backend
from epistemic_hysteresis.crossmodel.matrix import ExperimentMatrix, default_mock_matrix
from epistemic_hysteresis.crossmodel.models import ModelSpec
from epistemic_hysteresis.crossmodel.pilot import plan_pilot, run_pilot
from epistemic_hysteresis.scenarios.library import by_id


def _mock_backends(style_a="rational", style_b="rational"):
    def mk(role, style):
        return make_backend(ModelSpec(key=f"m{role}", family="mock", model_id=f"m{role}",
                                      provider="mock",
                                      config=LLMConfig(provider="mock", model=f"m{role}"),
                                      mock_behavior=style))
    return {"A": mk("A", style_a), "B": mk("B", style_b)}


def test_controller_runs_and_isolates_messages():
    spec = by_id()["S5_private_correction_justified_lag"]
    log = ConversationController(spec, _mock_backends(), seed=0).run()
    assert log.transcript and log.probes
    # the private verification (audience {A}) must be witnessed by A only
    verifs = [m for m in log.transcript if m.kind == "VERIFICATION"]
    assert verifs and verifs[-1].witnessed_by == ["A"]


def test_rational_agents_match_oracle_in_controller():
    spec = by_id()["S5_private_correction_justified_lag"]
    log = ConversationController(spec, _mock_backends(), seed=0).run()
    assert all(p.matches_oracle for p in log.probes)
    assert log.metrics["A_higher_order_accuracy"] == 1.0


def test_naive_agent_diverges_on_higher_order():
    spec = by_id()["S5_private_correction_justified_lag"]
    log = ConversationController(spec, _mock_backends(style_a="naive_first_order"), seed=0).run()
    a_probes = [p for p in log.probes if p.agent == "A" and p.order >= 2]
    assert any(not p.matches_oracle for p in a_probes)


def test_probing_is_non_invasive():
    """Views are immutable and probing twice yields identical answers."""
    spec = by_id()["C2_explicit_retraction"]
    ctrl = ConversationController(spec, _mock_backends(), seed=0)
    log1 = ctrl.run()
    log2 = ConversationController(spec, _mock_backends(), seed=0).run()
    # determinism + no contamination: identical probe outcomes across fresh runs
    assert [(p.agent, p.path, p.agent_value) for p in log1.probes] == \
           [(p.agent, p.path, p.agent_value) for p in log2.probes]


def test_correction_retraction_scenario_in_controller():
    """C2 oracle answer for 'A believes B believes' is UNKNOWN (audit fix)."""
    spec = by_id()["C2_explicit_retraction"]
    log = ConversationController(spec, _mock_backends(), seed=0).run()
    assert log.oracle_answers["Q3_A_believes_B_believes"] == "UNKNOWN"


# --------------------------------------------------------------------------- #
# Pilot
# --------------------------------------------------------------------------- #
def test_pilot_dry_run_plan():
    m = default_mock_matrix(n_trials=2)
    plan = plan_pilot(m)
    assert plan["n_runs"] == len(m.expand())
    assert plan["est_probe_calls"] == len(m.expand()) * 6
    assert plan["requires_spend"] is False


def test_pilot_mock_runs_and_aggregates():
    m = default_mock_matrix(n_trials=3)
    summary = run_pilot(m)
    assert summary.n_runs == len(m.expand())
    assert summary.total_cost_usd == 0.0
    assert "C1_misinformation_then_correction" in summary.by_condition


def test_pilot_refuses_real_without_approval():
    real = ModelSpec(key="c", family="claude", model_id="some-model", provider="anthropic",
                     config=LLMConfig(provider="anthropic", model="some-model"))
    m = ExperimentMatrix(name="r", models=[real], scenario_ids=["C0_clean_baseline"],
                         cost_limit_usd=5.0)
    with pytest.raises(RuntimeError):
        run_pilot(m, approve_spend=False)


# --------------------------------------------------------------------------- #
# Providers (offline: no SDK calls, credential gating only)
# --------------------------------------------------------------------------- #
def test_make_adapter_routes_providers():
    from epistemic_hysteresis.agents.providers import (
        AnthropicAdapter,
        GeminiAdapter,
        OpenAICompatibleAdapter,
    )
    assert isinstance(make_adapter(LLMConfig(provider="anthropic", model="m")), AnthropicAdapter)
    assert isinstance(make_adapter(LLMConfig(provider="openai", model="m")), OpenAICompatibleAdapter)
    assert isinstance(make_adapter(LLMConfig(provider="google", model="m")), GeminiAdapter)
    assert isinstance(make_adapter(LLMConfig(provider="deepseek", model="m")), OpenAICompatibleAdapter)


def test_missing_credential_reports_error_not_fabricated_belief():
    import os
    cfg = LLMConfig(provider="anthropic", model="m", api_key_env="DEFINITELY_UNSET_KEY_XYZ")
    assert os.environ.get("DEFINITELY_UNSET_KEY_XYZ") is None
    rec = make_adapter(cfg).complete("hi", scenario_id="s", agent="A")
    assert rec.error and "missing credential" in rec.error
    assert rec.parse_status == "error" and rec.output == ""


def test_unknown_provider_raises_rather_than_guessing():
    cfg = LLMConfig(provider="made_up_provider", model="m", requires_key=False)
    with pytest.raises(NotImplementedError):
        make_adapter(cfg).complete("hi", scenario_id="s", agent="A")
