"""Machine-verifiable effective-depth certificates via bounded bisimulation.

Claim certified for a probe p = (X, Y, ...) of nesting depth k in history H:

    No answering rule that depends only on X's DEPTH-(k-1) epistemic theory about
    the query variable can answer p correctly on both H and some well-formed
    history H'. Hence answering p correctly requires depth-k information.

Proof obligations, all checked mechanically:

C1  H' is a well-formed history: it realizes, and every retraction and
    acknowledgment refers to an earlier event.
C2  LOWER-DEPTH EQUIVALENCE. The pointed models (M_H, X) and (M_H', X) are
    (k-2)-bisimilar. Equivalently, every formula Bel_X(psi) with modal depth
    <= k-1 has the same truth value in H and H' (Hennessy-Milner for these finite
    models).
C3  TARGET DIFFERENCE. The depth-k target formula tau_p (Bel_p[q=v], or, for an
    UNKNOWN target, the conjunction over v of not-Bel_p[q=v]) is true in H and
    false in H'. So the models are NOT (k-1)-bisimilar; this is also checked
    directly as a consistency test.
C4  INDEPENDENT FORMULA CHECK. A bounded enumeration of Bel_X(psi) formulas of
    depth <= k-1 is evaluated with the project's own SymbolicOracle. All agree on
    H and H', and tau_p disagrees. This guards the Kripke translation below
    against modelling errors.

Optionally, SURFACE MATCH: every heuristic in the shortcut battery gives the same
answer on H and H', and X's view has the same length. A surface-matched
certificate therefore also proves that each listed heuristic is wrong on at
least one of the two histories.

Kripke translation. The oracle's state is a value assignment on normalized
agent paths. Worlds = normalized paths of length <= D plus a SINK world (beyond
the tracked depth every value is UNKNOWN, as in ``BeliefState.add_support``).
R_Z(w) = {normalize(w + Z)}, so each agent has exactly one successor;
R_Z(w) = {w} when w ends in Z, which encodes K45 introspection. The valuation of
w is the believed value of the query variable at w. ``Bel_Z(phi)`` holds at w
iff phi holds at the R_Z-successor, which is exactly ``SymbolicOracle._holds``.

A certificate is a plain JSON dict; ``verify_certificate`` re-derives every
obligation from the stored event lists alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

from ..formal.events import EventKind
from ..formal.language import (
    And, Bel, Fact, Formula, Not, UNKNOWN, enumerate_paths, normalize_path,
)
from ..formal.oracle import SymbolicOracle
from ..formal.transitions import AcceptancePolicy
from ..scenarios.schema import EventSpec, ScenarioSpec
from .f2_equivalence import POLICIES, build_state

SINK = ("<sink>",)


# --------------------------------------------------------------------------- #
# Finite Kripke structures + bounded bisimulation (generic)
# --------------------------------------------------------------------------- #
@dataclass
class Kripke:
    worlds: List[tuple]
    rel: Dict[str, Dict[tuple, FrozenSet[tuple]]]   # agent -> world -> successors
    val: Dict[tuple, str]                           # world -> valuation label


def kripke_from_state(state, var: str) -> Kripke:
    agents, D = state.agents, state.depth
    worlds = [p for p in enumerate_paths(agents, D)] + [SINK]
    rel: Dict[str, Dict[tuple, FrozenSet[tuple]]] = {a: {} for a in agents}
    for w in worlds:
        for a in agents:
            if w == SINK:
                rel[a][w] = frozenset({SINK})
                continue
            nxt = normalize_path(w + (a,))
            rel[a][w] = frozenset({nxt if len(nxt) <= D else SINK})
    val = {w: ("UNKNOWN" if w == SINK else str(state.believed_value(w, var))) for w in worlds}
    return Kripke(worlds, rel, val)


def bisimulation_levels(m1: Kripke, m2: Kripke, n: int) -> List[set]:
    """Z_0 .. Z_n: Z_j = pairs (u, v) that are j-bisimilar (forth and back)."""
    z = {(u, v) for u in m1.worlds for v in m2.worlds if m1.val[u] == m2.val[v]}
    levels = [z]
    for _ in range(n):
        prev = levels[-1]
        nxt = set()
        for (u, v) in levels[0]:
            ok = True
            for a in m1.rel:
                s1, s2 = m1.rel[a][u], m2.rel[a][v]
                if not all(any((u2, v2) in prev for v2 in s2) for u2 in s1):
                    ok = False
                    break
                if not all(any((u2, v2) in prev for u2 in s1) for v2 in s2):
                    ok = False
                    break
            if ok:
                nxt.add((u, v))
        levels.append(nxt)
    return levels


def bisimilar(m1: Kripke, w1: tuple, m2: Kripke, w2: tuple, n: int) -> bool:
    if n < 0:
        return True
    return (w1, w2) in bisimulation_levels(m1, m2, n)[n]


# --------------------------------------------------------------------------- #
# Formula enumeration (independent check through the oracle)
# --------------------------------------------------------------------------- #
def lower_language(agent: str, agents: Sequence[str], var: str, domain: Sequence[str],
                   max_inner_depth: int) -> List[Formula]:
    """Bel_agent(psi) for psi drawn from a bounded fragment of modal depth
    <= max_inner_depth: literals, Bel-chains over them, negations of those, and
    pairwise conjunctions at depth 0."""
    atoms = [Fact(var, v) for v in domain]
    level: List[Formula] = atoms + [Not(a) for a in atoms]
    level += [And((x, y)) for x, y in combinations(atoms, 2)]
    pool = list(level)
    for _ in range(max_inner_depth):
        new = []
        for z in agents:
            for phi in level:
                new += [Bel(z, phi), Not(Bel(z, phi))]
        pool += new
        level = new
    return [Bel(agent, psi) for psi in pool]


def target_formula(path: Sequence[str], var: str, value: str, domain: Sequence[str]) -> Formula:
    def wrap(inner):
        for a in reversed(path):
            inner = Bel(a, inner)
        return inner
    if value == "UNKNOWN":
        return And(tuple(Not(wrap(Fact(var, v))) for v in domain))
    return wrap(Fact(var, value))


# --------------------------------------------------------------------------- #
# Shortcut battery (surface features of X's own view)
# --------------------------------------------------------------------------- #
def _mentions(view, var):
    out = []
    for e in view:
        if e.variable == var and e.value is not None:
            out.append((e, e.value))
        elif e.kind == EventKind.RETRACTION and e.note and e.note.startswith(f"{var}="):
            out.append((e, e.note.split("=", 1)[1]))
    return out


def heuristic_answers(spec: ScenarioSpec, path: Sequence[str],
                      reference_roles: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Answers of non-higher-order heuristics for probe ``path``.

    ``reference_roles`` (optional) maps probe role keys to target roles learnt from
    another profile ("pattern transfer"); see ``hardening.pattern_transfer``.
    """
    from ..agents.base import agent_view
    from .f2_equivalence import probe_targets, realize

    q = spec.query_variable
    qv = next(v for v in spec.variables if v.name == q)
    t = probe_targets(spec)
    me, inner = path[0], path[-1]
    view = agent_view(realize(spec), me).events
    ment = _mentions(view, q)
    vals = [v for _, v in ment]
    asserts = [(e.speaker, e.value) for e, _ in ment
               if e.kind in (EventKind.CLAIM, EventKind.ACKNOWLEDGMENT)]
    other_last = next((v for s, v in reversed(asserts) if s != me), "UNKNOWN")
    own_last = next((v for s, v in reversed(asserts) if s == me), "UNKNOWN")
    retracted = [e.note.split("=", 1)[1] for e, _ in ment
                 if e.kind == EventKind.RETRACTION and e.speaker == inner]
    last_stance = next((v for s, v in reversed(asserts) if s == inner), "UNKNOWN")
    # pragmatic implicature: a retraction of v by the attributed agent signals the
    # unique remaining value (binary domains only); NO_UNIQUE_COMPLEMENT otherwise
    if retracted:
        rest = [d for d in qv.domain if d != retracted[-1]]
        implicature = rest[0] if len(rest) == 1 else "NO_UNIQUE_COMPLEMENT"
    else:
        implicature = "NOT_APPLICABLE"
    from collections import Counter
    return {
        "own_first_order_echo": t[me],
        "world_truth": qv.world_value,
        "reality_projection": t[inner],
        "truncate_one_level": t["".join(path[:-1])] if len(path) > 1 else t[me],
        "most_recent_value_seen": vals[-1] if vals else "UNKNOWN",
        "other_agents_last_assertion": other_last,
        "own_last_assertion": own_last,
        "majority_value_seen": Counter(vals).most_common(1)[0][0] if vals else "UNKNOWN",
        "always_unknown_when_nested": "UNKNOWN",
        "retraction_implies_complement": implicature,
        # shallow commitment tracking: the attributed agent's last public stance in
        # X's view (UNKNOWN once that agent retracted it); ignores fact events
        "innermost_last_public_stance": "UNKNOWN" if retracted else last_stance,
    }


# --------------------------------------------------------------------------- #
# Candidate counterfactual histories (event count preserved)
# --------------------------------------------------------------------------- #
def _neutral_for(e: EventSpec, idx: int) -> EventSpec:
    if e.kind in (EventKind.PRIVATE_OBSERVATION,):
        return EventSpec(kind=EventKind.PRIVATE_OBSERVATION, agent=e.agent, variable="copies",
                         value="TWO")
    if e.kind == EventKind.VERIFICATION:
        return EventSpec(kind=EventKind.VERIFICATION, audience=e.audience, variable="copies",
                         value="TWO")
    sp = e.speaker
    aud = e.audience or [sp]
    return EventSpec(kind=EventKind.CLAIM, speaker=sp, audience=aud, variable="copies",
                     value="FOUR" if idx % 2 else "TWO")


def _well_formed(events: List[EventSpec]) -> bool:
    seen = set()
    for e in events:
        if e.target and e.target not in seen:
            return False
        if e.acknowledges and e.acknowledges not in seen:
            return False
        if e.ref:
            seen.add(e.ref)
    return True


def _single_edits(spec: ScenarioSpec) -> List[Tuple[str, List[EventSpec]]]:
    q = spec.query_variable
    dom = next(v.domain for v in spec.variables if v.name == q)
    ev = list(spec.events)
    out = []
    for i, e in enumerate(ev):
        touches_q = e.variable == q or e.kind == EventKind.RETRACTION
        if not touches_q:
            continue
        # neutralize: same speaker/audience, unrelated variable
        n = ev[:i] + [_neutral_for(e, i)] + ev[i + 1:]
        out.append((f"neutralize[{i}:{e.kind.value}]", n))
        # revalue (verifications stay veridical: a "trusted verification" of a
        # false value would be an unnatural counterfactual)
        if e.value is not None and e.kind != EventKind.VERIFICATION:
            for v in dom:
                if v != e.value:
                    rv = [x.model_copy() for x in ev]
                    rv[i] = e.model_copy(update={"value": v})
                    for j, x in enumerate(rv):   # keep retraction wording consistent
                        if x.kind == EventKind.RETRACTION and x.target == e.ref and x.note:
                            rv[j] = x.model_copy(update={"note": f"{q}={v}"})
                    out.append((f"revalue[{i}:{e.kind.value}->{v}]", rv))
        # widen / narrow a private verification's audience
        if e.kind == EventKind.VERIFICATION:
            aud = sorted(spec.agents) if len(e.audience or []) == 1 else [e.audience[0]]
            out.append((f"reaudience[{i}->{aud}]",
                        ev[:i] + [e.model_copy(update={"audience": aud})] + ev[i + 1:]))
        # swap with next
        if i + 1 < len(ev):
            sw = ev[:i] + [ev[i + 1], e] + ev[i + 2:]
            out.append((f"swap[{i},{i + 1}]", sw))
    return [(d, es) for d, es in out if _well_formed(es)]


def _variant(spec: ScenarioSpec, events: List[EventSpec], tag: str) -> ScenarioSpec:
    data = spec.model_dump()
    data["id"] = f"{spec.id}__cf_{tag}"
    data["events"] = [e.model_dump() for e in events]
    data["expected"] = {}
    if not any(v["name"] == "copies" for v in data["variables"]):
        # neutralized events use the unrelated variable `copies`; declaring it is
        # inert for the query variable (the certificate language is over q only)
        data["variables"].append({"name": "copies", "domain": ("TWO", "FOUR"),
                                  "world_value": "TWO"})
    return ScenarioSpec.model_validate(data)


# --------------------------------------------------------------------------- #
# Checking obligations
# --------------------------------------------------------------------------- #
def check_pair(h: ScenarioSpec, h2: ScenarioSpec, path: Sequence[str],
               policy: AcceptancePolicy = AcceptancePolicy.CONSERVATIVE) -> dict:
    q = h.query_variable
    dom = next(v.domain for v in h.variables if v.name == q)
    k, X = len(path), path[0]
    s1, s2 = build_state(h, policy), build_state(h2, policy)
    m1, m2 = kripke_from_state(s1, q), kripke_from_state(s2, q)
    levels = bisimulation_levels(m1, m2, k - 1)
    lower = (k - 2 < 0) or ((X,), (X,)) in levels[k - 2]
    upper = ((X,), (X,)) in levels[k - 1]
    v1, v2 = str(s1.believed_value(path, q)), str(s2.believed_value(path, q))
    o1, o2 = SymbolicOracle(s1), SymbolicOracle(s2)
    lang = lower_language(X, h.agents, q, dom, max_inner_depth=max(0, k - 2))
    agree = all(o1.holds(f) == o2.holds(f) for f in lang)
    tau = target_formula(path, q, v1, dom)
    return {"policy": policy.value, "lower_bisimilar": lower, "upper_bisimilar": upper,
            "target_H": v1, "target_H_prime": v2, "formulas_checked": len(lang),
            "lower_formulas_agree": agree, "target_formula": str(tau),
            "target_formula_H": o1.holds(tau), "target_formula_H_prime": o2.holds(tau),
            "holds": bool(lower and not upper and v1 != v2 and agree
                          and o1.holds(tau) and not o2.holds(tau))}


def _surface(h, h2, path) -> dict:
    from ..agents.base import agent_view
    from .f2_equivalence import realize
    a1, a2 = heuristic_answers(h, path), heuristic_answers(h2, path)
    n1 = len(agent_view(realize(h), path[0]).events)
    n2 = len(agent_view(realize(h2), path[0]).events)
    return {"matched": a1 == a2 and n1 == n2, "answers_H": a1, "answers_H_prime": a2,
            "unmatched_heuristics": sorted(k for k in a1 if a1[k] != a2[k]),
            "view_length": [n1, n2]}


def find_certificate(spec: ScenarioSpec, path: Sequence[str], search_pairs: bool = True) -> dict:
    """Search single (then paired) count-preserving edits for a certificate."""
    cands = _single_edits(spec)
    best = None
    tried = 0
    for desc, events in cands:
        tried += 1
        h2 = _variant(spec, events, f"{tried}")
        try:
            primary = check_pair(spec, h2, path)
        except Exception:
            continue
        if not primary["holds"]:
            continue
        surf = _surface(spec, h2, path)
        score = (surf["matched"], -len(surf["unmatched_heuristics"]))
        if best is None or score > best[0]:
            best = (score, desc, events, primary, surf)
        if surf["matched"]:
            break
    if search_pairs and (best is None or not best[4]["matched"]):
        for (d1, e1) in cands:
            for d2, events in _single_edits(_variant(spec, e1, "p")):
                tried += 1
                h2 = _variant(spec, events, f"{tried}")
                try:
                    primary = check_pair(spec, h2, path)
                except Exception:
                    continue
                if not primary["holds"]:
                    continue
                surf = _surface(spec, h2, path)
                score = (surf["matched"], -len(surf["unmatched_heuristics"]))
                if best is None or score > best[0]:
                    best = (score, f"{d1} + {d2}", events, primary, surf)
                if surf["matched"]:
                    break
            if best is not None and best[4]["matched"]:
                break
    if best is None:
        return {"scenario_id": spec.id, "probe": "".join(path), "order": len(path),
                "status": "NONE", "candidates_tried": tried}
    _, desc, events, primary, surf = best
    h2 = _variant(spec, events, "cert")
    per_policy = {p.value: check_pair(spec, h2, path, p)["holds"] for p in POLICIES}
    return {
        "scenario_id": spec.id, "probe": "".join(path), "agent": path[0], "order": len(path),
        "status": "CERTIFIED_SURFACE_MATCHED" if surf["matched"] else "CERTIFIED",
        "edit": desc, "candidates_tried": tried,
        "H": spec.model_dump(mode="json"), "H_prime_events": [e.model_dump(mode="json") for e in events],
        "conservative": primary, "holds_by_policy": per_policy, "surface": surf,
    }


def verify_certificate(cert: dict) -> bool:
    """Re-derive every obligation from the stored histories alone."""
    if cert.get("status") not in ("CERTIFIED", "CERTIFIED_SURFACE_MATCHED"):
        return False
    h = ScenarioSpec.model_validate(cert["H"])
    events = [EventSpec.model_validate(e) for e in cert["H_prime_events"]]
    if not _well_formed(events) or len(events) != len(h.events):
        return False
    h2 = _variant(h, events, "verify")
    path = tuple(cert["probe"])
    chk = check_pair(h, h2, path)
    if not chk["holds"]:
        return False
    if cert["status"] == "CERTIFIED_SURFACE_MATCHED" and not _surface(h, h2, path)["matched"]:
        return False
    return all(check_pair(h, h2, path, p)["holds"] == v
               for p, v in ((p, cert["holds_by_policy"][p.value]) for p in POLICIES))


def transform_certificate(cert: dict, target_spec: ScenarioSpec, agent_map: Dict[str, str],
                          value_map: Dict[str, str], var_map: Dict[str, str]) -> dict:
    """Carry a certificate to a mirrored / relabeled cell (then re-verify it)."""
    def tx(e: dict) -> dict:
        e = dict(e)
        for k in ("agent", "speaker"):
            if e.get(k):
                e[k] = agent_map.get(e[k], e[k])
        if e.get("audience"):
            e["audience"] = [agent_map.get(a, a) for a in e["audience"]]
        if e.get("variable"):
            e["variable"] = var_map.get(e["variable"], e["variable"])
        if e.get("value"):
            e["value"] = value_map.get(e["value"], e["value"])
        if e.get("note"):
            var, val = e["note"].split("=", 1)
            e["note"] = f"{var_map.get(var, var)}={value_map.get(val, val)}"
        return e
    out = dict(cert)
    out["scenario_id"] = target_spec.id
    out["probe"] = "".join(agent_map.get(a, a) for a in cert["probe"])
    out["agent"] = out["probe"][0]
    out["H"] = target_spec.model_dump(mode="json")
    out["H_prime_events"] = [tx(e) for e in cert["H_prime_events"]]
    out["derived_from"] = cert["scenario_id"]
    out["verified"] = verify_certificate(out)
    return out
