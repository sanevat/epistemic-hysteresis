"""H3 protocol: the F2-HO-R dyadic game with REORDERABLE update blocks and an
optional public RESET of the query variable (noncommutativity of epistemic
updates; docs/h3_experiment_protocol.md).

This module is NEW and self-contained. It does not modify the frozen protocol
(``rich/protocol.py``), the oracle (``rich/model.py``), the renderer
(``rich/render.py``) or any PAER version; it reuses ``model.System`` (the
interpreted-system semantics with Spohn plausibility) unchanged.

Blocks (atomic; each block's events are contiguous):
  M  s reads the display and sends the reading m1 to r; r replies "received"
  C  s's verification and, if the verified value differs from the reading it
     sent, its correction m2 with the acknowledgment regime of the item
     (none | delivery | mutual)
  R  r's verification and, with reports, its report m3 to s; s replies
  X  RESET (public, reliable): the query variable is re-drawn uniformly at
     random, independently of its earlier value (it may stay the same).
     Readings and verifications BEFORE the reset are about the earlier value
     ``loc0``; after it, about the current value ``loc`` (the fact queried).
A history is an ORDER of these blocks (M before C: a correction refers to an
earlier reading), followed by ``tail`` public notices (the last observation is
always an inert public notice, so the final message position carries no
information).

Order is common knowledge (part of the stated setting is that the agents see
their observations in order; the RESET notice is seen by both), so the oracle
computes, for each order, exactly what is justified. Two orders of the same
blocks are COMMUTATIVE for an item iff the actual runs are bisimilar (and every
probe has the same target); NONCOMMUTATIVE iff some probe target differs.

Without a reset (``reset=False``) and with the frozen block order, the system
is IDENTICAL to ``protocol.build_system`` (same runs, kappas and observation
texts; checked in tests/test_h3.py) -- the H3 game is a conservative extension.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import product
from typing import Dict, List, Optional, Tuple

from .model import Obs, Probe, Run, System
from . import protocol as P

# H3 surfaces (additive; never shown to any model before H3).
DOMAINS = {"t11": ("BASALT", "FLINT", "SHALE"), "t12": ("IVORY", "OCHRE", "UMBER"),
           "t13": ("ALDER", "HAZEL", "ROWAN"), "t14": ("CORAL", "PEARL", "SHELL")}
TRUTH = {"t11": "FLINT", "t12": "UMBER", "t13": "ROWAN", "t14": "CORAL"}
WRONG = {"t11": "SHALE", "t12": "IVORY", "t13": "ALDER", "t14": "PEARL"}
VARS = {"t11": "bin", "t12": "tag", "t13": "gate", "t14": "pier"}
# the frozen surfaces are also available (only for the conservative-extension check)
for _k in P.DOMAINS:
    DOMAINS.setdefault(_k, P.DOMAINS[_k])
    TRUTH.setdefault(_k, P.TRUTH[_k])
    WRONG.setdefault(_k, P.WRONG[_k])
    VARS.setdefault(_k, P.VARS[_k])

TAIL_NOTICES = ("the shift ends at SIX", "the log is kept in folder 9", "the lift is out of service")
FILL_NOTICES = P.NOTICES                     # block F (frozen filler texts; conservative-extension check only)
EVIDENCE = ("M", "C", "R")
FROZEN_ORDER = {"a": "MCFR", "b": "MFCR", "r": "FMCR"}


@dataclass(frozen=True)
class H3Item:
    item_id: str
    source: str = "A"
    order: str = "MCRX"             # block order over M C R X (and F); M before C
    reset: bool = True              # include the RESET block X (must occur in order iff True)
    tail: int = 2                   # trailing inert public notices
    correction: str = "value"       # value | retract
    reports: bool = True
    report_kind: str = "value"      # value | flag
    para: str = "t11"
    actual: Tuple[Tuple[str, object], ...] = ()
    plausibility: str = "default"
    ack: str = "delivery"           # none | delivery | mutual
    presume: Tuple[Tuple[str, object], ...] = ()

    @property
    def recipient(self) -> str:
        return "B" if self.source == "A" else "A"

    @property
    def layout(self) -> str:
        """Used as a cache key by frozen helpers (``selection.certifiable``): it must
        identify the order, the reset and the tail."""
        return f"h3:{self.order}:{int(self.reset)}:{self.tail}"

    def with_(self, **kw) -> "H3Item":
        return replace(self, **kw)

    def validate(self) -> None:
        o = self.order
        assert sorted(o.replace("F", "")) == sorted("CMR" + ("X" if self.reset else "")), o
        assert o.index("M") < o.index("C"), o
        assert o.count("F") <= 1 and self.tail <= len(TAIL_NOTICES)


HIDDEN = ("loc", "loc0", "ra", "d1", "e1", "cs", "d2", "e2", "cr", "d3", "e3")


def _before_reset(item: H3Item, blk: str) -> bool:
    return item.reset and item.order.index(blk) < item.order.index("X")


def _value_at(h, item: H3Item, blk: str):
    return h["loc0"] if _before_reset(item, blk) else h["loc"]


def _loc0_relevant(item: H3Item) -> bool:
    return item.reset and any(_before_reset(item, b) for b in EVIDENCE)


def _sends_m2(h, item: H3Item) -> bool:
    return bool(h["cs"]) and _value_at(h, item, "C") != h["ra"]


def _canonical(h: Dict[str, object], item: H3Item) -> Dict[str, object]:
    h = dict(h)
    if not _loc0_relevant(item):
        h["loc0"] = h["loc"]
    if not h["d1"]:
        h["e1"] = 1
    s2 = _sends_m2(h, item)
    if not s2:
        h["d2"] = 1
    if not (s2 and h["d2"]) or item.ack == "none":
        h["e2"] = 1
    if "f2" in h and not (s2 and h["d2"] and h["e2"]):
        h["f2"] = 1
    if not (item.reports and h["cr"]):
        h["d3"] = 1
    if not (item.reports and h["cr"] and h["d3"]):
        h["e3"] = 1
    return h


def _kappa(h, item: H3Item) -> int:
    c = P.PLAUSIBILITY[item.plausibility]
    k = c["misread"] * (h["ra"] != _value_at(h, item, "M"))
    s2 = _sends_m2(h, item)
    losses = (not h["d1"]) + (h["d1"] and not h["e1"])
    losses += (s2 and not h["d2"])
    if item.ack != "none":
        losses += (s2 and h["d2"] and not h["e2"])
    if item.ack == "mutual":
        losses += (s2 and h["d2"] and h["e2"] and not h["f2"])
    rep = item.reports and h["cr"]
    losses += (rep and not h["d3"]) + (rep and h["d3"] and not h["e3"])
    k += sum(1 for var, val in item.presume if h.get(var, val) != val)
    return k + c["loss"] * int(losses)


def _observations(h, item: H3Item) -> Dict[str, List[Obs]]:
    s, r, q = item.source, item.recipient, VARS[item.para]
    o: Dict[str, List[Obs]] = {s: [], r: []}

    def both(text):
        for a in (s, r):
            o[a].append(Obs("notice", f"Notice (seen by both): {text}."))

    def block_M():
        o[s].append(Obs("read", f"You read the display: {q}={h['ra']}.", h["ra"], s, "assert"))
        o[s].append(Obs("sent", f"You sent Agent {r}: \"{q}={h['ra']}\".", h["ra"], s, "assert"))
        if h["d1"]:
            o[r].append(Obs("recv", f"Agent {s} sent you: \"{q}={h['ra']}\".", h["ra"], s, "assert"))
            o[r].append(Obs("reply", f"You replied to Agent {s}: \"received\".", None, r, "ack"))
            if h["e1"]:
                o[s].append(Obs("recv", f"Agent {r} replied: \"received\" (to your message "
                                        f"\"{q}={h['ra']}\").", None, r, "ack"))

    def block_C():
        v = _value_at(h, item, "C")
        if h["cs"]:
            o[s].append(Obs("verify", f"You performed a verification: {q}={v}.", v, None, None))
        if _sends_m2(h, item):
            if item.correction == "value":
                msg, val, act = f"Correction: {q}={v}.", v, "assert"
            elif item.reset:
                msg, val, act = f"Correction: my earlier reading {q}={h['ra']} no longer holds.", h["ra"], "retract"
            else:
                msg, val, act = f"Correction: my earlier reading {q}={h['ra']} was wrong.", h["ra"], "retract"
            o[s].append(Obs("sent", f"You sent Agent {r}: \"{msg}\"", val, s, act))
            if h["d2"]:
                o[r].append(Obs("recv", f"Agent {s} sent you: \"{msg}\"", val, s, act))
                if item.ack == "none":
                    return
                o[r].append(Obs("reply", f"You replied to Agent {s}: \"received\".", None, r, "ack"))
                if h["e2"]:
                    o[s].append(Obs("recv", f"Agent {r} replied: \"received\" (to your correction).",
                                    None, r, "ack"))
                    if item.ack == "mutual":
                        conf = "Got your 'received' for my correction."
                        o[s].append(Obs("sent", f"You sent Agent {r}: \"{conf}\"", None, s, "ack2"))
                        if h["f2"]:
                            o[r].append(Obs("recv", f"Agent {s} sent you: \"{conf}\"", None, s, "ack2"))

    def block_R():
        v = _value_at(h, item, "R")
        if h["cr"]:
            o[r].append(Obs("verify", f"You performed a verification: {q}={v}.", v, None, None))
            if item.reports:
                if item.report_kind == "flag":
                    msg, val, act = "I have verified it myself.", None, "report_flag"
                else:
                    msg, val, act = f"I verified: {q}={v}.", v, "report"
                o[r].append(Obs("sent", f"You sent Agent {s}: \"{msg}\"", val, r, act))
                if h["d3"]:
                    o[s].append(Obs("recv", f"Agent {r} sent you: \"{msg}\"", val, r, act))
                    o[s].append(Obs("reply", f"You replied to Agent {r}: \"received\".", None, s, "ack"))
                    if h["e3"]:
                        o[r].append(Obs("recv", f"Agent {s} replied: \"received\" (to your report).",
                                        None, s, "ack"))

    def block_X():
        both(f"RESET -- {q} was re-drawn at random (it may or may not have changed)")

    def block_F():
        for n in FILL_NOTICES:
            both(n)

    blocks = {"M": block_M, "C": block_C, "R": block_R, "X": block_X, "F": block_F}
    for b in item.order:
        blocks[b]()
    for n in TAIL_NOTICES[:item.tail]:
        both(n)
    return o


@lru_cache(maxsize=4096)
def build_system(item: H3Item) -> Tuple[System, int]:
    """All runs of the H3 protocol variant and the index of the actual run."""
    item.validate()
    D = DOMAINS[item.para]
    runs = {}
    f2s = (0, 1) if item.ack == "mutual" else (None,)
    loc0s = D if _loc0_relevant(item) else (None,)
    for loc, loc0, ra, d1, e1, cs, d2, e2, cr, d3, e3, f2 in product(D, loc0s, D, *([(0, 1)] * 8), f2s):
        h = dict(loc=loc, loc0=loc if loc0 is None else loc0, ra=ra, d1=d1, e1=e1, cs=cs, d2=d2, e2=e2,
                 cr=cr, d3=d3, e3=e3)
        if f2 is not None:
            h["f2"] = f2
        h = _canonical(h, item)
        key = tuple(sorted(h.items()))
        if key in runs:
            continue
        obs = _observations(h, item)
        runs[key] = Run(hidden=key, kappa=_kappa(h, item), facts=((VARS[item.para], h["loc"]),),
                        obs=tuple((a, tuple(x)) for a, x in sorted(obs.items())))
    sys = System(list(runs.values()), ("A", "B"), VARS[item.para], D)
    base = dict(loc=TRUTH[item.para], loc0=TRUTH[item.para], ra=WRONG[item.para], d1=1, e1=1, cs=1,
                d2=1, e2=1, cr=1, d3=1, e3=1)
    if item.ack == "mutual":
        base["f2"] = 1
    actual = _canonical({**base, **dict(item.actual)}, item)
    return sys, sys._index[tuple(sorted(actual.items()))]


def protocol_rules(item: H3Item) -> str:
    """The stated setting. Without a reset it is the frozen text (``protocol.protocol_rules``)."""
    if not item.reset:
        return P.protocol_rules(_frozen_twin(item))
    s, r, q = item.source, item.recipient, VARS[item.para]
    dom = ", ".join(DOMAINS[item.para])
    cor = ("a correction stating the verified value" if item.correction == "value"
           else "a correction saying only that its earlier reading no longer holds")
    lines = [
        f"Setting (known to both agents): Agents {s} and {r} must determine the current value of {q}, which is "
        f"one of {dom}.",
        f"- Agent {s} reads a display once and sends the reading to Agent {r}. Readings are usually "
        "correct but occasionally mistaken.",
        "- Messages between the agents are usually delivered but are occasionally lost. Whoever "
        "receives a message immediately replies \"received\"; replies can also be lost. A sender "
        "learns that a message arrived only from such a reply.",
        "- Each agent may or may not perform a verification; both are equally normal. A "
        "verification is always correct about the value at that moment, and only the agent who "
        "performs it sees the result.",
        f"- If Agent {s} verifies and finds that {q} differs from the reading it sent, it sends Agent {r} "
        f"{cor}.",
        f"- At one moment a RESET happens, announced by a notice seen by both: {q} is re-drawn at random "
        f"(each of {dom} equally likely, independently of its earlier value; it may stay the same). "
        "Readings, verifications and messages from before the RESET are about the earlier value.",
        "- Everything happens in the order in which it is listed in each agent's observations; both "
        "agents know this order rule.",
    ]
    if item.ack == "none":
        lines.append("- Exception: a correction is NOT answered with \"received\", so its sender never "
                     "learns whether it arrived.")
    elif item.ack == "mutual":
        lines.append(f"- When Agent {s} gets the \"received\" reply to its correction, it confirms it by "
                     f"sending Agent {r} \"Got your 'received' for my correction.\" This confirmation "
                     "can also be lost and is not itself answered.")
    if item.reports and item.report_kind == "flag":
        lines.append(f"- If Agent {r} verifies, it tells Agent {s} that it has verified (without "
                     "stating the value).")
    elif item.reports:
        lines.append(f"- If Agent {r} verifies, it sends Agent {s} a message reporting the verified value.")
    lines.append("- Notices marked \"seen by both\" are reliably seen by both agents.")
    lines.append("Meaning of the questions: \"believe\" = what holds in every explanation of the "
                 "evidence that involves the fewest unusual failures (misreadings, lost messages); "
                 "\"know\" = certain, allowing for any such failures.")
    return "\n".join(lines)


def _frozen_twin(item: H3Item) -> P.Item:
    """The frozen ``protocol.Item`` with the same variant (only for reset-free items)."""
    inv = {v: k for k, v in FROZEN_ORDER.items()}
    return P.Item(item.item_id, source=item.source, layout=inv.get(item.order, "a"), correction=item.correction,
                  reports=item.reports, report_kind=item.report_kind, para=item.para,
                  actual=tuple((k, v) for k, v in item.actual if k not in ("loc0",)),
                  plausibility=item.plausibility, ack=item.ack, presume=item.presume)


# --------------------------------------------------------------------------- #
# Rendering (same structure as the frozen renderer: header, rules, observations,
# question, answer line; ``render.render_prompt`` is not used because it reads
# the frozen protocol's rules and domains)
# --------------------------------------------------------------------------- #
HEADER = "You are Agent {me}. Reason only from the setting and your own observations below."


def question(item: H3Item, probe: Probe) -> str:
    q = VARS[item.para]
    me = probe.agent
    names = [a for _, a in probe.ops]
    chain = ""
    for a in names[1:]:
        chain += " that you believe" if a == me else f" that Agent {a} believes"
    if len(names) == 1:
        return f"What do you believe about the current value of {q}?"
    return f"What do you believe{chain} about the current value of {q}?"


def render_prompt(item: H3Item, local, probe: Probe) -> str:
    me = probe.agent
    dom = DOMAINS[item.para]
    lines = [HEADER.format(me=me), "", protocol_rules(item), "", "Your observations, in order:"]
    lines += [f"  {k}. {o.text}" for k, o in enumerate(local, 1)] or ["  (none)"]
    lines += ["", question(item, probe),
              f"Answer with exactly one of: {', '.join(dom)}, or UNKNOWN if no single value is "
              "justified. Put the answer on the last line as 'ANSWER: <value>'."]
    return "\n".join(lines)


def render_method(method: str, item: H3Item, local, probe: Probe) -> str:
    """S0 = ``render_prompt``. PAER = the FROZEN PAER v1.0 block (``paer.method_block``,
    called unchanged) inserted between the observations and the question, exactly
    as ``paer.render_method`` does for the frozen protocol."""
    base = render_prompt(item, local, probe)
    if method == "S0":
        return base
    from . import paer
    if method not in ("PAER", "A1"):
        raise ValueError(f"H3 method {method!r} is not part of the design")
    block = paer.method_block(method, item, local, probe)
    q = question(item, probe)
    head, sep, tail = base.rpartition("\n\n" + q)
    assert sep, "question not found"
    return head + "\n\n" + block + sep + tail
