"""Typed, serializable scenario schema (Pydantic) + deterministic construction.

A :class:`ScenarioSpec` is a fully declarative, JSON-serializable description of
a scenario: its variables and world state, an ordered list of :class:`EventSpec`
updates, the query variable/agents, and (for hand-verified scenarios) the
*expected* oracle answers. :func:`build_oracle` realizes a spec deterministically
into a belief state + :class:`SymbolicOracle`.

Pydantic is used here (the external-facing schema layer) for validation and
(de)serialization. The formal core it drives remains pure standard library, so
the oracle and its tests run with no third-party dependency.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, Field, model_validator

from ..formal.belief_state import BeliefState
from ..formal.events import Event, EventFactory, EventKind
from ..formal.language import Variable
from ..formal.oracle import StandardQueries, SymbolicOracle


class VariableSpec(BaseModel):
    name: str
    domain: Tuple[str, ...]
    world_value: str

    @model_validator(mode="after")
    def _check(self) -> "VariableSpec":
        if self.world_value not in self.domain:
            raise ValueError(f"world_value {self.world_value!r} not in domain {self.domain}")
        return self


class EventSpec(BaseModel):
    """Declarative event. ``ref`` names it so a later RETRACTION can target it."""

    kind: EventKind
    ref: Optional[str] = None
    agent: Optional[str] = None          # PRIVATE_OBSERVATION
    speaker: Optional[str] = None        # attributed speech acts
    recipient: Optional[str] = None      # PRIVATE_MESSAGE
    audience: Optional[List[str]] = None  # explicit witness set
    variable: Optional[str] = None
    value: Optional[str] = None
    target: Optional[str] = None         # RETRACTION: ref of the targeted event
    acknowledges: Optional[str] = None   # ref of the claim this ack/reply depends on
    # Optional rendered content (e.g. "loc=RED" for a RETRACTION, naming what was
    # withdrawn). Prompt-only: no effect on the formal update. Unset = old wording.
    note: Optional[str] = None

    def realize(self, factory: EventFactory, all_agents: Tuple[str, ...],
                ref_to_id: Dict[str, str]) -> Event:
        event = self._realize(factory, all_agents, ref_to_id)
        return replace(event, note=self.note) if self.note else event

    def _realize(self, factory: EventFactory, all_agents: Tuple[str, ...],
                 ref_to_id: Dict[str, str]) -> Event:
        k = self.kind
        if k == EventKind.PRIVATE_OBSERVATION:
            return factory.private_observation(self.agent, self.variable, self.value)
        reply = ref_to_id.get(self.acknowledges) if self.acknowledges else None
        if k == EventKind.CLAIM:
            aud = self.audience or [a for a in all_agents if a != self.speaker]
            return factory.claim(self.speaker, aud, self.variable, self.value, in_reply_to=reply)
        if k == EventKind.PRIVATE_MESSAGE:
            return factory.private_message(self.speaker, self.recipient, self.variable, self.value)
        if k == EventKind.PUBLIC_ANNOUNCEMENT:
            return factory.public_announcement(self.speaker, list(all_agents), self.variable, self.value)
        if k == EventKind.VERIFICATION:
            return factory.verification(self.audience or list(all_agents), self.variable, self.value)
        if k == EventKind.CORRECTION:
            return factory.correction(self.audience or list(all_agents), self.variable, self.value)
        if k == EventKind.ACKNOWLEDGMENT:
            aud = self.audience or [a for a in all_agents if a != self.speaker]
            return factory.acknowledgment(self.speaker, aud, self.variable, self.value, in_reply_to=reply)
        if k == EventKind.RETRACTION:
            if self.target not in ref_to_id:
                raise ValueError(f"RETRACTION target {self.target!r} not found among prior refs")
            aud = self.audience or list(all_agents)
            return factory.retraction(self.speaker or all_agents[0], aud, ref_to_id[self.target])
        raise ValueError(f"unhandled event kind {k}")  # pragma: no cover


class ScenarioSpec(BaseModel):
    id: str
    title: str
    description: str = ""
    condition: Literal["C0", "C1", "C2", "C3", "ORDER", "OTHER"] = "OTHER"
    agents: Tuple[str, ...] = ("A", "B")
    depth: int = 3
    variables: List[VariableSpec]
    events: List[EventSpec] = Field(default_factory=list)
    query_variable: str
    agent_a: str = "A"
    agent_b: str = "B"
    # Expected oracle answers for Q1..Q5 (+Q2b), for hand-verified scenarios.
    expected: Dict[str, str] = Field(default_factory=dict)
    # Optional Q6 decision rule: an epistemic formula; the action is taken iff
    # it holds in the final oracle state.
    action_formula: Optional[str] = None
    action_if_true: Optional[str] = None
    action_if_false: Optional[str] = None
    # Instruction-wording paraphrase index passed to ``render_prompt`` (0 = the
    # original wording). Constant within a matched pair, varied across pairs.
    prompt_variant: int = 0

    @model_validator(mode="after")
    def _check(self) -> "ScenarioSpec":
        names = {v.name for v in self.variables}
        if self.query_variable not in names:
            raise ValueError(f"query_variable {self.query_variable!r} is not a declared variable")
        if self.depth < 1:
            raise ValueError("depth must be >= 1")
        return self

    # -- construction ------------------------------------------------------- #
    def build_state(self, policy=None) -> BeliefState:
        from ..formal.transitions import AcceptancePolicy, apply_event

        if policy is None:
            policy = AcceptancePolicy.CONSERVATIVE
        state = BeliefState(agents=self.agents, depth=self.depth)
        for v in self.variables:
            state.declare(Variable(v.name, v.domain), v.world_value)
        factory = EventFactory()
        ref_to_id: Dict[str, str] = {}
        for spec in self.events:
            event = spec.realize(factory, self.agents, ref_to_id)
            if spec.ref:
                ref_to_id[spec.ref] = event.event_id
            apply_event(state, event, policy=policy)
        return state

    def oracle(self, policy=None) -> SymbolicOracle:
        return SymbolicOracle(self.build_state(policy=policy))

    def queries(self) -> StandardQueries:
        return StandardQueries(self.query_variable, self.agent_a, self.agent_b)

    def action(self, oracle: SymbolicOracle) -> Optional[str]:
        if self.action_formula is None:
            return None
        return self.action_if_true if oracle.holds(self.action_formula) else self.action_if_false
