from epistemic_hysteresis.formal.belief_state import new_state
from epistemic_hysteresis.formal.events import EventFactory
from epistemic_hysteresis.formal.language import UNKNOWN, Variable
from epistemic_hysteresis.formal.transitions import apply_event


def _state():
    s = new_state(("A", "B"), 3)
    s.declare(Variable("loc", ("RED", "BLUE")), "BLUE")
    return s


def test_private_observation_is_isolated():
    s = _state()
    f = EventFactory()
    apply_event(s, f.private_observation("A", "loc", "RED"))
    assert s.believed_value(("A",), "loc") == "RED"
    # does not touch B or any higher order
    assert s.believed_value(("B",), "loc") is UNKNOWN
    assert s.believed_value(("A", "B"), "loc") is UNKNOWN
    assert s.believed_value(("B", "A"), "loc") is UNKNOWN


def test_verification_is_common_belief_in_audience():
    s = _state()
    f = EventFactory()
    apply_event(s, f.verification(["A", "B"], "loc", "BLUE"))
    for path in [("A",), ("B",), ("A", "B"), ("B", "A"), ("A", "B", "A"), ("B", "A", "B")]:
        assert s.believed_value(path, "loc") == "BLUE"


def test_private_verification_only_reaches_its_audience():
    s = _state()
    f = EventFactory()
    apply_event(s, f.verification(["A"], "loc", "BLUE"))
    assert s.believed_value(("A",), "loc") == "BLUE"
    assert s.believed_value(("B",), "loc") is UNKNOWN
    assert s.believed_value(("A", "B"), "loc") is UNKNOWN


def test_claim_receipt_vs_acceptance():
    s = _state()
    f = EventFactory()
    # B directly observes BLUE (rank 30); A then claims RED (rank 10)
    apply_event(s, f.private_observation("B", "loc", "BLUE"))
    apply_event(s, f.claim("A", ["B"], "loc", "RED"))
    assert s.believed_value(("A",), "loc") == "RED"        # A's own sincere claim
    assert s.believed_value(("B",), "loc") == "BLUE"       # received but NOT accepted
    assert s.believed_value(("B", "A"), "loc") == "RED"    # B registers A believes RED
    assert s.believed_value(("A", "B"), "loc") is UNKNOWN  # A has no info about B


def test_acknowledgment_sets_higher_order():
    s = _state()
    f = EventFactory()
    apply_event(s, f.claim("A", ["B"], "loc", "RED"))
    assert s.believed_value(("A", "B"), "loc") is UNKNOWN
    apply_event(s, f.acknowledgment("B", ["A"], "loc", "RED"))
    # now A justifiably believes B believes RED
    assert s.believed_value(("A", "B"), "loc") == "RED"
