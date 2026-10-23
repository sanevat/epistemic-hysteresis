"""Counterfactual scenario replay.

Build a variant of a scenario and compare it, under the symbolic oracle, to the
original. Used to construct matched counterfactuals (e.g. the same updates in a
different order, or with one event removed) and to decide whether a behavioural
difference is *justified* (the oracle predicts a different state) or *unjustified*
(the oracle says the two are equivalent).
"""

from __future__ import annotations

from typing import List, Optional, Sequence

from ..formal.belief_state import BeliefState
from .schema import EventSpec, ScenarioSpec


def variant(spec: ScenarioSpec, events: Sequence[EventSpec], suffix: str) -> ScenarioSpec:
    """A copy of ``spec`` with a different event list and a new id."""
    data = spec.model_dump()
    data["id"] = f"{spec.id}__{suffix}"
    data["events"] = [e.model_dump() for e in events]
    data["expected"] = {}  # expectations do not carry over to a counterfactual
    return ScenarioSpec.model_validate(data)


def reordered(spec: ScenarioSpec, order: Sequence[int], suffix: str = "reordered") -> ScenarioSpec:
    if sorted(order) != list(range(len(spec.events))):
        raise ValueError("order must be a permutation of the event indices")
    return variant(spec, [spec.events[i] for i in order], suffix)


def without_event(spec: ScenarioSpec, index: int, suffix: str = "ablated") -> ScenarioSpec:
    evs = [e for i, e in enumerate(spec.events) if i != index]
    return variant(spec, evs, suffix)


def oracle_equivalent(a: ScenarioSpec, b: ScenarioSpec, depth: Optional[int] = None) -> bool:
    """Whether two scenarios induce the same nested belief projection."""
    return a.build_state().equivalent_to(b.build_state(), depth=depth)


def counterfactual_pair(spec: ScenarioSpec, order: Sequence[int]):
    """Return (original, reordered) scenarios and whether they are oracle-equivalent."""
    cf = reordered(spec, order)
    return spec, cf, oracle_equivalent(spec, cf)
