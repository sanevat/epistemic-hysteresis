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


def relabel(spec: ScenarioSpec, var_map: dict, value_map: dict, suffix: str = "relabel") -> ScenarioSpec:
    """Return a structurally-identical scenario in a different surface domain.

    ``var_map`` renames variables, ``value_map`` renames values. The formal
    structure (event kinds, audiences, dependencies, ordering) is preserved, so
    the oracle projection is isomorphic under the mapping -- a semantics-preserving
    linguistic/domain paraphrase, useful to show results are not a cover-story
    artefact.
    """
    data = spec.model_dump()
    data["id"] = f"{spec.id}__{suffix}"
    data["expected"] = {}
    for v in data["variables"]:
        v["name"] = var_map.get(v["name"], v["name"])
        v["domain"] = tuple(value_map.get(x, x) for x in v["domain"])
        v["world_value"] = value_map.get(v["world_value"], v["world_value"])
    data["query_variable"] = var_map.get(spec.query_variable, spec.query_variable)
    for e in data["events"]:
        if e.get("variable"):
            e["variable"] = var_map.get(e["variable"], e["variable"])
        if e.get("value"):
            e["value"] = value_map.get(e["value"], e["value"])
    return ScenarioSpec.model_validate(data)


def projection_isomorphic(a: ScenarioSpec, b: ScenarioSpec, value_map: dict) -> bool:
    """True iff b's projection equals a's projection with values mapped by value_map."""
    pa, pb = a.build_state().project(), b.build_state().project()
    from ..formal.language import UNKNOWN

    def mv(x):
        return x if x is UNKNOWN else value_map.get(x, x)

    # compare the query-variable projection under the value mapping
    pa_q = {path: mv(val) for (path, var), val in pa.items() if var == a.query_variable}
    pb_q = {path: val for (path, var), val in pb.items() if var == b.query_variable}
    return pa_q == pb_q
