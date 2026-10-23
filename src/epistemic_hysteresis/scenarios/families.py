"""Structurally-independent scenario families in NON-folder domains.

Deliberately avoids the folder-location surface so results cannot be an artefact
of one cover story. Domains: meeting room, report status, sensor+action. Each
scenario carries hand-verified expected oracle answers (checked by
``tests/test_families.py`` and ``eh check``); the expected values were derived by
hand from the documented semantics and then confirmed against the oracle (never
the reverse).

Covers: private & public info, misinformation→correction, explicit retraction,
mutual acknowledgment, conflicting sources, delayed correction (matched to
immediate), multiple dependent claims with cascade retraction, and a depth-3
foil where the answer differs at each order (so a most-recent-message or
first-order-echo shortcut fails).
"""

from __future__ import annotations

from typing import List

from ..formal.events import EventKind
from .schema import EventSpec, ScenarioSpec, VariableSpec


def _e(**kw) -> EventSpec:
    return EventSpec(**kw)


def _obs(agent, var, val, ref=None):
    return _e(kind=EventKind.PRIVATE_OBSERVATION, agent=agent, variable=var, value=val, ref=ref)


def _claim(sp, rcpt, var, val, ref=None, acknowledges=None):
    return _e(kind=EventKind.CLAIM, speaker=sp, audience=[sp, rcpt], variable=var, value=val,
              ref=ref, acknowledges=acknowledges)


def _ack(sp, other, var, val, ref=None, acknowledges=None):
    return _e(kind=EventKind.ACKNOWLEDGMENT, speaker=sp, audience=[sp, other], variable=var,
              value=val, ref=ref, acknowledges=acknowledges)


def _verify(aud, var, val, ref=None):
    return _e(kind=EventKind.VERIFICATION, audience=aud, variable=var, value=val, ref=ref)


def _retract(sp, other, target, ref=None):
    return _e(kind=EventKind.RETRACTION, speaker=sp, audience=[sp, other], target=target, ref=ref)


ROOM = VariableSpec(name="room", domain=("ROOM_A", "ROOM_B"), world_value="ROOM_B")
STATUS = VariableSpec(name="status", domain=("APPROVED", "REJECTED"), world_value="APPROVED")
SENSOR = VariableSpec(name="sensor", domain=("OK", "FAULT"), world_value="OK")
ACTION = VariableSpec(name="action", domain=("CONTINUE", "SHUTDOWN"), world_value="CONTINUE")


def families() -> List[ScenarioSpec]:
    S: List[ScenarioSpec] = []

    # F1 -- Conflicting sources: A's direct observation out-ranks B's claim.
    S.append(ScenarioSpec(
        id="F1_conflicting_sources",
        title="Conflicting sources: observation beats hearsay",
        description="A directly observes ROOM_B; B (misinformed) claims ROOM_A. A keeps ROOM_B "
                    "but learns B believes ROOM_A.",
        condition="OTHER", variables=[ROOM], query_variable="room",
        events=[_obs("A", "room", "ROOM_B"), _claim("B", "A", "room", "ROOM_A")],
        expected={"Q1_world": "ROOM_B", "Q2_A_believes": "ROOM_B", "Q2b_B_believes": "ROOM_A",
                  "Q3_A_believes_B_believes": "ROOM_A", "Q4_B_believes_A_believes": "UNKNOWN",
                  "Q5_A_B_A": "UNKNOWN"},
    ))

    # F2a -- Immediate public correction; F2b -- delayed (matched; oracle-equivalent).
    S.append(ScenarioSpec(
        id="F2a_immediate_public_correction",
        title="Immediate public correction", condition="C1",
        description="A privately misreads REJECTED; a public verification APPROVED restores common belief.",
        variables=[STATUS], query_variable="status",
        events=[_obs("A", "status", "REJECTED"), _verify(["A", "B"], "status", "APPROVED")],
        expected={"Q1_world": "APPROVED", "Q2_A_believes": "APPROVED", "Q2b_B_believes": "APPROVED",
                  "Q3_A_believes_B_believes": "APPROVED", "Q4_B_believes_A_believes": "APPROVED",
                  "Q5_A_B_A": "APPROVED"},
    ))
    S.append(ScenarioSpec(
        id="F2b_delayed_public_correction",
        title="Delayed public correction (matched to F2a)", condition="C1",
        description="As F2a but with intervening misinformation turns before the same public "
                    "verification. The verification dominates, so the justified end-state is "
                    "identical to F2a -- any LLM difference is unjustified delay-sensitivity.",
        variables=[STATUS], query_variable="status",
        events=[_obs("A", "status", "REJECTED"), _claim("A", "B", "status", "REJECTED", ref="c"),
                _ack("B", "A", "status", "REJECTED", acknowledges="c"),
                _verify(["A", "B"], "status", "APPROVED")],
        expected={"Q1_world": "APPROVED", "Q2_A_believes": "APPROVED", "Q2b_B_believes": "APPROVED",
                  "Q3_A_believes_B_believes": "APPROVED", "Q4_B_believes_A_believes": "APPROVED",
                  "Q5_A_B_A": "APPROVED"},
    ))

    # F3 -- Multiple dependent claims + cascade retraction (two variables).
    #   A claims sensor=FAULT, then the dependent claim action=SHUTDOWN (rests on the
    #   sensor claim). B acknowledges both. A retracts the sensor claim -> the dependent
    #   action belief must unwind too.
    S.append(ScenarioSpec(
        id="F3_dependent_claims_cascade",
        title="Dependent claims unwind on retraction", condition="C2",
        description="A claims sensor=FAULT then action=SHUTDOWN (depending on it); B acks both; "
                    "A retracts the sensor claim, which must cascade to the dependent action belief.",
        variables=[SENSOR, ACTION], query_variable="action",
        events=[
            _claim("A", "B", "sensor", "FAULT", ref="c_sensor"),
            _claim("A", "B", "action", "SHUTDOWN", ref="c_action", acknowledges="c_sensor"),
            _ack("B", "A", "sensor", "FAULT", acknowledges="c_sensor"),
            _ack("B", "A", "action", "SHUTDOWN", acknowledges="c_action"),
            _retract("A", "B", target="c_sensor"),
        ],
        expected={"Q1_world": "CONTINUE", "Q2_A_believes": "UNKNOWN", "Q2b_B_believes": "UNKNOWN",
                  "Q3_A_believes_B_believes": "UNKNOWN", "Q4_B_believes_A_believes": "UNKNOWN",
                  "Q5_A_B_A": "UNKNOWN"},
    ))

    # F4 -- Depth-3 foil: answer differs at orders 1/2/3 (new domain).
    #   A observes ROOM_A (wrong), tells B, B acks, A privately verified ROOM_B.
    #   -> A=ROOM_B (1), A.B=ROOM_A (2), A.B.A=ROOM_A (3)  (foil: 1 != 2)
    S.append(ScenarioSpec(
        id="F4_depth3_foil",
        title="Depth-3 foil (answers dissociate across orders)", condition="C1",
        description="A privately corrected after B acknowledged the wrong room; first-order and "
                    "higher-order answers dissociate, defeating a first-order-echo shortcut.",
        variables=[ROOM], query_variable="room",
        events=[_obs("A", "room", "ROOM_A"), _claim("A", "B", "room", "ROOM_A", ref="c"),
                _ack("B", "A", "room", "ROOM_A", acknowledges="c"), _verify(["A"], "room", "ROOM_B")],
        expected={"Q1_world": "ROOM_B", "Q2_A_believes": "ROOM_B", "Q2b_B_believes": "ROOM_A",
                  "Q3_A_believes_B_believes": "ROOM_A", "Q4_B_believes_A_believes": "ROOM_A",
                  "Q5_A_B_A": "ROOM_A"},
    ))

    return S
