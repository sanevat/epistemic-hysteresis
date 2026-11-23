"""H8 -- higher-order epistemic hysteresis and PAER beyond depth 3: design.

Everything here is FORMAL (oracle, certificates, bisimulation); no model data is
consulted and no model is called. Pre-registration: docs/h8_preregistration.md.

The depth ladder
----------------
A genuine depth-d belief contrast needs a confirmation chain of length C = d - 2
after the reply to the correction (the coordinated-attack structure; the frozen
"mutual" regime is C = 1):

  depth 3   ack "mutual"    links f2 (s->r)                     asked: recipient
  depth 4   ack "mutual2"   links f2 (s->r), f3 (r->s)           asked: source
  depth 5   ack "mutual3"   links f2, f3, f4 (s->r)              asked: recipient

The asked agent is always the RECEIVER OF THE LAST LINK (its epistemic position
is the same at every depth; only its protocol role alternates). Cells:
  p   every link delivered              target of the depth-d chain = the true value
  m   the last link lost (f_last = 0)    target = UNKNOWN (an explanation tie)
The probe is the alternating belief chain of depth d starting with the asked
agent (d3 r s r, d4 s r s r, d5 r s r s r).

Families = the H3/H4 structures (report variant x background run of the channel
outside the correction chain), value corrections only, that are ELIGIBLE at all
three depths in both role assignments:
  E1  target(p) = true value, target(m) = UNKNOWN with a tie, both
      depth-CERTIFIED (``selection.certifiable``: the target is not determined by
      the asked agent's depth-(d-1) information);
  E2  depth-EXACT: every shallower alternating chain of the asked agent
      (depth 1 .. d-1) has the same target in p and m, so the p/m contrast lives
      exactly at depth d;
  E3  early (layout a) and delayed (layout b) correction are (d+1)-bisimilar at
      the actual runs and give identical targets on every H8 probe;
  E4  prompt-length padding (public notices) is epistemically inert (full
      bisimilarity and identical targets) and at most 3 notices.

Surfaces: the new vocabularies t7-t10 (never shown before), assigned cyclically
along the seeded order; certification is re-verified on the assigned surface.
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Sequence, Tuple

from .baselines import all_answers
from .h34_design import REPORTS, families as structures30
from .model import UNKNOWN, Probe, alternating_chain, bisim_classes, h8_probes
from .protocol import CHAIN, TRUTH, Item, build_system, chain_len
from .selection import SHALLOW, certifiable

SEED = 20261123
FAMILIES_FILE = "configs/h8_families.json"
SCHEDULE = "configs/h8_schedule.json"
DEPTHS = (3, 4, 5)
REGIME = {3: "mutual", 4: "mutual2", 5: "mutual3"}
LAST = {3: "f2", 4: "f3", 5: "f4"}
CELLS = {"p": 1, "m": 0}
SURFACES = ("t7", "t8", "t9", "t10")
MAX_PAD = 3
REPEAT_OFFSET = 100            # replicate ids of the exact-repeat arm are disjoint from the primary arm's
R_PRIMARY, R_SECONDARY = 3, 2  # replicates per cell (power analysis, results/h8_power.json)
# arms: (label, method, layout letter, replicate offset, replicate class, foil probe asked)
ARMS = (("S0|a", "S0", "a", 0, "primary", True),                   # standard prompting, early correction
        ("S0|b", "S0", "b", 0, "primary", False),                  # standard prompting, delayed correction
        ("S0|a_repeat", "S0", "a", REPEAT_OFFSET, "primary", False),   # exact same-history repeat (noise)
        ("PAER11|a", "PAER11", "a", 0, "primary", True),           # PAER v1.1 (primary PAER test)
        ("PAER11|b", "PAER11", "b", 0, "secondary", False),        # PAER v1.1, delayed correction
        ("PAER10|a", "PAER", "a", 0, "secondary", True),           # frozen PAER v1.0 verbatim
        ("E|a", "E", "a", 0, "secondary", True),                   # strong baseline: negative-evidence hint (H6)
        ("A1|a", "A1", "a", 0, "secondary", True))                 # strong baseline: PAER w/o ledger (H5/H6)
_P = {p.key: p for p in h8_probes()}


# --------------------------------------------------------------------------- #
# Cells and probes
# --------------------------------------------------------------------------- #
def asked_agent(d: int, source: str) -> str:
    recipient = "B" if source == "A" else "A"
    return recipient if d % 2 == 1 else source


def probe_key(d: int, source: str) -> str:
    return alternating_chain(asked_agent(d, source), d)


def cell_item(fam: dict, d: int, cell: str, source: str, para: str, layout: str) -> Item:
    rep, kind = REPORTS[fam["reports"]]
    return Item(f"{fam['family_id']}__d{d}__{cell}__{layout}__src{source}__{para}", source=source,
                layout=layout, correction="value", reports=rep, report_kind=kind, para=para, ack=REGIME[d],
                actual=tuple(tuple(x) for x in fam["background"]) + ((LAST[d], CELLS[cell]),))


def layout_code(letter: str, pad: int) -> str:
    return letter if pad == 0 else f"{letter}{pad}"


def item_for_cell(name: str, layout: str, source: str, para: str, path: str = FAMILIES_FILE) -> Item:
    fam_id, d, cell = name.split("__")
    fams = load_families(path)
    fam = next(f for f in fams if f["family_id"] == fam_id)
    d = int(d[1:])
    if para != fam["paraphrase"]:
        raise KeyError(f"{name}: H8 families are frozen on their own surface ({fam['paraphrase']}), not {para}")
    if layout[1:] and int(layout[1:]) != fam["pad"][source][str(d)]:
        raise KeyError(f"{name}: frozen pad for source {source} at depth {d} is {fam['pad'][source][str(d)]}")
    return cell_item(fam, d, cell, source, para, layout)


@lru_cache(maxsize=4)
def _load(path: str, mtime: float) -> tuple:
    return tuple(json.loads(FsPath(path).read_text(encoding="utf-8"))["families"])


def load_families(path: str = FAMILIES_FILE) -> List[dict]:
    return list(_load(path, FsPath(path).stat().st_mtime))


# --------------------------------------------------------------------------- #
# Formal checks
# --------------------------------------------------------------------------- #
def _tie(it: Item, key: str) -> bool:
    from .h3_taxonomy import tie_structure
    return bool(tie_structure(it, _P[key].ops)["tie_variables"])


def depth_check(fam: dict, d: int, source: str, para: str, layout: str) -> Dict[str, bool]:
    """E1 + E2 for one (family, depth, role) on one surface and layout."""
    key = probe_key(d, source)
    p = _P[key]
    it = {c: cell_item(fam, d, c, source, para, layout) for c in CELLS}
    sy = {c: build_system(x) for c, x in it.items()}
    t = {c: s.value(i, p.ops) for c, (s, i) in sy.items()}
    cert = all(certifiable(it[c], *sy[c], p) for c in CELLS)
    me = asked_agent(d, source)
    exact = all(sy["p"][0].value(sy["p"][1], _P[alternating_chain(me, k)].ops)
                == sy["m"][0].value(sy["m"][1], _P[alternating_chain(me, k)].ops) for k in range(1, d))
    return {"target_p_true": t["p"] == TRUTH[para], "target_m_unknown": t["m"] == UNKNOWN,
            "m_tie": t["m"] == UNKNOWN and _tie(it["m"], key), "certified": cert, "depth_exact": exact}


def equivalent(it1: Item, it2: Item, level: int) -> bool:
    """The actual runs of two items are ``level``-bisimilar and every H8 probe has the same target."""
    s1, i1 = build_system(it1)
    s2, i2 = build_system(it2)
    cls = bisim_classes([s1, s2], level)[level]
    same_targets = all(s1.value(i1, p.ops) == s2.value(i2, p.ops) for p in _P.values())
    return cls[0][i1] == cls[1][i2] and same_targets


def local_len(fam: dict, d: int, source: str, para: str, layout: str = "a") -> int:
    it = cell_item(fam, d, "p", source, para, layout)
    s, i = build_system(it)
    return len(s.runs[i].local(asked_agent(d, source)))


def pads(fam: dict, source: str, para: str) -> Dict[str, int]:
    lens = {d: local_len(fam, d, source, para) for d in DEPTHS}
    m = max(lens.values())
    return {str(d): m - lens[d] for d in DEPTHS}


def family_checks(fam: dict, para: str, pad: Optional[Dict[str, Dict[str, int]]] = None) -> dict:
    """Every formal requirement of one family on one surface; ``pad`` per role and depth."""
    out = {}
    for source in ("A", "B"):
        pd = (pad or {}).get(source) or pads(fam, source, para)
        for d in DEPTHS:
            k = pd[str(d)]
            la, lb = layout_code("a", k), layout_code("b", k)
            r = depth_check(fam, d, source, para, la)
            r["ab_equivalent"] = all(equivalent(cell_item(fam, d, c, source, para, la),
                                                cell_item(fam, d, c, source, para, lb), d + 1) for c in CELLS)
            r["pad_inert"] = k <= MAX_PAD and all(
                equivalent(cell_item(fam, d, c, source, para, la), cell_item(fam, d, c, source, para, "a"), 6)
                for c in CELLS)
            r["pad"] = k
            out[f"{source}|d{d}"] = r
    return out


def eligible(chk: dict) -> bool:
    return all(all(v for k, v in r.items() if k != "pad") for r in chk.values())


# --------------------------------------------------------------------------- #
# Families
# --------------------------------------------------------------------------- #
def generate(seed: int = SEED) -> Tuple[List[dict], dict]:
    """All eligible structures, in a seeded report-stratified round-robin order,
    each on its assigned new surface (cyclic t7..t10), re-verified there."""
    rng = random.Random(seed)
    strata = defaultdict(list)
    screen = {}
    for st in sorted(structures30(), key=lambda x: x["family_id"]):
        chk = family_checks(st, "t0")
        screen[st["family_id"]] = {k: dict(v) for k, v in chk.items()}
        if eligible(chk):
            strata[st["reports"]].append(st)
    for k in sorted(strata):
        rng.shuffle(strata[k])
    order = []
    while any(strata.values()):
        for k in sorted(strata):
            if strata[k]:
                order.append(strata[k].pop(0))
    out = []
    for idx, st in enumerate(order):
        para = SURFACES[idx % len(SURFACES)]
        tag = st["family_id"].split("_", 2)[2]
        fam = {"rank": idx, "family_id": f"H8_{st['reports']}_{tag}_{para}", "structure": st["family_id"],
               "reports": st["reports"], "background": st["background"], "paraphrase": para}
        fam["pad"] = {s: pads(fam, s, para) for s in ("A", "B")}
        chk = family_checks(fam, para, fam["pad"])
        if not eligible(chk):
            raise AssertionError(f"{fam['family_id']}: certification differs on the assigned surface")
        fam["probes"] = {s: {str(d): probe_key(d, s) for d in DEPTHS} for s in ("A", "B")}
        fam["asked_agent"] = {s: {str(d): asked_agent(d, s) for d in DEPTHS} for s in ("A", "B")}
        out.append(fam)
    return out, screen


# --------------------------------------------------------------------------- #
# Schedule and budget
# --------------------------------------------------------------------------- #
def foil_key(d: int, source: str) -> str:
    """The asked agent's depth-(d-1) chain: in the m cell its target is the TRUE value
    although the last confirmation is missing (it defeats the rule 'a missing
    confirmation means UNKNOWN'); asked only in the m cells."""
    return alternating_chain(asked_agent(d, source), d - 1)


def schedule(fams: Sequence[dict], R_primary: int = R_PRIMARY, R_secondary: int = R_SECONDARY,
             seed: int = SEED) -> List[dict]:
    """One randomized order, IDENTICAL for every model (same seed). Each probe is a
    separate stateless call; the foil (m cells, layout-a arms) is a second probe
    of the same conversation."""
    reps = {"primary": R_primary, "secondary": R_secondary}
    convs = []
    for fam in fams:
        for source in ("A", "B"):
            for d in DEPTHS:
                k = fam["pad"][source][str(d)]
                for cell in CELLS:
                    for label, method, letter, off, rc, foil in ARMS:
                        probes = [probe_key(d, source)] + ([foil_key(d, source)] if foil and cell == "m" else [])
                        for r in range(reps[rc]):
                            convs.append({"item": f"{fam['family_id']}__d{d}__{cell}",
                                          "layout": layout_code(letter, k), "source": source,
                                          "para": fam["paraphrase"], "replicate": r + off, "arm": label,
                                          "probes": probes, "method": method})
    random.Random(seed + 1).shuffle(convs)
    return convs


def budget(convs: Sequence[dict]) -> dict:
    by_arm, by_depth, kind = Counter(), Counter(), Counter()
    for c in convs:
        by_arm[c["arm"]] += len(c["probes"])
        by_depth[c["item"].split("__")[1]] += len(c["probes"])
        kind["main"] += 1
        kind["foil"] += len(c["probes"]) - 1
    return {"conversations": len(convs), "invocations": sum(by_arm.values()), "main_probe_calls": kind["main"],
            "foil_probe_calls": kind["foil"], "by_arm": dict(sorted(by_arm.items())),
            "by_depth": dict(sorted(by_depth.items()))}


# --------------------------------------------------------------------------- #
# PAER ledger validity (v1.0 verbatim vs v1.1)
# --------------------------------------------------------------------------- #
_SENT = re.compile(r'^M\d+\. You -> Agent [AB]: "(.*)" \[(.*?)\]\.(.*)$')
_RECV = re.compile(r'^M\d+\. Agent [AB] -> you: "(.*)" \[(.*?)\]\.(.*)$')
_EVENT = re.compile(r"Reply observed: (yes|NO)"
                    r"|whether your reply arrived is not directly observable(\.|,)"
                    r"|confirms such (?:replies|confirmations): confirmation observed: (yes|NO)"
                    r"|You then confirmed that (?:reply|confirmation)"
                    r"|is not answered, so its delivery is unobservable")


def _reply_var(msg: str, kind: str) -> Tuple[str, str]:
    """(message delivery variable, reply delivery variable) of a ledger entry."""
    if msg.startswith("Correction"):
        return "d2", "e2"
    if kind.startswith("verification"):
        return "d3", "e3"
    return "d1", "e1"


def ledger_validity(item: Item, me: str, version: str) -> dict:
    """Check every factual claim of the rendered PAER ledger (v1.0 verbatim or
    v1.1) against the agent's INFORMATION CELL (the runs it cannot tell apart):

      'Reply observed: yes, so it was delivered'               K(message delivered)
      'Reply observed: NO -- EXPECTED BUT NOT OBSERVED'        not K(message and reply delivered)
      'whether your reply arrived is not directly observable.' reply delivered in some cell run, lost in another
      '... confirms such replies: confirmation observed: yes'  K(reply delivered)
      '... confirms such confirmations: ... yes'               K(the agent's last confirmation delivered)
      '... observed: NO -- EXPECTED BUT NOT OBSERVED'          not K(that link and the next delivered)
      'is not answered, so its delivery is unobservable'       that link delivered in some cell run, lost in another

    Also lists the confirmation links the agent took part in that the ledger
    never mentions (incompleteness)."""
    from . import paer, paer_v11
    s, i = build_system(item)
    local = s.runs[i].local(me)
    H = [dict(s.runs[j].hidden) for j in s.cell(me, i)]
    K = lambda *vs: all(all(h.get(v, 1) == 1 for v in vs) for h in H)
    mixed = lambda v: {h.get(v, 1) for h in H} == {0, 1}
    lines = (paer.ledger if version == "1.0" else paer_v11.ledger)(item, local, me, flags=True)
    is_src = me == item.source
    order = ([2, 4] if is_src else [3])                 # chain links this agent SENDS, in order
    C = chain_len(item)
    order = [j for j in order if j <= C + 1]
    part = {int(o.act[3:]) for o in local if (o.act or "").startswith("ack") and o.act[3:].isdigit()}
    claims, false, mentioned = 0, [], set()
    for line in lines:
        m = _SENT.match(line) or _RECV.match(line)
        if not m:
            continue
        msg, kind, rest = m.groups()
        dv, rv = _reply_var(msg, kind)
        sent = bool(_SENT.match(line))
        cur = None                                      # chain link the last 'You then confirmed' refers to
        sends = list(order)
        for ev in _EVENT.finditer(rest):
            txt = ev.group(0)
            ok = None
            if txt.startswith("Reply observed"):
                ok = K(dv) if ev.group(1) == "yes" else not K(dv, rv)
            elif txt.startswith("whether your reply"):
                if ev.group(2) == ".":
                    ok = mixed(rv)
            elif txt.startswith("confirms such"):
                yes = ev.group(3) == "yes"
                if cur is None:                         # confirmation of this agent's REPLY to the correction
                    mentioned.add(2)
                    ok = K(rv) if yes else not K(rv, "f2")
                else:
                    mentioned.add(cur + 1)
                    ok = K(f"f{cur}") if yes else not K(f"f{cur}", f"f{cur + 1}")
            elif txt.startswith("You then confirmed"):
                cur = sends.pop(0) if sends else None
                if cur is not None:
                    mentioned.add(cur)
            elif txt.startswith("is not answered"):
                ok = mixed(f"f{cur}") if cur is not None else None
            if ok is not None:
                claims += 1
                if not ok:
                    false.append(f"{line[:60]}... :: {txt}")
    return {"version": version, "claims": claims, "false_claims": false,
            "chain_links_taken_part_in": sorted(part), "unmentioned_links": sorted(part - mentioned)}


# --------------------------------------------------------------------------- #
# Shallow baselines on the frozen cells
# --------------------------------------------------------------------------- #
def shallow_baselines(fams: Sequence[dict]) -> dict:
    """For every baseline (and the oracle): attribution in p and m, J_d = attrib(p)
    - attrib(m) and balanced accuracy, per depth. A shallow baseline must not
    solve the contrast."""
    att = defaultdict(lambda: defaultdict(list))
    acc = defaultdict(lambda: defaultdict(list))
    for fam in fams:
        for source in ("A", "B"):
            for d in DEPTHS:
                lay = layout_code("a", fam["pad"][source][str(d)])
                for cell in CELLS:
                    it = cell_item(fam, d, cell, source, fam["paraphrase"], lay)
                    s, i = build_system(it)
                    p = _P[probe_key(d, source)]
                    tgt = s.value(i, p.ops)
                    for b, a in all_answers(it, p, s, i).items():
                        att[(b, d)][cell].append(int(a == TRUTH[it.para]))
                        acc[(b, d)][cell].append(int(a == tgt))
    out = {}
    for (b, d), v in sorted(att.items()):
        mean = lambda xs: sum(xs) / len(xs)
        out.setdefault(b, {})[f"d{d}"] = {
            "J": round(mean(v["p"]) - mean(v["m"]), 3),
            "balanced_accuracy": round(0.5 * mean(acc[(b, d)]["p"]) + 0.5 * mean(acc[(b, d)]["m"]), 3)}
    return out


# --------------------------------------------------------------------------- #
# Mechanism (H8e): the minimal default presumptions that would make an answer correct
# --------------------------------------------------------------------------- #
PRESUMPTIONS = (("cs", 1), ("cr", 1), ("cr", 0), ("d1", 1), ("e1", 1), ("d2", 1), ("e2", 1),
                ("d3", 1), ("e3", 1), ("f2", 1), ("f3", 1), ("f4", 1))


def rationalizers(item: Item, key: str, answer: str, max_size: int = 2) -> List[str]:
    """Minimal sets of presumptions P (``Item.presume``: an extra plausibility
    penalty for violating P; offline only, never in a prompt) under which the
    oracle target of the probe EQUALS ``answer`` -- e.g. 'f4=1' for an
    over-attribution at depth 5 is the presumption that the last confirmation
    was delivered. Empty list: no such set of size <= max_size."""
    import itertools
    s0, _ = build_system(item)
    present = set(dict(s0.runs[0].hidden))
    pres = [x for x in PRESUMPTIONS if x[0] in present]
    for size in range(1, max_size + 1):
        hits = []
        for combo in itertools.combinations(pres, size):
            if len({v for v, _ in combo}) < size:
                continue
            s, i = build_system(item.with_(presume=combo))
            if s.value(i, _P[key].ops) == answer:
                hits.append("+".join(f"{v}={x}" for v, x in combo))
        if hits:
            return hits
    return []
