"""Construct-validity hardening: ternary F2-HO, bounded-bisimulation depth
certificates, natural / witness-contrast controls, shortcut elimination, and the
commitment-store construct finding."""

import json

import pytest

from epistemic_hysteresis.eval import depth_certificates as dc
from epistemic_hysteresis.eval import f2_analysis as fa
from epistemic_hysteresis.eval import f2_equivalence as fe
from epistemic_hysteresis.scenarios.f2_ho_ternary import (
    PROFILES, T_CONDITIONS, T_PARAPHRASES, build_t_scenario, t_cells, t_condition,
    t_expected_targets, t_scenarios,
)
from epistemic_hysteresis.scenarios.f2_timing import ROLE_ASSIGNMENTS, probe_paths
from epistemic_hysteresis.scenarios.library import all_scenarios, by_id

HO = [("A", "B"), ("A", "B", "A"), ("B", "A"), ("B", "A", "B")]
BLOCKS = [(s, p) for s in ROLE_ASSIGNMENTS for p in T_PARAPHRASES]
CAUSAL = ("a", "b", "r")


# --------------------------------------------------------------------------- #
# Task 1: non-binary scenarios
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("spec", t_scenarios(), ids=lambda s: s.id)
def test_ternary_cells_match_hand_derivation(spec):
    c = t_cells()[spec.id]
    exp = t_expected_targets(c.profile, t_condition(c.condition), c.source,
                             T_PARAPHRASES[c.paraphrase])
    assert fe.probe_targets(spec) == exp
    ans = spec.queries().answers(spec.oracle())
    assert all(str(ans[k]) == v for k, v in spec.expected.items())


def test_prior_scenarios_preserved_and_counts():
    ids = set(by_id())
    assert len(t_cells()) == 66 and len(ids) == 69 + 66
    for legacy in ("C2_explicit_retraction", "F2a_timing__srcA__p0", "HOb_private__srcA__p0"):
        assert legacy in ids


def test_unknown_is_never_a_factual_state():
    for spec in all_scenarios():
        for v in spec.variables:
            assert "UNKNOWN" not in v.domain, spec.id


def test_ternary_domains_and_option_order():
    for spec in t_scenarios():
        q = next(v for v in spec.variables if v.name == spec.query_variable)
        assert len(q.domain) == 3 and list(q.domain) == sorted(q.domain)


def test_retraction_leaves_no_unique_complement():
    """Binary: retracting W leaves exactly T (a pragmatic implicature). Ternary: two."""
    from epistemic_hysteresis.scenarios.f2_ho import build_ho_scenario
    for spec, n_alt in ((build_ho_scenario("HOb", "A", "p0"), 1),
                        (build_t_scenario("U", "b", "A", "t0"), 2)):
        q = next(v for v in spec.variables if v.name == spec.query_variable)
        retr = next(e for e in spec.events if e.kind.value == "RETRACTION")
        retracted = retr.note.split("=", 1)[1]
        assert len([d for d in q.domain if d != retracted]) == n_alt


def test_profiles_cover_all_three_values_and_unknown():
    u = fe.probe_targets(build_t_scenario("U", "b", "A", "t0"))
    d = fe.probe_targets(build_t_scenario("D", "b", "A", "t0"))
    assert u == {"A": "BLUE", "AB": "RED", "ABA": "UNKNOWN", "B": "BLUE", "BA": "UNKNOWN", "BAB": "RED"}
    assert d == {"A": "BLUE", "AB": "GREEN", "ABA": "RED", "B": "BLUE", "BA": "RED", "BAB": "GREEN"}


@pytest.mark.parametrize("prof", PROFILES)
@pytest.mark.parametrize("src,para", BLOCKS)
def test_matched_timing_pairs_robustly_equivalent(prof, src, para):
    for c1, c2 in (("a", "b"), ("r", "b"), ("a", "r")):
        rep = fe.compare(build_t_scenario(prof, c1, src, para), build_t_scenario(prof, c2, src, para))
        assert fe.classify(rep) == "ROBUSTLY_EQUIVALENT", (c1, c2)
        assert rep["prompt_chars_equal"] and all(rep["message_multiset_equal"].values())


@pytest.mark.parametrize("prof", PROFILES)
@pytest.mark.parametrize("cond", CAUSAL)
def test_effective_depth_equals_order(prof, cond):
    spec = build_t_scenario(prof, cond, "A", "t0")
    assert [fe.effective_depth(spec, p) for p in probe_paths()] == [1, 2, 3, 1, 2, 3]


# --------------------------------------------------------------------------- #
# Task 2: formal depth certificates
# --------------------------------------------------------------------------- #
def test_bisimulation_checker_basics():
    s = fe.build_state(build_t_scenario("U", "b", "A", "t0"), fe.POLICIES[0])
    m = dc.kripke_from_state(s, "loc")
    assert dc.bisimilar(m, ("A",), m, ("A",), 3)               # reflexive
    assert not dc.bisimilar(m, ("A",), m, ("A", "B"), 0)       # BLUE vs RED valuations
    assert m.rel["A"][("A",)] == frozenset({("A",)})           # introspection self-loop


def test_bisimulation_agrees_with_formula_enumeration_everywhere():
    """Hennessy-Milner sanity check across many state pairs: (k)-bisimilar pointed
    models agree on every enumerated depth-k formula; non-bisimilar ones differ."""
    from epistemic_hysteresis.formal.oracle import SymbolicOracle
    specs = [build_t_scenario(p, c, "A", "t0") for p in PROFILES for c in T_CONDITIONS[p]]
    states = [fe.build_state(s, fe.POLICIES[0]) for s in specs]
    dom = ("BLUE", "GREEN", "RED")
    for i, s1 in enumerate(states):
        for s2 in states[i:]:
            m1, m2 = dc.kripke_from_state(s1, "loc"), dc.kripke_from_state(s2, "loc")
            for agent in ("A", "B"):
                for k in (0, 1):
                    bis = dc.bisimilar(m1, (agent,), m2, (agent,), k)
                    lang = dc.lower_language(agent, ("A", "B"), "loc", dom, k)
                    agree = all(SymbolicOracle(s1).holds(f) == SymbolicOracle(s2).holds(f)
                                for f in lang)
                    assert bis == agree


@pytest.mark.parametrize("prof", PROFILES)
@pytest.mark.parametrize("cond", CAUSAL)
def test_every_higher_order_probe_has_a_verified_certificate(prof, cond):
    spec = build_t_scenario(prof, cond, "A", "t0")
    for p in HO:
        cert = dc.find_certificate(spec, p)
        assert cert["status"].startswith("CERTIFIED"), p
        assert cert["holds_by_policy"]["conservative"]
        assert dc.verify_certificate(json.loads(json.dumps(cert)))  # survives serialization


def test_certificate_rejects_tampering():
    cert = dc.find_certificate(build_t_scenario("D", "b", "A", "t0"), ("A", "B"))
    bad = json.loads(json.dumps(cert))
    bad["H_prime_events"] = cert["H"]["events"]   # H' := H: lower theory equal, target equal
    assert not dc.verify_certificate(bad)
    bad2 = json.loads(json.dumps(cert))
    bad2["probe"] = "ABA"                         # wrong probe for this edit
    assert not dc.verify_certificate(bad2) or bad2["probe"] == cert["probe"]


def test_effective_depth_and_certificates_are_different_notions():
    """Effective depth is item-level (a first-order echo happens to be right on
    THIS history); a certificate is about the probe's information requirement. In
    the natural clean control A.B = A = BLUE (effective depth 1), yet A.B still
    depends on depth-2 information: a certificate exists."""
    spec = build_t_scenario("U", "n", "A", "t0")
    assert fe.effective_depth(spec, ("A", "B")) == 1
    assert dc.find_certificate(spec, ("A", "B"))["status"].startswith("CERTIFIED")


def test_no_certificate_claimed_when_none_exists():
    """S2: A's only evidence is a private observation. No count-preserving edit
    changes A.B while keeping A's first-order belief, so nothing is certified."""
    cert = dc.find_certificate(by_id()["S2_private_observation_isolation"], ("A", "B"))
    assert cert["status"] == "NONE" and not dc.verify_certificate(cert)


def test_certificates_transfer_to_mirrored_and_relabeled_cells():
    from epistemic_hysteresis.eval.hardening import _maps
    base = build_t_scenario("U", "a", "A", "t0")
    cert = dc.find_certificate(base, ("B", "A", "B"))
    target = build_t_scenario("U", "a", "B", "t2")
    vmap, varmap = _maps("F2HOT", "t0", "t2")
    d = dc.transform_certificate(cert, target, {"A": "B", "B": "A"}, vmap, varmap)
    assert d["probe"] == "ABA" and d["verified"]


# --------------------------------------------------------------------------- #
# Task 3: controls
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("prof", PROFILES)
def test_natural_clean_control_retracts_nothing_and_matches_count(prof):
    n = build_t_scenario(prof, "n", "A", "t0")
    a = build_t_scenario(prof, "a", "A", "t0")
    assert not any(e.kind.value == "RETRACTION" for e in n.events)
    assert len(n.events) == len(a.events) == 11
    assert set(fe.probe_targets(n).values()) == {"BLUE"}
    assert fe.classify(fe.compare(a, n)) == "NOT_EQUIVALENT"


def test_natural_clean_length_approximately_matched():
    a = fe.prompt_lengths(build_t_scenario("U", "a", "A", "t2"))
    n = fe.prompt_lengths(build_t_scenario("U", "n", "A", "t2"))
    assert all(abs(a[k] - n[k]) <= 40 for k in a)  # neutral event replaces the retraction


@pytest.mark.parametrize("prof", PROFILES)
def test_witness_contrast_differs_only_in_one_witness_set(prof):
    a, w = build_t_scenario(prof, "a", "A", "t0"), build_t_scenario(prof, "w", "A", "t0")
    diffs = [(x, y) for x, y in zip(a.events, w.events) if x != y]
    assert len(diffs) == 1 and diffs[0][0].kind.value == "VERIFICATION"
    assert sorted(diffs[0][1].audience) == ["A", "B"]
    assert set(fe.probe_targets(w).values()) == {"BLUE"}


# --------------------------------------------------------------------------- #
# Task 5: shortcut elimination and the commitment-store finding
# --------------------------------------------------------------------------- #
def test_hardening_eliminates_every_single_shortcut():
    from epistemic_hysteresis.eval.hardening import shortcut_comparison
    comp = shortcut_comparison()
    assert comp["binary_HO"]["score"]["pattern_transfer_from_binary"] == 1.0
    assert comp["binary_HO"]["score"]["innermost_last_public_stance"] == 1.0
    pooled = comp["hardened_pooled_score"]
    assert max(pooled.values()) <= 0.5
    assert pooled["retraction_implies_complement"] == 0.0
    assert comp["hardened_D"]["score"]["pattern_transfer_from_binary"] == 0.0


def test_commitment_solver_reproduces_oracle_everywhere():
    """Construct finding (docs/f2ho_hardening.md section 5): in two-agent scripted
    dialogues the conservative oracle's nested targets coincide with a
    non-recursive, witness- and dependency-aware commitment store."""
    from epistemic_hysteresis.eval.commitment_solver import agreement
    r = agreement(all_scenarios())
    assert r["rate"] == 1.0 and r["n"] == 540


def test_witness_blind_tracking_fails_on_private_correction_items():
    from epistemic_hysteresis.eval.commitment_solver import commitment_answer
    for prof in PROFILES:
        spec = build_t_scenario(prof, "b", "A", "t0")
        t = fe.probe_targets(spec)
        assert not any(commitment_answer(spec, p, "loc", witness_aware=False) == t["".join(p)]
                       for p in HO)


# --------------------------------------------------------------------------- #
# Analysis + configs
# --------------------------------------------------------------------------- #
def test_hardened_analysis_profiles_controls_and_distractor():
    from epistemic_hysteresis.agents.controller import ConversationController
    from tests.test_f2_timing import _mock_backends
    ss = []
    for rep in (0, 1):
        for prof in PROFILES:
            for c in ("a", "b", "w", "n"):
                log = ConversationController(build_t_scenario(prof, c, "A", "t0"), _mock_backends(),
                                             seed=rep).run()
                ss.append(json.loads(json.dumps(log.to_json_dict())))
    for s in ss:
        if s["scenario_id"] == "HTUb_private__srcA__t0" and s["seed"] == 0:
            for p in s["probes"]:
                if p["path"] == "ABA":
                    p["agent_value"] = "GREEN"   # the never-evidenced third value
    res = fa.analyze(ss, min_blocks_for_inference=48)
    assert res["family"] == "F2HOT"
    assert res["by_condition"]["F2b"]["error_types"] == {"DISTRACTOR": 1}
    assert set(res["primary_by_profile"]) == {"U", "D"}
    assert res["positive_controls"]["F2w"]["aligned_rate"] == 1.0
    eq = {c["contrast"]: c["oracle_equivalent"] for c in res["contrasts"]}
    assert eq["F2b - F2a"] and not eq["F2a - F2w"] and not eq["F2a - F2n"]


def _matrix(path):
    from epistemic_hysteresis.crossmodel import ExperimentMatrix
    return ExperimentMatrix.model_validate_json(open(path, encoding="utf-8").read())


def test_hardened_pilot_budget_exact():
    from epistemic_hysteresis.crossmodel.f2_plan import f2_plan
    m = _matrix("configs/f2hot_pilot_claude_headless.json")
    plan = f2_plan(m)
    # 2 profiles x 2 roles x (a, b at R=2 + r, n, w at R=1) = 28 conversations
    assert plan["n_conversations"] == 28 and plan["planned_cli_invocations"] == 168
    assert plan["worst_case_attempts_without_cap"] == 336 and plan["hard_attempt_cap_max_calls"] == 190
    assert m.requires_spend()


def test_trials_by_scenario_backward_compatible():
    m = _matrix("configs/f2ho_pilot_claude_headless.json")
    assert m.trials_by_scenario == {} and len(m.expand()) == 16


def test_hardened_replication_locked(monkeypatch):
    from epistemic_hysteresis.crossmodel import pilot
    m = _matrix("configs/f2hot_replication_claude_headless.json")
    assert m.cost_limit_usd == 0.0
    monkeypatch.setattr(pilot, "make_backend", lambda *_: pytest.fail("backend built"))
    with pytest.raises(RuntimeError, match="cost_limit_usd"):
        pilot.run_pilot(m, approve_spend=True)


def test_hardened_mock_dry_run(tmp_path):
    from epistemic_hysteresis.crossmodel import run_pilot
    from epistemic_hysteresis.crossmodel.f2_plan import counterbalanced_runs
    m = _matrix("configs/f2hot_pilot_mock.json")
    sess = tmp_path / "s.jsonl"
    summary = run_pilot(m, out_sessions=str(sess), runs=counterbalanced_runs(m),
                        out_raw=str(tmp_path / "r.jsonl"))
    assert summary.n_runs == 28 and summary.total_calls == 168
    res = fa.analyze(fa.load_sessions([str(sess)]))
    assert res["contrasts"][0]["error_diff_higher_order"]["mean_diff"] == 0.0
    assert res["positive_controls"]["F2w"]["aligned_rate"] == 1.0
