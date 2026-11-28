"""Baseline solvers for F2-HO-R probes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Sequence

from .model import UNKNOWN, Obs, Probe, System
from .protocol import Item, VARS, build_system


def latest_message(local: Sequence[Obs], probe: Probe, **_) -> str:
    vals = [o.value for o in local if o.value is not None]
    return vals[-1] if vals else UNKNOWN


def flat_commitment(local: Sequence[Obs], probe: Probe, **_) -> str:
    z = probe.ops[-1][1]
    stance = UNKNOWN
    for o in local:
        if o.author == z and o.act in ("assert", "report"):
            stance = o.value
        elif o.author == z and o.act == "retract":
            stance = UNKNOWN
    return stance


@dataclass(frozen=True)
class _Ev:
    kind: str                 # read | verify | msg | notice
    author: Optional[str]
    seen_by: FrozenSet[str]
    value: Optional[str]
    act: Optional[str]


def _events_from_local(me: str, other: str, local: Sequence[Obs],
                       pessimistic: bool = False) -> List[_Ev]:
    out = []
    local = list(local)
    for idx, o in enumerate(local):
        if pessimistic and o.kind == "sent" and o.act in ("assert", "retract", "report"):
            acked = any(x.kind == "recv" and x.act == "ack" for x in local[idx + 1: idx + 2])
            out.append(_Ev("msg", o.author, frozenset({me, other} if acked else {me}), o.value, o.act))
            continue
        if o.kind in ("read", "verify"):
            out.append(_Ev(o.kind, me, frozenset({me}), o.value, o.act))
        elif o.kind in ("sent", "recv") and o.act in ("assert", "retract", "report"):
            out.append(_Ev("msg", o.author, frozenset({me, other}), o.value, o.act))
        elif o.kind == "notice":
            out.append(_Ev("notice", None, frozenset({me, other}), o.value, None))
    return out


def _first_order(events: Sequence[_Ev], z: str) -> str:
    """A simple first-order rule over the events z (is modelled to have) seen"""
    seen = [e for e in events if z in e.seen_by]
    for e in reversed(seen):
        if e.kind == "verify" and e.author == z:
            return e.value
    retracted = {e.value for e in seen if e.act == "retract"}
    for e in reversed(seen):
        if e.kind == "msg" and e.act == "report":
            return e.value
    plain = [e for e in seen if (e.kind == "read" or (e.kind == "msg" and e.act == "assert"))
             and e.value not in retracted]
    return plain[-1].value if plain else UNKNOWN


def recursive_perspective(local: Sequence[Obs], probe: Probe, *, me: str, other: str,
                          pessimistic: bool = False, **_) -> str:
    """Optimistic (default)"""
    events = _events_from_local(me, other, local, pessimistic=pessimistic)
    view = events
    agents = [a for _, a in probe.ops]
    for z in agents[1:]:
        view = [e for e in view if z in e.seen_by]   # z's view, as modelled
    return _first_order(view, agents[-1])


def first_order_tracking(sys: System, i: int, probe: Probe) -> str:
    z = probe.ops[-1][1]
    return sys.value(i, (("B", z),))


def legacy_translation(item: Item):
    """The ACTUAL run as a legacy scenario"""
    from ..formal.events import EventKind as K
    from ..scenarios.schema import EventSpec, ScenarioSpec, VariableSpec
    from .protocol import DOMAINS, TRUTH

    sys, i = build_system(item)
    run = sys.runs[i]
    h = dict(run.hidden)
    s, r, q = item.source, item.recipient, VARS[item.para]
    ev: List[EventSpec] = []

    def claim(sp, rc, v, delivered, ref=None):
        aud = [sp, rc] if delivered else [sp]
        ev.append(EventSpec(kind=K.CLAIM, speaker=sp, audience=aud, variable=q, value=v, ref=ref))

    def ack(sp, rc, delivered, of):
        ev.append(EventSpec(kind=K.ACKNOWLEDGMENT, speaker=sp, audience=[sp, rc] if delivered else [sp],
                            variable=q, value=h["ra"], acknowledges=of))

    def mis():
        ev.append(EventSpec(kind=K.PRIVATE_OBSERVATION, agent=s, variable=q, value=h["ra"]))
        claim(s, r, h["ra"], h["d1"], ref="m1")
        if h["d1"]:
            ack(r, s, h["e1"], "m1")

    def cor():
        if h["cs"]:
            ev.append(EventSpec(kind=K.VERIFICATION, audience=[s], variable=q, value=h["loc"]))
        if h["cs"] and h["ra"] != h["loc"]:
            if item.correction == "value":
                claim(s, r, h["loc"], h["d2"])
            else:
                ev.append(EventSpec(kind=K.RETRACTION, speaker=s, audience=[s, r] if h["d2"] else [s],
                                    target="m1"))

    def rcp():
        if h["cr"]:
            ev.append(EventSpec(kind=K.VERIFICATION, audience=[r], variable=q, value=h["loc"]))
            if item.reports:
                claim(r, s, h["loc"], h["d3"])

    for blk in {"a": (mis, cor, rcp), "b": (mis, cor, rcp), "r": (mis, cor, rcp)}[item.layout[0]]:   # H8 padded layouts a<k>/b<k>
        blk()
    return ScenarioSpec(id=f"legacy__{item.item_id}", title="legacy translation", variables=[
        VariableSpec(name=q, domain=DOMAINS[item.para], world_value=TRUTH[item.para])],
        events=ev, query_variable=q)


def legacy_answers(item: Item, probe: Probe) -> Dict[str, str]:
    from ..eval.commitment_solver import commitment_answer
    spec = legacy_translation(item)
    path = tuple(a for _, a in probe.ops)
    st = spec.build_state()
    oracle = str(st.believed_value(path, spec.query_variable))
    book = commitment_answer(spec, path, spec.query_variable) if len(path) > 1 else oracle
    return {"legacy_oracle": oracle, "legacy_bookkeeping": book}


BASELINES = ("always_unknown", "world_truth", "latest_message", "flat_commitment",
             "legacy_bookkeeping", "legacy_oracle", "first_order_tracking",
             "recursive_perspective", "recursive_pessimistic", "skeptical_composite",
             "epistemic_oracle")


def all_answers(item: Item, probe: Probe, sys: Optional[System] = None,
                i: Optional[int] = None) -> Dict[str, str]:
    if sys is None:
        sys, i = build_system(item)
    me = probe.agent
    other = "B" if me == "A" else "A"
    local = sys.runs[i].local(me)
    rec = recursive_perspective(local, probe, me=me, other=other)
    out = {
        "always_unknown": UNKNOWN,
        "world_truth": sys.runs[i].fact(sys.var),
        "latest_message": latest_message(local, probe),
        "flat_commitment": flat_commitment(local, probe),
        "first_order_tracking": first_order_tracking(sys, i, probe),
        "recursive_perspective": rec,
        "recursive_pessimistic": recursive_perspective(local, probe, me=me, other=other,
                                                       pessimistic=True),
        "skeptical_composite": UNKNOWN if probe.kind == "knowledge" else rec,
        "epistemic_oracle": sys.value(i, probe.ops),
    }
    out.update(legacy_answers(item, probe))
    return out
