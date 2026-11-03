"""A shallow COMMITMENT-STORE solver: a construct-validity probe for the benchmark.

It answers a nested probe p = (X, ..., Z) from the raw event log WITHOUT any
nested belief representation:

  1. Collect the public stances of the innermost agent Z: its claims and
     acknowledgments that every agent on p witnessed.
  2. Drop stances that are withdrawn by a witnessed retraction, either directly
     or because they depend (acknowledge) on a retracted claim.
  3. Collect fact events (observation / verification / correction) witnessed by
     every agent on p.
  4. Answer with the highest-ranked item, latest first; UNKNOWN if none.

If this solver reproduces the oracle's targets on a probe, then that probe can be
answered by tracking who publicly committed to what (plus common facts), with
no recursive model of the other agent's beliefs. It implements the CONSERVATIVE
policy only. It is not used for grading; it exists to measure what the
benchmark can and cannot discriminate.
"""

from __future__ import annotations

from typing import Dict, Sequence

from ..formal.events import FACT_EVENTS, EventKind
from .f2_equivalence import realize

_STANCE = (EventKind.CLAIM, EventKind.ACKNOWLEDGMENT, EventKind.PUBLIC_ANNOUNCEMENT,
           EventKind.PRIVATE_MESSAGE)


def commitment_answer(spec, path: Sequence[str], var: str, witness_aware: bool = True,
                      dependency_aware: bool = True) -> str:
    """``witness_aware=False`` ignores who witnessed what (any event counts);
    ``dependency_aware=False`` ignores retraction cascades through acknowledgments.
    The degraded variants are the "shallow event tracking" baselines."""
    events = realize(spec)
    group = set(path) if witness_aware else set()
    z = path[-1]
    by_id = {e.event_id: e for e in events}
    dead: set = set()
    for e in events:
        if e.kind == EventKind.RETRACTION and group <= set(e.audience):
            dead.add(e.target_id)
    changed = dependency_aware
    while changed:  # dependency cascade (acknowledgments of withdrawn claims)
        changed = False
        for e in events:
            if e.in_reply_to in dead and e.event_id not in dead:
                dead.add(e.event_id)
                changed = True
    items = []
    for e in events:
        if e.variable != var or not group <= set(e.audience):
            continue
        if e.kind in _STANCE and e.speaker == z and e.event_id not in dead:
            items.append((e.reliability, e.timestamp, e.value))
        elif e.kind in FACT_EVENTS and e.event_id not in dead:
            items.append((e.reliability, e.timestamp, e.value))
    return max(items)[2] if items else "UNKNOWN"


def agreement(specs, min_order: int = 2, **variant) -> Dict[str, object]:
    """Fraction of nested (order >= min_order) oracle targets the solver reproduces."""
    from ..formal.language import enumerate_paths
    from .f2_equivalence import POLICIES, build_state

    n = hit = 0
    misses = []
    for spec in specs:
        if len(spec.agents) != 2:
            continue
        st = build_state(spec, POLICIES[0])
        for path in enumerate_paths(spec.agents, spec.depth):
            if len(path) < min_order:
                continue
            target = str(st.believed_value(path, spec.query_variable))
            got = commitment_answer(spec, path, spec.query_variable, **variant)
            n += 1
            hit += got == target
            if got != target:
                misses.append((spec.id, "".join(path), target, got))
    return {"n": n, "agree": hit, "rate": hit / n if n else None, "misses": misses}
