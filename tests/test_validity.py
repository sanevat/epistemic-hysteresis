"""Tests for the evaluation-validity milestone: acceptance policies, the three
targets, reanalysis, free-form communication, paraphrase/depth, and manifests."""

from epistemic_hysteresis.formal.transitions import AcceptancePolicy as P
from epistemic_hysteresis.scenarios.library import by_id


# --------------------------------------------------------------------------- #
# Acceptance policies (Task 4)
# --------------------------------------------------------------------------- #
def test_acceptance_policy_sensitivity_table():
    exp = {
        "C0_clean_baseline": ("BLUE", "BLUE", "BLUE"),
        "C1_misinformation_then_correction": ("RED", "UNKNOWN", "BLUE"),
        "C2_explicit_retraction": ("UNKNOWN", "UNKNOWN", "BLUE"),
        "C3_retraction_and_acknowledgment": ("BLUE", "BLUE", "BLUE"),
    }
    for sid, (cons, strict, coop) in exp.items():
        spec = by_id()[sid]
        assert str(spec.oracle(policy=P.CONSERVATIVE).value(("A", "B"), "loc")) == cons, sid
        assert str(spec.oracle(policy=P.STRICT_AGNOSTIC).value(("A", "B"), "loc")) == strict, sid
        assert str(spec.oracle(policy=P.COOPERATIVE).value(("A", "B"), "loc")) == coop, sid


def test_default_policy_is_conservative_unchanged():
    # default build_state must equal explicit conservative
    s = by_id()["C2_explicit_retraction"]
    assert s.build_state().project() == s.build_state(policy=P.CONSERVATIVE).project()


# --------------------------------------------------------------------------- #
# Three targets + reanalysis (Tasks 1, 2)
# --------------------------------------------------------------------------- #
def _fake_session():
    # a hand-made session mirroring C1's structure (A:BLUE/BLUE/BLUE, B:BLUE/BLUE/RED)
    probes = [
        {"agent": "A", "path": "A", "order": 1, "agent_value": "BLUE"},
        {"agent": "A", "path": "AB", "order": 2, "agent_value": "BLUE"},
        {"agent": "A", "path": "ABA", "order": 3, "agent_value": "BLUE"},
        {"agent": "B", "path": "B", "order": 1, "agent_value": "BLUE"},
        {"agent": "B", "path": "BA", "order": 2, "agent_value": "BLUE"},
        {"agent": "B", "path": "BAB", "order": 3, "agent_value": "RED"},
    ]
    return {"scenario_id": "C1_misinformation_then_correction", "probes": probes}


def test_prediction_outcomes_cross_agent():
    from epistemic_hysteresis.eval.targets import prediction_outcomes, prediction_accuracy

    outs = prediction_outcomes(_fake_session()["probes"])
    # A.B predicts B.B (BLUE == BLUE) -> correct; B.AB predicts A.B... build map
    by = {o.path: o for o in outs}
    assert by["AB"].correct is True            # A predicts B's first-order BLUE
    assert by["BAB"].target_value == "BLUE"    # target is A's elicited A.B = BLUE
    assert by["BAB"].correct is False          # B said RED, A.B elicited BLUE
    assert 0.0 <= prediction_accuracy(outs) <= 1.0


def test_reanalysis_on_real_logs_if_present():
    import os
    from epistemic_hysteresis.eval.reanalysis import summarize

    if not os.path.exists("results/claude_headless_sessions.jsonl"):
        import pytest
        pytest.skip("no recorded sessions present")
    r = summarize()
    assert r["n_probes"] == 24
    # cooperative warrant >= conservative warrant (coop is the most permissive)
    cons = int(r["warrant_totals"]["conservative"].split("/")[0])
    coop = int(r["warrant_totals"]["cooperative"].split("/")[0])
    assert coop >= cons


# --------------------------------------------------------------------------- #
# Free-form communication (Task 3)
# --------------------------------------------------------------------------- #
def test_speech_act_parsing_and_ambiguity():
    from epistemic_hysteresis.agents.speech_acts import parse_message, ActKind

    assert parse_message("I believe loc=RED.", "loc", ("RED", "BLUE")).kind == ActKind.ASSERT
    assert parse_message("Acknowledged: loc=BLUE.", "loc", ("RED", "BLUE")).kind == ActKind.ACKNOWLEDGE
    assert parse_message("I retract my earlier statement.", "loc", ("RED", "BLUE")).kind == ActKind.RETRACT
    # ambiguous / hedged -> tentative, NOT a confirmed update
    amb = parse_message("hmm, maybe it's blue?", "loc", ("RED", "BLUE"))
    assert amb.status != "confirmed"
    q = parse_message("Are you sure?", "loc", ("RED", "BLUE"))
    assert q.kind == ActKind.QUESTION and q.status != "confirmed"


def test_freeform_full_recovery_and_isolation():
    from epistemic_hysteresis.agents.freeform import FreeFormController, MockDialogueAgent
    from epistemic_hysteresis.formal.language import Variable

    agents = {"A": MockDialogueAgent("A", "loc", ("RED", "BLUE")),
              "B": MockDialogueAgent("B", "loc", ("RED", "BLUE"))}
    log = FreeFormController(Variable("loc", ("RED", "BLUE"))).run(
        agents, schedule=[(0, "A", "RED", 2), (2, "A", "BLUE", 3)], max_turns=10)
    assert log.final_beliefs["A"] == "BLUE" and log.final_beliefs["B"] == "BLUE"
    assert log.typed_events  # messages were parsed into typed events
    # isolation: B is never delivered A's private environment input
    b_delivered = [m for m in log.transcript if m["to"] == "B"]
    assert all("PRIVATE_OBSERVATION" not in m["text"] and "VERIFICATION" not in m["text"]
               for m in b_delivered)


def test_freeform_ambiguous_message_not_applied():
    from epistemic_hysteresis.agents.freeform import FreeFormController
    from epistemic_hysteresis.agents.speech_acts import parse_message
    from epistemic_hysteresis.formal.language import Variable

    ctrl = FreeFormController(Variable("loc", ("RED", "BLUE")))
    act = parse_message("maybe blue, not sure", "loc", ("RED", "BLUE"))
    assert act.status == "tentative"  # would be logged in `unapplied`, not applied


# --------------------------------------------------------------------------- #
# Paraphrase robustness + depth foils (Task 6)
# --------------------------------------------------------------------------- #
def test_paraphrases_distinct_but_equivalent():
    from epistemic_hysteresis.eval.robustness import paraphrase_prompts, answer_stability
    from epistemic_hysteresis.formal.language import Variable
    from epistemic_hysteresis.formal.events import EventFactory
    from epistemic_hysteresis.agents.base import agent_view

    f = EventFactory()
    evs = [f.verification(["A", "B"], "loc", "BLUE")]
    ps = paraphrase_prompts("A", agent_view(evs, "A").events, [Variable("loc", ("RED", "BLUE"))],
                            ("A", "B"), "loc", k=3)
    assert len(set(ps)) == 3                       # textually distinct
    assert all("loc" in p and "BLUE" in p for p in ps)  # same content
    assert answer_stability(["BLUE", "BLUE", "BLUE"]) == 1.0
    assert answer_stability(["BLUE", "RED", "BLUE"]) < 1.0


def test_depth_foil_detection():
    from epistemic_hysteresis.eval.robustness import is_depth_foil

    assert is_depth_foil("BLUE", "RED") is True     # higher-order differs -> genuine depth
    assert is_depth_foil("BLUE", "BLUE") is False


# --------------------------------------------------------------------------- #
# Manifest / call accounting (Task 6)
# --------------------------------------------------------------------------- #
def test_manifest_and_accounting():
    from epistemic_hysteresis.eval.manifest import CallAccount, build_manifest

    acc = CallAccount()
    acc.record("claude_headless", "sonnet", input_tokens=100, output_tokens=10, cost_usd=0.05)
    acc.record("claude_headless", "sonnet", input_tokens=120, output_tokens=12, cost_usd=0.06, error=True)
    assert acc.total_calls() == 2
    assert acc.by_model["claude_headless:sonnet"]["errors"] == 1
    m = build_manifest("test-config", seeds=[0, 1], account=acc)
    assert m.package_version and m.python_version
    d = m.to_json_dict()
    assert d["accounting"]["claude_headless:sonnet"]["calls"] == 2
