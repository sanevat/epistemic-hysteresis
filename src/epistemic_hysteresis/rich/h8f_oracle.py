"""H8-F"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from typing import Dict, List, Sequence, Tuple

UNKNOWN = "UNKNOWN"
VALUES = ("v0", "v1", "v2")
TRUE, WRONG = "v0", "v1"


@dataclass(frozen=True)
class Spec:
    reports: str = "none"        # none | flag | value
    chain: int = 3
    chain_on: str = "correction"


@dataclass(frozen=True)
class World:
    loc: str
    ra: str
    cs: int
    cr: int
    fates: Tuple[Tuple[str, int], ...]
    failures: int
    obs: Tuple[Tuple[str, Tuple[tuple, ...]], ...]  # (agent, local events)

    def fate(self, name: str):
        return dict(self.fates).get(name)

    def local(self, agent: str) -> Tuple[tuple, ...]:
        return dict(self.obs)[agent]

    def losses(self) -> Tuple[str, ...]:
        return tuple(n for n, f in self.fates if not f) + (("misreading",) if self.ra != self.loc else ())


def _simulate(spec: Spec, loc, ra, cs, cr, fate_bits) -> World:
    """Forward simulation; ``fate_bits`` is consumed one bit per message actually sent."""
    bits = iter(fate_bits)
    fates: List[Tuple[str, int]] = []
    o: Dict[str, List[tuple]] = {"s": [], "r": []}

    def send(name, frm, to, content):
        f = next(bits)
        fates.append((name, f))
        o[frm].append(("sent", name, content))
        if f:
            o[to].append(("recv", name, content))
        return f

    def chain(prefix, first_sender, other):
        a, b = first_sender, other
        for j in range(1, spec.chain + 1):
            if not send(f"{prefix}conf{j}", a, b, None):
                return
            a, b = b, a

    # block 1: reading and first message
    o["s"].append(("read", ra))
    if send("m1", "s", "r", ra):
        send("reply1", "r", "s", None)
    # block 2: source verification and correction
    if cs:
        o["s"].append(("verify", loc))
        if ra != loc:
            if send("corr", "s", "r", loc):
                if send("reply_corr", "r", "s", None) and spec.chain_on == "correction":
                    chain("", "s", "r")
    # block 3: recipient verification and report
    if cr:
        o["r"].append(("verify", loc))
        if spec.reports != "none":
            content = loc if spec.reports == "value" else "flag"
            if send("report", "r", "s", content):
                if send("reply_report", "s", "r", None) and spec.chain_on == "report":
                    chain("rep_", "r", "s")
    used = len(fates)
    failures = int(ra != loc) + sum(1 for _, f in fates if not f)
    return World(loc, ra, cs, cr, tuple(fates), failures,
                 (("r", tuple(o["r"])), ("s", tuple(o["s"])))), used


@lru_cache(maxsize=64)
def worlds(spec: Spec) -> Tuple[World, ...]:
    """Every distinct world of the protocol (message fates enumerated lazily)."""
    out = {}
    max_msgs = 6 + spec.chain
    for loc, ra, cs, cr in product(VALUES, VALUES, (0, 1), (0, 1)):
        for bits in product((1, 0), repeat=max_msgs):
            w, used = _simulate(spec, loc, ra, cs, cr, bits)
            out.setdefault((loc, ra, cs, cr, w.fates), w)
    return tuple(out.values())


class Model:
    def __init__(self, spec: Spec):
        self.spec = spec
        self.W = worlds(spec)
        self.cells: Dict[Tuple[str, tuple], List[int]] = {}
        for i, w in enumerate(self.W):
            for a in ("s", "r"):
                self.cells.setdefault((a, w.local(a)), []).append(i)
        self._memo: Dict[tuple, str] = {}

    def cell(self, agent: str, i: int) -> List[int]:
        return self.cells[(agent, self.W[i].local(agent))]

    def belief(self, agent: str, i: int) -> List[int]:
        c = self.cell(agent, i)
        k = min(self.W[j].failures for j in c)
        return [j for j in c if self.W[j].failures == k]

    def value(self, i: int, chain: Sequence[str]) -> str:
        """chain of agents ('s'/'r'), outermost first"""
        key = (i, tuple(chain))
        if key not in self._memo:
            if not chain:
                out = self.W[i].loc
            else:
                vals = {self.value(j, chain[1:]) for j in self.belief(chain[0], i)}
                out = vals.pop() if len(vals) == 1 else UNKNOWN
            self._memo[key] = out
        return self._memo[key]

    def find(self, **want) -> int:
        """Index of the unique world matching the given loc/ra/cs/cr and message fates."""
        fates = want.pop("fates")
        hits = [i for i, w in enumerate(self.W)
                if all(getattr(w, k) == v for k, v in want.items())
                and all(w.fate(n) == f for n, f in fates.items())
                and set(n for n, _ in w.fates) == set(fates)]
        if len(hits) != 1:
            raise ValueError(f"{len(hits)} worlds match {want} {fates}")
        return hits[0]

    def trace(self, i: int, chain: Sequence[str], v: str) -> List[dict]:
        """Level-by-level witness of why the chain does NOT yield ``v`` (empty if it does)."""
        out = []
        for k, a in enumerate(chain):
            kept = self.belief(a, i)
            bad = [j for j in kept if self.value(j, chain[k + 1:]) != v]
            if not bad:
                return []
            j = min(bad, key=lambda x: (len(self.W[x].losses()), self.W[x].losses()))
            out.append({"level": k + 1, "agent": a,
                        "kept_histories": sorted({self.W[x].losses() for x in kept}),
                        "witness": self.W[j].losses(), "witness_cs": self.W[j].cs, "witness_cr": self.W[j].cr})
            i = j
        out.append({"level": len(chain) + 1, "innermost_value_in_witness": self.W[i].loc})
        return out


LINK_NAME = {"f2": "conf1", "f3": "conf2", "f4": "conf3"}
DEPTH_CHAIN = {3: 1, 4: 2, 5: 3}


def actual_world(m: Model, background: Sequence[Sequence], d: int, cell: str) -> int:
    """The actual history of an H8 cell"""
    bg = {k: v for k, v in background}
    fates = {"m1": bg["d1"]}
    if bg["d1"]:
        fates["reply1"] = bg["e1"]
    fates["corr"], fates["reply_corr"] = 1, 1
    C = DEPTH_CHAIN[d]
    for j in range(1, C + 1):
        fates[f"conf{j}"] = 0 if (cell == "m" and j == C) else 1
    if bg["cr"] and m.spec.reports != "none":
        fates["report"] = bg["d3"]
        if bg["d3"]:
            fates["reply_report"] = bg["e3"]
    return m.find(loc=TRUE, ra=WRONG, cs=1, cr=bg["cr"], fates=fates)


def role_chain(probe_key: str, source: str) -> List[str]:
    """'BABAB' with source A -> ['r','s','r','s','r']."""
    return ["s" if a == source else "r" for a in probe_key]


def to_surface(v: str, truth: str, wrong: str, domain: Sequence[str]) -> str:
    if v == UNKNOWN:
        return UNKNOWN
    other = [x for x in domain if x not in (truth, wrong)][0]
    return {TRUE: truth, WRONG: wrong, "v2": other}[v]
