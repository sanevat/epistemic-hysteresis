"""Model backends: bind a :class:`ModelSpec` to an agent over its private view.

A backend produces a *bound model* that implements the
:class:`~epistemic_hysteresis.agents.base.Agent` protocol (``answer_value``) and
records a :class:`RunRecord` per query (prompt, output, tokens, cost, latency).

* :class:`MockBackend` -- deterministic, offline, no credentials. Computes the
  answer from the agent's subjective belief state and (optionally) injects
  seeded errors so repeated-trial uncertainty estimation has real variance to
  estimate. It is an infrastructure stand-in; its numbers are NEVER findings.
* :class:`LLMBackend` -- the real path: render prompt -> adapter.complete ->
  parse. Works for any provider once its :class:`RemoteAdapter._invoke` exists.
"""

from __future__ import annotations

import random
from typing import List, Optional, Sequence

from ..agents.base import Agent
from ..agents.llm import RunRecord, estimate_cost, estimate_tokens, make_adapter
from ..agents.prompting import parse_answer, render_prompt
from ..formal.belief_state import BeliefState
from ..formal.events import Event
from ..formal.language import UNKNOWN, Agent as AgentName
from ..formal.language import BeliefValue, Path, Variable, normalize_path
from ..formal.transitions import apply_history
from .models import ModelSpec


def _subjective_state(view_events: Sequence[Event], variables: Sequence[Variable],
                      agents: Sequence[AgentName], depth: int) -> BeliefState:
    st = BeliefState(agents=tuple(agents), depth=depth)
    for v in variables:
        st.declare(v, v.domain[0])  # placeholder world; self-rooted queries ignore it
    apply_history(st, list(view_events))
    return st


class _BoundModel:
    """Base for bound models; subclasses implement ``_answer``."""

    prompt_variant: int = 0  # set by the controller from ScenarioSpec.prompt_variant

    def __init__(self, spec: ModelSpec, name: AgentName, view_events: Sequence[Event],
                 variables: Sequence[Variable], agents: Sequence[AgentName], depth: int,
                 seed: int, scenario_id: str) -> None:
        self.spec = spec
        self.name = name
        # immutable: probing must never append to or mutate the interaction view
        self.view_events = tuple(view_events)
        self.variables = list(variables)
        self.agents = tuple(agents)
        self.depth = depth
        self.seed = seed
        self.scenario_id = scenario_id
        self.records: List[RunRecord] = []

    def _domain(self, var: str):
        return next(v.domain for v in self.variables if v.name == var)

    def answer_value(self, path: Path, var: str) -> BeliefValue:
        return self.answer(path, var)[0]

    def answer(self, path: Path, var: str):
        """Return (value, status, RunRecord). Non-invasive: never mutates the
        agent's view, so probing cannot contaminate the interaction history."""
        npath = normalize_path(path)
        if not npath or npath[0] != self.name:
            raise ValueError(f"agent {self.name} can only answer self-rooted paths")
        value, record = self._answer(npath, var)
        self.records.append(record)
        return value, record.parse_status, record

    def _answer(self, path: Path, var: str):  # -> (value, RunRecord)
        raise NotImplementedError


class MockBoundModel(_BoundModel):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._state = _subjective_state(self.view_events, self.variables, self.agents, self.depth)

    def subjective_oracle(self):
        from ..formal.oracle import SymbolicOracle

        return SymbolicOracle(self._state)

    def _base_value(self, path: Path, var: str) -> BeliefValue:
        if self.spec.mock_behavior == "naive_first_order":
            return self._state.believed_value((self.name,), var)
        return self._state.believed_value(path, var)

    def _maybe_perturb(self, path: Path, var: str, value: BeliefValue) -> BeliefValue:
        if self.spec.mock_behavior != "stochastic":
            return value
        order = len(path)
        rate = self.spec.error_rate_by_order.get(order, 0.0)
        if rate <= 0.0:
            return value
        rng = random.Random(f"{self.seed}|{self.scenario_id}|{self.name}|{path}|{var}")
        if rng.random() >= rate:
            return value
        alternatives = [d for d in self._domain(var) if d != value] + [UNKNOWN]
        alternatives = [a for a in alternatives if a != value]
        return rng.choice(alternatives) if alternatives else value

    def _answer(self, path: Path, var: str):
        value = self._maybe_perturb(path, var, self._base_value(path, var))
        prompt = render_prompt(self.name, self.view_events, self.variables, path, var, self.agents,
                               variant=self.prompt_variant)
        output = f"ANSWER: {value}"
        itok, otok = estimate_tokens(prompt), estimate_tokens(output)
        rec = RunRecord(
            scenario_id=self.scenario_id, agent=self.name, provider=self.spec.provider,
            model=self.spec.model_id, temperature=self.spec.config.temperature,
            seed=self.seed, prompt=prompt, output=output, model_version=f"{self.spec.model_id}@mock",
            input_tokens=itok, output_tokens=otok,
            cost_usd=estimate_cost(self.spec.model_id, itok, otok),
            latency_ms=self.spec.mock_latency_ms,
            parse_status=("unknown" if value is UNKNOWN else "value"),
        )
        return value, rec


class LLMBoundModel(_BoundModel):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._adapter = make_adapter(self.spec.config)

    def _answer(self, path: Path, var: str):
        prompt = render_prompt(self.name, self.view_events, self.variables, path, var, self.agents,
                               variant=self.prompt_variant)
        rec = self._adapter.complete(prompt, scenario_id=self.scenario_id, agent=self.name)
        if rec.error:
            rec.parse_status = "error"
            return UNKNOWN, rec
        value, status = parse_answer(rec.output, self._domain(var))
        rec.parse_status = status  # raw output is preserved on rec.output
        return value, rec


class _Backend:
    def __init__(self, spec: ModelSpec) -> None:
        self.spec = spec

    def bind(self, name, view_events, variables, agents, depth, seed, scenario_id) -> Agent:
        raise NotImplementedError


class MockBackend(_Backend):
    def bind(self, name, view_events, variables, agents, depth, seed, scenario_id) -> Agent:
        return MockBoundModel(self.spec, name, view_events, variables, agents, depth, seed, scenario_id)


class LLMBackend(_Backend):
    def bind(self, name, view_events, variables, agents, depth, seed, scenario_id) -> Agent:
        return LLMBoundModel(self.spec, name, view_events, variables, agents, depth, seed, scenario_id)


def make_backend(spec: ModelSpec) -> _Backend:
    return MockBackend(spec) if spec.is_mock() else LLMBackend(spec)
