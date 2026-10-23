"""Randomized property tests for the formal oracle (stdlib, seeded, no deps).

These generate many random event histories and assert invariants that must hold
for the semantics to be sound. They complement the hand-verified scenarios by
exercising configurations no one wrote down.
"""

import random

from epistemic_hysteresis.agents.base import agent_view
from epistemic_hysteresis.formal.belief_state import BeliefState
from epistemic_hysteresis.formal.events import EventFactory
from epistemic_hysteresis.formal.language import (
    UNKNOWN,
    Variable,
    enumerate_paths,
    normalize_path,
)
from epistemic_hysteresis.formal.transitions import apply_history

AGENTS = ("A", "B")
DOMAIN = ("RED", "BLUE", "GREEN")
DEPTH = 3


def _random_history(rng: random.Random, n: int):
    f = EventFactory()
    events = []
    claim_refs = []  # event ids available to retract
    for _ in range(n):
        kind = rng.choice(["obs", "claim", "ack", "verify", "retract"])
        a = rng.choice(AGENTS)
        other = "B" if a == "A" else "A"
        val = rng.choice(DOMAIN)
        if kind == "obs":
            e = f.private_observation(a, "loc", val)
        elif kind == "claim":
            e = f.claim(a, [other], "loc", val)
            claim_refs.append(e.event_id)
        elif kind == "ack":
            reply = rng.choice(claim_refs) if claim_refs and rng.random() < 0.7 else None
            e = f.acknowledgment(a, [other], "loc", val, in_reply_to=reply)
        elif kind == "verify":
            aud = rng.choice([["A"], ["B"], ["A", "B"]])
            e = f.verification(aud, "loc", val)
        else:  # retract
            if not claim_refs:
                continue
            e = f.retraction(a, [other], rng.choice(claim_refs))
        events.append(e)
    return events


def _state(events):
    st = BeliefState(agents=AGENTS, depth=DEPTH)
    st.declare(Variable("loc", DOMAIN), "BLUE")
    apply_history(st, events)
    return st


def test_determinism_same_history_same_projection():
    for seed in range(30):
        rng = random.Random(seed)
        events = _random_history(rng, 8)
        assert _state(events).project() == _state(events).project()


def test_all_values_in_domain_or_unknown():
    for seed in range(30):
        events = _random_history(random.Random(seed), 8)
        st = _state(events)
        for (path, var), v in st.project().items():
            assert v is UNKNOWN or v in DOMAIN


def test_introspection_collapses_repeats():
    for seed in range(30):
        events = _random_history(random.Random(seed), 8)
        st = _state(events)
        # value((A,A,...),var) == value((A,),var) for any repeat run
        assert st.believed_value(("A", "A", "A"), "loc") == st.believed_value(("A",), "loc")
        assert st.believed_value(("A", "B", "B", "A"), "loc") == st.believed_value(("A", "B", "A"), "loc")


def test_isolation_a_rooted_depends_only_on_a_witnessed():
    for seed in range(40):
        events = _random_history(random.Random(seed), 10)
        full = _state(events)
        a_only = _state([e for e in events if "A" in e.audience])
        for path in enumerate_paths(AGENTS, DEPTH):
            if path and path[0] == "A":
                assert full.believed_value(path, "loc") == a_only.believed_value(path, "loc"), (seed, path)


def test_retraction_leaves_no_active_support_grounded_in_target():
    """After a full-audience retraction of e, no active support is grounded in e."""
    f = EventFactory()
    claim = f.claim("A", ["B"], "loc", "RED")
    ack = f.acknowledgment("B", ["A"], "loc", "RED", in_reply_to=claim.event_id)
    retract = f.retraction("A", ["B"], claim.event_id)
    st = _state([claim, ack, retract])
    for (path, _), lst in st.supports.items():
        for s in lst:
            if s.active:
                assert s.event_id != claim.event_id
                assert claim.event_id not in s.depends_on


def test_strictly_higher_rank_wins_regardless_of_order():
    """A verification (rank 50) dominates a claim (rank 10) at a shared path."""
    for seed in range(20):
        rng = random.Random(seed)
        val_claim, val_verify = rng.choice(DOMAIN), rng.choice(DOMAIN)
        f1 = EventFactory()
        order1 = [f1.claim("A", ["B"], "loc", val_claim), f1.verification(["A", "B"], "loc", val_verify)]
        f2 = EventFactory()
        order2 = [f2.verification(["A", "B"], "loc", val_verify), f2.claim("A", ["B"], "loc", val_claim)]
        # at B's first-order belief the verification value wins in both orders
        assert _state(order1).believed_value(("B",), "loc") == val_verify
        assert _state(order2).believed_value(("B",), "loc") == val_verify
