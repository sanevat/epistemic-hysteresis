"""Execution plan for F2 runs: counterbalanced order, exact invocation counts,
and duration factors. Pure planning -- makes no model call."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

from ..agents.base import agent_view
from ..agents.prompting import render_prompt
from ..formal.language import Variable
from ..eval.f2_analysis import design_cells
from ..scenarios.f2_timing import probe_paths
from ..scenarios.library import by_id
from .matrix import ExperimentMatrix, RunSpec

# Observed in the Stage A headless pilot (36 calls, results/stageA_raw.jsonl):
# mean 6.5 s/call; per-session means 5.8-8.0 s. Planning factors only.
OBSERVED_LATENCY_S = {"low": 5.8, "mean": 6.5, "high": 8.0}
COND_ORDER = ("F2a", "F2b", "F2c", "F2r", "F2n", "F2w")


def counterbalanced_runs(matrix: ExperimentMatrix) -> List[RunSpec]:
    """Interleave conditions within each (replicate, source, paraphrase) block and
    alternate their order across blocks (ABBA), so time-of-run drift is not
    aligned with condition. Non-F2 scenarios keep their matrix order, first."""
    cells = design_cells()
    other, blocks = [], defaultdict(list)
    for rs in matrix.expand():
        cell = cells.get(rs.scenario_id)
        if cell is None:
            other.append(rs)
        else:
            blocks[(rs.trial, cell.source, cell.profile, cell.paraphrase,
                    rs.model_a.key, rs.model_b.key)].append(rs)
    ordered = list(other)
    for i, key in enumerate(sorted(blocks)):
        runs = sorted(blocks[key], key=lambda r: COND_ORDER.index(cells[r.scenario_id].condition))
        ordered += runs if i % 2 == 0 else runs[::-1]
    return ordered


def _prompt_chars(scenario_id: str) -> int:
    spec = by_id()[scenario_id]
    from ..eval.f2_equivalence import realize

    events = realize(spec)
    variables = [Variable(v.name, v.domain) for v in spec.variables]
    return sum(len(render_prompt(p[0], agent_view(events, p[0]).events, variables, p,
                                 spec.query_variable, spec.agents, variant=spec.prompt_variant))
               for p in probe_paths(spec.agent_a, spec.agent_b))


def f2_plan(matrix: ExperimentMatrix) -> dict:
    runs = counterbalanced_runs(matrix)
    probes_per_run = len(probe_paths())           # 6: A, AB, ABA, B, BA, BAB
    calls = len(runs) * probes_per_run
    max_retries = max(m.config.max_retries for m in matrix.models)
    timeout_s = max(float(m.config.extra.get("timeout_s", 120)) for m in matrix.models)
    cap = matrix.max_calls
    chars = sum(_prompt_chars(r.scenario_id) for r in runs)
    cells = design_cells()
    by_cond: Dict[str, int] = defaultdict(int)
    for r in runs:
        c = cells.get(r.scenario_id)
        by_cond[(c.condition if c.family == "F2" else f"{c.family}:{c.condition}")
                if c else "other"] += 1
    return {
        "matrix": matrix.name,
        "n_conversations": len(runs),
        "conversations_by_condition": dict(by_cond),
        "probes_per_conversation": probes_per_run,
        "planned_cli_invocations": calls,
        "max_retries_per_probe": max_retries,
        "worst_case_attempts_without_cap": calls * max_retries,
        "hard_attempt_cap_max_calls": cap,
        "retry_headroom_under_cap": (cap - calls) if cap is not None else None,
        "est_prompt_tokens_total": chars // 4,
        "duration_s_expected": {k: round(calls * v) for k, v in OBSERVED_LATENCY_S.items()},
        "duration_s_upper_bound_at_cap": (cap or calls) * timeout_s,
        "order": [r.scenario_id + f"#r{r.trial}" for r in runs],
        "replicate_label": "unseeded (claude headless exposes no seed/temperature)",
    }
