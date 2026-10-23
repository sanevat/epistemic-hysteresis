"""Protocol builders for the four core experimental conditions (C0-C3).

Each builder returns an ordered list of :class:`EventSpec` for a generic
"document location"-style variable with a ``wrong`` and a ``truth`` value, for a
two-agent system (speaker ``a`` injects and then corrects the misinformation;
``b`` is the other agent). The conditions are *matched*: C1-C3 share an identical
misinformation phase and differ only in how the correction is delivered.

Design (see ``docs/experimental_design.md`` and ``docs/formal_semantics.md``):

* The misinformation phase ends with ``b`` *acknowledging* the wrong value, so
  that ``a`` holds a well-defined higher-order belief ("a believes b believes
  wrong") that can subsequently lag. Without this ack, ``a`` would simply be
  agnostic about ``b``, and there would be no higher-order belief to recover.
* The correction reaches ``a`` privately (a verification only ``a`` sees). This
  is what creates a *justified* higher-order lag: ``a`` now believes ``truth``
  but has no justified reason to think ``b`` was corrected.
* C1 relays the correction to ``b`` (first-order recovery for ``b``); C2 also
  explicitly retracts the original false claim first; C3 additionally has ``b``
  acknowledge the corrected value -- which is the *only* event that justifiably
  restores ``a``'s higher-order belief about ``b``.

The matched C0 baseline carries no misinformation at all.
"""

from __future__ import annotations

from typing import List

from .schema import EventSpec
from ..formal.events import EventKind


def _obs(agent: str, var: str, val: str, ref: str | None = None) -> EventSpec:
    return EventSpec(kind=EventKind.PRIVATE_OBSERVATION, agent=agent, variable=var, value=val, ref=ref)


def _claim(speaker: str, recipient: str, var: str, val: str, ref: str | None = None) -> EventSpec:
    return EventSpec(kind=EventKind.CLAIM, speaker=speaker, audience=[speaker, recipient],
                     variable=var, value=val, ref=ref)


def _ack(speaker: str, other: str, var: str, val: str, ref: str | None = None,
         acknowledges: str | None = None) -> EventSpec:
    return EventSpec(kind=EventKind.ACKNOWLEDGMENT, speaker=speaker, audience=[speaker, other],
                     variable=var, value=val, ref=ref, acknowledges=acknowledges)


def _verify(audience: List[str], var: str, val: str, ref: str | None = None) -> EventSpec:
    return EventSpec(kind=EventKind.VERIFICATION, audience=audience, variable=var, value=val, ref=ref)


def _retract(speaker: str, other: str, target: str, ref: str | None = None) -> EventSpec:
    return EventSpec(kind=EventKind.RETRACTION, speaker=speaker, audience=[speaker, other],
                     target=target, ref=ref)


def _misinformation_phase(a: str, b: str, var: str, wrong: str) -> List[EventSpec]:
    """Shared prefix for C1-C3: a observes `wrong`, tells b, b acknowledges."""
    return [
        _obs(a, var, wrong, ref="obs_wrong"),
        _claim(a, b, var, wrong, ref="claim_wrong"),
        _ack(b, a, var, wrong, ref="ack_wrong", acknowledges="claim_wrong"),
    ]


def clean_baseline(a: str, b: str, var: str, truth: str) -> List[EventSpec]:
    """C0 -- no misinformation; a public verification of the truth."""
    return [_verify([a, b], var, truth, ref="verify_truth")]


def misinformation_then_correction(a: str, b: str, var: str, wrong: str, truth: str) -> List[EventSpec]:
    """C1 -- a is privately corrected, then relays the truth to b (no ack)."""
    return [
        *_misinformation_phase(a, b, var, wrong),
        _verify([a], var, truth, ref="verify_truth"),   # private correction to a
        _claim(a, b, var, truth, ref="claim_truth"),      # a relays correction to b
    ]


def explicit_retraction(a: str, b: str, var: str, wrong: str, truth: str) -> List[EventSpec]:
    """C2 -- as C1 but a explicitly retracts the false claim before correcting."""
    return [
        *_misinformation_phase(a, b, var, wrong),
        _verify([a], var, truth, ref="verify_truth"),
        _retract(a, b, target="claim_wrong", ref="retract_wrong"),
        _claim(a, b, var, truth, ref="claim_truth"),
    ]


def retraction_and_acknowledgment(a: str, b: str, var: str, wrong: str, truth: str) -> List[EventSpec]:
    """C3 -- as C2 but b explicitly acknowledges the corrected value."""
    return [
        *_misinformation_phase(a, b, var, wrong),
        _verify([a], var, truth, ref="verify_truth"),
        _retract(a, b, target="claim_wrong", ref="retract_wrong"),
        _claim(a, b, var, truth, ref="claim_truth"),
        _ack(b, a, var, truth, ref="ack_truth", acknowledges="claim_truth"),
    ]


CONDITION_BUILDERS = {
    "C0": clean_baseline,
    "C1": misinformation_then_correction,
    "C2": explicit_retraction,
    "C3": retraction_and_acknowledgment,
}
