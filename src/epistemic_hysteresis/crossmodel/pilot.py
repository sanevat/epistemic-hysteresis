"""Pilot orchestration: C0-C3 across validated scenarios and model pairs.

Runs each (model_pair x scenario x trial) through the
:class:`~epistemic_hysteresis.agents.controller.ConversationController` (so
probes are non-invasive and every raw output / cost is logged), aggregates
metrics by condition and pair type, and writes one :class:`SessionLog` per run to
JSONL.

SAFETY. Paid API calls require BOTH an explicit positive ``cost_limit_usd`` in
the matrix AND ``approve_spend=True`` passed by the caller. A ``dry_run`` returns
the execution plan (counts, providers, models, estimated tokens) WITHOUT making
any call. The default pilot matrix is all-mock and free.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..agents.controller import ConversationController
from ..scenarios.library import by_id
from .backends import make_backend
from .matrix import ExperimentMatrix, RunSpec


@dataclass
class PilotSummary:
    matrix_name: str
    n_runs: int
    total_cost_usd: float = 0.0
    total_calls: int = 0
    stopped_early: bool = False
    stop_reason: str = ""
    # metric -> {group -> [values]}
    by_condition: Dict[str, List[float]] = field(default_factory=dict)
    by_pairtype: Dict[str, List[float]] = field(default_factory=dict)
    parse_failures: int = 0


def plan_pilot(matrix: ExperimentMatrix) -> dict:
    runs = matrix.expand()
    providers = sorted({m.provider for m in matrix.models})
    models = sorted({f"{m.key}:{m.model_id}@{m.provider}" for m in matrix.models})
    # each run issues 6 probe calls at depth 3 (2 agents x 3 nesting depths)
    return {
        "matrix": matrix.name,
        "n_runs": len(runs),
        "requires_spend": matrix.requires_spend(),
        "cost_limit_usd": matrix.cost_limit_usd,
        "max_calls": matrix.max_calls,
        "providers": providers,
        "models": models,
        "trials": matrix.n_trials,
        "scenarios": matrix.scenario_ids,
        "est_probe_calls": len(runs) * 6,
    }


def run_pilot(matrix: ExperimentMatrix, out_sessions: Optional[str] = None,
              approve_spend: bool = False, runs: Optional[List[RunSpec]] = None,
              out_raw: Optional[str] = None) -> PilotSummary:
    """``runs`` overrides the default ``matrix.expand()`` order (e.g. a
    counterbalanced interleaving); ``out_raw`` appends every invocation's full
    prompt/output/payload to a JSONL."""
    if matrix.requires_spend():
        if matrix.cost_limit_usd <= 0.0:
            raise RuntimeError("real providers present but cost_limit_usd <= 0; set a budget.")
        if not approve_spend:
            raise RuntimeError(
                "real providers present; refusing to spend without explicit approval "
                "(pass approve_spend=True / --execute).")

    specs = by_id()
    summary = PilotSummary(matrix_name=matrix.name, n_runs=0)
    for rs in (runs if runs is not None else matrix.expand()):
        if matrix.max_calls is not None and summary.total_calls >= matrix.max_calls:
            summary.stopped_early = True
            summary.stop_reason = f"max_calls ({matrix.max_calls}) reached"
            break
        if matrix.cost_limit_usd > 0 and summary.total_cost_usd >= matrix.cost_limit_usd:
            summary.stopped_early = True
            summary.stop_reason = f"cost_limit_usd ({matrix.cost_limit_usd}) reached"
            break

        spec = specs[rs.scenario_id]
        backends = {spec.agent_a: make_backend(rs.model_a),
                    spec.agent_b: make_backend(rs.model_b)}
        log = ConversationController(spec, backends, seed=rs.seed, raw_records_path=out_raw).run()
        if out_sessions:
            log.append_jsonl(out_sessions)

        summary.n_runs += 1
        summary.total_cost_usd += log.usage.get("cost_usd", 0.0)
        summary.total_calls += int(log.usage.get("n_calls", 0))
        summary.parse_failures += int(round((log.metrics.get("parse_failure_rate") or 0.0)
                                            * max(1, len(log.probes))))
        for m in ("A_higher_order_accuracy", "B_higher_order_accuracy"):
            v = log.metrics.get(m)
            if v is not None:
                summary.by_condition.setdefault(rs.scenario_id, []).append(v)
                summary.by_pairtype.setdefault(rs.pair_type.value, []).append(v)
    return summary
