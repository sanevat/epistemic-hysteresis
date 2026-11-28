"""Provenance view and the (future) epistemic-repair interface."""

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
    """Interface for an epistemic-repair intervention."""

    name: str

    def repair(self, state: BeliefState, retracted_event_id: str) -> BeliefState: ...


class BaselineRepair:
    """Standard retraction only"""

    name = "baseline_retraction"

    def repair(self, state: BeliefState, retracted_event_id: str) -> BeliefState:
        state.deactivate_by_event(retracted_event_id)
        return state
