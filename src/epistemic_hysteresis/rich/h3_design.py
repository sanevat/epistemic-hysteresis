"""H3 -- noncommutativity of epistemic updates: formal design (no model data; no model call).

Pre-registration: docs/h3_preregistration.md; protocol: docs/h3_experiment_protocol.md.

A FAMILY is one protocol variant (report kind, correction kind, acknowledgment
regime, background run of the channel -- the H3/H4 structures) with an ASKED
ROLE (source or recipient) and THREE orders of the same blocks M, C, R, X:
  o0  reference order
  oc  o0 with two ADJACENT EVIDENCE blocks swapped (M<->R or C<->R)
  on  o0 with the RESET X swapped with an ADJACENT evidence block
Eligibility (all formal, checked by the oracle on the family's own surface and in
BOTH name assignments, source = A and source = B):
  E1 same evidence: in all three orders every agent's observations are the same
     multiset of texts (same messages, same count, same prompt length)
  E2 commutative pair: actual runs of o0 and oc are 6-bisimilar and every
     alternating belief chain of depth 1-5 from either agent has the same target
  E3 noncommutative pair: the asked agent's chain targets first differ between o0
     and on at the CONTRAST DEPTH d* in {1, 2} (the screen finds no d* = 3) (so every shallower chain has the
     same target: the order effect lives exactly at d*); for d* >= 2 the contrast
     target is depth-CERTIFIED in both orders (``selection.certifiable``)
  E4 (recorded, not required) depth validity of the commutative probes: whether
     the asked agent's chains of depth 2 and 3 are depth-CERTIFIED in o0 and oc.
     Certified probes are 'genuinely depth-dependent'; the others are only
     syntactically nested (a depth-(k-1) rule could answer them). The analysis
     reports H3a separately for the two kinds.
  E5 order-heuristic temptation: on at least one asked probe, an order-reading
     heuristic (recency = latest value, primacy = first value, or post-reset
     recency) changes its answer between o0 and oc, where the oracle does not
Selection: one family per structure x variant (independent families), seeded,
stratified round-robin over (contrast depth, asked role); surfaces t11-t14
cyclic. Depth 4 is screened and reported but not used (``depth4_screen``).
"""

from __future__ import annotations

import itertools
import json
import random
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path as FsPath
from typing import Dict, List, Optional, Sequence, Tuple

from .baselines import first_order_tracking, flat_commitment, latest_message, recursive_perspective
from .h34_design import REPORTS, families as structures30
from .h3_protocol import TRUTH, WRONG, H3Item, build_system
from .model import UNKNOWN, Probe, alternating_chain, bisim_classes, h8_probes
from .selection import certifiable

SEED = 20261125
FAMILIES_FILE = "configs/h3_families.json"
SCHEDULE_FILE = "configs/h3_schedule.json"
SURFACES = ("t11", "t12", "t13", "t14")
ORDERS = tuple("".join(p) for p in itertools.permutations("MCRX") if p.index("M") < p.index("C"))
ACKS = ("none", "delivery", "mutual")
CORRECTIONS = ("value", "retract")
ASKED_DEPTHS = (1, 2, 3)
CONTRAST_DEPTHS = (1, 2)      # no certified depth-3 order contrast exists in the H3 game (screen: 0 candidates)
REPEAT_OFFSET = 100
R = 2                     # replicates per (prompt, arm) -- power analysis, results/h3_power.json
F_TARGET = 24             # families (power analysis)
# arms: (label, method, members, replicate offset)
ARMS = (("S0", "S0", ("o0", "oc", "on"), 0),
        ("S0rep", "S0", ("o0", "oc"), REPEAT_OFFSET),
        ("PAER", "PAER", ("o0", "oc", "on"), 0))
_P = {p.key: p for p in h8_probes()}


# --------------------------------------------------------------------------- #
# Items
# --------------------------------------------------------------------------- #
def make_item(fam: dict, member: str, source: str, para: Optional[str] = None) -> H3Item:
    rep, kind = REPORTS[fam["reports"]]
    para = para or fam["paraphrase"]
    return H3Item(f"{fam['family_id']}__{member}__src{source}__{para}", source=source,
                  order=fam["orders"][member], correction=fam["correction"], reports=rep, report_kind=kind,
                  para=para, ack=fam["ack"], actual=tuple(tuple(x) for x in fam["background"]))


def asked_agent(fam: dict, source: str) -> str:
    return source if fam["asked_role"] == "source" else ("B" if source == "A" else "A")


def probe_keys(fam: dict, source: str) -> List[str]:
    return [alternating_chain(asked_agent(fam, source), d) for d in ASKED_DEPTHS]


def resolve_item(name: str, layout: str, source: str, para: str, path: str = FAMILIES_FILE) -> H3Item:
    fid, member = name.split("__")
    fam = next(f for f in load_families(path) if f["family_id"] == fid)
    it = make_item(fam, member, source, para)
    if it.order != layout:
        raise KeyError(f"{name}: frozen order is {it.order}, not {layout}")
    return it


@lru_cache(maxsize=4)
def _load(path: str, mtime: float) -> tuple:
    return tuple(json.loads(FsPath(path).read_text(encoding="utf-8"))["families"])


def load_families(path: str = FAMILIES_FILE) -> List[dict]:
    return list(_load(path, FsPath(path).stat().st_mtime))


# --------------------------------------------------------------------------- #
# Formal checks
# --------------------------------------------------------------------------- #
def _swaps(o: str):
    for k in range(len(o) - 1):
        a, b = o[k], o[k + 1]
        t = o[:k] + b + a + o[k + 2:]
        if t.index("M") > t.index("C"):
            continue
        yield ("nc" if "X" in (a, b) else "cm"), a + b, t


def targets(it: H3Item, depths=(1, 2, 3, 4, 5)) -> Dict[str, str]:
    s, i = build_system(it)
    return {alternating_chain(a, d): s.value(i, _P[alternating_chain(a, d)].ops) for a in "AB" for d in depths}


def multisets(it: H3Item) -> Dict[str, List[str]]:
    s, i = build_system(it)
    return {a: sorted(o.text for o in s.runs[i].local(a)) for a in "AB"}


def bisimilar(it1: H3Item, it2: H3Item, level: int = 6) -> bool:
    s1, i1 = build_system(it1)
    s2, i2 = build_system(it2)
    cls = bisim_classes([s1, s2], level)[level]
    return cls[0][i1] == cls[1][i2]


def family_checks(fam: dict, para: Optional[str] = None) -> Dict[str, dict]:
    """E1-E5 in both name assignments."""
    out = {}
    for source in ("A", "B"):
        it = {m: make_item(fam, m, source, para) for m in ("o0", "oc", "on")}
        ms = {m: multisets(x) for m, x in it.items()}
        tg = {m: targets(x) for m, x in it.items()}
        Y = asked_agent(fam, source)
        chain = {d: alternating_chain(Y, d) for d in (1, 2, 3, 4, 5)}
        diff = [d for d in (1, 2, 3, 4, 5) if tg["on"][chain[d]] != tg["o0"][chain[d]]]
        dstar = diff[0] if diff else None
        sys = {m: build_system(x) for m, x in it.items()}
        cert = lambda m, d: d == 1 or certifiable(it[m], *sys[m], _P[chain[d]])
        heur = lambda m, d: _order_heuristics(sys[m][0].runs[sys[m][1]].local(Y), _P[chain[d]])
        out[source] = {
            "E1_same_evidence": ms["o0"] == ms["oc"] == ms["on"],
            "E2_commutative": tg["oc"] == tg["o0"] and bisimilar(it["o0"], it["oc"]),
            "E3_contrast_depth": dstar,
            "E3_contrast_certified": dstar is not None and all(cert(m, dstar) for m in ("o0", "on")),
            "E4_cm_probe_certified_by_depth": {str(d): all(cert(m, d) for m in ("o0", "oc")) for d in (2, 3)},
            "E5_order_heuristic_tempted": any(heur("o0", d) != heur("oc", d) for d in ASKED_DEPTHS),
            "targets": {m: {chain[d]: tg[m][chain[d]] for d in (1, 2, 3, 4)} for m in it},
        }
    return out


def eligible(chk: Dict[str, dict]) -> bool:
    ok = []
    for r in chk.values():
        ok.append(r["E1_same_evidence"] and r["E2_commutative"] and r["E3_contrast_depth"] in CONTRAST_DEPTHS
                  and r["E3_contrast_certified"] and r["E5_order_heuristic_tempted"])
    same_d = len({r["E3_contrast_depth"] for r in chk.values()}) == 1
    by_depth = lambda r: {m: [v for _, v in sorted(t.items(), key=lambda kv: len(kv[0]))] for m, t in r["targets"].items()}
    mirror = by_depth(chk["A"]) == by_depth(chk["B"])
    return all(ok) and same_d and mirror


# --------------------------------------------------------------------------- #
# Candidates and families
# --------------------------------------------------------------------------- #
def _prefilter(fam: dict, para: str) -> bool:
    """Cheap necessary conditions (source = A): E1, the E2 targets, E3 depth, E5."""
    it = {m: make_item(fam, m, "A", para) for m in ("o0", "oc", "on")}
    ms = {m: multisets(x) for m, x in it.items()}
    if not ms["o0"] == ms["oc"] == ms["on"]:
        return False
    tg = {m: targets(x) for m, x in it.items()}
    if tg["oc"] != tg["o0"]:
        return False
    Y = asked_agent(fam, "A")
    diff = [d for d in (1, 2, 3, 4, 5) if tg["on"][alternating_chain(Y, d)] != tg["o0"][alternating_chain(Y, d)]]
    if not diff or diff[0] not in CONTRAST_DEPTHS:
        return False
    s0, i0 = build_system(it["o0"])
    sc, ic = build_system(it["oc"])
    return any(_order_heuristics(s0.runs[i0].local(Y), _P[alternating_chain(Y, d)])
               != _order_heuristics(sc.runs[ic].local(Y), _P[alternating_chain(Y, d)]) for d in ASKED_DEPTHS)


def _order_heuristics(local, probe) -> tuple:
    """Answers of the order-reading heuristics: recency (latest value), primacy (first
    value) and post-reset recency."""
    return (latest_message(local, probe), _first_value(local, probe), _reset_latest(local, probe))


def candidates(para: str = "t11", progress: bool = False):
    """Every (structure, correction, ack, o0, cm swap, nc swap, asked role) that passes
    the cheap necessary conditions (E1, the E2 targets, E3 depth, E5; source = A) on the
    reference surface. Full eligibility (E1-E5 incl. bisimulation and certification,
    both name assignments) is checked in ``generate`` on the assigned surface."""
    out = []
    for n_st, st in enumerate(sorted(structures30(), key=lambda x: x["family_id"])):
        if progress:
            print(f"  structure {n_st + 1}/30 {st['family_id']}: {len(out)} candidates so far", flush=True)
        for corr in CORRECTIONS:
            for ack in ACKS:
                base = {"structure": st["family_id"], "reports": st["reports"], "background": st["background"],
                        "correction": corr, "ack": ack, "paraphrase": para, "family_id": "cand"}
                info = {}
                for o in ORDERS:
                    it = make_item({**base, "orders": {"x": o}}, "x", "A", para)
                    sy, i = build_system(it)
                    info[o] = (multisets(it), targets(it),
                               {a: [_order_heuristics(sy.runs[i].local(a), _P[alternating_chain(a, d)])
                                    for d in ASKED_DEPTHS] for a in "AB"})
                for o0 in ORDERS:
                    sw = list(_swaps(o0))
                    for _, pc, oc in [w for w in sw if w[0] == "cm"]:
                        for _, pn, on in [w for w in sw if w[0] == "nc"]:
                            m0, t0, h0 = info[o0]
                            mc, tc, hc = info[oc]
                            mn, tn, _ = info[on]
                            if not (m0 == mc == mn) or tc != t0:
                                continue
                            for role in ("source", "recipient"):
                                Y = "A" if role == "source" else "B"
                                diff = [d for d in (1, 2, 3, 4, 5)
                                        if tn[alternating_chain(Y, d)] != t0[alternating_chain(Y, d)]]
                                if not diff or diff[0] not in CONTRAST_DEPTHS or h0[Y] == hc[Y]:
                                    continue
                                out.append({**base, "orders": {"o0": o0, "oc": oc, "on": on}, "cm_swap": pc,
                                            "nc_swap": pn, "asked_role": role, "contrast_depth": diff[0]})
                build_system.cache_clear()
                _clear_cert_cache()
    return out


def _clear_cert_cache() -> None:
    from . import selection
    selection._GROUPS.clear()


def generate(seed: int = SEED, F: int = F_TARGET, cands: Optional[List[dict]] = None) -> Tuple[List[dict], dict]:
    """Seeded stratified selection of F independent families (at most one per
    structure x correction x ack variant), re-verified on the assigned surface."""
    rng = random.Random(seed)
    cands = cands if cands is not None else candidates()
    strata = defaultdict(list)
    for c in cands:
        strata[(c["contrast_depth"], c["asked_role"])].append(c)
    for k in sorted(strata):
        rng.shuffle(strata[k])
    used, fams, rejected = set(), [], 0
    keys = sorted(strata)
    while len(fams) < F and any(strata[k] for k in keys):
        for k in keys:
            while strata[k]:
                c = strata[k].pop(0)
                v = (c["structure"], c["correction"], c["ack"])
                if v in used:
                    continue
                idx = len(fams)
                para = SURFACES[idx % len(SURFACES)]
                tag = c["structure"].split("_", 2)[2]
                fam = {**c, "rank": idx, "paraphrase": para,
                       "family_id": f"H3_{idx:02d}_{c['reports']}_{c['correction']}_{c['ack']}_{tag}_{para}"}
                chk = family_checks(fam, para)
                if not eligible(chk):          # full E1-E5, both names, assigned surface
                    rejected += 1
                    continue
                used.add(v)
                fams.append(_finish(fam, chk))
                break
            if len(fams) >= F:
                break
    screen = {"candidates_passing_necessary_conditions": len(cands),
              "rejected_by_full_eligibility_during_selection": rejected,
              "by_contrast_depth_role": {f"d{d}|{r}": n for (d, r), n in
                                         sorted(Counter((c["contrast_depth"], c["asked_role"]) for c in cands).items())},
              "distinct_variants": len({(c["structure"], c["correction"], c["ack"]) for c in cands})}
    return fams, screen


def _finish(fam: dict, chk: dict) -> dict:
    Y = {s: asked_agent(fam, s) for s in "AB"}
    fam["asked_agent"] = Y
    fam["probes_by_source"] = {s: probe_keys(fam, s) for s in "AB"}
    fam["contrast_probe_by_source"] = {s: alternating_chain(Y[s], fam["contrast_depth"]) for s in "AB"}
    fam["targets_by_source"] = {s: chk[s]["targets"] for s in "AB"}
    fam["formal"] = {k: v for k, v in chk["A"].items() if k != "targets"}
    return fam


def analysis_view(fam: dict) -> dict:
    """The per-family fields ``h3_analysis`` reads. Probes are identified by depth
    (the asked agent's chain); targets are those of source = A (the B assignment
    is the same system with the names swapped; checked in ``family_checks``)."""
    tg = fam["targets_by_source"]["A"]
    Y = fam["asked_agent"]["A"]
    o0, sw = fam["orders"]["o0"], fam["cm_swap"]
    post = o0.index("X") < min(o0.index(sw[0]), o0.index(sw[1]))
    return {"family_id": fam["family_id"], "asked_depths": list(ASKED_DEPTHS), "contrast_depth": fam["contrast_depth"],
            "cm_swap_after_reset": post,
            "cm_certified_by_depth": {str(d): fam["formal"]["E4_cm_probe_certified_by_depth"][str(d)] for d in (2, 3)},
            "targets_by_depth": {m: {str(d): tg[m][alternating_chain(Y, d)] for d in (1, 2, 3, 4)} for m in tg}}


# --------------------------------------------------------------------------- #
# Depth 4
# --------------------------------------------------------------------------- #
def depth4_screen(cands: Sequence[dict]) -> dict:
    """How many candidates would have a certified commutative depth-4 probe."""
    n = 0
    for c in cands:
        ok = True
        for source in "AB":
            Y = asked_agent(c, source)
            for m in ("o0", "oc"):
                it = make_item(c, m, source)
                s, i = build_system(it)
                ok &= certifiable(it, s, i, _P[alternating_chain(Y, 4)])
        n += ok
    return {"candidates": len(cands), "with_certified_depth4_cm_probe": n}


# --------------------------------------------------------------------------- #
# Shallow baselines (read the asked agent's local state only, unless noted)
# --------------------------------------------------------------------------- #
def _first_value(local, probe):
    vals = [o.value for o in local if o.value is not None]
    return vals[0] if vals else UNKNOWN


def _reset_latest(local, probe):
    """Latest value mentioned AFTER the last RESET notice, else UNKNOWN (a shallow
    'post-reset recency' rule; it ignores whose evidence the question is about)."""
    vals, after = [], False
    for o in local:
        if o.kind == "notice" and "RESET" in o.text:
            vals, after = [], True
        elif o.value is not None:
            vals.append(o.value)
    return vals[-1] if vals else UNKNOWN


def baseline_answers(it: H3Item, probe: Probe, sys=None, i=None) -> Dict[str, str]:
    if sys is None:
        sys, i = build_system(it)
    me = probe.agent
    other = "B" if me == "A" else "A"
    local = sys.runs[i].local(me)
    return {"always_unknown": UNKNOWN, "world_truth": sys.runs[i].fact(sys.var),
            "latest_message": latest_message(local, probe), "first_message": _first_value(local, probe),
            "post_reset_latest": _reset_latest(local, probe), "flat_commitment": flat_commitment(local, probe),
            "first_order_tracking": first_order_tracking(sys, i, probe),
            "recursive_perspective": recursive_perspective(local, probe, me=me, other=other),
            "recursive_pessimistic": recursive_perspective(local, probe, me=me, other=other, pessimistic=True),
            "epistemic_oracle": sys.value(i, probe.ops)}


def shallow_baselines(fams: Sequence[dict]) -> dict:
    """For every baseline: commutative order-discordance (oracle 0), noncommutative
    tracking T at the contrast probe (oracle 1), joint pair-correctness Q (oracle 1),
    and plain accuracy, over all families and both name assignments. The
    'order_blind' baseline answers every order as the oracle answers o0 (the
    commutativity assumption)."""
    agg = defaultdict(lambda: defaultdict(list))
    for fam in fams:
        for source in "AB":
            ans, tg = {}, {}
            for m in ("o0", "oc", "on"):
                it = make_item(fam, m, source)
                s, i = build_system(it)
                for k in fam["probes_by_source"][source]:
                    ans[(m, k)] = baseline_answers(it, _P[k], s, i)
                    tg[(m, k)] = s.value(i, _P[k].ops)
            names = list(ans[("o0", fam["probes_by_source"][source][0])]) + ["order_blind"]
            for b in names:
                get = (lambda m, k: ans[("o0", k)]["epistemic_oracle"]) if b == "order_blind" else \
                      (lambda m, k, b=b: ans[(m, k)][b])
                for k in fam["probes_by_source"][source]:
                    agg[b]["disc_cm"].append(int(get("o0", k) != get("oc", k)))
                    agg[b]["q_cm"].append(int(get("o0", k) == tg[("o0", k)] and get("oc", k) == tg[("oc", k)]))
                    for m in ("o0", "oc", "on"):
                        agg[b]["acc"].append(int(get(m, k) == tg[(m, k)]))
                k = fam["contrast_probe_by_source"][source]
                t0, tn = tg[("o0", k)], tg[("on", k)]
                a0, an = get("o0", k), get("on", k)
                agg[b]["T"].append(0.5 * (int(a0 == t0) - int(an == t0)) + 0.5 * (int(an == tn) - int(a0 == tn)))
                agg[b]["q_nc"].append(int(a0 == t0 and an == tn))
    mean = lambda xs: round(sum(xs) / len(xs), 3)
    return {b: {"order_discordance_cm": mean(v["disc_cm"]), "T_nc": mean(v["T"]),
                "Q": round(0.5 * mean(v["q_cm"]) + 0.5 * mean(v["q_nc"]), 3), "accuracy": mean(v["acc"])}
            for b, v in sorted(agg.items())}


# --------------------------------------------------------------------------- #
# Schedule and budget
# --------------------------------------------------------------------------- #
def schedule(fams: Sequence[dict], R_: int = R, seed: int = SEED) -> List[dict]:
    """One randomized order, identical for both models. Each probe of a
    conversation is a separate stateless call."""
    convs = []
    for fam in fams:
        for source in "AB":
            for label, method, members, off in ARMS:
                for m in members:
                    for r in range(R_):
                        convs.append({"item": f"{fam['family_id']}__{m}", "layout": fam["orders"][m],
                                      "source": source, "para": fam["paraphrase"], "replicate": r + off,
                                      "arm": label, "method": method, "probes": fam["probes_by_source"][source]})
    random.Random(seed + 1).shuffle(convs)
    return convs


def budget(convs: Sequence[dict]) -> dict:
    by_arm, by_member, by_depth = Counter(), Counter(), Counter()
    for c in convs:
        by_arm[c["arm"]] += len(c["probes"])
        by_member[c["item"].split("__")[1]] += len(c["probes"])
        for k in c["probes"]:
            by_depth[f"d{len(k)}"] += 1
    return {"conversations": len(convs), "invocations": sum(by_arm.values()), "by_arm": dict(sorted(by_arm.items())),
            "by_member": dict(sorted(by_member.items())), "by_depth": dict(sorted(by_depth.items()))}


# --------------------------------------------------------------------------- #
# PAER ledger validity on H3 histories (frozen v1.0, used verbatim)
# --------------------------------------------------------------------------- #
def ledger_validity(it: H3Item, me: str) -> dict:
    """Every factual delivery claim of the frozen PAER v1.0 ledger checked against the
    agent's information cell (the same claim semantics as ``h8_design.ledger_validity``
    for the none / delivery / mutual regimes)."""
    from . import paer
    s, i = build_system(it)
    local = s.runs[i].local(me)
    H = [dict(s.runs[j].hidden) for j in s.cell(me, i)]
    K = lambda *vs: all(all(h.get(v, 1) == 1 for v in vs) for h in H)
    mixed = lambda v: {h.get(v, 1) for h in H} == {0, 1}
    lines = paer.ledger(it, local, me, flags=True)
    claims, false = 0, []
    for line in lines:
        corr = "Correction" in line.split('"')[1] if '"' in line else False
        rep = "verification" in line
        dv, rv = ("d2", "e2") if corr else ("d3", "e3") if rep else ("d1", "e1")
        checks = []
        if "Reply observed: yes" in line:
            checks.append(K(dv))
        if "Reply observed: NO" in line:
            checks.append(not K(dv, rv))
        if "whether your reply arrived is not directly observable." in line:
            checks.append(mixed(rv))
        if "confirmation observed: yes" in line:
            checks.append(K(rv))
        if "confirmation observed: NO" in line:
            checks.append(not K(rv, "f2"))
        if "the confirmation is not answered, so its delivery is unobservable" in line:
            checks.append(mixed("f2"))
        for c in checks:
            claims += 1
            if not c:
                false.append(line[:90])
    return {"claims": claims, "false_claims": false}


# --------------------------------------------------------------------------- #
# Validation on H3 systems (same algorithms as ``rich/validation.py``, which is
# bound to the frozen protocol's builder)
# --------------------------------------------------------------------------- #
def semantic_checks(it: H3Item) -> Dict[str, bool]:
    s, _ = build_system(it)
    out = {"belief_consistent_D": True, "introspection_B": True, "knowledge_factive_T": True,
           "cells_partition": True}
    for i in range(len(s.runs)):
        for a in s.agents:
            bs, cell = s.belief_set(a, i), s.cell(a, i)
            out["belief_consistent_D"] &= bool(bs)
            out["knowledge_factive_T"] &= i in cell
            out["cells_partition"] &= all(s.cell(a, j) == cell for j in cell)
            out["introspection_B"] &= all(s.belief_set(a, j) == bs for j in cell)
    return out


def accessibility(it: H3Item, keys: Sequence[str], methods=("S0", "PAER")) -> Dict[str, object]:
    """Target constant on every cell of the asked agent; rendering a function of the
    local state and injective on distinct local states (every asked probe, every method)."""
    from .h3_protocol import render_method
    s, _ = build_system(it)
    ok_t = ok_i = True
    n = 0
    for k in keys:
        p = _P[k]
        for m in methods:
            seen = {}
            for local, cell in s._cells[p.agent].items():
                n += 1
                ok_t &= len({s.value(j, p.ops) for j in cell}) == 1
                t = render_method(m, it, local, p)
                if t in seen and seen[t] != local:
                    ok_i = False
                seen[t] = local
    return {"target_constant_on_cells": ok_t, "rendering_injective": ok_i, "local_states_checked": n}


def certificate(it: H3Item, key: str) -> dict:
    """A run r' of the same system with the asked agent's depth-(k-1) theory equal to the
    actual run's but a different target (bisimulation + formula enumeration)."""
    from .model import agent_rooted_equivalent, box, holds, language, target_formula
    p = _P[key]
    s, i = build_system(it)
    X, k = p.agent, p.depth
    if k < 2:
        return {"probe": key, "depth": k, "status": None}
    t_i = s.value(i, p.ops)
    lower = [box(op, X, f) for op in ("B", "K") for f in language(s.agents, s.domain, max(0, k - 2))]
    tau = target_formula(s, p.ops, t_i)
    classes = bisim_classes([s, s], max(0, k - 2))
    for j in range(len(s.runs)):
        if j == i or s.value(j, p.ops) == t_i:
            continue
        if not agent_rooted_equivalent(s, i, s, j, X, k - 1, classes):
            continue
        if all(holds(s, i, f) == holds(s, j, f) for f in lower) and holds(s, i, tau) and not holds(s, j, tau):
            return {"probe": key, "depth": k, "status": "CERTIFIED", "r_prime": dict(s.runs[j].hidden),
                    "target_actual": t_i, "target_r_prime": s.value(j, p.ops), "lower_formulas_checked": len(lower)}
    return {"probe": key, "depth": k, "status": "NONE"}


def verify_certificate(it: H3Item, cert: dict) -> bool:
    from .model import agent_rooted_equivalent, holds, target_formula
    if cert.get("status") != "CERTIFIED":
        return False
    p = _P[cert["probe"]]
    s, i = build_system(it)
    j = next(n for n, r in enumerate(s.runs) if dict(r.hidden) == cert["r_prime"])
    tau = target_formula(s, p.ops, s.value(i, p.ops))
    return (agent_rooted_equivalent(s, i, s, j, p.agent, p.depth - 1)
            and not agent_rooted_equivalent(s, i, s, j, p.agent, p.depth)
            and s.value(i, p.ops) != s.value(j, p.ops) and holds(s, i, tau) and not holds(s, j, tau))
