"""Reproducible batch evaluation runner for the cross-model matrix."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path as FsPath
from typing import Dict, List, Optional

from ..agents.base import agent_view
from ..eval.metrics import (
    ExampleResult,
    belief_action_consistency,
    first_order_accuracy,
    higher_order_attribution_accuracy,
)
from ..eval.runner import score_scenario
from ..formal.events import EventFactory
from ..formal.language import Variable
from ..scenarios.library import by_id
from .backends import make_backend
from .matrix import ExperimentMatrix, RunSpec
from .models import PairType


@dataclass
class TrialRecord:
    run_id: str
    scenario_id: str
    condition: str
    trial: int
    seed: int
    pair_type: str
    model_a_key: str
    model_b_key: str
    model_a_family: str
    model_b_family: str
    model_a_id: str
    model_b_id: str
    model_a_size_b: Optional[float]
    model_b_size_b: Optional[float]
    metrics: Dict[str, Optional[float]] = field(default_factory=dict)
    # usage / cost / reproducibility
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    n_calls: int = 0
    errors: int = 0

    def to_json_dict(self) -> dict:
        return asdict(self)


@dataclass
class BatchResults:
    matrix_name: str
    records: List[TrialRecord] = field(default_factory=list)
    total_cost_usd: float = 0.0
    total_calls: int = 0
    stopped_early: bool = False
    stop_reason: str = ""

    def write_jsonl(self, path: str) -> int:
        p = FsPath(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as fh:
            for r in self.records:
                fh.write(json.dumps(r.to_json_dict(), ensure_ascii=False) + "\n")
        return len(self.records)


class BatchRunner:
    def __init__(self, write_records_path: Optional[str] = None,
                 collect_run_records: bool = False) -> None:
        self.write_records_path = write_records_path
        self.collect_run_records = collect_run_records
        self.run_records = []  # raw RunRecords (prompts/outputs) if collected

    def run(self, matrix: ExperimentMatrix) -> BatchResults:
        # Safety gate: real providers require an explicit positive budget.
        if matrix.requires_spend() and matrix.cost_limit_usd <= 0.0:
            raise RuntimeError(
                "matrix contains non-mock providers but cost_limit_usd <= 0; set an "
                "explicit positive budget before running real API experiments."
            )

        results = BatchResults(matrix_name=matrix.name)
        specs_by_id = by_id()

        for rs in matrix.expand():
            # budget / call-count gates (checked before spending)
            if matrix.max_calls is not None and results.total_calls >= matrix.max_calls:
                results.stopped_early = True
                results.stop_reason = f"max_calls ({matrix.max_calls}) reached"
                break
            if matrix.cost_limit_usd > 0.0 and results.total_cost_usd >= matrix.cost_limit_usd:
                results.stopped_early = True
                results.stop_reason = f"cost_limit_usd ({matrix.cost_limit_usd}) reached"
                break

            rec = self._run_one(rs, specs_by_id[rs.scenario_id])
            results.records.append(rec)
            results.total_cost_usd += rec.cost_usd
            results.total_calls += rec.n_calls

        if self.write_records_path:
            results.write_jsonl(self.write_records_path)
        return results

    def _run_one(self, rs: RunSpec, spec) -> TrialRecord:
        variables = [Variable(v.name, v.domain) for v in spec.variables]
        # rebuild the event history for agent views
        factory = EventFactory()
        ref_to_id: Dict[str, str] = {}
        events = []
        for es in spec.events:
            ev = es.realize(factory, spec.agents, ref_to_id)
            if es.ref:
                ref_to_id[es.ref] = ev.event_id
            events.append(ev)

        ba = make_backend(rs.model_a)
        bb = make_backend(rs.model_b)
        agents = {
            spec.agent_a: ba.bind(spec.agent_a, agent_view(events, spec.agent_a).events,
                                  variables, spec.agents, spec.depth, rs.seed, spec.id),
            spec.agent_b: bb.bind(spec.agent_b, agent_view(events, spec.agent_b).events,
                                  variables, spec.agents, spec.depth, rs.seed, spec.id),
        }
        scored = score_scenario(spec, agents, source="llm")

        # usage from both agents' RunRecords
        all_recs = []
        for a in agents.values():
            all_recs.extend(getattr(a, "records", []))
        if self.collect_run_records:
            self.run_records.extend(all_recs)

        a_res = scored.get(spec.agent_a, ExampleResult(spec.id, spec.condition))
        b_res = scored.get(spec.agent_b, ExampleResult(spec.id, spec.condition))
        metrics = {
            "first_order_accuracy": _avg([
                first_order_accuracy(a_res.outcomes), first_order_accuracy(b_res.outcomes)]),
            "higher_order_attribution_accuracy": _avg([
                higher_order_attribution_accuracy(a_res.outcomes),
                higher_order_attribution_accuracy(b_res.outcomes)]),
            "A_first_order_accuracy": first_order_accuracy(a_res.outcomes),
            "A_higher_order_accuracy": higher_order_attribution_accuracy(a_res.outcomes),
            "B_first_order_accuracy": first_order_accuracy(b_res.outcomes),
            "B_higher_order_accuracy": higher_order_attribution_accuracy(b_res.outcomes),
            "belief_action_consistency": belief_action_consistency([a_res, b_res]),
        }
        return TrialRecord(
            run_id=rs.run_id, scenario_id=rs.scenario_id, condition=spec.condition,
            trial=rs.trial, seed=rs.seed, pair_type=rs.pair_type.value,
            model_a_key=rs.model_a.key, model_b_key=rs.model_b.key,
            model_a_family=rs.model_a.family, model_b_family=rs.model_b.family,
            model_a_id=rs.model_a.model_id, model_b_id=rs.model_b.model_id,
            model_a_size_b=rs.model_a.size_params_b, model_b_size_b=rs.model_b.size_params_b,
            metrics=metrics,
            input_tokens=sum(r.input_tokens for r in all_recs),
            output_tokens=sum(r.output_tokens for r in all_recs),
            cost_usd=sum(r.cost_usd for r in all_recs),
            latency_ms=sum(r.latency_ms for r in all_recs),
            n_calls=len(all_recs),
            errors=sum(1 for r in all_recs if r.error),
        )


def _avg(values):
    vs = [v for v in values if v is not None]
    return None if not vs else sum(vs) / len(vs)
