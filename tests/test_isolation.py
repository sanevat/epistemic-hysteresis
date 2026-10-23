"""Agent information-isolation tests (acceptance criterion).

Isolation here is structural: (1) an agent's view excludes events it did not
witness, and (2) events an agent did not witness provably do not change any
belief path rooted at that agent.
"""

from epistemic_hysteresis.agents.base import agent_view
from epistemic_hysteresis.formal.belief_state import new_state
from epistemic_hysteresis.formal.events import EventFactory
from epistemic_hysteresis.formal.language import Variable, enumerate_paths
from epistemic_hysteresis.formal.transitions import apply_history


def _history():
    f = EventFactory()
    return [
        f.private_observation("A", "loc", "RED"),   # A-private
        f.claim("A", ["B"], "loc", "RED"),           # both
        f.private_observation("B", "loc", "BLUE"),  # B-private
        f.verification(["A"], "loc", "BLUE"),        # A-private
    ]


def test_agent_view_excludes_unwitnessed_events():
    hist = _history()
    av = agent_view(hist, "A")
    bv = agent_view(hist, "B")
    a_ids = {e.event_id for e in av.events}
    b_ids = {e.event_id for e in bv.events}
    # B never witnesses A's private observation or A's private verification
    assert hist[0].event_id in a_ids and hist[0].event_id not in b_ids
    assert hist[3].event_id in a_ids and hist[3].event_id not in b_ids
    # A never witnesses B's private observation
    assert hist[2].event_id in b_ids and hist[2].event_id not in a_ids


def _state_from(events):
    st = new_state(("A", "B"), 3)
    st.declare(Variable("loc", ("RED", "BLUE")), "BLUE")
    apply_history(st, events)
    return st


def test_unwitnessed_events_do_not_change_agent_rooted_beliefs():
    hist = _history()
    full = _state_from(hist)
    # remove B-private events; A-rooted beliefs must be unchanged
    without_b_private = [e for e in hist if "A" in e.audience]
    reduced = _state_from(without_b_private)
    for path in enumerate_paths(("A", "B"), 3):
        if path and path[0] == "A":
            assert full.believed_value(path, "loc") == reduced.believed_value(path, "loc"), path


def test_b_private_observation_does_not_leak_to_a():
    from epistemic_hysteresis.formal.language import UNKNOWN

    full = _state_from(_history())
    # B privately observed BLUE, but nothing informs A about B's belief, so A's
    # belief about B must remain agnostic (the secret observation does not leak).
    assert full.believed_value(("A", "B"), "loc") is UNKNOWN
    # meanwhile B really does believe BLUE (its own observation out-ranks hearsay)
    assert full.believed_value(("B",), "loc") == "BLUE"
