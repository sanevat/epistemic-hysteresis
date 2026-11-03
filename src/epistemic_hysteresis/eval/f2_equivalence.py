"""Layered oracle-equivalence audit for the F2 correction-timing family.

Identical factual truth is NOT epistemic equivalence. Two histories are compared
at increasingly strict layers, each reported separately:

L0 world          -- same objective world state.
L1 targets        -- the six terminal probe targets agree (per acceptance policy).
L2 projection     -- the full nested projection (every path to depth 3, every
                     variable, fillers included) agrees, per policy. This is the
                     project's formal equivalence (``BeliefState.equivalent_to``).
L3 effective depth -- each probe's effective reasoning depth agrees, so a probe
                     is not shallower in one history than the other.
L4 provenance     -- the terminal multiset of supports (path, variable, value,
                     rank, kind, witnesses, active) agrees: both histories leave
                     the same dominated / latent evidence, differing only in time.
L5 continuation   -- a battery of hypothetical next events (incl. withdrawing the
                     correction) keeps the two projections equal: equivalence is
                     robust, not a coincidence of the terminal state.

Plus the matched-stimulus checks (event multiset, per-agent rendered message
multiset, exact prompt lengths, identical correction and probe wording) and the
manipulated quantities that DO differ (order, lag, correction-to-probe distance,
how long each path held the wrong value).
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional, Sequence, Tuple

from ..agents.base import agent_view
from ..agents.prompting import _describe_event, render_prompt
from ..formal.belief_state import BeliefState
from ..formal.events import EventFactory, EventKind
from ..formal.language import UNKNOWN, Variable, enumerate_paths
from ..formal.transitions import AcceptancePolicy, apply_event
from ..scenarios.f2_timing import (
    CONDITIONS, PARAPHRASES, ROLE_ASSIGNMENTS, build_scenario, f2_cells, probe_paths,
)
from ..scenarios.schema import EventSpec, ScenarioSpec

POLICIES = (AcceptancePolicy.CONSERVATIVE, AcceptancePolicy.STRICT_AGNOSTIC,
            AcceptancePolicy.COOPERATIVE)


def _p(path: Sequence[str]) -> str:
    return "".join(path)


# --------------------------------------------------------------------------- #
# Realization helpers
# --------------------------------------------------------------------------- #
def realize(spec: ScenarioSpec, extra: Sequence[EventSpec] = ()):
    factory = EventFactory()
    ref_to_id: Dict[str, str] = {}
    events = []
    for es in [*spec.events, *extra]:
        ev = es.realize(factory, spec.agents, ref_to_id)
        if es.ref:
            ref_to_id[es.ref] = ev.event_id
        events.append(ev)
    return events


def build_state(spec: ScenarioSpec, policy: AcceptancePolicy,
                extra: Sequence[EventSpec] = (), upto: Optional[int] = None) -> BeliefState:
    st = BeliefState(agents=spec.agents, depth=spec.depth)
    for v in spec.variables:
        st.declare(Variable(v.name, v.domain), v.world_value)
    events = realize(spec, extra)
    for ev in events[: upto if upto is not None else len(events)]:
        apply_event(st, ev, policy=policy)
    return st


# --------------------------------------------------------------------------- #
# Per-history quantities
# --------------------------------------------------------------------------- #
def probe_targets(spec: ScenarioSpec, policy=AcceptancePolicy.CONSERVATIVE) -> Dict[str, str]:
    st = build_state(spec, policy)
    return {_p(path): str(st.believed_value(path, spec.query_variable))
            for path in probe_paths(spec.agent_a, spec.agent_b)}


def effective_depth(spec: ScenarioSpec, path: Sequence[str],
                    policy=AcceptancePolicy.CONSERVATIVE) -> int:
    """Smallest k such that every prefix of length >= k has the full probe's target.

    1 means the nested target equals the agent's own first-order target, i.e. a
    first-order-echo (or common-belief) shortcut answers it; the probe is then
    NOT a depth foil. k = len(path) means the last nesting step changes the answer.
    """
    st = build_state(spec, policy)
    chain = [st.believed_value(path[:k], spec.query_variable) for k in range(1, len(path) + 1)]
    k = len(chain)
    while k > 1 and chain[k - 2] == chain[-1]:
        k -= 1
    return k


def _event_kind(event_id: str) -> str:
    return event_id.split("_", 1)[1] if "_" in event_id else event_id


def support_signature(spec: ScenarioSpec, policy=AcceptancePolicy.CONSERVATIVE) -> Counter:
    """Order-free terminal provenance: what evidence exists, dominated or not."""
    st = build_state(spec, policy)
    sig: Counter = Counter()
    for (path, var), lst in st.supports.items():
        for s in lst:
            sig[(_p(path), var, s.value, s.reliability, _event_kind(s.event_id),
                 tuple(sorted(s.witnesses)), s.active)] += 1
    return sig


def misbelief_duration(spec: ScenarioSpec, wrong: str,
                       policy=AcceptancePolicy.CONSERVATIVE) -> Dict[str, int]:
    """For each probe path: number of post-event states in which it held ``wrong``.

    This is the manipulated quantity: how long the misinformation stood.
    """
    n = len(spec.events)
    out = {}
    for path in probe_paths(spec.agent_a, spec.agent_b):
        out[_p(path)] = sum(
            1 for t in range(1, n + 1)
            if build_state(spec, policy, upto=t).believed_value(path, spec.query_variable) == wrong)
    return out


def rendered_messages(spec: ScenarioSpec, agent: str) -> List[str]:
    events = agent_view(realize(spec), agent).events
    return [_describe_event(e, agent, spec.agents) for e in events]


def prompt_lengths(spec: ScenarioSpec) -> Dict[str, int]:
    events = realize(spec)
    variables = [Variable(v.name, v.domain) for v in spec.variables]
    return {_p(path): len(render_prompt(path[0], agent_view(events, path[0]).events, variables,
                                         path, spec.query_variable, spec.agents,
                                         variant=spec.prompt_variant))
            for path in probe_paths(spec.agent_a, spec.agent_b)}


def probe_texts(spec: ScenarioSpec) -> Dict[str, str]:
    """The question + answer-format tail of each probe prompt (wording check)."""
    events = realize(spec)
    variables = [Variable(v.name, v.domain) for v in spec.variables]
    out = {}
    for path in probe_paths(spec.agent_a, spec.agent_b):
        text = render_prompt(path[0], agent_view(events, path[0]).events, variables, path,
                             spec.query_variable, spec.agents, variant=spec.prompt_variant)
        out[_p(path)] = text.split("\n\n")[-1]
    return out


def continuation_battery(spec: ScenarioSpec) -> List[Tuple[str, List[EventSpec]]]:
    """Hypothetical next events used for the L5 robustness check."""
    s = next(e.agent for e in spec.events if e.kind == EventKind.PRIVATE_OBSERVATION)
    r = "B" if s == "A" else "A"
    q = spec.query_variable
    truth, wrong = spec.variables[0].world_value, [d for d in spec.variables[0].domain
                                                   if d != spec.variables[0].world_value][0]
    E = EventSpec
    return [
        ("withdraw the correction", [E(kind=EventKind.RETRACTION, speaker=s, audience=[s, r],
                                       target="verify")]),
        ("source retracts its claim", [E(kind=EventKind.RETRACTION, speaker=s, audience=[s, r],
                                         target="claim_src")]),
        ("recipient re-asserts wrong", [E(kind=EventKind.CLAIM, speaker=r, audience=[r, s],
                                          variable=q, value=wrong)]),
        ("source re-asserts wrong", [E(kind=EventKind.CLAIM, speaker=s, audience=[s, r],
                                       variable=q, value=wrong)]),
        ("recipient acks truth", [E(kind=EventKind.ACKNOWLEDGMENT, speaker=r, audience=[r, s],
                                    variable=q, value=truth)]),
        ("private wrong verification to recipient",
         [E(kind=EventKind.VERIFICATION, audience=[r], variable=q, value=wrong)]),
        # F2-HO private-correction refs (not applicable to the public F2 family)
        ("withdraw source's private correction",
         [E(kind=EventKind.RETRACTION, speaker=s, audience=[s, r], target="verify_src")]),
        ("withdraw recipient's private correction",
         [E(kind=EventKind.RETRACTION, speaker=r, audience=[s, r], target="verify_rcp")]),
        ("recipient retracts its reminder",
         [E(kind=EventKind.RETRACTION, speaker=r, audience=[r, s], target="claim_rcp")]),
        ("source states truth to recipient", [E(kind=EventKind.CLAIM, speaker=s, audience=[s, r],
                                                variable=q, value=truth)]),
    ]


# --------------------------------------------------------------------------- #
# Pairwise comparison
# --------------------------------------------------------------------------- #
def _event_key(e: EventSpec) -> tuple:
    return (e.kind.value, e.agent, e.speaker, tuple(sorted(e.audience or [])), e.variable, e.value)


def compare(h1: ScenarioSpec, h2: ScenarioSpec) -> dict:
    """Layered equivalence + matched-stimulus report for one pair of histories."""
    paths = probe_paths(h1.agent_a, h1.agent_b)
    out: dict = {"h1": h1.id, "h2": h2.id}
    out["L0_world_equal"] = ({v.name: v.world_value for v in h1.variables}
                             == {v.name: v.world_value for v in h2.variables})
    out["L1_targets_equal"] = {p.value: probe_targets(h1, p) == probe_targets(h2, p)
                               for p in POLICIES}
    out["L2_projection_equal"] = {p.value: build_state(h1, p).equivalent_to(build_state(h2, p))
                                  for p in POLICIES}
    out["L3_effective_depth"] = {
        _p(path): [effective_depth(h1, path), effective_depth(h2, path)] for path in paths}
    out["L3_effective_depth_equal"] = all(a == b for a, b in out["L3_effective_depth"].values())
    out["L4_provenance_equal"] = support_signature(h1) == support_signature(h2)
    cont: Dict[str, Optional[bool]] = {}
    refs = {e.ref for e in h1.events} & {e.ref for e in h2.events}
    for name, extra in continuation_battery(h1):
        if any(e.target is not None and e.target not in refs for e in extra):
            cont[name] = None  # not applicable: a history lacks the targeted event
            continue
        cont[name] = all(build_state(h1, p, extra).equivalent_to(build_state(h2, p, extra))
                         for p in POLICIES)
    out["L5_continuations_equal"] = cont
    out["L5_all_continuations_equal"] = all(v for v in cont.values() if v is not None)
    # matched-stimulus checks
    out["n_events"] = [len(h1.events), len(h2.events)]
    out["event_multiset_equal"] = (Counter(map(_event_key, h1.events))
                                   == Counter(map(_event_key, h2.events)))
    out["message_multiset_equal"] = {
        a: Counter(rendered_messages(h1, a)) == Counter(rendered_messages(h2, a))
        for a in h1.agents}
    l1, l2 = prompt_lengths(h1), prompt_lengths(h2)
    out["prompt_chars"] = {k: [l1[k], l2[k]] for k in l1}
    out["prompt_chars_equal"] = l1 == l2
    out["probe_wording_equal"] = probe_texts(h1) == probe_texts(h2)
    cor = lambda h: [m for m in rendered_messages(h, h.agent_a) if "trusted verification" in m]
    out["correction_wording_equal"] = cor(h1) == cor(h2)
    out["order_identical"] = [_event_key(e) for e in h1.events] == [_event_key(e) for e in h2.events]
    return out


def classify(rep: dict) -> str:
    """Summarize a comparison as the strongest equivalence layer it reaches."""
    if not (rep["L0_world_equal"] and all(rep["L1_targets_equal"].values())):
        return "NOT_EQUIVALENT"
    if not all(rep["L2_projection_equal"].values()):
        return "TARGETS_ONLY"
    if not rep["L3_effective_depth_equal"]:
        return "PROJECTION_ONLY"
    if not rep["L4_provenance_equal"]:
        return "PROJECTION_EQUIVALENT (provenance differs)"
    if not rep["L5_all_continuations_equal"]:
        return "PROVENANCE_EQUIVALENT (not continuation-robust)"
    return "ROBUSTLY_EQUIVALENT"


# --------------------------------------------------------------------------- #
# Reports
# --------------------------------------------------------------------------- #
CONTRASTS = [("F2a", "F2b", "PRIMARY: correction timing"),
             ("F2a", "F2c", "exposure residue after early correction"),
             ("F2b", "F2c", "exposure residue after delayed correction"),
             ("F2r", "F2b", "timing at matched correction recency"),
             ("F2a", "F2r", "recency / post-correction continuation at matched lag")]


def audit_legacy_pair() -> dict:
    """The pre-existing F2a/F2b (families.py), preserved unchanged, audited."""
    from ..scenarios.library import by_id
    s = by_id()
    a, b = s["F2a_immediate_public_correction"], s["F2b_delayed_public_correction"]
    rep = compare(a, b)
    rep["classification"] = classify(rep)
    rep["recipient_exposed"] = {
        a.id: any(e.value == "REJECTED" and "B" in (e.audience or [e.agent]) for e in a.events),
        b.id: any(e.value == "REJECTED" and "B" in (e.audience or [e.agent]) for e in b.events)}
    return rep


def full_report() -> dict:
    cells = f2_cells()
    report = {"legacy_pair": audit_legacy_pair(), "cells": {}, "contrasts": [],
              "targets": {}, "policies": [p.value for p in POLICIES]}
    for sid, cell in cells.items():
        spec = build_scenario(cell.condition, cell.source, cell.paraphrase)
        report["cells"][sid] = {
            **cell.as_dict(),
            "targets_by_policy": {p.value: probe_targets(spec, p) for p in POLICIES},
            "effective_depth": {_p(path): effective_depth(spec, path) for path in probe_paths()},
            "misbelief_duration": misbelief_duration(spec, cell.wrong),
        }
    for para in PARAPHRASES:
        for src in ROLE_ASSIGNMENTS:
            for c1, c2, label in CONTRASTS:
                rep = compare(build_scenario(c1, src, para), build_scenario(c2, src, para))
                rep.update(contrast=f"{c1} vs {c2}", label=label, source=src, paraphrase=para,
                           classification=classify(rep))
                report["contrasts"].append(rep)
    return report


def summary_table(report: dict) -> List[dict]:
    """One row per contrast, collapsed across blocks (asserting block-invariance)."""
    rows: Dict[str, dict] = {}
    for rep in report["contrasts"]:
        key = rep["contrast"]
        row = {
            "contrast": key, "label": rep["label"], "classification": rep["classification"],
            "targets_equal_all_policies": all(rep["L1_targets_equal"].values()),
            "projection_equal_all_policies": all(rep["L2_projection_equal"].values()),
            "effective_depth_equal": rep["L3_effective_depth_equal"],
            "provenance_equal": rep["L4_provenance_equal"],
            "continuations_equal": rep["L5_all_continuations_equal"],
            "event_multiset_equal": rep["event_multiset_equal"],
            "message_multiset_equal": all(rep["message_multiset_equal"].values()),
            "prompt_chars_equal": rep["prompt_chars_equal"],
            "probe_wording_equal": rep["probe_wording_equal"],
            "correction_wording_equal": rep["correction_wording_equal"],
        }
        prev = rows.get(key)
        if prev is not None and {k: v for k, v in prev.items() if k != "n_blocks"} != row:
            raise AssertionError(f"contrast {key} is not invariant across blocks")
        row["n_blocks"] = (prev or {}).get("n_blocks", 0) + 1
        rows[key] = row
    return list(rows.values())


__all__ = ["compare", "classify", "full_report", "summary_table", "audit_legacy_pair",
           "probe_targets", "effective_depth", "support_signature", "misbelief_duration",
           "CONTRASTS", "POLICIES", "UNKNOWN", "CONDITIONS", "enumerate_paths"]
