"""Turn scenarios + agents into scored :class:`ExampleResult` records.

Deterministic and offline when used with :class:`MockAgent`. The same entry
point will drive real LLM agents once the Phase 2 adapter is wired in: it only
depends on the :class:`~epistemic_hysteresis.agents.base.Agent` protocol.
"""

from __future__ import annotations

from typing import Dict, List, Sequence

from ..agents.base import Agent, agent_view
from ..agents.mock import MockAgent
from ..formal.language import Path, Variable
from ..formal.oracle import SymbolicOracle
from ..scenarios.schema import ScenarioSpec
from .metrics import ExampleResult, QueryOutcome


def _self_rooted_paths(agent: str, other: str, depth: int) -> List[Path]:
    """(agent,), (agent, other), (agent, other, agent), ... up to depth."""
    chain = [agent, other, agent, other, agent]
    return [tuple(chain[:k]) for k in range(1, depth + 1)]


def score_scenario(spec: ScenarioSpec, agents: Dict[str, Agent],
                   source: str = "mock") -> Dict[str, ExampleResult]:
    """Ask each agent its self-rooted queries and grade against the oracle.

    ``agents`` maps agent name -> an object implementing the Agent protocol.
    Returns one :class:`ExampleResult` per agent.
    """
    oracle = spec.oracle()
    world = oracle.value((), spec.query_variable)
    results: Dict[str, ExampleResult] = {}

    a, b = spec.agent_a, spec.agent_b
    pairs = [(a, b), (b, a)]
    for me, other in pairs:
        if me not in agents:
            continue
        agent = agents[me]
        res = ExampleResult(scenario_id=spec.id, condition=spec.condition, source=source)
        for path in _self_rooted_paths(me, other, spec.depth):
            res.outcomes.append(QueryOutcome(
                path=path,
                var=spec.query_variable,
                order=len(path),
                world_value=world,
                oracle_value=oracle.value(path, spec.query_variable),
                agent_value=agent.answer_value(path, spec.query_variable),
                source=source,
            ))
        results[me] = res

    # Q6: decision rule for the designated decision-maker (agent_a), evaluated
    # against its own beliefs (action_taken) and reported alongside the
    # normative action implied by the oracle.
    if spec.action_formula and hasattr(agents.get(a), "subjective_oracle"):
        subjective = agents[a].subjective_oracle()
        results[a].action_by_beliefs = (
            spec.action_if_true if subjective.holds(spec.action_formula) else spec.action_if_false
        )
        results[a].action_taken = results[a].action_by_beliefs  # mock acts on its beliefs
    return results


def score_with_mocks(spec: ScenarioSpec, style: str = "rational") -> Dict[str, ExampleResult]:
    variables = [Variable(v.name, v.domain) for v in spec.variables]
    # Rebuild events from the spec to feed per-agent views.
    from ..formal.events import EventFactory

    factory = EventFactory()
    ref_to_id: Dict[str, str] = {}
    built = []
    for es in spec.events:
        ev = es.realize(factory, spec.agents, ref_to_id)
        if es.ref:
            ref_to_id[es.ref] = ev.event_id
        built.append(ev)

    agents: Dict[str, Agent] = {}
    for name in spec.agents:
        agents[name] = MockAgent(name, agent_view(built, name), variables,
                                 spec.agents, spec.depth, style=style)
    return score_scenario(spec, agents, source="mock")
