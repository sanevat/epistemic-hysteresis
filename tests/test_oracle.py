from epistemic_hysteresis.formal.belief_state import new_state
from epistemic_hysteresis.formal.events import EventFactory
from epistemic_hysteresis.formal.language import Variable, believes
from epistemic_hysteresis.formal.oracle import SymbolicOracle
from epistemic_hysteresis.formal.transitions import apply_event


def _oracle():
    s = new_state(("A", "B"), 3)
    s.declare(Variable("loc", ("RED", "BLUE")), "BLUE")
    f = EventFactory()
    apply_event(s, f.claim("A", ["B"], "loc", "RED"))
    apply_event(s, f.acknowledgment("B", ["A"], "loc", "RED"))
    return SymbolicOracle(s)


def test_holds_formula_and_string():
    orc = _oracle()
    assert orc.holds("loc=BLUE")                      # world truth
    assert orc.holds(believes("A", "loc", "RED"))     # A believes RED
    assert orc.holds("B_A[B_B[loc=RED]]")             # A believes B believes RED
    assert not orc.holds("B_A[B_B[loc=BLUE]]")
    assert orc.holds("~B_A[B_B[loc=BLUE]]")


def test_value_queries():
    orc = _oracle()
    assert orc.value((), "loc") == "BLUE"
    assert orc.value(("A",), "loc") == "RED"
    assert orc.value(("A", "B"), "loc") == "RED"
