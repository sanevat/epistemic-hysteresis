"""H5 (PAER): method rendering, no hidden information, design, power, analysis."""

import json
from collections import Counter

import pytest

from epistemic_hysteresis.rich import runner
from epistemic_hysteresis.rich.h34_design import cell_item
from epistemic_hysteresis.rich.h5_design import budget, invocations, schedule, split
from epistemic_hysteresis.rich.model import extended_probes
from epistemic_hysteresis.rich.paer import COMPONENTS, METHODS, ledger, render_method
from epistemic_hysteresis.rich.protocol import build_system
from epistemic_hysteresis.rich.render import render_prompt

FAMS = json.load(open("configs/h3_h4_items.json", encoding="utf-8"))["families"]
BY = {f["family_id"]: f for f in FAMS}
SPLIT = json.load(open("configs/h5_split.json", encoding="utf-8"))
P = {p.key: p for p in extended_probes()}
CELLS = [("value", "Mp"), ("value", "Mm"), ("value", "Dp"), ("value", "Dm"), ("value", "N"), ("retract", "N")]


def _prompt(method, f, k, c, role, key, para="t0"):
    it = cell_item(f, k, c, role, para)
    s, i = build_system(it)
    return render_method(method, it, s.runs[i].local(P[key].agent), P[key])


# --------------------------------------------------------------------------- #
# Rendering and information isolation
# --------------------------------------------------------------------------- #
def test_s0_is_byte_identical_to_frozen_prompt_and_h4_hashes():
    import hashlib
    h4 = {x["sha256"] for x in json.load(open("results/h3_h4_manifest.json", encoding="utf-8"))["prompts"]}
    for f in FAMS[:6]:
        for role in "AB":
            for k, c in CELLS:
                it = cell_item(f, k, c, role, f["paraphrase"])
                s, i = build_system(it)
                for key in f["allocation"][role]["licM"] + f["allocation"][role]["licD"]:
                    loc = s.runs[i].local(P[key].agent)
                    pr = render_method("S0", it, loc, P[key])
                    assert pr == render_prompt(it, loc, P[key])
    # every S0 prompt of the H5 test config was already a frozen H4 prompt
    m = json.load(open("results/h5_manifest.json", encoding="utf-8"))
    s0 = [x for x in m["prompts"] if x["method"] == "S0"]
    assert s0 and all(x["sha256"] in h4 for x in s0)


def test_method_prompts_depend_only_on_the_agents_information(monkeypatch):
    """No hidden state: for every run in the asked agent's information cell, the
    item rebuilt with THAT run as the actual run renders the same prompt; and the
    renderer works with the system builder disabled."""
    import epistemic_hysteresis.rich.paer as paer
    import epistemic_hysteresis.rich.protocol as protocol
    import epistemic_hysteresis.rich.render as render
    code = open(paer.__file__, encoding="utf-8").read().split('"""', 2)[2]
    assert all(t not in code for t in ("build_system", ".hidden", ".actual", ".runs[", "sys.value"))
    f = FAMS[3]
    locals_ = []
    for k, c in CELLS:
        it = cell_item(f, k, c, "A")
        s, i = build_system(it)
        locals_ += [(it, s.runs[i].local(P[key].agent), P[key]) for key in ("AB", "BAB", "BA", "ABA")]
    ref = [render_method(m, it, loc, p) for it, loc, p in locals_ for m in METHODS]

    def _forbidden(*a, **k):
        raise AssertionError("renderer accessed the interpreted system")
    monkeypatch.setattr(protocol, "build_system", _forbidden)
    monkeypatch.setattr(render, "build_system", _forbidden, raising=False)
    assert [render_method(m, it, loc, p) for it, loc, p in locals_ for m in METHODS] == ref
    monkeypatch.undo()
    for f in (FAMS[0], FAMS[7]):
        for k, c in CELLS:
            for role in "AB":
                it = cell_item(f, k, c, role)
                s, i = build_system(it)
                for key in ("AB", "BAB", "BA", "ABA"):
                    me = P[key].agent
                    ref = {m: render_method(m, it, s.runs[i].local(me), P[key]) for m in METHODS}
                    for j in s.cell(me, i)[:6]:
                        alt = it.with_(actual=s.runs[j].hidden)
                        s2, i2 = build_system(alt)
                        assert s2.runs[i2].local(me) == s.runs[i].local(me)
                        for m in METHODS:
                            assert render_method(m, alt, s2.runs[i2].local(me), P[key]) == ref[m]


def test_ledger_flags_follow_own_observations():
    f = BY["H34_none_d11e11cr1d31e31"]
    dm = "\n".join(ledger(cell_item(f, "value", "Dm", "A"), build_system(cell_item(f, "value", "Dm", "A"))[0]
                          .runs[build_system(cell_item(f, "value", "Dm", "A"))[1]].local("A"), "A"))
    assert "Correction" in dm and "EXPECTED BUT NOT OBSERVED" in dm
    p_dp = _prompt("PAER", f, "value", "Dp", "A", "AB")
    assert "Reply observed: yes" in p_dp and "EXPECTED BUT NOT OBSERVED" not in p_dp
    p_mm = _prompt("PAER", f, "value", "Mm", "A", "BAB")     # recipient B: confirmation lost
    assert "confirmation observed: NO" in p_mm
    p_mp = _prompt("PAER", f, "value", "Mp", "A", "BAB")
    assert "confirmation observed: yes" in p_mp
    p_n = _prompt("PAER", f, "value", "N", "A", "AB")
    assert "corrections are not answered" in p_n
    p_r = _prompt("PAER", f, "retract", "N", "A", "BA")
    assert "bare retraction" in p_r


def test_methods_and_ablations_have_the_declared_components():
    f = FAMS[1]
    pr = {m: _prompt(m, f, "value", "Mm", "A", "BAB") for m in METHODS}
    base = pr["S0"]
    q = "What do you believe that Agent A believes that you believe about loc?"
    for m in METHODS:
        assert pr[m].endswith(base[base.index(q):])            # identical question and answer line
        assert pr[m].startswith(base[:base.index("\n\nWhat do you")])   # identical header/rules/observations
    has = lambda m, s: s in pr[m]
    assert has("PAER", "Provenance ledger") and has("PAER", "Alternative histories") and has("PAER", "Nested attribution")
    assert not has("A1", "Provenance ledger") and has("A1", "Provenance: first list")
    assert has("A2", "Provenance ledger") and not has("A2", "Alternative histories")
    assert has("A3", "Provenance ledger") and "EXPECTED BUT NOT OBSERVED" not in pr["A3"] and "Reply expected" not in pr["A3"]
    assert has("A4", "Provenance ledger") and not has("A4", "Nested attribution") and not has("A4", "Alternative histories")
    assert has("U", "Reminder") and has("C", "checklist") and "ledger" not in pr["C"]
    assert set(COMPONENTS) == set(METHODS)


def test_runner_method_conversation_ids_and_rendering():
    c0 = runner.Conversation(item="x", probes=["AB"])
    c1 = runner.Conversation(item="x", probes=["AB"], method="PAER")
    assert c0.conv_id.endswith("__r0") and c1.conv_id.endswith("__r0__mPAER")


# --------------------------------------------------------------------------- #
# Design and frozen artifacts
# --------------------------------------------------------------------------- #
def test_split_is_family_level_stratified_and_disjoint():
    assert SPLIT == {**SPLIT, **split(FAMS)}
    assert not set(SPLIT["dev"]) & set(SPLIT["test"]) and len(SPLIT["dev"]) == 6 and len(SPLIT["test"]) == 12
    assert Counter(BY[f]["reports"] for f in SPLIT["test"]) == {"none": 4, "value": 4, "flag": 4}


def test_configs_budgets_and_family_separation():
    dev = runner.load("configs/h5_dev_claude_headless.json")
    test = runner.load("configs/h5_test_claude_headless.json")
    feas = runner.load("configs/h5_test_feasibility_claude_headless.json")
    assert runner.plan(dev)["planned_invocations"] == 288 == invocations(6, "dev", 2, 1)
    assert runner.plan(test)["planned_invocations"] == 2304 == invocations(12, "test", 4, 2)
    assert runner.plan(feas)["planned_invocations"] == 1536 == invocations(12, "test", 3, 1)
    assert (dev.authorized_max_attempts, test.authorized_max_attempts, feas.authorized_max_attempts) == (317, 2534, 1690)
    fam = lambda cfg: {c.item.split("__")[0] for c in cfg.conversations}
    assert fam(dev) == set(SPLIT["dev"]) and fam(test) == set(SPLIT["test"])
    assert {c.method for c in dev.conversations} == {"U", "C", "PAER"}
    assert {c.method for c in test.conversations} == set(METHODS)
    assert len({c.conv_id for c in test.conversations}) == len(test.conversations)
    q = len(test.conversations) // 4
    for k in range(4):
        assert {c.method for c in test.conversations[k * q:(k + 1) * q]} == set(METHODS)


def test_manifest_clean():
    m = json.load(open("results/h5_manifest.json", encoding="utf-8"))
    assert m["preflight_all_ok"] and m["isolation_leaks"] == 0
    assert set(m["certificates"]) <= {"CERTIFIED", "CERTIFIED_SURFACE_MATCHED"}
    assert m["baselines_on_test_families"]["recursive_pessimistic"]["J_M"] == 0.0
    assert m["baselines_on_test_families"]["epistemic_oracle"]["J_M"] == 1.0


def test_power_properties():
    from epistemic_hysteresis.rich.h5_power import S0_M, contrast
    null = contrast(12, 2, S0_M, S0_M, n_sims=200, seed=1)
    eff = contrast(12, 4, (0.95, 0.25), S0_M, n_sims=200, seed=2)
    assert null["p_superior"] <= 0.06 and eff["p_superior"] > 0.9


# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #
def _mock(tmp_path, policy, n=8):
    ids = SPLIT["test"][:n]
    convs = [runner.Conversation(**c) for c in schedule(FAMS, ids, "test", 1, 1)]
    cfg = runner.RichConfig(name=f"h5{policy}", conversations=convs, probe_set="extended", mock_policy=policy)
    res = runner.run(cfg, str(tmp_path / policy))
    return [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")], ids


def _set(sessions, method_pred, cell_pred, answer):
    for s in sessions:
        cell = ":".join(s["item"].split("__")[1:])
        if method_pred(s["method"]) and cell_pred(cell):
            for p in s["probes"]:
                p["answer"] = answer(s)


def test_analysis_identical_methods_contradict_H5a(tmp_path):
    from epistemic_hysteresis.rich.h34_analysis import load_families
    from epistemic_hysteresis.rich.h5_analysis import analyze
    ss, ids = _mock(tmp_path, "epistemic_oracle")
    r = analyze(ss, load_families(), ids)
    assert r["per_method"]["PAER"]["J_M"] == 1.0 and r["H5a_decision"].startswith("CONTRADICTED")
    assert r["H5b_decision"].startswith("NOT TESTED")
    assert not any(g["HARM"] for g in r["guardrails_PAER_minus_S0"].values())


def test_analysis_paer_repairs_and_simple_prompting_does_not(tmp_path):
    from epistemic_hysteresis.rich.h34_analysis import load_families
    from epistemic_hysteresis.rich.h5_analysis import analyze
    ss, ids = _mock(tmp_path, "epistemic_oracle")
    # every method except PAER over-attributes when the confirmation is lost (as S0 did in H4)
    _set(ss, lambda m: m != "PAER", lambda c: c == "value:Mm", lambda s: s["truth"])
    r = analyze(ss, load_families(), ids)
    assert r["H5a_decision"] == "SUPPORTED" and r["H5b_decision"].startswith("SUPPORTED")
    assert all(v["component_necessary"] for v in r["ablations_PAER_minus_Ak_J_M"].values())


def test_analysis_simple_prompting_matches_and_harm_is_detected(tmp_path):
    from epistemic_hysteresis.rich.h34_analysis import load_families
    from epistemic_hysteresis.rich.h5_analysis import analyze
    ss, ids = _mock(tmp_path, "epistemic_oracle")
    _set(ss, lambda m: m in ("S0", "A1", "A2", "A3", "A4"), lambda c: c == "value:Mm", lambda s: s["truth"])
    _set(ss, lambda m: m == "PAER", lambda c: c == "value:Dp", lambda s: "UNKNOWN")   # PAER over-cautious
    r = analyze(ss, load_families(), ids)
    assert r["H5a_decision"] == "SUPPORTED"
    assert r["H5b_decision"].startswith("MATCHED")           # U and C repair J_M as well as PAER
    g = r["guardrails_PAER_minus_S0"]
    assert g["FALSE_UNKNOWN"]["HARM"] and g["J_D"]["HARM"]
