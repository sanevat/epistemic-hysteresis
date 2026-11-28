"""Validation for F2-HO-R"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from .baselines import all_answers
from .model import (
    UNKNOWN, Probe, System, agent_rooted_equivalent, bisim_classes, holds, language,
    standard_probes, target_formula,
)
from .protocol import Item, build_system
from .render import render_prompt


def semantic_checks(item: Item) -> Dict[str, bool]:
    """Properties that must hold for every run of the system."""
    sys, _ = build_system(item)
    out = {"belief_consistent_D": True, "positive_introspection_B": True,
           "negative_introspection_B": True, "knowledge_factive_T": True,
           "knowledge_implies_belief": True, "cells_partition": True}
    for i, r in enumerate(sys.runs):
        for a in sys.agents:
            bs, cell = sys.belief_set(a, i), sys.cell(a, i)
            out["belief_consistent_D"] &= bool(bs)
            out["knowledge_factive_T"] &= i in cell
            out["cells_partition"] &= all(sys.cell(a, j) == cell for j in cell)
            # 4 and 5 for belief: belief sets are constant on the cell
            out["positive_introspection_B"] &= all(sys.belief_set(a, j) == bs for j in bs)
            out["negative_introspection_B"] &= all(sys.belief_set(a, j) == bs for j in cell)
            kv, bv = sys.value(i, (("K", a),)), sys.value(i, (("B", a),))
            out["knowledge_implies_belief"] &= (kv == UNKNOWN or kv == bv)
            if kv != UNKNOWN:
                out["knowledge_factive_T"] &= kv == r.fact(sys.var)
    return out


def accessibility(item: Item) -> Dict[str, object]:
    """For every agent and probe"""
    sys, _ = build_system(item)
    ok_target = ok_inj = True
    n_states = 0
    for p in standard_probes():
        a = p.agent
        texts: Dict[str, tuple] = {}
        for local, cell in sys._cells[a].items():
            n_states += 1
            tv = {sys.value(j, p.ops) for j in cell}
            ok_target &= len(tv) == 1
            t = render_prompt(item, local, p)
            if t in texts and texts[t] != local:
                ok_inj = False
            texts[t] = local
    return {"target_constant_on_cells": ok_target, "rendering_injective": ok_inj,
            "local_states_checked": n_states}


def certificate(item: Item, probe: Probe, surface: bool = True) -> dict:
    """Find r' in the same system with the asked agent's depth-(k-1) theory equal"""
    sys, i = build_system(item)
    X, k = probe.agent, probe.depth
    t_i = sys.value(i, probe.ops)
    lang = [f for f in language(sys.agents, sys.domain, max(0, k - 2))]
    from .model import box
    lower = [box(op, X, f) for op in ("B", "K") for f in lang]
    tau = target_formula(sys, probe.ops, t_i)
    base_i = _shallow(sys, i, probe)
    classes = bisim_classes([sys, sys], max(0, k - 2))
    best = None
    for j in range(len(sys.runs)):
        if j == i or sys.value(j, probe.ops) == t_i:
            continue
        if not agent_rooted_equivalent(sys, i, sys, j, X, k - 1, classes):
            continue
        agree = all(holds(sys, i, f) == holds(sys, j, f) for f in lower)
        tau_ok = holds(sys, i, tau) and not holds(sys, j, tau)
        if not (agree and tau_ok):
            continue
        matched = _shallow(sys, j, probe) == base_i if surface else False
        cand = {"r_prime": dict(sys.runs[j].hidden), "target_actual": t_i,
                "target_r_prime": sys.value(j, probe.ops), "lower_formulas_checked": len(lower),
                "surface_matched": matched}
        if best is None or (matched and not best["surface_matched"]):
            best = cand
        if matched:
            break
    status = ("NONE" if best is None else
              "CERTIFIED_SURFACE_MATCHED" if best["surface_matched"] else "CERTIFIED")
    return {"item": item.item_id, "probe": probe.key, "depth": k, "status": status, **(best or {})}


def _shallow(sys, j, probe):
    """Answers of the baselines that read only the asked agent's local state"""
    from .baselines import flat_commitment, latest_message, recursive_perspective
    me = probe.agent
    other = "B" if me == "A" else "A"
    local = sys.runs[j].local(me)
    rec = recursive_perspective(local, probe, me=me, other=other)
    return {"latest_message": latest_message(local, probe),
            "flat_commitment": flat_commitment(local, probe),
            "recursive_perspective": rec,
            "recursive_pessimistic": recursive_perspective(local, probe, me=me, other=other,
                                                           pessimistic=True),
            "skeptical_composite": UNKNOWN if probe.kind == "knowledge" else rec,
            "always_unknown": UNKNOWN}


def verify_certificate(item: Item, cert: dict) -> bool:
    if not cert.get("status", "").startswith("CERTIFIED"):
        return False
    sys, i = build_system(item)
    from .model import PROBE_SETS
    probe = next(p for ps in PROBE_SETS.values() for p in ps() if p.key == cert["probe"])
    j = sys.index(next(r for r in sys.runs if dict(r.hidden) == cert["r_prime"]))
    k = probe.depth
    lower = agent_rooted_equivalent(sys, i, sys, j, probe.agent, k - 1)
    upper = agent_rooted_equivalent(sys, i, sys, j, probe.agent, k)
    tau = target_formula(sys, probe.ops, sys.value(i, probe.ops))
    return (lower and not upper and sys.value(i, probe.ops) != sys.value(j, probe.ops)
            and holds(sys, i, tau) and not holds(sys, j, tau))


def difficulty(item: Item, probe: Probe) -> dict:
    sys, i = build_system(item)
    op, a = probe.ops[0]
    succ = sys.successors(op, a, i)
    inner = probe.ops[1:]
    inner_vals = sorted({sys.value(j, inner) for j in succ}) if inner else []
    nodes = [0]

    def count(j, chain):
        nodes[0] += 1
        if chain:
            o, ag = chain[0]
            for x in sys.successors(o, ag, j):
                count(x, chain[1:])
    count(i, probe.ops)
    trunc = sys.value(i, probe.ops[:-1]) if probe.depth > 1 else None
    return {"cell_size": len(sys.cell(a, i)), "belief_set_size": len(sys.belief_set(a, i)),
            "successors": len(succ), "inner_values_over_successors": inner_vals,
            "explanation_tie": len(inner_vals) > 1, "evaluation_tree_nodes": nodes[0],
            "truncated_chain_gives_target": trunc == sys.value(i, probe.ops) if trunc else None,
            "knowledge_differs_from_belief": (
                sys.value(i, (("B", a),) + inner) != sys.value(i, (("K", a),) + inner)
                if inner else None)}


def layout_equivalence(item_a: Item, item_b: Item, depth: int = 3) -> dict:
    """Pointed equivalence of the actual runs AND global equivalence"""
    s1, i1 = build_system(item_a)
    s2, i2 = build_system(item_b)
    lv = bisim_classes([s1, s2], depth)[depth]
    pointed = lv[0][i1] == lv[1][i2]
    glob = all(lv[0][s1.index(r)] == lv[1][s2._index[r.hidden]] for r in s1.runs)
    targets_equal = all(s1.value(i1, p.ops) == s2.value(i2, p.ops) for p in standard_probes())
    return {"pointed_bisimilar_depth": pointed, "global_bisimilar_depth": glob,
            "all_probe_targets_equal": targets_equal, "n_runs": [len(s1.runs), len(s2.runs)]}


def item_report(item: Item) -> dict:
    sys, i = build_system(item)
    probes = standard_probes()
    return {
        "item": item.item_id, "targets": {p.key: sys.value(i, p.ops) for p in probes},
        "semantics": semantic_checks(item), "accessibility": accessibility(item),
        "certificates": {p.key: certificate(item, p) for p in probes if p.depth >= 2},
        "difficulty": {p.key: difficulty(item, p) for p in probes if p.depth >= 2},
        "baselines": {p.key: all_answers(item, p, sys, i) for p in probes if p.depth >= 2},
    }
