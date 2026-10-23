from epistemic_hysteresis.formal.belief_state import BeliefState, Support, new_state
from epistemic_hysteresis.formal.language import UNKNOWN, Variable


def _state():
    s = new_state(("A", "B"), 3)
    s.declare(Variable("loc", ("RED", "BLUE")), "BLUE")
    return s


def test_world_value_and_unknown():
    s = _state()
    assert s.believed_value((), "loc") == "BLUE"           # objective truth
    assert s.believed_value(("A",), "loc") is UNKNOWN       # no belief yet


def test_rank_then_recency_resolution():
    s = _state()
    s.add_support(("A",), "loc", Support("RED", 10, 0, "e0", frozenset({"A"})))
    assert s.believed_value(("A",), "loc") == "RED"
    # higher rank wins regardless of order
    s.add_support(("A",), "loc", Support("BLUE", 50, 1, "e1", frozenset({"A"})))
    assert s.believed_value(("A",), "loc") == "BLUE"
    # equal rank -> latest timestamp wins (recency)
    s.add_support(("A",), "loc", Support("RED", 50, 2, "e2", frozenset({"A"})))
    assert s.believed_value(("A",), "loc") == "RED"


def test_deactivate_by_event_reverts_to_next_best():
    s = _state()
    s.add_support(("B",), "loc", Support("RED", 10, 0, "claim", frozenset({"A", "B"})))
    s.add_support(("B",), "loc", Support("BLUE", 10, 1, "later", frozenset({"A", "B"})))
    assert s.believed_value(("B",), "loc") == "BLUE"
    s.deactivate_by_event("later")
    assert s.believed_value(("B",), "loc") == "RED"
    s.deactivate_by_event("claim")
    assert s.believed_value(("B",), "loc") is UNKNOWN


def test_depends_on_cascade():
    s = _state()
    s.add_support(("B",), "loc", Support("RED", 10, 0, "claim", frozenset({"A", "B"})))
    s.add_support(("A", "B"), "loc", Support("RED", 10, 1, "derived",
                  frozenset({"A", "B"}), depends_on=frozenset({"claim"})))
    # retracting the claim also undermines the derived support
    n = s.deactivate_by_event("claim")
    assert n == 2
    assert s.believed_value(("A", "B"), "loc") is UNKNOWN


def test_projection_and_equivalence():
    s1 = _state()
    s2 = _state()
    s1.add_support(("A",), "loc", Support("RED", 10, 0, "e", frozenset({"A"})))
    assert not s1.equivalent_to(s2)
    s2.add_support(("A",), "loc", Support("RED", 99, 5, "e2", frozenset({"A"})))
    # same believed value at every path -> equivalent, even though provenance differs
    assert s1.equivalent_to(s2)
    proj = s1.project()
    assert proj[(("A",), "loc")] == "RED"
    assert proj[((), "loc")] == "BLUE"


def test_depth_bound_silently_ignores_too_deep():
    s = new_state(("A", "B"), 2)
    s.declare(Variable("loc", ("RED", "BLUE")), "BLUE")
    s.add_support(("A", "B", "A"), "loc", Support("RED", 10, 0, "e", frozenset()))
    # depth 2: the length-3 path is not tracked
    assert ((("A", "B", "A"), "loc")) not in s.supports
