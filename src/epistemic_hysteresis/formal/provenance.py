"""Provenance view and the (future) epistemic-repair interface.

The baseline belief dynamics already track provenance: every
:class:`~epistemic_hysteresis.formal.belief_state.Support` records its source
event, reliability, timestamp, witnesses and dependency set, and ``RETRACTION``
deactivates a claim's supports together with anything that depends on them.

This module exposes that provenance as an inspectable graph and defines the
*interface* for the proposed future method -- a **Provenance-Aware Higher-Order
Epistemic Repair Mechanism** -- without yet committing to a sophisticated
implementation (per the research plan: design the interface now, build a minimal
justified prototype only after the evaluation pipeline exists).

Nothing in :class:`BaselineRepair` claims to improve recovery; it is the
identity/standard-retraction baseline against which future repair operators are
measured. Over-claiming here would violate the project's acceptance criteria.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Protocol, Tuple

from .belief_state import BeliefState, Support
from .language import Path


@dataclass(frozen=True)
class ProvenanceRecord:
    path: Path
    variable: str
    support: Support


class ProvenanceGraph:
    """Read-only view over the supports currently (or ever) in a belief state."""

    def __init__(self, state: BeliefState) -> None:
        self.state = state

    def records(self, include_inactive: bool = False) -> List[ProvenanceRecord]:
        out: List[ProvenanceRecord] = []
        for (path, var), supports in self.state.supports.items():
            for s in supports:
                if s.active or include_inactive:
                    out.append(ProvenanceRecord(path, var, s))
        return out

    def dependents(self, event_id: str) -> List[ProvenanceRecord]:
        """Supports that would be undermined if ``event_id`` were retracted."""
        return [
            r
            for r in self.records(include_inactive=True)
            if r.support.event_id == event_id or event_id in r.support.depends_on
        ]


class RepairMechanism(Protocol):
    """Interface for an epistemic-repair intervention.

    A repair mechanism is invoked after a retraction/correction and may rewrite
    supports to better restore the justified higher-order state. Implementations
    MUST be pure functions of the (state, retracted event id) and MUST NOT peek
    at latent LLM state.
    """

    name: str

    def repair(self, state: BeliefState, retracted_event_id: str) -> BeliefState: ...


class BaselineRepair:
    """Standard retraction only: deactivate the claim and its dependents.

    This is exactly what ``RETRACTION`` already does; provided as the explicit
    baseline so experiments can swap in richer mechanisms behind one interface.
    """

    name = "baseline_retraction"

    def repair(self, state: BeliefState, retracted_event_id: str) -> BeliefState:
        state.deactivate_by_event(retracted_event_id)
        return state
