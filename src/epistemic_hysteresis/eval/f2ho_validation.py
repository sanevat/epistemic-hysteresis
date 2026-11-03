"""Validation of the F2-HO family: equivalence, depth foils, shortcut resistance.

Three independent depth checks per probe (conservative policy unless stated):

1. **Effective depth** (``f2_equivalence.effective_depth``): the target changes
   at the last nesting step, so a shallower reading of the question gives a
   different answer.
2. **Shortcut resistance**: none of a fixed set of heuristics that avoid
   higher-order reasoning (own-belief echo, world truth, reality projection,
   one-level truncation, recency, other-agent's-last-assertion, majority value)
   reproduces the target of every higher-order probe.
3. **Counterfactual depth foil**: a minimal edit of the history (delete one event,
   keeping the history well formed) changes the probe's target while leaving the
   targets of all its proper prefixes unchanged -- the probe is sensitive to
   information that exists only at its own nesting depth.
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional, Sequence

from ..agents.base import agent_view
from ..formal.events import EventKind
from ..scenarios.f2_ho import (
    HO_CONDITIONS, HO_PARAPHRASES, build_ho_scenario, ho_cells, ho_expected_targets,
)
from ..scenarios.f2_timing import ROLE_ASSIGNMENTS, probe_paths
from ..scenarios.replay import variant
from ..scenarios.schema import ScenarioSpec
from .f2_equivalence import (
    POLICIES, build_state, classify, compare, effective_depth, misbelief_duration,
    probe_targets, realize,
)

HO_CONTRASTS = [("HOa", "HOb", "PRIMARY: private-correction timing"),
                ("HOr", "HOb", "timing at matched correction recency"),
                ("HOa", "HOr", "recency / post-correction continuation at matched lag"),
                ("HOa", "HOc", "clean structural control (NOT equivalent by design)"),
                ("HOb", "HOc", "clean structural control (NOT equivalent by design)")]


def _p(path) -> str:
    return "".join(path)


# --------------------------------------------------------------------------- #
# Shortcut heuristics
# --------------------------------------------------------------------------- #
def shortcut_answers(spec: ScenarioSpec, path: Sequence[str]) -> Dict[str, str]:
    """What each non-higher-order heuristic would answer for ``path``."""
    q = spec.query_variable
    t = {k: v for k, v in probe_targets(spec).items()}
    me = path[0]
    view = [e for e in agent_view(realize(spec), me).events if e.variable == q]
    vals = [e.value for e in view if e.value is not None]
    other_asserts = [e.value for e in view if e.speaker not in (None, me)
                     and e.kind in (EventKind.CLAIM, EventKind.ACKNOWLEDGMENT)]
    world = next(v.world_value for v in spec.variables if v.name == q)
    return {
        "own_first_order_echo": t[me],
        "world_truth": world,
        "reality_projection": t[path[-1]],         # innermost agent's actual belief
        "truncate_one_level": t[_p(path[:-1])] if len(path) > 1 else t[me],
        "most_recent_value_seen": vals[-1] if vals else "UNKNOWN",
        "other_agents_last_assertion": other_asserts[-1] if other_asserts else "UNKNOWN",
        "majority_value_seen": Counter(vals).most_common(1)[0][0] if vals else "UNKNOWN",
        "always_unknown_when_nested": "UNKNOWN",
    }


def shortcut_table(spec: ScenarioSpec) -> Dict[str, Dict[str, bool]]:
    """probe -> heuristic -> does the heuristic hit the target?"""
    t = probe_targets(spec)
    return {_p(p): {h: (a == t[_p(p)]) for h, a in shortcut_answers(spec, p).items()}
            for p in probe_paths(spec.agent_a, spec.agent_b) if len(p) >= 2}


def shortcut_scores(spec: ScenarioSpec) -> Dict[str, float]:
    """Fraction of the 4 higher-order probes each heuristic gets right."""
    table = shortcut_table(spec)
    hs = next(iter(table.values())).keys()
    return {h: sum(row[h] for row in table.values()) / len(table) for h in hs}


# --------------------------------------------------------------------------- #
# Counterfactual depth foils
# --------------------------------------------------------------------------- #
def _well_formed_deletion(spec: ScenarioSpec, i: int) -> Optional[ScenarioSpec]:
    ref = spec.events[i].ref
    rest = [e for j, e in enumerate(spec.events) if j != i]
    if ref and any(e.target == ref or e.acknowledges == ref for e in rest):
        return None  # would orphan a retraction / acknowledgment
    return variant(spec, rest, f"del{i}")


def counterfactual_foil(spec: ScenarioSpec, path: Sequence[str]) -> Optional[dict]:
    """A single-event deletion that changes ``path``'s target but no prefix target."""
    q = spec.query_variable
    base = build_state(spec, POLICIES[0])
    prefixes = [path[:k] for k in range(1, len(path))]
    for i, ev in enumerate(spec.events):
        if ev.variable not in (None, q):
            continue  # filler events cannot matter
        cf = _well_formed_deletion(spec, i)
        if cf is None:
            continue
        st = build_state(cf, POLICIES[0])
        if (st.believed_value(path, q) != base.believed_value(path, q)
                and all(st.believed_value(p, q) == base.believed_value(p, q) for p in prefixes)):
            return {"delete_index": i, "delete_kind": ev.kind.value, "delete_ref": ev.ref,
                    "target_before": str(base.believed_value(path, q)),
                    "target_after": str(st.believed_value(path, q))}
    return None


# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #
def ho_report() -> dict:
    cells = ho_cells()
    rep: dict = {"cells": {}, "contrasts": [], "policies": [p.value for p in POLICIES]}
    for sid, cell in cells.items():
        cond = sid.split("_", 1)[0]
        spec = build_ho_scenario(cond, cell.source, cell.paraphrase)
        rep["cells"][sid] = {
            **cell.as_dict(),
            "hand_derived_targets": ho_expected_targets(cond, cell.source,
                                                         HO_PARAPHRASES[cell.paraphrase]),
            "targets_by_policy": {p.value: probe_targets(spec, p) for p in POLICIES},
            "effective_depth": {_p(p): effective_depth(spec, p) for p in probe_paths()},
            "shortcut_scores": shortcut_scores(spec),
            "shortcut_table": shortcut_table(spec),
            "counterfactual_foils": {_p(p): counterfactual_foil(spec, p)
                                     for p in probe_paths() if len(p) >= 2},
            "misbelief_duration": misbelief_duration(spec, cell.wrong),
        }
    for para in HO_PARAPHRASES:
        for src in ROLE_ASSIGNMENTS:
            for c1, c2, label in HO_CONTRASTS:
                r = compare(build_ho_scenario(c1, src, para), build_ho_scenario(c2, src, para))
                r.update(contrast=f"{c1} vs {c2}", label=label, source=src, paraphrase=para,
                         classification=classify(r))
                rep["contrasts"].append(r)
    return rep


def _role(value: str, cell: dict) -> str:
    return {cell["truth"]: "TRUTH", cell["wrong"]: "WRONG"}.get(value, value)


def ho_summary(rep: dict) -> dict:
    """Collapse per-block results, asserting invariance across role x paraphrase."""
    out = {"contrasts": {}, "conditions": {}}
    for r in rep["contrasts"]:
        row = {"classification": r["classification"], "label": r["label"],
               "event_multiset_equal": r["event_multiset_equal"],
               "message_multiset_equal": all(r["message_multiset_equal"].values()),
               "continuations": {k: v for k, v in r["L5_continuations_equal"].items()}}
        prev = out["contrasts"].setdefault(r["contrast"], {**row, "prompt_chars_equal": {}})
        if {k: v for k, v in prev.items() if k != "prompt_chars_equal"} != row:
            raise AssertionError(f"{r['contrast']} not invariant across blocks")
        # value-token lengths differ by paraphrase (RED/BLUE vs NORTH/SOUTH)
        prev["prompt_chars_equal"][r["paraphrase"]] = r["prompt_chars_equal"]
    for sid, c in rep["cells"].items():
        cond = sid.split("_", 1)[0]
        row = {"effective_depth": c["effective_depth"],
               "max_shortcut_score": max(c["shortcut_scores"].values()),
               "foils_found": {k: v is not None for k, v in c["counterfactual_foils"].items()},
               "target_roles": sorted({_role(v, c) for v in
                                       c["targets_by_policy"]["conservative"].values()})}
        if c["source"] == "A":  # role-labelled paths mirror for source B
            prev = out["conditions"].setdefault(cond, row)
            if prev != row:
                raise AssertionError(f"{cond} not invariant across paraphrases")
    return out


__all__ = ["ho_report", "ho_summary", "shortcut_table", "shortcut_scores",
           "counterfactual_foil", "HO_CONTRASTS", "HO_CONDITIONS"]
