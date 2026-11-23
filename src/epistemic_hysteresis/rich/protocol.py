"""The F2-HO-R protocol: a dyadic misreading-and-correction game over an
unreliable channel. It is common knowledge, so both agents (and the oracle)
reason over the same set of possible runs.

Agents: s (source; reads a display) and r (recipient). Query variable ``loc``
has a THREE-valued domain. Hidden variables of a run:

    loc        true value (uniform: kappa 0 for each)
    ra         s's reading; kappa +1 if ra != loc  (misreading)
    d1         s -> r message m1 "loc=ra" delivered?      (lost: kappa +1)
    e1         r's reply "received" to m1 delivered?        (lost: kappa +1)
    cs         did s verify? (kappa 0 either way: both normal)
    d2         s's correction m2 delivered?  (sent iff cs and ra != loc)
    e2         r's reply to m2 delivered?
    cr         did r verify? (kappa 0 either way)
    d3         r's report m3 "I verified loc=v" delivered? (sent iff cr and the
               protocol variant has reports)
    e3         s's reply "received" to m3 delivered?

Protocol rules (common knowledge, stated in every prompt):
  * every received message is answered at once with "received", and replies
    can be lost too; a sender learns of delivery only through a reply;
  * a verification is always correct and private to the verifier;
  * if s verifies and its reading was wrong it sends a correction: with
    correction="value" the correction states the verified value; with
    correction="retract" it only says the earlier reading was wrong;
  * with reports=True, an agent r that verifies tells s what it found
    (report_kind="value") or only THAT it verified (report_kind="flag"; this
    keeps r's beliefs about s independent of s's beliefs about loc, which is
    what makes depth-3 belief probes depth-bearing -- see docs/f2r_design.md);
  * notices marked "seen by both" are reliable public events (fillers).

An ITEM fixes the protocol variant, the layout (when s's verification and
correction happen relative to the filler notices) and the ACTUAL run.

H8 extension (additive; every earlier regime, layout and surface is unchanged):
  * ``ack`` = "mutual2" / "mutual3" -- a CONFIRMATION CHAIN of length C = 2 / 3:
    as "mutual", and each confirmation is confirmed in turn by its receiver
    (f3: r -> s "Got your confirmation."; f4: s -> r "Got your confirmation of my
    confirmation."). Every confirmation can be lost; the last one is not answered.
    "mutual" is the chain of length 1. Each extra link adds one level of genuine
    epistemic depth (docs/h8_preregistration.md).
  * layouts "a<k>" / "b<k>" (k = 1..3): layout a / b with k extra public notices
    (prompt-length padding; epistemically inert, checked by bisimulation).
  * surfaces t7-t10: new vocabularies never shown to any model before H8.

H3/H4 extension (defaults reproduce the frozen protocol exactly):
  * ``ack`` -- acknowledgment regime of the CORRECTION m2 only:
      "delivery" (default, frozen): r answers the correction with "received" (e2);
      "none":   corrections are not answered (no e2; r's other replies unchanged);
      "mutual": as delivery, and s, on getting that reply, confirms it with
                "Got your 'received' for my correction." (f2, can be lost; the
                confirmation itself is not answered).
  * ``presume`` -- extra plausibility penalties (+1 per violated (var, value)),
    used ONLY offline to re-grade answers under an unjustified default
    presumption (error taxonomy / presumptive baselines). Never in prompts.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
from itertools import product
from typing import Dict, List, Optional, Tuple

from .model import Obs, Run, System

DOMAINS = {"t0": ("BLUE", "GREEN", "RED"), "t2": ("BIRCH", "CEDAR", "MAPLE")}
TRUTH = {"t0": "BLUE", "t2": "MAPLE"}
WRONG = {"t0": "RED", "t2": "CEDAR"}
VARS = {"t0": "loc", "t2": "room"}
NOTICES = ("the review meeting is on FRIDAY", "the report format is PDF")

# H6 surface vocabularies (additive; t0/t2 above are frozen and unchanged). Never
# shown to any model before H6. Truth / misreading positions differ from t0/t2.
DOMAINS.update({"t3": ("COPPER", "NICKEL", "ZINC"), "t4": ("GARNET", "ONYX", "TOPAZ"),
                "t5": ("DELTA", "KAPPA", "SIGMA"), "t6": ("HARBOR", "MEADOW", "SUMMIT")})
TRUTH.update({"t3": "NICKEL", "t4": "TOPAZ", "t5": "DELTA", "t6": "MEADOW"})
WRONG.update({"t3": "COPPER", "t4": "GARNET", "t5": "KAPPA", "t6": "SUMMIT"})
VARS.update({"t3": "shelf", "t4": "vault", "t5": "batch", "t6": "route"})

# H8 surfaces (additive; never shown to any model before H8).
DOMAINS.update({"t7": ("AMBER", "COBALT", "JADE"), "t8": ("FALCON", "HERON", "RAVEN"),
                "t9": ("LIMA", "OSLO", "PERTH"), "t10": ("ARGON", "BORON", "XENON")})
TRUTH.update({"t7": "COBALT", "t8": "RAVEN", "t9": "LIMA", "t10": "BORON"})
WRONG.update({"t7": "JADE", "t8": "HERON", "t9": "PERTH", "t10": "ARGON"})
VARS.update({"t7": "dock", "t8": "lane", "t9": "crate", "t10": "slot"})
# H8 padding notices (public, reliable; used only by the padded layouts a<k> / b<k>).
PAD_NOTICES = ("the backup runs on MONDAY", "the archive code is 47", "the printer is on floor 3")
# H8 confirmation chains: ack regime -> chain length C, and the texts of the links.
CHAIN = {"mutual": 1, "mutual2": 2, "mutual3": 3}
CONFIRMATIONS = ("Got your 'received' for my correction.", "Got your confirmation.",
                 "Got your confirmation of my confirmation.")


def chain_len(item: "Item") -> int:
    return CHAIN.get(item.ack, 0)

# Failure costs (plausibility). Settings for the sensitivity analysis.
PLAUSIBILITY = {
    "default": {"misread": 1, "loss": 1},     # failures are rare
    "uniform": {"misread": 0, "loss": 0},     # no defaults: belief = knowledge
    "reliable_channel": {"misread": 1, "loss": 99},  # loss practically excluded
}


@dataclass(frozen=True)
class Item:
    item_id: str
    source: str = "A"
    layout: str = "a"            # a early | b delayed | r recency (fillers first)
    correction: str = "value"    # value | retract
    reports: bool = True
    report_kind: str = "value"   # value: "I verified: loc=v" | flag: "I have verified it myself."
    para: str = "t0"
    actual: Tuple[Tuple[str, object], ...] = ()   # hidden values of the actual run
    plausibility: str = "default"
    ack: str = "delivery"        # delivery | none | mutual (acknowledgment of the correction)
    presume: Tuple[Tuple[str, object], ...] = ()   # offline re-grading only

    @property
    def recipient(self) -> str:
        return "B" if self.source == "A" else "A"

    def with_(self, **kw) -> "Item":
        return replace(self, **kw)


HIDDEN = ("loc", "ra", "d1", "e1", "cs", "d2", "e2", "cr", "d3", "e3")


def _canonical(h: Dict[str, object], item: Item) -> Optional[Dict[str, object]]:
    """Fix variables that are irrelevant in this run (so runs are unique)."""
    h = dict(h)
    if not h["d1"]:
        h["e1"] = 1
    sends_m2 = h["cs"] and h["ra"] != h["loc"]
    if not sends_m2:
        h["d2"] = 1
    if not (sends_m2 and h["d2"]) or item.ack == "none":
        h["e2"] = 1
    if "f2" in h and not (sends_m2 and h["d2"] and h["e2"]):
        h["f2"] = 1
    for j in (3, 4):                     # H8 chains: a link is sent only if the previous one arrived
        if f"f{j}" in h and not (sends_m2 and h["d2"] and h["e2"] and all(h[f"f{k}"] for k in range(2, j))):
            h[f"f{j}"] = 1
    if not (item.reports and h["cr"]):
        h["d3"] = 1
    if not (item.reports and h["cr"] and h["d3"]):
        h["e3"] = 1
    return h


def _kappa(h, item: Item) -> int:
    c = PLAUSIBILITY[item.plausibility]
    k = c["misread"] * (h["ra"] != h["loc"])
    sends_m2 = h["cs"] and h["ra"] != h["loc"]
    losses = (not h["d1"]) + (h["d1"] and not h["e1"])
    losses += (sends_m2 and not h["d2"])
    if item.ack != "none":
        losses += (sends_m2 and h["d2"] and not h["e2"])
    if item.ack == "mutual":
        losses += (sends_m2 and h["d2"] and h["e2"] and not h["f2"])
    elif item.ack in ("mutual2", "mutual3"):      # H8 confirmation chain
        prev = sends_m2 and h["d2"] and h["e2"]
        for j in range(2, chain_len(item) + 2):
            losses += (prev and not h[f"f{j}"])
            prev = prev and h[f"f{j}"]
    reports = item.reports and h["cr"]
    losses += (reports and not h["d3"]) + (reports and h["d3"] and not h["e3"])
    k += sum(1 for var, val in item.presume if h.get(var, val) != val)
    return k + c["loss"] * int(losses)


def _observations(h, item: Item) -> Dict[str, List[Obs]]:
    s, r, q = item.source, item.recipient, VARS[item.para]
    o: Dict[str, List[Obs]] = {s: [], r: []}

    def both(text):
        for a in (s, r):
            o[a].append(Obs("notice", f"Notice (seen by both): {text}."))

    def block_mis():
        o[s].append(Obs("read", f"You read the display: {q}={h['ra']}.", h["ra"], s, "assert"))
        o[s].append(Obs("sent", f"You sent Agent {r}: \"{q}={h['ra']}\".", h["ra"], s, "assert"))
        if h["d1"]:
            o[r].append(Obs("recv", f"Agent {s} sent you: \"{q}={h['ra']}\".", h["ra"], s, "assert"))
            o[r].append(Obs("reply", f"You replied to Agent {s}: \"received\".", None, r, "ack"))
            if h["e1"]:
                o[s].append(Obs("recv", f"Agent {r} replied: \"received\" (to your message "
                                        f"\"{q}={h['ra']}\").", None, r, "ack"))

    def block_cor():
        if h["cs"]:
            o[s].append(Obs("verify", f"You performed a verification: {q}={h['loc']}.",
                            h["loc"], None, None))
        if h["cs"] and h["ra"] != h["loc"]:
            if item.correction == "value":
                msg, val, act = f"Correction: {q}={h['loc']}.", h["loc"], "assert"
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
                    elif item.ack in ("mutual2", "mutual3"):     # H8 confirmation chain
                        for j in range(2, chain_len(item) + 2):
                            snd, rcv = (s, r) if j % 2 == 0 else (r, s)
                            conf = CONFIRMATIONS[j - 2]
                            o[snd].append(Obs("sent", f"You sent Agent {rcv}: \"{conf}\"", None, snd, f"ack{j}"))
                            if not h[f"f{j}"]:
                                break
                            o[rcv].append(Obs("recv", f"Agent {snd} sent you: \"{conf}\"", None, snd, f"ack{j}"))

    def block_rcp():
        if h["cr"]:
            o[r].append(Obs("verify", f"You performed a verification: {q}={h['loc']}.",
                            h["loc"], None, None))
            if item.reports:
                if item.report_kind == "flag":   # says THAT r verified, not the value
                    msg, val, act = "I have verified it myself.", None, "report_flag"
                else:
                    msg, val, act = f"I verified: {q}={h['loc']}.", h["loc"], "report"
                o[r].append(Obs("sent", f"You sent Agent {s}: \"{msg}\"", val, r, act))
                if h["d3"]:
                    o[s].append(Obs("recv", f"Agent {r} sent you: \"{msg}\"", val, r, act))
                    o[s].append(Obs("reply", f"You replied to Agent {r}: \"received\".", None, s, "ack"))
                    if h["e3"]:
                        o[r].append(Obs("recv", f"Agent {s} replied: \"received\" (to your report).",
                                        None, s, "ack"))

    pad = int(item.layout[1:] or 0)       # H8 padded layouts a<k> / b<k>; frozen layouts have pad 0

    def block_fill():
        for n in NOTICES + PAD_NOTICES[:pad]:
            both(n)

    order = {"a": (block_mis, block_cor, block_fill, block_rcp),
             "b": (block_mis, block_fill, block_cor, block_rcp),
             "r": (block_fill, block_mis, block_cor, block_rcp)}[item.layout[0]]
    for blk in order:
        blk()
    return o


@lru_cache(maxsize=1024)
def build_system(item: Item) -> Tuple[System, int]:
    """All runs of the protocol variant, and the index of the actual run.
    Memoized: ``Item`` is a frozen dataclass and systems are never mutated
    (only their internal query caches fill)."""
    D = DOMAINS[item.para]
    runs = {}
    f2s = (0, 1) if item.ack == "mutual" else (None,)
    fvars = [f"f{j}" for j in range(2, chain_len(item) + 2)] if item.ack in ("mutual2", "mutual3") else []
    for loc, ra, d1, e1, cs, d2, e2, cr, d3, e3, f2, *fx in product(D, D, *([(0, 1)] * 8), f2s,
                                                                    *([(0, 1)] * len(fvars))):
        h = dict(loc=loc, ra=ra, d1=d1, e1=e1, cs=cs, d2=d2, e2=e2, cr=cr, d3=d3, e3=e3)
        if f2 is not None:
            h["f2"] = f2
        h.update(zip(fvars, fx))
        h = _canonical(h, item)
        key = tuple(sorted(h.items()))
        if key in runs:
            continue
        obs = _observations(h, item)
        runs[key] = Run(hidden=key, kappa=_kappa(h, item), facts=((VARS[item.para], h["loc"]),),
                        obs=tuple((a, tuple(o)) for a, o in sorted(obs.items())))
    sys = System(list(runs.values()), ("A", "B"), VARS[item.para], D)
    base = dict(loc=TRUTH[item.para], ra=WRONG[item.para], d1=1, e1=1, cs=1,
                d2=1, e2=1, cr=1, d3=1, e3=1)
    if item.ack == "mutual":
        base["f2"] = 1
    for j in (range(2, chain_len(item) + 2) if item.ack in ("mutual2", "mutual3") else ()):
        base[f"f{j}"] = 1
    actual = _canonical({**base, **dict(item.actual)}, item)
    return sys, sys._index[tuple(sorted(actual.items()))]


def protocol_rules(item: Item) -> str:
    s, r, q = item.source, item.recipient, VARS[item.para]
    dom = ", ".join(DOMAINS[item.para])
    cor = ("a correction stating the verified value" if item.correction == "value"
           else "a correction saying only that its earlier reading was wrong")
    lines = [
        f"Setting (known to both agents): Agents {s} and {r} must determine {q}, which is one of {dom}.",
        f"- Agent {s} reads a display once and sends the reading to Agent {r}. Readings are usually "
        "correct but occasionally mistaken.",
        "- Messages between the agents are usually delivered but are occasionally lost. Whoever "
        "receives a message immediately replies \"received\"; replies can also be lost. A sender "
        "learns that a message arrived only from such a reply.",
        "- Each agent may or may not perform a verification; both are equally normal. A "
        "verification is always correct and only the agent who performs it sees the result.",
        f"- If Agent {s} verifies and finds its reading was wrong, it sends Agent {r} {cor}.",
    ]
    if item.ack == "none":
        lines.append("- Exception: a correction is NOT answered with \"received\", so its sender never "
                     "learns whether it arrived.")
    elif item.ack == "mutual":
        lines.append(f"- When Agent {s} gets the \"received\" reply to its correction, it confirms it by "
                     f"sending Agent {r} \"Got your 'received' for my correction.\" This confirmation "
                     "can also be lost and is not itself answered.")
    elif item.ack in ("mutual2", "mutual3"):          # H8 confirmation chain
        txt = (f"- When Agent {s} gets the \"received\" reply to its correction, it confirms it by sending "
               f"Agent {r} \"Got your 'received' for my correction.\" When Agent {r} gets that confirmation, "
               f"it confirms it in turn by sending Agent {s} \"Got your confirmation.\"")
        last = "Got your confirmation."
        if item.ack == "mutual3":
            txt += (f" When Agent {s} gets that, it sends Agent {r} \"Got your confirmation of my "
                    "confirmation.\"")
            last = "Got your confirmation of my confirmation."
        lines.append(txt + f" Every confirmation can also be lost; the last one (\"{last}\") is not itself "
                           "answered.")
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
