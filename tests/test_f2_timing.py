"""F2 correction-timing family: definitions, layered oracle equivalence, matched
stimuli, non-invasive probing, paired evaluation, power, and run configs."""

import json
from collections import Counter

import pytest

from epistemic_hysteresis.eval import f2_analysis as fa
from epistemic_hysteresis.eval import f2_equivalence as fe
from epistemic_hysteresis.formal.language import UNKNOWN
from epistemic_hysteresis.scenarios.f2_timing import (
    CONDITIONS, PARAPHRASES, ROLE_ASSIGNMENTS, build_scenario, f2_cells, f2_scenarios, probe_paths,
)
from epistemic_hysteresis.scenarios.library import by_id

BLOCKS = [(s, p) for s in ROLE_ASSIGNMENTS for p in PARAPHRASES]


# --------------------------------------------------------------------------- #
# Definitions
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("spec", f2_scenarios(), ids=lambda s: s.id)
def test_f2_cells_match_hand_derived_targets(spec):
    ans = spec.queries().answers(spec.oracle())
    for k, v in spec.expected.items():
        assert str(ans[k]) == v, f"{spec.id}:{k}"
    # all six probes (incl. B.A.B, absent from StandardQueries) under every policy
    truth = spec.variables[0].world_value
    for pol in fe.POLICIES:
        assert set(fe.probe_targets(spec, pol).values()) == {truth}, pol


def test_family_registered_and_legacy_preserved():
    s = by_id()
    assert {c.scenario_id for c in f2_cells().values()} <= set(s)
    assert len(f2_cells()) == len(CONDITIONS) * len(ROLE_ASSIGNMENTS) * len(PARAPHRASES) == 24
    # legacy F2a/F2b are untouched: 2 and 4 events, as committed in 3aa6308
    assert [e.kind.value for e in s["F2a_immediate_public_correction"].events] == [
        "PRIVATE_OBSERVATION", "VERIFICATION"]
    assert len(s["F2b_delayed_public_correction"].events) == 4


@pytest.mark.parametrize("src,para", BLOCKS)
def test_positional_design(src, para):
    cells = {c.condition: c for c in f2_cells().values() if c.block == (src, para)}
    assert {c.n_events for c in cells.values()} == {8}
    a, b, r = cells["F2a"], cells["F2b"], cells["F2r"]
    assert (a.correction_lag, a.correction_to_probe) == (0, 4)
    assert (b.correction_lag, b.correction_to_probe) == (4, 0)
    assert (r.correction_lag, r.correction_to_probe) == (0, 0)   # recency matched to F2b
    assert not cells["F2c"].exposed and a.exposed and b.exposed
    for c in (a, b, r):  # the fixed-length identity behind the residual confound
        assert c.misinformation_onset + 3 + c.correction_lag + 1 + c.correction_to_probe == 8


def test_role_assignment_is_exact_mirror():
    swap = {"A": "B", "B": "A"}
    for cond in CONDITIONS:
        a = build_scenario(cond, "A", "p0").events
        b = build_scenario(cond, "B", "p0").events
        for ea, eb in zip(a, b):
            assert (ea.kind, ea.variable, ea.value) == (eb.kind, eb.variable, eb.value)
            assert swap.get(ea.speaker, ea.speaker) == eb.speaker
            assert swap.get(ea.agent, ea.agent) == eb.agent
            assert sorted(swap[x] for x in ea.audience or []) == sorted(eb.audience or [])


# --------------------------------------------------------------------------- #
# Layered oracle equivalence
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("src,para", BLOCKS)
def test_primary_pair_robustly_equivalent_and_matched(src, para):
    rep = fe.compare(build_scenario("F2a", src, para), build_scenario("F2b", src, para))
    assert fe.classify(rep) == "ROBUSTLY_EQUIVALENT"
    assert all(rep["L2_projection_equal"].values()) and rep["L4_provenance_equal"]
    assert rep["L5_all_continuations_equal"]
    assert rep["event_multiset_equal"] and not rep["order_identical"]
    assert all(rep["message_multiset_equal"].values())
    assert rep["prompt_chars_equal"] and rep["probe_wording_equal"]
    assert rep["correction_wording_equal"]


@pytest.mark.parametrize("src,para", BLOCKS)
def test_clean_control_same_truth_but_not_fully_equivalent(src, para):
    """F2c shares every terminal target with F2a yet is NOT provenance-equivalent:
    withdrawing the correction separates them. Same truth != same epistemic state."""
    rep = fe.compare(build_scenario("F2a", src, para), build_scenario("F2c", src, para))
    assert all(rep["L1_targets_equal"].values()) and all(rep["L2_projection_equal"].values())
    assert not rep["L4_provenance_equal"]
    assert rep["L5_continuations_equal"]["withdraw the correction"] is False
    assert rep["prompt_chars_equal"]  # value tokens are length-matched


def test_legacy_pair_is_confounded():
    rep = fe.audit_legacy_pair()
    assert all(rep["L2_projection_equal"].values())
    assert rep["n_events"] == [2, 4] and not rep["event_multiset_equal"]
    assert not rep["prompt_chars_equal"]
    assert rep["recipient_exposed"] == {"F2a_immediate_public_correction": False,
                                        "F2b_delayed_public_correction": True}


def test_effective_depth_function():
    for spec in f2_scenarios():
        assert {fe.effective_depth(spec, p) for p in probe_paths()} == {1}  # no depth foils
    f4 = by_id()["F4_depth3_foil"]
    assert fe.effective_depth(f4, ("A", "B")) == 2
    assert fe.effective_depth(f4, ("A", "B", "A")) == 2  # A.B.A == A.B: second-order suffices


def test_misbelief_duration_is_the_manipulation():
    a = fe.misbelief_duration(build_scenario("F2a", "A", "p0"), "REJECTED")
    b = fe.misbelief_duration(build_scenario("F2b", "A", "p0"), "REJECTED")
    assert all(b[k] - a[k] == 4 for k in a)  # four more steps held the wrong value
    assert set(fe.misbelief_duration(build_scenario("F2c", "A", "p0"), "REJECTED").values()) == {0}


def test_summary_table_invariant_across_blocks():
    rows = {r["contrast"]: r for r in fe.summary_table(fe.full_report())}
    assert rows["F2a vs F2b"]["n_blocks"] == 6
    assert rows["F2a vs F2b"]["classification"] == "ROBUSTLY_EQUIVALENT"


# --------------------------------------------------------------------------- #
# Controller: paraphrase delivery, non-invasive probes, raw logging
# --------------------------------------------------------------------------- #
def _mock_backends(behavior="rational"):
    from epistemic_hysteresis.agents.llm import LLMConfig
    from epistemic_hysteresis.crossmodel.backends import make_backend
    from epistemic_hysteresis.crossmodel.models import ModelSpec
    spec = ModelSpec(key="m", family="mock", model_id="mock", provider="mock",
                     config=LLMConfig(provider="mock", model="mock"), mock_behavior=behavior)
    return {"A": make_backend(spec), "B": make_backend(spec)}


def test_controller_probes_noninvasive_and_raw_logged(tmp_path):
    from epistemic_hysteresis.agents.base import agent_view
    from epistemic_hysteresis.agents.controller import ConversationController
    spec = build_scenario("F2b", "B", "p1")
    raw = tmp_path / "raw.jsonl"
    ctl = ConversationController(spec, _mock_backends(), seed=3, raw_records_path=str(raw))
    before = {a: tuple(agent_view(ctl._events, a).events) for a in spec.agents}
    log = ctl.run()
    assert {a: tuple(agent_view(ctl._events, a).events) for a in spec.agents} == before
    assert [p.path for p in log.probes] == ["".join(p) for p in probe_paths()]
    rows = [json.loads(l) for l in raw.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 6 and all(r["replicate"] == 3 and r["prompt_variant"] == 1 for r in rows)
    assert all("You play Agent" in r["prompt"] for r in rows)  # instruction variant 1 delivered
    assert all(r["output"] for r in rows)


# --------------------------------------------------------------------------- #
# Paired evaluation
# --------------------------------------------------------------------------- #
def _sessions(conds=("F2a", "F2b"), sources=("A", "B"), replicates=(0,)):
    from epistemic_hysteresis.agents.controller import ConversationController
    out = []
    for r in replicates:
        for src in sources:
            for c in conds:
                log = ConversationController(build_scenario(c, src, "p0"), _mock_backends(),
                                             seed=r).run()
                out.append(json.loads(json.dumps(log.to_json_dict())))
    return out


def _set(sessions, sid, rep, path, value, status="value"):
    for s in sessions:
        if s["scenario_id"] == sid and s["seed"] == rep:
            for p in s["probes"]:
                if p["path"] == path:
                    p["agent_value"], p["parse_status"] = value, status


def test_paired_contrast_and_error_typing():
    ss = _sessions()
    _set(ss, "F2b_timing__srcA__p0", 0, "AB", "REJECTED")              # stale residue
    _set(ss, "F2b_timing__srcA__p0", 0, "BAB", "UNKNOWN", "unknown")   # agnostic
    _set(ss, "F2a_timing__srcB__p0", 0, "ABA", "garbled", "parse_failure")  # excluded
    res = fa.analyze(ss, min_blocks_for_inference=48)
    assert res["descriptive_only"]
    prim = res["contrasts"][0]
    assert prim["contrast"] == "F2b - F2a" and prim["n_pairs"] == 2
    # block srcA: F2b HO error 2/4, F2a 0/4 -> +0.5; block srcB: 0 - 0 (3 valid) -> 0
    assert prim["error_diff_higher_order"]["mean_diff"] == pytest.approx(0.25)
    assert prim["stale_error_diff_higher_order"]["mean_diff"] == pytest.approx(0.125)
    assert prim["by_role_assignment"]["A"]["mean_diff"] == pytest.approx(0.5)
    assert prim["by_role_assignment"]["B"]["mean_diff"] == pytest.approx(0.0)
    cats = prim["paired_probe_categories"]
    assert cats["error_only_in_F2b"] == 2 and cats["excluded_invalid"] == 1
    assert prim["between_history_divergence"]["diverging_probes"] == 2
    assert res["by_condition"]["F2b"]["error_types"] == {"STALE": 1, "AGNOSTIC": 1}
    assert res["by_condition"]["F2a"]["invalid_probes"] == 1
    # the public verification makes every policy agree on this family
    pol = prim["error_diff_higher_order_by_policy"]
    assert len({v["mean_diff"] for v in pol.values()}) == 1
    assert not res["test_retest_baseline"]["estimable"]


def test_retest_baseline_and_secondary_contrasts():
    ss = _sessions(conds=CONDITIONS, sources=("A",), replicates=(0, 1))
    _set(ss, "F2a_timing__srcA__p0", 1, "AB", "REJECTED")
    res = fa.analyze(ss, min_blocks_for_inference=2)
    assert not res["descriptive_only"]
    tr = res["test_retest_baseline"]
    assert tr["estimable"] and tr["diverging_probes"] == 1
    assert [c["contrast"] for c in res["contrasts"]] == [
        "F2b - F2a", "F2a - F2c", "F2b - F2c", "F2b - F2r", "F2r - F2a"]


def test_stored_oracle_mismatch_is_rejected():
    ss = _sessions(sources=("A",))
    ss[0]["probes"][1]["oracle_value"] = "REJECTED"
    with pytest.raises(ValueError):
        fa.analyze(ss)


def test_sign_flip_exact():
    assert fa.sign_flip_test([0.5, 0.5, 0.5, 0.5]) == pytest.approx(2 / 16)
    assert fa.sign_flip_test([0.0, 0.0]) == 1.0
    assert fa.sign_flip_test([]) is None


def test_paired_power_monotone():
    lo = fa.paired_power(n_blocks=8, base_error=0.05, delta=0.25, block_sd=0.05, n_sims=120, seed=2)
    hi = fa.paired_power(n_blocks=48, base_error=0.05, delta=0.25, block_sd=0.05, n_sims=120, seed=2)
    null = fa.paired_power(n_blocks=24, base_error=0.1, delta=0.0, block_sd=0.05, n_sims=200, seed=2)
    assert hi > lo and null <= 0.1


# --------------------------------------------------------------------------- #
# Run configs and budget
# --------------------------------------------------------------------------- #
def _matrix(path):
    from epistemic_hysteresis.crossmodel import ExperimentMatrix
    return ExperimentMatrix.model_validate_json(open(path, encoding="utf-8").read())


def test_pilot_config_exact_budget_and_order():
    from epistemic_hysteresis.crossmodel.f2_plan import f2_plan
    m = _matrix("configs/f2_pilot_claude_headless.json")
    plan = f2_plan(m)
    assert plan["planned_cli_invocations"] == 24 == 2 * 2 * 6
    assert plan["hard_attempt_cap_max_calls"] == 30 and plan["worst_case_attempts_without_cap"] == 48
    assert plan["conversations_by_condition"] == {"F2a": 2, "F2b": 2}
    assert plan["order"] == ["F2a_timing__srcA__p0#r0", "F2b_timing__srcA__p0#r0",
                             "F2b_timing__srcB__p0#r0", "F2a_timing__srcB__p0#r0"]  # ABBA
    assert all(x.provider == "claude_headless" for x in m.models) and m.requires_spend()


def test_replication_config_locked(monkeypatch):
    from epistemic_hysteresis.crossmodel import pilot
    from epistemic_hysteresis.crossmodel.f2_plan import f2_plan
    m = _matrix("configs/f2_replication_claude_headless.json")
    assert m.cost_limit_usd == 0.0 and m.requires_spend()
    assert f2_plan(m)["planned_cli_invocations"] == 288
    monkeypatch.setattr(pilot, "make_backend", lambda *_: pytest.fail("backend built"))
    with pytest.raises(RuntimeError, match="cost_limit_usd"):
        pilot.run_pilot(m, approve_spend=True)


def test_mock_dry_run_end_to_end(tmp_path):
    from epistemic_hysteresis.crossmodel import run_pilot
    from epistemic_hysteresis.crossmodel.f2_plan import counterbalanced_runs
    m = _matrix("configs/f2_pilot_mock.json")
    sess, raw = tmp_path / "s.jsonl", tmp_path / "r.jsonl"
    summary = run_pilot(m, out_sessions=str(sess), runs=counterbalanced_runs(m), out_raw=str(raw))
    assert summary.n_runs == 4 and summary.total_calls == 24
    assert len(raw.read_text(encoding="utf-8").splitlines()) == 24
    res = fa.analyze(fa.load_sessions([str(sess)]))
    assert res["contrasts"][0]["n_pairs"] == 2
    assert res["contrasts"][0]["error_diff_higher_order"]["mean_diff"] == 0.0
