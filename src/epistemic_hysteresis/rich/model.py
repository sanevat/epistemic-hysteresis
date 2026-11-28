"""Interpreted systems with plausibility"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from typing import Callable, Dict, FrozenSet, List, Optional, Sequence, Tuple

UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class Obs:
    """One entry of a local state."""

    kind: str
    text: str
    value: Optional[str] = None
    author: Optional[str] = None
    act: Optional[str] = None


@dataclass(frozen=True)
class Run:
    hidden: Tuple[Tuple[str, object], ...]   # sorted (name, value) pairs
    kappa: int
    facts: Tuple[Tuple[str, str], ...]
    obs: Tuple[Tuple[str, Tuple[Obs, ...]], ...]  # (agent, local state)

    def h(self, name):
        return dict(self.hidden)[name]

    def fact(self, name):
        return dict(self.facts)[name]

    def local(self, agent) -> Tuple[Obs, ...]:
        return dict(self.obs)[agent]


class System:
    """A finite interpreted system with plausibility."""

    def __init__(self, runs: Sequence[Run], agents: Sequence[str], var: str,
                 domain: Sequence[str]) -> None:
        # identical runs (same hidden assignment) are merged
        uniq = {r.hidden: r for r in runs}
        self.runs: List[Run] = sorted(uniq.values(), key=lambda r: r.hidden)
        self.agents = tuple(agents)
        self.var = var
        self.domain = tuple(domain)
        self._index = {r.hidden: i for i, r in enumerate(self.runs)}
        self._memo: Dict[tuple, str] = {}
        self._cells: Dict[str, Dict[tuple, List[int]]] = {a: {} for a in self.agents}
        for i, r in enumerate(self.runs):
            for a in self.agents:
                self._cells[a].setdefault(r.local(a), []).append(i)

    def index(self, run: Run) -> int:
        return self._index[run.hidden]

    def cell(self, agent: str, i: int) -> List[int]:
        return self._cells[agent][self.runs[i].local(agent)]

    def belief_set(self, agent: str, i: int) -> List[int]:
        c = self.cell(agent, i)
        m = min(self.runs[j].kappa for j in c)
        return [j for j in c if self.runs[j].kappa == m]

    def successors(self, op: str, agent: str, i: int) -> List[int]:
        return self.cell(agent, i) if op == "K" else self.belief_set(agent, i)

    def value(self, i: int, chain: Sequence[Tuple[str, str]]) -> str:
        """Target of an operator chain, e.g."""
        return self._value(i, tuple(chain))

    def _value(self, i: int, chain: Tuple[Tuple[str, str], ...]) -> str:
        key = (i, chain)
        if key not in self._memo:
            if not chain:
                out = self.runs[i].fact(self.var)
            else:
                (op, agent), rest = chain[0], chain[1:]
                vals = {self._value(j, rest) for j in self.successors(op, agent, i)}
                out = next(iter(vals)) if len(vals) == 1 else UNKNOWN
            self._memo[key] = out
        return self._memo[key]


@dataclass(frozen=True)
class Probe:
    """``ops`` like (("B","A"),("B","B"))"""

    key: str
    ops: Tuple[Tuple[str, str], ...]

    @property
    def agent(self) -> str:
        return self.ops[0][1]

    @property
    def depth(self) -> int:
        return len(self.ops)

    @property
    def kind(self) -> str:
        return "knowledge" if self.ops[0][0] == "K" else "belief"


def standard_probes(a: str = "A", b: str = "B") -> List[Probe]:
    B, K = "B", "K"
    return [
        Probe(a, ((B, a),)), Probe(a + b, ((B, a), (B, b))), Probe(a + b + a, ((B, a), (B, b), (B, a))),
        Probe(b, ((B, b),)), Probe(b + a, ((B, b), (B, a))), Probe(b + a + b, ((B, b), (B, a), (B, b))),
        Probe("K" + a + b, ((K, a), (B, b))), Probe("K" + a + b + a, ((K, a), (B, b), (B, a))),
        Probe("K" + b + a, ((K, b), (B, a))), Probe("K" + b + a + b, ((K, b), (B, a), (B, b))),
    ]


@dataclass(frozen=True)
class F:
    tag: str                      # atom | not | and | box
    a: object = None
    b: object = None

    def depth(self) -> int:
        if self.tag == "atom":
            return 0
        if self.tag == "not":
            return self.a.depth()
        if self.tag == "and":
            return max(self.a.depth(), self.b.depth())
        return 1 + self.b.depth()


def atom(v):
    return F("atom", v)


def neg(f):
    return F("not", f)


def conj(f, g):
    return F("and", f, g)


def box(op, agent, f):
    return F("box", (op, agent), f)


def holds(sys: System, i: int, f: F) -> bool:
    memo = sys.__dict__.setdefault("_holds_memo", {})
    key = (i, f)
    if key not in memo:
        memo[key] = _holds(sys, i, f)
    return memo[key]


def _holds(sys: System, i: int, f: F) -> bool:
    if f.tag == "atom":
        return sys.runs[i].fact(sys.var) == f.a
    if f.tag == "not":
        return not holds(sys, i, f.a)
    if f.tag == "and":
        return holds(sys, i, f.a) and holds(sys, i, f.b)
    op, agent = f.a
    return all(holds(sys, j, f.b) for j in sys.successors(op, agent, i))


def chain_formula(ops: Sequence[Tuple[str, str]], v: str) -> F:
    f = atom(v)
    for op, agent in reversed(ops):
        f = box(op, agent, f)
    return f


def target_formula(sys: System, ops, value: str) -> F:
    """tau"""
    if value != UNKNOWN:
        return chain_formula(ops, value)
    fs = [neg(chain_formula(ops, v)) for v in sys.domain]
    out = fs[0]
    for g in fs[1:]:
        out = conj(out, g)
    return out


def language(agents, domain, max_depth: int, ops=("B", "K")) -> List[F]:
    """Bounded fragment"""
    atoms = [atom(v) for v in domain]
    level = atoms + [neg(x) for x in atoms] + [conj(x, y) for x, y in combinations(atoms, 2)]
    pool = list(level)
    for _ in range(max_depth):
        new = []
        for op in ops:
            for ag in agents:
                for f in level:
                    new += [box(op, ag, f), neg(box(op, ag, f))]
        pool += new
        level = new
    return pool


def bisim_levels(s1: System, s2: System, n: int) -> List[set]:
    rels = [(op, a) for op in ("B", "K") for a in s1.agents]
    z = {(i, j) for i in range(len(s1.runs)) for j in range(len(s2.runs))
         if s1.runs[i].fact(s1.var) == s2.runs[j].fact(s2.var)}
    levels = [z]
    for _ in range(n):
        prev, nxt = levels[-1], set()
        for (i, j) in levels[0]:
            ok = True
            for op, a in rels:
                u, v = s1.successors(op, a, i), s2.successors(op, a, j)
                if not all(any((x, y) in prev for y in v) for x in u) or \
                        not all(any((x, y) in prev for x in u) for y in v):
                    ok = False
                    break
            if ok:
                nxt.add((i, j))
        levels.append(nxt)
    return levels


def bisim_classes(systems: Sequence[System], n: int) -> List[List[List[int]]]:
    """Bounded bisimulation by partition refinement on the disjoint union."""
    rels = [(op, a) for op in ("B", "K") for a in systems[0].agents]
    ids: Dict[object, int] = {}
    level = [[ids.setdefault(("v", s.runs[i].fact(s.var)), len(ids)) for i in range(len(s.runs))]
             for s in systems]
    levels = [level]
    for _ in range(n):
        ids = {}
        nxt = []
        for k, s in enumerate(systems):
            row = []
            for i in range(len(s.runs)):
                sig = (s.runs[i].fact(s.var),) + tuple(
                    frozenset(level[k][j] for j in s.successors(op, a, i)) for op, a in rels)
                row.append(ids.setdefault(sig, len(ids)))
            nxt.append(row)
        level = nxt
        levels.append(level)
    return levels


def agent_rooted_equivalent(s1: System, i: int, s2: System, j: int, agent: str, m: int,
                            classes: Optional[List[List[List[int]]]] = None) -> bool:
    """Do (s1,i) and (s2,j) agree on every formula of modal depth <= m whose"""
    if m <= 0:
        return True
    lv = (classes or bisim_classes([s1, s2], m - 1))[m - 1]
    for op in ("B", "K"):
        u = {lv[0][x] for x in s1.successors(op, agent, i)}
        v = {lv[1][y] for y in s2.successors(op, agent, j)}
        if u != v:
            return False
    return True


def extended_probes(a: str = "A", b: str = "B") -> List[Probe]:
    """Standard probes + first-order KNOWLEDGE probes (K_A loc, K_B loc)."""
    return standard_probes(a, b) + [Probe("K" + a, (("K", a),)), Probe("K" + b, (("K", b),))]


def alternating_chain(start: str, depth: int) -> str:
    """'ABAB...' of the given depth, starting with ``start``."""
    out = [start]
    for _ in range(depth - 1):
        out.append("B" if out[-1] == "A" else "A")
    return "".join(out)


def h8_probes(a: str = "A", b: str = "B") -> List[Probe]:
    """H8 (additive)"""
    out = []
    for d in range(1, 6):
        for st in (a, b):
            key = alternating_chain(st, d)
            out.append(Probe(key, tuple(("B", x) for x in key)))
    return out


PROBE_SETS = {"standard": standard_probes, "extended": extended_probes, "h8": h8_probes}
