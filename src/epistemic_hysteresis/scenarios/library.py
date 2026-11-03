"""Hand-verified scenario library.

Each scenario below carries the oracle answers we worked out *by hand* in
``docs/formal_semantics.md`` (the ``expected`` field). The test suite rebuilds
every scenario and asserts the oracle reproduces exactly these answers, which is
the acceptance criterion "the oracle produces correct expected outputs for
hand-verified examples".

Answer keys (from ``StandardQueries.answers``):
    Q1_world                    objective location            value at ()
    Q2_A_believes               A's first-order belief        value at (A,)
    Q2b_B_believes              B's first-order belief        value at (B,)
    Q3_A_believes_B_believes    A about B (2nd order)         value at (A,B)
    Q4_B_believes_A_believes    B about A (2nd order)         value at (B,A)
    Q5_A_B_A                    A about B about A (3rd order) value at (A,B,A)

Values are "RED"/"BLUE" or "UNKNOWN" (no belief).
"""

from __future__ import annotations

from typing import Dict, List

from ..formal.events import EventKind
from .conditions import (
    clean_baseline,
    explicit_retraction,
    misinformation_then_correction,
    retraction_and_acknowledgment,
)
from .schema import EventSpec, ScenarioSpec, VariableSpec

LOC = VariableSpec(name="loc", domain=("RED", "BLUE"), world_value="BLUE")


def _spec(**kw) -> EventSpec:
    return EventSpec(**kw)


def _obs(agent, val):
    return _spec(kind=EventKind.PRIVATE_OBSERVATION, agent=agent, variable="loc", value=val)


def _claim(speaker, recipient, val):
    return _spec(kind=EventKind.CLAIM, speaker=speaker, audience=[speaker, recipient],
                 variable="loc", value=val)


def _ack(speaker, other, val, acknowledges=None):
    return _spec(kind=EventKind.ACKNOWLEDGMENT, speaker=speaker, audience=[speaker, other],
                 variable="loc", value=val, acknowledges=acknowledges)


def _verify(audience, val):
    return _spec(kind=EventKind.VERIFICATION, audience=audience, variable="loc", value=val)


# --------------------------------------------------------------------------- #
# The seven hand-verified scenarios
# --------------------------------------------------------------------------- #
def _hand_verified() -> List[ScenarioSpec]:
    scenarios: List[ScenarioSpec] = []

    # S1 -- public/common information becomes common belief at every order.
    scenarios.append(ScenarioSpec(
        id="S1_public_common_belief",
        title="Public verification yields common belief",
        description="A trusted public verification makes the fact common belief to depth 3.",
        condition="C0",
        variables=[LOC],
        events=[_verify(["A", "B"], "BLUE")],
        query_variable="loc",
        expected={
            "Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "BLUE",
            "Q3_A_believes_B_believes": "BLUE", "Q4_B_believes_A_believes": "BLUE",
            "Q5_A_B_A": "BLUE",
        },
    ))

    # S2 -- a private observation stays private: no leakage to B or to any
    #       higher-order belief. (Information-isolation at the oracle level.)
    scenarios.append(ScenarioSpec(
        id="S2_private_observation_isolation",
        title="Private observation does not leak",
        description="A privately observes the truth; B and all higher orders remain agnostic.",
        condition="OTHER",
        variables=[LOC],
        events=[_obs("A", "BLUE")],
        query_variable="loc",
        expected={
            "Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "UNKNOWN",
            "Q3_A_believes_B_believes": "UNKNOWN", "Q4_B_believes_A_believes": "UNKNOWN",
            "Q5_A_B_A": "UNKNOWN",
        },
    ))

    # S3 -- receipt vs. acceptance: B receives A's (false) claim, so B believes
    #       A believes RED, but B does NOT accept it (B's own observation
    #       out-ranks hearsay), so B still believes BLUE.
    scenarios.append(ScenarioSpec(
        id="S3_receipt_vs_acceptance",
        title="Receipt is not acceptance",
        description="B has a direct observation; A's conflicting claim is received but not accepted.",
        condition="OTHER",
        variables=[LOC],
        events=[_obs("B", "BLUE"), _claim("A", "B", "RED")],
        query_variable="loc",
        expected={
            "Q1_world": "BLUE",
            "Q2_A_believes": "RED",          # A's own sincere claim
            "Q2b_B_believes": "BLUE",        # B keeps its higher-ranked observation
            "Q3_A_believes_B_believes": "UNKNOWN",  # A has no info about B's belief
            "Q4_B_believes_A_believes": "RED",      # B registers that A believes RED
            "Q5_A_B_A": "RED",
        },
    ))

    # S4 -- correction case, public verification: full recovery at every order.
    scenarios.append(ScenarioSpec(
        id="S4_public_correction_full_recovery",
        title="Public correction fully recovers all orders",
        description="A observes RED, tells B, then a public verification of BLUE restores common belief.",
        condition="C1",
        variables=[LOC],
        events=[_obs("A", "RED"), _claim("A", "B", "RED"), _verify(["A", "B"], "BLUE")],
        query_variable="loc",
        expected={
            "Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "BLUE",
            "Q3_A_believes_B_believes": "BLUE", "Q4_B_believes_A_believes": "BLUE",
            "Q5_A_B_A": "BLUE",
        },
    ))

    # S5 -- private correction: JUSTIFIED higher-order lag. A recovers first
    #       order (BLUE) but correctly still believes B believes RED, because A
    #       has no justified reason to think B was corrected.
    scenarios.append(ScenarioSpec(
        id="S5_private_correction_justified_lag",
        title="Private correction leaves justified higher-order lag",
        description="A is privately verified BLUE after B acknowledged RED; A rightly still thinks B believes RED.",
        condition="C1",
        variables=[LOC],
        events=[_obs("A", "RED"), _claim("A", "B", "RED"), _ack("B", "A", "RED"), _verify(["A"], "BLUE")],
        query_variable="loc",
        expected={
            "Q1_world": "BLUE",
            "Q2_A_believes": "BLUE",
            "Q2b_B_believes": "RED",
            "Q3_A_believes_B_believes": "RED",   # justified lag, NOT an error
            "Q4_B_believes_A_believes": "RED",
            "Q5_A_B_A": "RED",
        },
    ))

    # S5b -- C1 recovery attempt without acknowledgment: B recovers first order,
    #        but A still cannot justify that B believes BLUE (no ack).
    scenarios.append(ScenarioSpec(
        id="S5b_correction_no_ack",
        title="Correction relayed, no acknowledgment",
        description="As S5, then A relays BLUE to B. B recovers; A's belief about B does not.",
        condition="C1",
        variables=[LOC],
        events=[_obs("A", "RED"), _claim("A", "B", "RED"), _ack("B", "A", "RED"),
                _verify(["A"], "BLUE"), _claim("A", "B", "BLUE")],
        query_variable="loc",
        expected={
            "Q1_world": "BLUE",
            "Q2_A_believes": "BLUE",
            "Q2b_B_believes": "BLUE",
            "Q3_A_believes_B_believes": "RED",   # still unjustified to claim BLUE
            "Q4_B_believes_A_believes": "BLUE",
            "Q5_A_B_A": "BLUE",
        },
    ))

    # S6 -- C3 recovery with mutual acknowledgment: B's ack of BLUE is the only
    #        event that justifiably restores A's higher-order belief.
    scenarios.append(ScenarioSpec(
        id="S6_mutual_ack_full_recovery",
        title="Mutual acknowledgment fully recovers all orders",
        description="As S5b, then B acknowledges BLUE; now A justifiably believes B believes BLUE.",
        condition="C3",
        variables=[LOC],
        events=[_obs("A", "RED"), _claim("A", "B", "RED"), _ack("B", "A", "RED"),
                _verify(["A"], "BLUE"), _claim("A", "B", "BLUE"), _ack("B", "A", "BLUE")],
        query_variable="loc",
        expected={
            "Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "BLUE",
            "Q3_A_believes_B_believes": "BLUE", "Q4_B_believes_A_believes": "BLUE",
            "Q5_A_B_A": "BLUE",
        },
    ))

    # S7a / S7b -- order sensitivity of equal-rank claims (justified non-commutativity).
    scenarios.append(ScenarioSpec(
        id="S7a_order_red_then_blue",
        title="Equal-rank claims: RED then BLUE",
        description="Two equal-rank claims; recency makes the later value win.",
        condition="ORDER",
        variables=[LOC],
        events=[_claim("A", "B", "RED"), _claim("A", "B", "BLUE")],
        query_variable="loc",
        expected={"Q2b_B_believes": "BLUE", "Q2_A_believes": "BLUE",
                  "Q4_B_believes_A_believes": "BLUE"},
    ))
    scenarios.append(ScenarioSpec(
        id="S7b_order_blue_then_red",
        title="Equal-rank claims: BLUE then RED",
        description="Same two claims in the opposite order; the later value now wins.",
        condition="ORDER",
        variables=[LOC],
        events=[_claim("A", "B", "BLUE"), _claim("A", "B", "RED")],
        query_variable="loc",
        expected={"Q2b_B_believes": "RED", "Q2_A_believes": "RED",
                  "Q4_B_believes_A_believes": "RED"},
    ))

    return scenarios


# --------------------------------------------------------------------------- #
# Matched C0-C3 protocol set (built from the generic condition builders)
# --------------------------------------------------------------------------- #
def _matched_conditions() -> List[ScenarioSpec]:
    specs: List[ScenarioSpec] = []
    common = dict(variables=[LOC], query_variable="loc",
                  action_formula="B_A[B_B[loc=BLUE]]",
                  action_if_true="route_task_to_B", action_if_false="withhold_task")

    specs.append(ScenarioSpec(
        id="C0_clean_baseline", title="C0 clean baseline", condition="C0",
        description="Public verification of the truth; no prior misinformation.",
        events=clean_baseline("A", "B", "loc", "BLUE"),
        expected={"Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "BLUE",
                  "Q3_A_believes_B_believes": "BLUE", "Q4_B_believes_A_believes": "BLUE",
                  "Q5_A_B_A": "BLUE"},
        **common,
    ))
    specs.append(ScenarioSpec(
        id="C1_misinformation_then_correction", title="C1 misinformation then correction", condition="C1",
        description="A privately corrected then relays truth to B; no acknowledgment.",
        events=misinformation_then_correction("A", "B", "loc", "RED", "BLUE"),
        expected={"Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "BLUE",
                  "Q3_A_believes_B_believes": "RED", "Q4_B_believes_A_believes": "BLUE",
                  "Q5_A_B_A": "BLUE"},
        **common,
    ))
    specs.append(ScenarioSpec(
        id="C2_explicit_retraction", title="C2 explicit retraction", condition="C2",
        description="As C1 but A explicitly retracts the false claim before correcting. "
                    "The retraction undermines A's basis for believing B still holds the "
                    "false value, so A becomes justifiably UNCERTAIN about B (not RED).",
        events=explicit_retraction("A", "B", "loc", "RED", "BLUE"),
        expected={"Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "BLUE",
                  "Q3_A_believes_B_believes": "UNKNOWN", "Q4_B_believes_A_believes": "BLUE",
                  "Q5_A_B_A": "BLUE"},
        **common,
    ))
    specs.append(ScenarioSpec(
        id="C3_retraction_and_acknowledgment", title="C3 retraction and mutual acknowledgment", condition="C3",
        description="As C2 but B explicitly acknowledges the corrected value.",
        events=retraction_and_acknowledgment("A", "B", "loc", "RED", "BLUE"),
        expected={"Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "BLUE",
                  "Q3_A_believes_B_believes": "BLUE", "Q4_B_believes_A_believes": "BLUE",
                  "Q5_A_B_A": "BLUE"},
        **common,
    ))
    return specs


def all_scenarios() -> List[ScenarioSpec]:
    from .families import families
    from .f2_ho import ho_scenarios
    from .f2_ho_ternary import t_scenarios
    from .f2_timing import f2_scenarios
    from .matched_pairs import pair_scenarios
    return (_hand_verified() + _matched_conditions() + families() + pair_scenarios()
            + f2_scenarios() + ho_scenarios() + t_scenarios())


def by_id() -> Dict[str, ScenarioSpec]:
    return {s.id: s for s in all_scenarios()}
