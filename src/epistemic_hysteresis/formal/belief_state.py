"""The nested belief state and provenance-ranked value resolution."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

from .language import (
    UNKNOWN,
    Agent,
    BeliefValue,
    Path,
    Value,
    Variable,
    enumerate_paths,
    normalize_path,
)


@dataclass(frozen=True)
class Support:
    """One provenance-tagged piece of evidence for ``var = value`` at a path."""

    value: Value
    reliability: int
    timestamp: int
    event_id: str
    witnesses: FrozenSet[Agent]
    depends_on: FrozenSet[str] = frozenset()  # upstream claim/event ids
    active: bool = True


# key: (normalized path, variable name)
_Key = Tuple[Path, str]


@dataclass
class BeliefState:
    agents: Tuple[Agent, ...]
    depth: int
    variables: Dict[str, Variable] = field(default_factory=dict)
    world: Dict[str, Value] = field(default_factory=dict)
    supports: Dict[_Key, List[Support]] = field(default_factory=dict)

    def declare(self, variable: Variable, world_value: Value) -> None:
        variable.check_value(world_value)
        self.variables[variable.name] = variable
        self.world[variable.name] = world_value

    def copy(self) -> "BeliefState":
        """Deep-ish copy sufficient for counterfactual replay / probing."""
        return BeliefState(
            agents=self.agents,
            depth=self.depth,
            variables=dict(self.variables),
            world=dict(self.world),
            supports={k: list(v) for k, v in self.supports.items()},
        )

    def add_support(self, path: Sequence[Agent], var: str, support: Support) -> None:
        npath = normalize_path(path)
        if len(npath) > self.depth:
            return
        if var not in self.variables:
            raise KeyError(f"unknown variable {var!r}")
        self.variables[var].check_value(support.value)
        self.supports.setdefault((npath, var), []).append(support)

    def deactivate_by_event(self, target_id: str,
                            witnessed_by: Optional[frozenset] = None) -> int:
        """Retraction"""
        dead_events = {target_id}
        count = 0
        changed = True
        while changed:
            changed = False
            for (path, _var), lst in self.supports.items():
                root_ok = witnessed_by is None or (bool(path) and path[0] in witnessed_by)
                if not root_ok:
                    continue
                for i, s in enumerate(lst):
                    if not s.active:
                        continue
                    if s.event_id in dead_events or (s.depends_on & dead_events):
                        lst[i] = replace(s, active=False)
                        count += 1
                        changed = True
                        if s.event_id not in dead_events:
                            dead_events.add(s.event_id)  # cascade to its dependents
        return count

    def clear_path(self, path: Sequence[Agent], var: str) -> int:
        """Deactivate all active supports at ``(path, var)`` (→ UNKNOWN)."""
        npath = normalize_path(path)
        count = 0
        for i, s in enumerate(self.supports.get((npath, var), [])):
            if s.active:
                self.supports[(npath, var)][i] = replace(s, active=False)
                count += 1
        return count

    def believed_value(self, path: Sequence[Agent], var: str) -> BeliefValue:
        """Resolve the believed value of ``var`` at ``path``."""
        if var not in self.variables:
            raise KeyError(f"unknown variable {var!r}")
        npath = normalize_path(path)
        if npath == ():
            return self.world[var]
        active = [s for s in self.supports.get((npath, var), []) if s.active]
        if not active:
            return UNKNOWN
        best = max(active, key=lambda s: (s.reliability, s.timestamp))
        return best.value

    def supporting(self, path: Sequence[Agent], var: str) -> List[Support]:
        """All active supports for ``var`` at ``path`` (for provenance inspection)."""
        npath = normalize_path(path)
        return [s for s in self.supports.get((npath, var), []) if s.active]

    def project(self, depth: Optional[int] = None) -> Dict[_Key, BeliefValue]:
        """Canonical believed-value assignment over all paths up to ``depth``."""
        d = self.depth if depth is None else depth
        out: Dict[_Key, BeliefValue] = {}
        for path in enumerate_paths(self.agents, d):
            for var in self.variables:
                out[(path, var)] = self.believed_value(path, var)
        return out

    def equivalent_to(self, other: "BeliefState", depth: Optional[int] = None) -> bool:
        """Formal epistemic equivalence of two states at ``depth``."""
        if set(self.variables) != set(other.variables):
            return False
        d = min(self.depth, other.depth) if depth is None else depth
        return self.project(d) == other.project(d)


def new_state(agents: Sequence[Agent], depth: int) -> BeliefState:
    return BeliefState(agents=tuple(agents), depth=depth)
