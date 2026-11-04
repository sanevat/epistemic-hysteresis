"""H1/H2 correction-timing experiment: frozen design, budget, power, analysis."""

import json
from collections import Counter

import pytest

from epistemic_hysteresis.rich import runner
from epistemic_hysteresis.rich.h1_analysis import analyze, load_allocation
from epistemic_hysteresis.rich.h1_design import ARM_LAYOUT, budget, item_from_row, schedule

ROWS = json.load(open("configs/h1_h2_items.json", encoding="utf-8"))["items"]


def test_frozen_items_formal_eligibility_and_balance():
    assert len(ROWS) == 91
    for r in ROWS:
        assert sum(len(r["allocation"][x]["primary"]) for x in "AB") >= 2
    first32 = ROWS[:32]
    counts = Counter(r["stratum"] for r in first32)
    assert len(counts) == 6 and max(counts.values()) - min(counts.values()) <= 1
    assert [r["paraphrase"] for r in first32[:4]] == ["t0", "t2", "t0", "t2"]
    assert Counter(r["paraphrase"] for r in first32) == {"t0": 16, "t2": 16}


def test_primary_probes_are_certified_tie_unknown_belief():
    from epistemic_hysteresis.rich.model import extended_probes
    from epistemic_hysteresis.rich.protocol import build_system
    from epistemic_hysteresis.rich.selection import certifiable
    from epistemic_hysteresis.rich.ties import tie_record
    P = {p.key: p for p in extended_probes()}
    for r in ROWS[:6]:
        it = item_from_row(r)
        for role in "AB":
            x = it.with_(source=role)
            s, i = build_system(x)
            for k in r["allocation"][role]["primary"]:
                p = P[k]
                assert p.kind == "belief" and p.depth >= 2
                assert tie_record(x, p)["unknown_due_to_tie"] and certifiable(x, s, i, p)


def test_ordering_reproducible_from_formal_procedure():
    from epistemic_hysteresis.rich.h1_design import ordered_items
    from epistemic_hysteresis.rich.h1_design import eligible_items
    re = ordered_items(eligible_items(check_equivalence=False))
    assert [r["item_id"] for r in re] == [r["item_id"] for r in ROWS]


def test_schedule_and_exact_budget():
    convs = schedule(ROWS, 32, 3)
    b = budget(convs)
    assert b["invocations"] == 1448 and b["invocations_by_arm"] == {"A": 508, "B": 508, "C": 216, "D": 216}
    assert budget(schedule(ROWS, 16, 3))["invocations"] == 728
    for c in convs:
        assert c["layout"] == ARM_LAYOUT[c["arm"]]
        if c["arm"] == "C":
            assert c["replicate"] >= 100
        al = next(r for r in ROWS if r["item_id"] == c["item"])["allocation"][c["source"]]
        if c["replicate"] % 100 != 0 or c["arm"] in ("C", "D"):
            assert c["probes"] == al["primary"]
    # arms interleaved over time: each quarter of the order contains every arm
    q = len(convs) // 4
    for k in range(4):
        assert set(c["arm"] for c in convs[k * q:(k + 1) * q]) == {"A", "B", "C", "D"}


def test_configs_match_schedule_and_caps():
    main = runner.load("configs/h1_h2_claude_headless.json")
    feas = runner.load("configs/h1_h2_feasibility_claude_headless.json")
    assert runner.plan(main)["planned_invocations"] == 1448 and main.authorized_max_attempts == 1593
    assert runner.plan(feas)["planned_invocations"] == 728 and feas.authorized_max_attempts == 801
    assert main.model.provider == "claude_headless" and main.expected_model == "claude-sonnet-5-5"
    assert main.authorization_id != feas.authorization_id


def test_manifest_preflight_clean():
    m = json.load(open("results/h1_h2_manifest.json", encoding="utf-8"))
    assert m["preflight_all_ok"] and m["isolation_leaks"] == 0 and m["unique_prompts"] == 800
    assert "NONE" not in m["certificates"]


def test_calibration_reproduces_records():
    c = json.load(open("results/h1_h2_noise_calibration.json", encoding="utf-8"))
    tb = c["error_rate_by_class"]["tie_belief"]
    assert (tb["errors"], tb["n"]) == (31, 92)
    assert (c["same_history_tie_belief"]["disagreements"], c["same_history_tie_belief"]["pairs"]) == (15, 32)


def test_power_simulation_properties():
    from epistemic_hysteresis.rich.h1_power import power
    k = [(len(r["allocation"]["A"]["primary"]), len(r["allocation"]["B"]["primary"])) for r in ROWS[:24]]
    lo = power(k[:12], 2, 0.15, n_sims=150, n_perm=99, seed=3)
    hi = power(k, 4, 0.15, n_sims=150, n_perm=99, seed=3)
    null = power(k, 3, 0.0, n_sims=200, n_perm=99, seed=4)
    assert hi > lo and null <= 0.10


# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #
def _mock_sessions(tmp_path, n_items=4, reps=2, policy="epistemic_oracle"):
    convs = [runner.Conversation(**c) for c in schedule(ROWS, n_items, reps)]
    cfg = runner.RichConfig(name="h1mock", conversations=convs, probe_set="extended",
                            mock_policy=policy)
    res = runner.run(cfg, str(tmp_path / "h1"))
    return [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")]


def _corrupt(sessions, arm, cls_pred, value):
    al = load_allocation()
    for s in sessions:
        if s["arm"] != arm:
            continue
        a = al[s["item"]]["allocation"][s["source"]]
        for p in s["probes"]:
            if cls_pred(p, a):
                p["answer"] = value(s)


def test_analysis_null_is_contradicted_not_supported(tmp_path):
    ss = _mock_sessions(tmp_path)
    r = analyze(ss, load_allocation())
    assert r["H1_primary_B_minus_A"]["mean"] == 0
    assert r["H1_decision"].startswith("CONTRADICTED")
    assert r["H2_decision"].startswith("CONTRADICTED")


def test_analysis_detects_timing_effect_and_keeps_H2_separate(tmp_path):
    ss = _mock_sessions(tmp_path)
    _corrupt(ss, "B", lambda p, a: p["probe"] in a["primary"], lambda s: s["truth"])   # over-attribution
    r = analyze(ss, load_allocation())
    assert r["H1_primary_B_minus_A"]["mean"] > 0.5
    assert r["error_types_primary"]["B"]["over_attribution"] > 0.5
    assert r["H2_persistence_stale_HO_minus_FO"]["mean"] == 0    # timing effect is not persistence
    assert r["excess_disagreement_AB_minus_AC"]["mean"] > 0


def test_analysis_placebo_failure_invalidates(tmp_path):
    ss = _mock_sessions(tmp_path, n_items=6)   # >= 6 items: exact sign-flip can reach p < .05
    _corrupt(ss, "C", lambda p, a: p["probe"] in a["primary"], lambda s: s["truth"])
    r = analyze(ss, load_allocation())
    assert r["H1_decision"].startswith("INVALID")


def test_large_nonsignificant_placebo_blocks_contradiction(tmp_path):
    ss = _mock_sessions(tmp_path, n_items=4)   # min p = 0.125: placebo cannot be "significant"
    _corrupt(ss, "C", lambda p, a: p["probe"] in a["primary"], lambda s: s["truth"])
    r = analyze(ss, load_allocation())
    assert r["H1_decision"].startswith("INCONCLUSIVE")


def test_alternative_normative_regrading(tmp_path):
    from epistemic_hysteresis.rich.h1_analysis import analyze_alternatives
    ss = _mock_sessions(tmp_path, n_items=2, reps=1)
    alt = analyze_alternatives(ss, load_allocation())
    assert set(alt) == {"uniform", "reliable_channel"}


def test_resolve_h1_item():
    from epistemic_hysteresis.rich.heldout import resolve_item
    it = resolve_item(ROWS[40]["item_id"], "b", "B", "t2")
    assert it.layout == "b" and it.source == "B" and it.para == "t2"


def test_supplementary_report_on_mock(tmp_path):
    from epistemic_hysteresis.rich.h1_report import report
    convs = [runner.Conversation(**c) for c in schedule(ROWS, 6, 2)]
    segs = {}
    for k, part in enumerate((convs[:40], convs[40:])):
        cfg = runner.RichConfig(name=f"m{k}", conversations=part, probe_set="extended",
                                mock_policy="epistemic_oracle")
        runner.run(cfg, str(tmp_path / f"s{k}"))
        segs[f"s{k}"] = str(tmp_path / f"s{k}")
    r = report(segs)
    assert r["accounting"]["conversations_with_session"] == len(convs)
    assert r["distributions"]["primary"]["A"].get("correct") == r["distributions"]["primary"]["A"]["n"]
    assert r["failure_examples"] == []
    assert "exclude_previously_exposed" in r["sensitivity"] and "role=A" in r["sensitivity"]
    assert len(r["per_item_primary_error"]) == 6
