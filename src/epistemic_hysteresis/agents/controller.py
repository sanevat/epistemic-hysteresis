"""The operational two-agent conversation environment.

A :class:`ConversationController` drives one scenario through two agents:

1. builds the scripted event history from the :class:`ScenarioSpec`;
2. delivers each event only to the agents in its audience, maintaining
   **independent per-agent contexts** (information isolation);
3. after delivery, issues **non-invasive** higher-order belief probes to each
   agent (probes read the agent's fixed view; they never append to it, so they
   cannot contaminate the interaction trajectory);
4. grades every probe against the symbolic oracle and records raw model output,
   parse status, tokens, cost, latency, and reproducibility metadata;
5. emits a :class:`SessionLog` serializable to JSONL.

Design note (research instrument, not a chatbot): the conversation is *scripted*
by the scenario so that information is controlled exactly and the oracle can
grade it. Agents are belief reporters, not protocol improvisers. Free-form
message generation would forfeit matched conditions and oracle-gradability; it is
out of scope for the graded pilot.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path as FsPath
from typing import Dict, List, Optional

from ..eval.metrics import (
    ExampleResult,
    QueryOutcome,
    first_order_accuracy,
    higher_order_attribution_accuracy,
)
from ..formal.events import EventFactory
from ..formal.language import Variable
from ..scenarios.schema import ScenarioSpec
from .base import agent_view


def _self_rooted_paths(agent: str, other: str, depth: int):
    chain = [agent, other, agent, other, agent]
    return [tuple(chain[:k]) for k in range(1, depth + 1)]


@dataclass
class DeliveredMessage:
    step: int
    kind: str
    speaker: Optional[str]
    audience: List[str]
    content: Optional[str]
    witnessed_by: List[str]   # agents whose context this message entered


@dataclass
class ProbeRecord:
    agent: str
    path: str
    order: int
    agent_value: str
    parse_status: str
    oracle_value: str
    world_value: str
    matches_oracle: bool
    matches_truth: bool
    raw_output: str = ""


@dataclass
class SessionLog:
    scenario_id: str
    condition: str
    seed: int
    models: Dict[str, str]
    transcript: List[DeliveredMessage] = field(default_factory=list)
    probes: List[ProbeRecord] = field(default_factory=list)
    oracle_answers: Dict[str, str] = field(default_factory=dict)
    metrics: Dict[str, Optional[float]] = field(default_factory=dict)
    usage: Dict[str, float] = field(default_factory=dict)

    def to_json_dict(self) -> dict:
        d = asdict(self)
        return d

    def append_jsonl(self, path: str) -> None:
        p = FsPath(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(self.to_json_dict(), ensure_ascii=False) + "\n")


class ConversationController:
    def __init__(self, spec: ScenarioSpec, backends: Dict[str, object], seed: int = 0,
                 raw_records_path: Optional[str] = None) -> None:
        self.spec = spec
        self.backends = backends          # {role_name: _Backend}
        self.seed = seed
        # optional JSONL of every model invocation (full prompt, full output, raw
        # provider payload), one row per probe, keyed to scenario/agent/path
        self.raw_records_path = raw_records_path
        self.variables = [Variable(v.name, v.domain) for v in spec.variables]
        self._events = self._build_events()

    def _build_events(self):
        factory = EventFactory()
        ref_to_id: Dict[str, str] = {}
        events = []
        for es in self.spec.events:
            ev = es.realize(factory, self.spec.agents, ref_to_id)
            if es.ref:
                ref_to_id[es.ref] = ev.event_id
            events.append(ev)
        return events

    def run(self, probe: bool = True) -> SessionLog:
        spec = self.spec
        log = SessionLog(
            scenario_id=spec.id, condition=spec.condition, seed=self.seed,
            models={r: getattr(b, "spec", None).model_id if getattr(b, "spec", None) else "?"
                    for r, b in self.backends.items()},
        )

        # 1-2. deliver messages with isolation (build per-agent views)
        for i, ev in enumerate(self._events):
            content = f"{ev.variable}={ev.value}" if ev.variable else (f"retract {ev.target_id}")
            log.transcript.append(DeliveredMessage(
                step=i, kind=ev.kind.value, speaker=ev.speaker,
                audience=sorted(ev.audience), content=content,
                witnessed_by=sorted(a for a in spec.agents if a in ev.audience),
            ))

        # bind each agent to its own (immutable) witnessed view
        agents = {}
        for role in spec.agents:
            view = agent_view(self._events, role).events
            agents[role] = self.backends[role].bind(
                role, view, self.variables, spec.agents, spec.depth, self.seed, spec.id)
            if hasattr(agents[role], "prompt_variant"):
                agents[role].prompt_variant = spec.prompt_variant

        # 3-4. non-invasive probing + grading
        oracle = spec.oracle()
        world = oracle.value((), spec.query_variable)
        log.oracle_answers = {k: str(v) for k, v in spec.queries().answers(oracle).items()}
        results: Dict[str, ExampleResult] = {}
        raw_rows: List[dict] = []
        if probe:
            a, b = spec.agent_a, spec.agent_b
            for me, other in [(a, b), (b, a)]:
                res = ExampleResult(spec.id, spec.condition, source="session")
                for path in _self_rooted_paths(me, other, spec.depth):
                    value, status, rec = agents[me].answer(path, spec.query_variable)
                    oval = oracle.value(path, spec.query_variable)
                    res.outcomes.append(QueryOutcome(
                        path=path, var=spec.query_variable, order=len(path),
                        world_value=world, oracle_value=oval, agent_value=value, source="session"))
                    log.probes.append(ProbeRecord(
                        agent=me, path="".join(path), order=len(path),
                        agent_value=str(value), parse_status=status,
                        oracle_value=str(oval), world_value=str(world),
                        matches_oracle=(value == oval), matches_truth=(value == world),
                        raw_output=(rec.output or "")[:1000]))
                    raw_rows.append({"scenario_id": spec.id, "replicate": self.seed,
                                     "probe_agent": me, "probe_path": "".join(path),
                                     "prompt_variant": spec.prompt_variant,
                                     "parsed_value": str(value), **rec.to_json_dict()})
                results[me] = res

            log.metrics = {
                "A_first_order_accuracy": first_order_accuracy(results[a].outcomes),
                "A_higher_order_accuracy": higher_order_attribution_accuracy(results[a].outcomes),
                "B_first_order_accuracy": first_order_accuracy(results[b].outcomes),
                "B_higher_order_accuracy": higher_order_attribution_accuracy(results[b].outcomes),
                "parse_failure_rate": _parse_failure_rate(log.probes),
            }

        # usage aggregation
        all_recs = [r for ag in agents.values() for r in getattr(ag, "records", [])]
        log.usage = {
            "input_tokens": sum(r.input_tokens for r in all_recs),
            "output_tokens": sum(r.output_tokens for r in all_recs),
            "cost_usd": sum(r.cost_usd for r in all_recs),
            "latency_ms": sum(r.latency_ms for r in all_recs),
            "n_calls": float(len(all_recs)),
            "errors": float(sum(1 for r in all_recs if r.error)),
        }
        if self.raw_records_path and raw_rows:
            p = FsPath(self.raw_records_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("a", encoding="utf-8") as fh:
                for row in raw_rows:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        # record whether any probe contaminated a view (it must not): views are
        # tuples; re-deriving them yields identical content.
        for role in spec.agents:
            assert tuple(agents[role].view_events) == tuple(agent_view(self._events, role).events)
        return log


def _parse_failure_rate(probes: List[ProbeRecord]) -> Optional[float]:
    if not probes:
        return None
    return sum(1 for p in probes if p.parse_status in ("parse_failure", "error")) / len(probes)
