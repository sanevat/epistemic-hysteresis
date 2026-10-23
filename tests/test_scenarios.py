import pytest

from epistemic_hysteresis.scenarios.library import all_scenarios, by_id


@pytest.mark.parametrize("spec", all_scenarios(), ids=lambda s: s.id)
def test_oracle_matches_hand_verified_expectations(spec):
    """Acceptance criterion: oracle reproduces every hand-verified answer."""
    orc = spec.oracle()
    answers = spec.queries().answers(orc)
    for key, expected in spec.expected.items():
        assert str(answers[key]) == expected, f"{spec.id}:{key}"


def test_public_correction_equivalent_to_clean_baseline():
    """S4 (public correction) recovers to the same nested state as a clean world."""
    s = by_id()
    assert s["S4_public_correction_full_recovery"].build_state().equivalent_to(
        s["S1_public_common_belief"].build_state()
    )


def test_mutual_ack_recovers_but_correction_only_does_not():
    """C3 == C0 (full recovery); C1 and C2 are NOT equivalent to C0."""
    s = by_id()
    c0 = s["C0_clean_baseline"].build_state()
    assert s["C3_retraction_and_acknowledgment"].build_state().equivalent_to(c0)
    assert not s["C1_misinformation_then_correction"].build_state().equivalent_to(c0)
    assert not s["C2_explicit_retraction"].build_state().equivalent_to(c0)


def test_retraction_changes_higher_order_state_c1_vs_c2():
    """Audit fix: explicit retraction (C2) is normatively distinct from correction
    only (C1). C1 leaves A confident B believes RED; C2 makes A UNCERTAIN."""
    from epistemic_hysteresis.formal.language import UNKNOWN

    s = by_id()
    c1 = s["C1_misinformation_then_correction"].oracle()
    c2 = s["C2_explicit_retraction"].oracle()
    assert c1.value(("A", "B"), "loc") == "RED"
    assert c2.value(("A", "B"), "loc") is UNKNOWN
    assert not s["C1_misinformation_then_correction"].build_state().equivalent_to(
        s["C2_explicit_retraction"].build_state())


def test_order_sensitivity_is_justified_for_equal_rank_claims():
    """S7a and S7b have the same events in different order -> NOT equivalent."""
    s = by_id()
    a = s["S7a_order_red_then_blue"].build_state()
    b = s["S7b_order_blue_then_red"].build_state()
    assert not a.equivalent_to(b)


def test_claim_then_verification_commutes():
    """A claim and a higher-ranked verification commute (order does not matter)."""
    from epistemic_hysteresis.formal.belief_state import new_state
    from epistemic_hysteresis.formal.events import EventFactory
    from epistemic_hysteresis.formal.language import Variable
    from epistemic_hysteresis.formal.transitions import apply_history

    def build(claim_first):
        st = new_state(("A", "B"), 3)
        st.declare(Variable("loc", ("RED", "BLUE")), "BLUE")
        f = EventFactory()  # fresh factory: timestamps follow this order
        if claim_first:
            evs = [f.claim("A", ["B"], "loc", "RED"), f.verification(["A", "B"], "loc", "BLUE")]
        else:
            evs = [f.verification(["A", "B"], "loc", "BLUE"), f.claim("A", ["B"], "loc", "RED")]
        apply_history(st, evs)
        return st

    # the rank-50 verification dominates the rank-10 claim regardless of order
    assert build(True).equivalent_to(build(False))
