"""Construct-validity hardening report: original binary F2-HO vs hardened ternary.

* Shortcut comparison: each heuristic in ``depth_certificates.heuristic_answers``
  is scored on the 4 higher-order probes of the original binary HO and of both
  hardened profiles, plus ``pattern_transfer`` (memorize the binary profile's
  target roles, apply them elsewhere).
* A heuristic is ELIMINATED for a probe when it is wrong on the benchmark item
  itself, or a surface-matched depth certificate shows it must be wrong on one
  history of an indistinguishable pair.
* Depth certificates for every higher-order probe of every causal cell
  (a, b, r; plus c). Each is searched once per (family, profile, condition) on the
  source-A / first-paraphrase cell, then carried to the mirrored and relabeled
  cells and re-verified there.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from ..scenarios.f2_ho import HO_PARAPHRASES, build_ho_scenario
from ..scenarios.f2_ho_ternary import T_CONDITIONS, T_PARAPHRASES, build_t_scenario
from ..scenarios.f2_timing import ROLE_ASSIGNMENTS
from .depth_certificates import find_certificate, heuristic_answers, transform_certificate
from .f2_equivalence import effective_depth, probe_targets

HO_PROBES = [("A", "B"), ("A", "B", "A"), ("B", "A"), ("B", "A", "B")]
MIRROR = {"A": "B", "B": "A"}


def _role(value: str, truth: str, wrong: str, distractor=None) -> str:
    return {truth: "T", wrong: "W", distractor: "D"}.get(value, value)


def _items() -> Dict[str, tuple]:
    """Evaluation items for the comparison (source A, first paraphrase)."""
    return {
        "binary_HO": (build_ho_scenario("HOb", "A", "p0"), "BLUE", "RED", None),
        "hardened_U": (build_t_scenario("U", "b", "A", "t0"), "BLUE", "RED", "GREEN"),
        "hardened_D": (build_t_scenario("D", "b", "A", "t0"), "BLUE", "RED", "GREEN"),
        "hardened_wU": (build_t_scenario("U", "w", "A", "t0"), "BLUE", "RED", "GREEN"),
        "hardened_wD": (build_t_scenario("D", "w", "A", "t0"), "BLUE", "RED", "GREEN"),
    }


def pattern_transfer() -> Dict[str, str]:
    """Target ROLES of the binary profile, per probe (what a memorizer learns)."""
    spec, T, W, _ = _items()["binary_HO"]
    t = probe_targets(spec)
    return {"".join(p): _role(t["".join(p)], T, W) for p in HO_PROBES}


def shortcut_comparison() -> dict:
    learnt = pattern_transfer()
    out: Dict[str, dict] = {}
    for name, (spec, T, W, D) in _items().items():
        t = probe_targets(spec)
        per = {}
        for p in HO_PROBES:
            key = "".join(p)
            ans = heuristic_answers(spec, p)
            ans["pattern_transfer_from_binary"] = {"T": T, "W": W, "D": D}.get(learnt[key], learnt[key])
            per[key] = {h: a == t[key] for h, a in ans.items()}
        heur = next(iter(per.values())).keys()
        out[name] = {"per_probe_hits": per,
                     "score": {h: sum(per[k][h] for k in per) / len(per) for h in heur},
                     "targets": {k: _role(t[k], T, W, D) for k in per}}
    hard = ("hardened_U", "hardened_D", "hardened_wU", "hardened_wD")
    pooled = {h: sum(out[k]["score"][h] for k in hard) / len(hard)
              for h in out["hardened_U"]["score"]}
    out["hardened_pooled_score"] = pooled
    out["best_single_heuristic"] = {
        k: max(v["score"].items(), key=lambda kv: kv[1]) for k, v in out.items()
        if isinstance(v, dict) and "score" in v}
    out["best_single_heuristic"]["hardened_pooled"] = max(pooled.items(), key=lambda kv: kv[1])
    return out


# --------------------------------------------------------------------------- #
# Certificates for every cell
# --------------------------------------------------------------------------- #
def _cells():
    """(family, profile, condition) -> {(source, paraphrase): spec builder args}."""
    groups = []
    for cond in ("HOa", "HOb", "HOr", "HOc"):
        groups.append(("F2HO", "", cond, lambda s, p, c=cond: build_ho_scenario(c, s, p),
                       list(HO_PARAPHRASES), "p0"))
    for prof, conds in T_CONDITIONS.items():
        for cond in conds:
            if cond in ("n", "w"):
                continue  # all targets T: no depth-bearing probe (diagnostic controls)
            groups.append(("F2HOT", prof, cond,
                           lambda s, p, pr=prof, c=cond: build_t_scenario(pr, c, s, p),
                           list(T_PARAPHRASES), "t0"))
    return groups


def _maps(family: str, src_para: str, dst_para: str):
    P = HO_PARAPHRASES if family == "F2HO" else T_PARAPHRASES
    a, b = P[src_para], P[dst_para]
    vals = {a.truth: b.truth, a.wrong: b.wrong}
    if family == "F2HOT":
        vals[a.distractor] = b.distractor
    return vals, {a.variable: b.variable}


def all_certificates() -> dict:
    report = {"groups": [], "totals": defaultdict(int)}
    for family, prof, cond, build, paras, base_para in _cells():
        base = build("A", base_para)
        group = {"family": family, "profile": prof, "condition": cond, "probes": {}}
        for p in HO_PROBES:
            key = "".join(p)
            if effective_depth(base, p) < len(p):
                group["probes"][key] = {"status": "NOT_DEPTH_BEARING",
                                        "effective_depth": effective_depth(base, p)}
                report["totals"]["not_depth_bearing"] += 6
                continue
            cert = find_certificate(base, p)
            entry = {"status": cert["status"], "edit": cert.get("edit"),
                     "holds_by_policy": cert.get("holds_by_policy"),
                     "unmatched_heuristics": cert.get("surface", {}).get("unmatched_heuristics"),
                     "derived": {}}
            if cert["status"] != "NONE":
                for src in ROLE_ASSIGNMENTS:
                    for para in paras:
                        target = build(src, para)
                        vmap, varmap = _maps(family, base_para, para)
                        amap = MIRROR if src == "B" else {"A": "A", "B": "B"}
                        d = transform_certificate(cert, target, amap, vmap, varmap)
                        entry["derived"][f"src{src}:{para}:{d['probe']}"] = d["verified"]
                        report["totals"]["verified" if d["verified"] else "failed"] += 1
                        if d["verified"] and cert["status"] == "CERTIFIED_SURFACE_MATCHED":
                            report["totals"]["surface_matched"] += 1
            else:
                report["totals"]["none"] += 6
            entry["base_certificate"] = cert
            group["probes"][key] = entry
        report["groups"].append(group)
    report["totals"] = dict(report["totals"])
    return report


def eliminated_table(comparison: dict, certs: dict) -> Dict[str, Dict[str, Dict[str, bool]]]:
    """item -> probe -> heuristic -> eliminated? (wrong on the item, or refuted by a
    surface-matched certificate of that item's condition 'b')."""
    sm = {}
    for g in certs["groups"]:
        if g["condition"] in ("HOb", "b"):
            item = "binary_HO" if g["family"] == "F2HO" else f"hardened_{g['profile']}"
            for k, e in g["probes"].items():
                sm[(item, k)] = e.get("status") == "CERTIFIED_SURFACE_MATCHED"
    out: Dict[str, Dict[str, Dict[str, bool]]] = {}
    for item in ("binary_HO", "hardened_U", "hardened_D"):
        out[item] = {}
        for k, hits in comparison[item]["per_probe_hits"].items():
            out[item][k] = {h: (not hit) or sm.get((item, k), False) for h, hit in hits.items()}
    return out


def solver_decomposition() -> dict:
    """Which competences each item requires: commitment-store solver variants."""
    from ..scenarios.f2_timing import build_scenario
    from .commitment_solver import commitment_answer

    items = {"F2_public": build_scenario("F2b", "A", "p0"), **{k: v[0] for k, v in _items().items()}}
    variants = {"full (witness+dependency aware)": {},
                "witness_blind": {"witness_aware": False},
                "dependency_blind": {"dependency_aware": False},
                "witness_and_dependency_blind": {"witness_aware": False, "dependency_aware": False}}
    out = {}
    for name, spec in items.items():
        t = probe_targets(spec)
        out[name] = {lab: sum(commitment_answer(spec, p, spec.query_variable, **kw) == t["".join(p)]
                              for p in HO_PROBES) / len(HO_PROBES)
                     for lab, kw in variants.items()}
    return out


def hardening_report() -> dict:
    from ..scenarios.f2_ho_ternary import t_scenarios
    from ..scenarios.library import all_scenarios
    from .commitment_solver import agreement

    comp = shortcut_comparison()
    certs = all_certificates()
    elim = eliminated_table(comp, certs)
    surviving = {item: sorted({h for k in v for h, e in v[k].items() if not e})
                 for item, v in elim.items()}
    # a heuristic survives the HARDENED benchmark only if it is uneliminated on
    # every higher-order probe of BOTH profiles (i.e. it could score perfectly)
    perfect = sorted(h for h in comp["hardened_pooled_score"]
                     if comp["hardened_pooled_score"][h] == 1.0)
    lemma = agreement(all_scenarios())
    return {"shortcut_comparison": comp, "certificates": certs, "eliminated": elim,
            "commitment_solver_agreement_all_scenarios": {k: lemma[k] for k in ("n", "agree", "rate")},
            "solver_decomposition": solver_decomposition(),
            "heuristics_not_eliminated_somewhere": surviving,
            "heuristics_perfect_on_hardened": perfect}
