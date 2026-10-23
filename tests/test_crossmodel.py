import pytest

from epistemic_hysteresis.agents.llm import LLMConfig
from epistemic_hysteresis.agents.prompting import parse_answer, render_prompt
from epistemic_hysteresis.crossmodel import (
    BatchRunner,
    ExperimentMatrix,
    ModelSpec,
    PairingPolicy,
    PairType,
    default_mock_matrix,
    make_pairs,
    stats,
)
from epistemic_hysteresis.formal.language import UNKNOWN


def _mock(key, family, **kw):
    return ModelSpec(key=key, family=family, model_id=f"mock-{key}", provider="mock",
                     config=LLMConfig(provider="mock", model=f"mock-{key}"), **kw)


# --------------------------------------------------------------------------- #
# Pairing / matrix expansion
# --------------------------------------------------------------------------- #
def test_make_pairs_homogeneous_and_both_role_orders():
    models = [_mock("gpt", "gpt"), _mock("claude", "claude")]
    pairs = make_pairs(models, PairingPolicy())
    homo = [p for p in pairs if p[2] == PairType.HOMOGENEOUS]
    hetero = [p for p in pairs if p[2] == PairType.HETEROGENEOUS]
    assert len(homo) == 2                       # (gpt,gpt), (claude,claude)
    assert len(hetero) == 2                     # (gpt,claude) and (claude,gpt) -- directional
    assert (hetero[0][0].key, hetero[0][1].key) != (hetero[1][0].key, hetero[1][1].key)


def test_same_family_not_counted_as_heterogeneous():
    models = [_mock("qwen-7b", "qwen", size_params_b=7.0),
              _mock("qwen-72b", "qwen", size_params_b=72.0)]
    pairs = make_pairs(models, PairingPolicy())
    assert all(p[2] == PairType.HOMOGENEOUS for p in pairs if p[0].family == p[1].family)
    # cross-size same family pair is excluded from heterogeneous by default
    assert not any(p[2] == PairType.HETEROGENEOUS for p in pairs)


def test_matrix_expand_counts():
    m = ExperimentMatrix(
        name="t", models=[_mock("a", "fa"), _mock("b", "fb")],
        scenario_ids=["C0_clean_baseline", "C1_misinformation_then_correction"],
        pairing=PairingPolicy(), n_trials=3,
    )
    runs = m.expand()
    # pairs: 2 homo + 2 hetero(directional) = 4; x2 scenarios x3 trials = 24
    assert len(runs) == 24
    assert all(r.seed == r.trial for r in runs)


# --------------------------------------------------------------------------- #
# Prompt render / parse round trip
# --------------------------------------------------------------------------- #
def test_prompt_render_and_parse_roundtrip():
    from epistemic_hysteresis.formal.events import EventFactory
    from epistemic_hysteresis.formal.language import Variable

    f = EventFactory()
    events = [f.claim("A", ["B"], "loc", "RED")]
    prompt = render_prompt("B", events, [Variable("loc", ("RED", "BLUE"))], ("B", "A"), "loc")
    assert "Agent A" in prompt and "loc" in prompt
    assert parse_answer("reasoning...\nANSWER: RED", ("RED", "BLUE")) == ("RED", "value")
    assert parse_answer("ANSWER: UNKNOWN", ("RED", "BLUE")) == (UNKNOWN, "unknown")
    assert parse_answer("I think it is blue", ("RED", "BLUE")) == ("BLUE", "value")
    # unparseable -> flagged as parse_failure, NOT silently a belief
    val, status = parse_answer("sorry, I cannot determine that", ("RED", "BLUE"))
    assert val is UNKNOWN and status == "parse_failure"


# --------------------------------------------------------------------------- #
# Batch runner (mock) + safety gates
# --------------------------------------------------------------------------- #
def test_batch_runner_mock_produces_records():
    m = default_mock_matrix(n_trials=3)
    res = BatchRunner().run(m)
    assert len(res.records) == len(m.expand())
    assert res.total_calls > 0
    assert res.total_cost_usd == 0.0            # mock prices are zero
    # every record has the core metrics
    r = res.records[0]
    assert "higher_order_attribution_accuracy" in r.metrics
    assert r.model_a_family and r.model_b_family


def test_runner_refuses_real_provider_without_budget():
    real = ModelSpec(key="x", family="gpt", model_id="gpt-x", provider="openai",
                     config=LLMConfig(provider="openai", model="gpt-x"))
    m = ExperimentMatrix(name="r", models=[real], scenario_ids=["C0_clean_baseline"],
                         cost_limit_usd=0.0)
    with pytest.raises(RuntimeError):
        BatchRunner().run(m)


def test_runner_max_calls_stops_early():
    m = default_mock_matrix(n_trials=5)
    m.max_calls = 4
    res = BatchRunner().run(m)
    assert res.stopped_early and "max_calls" in res.stop_reason


# --------------------------------------------------------------------------- #
# Stats
# --------------------------------------------------------------------------- #
def test_bootstrap_and_permutation():
    mean, lo, hi = stats.bootstrap_ci([1.0, 1.0, 0.0, 1.0, 0.0], seed=1)
    assert lo is not None and lo <= mean <= hi
    res = stats.permutation_test([1, 1, 1, 1], [0, 0, 0, 0], n_perm=500, seed=1)
    assert res["p_value"] is not None and res["diff"] == 1.0


def test_h6_homogeneous_vs_heterogeneous_runs():
    res = BatchRunner().run(default_mock_matrix(n_trials=10))
    report = stats.homogeneous_vs_heterogeneous(res.records, condition="C1", seed=0)
    assert report["homogeneous"]["n"] > 0 and report["heterogeneous"]["n"] > 0
    assert report["p_value"] is not None
    # falsifiable: we assert the machinery reports a p-value, NOT any direction


def test_scaling_summary_has_two_sizes():
    res = BatchRunner().run(default_mock_matrix(n_trials=5))
    summary = stats.scaling_summary(res.records, family="qwen")
    assert set(summary.keys()) == {"7.0B", "72.0B"}


def test_recovery_gap_by_pair():
    res = BatchRunner().run(default_mock_matrix(n_trials=8))
    gaps = stats.recovery_gap_by_pair(res.records, "C1", "C0")
    assert gaps  # at least one pair has both conditions
    for v in gaps.values():
        assert "gap_control_minus_treatment" in v
