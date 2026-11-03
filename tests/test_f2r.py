"""F2-HO-R: interpreted-system semantics, accessibility, bounded bisimulation,
depth certificates, baselines, hysteresis equivalence, runner and analysis."""

import json
from collections import defaultdict

import pytest

from epistemic_hysteresis.rich import analysis, runner
from epistemic_hysteresis.rich.baselines import all_answers, flat_commitment, latest_message, recursive_perspective
from epistemic_hysteresis.rich.items import SELECTED, selected_item
from epistemic_hysteresis.rich.model import (
    agent_rooted_equivalent, bisim_classes, bisim_levels, holds, language, standard_probes,
)
from epistemic_hysteresis.rich.protocol import Item, build_system
from epistemic_hysteresis.rich.selection import item_rows, set_scores
from epistemic_hysteresis.rich.validation import (
    accessibility, certificate, layout_equivalence, semantic_checks, verify_certificate,
)

P = {p.key: p for p in standard_probes()}


def v(item, key):
    s, i = build_system(item)
    return s.value(i, P[key].ops)


# --------------------------------------------------------------------------- #
# Semantics
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("item", [Item("a", correction="value", reports=False),
                                  Item("b", correction="retract", reports=True, report_kind="flag"),
                                  Item("c", correction="value", reports=True, actual=(("d2", 0),))],
                         ids=lambda it: it.item_id)
def test_kd45_belief_s5_knowledge(item):
    assert all(semantic_checks(item).values())


def test_coordinated_attack_structure():
    """All messages and replies delivered: B believes A believes B believes the
    truth, but B cannot KNOW it -- its own reply might have been lost."""
    it = Item("full", correction="value", reports=False)
    assert v(it, "BAB") == "BLUE" and v(it, "KBAB") == "UNKNOWN"
    assert v(it, "KAB") == "BLUE"  # A got B's reply to the correction


def test_false_belief_and_knowledge_differ():
    """Correction lost, B did not verify: B FALSELY believes RED; it does not know it."""
    it = Item("x", correction="value", reports=False, actual=(("d2", 0), ("cr", 0)))
    s, i = build_system(it)
    assert s.value(i, (("B", "B"),)) == "RED" != s.runs[i].fact("loc")
    assert s.value(i, (("K", "B"),)) == "UNKNOWN"


def test_higher_order_revision_by_conditioning():
    """B (verified) believes A still believes RED when no correction arrived, and
    revises to BLUE when the correction is delivered."""
    lost = Item("x", correction="value", reports=False, actual=(("d2", 0),))
    got = Item("y", correction="value", reports=False)
    assert v(lost, "BA") == "RED" and v(got, "BA") == "BLUE"


def test_retraction_needs_ternary_domain():
    """A bare retraction leaves BLUE and GREEN tied for an unverified recipient."""
    it = Item("x", correction="retract", reports=False, actual=(("cr", 0),))
    assert v(it, "B") == "UNKNOWN"


def test_uniform_plausibility_collapses_belief_into_knowledge():
    it = Item("x", correction="value", reports=False, actual=(("e2", 0),), plausibility="uniform")
    s, i = build_system(it)
    for a in ("A", "B"):
        assert s.value(i, (("B", a), ("B", "B" if a == "A" else "A"))) == \
               s.value(i, (("K", a), ("B", "B" if a == "A" else "A")))


# --------------------------------------------------------------------------- #
# Accessibility
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("name", ["S1_value_flag_corrloss", "S4_retract_norep_full"])
def test_accessibility(name):
    r = accessibility(selected_item(name))
    assert r["target_constant_on_cells"] and r["rendering_injective"]


def test_local_state_baselines_depend_only_on_local_state():
    s, _ = build_system(selected_item("S1_value_flag_corrloss"))
    p = P["ABA"]
    for cell in s._cells["A"].values():
        answers = {(latest_message(s.runs[j].local("A"), p), flat_commitment(s.runs[j].local("A"), p),
                    recursive_perspective(s.runs[j].local("A"), p, me="A", other="B")) for j in cell}
        assert len(answers) == 1


# --------------------------------------------------------------------------- #
# Bisimulation and depth certificates
# --------------------------------------------------------------------------- #
def test_partition_refinement_matches_pairwise_checker():
    s1, _ = build_system(Item("x", correction="value", reports=False))
    s2, _ = build_system(Item("y", correction="value", reports=False, layout="b"))
    fast = bisim_classes([s1, s2], 1)
    slow = bisim_levels(s1, s2, 1)
    for m in (0, 1):
        pairs = {(i, j) for i in range(len(s1.runs)) for j in range(len(s2.runs))
                 if fast[m][0][i] == fast[m][1][j]}
        assert pairs == slow[m]


def test_agent_rooted_equivalence_agrees_with_formula_enumeration():
    s, _ = build_system(Item("x", correction="value", reports=True, report_kind="flag"))
    lang = [f for f in language(s.agents, s.domain, 1)]
    from epistemic_hysteresis.rich.model import box
    lower = [box(op, "A", f) for op in ("B", "K") for f in lang]
    cls = bisim_classes([s, s], 1)
    for i in range(0, len(s.runs), 37):
        for j in range(0, len(s.runs), 41):
            eq = agent_rooted_equivalent(s, i, s, j, "A", 2, cls)
            agree = all(holds(s, i, f) == holds(s, j, f) for f in lower)
            assert eq == agree


@pytest.mark.parametrize("name", ["S1_value_flag_corrloss", "S8_retract_flag_reportackloss"])
def test_certificates_verified_and_agree_with_grouping(name):
    it = selected_item(name)
    rows = {r["probe"]: r["certifiable"] for r in item_rows(it)}
    for key, p in P.items():
        if p.depth < 2:
            continue
        c = certificate(it, p)
        assert (c["status"] != "NONE") == rows[key]
        if c["status"] != "NONE":
            assert verify_certificate(it, c)


def test_no_certificate_is_claimed_when_none_exists():
    it = selected_item("S2_value_norep_corrreplyloss")
    c = certificate(it, P["ABA"])
    assert c["status"] == "NONE" and not verify_certificate(it, c)


def _depth3_bearing_groups(item, key):
    s, _ = build_system(item)
    p = P[key]
    lv = bisim_classes([s], 1)[1][0]
    groups = defaultdict(set)
    for j in range(len(s.runs)):
        sig = tuple(frozenset(lv[x] for x in s.successors(op, p.agent, j)) for op in ("B", "K"))
        groups[sig].add(s.value(j, p.ops))
    return sum(len(g) > 1 for g in groups.values())


def test_value_reports_collapse_depth3_and_flag_reports_restore_it():
    """Construct finding: with value-carrying or no reports, A.B.A is never
    depth-bearing (its target is fixed by A's depth-2 theory); 'flag' reports fix it."""
    for rep, kind in ((False, "value"), (True, "value")):
        assert _depth3_bearing_groups(Item("x", correction="value", reports=rep, report_kind=kind), "ABA") == 0
    assert _depth3_bearing_groups(Item("x", correction="value", reports=True, report_kind="flag"), "ABA") > 0


# --------------------------------------------------------------------------- #
# Hysteresis design
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("name", ["S1_value_flag_corrloss", "S5_retract_rep_full"])
def test_early_delayed_recency_globally_bisimilar(name):
    it = selected_item(name)
    for lay in ("b", "r"):
        eq = layout_equivalence(it, it.with_(layout=lay))
        assert eq["pointed_bisimilar_depth"] and eq["global_bisimilar_depth"]
        assert eq["all_probe_targets_equal"]


def test_role_mirror():
    a = build_system(selected_item("S1_value_flag_corrloss", source="A"))
    b = build_system(selected_item("S1_value_flag_corrloss", source="B"))
    swap = lambda k: k.translate(str.maketrans("AB", "BA"))
    for key, p in P.items():
        assert a[0].value(a[1], p.ops) == b[0].value(b[1], P[swap(key)].ops)


# --------------------------------------------------------------------------- #
# Baselines
# --------------------------------------------------------------------------- #
def test_frozen_selection_defeats_every_baseline_and_mixture():
    rows = [r for n in SELECTED for it in [selected_item(n)]
            for r in item_rows(it) + item_rows(it.with_(source="B"))]
    sc = set_scores([r for r in rows if r["certifiable"]])
    assert max(sc.values()) <= 0.5
    assert all(r["answers"]["epistemic_oracle"] == r["target"] for r in rows)


def test_legacy_baselines_computed_on_translation():
    it = selected_item("S2_value_norep_corrreplyloss")
    ans = all_answers(it, P["AB"])
    assert {"legacy_oracle", "legacy_bookkeeping"} <= set(ans)


def test_existing_oracle_and_results_untouched():
    from epistemic_hysteresis.eval.commitment_solver import agreement
    from epistemic_hysteresis.scenarios.library import all_scenarios
    specs = all_scenarios()
    assert len(specs) == 135
    assert agreement(specs)["rate"] == 1.0


# --------------------------------------------------------------------------- #
# Runner + analysis
# --------------------------------------------------------------------------- #
def test_real_config_exact_and_guarded(tmp_path):
    cfg = runner.load("configs/f2r_pilot_claude_headless.json")
    pl = runner.plan(cfg)
    assert pl["conversations"] == 32 and pl["planned_invocations"] == 320
    assert pl["worst_case_attempts_uncapped"] == 640 and pl["maximum_real_invocations"] == 352
    with pytest.raises(RuntimeError, match="approval"):
        runner.run(cfg, str(tmp_path / "x"))


def test_mock_pilot_end_to_end(tmp_path):
    cfg = runner.load("configs/f2r_pilot_mock.json")
    cfg = cfg.model_copy(update={"conversations": cfg.conversations[:8]})
    res = runner.run(cfg, str(tmp_path / "m"))
    assert res["invocations"] == 80
    sessions = [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")]
    raw = [json.loads(l) for l in open(res["raw.jsonl"], encoding="utf-8")]
    assert len(raw) == 80 and all("Your observations" in r["prompt"] for r in raw)
    out = analysis.analyze(sessions)
    bc = out["baselines_certified"]
    assert bc["model_accuracy"] == pytest.approx(bc["recursive_perspective_accuracy"])
    assert out["hysteresis"]["n_pairs"] == 2 and out["descriptive_only"]
    with pytest.raises(RuntimeError, match="exists"):
        runner.run(cfg, str(tmp_path / "m"))


def test_runner_with_stub_adapter_logs_everything(tmp_path):
    from epistemic_hysteresis.agents.llm import LLMConfig, RunRecord

    class Stub:
        def complete(self, prompt, *, scenario_id, agent):
            return RunRecord(scenario_id=scenario_id, agent=agent, provider="stub", model="stub",
                             temperature=0.0, seed=None, prompt=prompt, output="reasoning...\nANSWER: BLUE",
                             attempts=1, cost_usd=0.01)

    cfg = runner.RichConfig(name="stub", model=LLMConfig(provider="claude_headless", model="sonnet",
                                                          requires_key=False),
                            conversations=[runner.Conversation(item="S1_value_flag_corrloss")],
                            max_calls=20, cost_limit_usd=1.0)
    from epistemic_hysteresis.agents.headless import GLOBAL_BUDGET
    try:
        res = runner.run(cfg, str(tmp_path / "s"), approve_spend=True, adapter_factory=lambda c: Stub())
    finally:
        GLOBAL_BUDGET.reset(None)
    raw = [json.loads(l) for l in open(res["raw.jsonl"], encoding="utf-8")]
    assert len(raw) == 10 and all(r["parsed"] == "BLUE" and r["output"].endswith("BLUE") for r in raw)
    s = json.loads(open(res["sessions.jsonl"], encoding="utf-8").readline())
    m = analysis.conversation_metrics(s)
    assert m["error_types"].get("OVER_ATTRIBUTION", 0) > 0   # BLUE where UNKNOWN/RED warranted


# --------------------------------------------------------------------------- #
# 160-call construct pilot: config, budget stop, report
# --------------------------------------------------------------------------- #
def test_pilot160_config_exact():
    cfg = runner.load("configs/f2r_pilot160_claude_headless.json")
    pl = runner.plan(cfg)
    assert pl["conversations"] == 16 and pl["planned_invocations"] == 160
    assert cfg.max_calls == 176 and cfg.model.provider == "claude_headless"
    assert {(c.item, c.source) for c in cfg.conversations} == {(n, s) for n in SELECTED for s in "AB"}
    assert all(c.layout == "a" and c.replicate == 0 for c in cfg.conversations)


def test_runner_stops_cleanly_at_attempt_cap(tmp_path):
    from epistemic_hysteresis.agents.headless import GLOBAL_BUDGET
    from epistemic_hysteresis.agents.llm import LLMConfig, RunRecord

    class Charging:
        def complete(self, prompt, *, scenario_id, agent):
            GLOBAL_BUDGET.charge()
            return RunRecord(scenario_id=scenario_id, agent=agent, provider="stub", model="stub",
                             temperature=0.0, seed=None, prompt=prompt, output="ANSWER: BLUE")

    cfg = runner.RichConfig(name="cap", model=LLMConfig(provider="claude_headless", model="sonnet",
                                                         requires_key=False),
                            conversations=[runner.Conversation(item="S1_value_flag_corrloss"),
                                           runner.Conversation(item="S2_value_norep_corrreplyloss")],
                            max_calls=13, cost_limit_usd=1.0)
    try:
        res = runner.run(cfg, str(tmp_path / "c"), approve_spend=True, adapter_factory=lambda c: Charging())
    finally:
        GLOBAL_BUDGET.reset(None)   # the budget is process-wide: never leak a cap into other tests
    assert res["invocations"] == 13 and res["budget_charged"] == 13 and "cap" in res["stopped"]
    sess = [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")]
    assert [s["complete"] for s in sess] == [True, False]


def test_pilot_report_on_mock(tmp_path):
    from epistemic_hysteresis.rich.pilot_report import report
    cfg = runner.load("configs/f2r_pilot160_mock.json")
    res = runner.run(cfg.model_copy(update={"conversations": cfg.conversations[:4]}), str(tmp_path / "r"))
    ss = [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")]
    r = report(ss)
    rp = r["baselines_on_certified"]["recursive_perspective"]
    assert rp["model_minus_baseline"] == 0 and rp["model_agreement_with_baseline"] == 1.0
    assert r["baselines_on_certified"]["epistemic_oracle"]["baseline_accuracy"] == 1.0
    lo, hi = r["certified_effective_depth"]["ci95_conversation_cluster"]
    assert lo <= r["certified_effective_depth"]["accuracy"] <= hi
