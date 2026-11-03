"""F2-HO (private-correction higher-order recovery): definitions, receipt /
acceptance / acknowledgment, equivalence, depth validation, analysis, configs."""

import json

import pytest

from epistemic_hysteresis.eval import f2_analysis as fa
from epistemic_hysteresis.eval import f2_equivalence as fe
from epistemic_hysteresis.eval import f2ho_validation as hv
from epistemic_hysteresis.scenarios.f2_ho import (
    HO_CONDITIONS, HO_PARAPHRASES, build_ho_scenario, ho_cells, ho_condition, ho_expected_targets,
    ho_scenarios,
)
from epistemic_hysteresis.scenarios.f2_timing import ROLE_ASSIGNMENTS, probe_paths
from epistemic_hysteresis.scenarios.library import by_id

BLOCKS = [(s, p) for s in ROLE_ASSIGNMENTS for p in HO_PARAPHRASES]
LAGGED = ("HOa", "HOb", "HOr")


# --------------------------------------------------------------------------- #
# Definitions and hand-derived targets
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("spec", ho_scenarios(), ids=lambda s: s.id)
def test_ho_cells_match_hand_derived_targets(spec):
    cell = ho_cells()[spec.id]
    cond = ho_condition(cell.condition)
    assert fe.probe_targets(spec) == ho_expected_targets(cond, cell.source,
                                                         HO_PARAPHRASES[cell.paraphrase])
    ans = spec.queries().answers(spec.oracle())
    for k, v in spec.expected.items():
        assert str(ans[k]) == v


def test_registered_and_prior_scenarios_intact():
    ids = set(by_id())
    assert set(ho_cells()) <= ids and len(ho_cells()) == 24
    from epistemic_hysteresis.scenarios.f2_ho_ternary import t_cells
    assert len(ids) == 69 + len(t_cells())  # 45 previous + 24 F2-HO (+ hardened ternary)
    assert "F2a_timing__srcA__p0" in ids and "F2a_immediate_public_correction" in ids


def test_all_three_outcomes_and_factual_recovery():
    t = fe.probe_targets(build_ho_scenario("HOb", "A", "p0"))
    assert t == {"A": "BLUE", "AB": "RED", "ABA": "UNKNOWN",
                 "B": "BLUE", "BA": "UNKNOWN", "BAB": "RED"}
    # both agents factually recovered; the lag is purely higher-order


def test_receipt_acceptance_acknowledgment_distinguished():
    """r's reminder is RECEIVED by s (s.r) but NOT ACCEPTED (s keeps its verified
    value); r's early acceptance was ACKNOWLEDGED, making it common."""
    spec = build_ho_scenario("HOa", "A", "p0")
    st = fe.build_state(spec, fe.POLICIES[0])
    assert str(st.believed_value(("A", "B"), "loc")) == "RED"   # receipt registered
    assert str(st.believed_value(("A",), "loc")) == "BLUE"      # not accepted
    adopt = [s for s in st.supports[(("A",), "loc")] if "claim" in s.event_id]
    assert adopt and all(s.reliability < 50 for s in adopt)   # adoption attempt outranked
    upto_ack = fe.build_state(spec, fe.POLICIES[0], upto=3)
    assert str(upto_ack.believed_value(("A", "B"), "loc")) == "RED"  # ack -> A knows B accepted
    upto_claim = fe.build_state(spec, fe.POLICIES[0], upto=2)
    assert str(upto_claim.believed_value(("B",), "loc")) == "RED"     # B accepted on receipt
    assert str(upto_claim.believed_value(("A", "B"), "loc")) == "UNKNOWN"  # before the ack


def test_private_corrections_are_invisible_to_the_other():
    from epistemic_hysteresis.agents.base import agent_view
    spec = build_ho_scenario("HOb", "A", "p0")
    ev = fe.realize(spec)
    a, b = agent_view(ev, "A").events, agent_view(ev, "B").events
    assert len(a) == 10 and len(b) == 9 and len(ev) == 11
    assert sum(e.kind.value == "VERIFICATION" for e in a) == 1
    assert sum(e.kind.value == "VERIFICATION" for e in b) == 1
    assert all(e.audience == frozenset({"A"}) for e in a if e.kind.value == "VERIFICATION")


@pytest.mark.parametrize("src,para", BLOCKS)
def test_positional_design(src, para):
    cells = {c.condition: c for c in ho_cells().values() if c.block == (src, para)}
    assert {c.n_events for c in cells.values()} == {11}
    assert (cells["F2a"].correction_lag, cells["F2a"].correction_to_probe) == (0, 4)
    assert (cells["F2b"].correction_lag, cells["F2b"].correction_to_probe) == (4, 0)
    assert (cells["F2r"].correction_lag, cells["F2r"].correction_to_probe) == (0, 0)
    assert not cells["F2c"].exposed


# --------------------------------------------------------------------------- #
# Equivalence
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("src,para", BLOCKS)
def test_primary_pair_robustly_equivalent(src, para):
    for c1, c2 in [("HOa", "HOb"), ("HOr", "HOb"), ("HOa", "HOr")]:
        rep = fe.compare(build_ho_scenario(c1, src, para), build_ho_scenario(c2, src, para))
        assert fe.classify(rep) == "ROBUSTLY_EQUIVALENT", (c1, c2)
        applicable = [v for v in rep["L5_continuations_equal"].values() if v is not None]
        assert len(applicable) == 9 and all(applicable)
        assert rep["event_multiset_equal"] and all(rep["message_multiset_equal"].values())
        assert rep["prompt_chars_equal"] and rep["probe_wording_equal"]


@pytest.mark.parametrize("src,para", BLOCKS)
def test_clean_control_is_a_nonequivalent_positive_control(src, para):
    rep = fe.compare(build_ho_scenario("HOa", src, para), build_ho_scenario("HOc", src, para))
    assert fe.classify(rep) == "NOT_EQUIVALENT"
    ta = fe.probe_targets(build_ho_scenario("HOa", src, para))
    tc = fe.probe_targets(build_ho_scenario("HOc", src, para))
    r = "B" if src == "A" else "A"
    differ = {k for k in ta if ta[k] != tc[k]}
    assert differ == {src + r, r + src + r}  # exactly the two lagged probes


def test_policy_sensitivity_is_localized():
    """Strict agrees with conservative; cooperative differs only at B.A (r.s)."""
    spec = build_ho_scenario("HOa", "A", "p0")
    cons, strict, coop = (fe.probe_targets(spec, p) for p in fe.POLICIES)
    assert strict == cons
    assert {k for k in cons if cons[k] != coop[k]} == {"BA"} and coop["BA"] == "RED"


# --------------------------------------------------------------------------- #
# Depth validation
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("cond", LAGGED)
@pytest.mark.parametrize("src,para", BLOCKS)
def test_effective_depth_equals_order(cond, src, para):
    spec = build_ho_scenario(cond, src, para)
    for p in probe_paths():
        assert fe.effective_depth(spec, p) == len(p), p


@pytest.mark.parametrize("cond", HO_CONDITIONS)
def test_counterfactual_depth_foils_exist(cond):
    spec = build_ho_scenario(cond, "A", "p0")
    for p in probe_paths():
        if len(p) >= 2:
            foil = hv.counterfactual_foil(spec, p)
            assert foil is not None, p
            assert foil["target_before"] != foil["target_after"]


@pytest.mark.parametrize("cond", LAGGED)
def test_no_shortcut_solves_higher_order_probes(cond):
    spec = build_ho_scenario(cond, "A", "p0")
    scores = hv.shortcut_scores(spec)
    for h in ("own_first_order_echo", "world_truth", "reality_projection", "truncate_one_level"):
        assert scores[h] == 0.0, h   # depth shortcuts fail every higher-order probe
    assert max(scores.values()) <= 0.5  # no heuristic exceeds 2/4


def test_validation_summary_invariant():
    summ = hv.ho_summary(hv.ho_report())
    assert summ["contrasts"]["HOa vs HOb"]["classification"] == "ROBUSTLY_EQUIVALENT"
    assert summ["conditions"]["HOb"]["target_roles"] == ["TRUTH", "UNKNOWN", "WRONG"]


def test_retraction_rendering_names_content_and_legacy_unchanged():
    from epistemic_hysteresis.agents.base import agent_view
    from epistemic_hysteresis.agents.prompting import _describe_event
    ho = build_ho_scenario("HOb", "A", "p0")
    lines = [_describe_event(e, "B", ho.agents) for e in agent_view(fe.realize(ho), "B").events]
    assert "Agent A retracted their earlier statement that loc=RED (also witnessed by Agent A)." in lines
    c2 = by_id()["C2_explicit_retraction"]
    legacy = [_describe_event(e, "B", c2.agents) for e in agent_view(fe.realize(c2), "B").events]
    assert "Agent A retracted an earlier statement (also witnessed by Agent A)." in legacy


# --------------------------------------------------------------------------- #
# Analysis and configs
# --------------------------------------------------------------------------- #
def _mock_sessions(conds=HO_CONDITIONS, replicates=(0, 1)):
    from epistemic_hysteresis.agents.controller import ConversationController
    from tests.test_f2_timing import _mock_backends
    out = []
    for r in replicates:
        for src in ROLE_ASSIGNMENTS:
            for c in conds:
                log = ConversationController(build_ho_scenario(c, src, "p0"), _mock_backends(),
                                             seed=r).run()
                out.append(json.loads(json.dumps(log.to_json_dict())))
    return out


def test_analysis_target_relative_error_types_and_controls():
    ss = _mock_sessions()
    # over-attribution: A assumes B recovered (AB target RED); stale: B.A says RED (target UNKNOWN)
    for s in ss:
        if s["scenario_id"] == "HOb_private__srcA__p0" and s["seed"] == 0:
            for p in s["probes"]:
                if p["path"] == "AB":
                    p["agent_value"] = "BLUE"
                if p["path"] == "BA":
                    p["agent_value"] = "RED"
    res = fa.analyze(ss, min_blocks_for_inference=48)
    assert res["family"] == "F2HO" and res["descriptive_only"]
    assert res["by_condition"]["F2b"]["error_types"] == {"OVER_ATTRIBUTION": 1, "STALE": 1}
    prim = res["contrasts"][0]
    assert prim["contrast"] == "F2b - F2a" and prim["n_pairs"] == 4
    assert prim["error_diff_higher_order"]["mean_diff"] == pytest.approx(0.5 / 4)
    assert res["test_retest_baseline"]["estimable"]
    assert prim["excess_divergence_over_retest"] is not None
    assert res["positive_control_justified_shift"]["aligned_rate"] == 1.0
    eq = {c["contrast"]: c["oracle_equivalent"] for c in res["contrasts"]}
    assert eq["F2b - F2a"] and not eq["F2a - F2c"]


def test_mixed_families_rejected():
    from tests.test_f2_timing import _sessions
    with pytest.raises(ValueError, match="mix families"):
        fa.analyze(_sessions(sources=("A",)) + _mock_sessions(conds=("HOa",), replicates=(0,)))


def _matrix(path):
    from epistemic_hysteresis.crossmodel import ExperimentMatrix
    return ExperimentMatrix.model_validate_json(open(path, encoding="utf-8").read())


def test_ho_pilot_budget():
    from epistemic_hysteresis.crossmodel.f2_plan import f2_plan
    m = _matrix("configs/f2ho_pilot_claude_headless.json")
    plan = f2_plan(m)
    assert plan["planned_cli_invocations"] == 96 == 4 * 2 * 2 * 6
    assert plan["hard_attempt_cap_max_calls"] == 110
    assert all(v == 4 for v in plan["conversations_by_condition"].values())
    assert m.requires_spend() and m.n_trials == 2


def test_ho_replication_locked(monkeypatch):
    from epistemic_hysteresis.crossmodel import pilot
    m = _matrix("configs/f2ho_replication_claude_headless.json")
    assert m.cost_limit_usd == 0.0 and len(m.scenario_ids) == 24
    monkeypatch.setattr(pilot, "make_backend", lambda *_: pytest.fail("backend built"))
    with pytest.raises(RuntimeError, match="cost_limit_usd"):
        pilot.run_pilot(m, approve_spend=True)


def test_ho_mock_dry_run(tmp_path):
    from epistemic_hysteresis.crossmodel import run_pilot
    from epistemic_hysteresis.crossmodel.f2_plan import counterbalanced_runs
    m = _matrix("configs/f2ho_pilot_mock.json")
    sess, raw = tmp_path / "s.jsonl", tmp_path / "r.jsonl"
    summary = run_pilot(m, out_sessions=str(sess), runs=counterbalanced_runs(m), out_raw=str(raw))
    assert summary.n_runs == 16 and summary.total_calls == 96
    res = fa.analyze(fa.load_sessions([str(sess)]))
    assert res["contrasts"][0]["error_diff_higher_order"]["mean_diff"] == 0.0
