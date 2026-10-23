"""The nested belief state and provenance-ranked value resolution.

A :class:`BeliefState` records, for a fixed set of ``agents`` and a maximum
nesting ``depth`` ``D``:

* ``world`` -- the objective value of every variable (the empty-path value);
  fixed by the scenario and never changed by belief updates.
* ``supports`` -- for every (normalized, non-empty) agent path and variable, the
  list of :class:`Support` records ever asserted for it. Each support is a piece
  of provenance-tagged evidence with a reliability rank, a timestamp, the agents
  that witnessed it, a dependency set (which prior claims it rests on) and an
  ``active`` flag (retraction deactivates supports).

The *believed value* at a path is resolved from the **active** supports:
the value of the highest-rank active support, breaking ties by latest
timestamp. If there are no active supports, the believed value is
:data:`~epistemic_hysteresis.formal.language.UNKNOWN` (no belief either way).

This is a deterministic, propositionally-grounded projection of a doxastic
(K45) plausibility model onto "what value does each finite agent-stack assign".
See ``docs/formal_semantics.md`` for the correspondence and its restrictions.
"""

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

    # -- construction ------------------------------------------------------- #
    def declare(self, variable: Variable, world_value: Value) -> None:
        variable.check_value(world_value)
        self.variables[variable.name] = variable
        self.world[variable.name] = world_value

    def copy(self) -> "BeliefState":
        """Deep-ish copy sufficient for counterfactual replay / probing.

        ``Support`` is frozen, so support lists may be shallow-copied safely.
        """
        return BeliefState(
            agents=self.agents,
            depth=self.depth,
            variables=dict(self.variables),
            world=dict(self.world),
            supports={k: list(v) for k, v in self.supports.items()},
        )

    # -- mutation ----------------------------------------------------------- #
    def add_support(self, path: Sequence[Agent], var: str, support: Support) -> None:
        npath = normalize_path(path)
        if len(npath) > self.depth:
            return  # beyond tracked depth: silently ignored (documented bound)
        if var not in self.variables:
            raise KeyError(f"unknown variable {var!r}")
        self.variables[var].check_value(support.value)
        self.supports.setdefault((npath, var), []).append(support)

    def deactivate_by_event(self, target_id: str,
                            witnessed_by: Optional[frozenset] = None) -> int:
        """Retraction: deactivate supports grounded in ``target_id`` (transitively).

        A support is undermined if it was introduced by ``target_id`` or if its
        ``depends_on`` transitively includes it (e.g. an acknowledgment of the
        retracted claim, or a conclusion drawn from it). The cascade runs to a
        fixpoint, so chains of derived beliefs all lose their standing and beliefs
        recompute from whatever independent evidence survives.

        ``witnessed_by`` scopes the retraction to agents who witnessed it: only
        supports on paths rooted at a witnessing agent are deactivated (an agent
        that did not see the retraction keeps its belief). ``None`` means all
        agents witnessed it. The cascade only propagates through supports that are
        actually deactivated, so an unwitnessed belief neither reverts nor
        propagates its retraction.

        Returns the number of supports deactivated.
        """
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
        """Deactivate all active supports at ``(path, var)`` (→ UNKNOWN).

        Used by the strict-agnostic acceptance policy: a speaker's unacknowledged
        new assertion clears its prior attribution of the recipient.
        """
        npath = normalize_path(path)
        count = 0
        for i, s in enumerate(self.supports.get((npath, var), [])):
            if s.active:
                self.supports[(npath, var)][i] = replace(s, active=False)
                count += 1
        return count

    # -- queries ------------------------------------------------------------ #
    def believed_value(self, path: Sequence[Agent], var: str) -> BeliefValue:
        """Resolve the believed value of ``var`` at ``path``.

        Path ``()`` returns the objective world value. Otherwise: the value of
        the highest-reliability *active* support, latest timestamp winning ties;
        :data:`UNKNOWN` if none.
        """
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

    # -- projection & equivalence ------------------------------------------ #
    def project(self, depth: Optional[int] = None) -> Dict[_Key, BeliefValue]:
        """Canonical believed-value assignment over all paths up to ``depth``.

        This is the observable epistemic *content* of the state: two states are
        epistemically equivalent (at the given depth) iff their projections are
        equal. Crucially, equivalence compares the *whole nested assignment*,
        not merely the root/world fact -- so two histories are **not** equivalent
        just because they end with the same objective proposition.
        """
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
