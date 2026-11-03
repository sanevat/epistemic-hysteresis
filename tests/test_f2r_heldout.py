"""Held-out generalization + exact-repeat stability preflight (F2-HO-R)."""

import hashlib
import json

import pytest

from epistemic_hysteresis.rich import runner
from epistemic_hysteresis.rich.heldout import heldout_draw, load_heldout, resolve_item
from epistemic_hysteresis.rich.model import extended_probes, standard_probes
from epistemic_hysteresis.rich.protocol import build_system
from epistemic_hysteresis.rich.ties import tie_record


def test_heldout_draw_reproduces_committed_set_and_excludes_frozen():
    from epistemic_hysteresis.rich.items import SELECTED, selected_item
    draw, pool = heldout_draw()
    committed = list(load_heldout())
    assert pool == 136 and len(committed) == 12 == len(set(committed))
    assert [it.item_id for it in draw] == committed
    frozen = set()
    for n in SELECTED:
        it = selected_item(n)
        s, i = build_system(it)
        frozen.add((it.correction, it.reports, it.report_kind, s.runs[i].hidden))
    for it in load_heldout().values():
        s, i = build_system(it)
        assert (it.correction, it.reports, it.report_kind, s.runs[i].hidden) not in frozen


def test_resolve_item_frozen_and_heldout():
    ho = next(iter(load_heldout()))
    it = resolve_item(ho, "a", "B", "t0")
    assert it.source == "B" and it.item_id.startswith(ho)
    assert resolve_item("S1_value_flag_corrloss").report_kind == "flag"
    with pytest.raises(KeyError):
        resolve_item("nope")


def test_frozen_preflight_baselines():
    pf = json.load(open("results/f2r_heldout_preflight.json", encoding="utf-8"))
    fb = pf["frozen_baselines"]
    assert fb["post_hoc_upper_bounds"]["best_mixture_by_kind_depth"] == pytest.approx(0.7538, abs=1e-3)
    assert fb["predefined_combined_baseline_transfer"]["fitted_on"] == "candidate pool minus held-out"
    assert fb["training_items_for_transfer_rule"] == 132 and fb["certified_probes"] == 130
    assert pf["sampling_procedure"]["reproduced_exactly_by_heldout_draw"]
    assert pf["preflight"]["all_ok"] and pf["preflight"]["n_prompts"] == 288


def test_extended_probes_add_first_order_knowledge():
    ps = extended_probes()
    assert len(ps) == 12 and [p.key for p in ps[-2:]] == ["KA", "KB"]
    assert all(p.depth == 1 and p.kind == "knowledge" for p in ps[-2:])
    s, i = build_system(resolve_item(next(iter(load_heldout()))))
    assert s.value(i, ps[-2].ops) == "BLUE"   # the source verified: it KNOWS the truth


def test_tie_record():
    from epistemic_hysteresis.rich.items import selected_item
    p = {q.key: q for q in standard_probes()}
    t = tie_record(selected_item("S1_value_flag_corrloss"), p["ABA"])
    assert t["unknown_required"] and t["unknown_due_to_tie"] and len(t["inner_values"]) > 1
    t2 = tie_record(selected_item("S1_value_flag_corrloss"), p["AB"])
    assert t2["explanations_agree"] and not t2["unknown_required"]


# --------------------------------------------------------------------------- #
# Configs and invocation accounting
# --------------------------------------------------------------------------- #
def test_configs_exact_counts_and_guards():
    h = runner.load("configs/f2r_heldout_claude_headless.json")
    s = runner.load("configs/f2r_stability_claude_headless.json")
    ph, ps = runner.plan(h), runner.plan(s)
    assert ph["planned_invocations"] == 288 and ph["hard_cap_attempts"] == 317
    assert ps["planned_invocations"] == 160 and ps["hard_cap_attempts"] == 176
    for c in (h, s):
        assert c.model.provider == "claude_headless" and c.expected_model == "claude-sonnet-5-5"
        assert c.expected_cli_version == "2.1.317" and c.authorization_id
    pilot = runner.load("configs/f2r_pilot160_claude_headless.json")
    assert s.model == pilot.model and s.probe_set == "standard"
    assert [(c.item, c.source) for c in s.conversations] == [(c.item, c.source) for c in pilot.conversations]


def test_stability_prompts_byte_identical_to_executed():
    from epistemic_hysteresis.rich.render import render_prompt
    raw = [json.loads(l) for l in open("results/f2r_pilot160_main_raw.jsonl", encoding="utf-8")][:20]
    s = runner.load("configs/f2r_stability_claude_headless.json")
    probes = {p.key: p for p in standard_probes()}
    for r in raw:
        base = r["conversation"].rsplit("__r", 1)[0]
        conv = next(c for c in s.conversations if c.conv_id.rsplit("__r", 1)[0] == base)
        it = resolve_item(conv.item, conv.layout, conv.source, conv.para)
        sys_, i = build_system(it)
        p = probes[r["probe"]]
        assert render_prompt(it, sys_.runs[i].local(p.agent), p) == r["prompt"]


class _Charging:
    def __init__(self, model_version="claude-sonnet-5-5"):
        self.mv = model_version

    def complete(self, prompt, *, scenario_id, agent):
        from epistemic_hysteresis.agents.headless import GLOBAL_BUDGET
        from epistemic_hysteresis.agents.llm import RunRecord
        GLOBAL_BUDGET.charge()
        return RunRecord(scenario_id=scenario_id, agent=agent, provider="stub", model="stub",
                         temperature=0.0, seed=None, prompt=prompt, output="ANSWER: BLUE",
                         model_version=self.mv)


def _cfg(tmp_path, n_conv=2, **kw):
    from epistemic_hysteresis.agents.llm import LLMConfig
    ho = list(load_heldout())
    base = dict(name="t", model=LLMConfig(provider="claude_headless", model="sonnet", requires_key=False),
                conversations=[runner.Conversation(item=ho[k]) for k in range(n_conv)],
                probe_set="extended", cost_limit_usd=1.0, expected_model="claude-sonnet-5-5",
                expected_cli_version="2.1.317", authorization_id="auth-x",
                authorized_max_attempts=30, ledger_path=str(tmp_path / "ledger.jsonl"))
    base.update(kw)
    return runner.RichConfig(**base)


def _run(cfg, prefix, adapter, version="2.1.317 (Claude Code) [x]"):
    from epistemic_hysteresis.agents.headless import GLOBAL_BUDGET
    try:
        return runner.run(cfg, prefix, approve_spend=True, adapter_factory=lambda c: adapter,
                          cli_version_probe=lambda: version)
    finally:
        GLOBAL_BUDGET.reset(None)


def test_cli_version_drift_refuses(tmp_path):
    with pytest.raises(RuntimeError, match="CLI version drift"):
        _run(_cfg(tmp_path), str(tmp_path / "v"), _Charging(), version="2.1.29 (Claude Code)")


def test_ledger_enforces_one_global_cap_across_runs(tmp_path):
    cfg = _cfg(tmp_path, n_conv=4)
    smoke = cfg.model_copy(update={"conversations": cfg.conversations[:1]})
    r1 = _run(smoke, str(tmp_path / "s"), _Charging())
    assert r1["budget_charged"] == 12 and runner.ledger_used(cfg.ledger_path, "auth-x") == 12
    rest = cfg.model_copy(update={"conversations": cfg.conversations[1:3]})   # 24 planned, 18 left
    r2 = _run(rest, str(tmp_path / "m"), _Charging())
    assert r2["budget_charged"] == 18 and "cap" in r2["stopped"]
    assert runner.ledger_used(cfg.ledger_path, "auth-x") == 30
    last = cfg.model_copy(update={"conversations": cfg.conversations[3:]})
    with pytest.raises(RuntimeError, match="exhausted"):
        _run(last, str(tmp_path / "z"), _Charging())


def test_failed_attempts_and_retries_are_charged():
    from epistemic_hysteresis.agents.headless import ClaudeHeadlessAdapter, InvocationBudget
    from epistemic_hysteresis.agents.llm import LLMConfig
    calls = {"n": 0}

    def run(argv, cwd, prompt):
        calls["n"] += 1
        return (1, "", "boom")

    b = InvocationBudget(limit=10)
    a = ClaudeHeadlessAdapter(LLMConfig(provider="claude_headless", model="sonnet", requires_key=False,
                                        max_retries=2), budget=b)
    a._run = run
    a.complete("q", scenario_id="s", agent="A")
    assert calls["n"] == 2 and b.used == 2    # every subprocess attempt is charged


def test_model_drift_stops(tmp_path):
    r = _run(_cfg(tmp_path, ledger_path=str(tmp_path / "l2.jsonl")), str(tmp_path / "d"),
             _Charging(model_version="claude-other"))
    assert r["invocations"] == 1 and "model drift" in r["stopped"]


# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #
def test_heldout_report_on_mock(tmp_path):
    from epistemic_hysteresis.rich.heldout_report import report
    cfg = runner.load("configs/f2r_heldout_mock.json")
    res = runner.run(cfg.model_copy(update={"conversations": cfg.conversations[:6]}), str(tmp_path / "h"))
    ss = [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")]
    frozen = json.load(open("results/f2r_heldout_preflight.json", encoding="utf-8"))["frozen_baselines"]
    r = report(ss, frozen)
    assert r["cluster_unit"] == "item" and r["n_items"] == 3
    rp = r["comparisons_certified"]
    assert rp["recursive_symbolic_oracle"]["baseline_accuracy"] == 1.0
    assert "met" in r["pre_registered_criterion"]
    assert r["order1_knowledge"]["n"] == 12   # KA, KB x 6 conversations
    assert r["veridical_higher_order"]["accuracy"] is not None


def test_stability_pairing_by_hash(tmp_path):
    from epistemic_hysteresis.rich.stability import pair_runs, report
    cfg = runner.load("configs/f2r_stability_mock.json")
    sub = cfg.model_copy(update={"conversations": cfg.conversations[:2]})
    a = runner.run(sub.model_copy(update={"conversations": [c.model_copy(update={"replicate": 0})
                                                            for c in sub.conversations]}),
                   str(tmp_path / "a"))
    b = runner.run(sub, str(tmp_path / "b"))
    r = report([a["raw.jsonl"]], [b["raw.jsonl"]], [a["sessions.jsonl"]], [b["sessions.jsonl"]])
    assert r["n_pairs"] == 20 and r["exact_repeat_disagreement"]["rate"] == 0.0
    ra = [json.loads(l) for l in open(a["raw.jsonl"], encoding="utf-8")]
    rb = [json.loads(l) for l in open(b["raw.jsonl"], encoding="utf-8")]
    rb[0]["prompt_sha256"] = hashlib.sha256(b"different").hexdigest()
    with pytest.raises(ValueError, match="not an exact repeat"):
        pair_runs(ra, rb)


# --------------------------------------------------------------------------- #
# Restart safety
# --------------------------------------------------------------------------- #
def test_killed_run_is_charged_from_raw_log_plus_allowance(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    prefix = str(tmp_path / "killed")
    # simulate a run that wrote its start entry and 5 logged invocations, then died
    ledger.write_text(json.dumps({"event": "start", "authorization_id": "auth-k", "prefix": prefix}) + "\n")
    with open(prefix + "_raw.jsonl", "w", encoding="utf-8") as fh:
        for k in range(5):
            fh.write(json.dumps({"conversation": "c0", "probe": f"p{k}", "attempts": 1 if k else 2}) + "\n")
    assert runner.ledger_used(str(ledger), "auth-k", max_retries=2) == 6 + 2


def test_restart_cannot_duplicate_or_reset_budget(tmp_path):
    cfg = _cfg(tmp_path, ledger_path=str(tmp_path / "l.jsonl"))
    smoke = cfg.model_copy(update={"conversations": cfg.conversations[:1]})
    _run(smoke, str(tmp_path / "s1"), _Charging())
    # restart with a NEW prefix but the same conversation: refused
    with pytest.raises(RuntimeError, match="re-execute"):
        _run(smoke, str(tmp_path / "s2"), _Charging())
    # the remaining slice still runs, and the budget continues from the ledger
    rest = cfg.model_copy(update={"conversations": cfg.conversations[1:]})
    r = _run(rest, str(tmp_path / "m"), _Charging())
    assert r["budget_charged"] == 12 and runner.ledger_used(cfg.ledger_path, "auth-x") == 24
    entries = [json.loads(l) for l in open(cfg.ledger_path, encoding="utf-8")]
    assert [e["event"] for e in entries] == ["start", "finish", "start", "finish"]


def test_stability_full_report_on_mock(tmp_path):
    from epistemic_hysteresis.rich.stability_full import full_report
    cfg = runner.load("configs/f2r_stability_mock.json")
    sub = cfg.model_copy(update={"conversations": cfg.conversations[:4]})
    a = runner.run(sub.model_copy(update={"conversations": [c.model_copy(update={"replicate": 0})
                                                            for c in sub.conversations]}),
                   str(tmp_path / "a"))
    b = runner.run(sub, str(tmp_path / "b"))
    r = full_report([a["raw.jsonl"]], [b["raw.jsonl"]], [a["sessions.jsonl"]], [b["sessions.jsonl"]],
                    heldout_mirror_rate=0.042)
    assert r["n_valid_pairs"] == 40 and r["disagreement"]["overall"]["changed"] == 0
    assert r["transitions"]["correct_to_incorrect"] == 0
    assert set(r["role_mirror_vs_exact_repeat"]["per_item_mirror_minus_repeat"]) == {
        "S1_value_flag_corrloss", "S2_value_norep_corrreplyloss"}
    assert r["disagreement"]["certified_depth"]["n"] > 0


def test_stability_full_report_detects_changes(tmp_path):
    from epistemic_hysteresis.rich.stability_full import full_report
    cfg = runner.load("configs/f2r_stability_mock.json")
    sub = cfg.model_copy(update={"conversations": cfg.conversations[:2]})
    a = runner.run(sub.model_copy(update={"conversations": [c.model_copy(update={"replicate": 0})
                                                            for c in sub.conversations]}),
                   str(tmp_path / "a"))
    b = runner.run(sub, str(tmp_path / "b"))
    ses = [json.loads(l) for l in open(b["sessions.jsonl"], encoding="utf-8")]
    ses[0]["probes"][1]["answer"] = "UNKNOWN" if ses[0]["probes"][1]["answer"] != "UNKNOWN" else "RED"
    with open(b["sessions.jsonl"], "w", encoding="utf-8") as fh:
        for s in ses:
            fh.write(json.dumps(s) + "\n")
    r = full_report([a["raw.jsonl"]], [b["raw.jsonl"]], [a["sessions.jsonl"]], [b["sessions.jsonl"]])
    assert r["disagreement"]["overall"]["changed"] == 1
    t = r["transitions"]
    assert t["unknown_to_definite"] + t["definite_to_unknown"] + t["definite_to_other_definite"] == 1
