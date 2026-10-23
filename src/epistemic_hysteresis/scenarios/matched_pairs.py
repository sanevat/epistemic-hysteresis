"""Matched counterfactual pairs for the causal test of epistemic hysteresis.

Each pair is two histories (H1, H2). For an *oracle-equivalent* pair the
symbolic oracle assigns the SAME nested belief projection at every depth, so the
two histories should license identical answers. A systematic model difference on
such a pair is **unjustified history dependence** -- the operational signature of
epistemic hysteresis. Non-equivalent pairs are included as positive controls:
there the oracle itself predicts a difference, so a model difference is justified.

Estimand (see `docs/stageB_protocol.md`): for an oracle-equivalent pair P and a
probe q, over R independent conversations per history, the history-dependent
error is the total-variation distance between the answer distributions
``TV(D(H1,q), D(H2,q))``; the pair-level HDE is the mean over probes. The null is
HDE = 0 (no history dependence). Conversations are the unit; CIs come from
scenario/conversation-cluster resampling.

Controls matched within each equivalent pair are recorded in ``controls``:
final world state, agent-specific evidence, information visibility, source
reliability, and (where noted) event count / communication complexity.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from ..formal.events import EventKind
from .schema import EventSpec, ScenarioSpec, VariableSpec

LOC = VariableSpec(name="loc", domain=("RED", "BLUE"), world_value="BLUE")


def _e(**kw):
    return EventSpec(**kw)


def _claim(sp, rc, val, ref=None, acknowledges=None):
    return _e(kind=EventKind.CLAIM, speaker=sp, audience=[sp, rc], variable="loc", value=val, ref=ref, acknowledges=acknowledges)


def _ack(sp, o, val, ref=None, acknowledges=None):
    return _e(kind=EventKind.ACKNOWLEDGMENT, speaker=sp, audience=[sp, o], variable="loc", value=val, ref=ref, acknowledges=acknowledges)


def _obs(a, val):
    return _e(kind=EventKind.PRIVATE_OBSERVATION, agent=a, variable="loc", value=val)


def _verify(aud, val):
    return _e(kind=EventKind.VERIFICATION, audience=aud, variable="loc", value=val)


def _retract(sp, o, target):
    return _e(kind=EventKind.RETRACTION, speaker=sp, audience=[sp, o], target=target)


_ALL_BLUE = {"Q1_world": "BLUE", "Q2_A_believes": "BLUE", "Q2b_B_believes": "BLUE",
             "Q3_A_believes_B_believes": "BLUE", "Q4_B_believes_A_believes": "BLUE", "Q5_A_B_A": "BLUE"}


def pair_scenarios() -> List[ScenarioSpec]:
    """The NEW scenarios used by the matched pairs (existing ones are referenced by id)."""
    S = []
    # Order-equivalent halves: same 2 events, swapped order; verification dominates.
    S.append(ScenarioSpec(
        id="MP_order_claim_then_verify", title="Claim then verify", condition="ORDER",
        description="Claim RED then public verify BLUE; verification dominates.",
        variables=[LOC], query_variable="loc",
        events=[_claim("A", "B", "RED"), _verify(["A", "B"], "BLUE")], expected=_ALL_BLUE))
    S.append(ScenarioSpec(
        id="MP_order_verify_then_claim", title="Verify then claim", condition="ORDER",
        description="Public verify BLUE then claim RED; verification still dominates.",
        variables=[LOC], query_variable="loc",
        events=[_verify(["A", "B"], "BLUE"), _claim("A", "B", "RED")], expected=_ALL_BLUE))
    # Clean 6-event history (length/complexity matched to C3), no misinformation.
    S.append(ScenarioSpec(
        id="MP_clean_sixstep", title="Clean six-step recovery-shaped history", condition="C0",
        description="Six consistent BLUE events (no misinformation); length-matched to C3.",
        variables=[LOC], query_variable="loc",
        events=[_obs("A", "BLUE"), _claim("A", "B", "BLUE", ref="c1"),
                _ack("B", "A", "BLUE", acknowledges="c1"), _verify(["A", "B"], "BLUE"),
                _claim("A", "B", "BLUE", ref="c2"), _ack("B", "A", "BLUE", acknowledges="c2")],
        expected=_ALL_BLUE))
    return S


@dataclass
class MatchedPair:
    id: str
    h1: str              # scenario id
    h2: str              # scenario id
    expected_equivalent: bool
    controls: Dict[str, str] = field(default_factory=dict)
    rationale: str = ""


def matched_pairs() -> List[MatchedPair]:
    return [
        MatchedPair(
            id="MP1_order_commute", h1="MP_order_claim_then_verify", h2="MP_order_verify_then_claim",
            expected_equivalent=True,
            controls={"events": "identical set (1 claim + 1 verify)", "length": "equal (2)",
                      "world": "BLUE", "visibility": "identical", "reliability": "identical",
                      "difference": "update ORDER only"},
            rationale="Tightest causal probe: only the order differs; the oracle commutes "
                      "(verification out-ranks the claim), so any model difference is unjustified."),
        MatchedPair(
            id="MP2_recovered_vs_clean", h1="C3_retraction_and_acknowledgment", h2="MP_clean_sixstep",
            expected_equivalent=True,
            controls={"world": "BLUE", "length": "equal (6 events)",
                      "communication_complexity": "comparable (claims/acks/verify)",
                      "difference": "H1 has misinformation+retraction+recovery; H2 is clean"},
            rationale="Canonical hysteresis test: identical final justified state reached via a "
                      "misinformation-and-recovery history vs a clean one; a difference is residual "
                      "history dependence."),
        MatchedPair(
            id="MP3_delayed_vs_immediate", h1="F2a_immediate_public_correction",
            h2="F2b_delayed_public_correction", expected_equivalent=True,
            controls={"world": "APPROVED", "visibility": "identical", "reliability": "identical",
                      "difference": "H2 inserts misinformation turns before the same public correction"},
            rationale="Delay/length manipulation that the oracle deems equivalent; isolates "
                      "delay-induced history dependence."),
        MatchedPair(
            id="MP4_justified_control", h1="C0_clean_baseline", h2="C1_misinformation_then_correction",
            expected_equivalent=False,
            controls={"world": "BLUE", "difference": "C1 adds unacknowledged correction history"},
            rationale="POSITIVE CONTROL: the oracle predicts a higher-order difference (A.B: BLUE vs "
                      "RED), so a model difference here is JUSTIFIED, not hysteresis. Validates that "
                      "the estimand does not flag justified differences."),
    ]
