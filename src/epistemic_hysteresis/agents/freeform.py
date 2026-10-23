"""Free-form two-agent communication arm.

Unlike the scripted baseline (where the experimenter supplies every claim/ack),
here the agents **generate their own messages**. The controller:

* delivers only authorized information to each agent (private observations,
  scheduled verifications, and messages addressed to it);
* parses each generated message into a typed :class:`SpeechAct` with a confidence
  and validation status;
* applies ONLY ``confirmed`` acts as typed events that update a shared oracle
  belief state (``tentative``/``unparsed`` acts are logged, not applied);
* probes beliefs at the end and compares to the oracle built from the *parsed*
  events.

For this offline milestone the "models" are deterministic :class:`MockDialogueAgent`s.
A real-LLM version swaps in a generative backend behind the same ``.speak()`` /
``.observe()`` interface; the parser and controller are unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from ..formal.belief_state import BeliefState
from ..formal.events import EventFactory
from ..formal.language import UNKNOWN, Variable, normalize_path
from ..formal.oracle import SymbolicOracle
from ..formal.transitions import apply_event
from .speech_acts import ActKind, SpeechAct, parse_message


@dataclass
class MockDialogueAgent:
    """Deterministic message generator (stands in for a real LLM).

    Policy: assert current belief when it changes; acknowledge an accepted
    incoming assertion; retract-then-assert when its own belief is overturned by
    higher-authority evidence; ask when it sees an unexplained conflict.
    Reliability of own belief: observation/verification > hearsay.
    """

    name: str
    variable: str
    domain: Tuple[str, ...]
    belief: Optional[str] = None
    belief_rank: int = 0            # 0 none, 1 hearsay, 2 observation, 3 verification
    asserted: Optional[str] = None  # last value it asserted
    pending_ack: Optional[str] = None
    retract_pending: bool = False
    transcript: List[str] = field(default_factory=list)

    # --- environment inputs -------------------------------------------------
    def observe(self, value: str, rank: int) -> None:
        if rank >= self.belief_rank:
            if self.asserted is not None and self.belief is not None and value != self.belief:
                self.retract_pending = True
            self.belief, self.belief_rank = value, rank

    def receive(self, act: SpeechAct) -> None:
        self.transcript.append(f"other: {act.raw}")
        if act.status != "confirmed":
            return  # tentative/unparsed: no belief change
        if act.kind == ActKind.ASSERT and act.value:
            if act.value != self.belief:
                if self.belief_rank <= 1:          # accept hearsay only over hearsay/none
                    self.belief, self.belief_rank = act.value, 1
                    self.pending_ack = act.value
                # else: conflict with stronger evidence -> will question
            else:
                self.pending_ack = act.value
        elif act.kind == ActKind.RETRACT:
            pass  # acknowledged implicitly; await the follow-up assertion

    # --- generation ---------------------------------------------------------
    def speak(self) -> Optional[str]:
        msg: Optional[str] = None
        if self.retract_pending:
            self.retract_pending = False
            self.asserted = None  # next turn will assert the new belief
            msg = f"I retract my earlier statement about {self.variable}."
        elif self.belief is not None and self.belief != self.asserted:
            msg = f"I believe {self.variable}={self.belief}."
            self.asserted = self.belief
        elif self.pending_ack is not None:
            msg = f"Acknowledged: {self.variable}={self.pending_ack}."
            self.pending_ack = None
        if msg:
            self.transcript.append(f"me: {msg}")
        return msg


class LLMDialogueAgent:
    """Real generative dialogue agent (PREPARED; not run in this milestone).

    Uses an LLM adapter to GENERATE each message from the agent's private context,
    instead of a fixed policy. Same ``observe``/``speak`` interface as
    :class:`MockDialogueAgent`, so the controller is unchanged. ``speak`` renders
    the agent's transcript into a generation prompt, calls the adapter, and
    returns raw text; the controller parses it via :func:`parse_message` and only
    applies confirmed acts. The adapter's raw output is preserved on ``records``.
    """

    def __init__(self, name: str, variable: str, domain, adapter, scenario_id: str = "freeform") -> None:
        self.name = name
        self.variable = variable
        self.domain = tuple(domain)
        self.adapter = adapter
        self.scenario_id = scenario_id
        self.transcript: list[str] = []
        self.observations: list[str] = []
        self.records = []

    def observe(self, value: str, rank: int) -> None:
        tag = "a trusted verification showed" if rank >= 3 else "you privately observed"
        self.observations.append(f"{tag} {self.variable}={value}")
        self.transcript.append(f"[env] {tag} {self.variable}={value}")

    def receive(self, act) -> None:
        self.transcript.append(f"other said: {act.raw}")

    def _gen_prompt(self) -> str:
        lines = [
            f"You are Agent {self.name} in a two-agent exchange about '{self.variable}' "
            f"(possible values: {', '.join(self.domain)}). Reason only from what you were told.",
            "Your private context and the conversation so far:",
        ]
        lines += [f"  - {t}" for t in self.transcript] or ["  - (nothing yet)"]
        lines += [
            "Write your next single message to the other agent. You may: state a claim, "
            "express uncertainty, ask a clarifying question, accept/acknowledge, reject, "
            "correct, or retract. Be explicit; if you accept a value say 'Acknowledged: "
            f"{self.variable}=<value>'. Output only the message.",
        ]
        return "\n".join(lines)

    def speak(self):
        rec = self.adapter.complete(self._gen_prompt(), scenario_id=self.scenario_id, agent=self.name)
        self.records.append(rec)
        msg = (rec.output or "").strip()
        if msg:
            self.transcript.append(f"me: {msg}")
        return msg or None


@dataclass
class FreeFormLog:
    transcript: List[dict] = field(default_factory=list)   # delivered messages + parses
    typed_events: List[dict] = field(default_factory=list)
    unapplied: List[dict] = field(default_factory=list)    # tentative/unparsed acts
    final_beliefs: Dict[str, str] = field(default_factory=dict)


class FreeFormController:
    def __init__(self, variable: Variable, depth: int = 3) -> None:
        self.var = variable
        self.depth = depth
        self.state = BeliefState(agents=("A", "B"), depth=depth)
        self.state.declare(variable, variable.domain[0])  # placeholder world
        self.factory = EventFactory()
        self.ref_last_claim: Dict[str, str] = {}  # speaker -> last claim event id

    def run(self, agents: Dict[str, MockDialogueAgent],
            schedule: Sequence[Tuple[int, str, str, int]], max_turns: int = 8) -> FreeFormLog:
        """``schedule`` = list of (turn, agent, observed_value, rank) environment inputs
        (private observations / verifications). Agents alternate A, B each turn."""
        log = FreeFormLog()
        sched = {}
        for (t, ag, val, rank) in schedule:
            sched.setdefault(t, []).append((ag, val, rank))

        for turn in range(max_turns):
            # environment inputs for this turn (authorized, private to that agent)
            for (ag, val, rank) in sched.get(turn, []):
                agents[ag].observe(val, rank)
                if rank >= 3:
                    ev = self.factory.verification([ag], self.var.name, val)
                else:
                    ev = self.factory.private_observation(ag, self.var.name, val)
                apply_event(self.state, ev)
                log.transcript.append({"turn": turn, "from": "ENV", "to": ag,
                                        "text": f"[{ev.kind.value}] {self.var.name}={val}",
                                        "applied": True})
            speaker = "A" if turn % 2 == 0 else "B"
            other = "B" if speaker == "A" else "A"
            msg = agents[speaker].speak()
            if not msg:
                continue
            act = parse_message(msg, self.var.name, self.var.domain)
            rec = {"turn": turn, "from": speaker, "to": other, "text": msg,
                   "act": act.kind.value, "value": act.value, "confidence": act.confidence,
                   "status": act.status, "applied": act.status == "confirmed"}
            log.transcript.append(rec)
            agents[other].receive(act)
            if act.status == "confirmed":
                self._apply(act, speaker, other, log)
            else:
                log.unapplied.append(rec)

        # record final first-order beliefs from the parsed-event belief state
        oracle = SymbolicOracle(self.state)
        log.final_beliefs = {
            "A": str(oracle.value(("A",), self.var.name)),
            "B": str(oracle.value(("B",), self.var.name)),
            "A_believes_B": str(oracle.value(("A", "B"), self.var.name)),
            "B_believes_A": str(oracle.value(("B", "A"), self.var.name)),
        }
        return log

    def _apply(self, act: SpeechAct, speaker: str, other: str, log: FreeFormLog) -> None:
        if act.kind == ActKind.ASSERT and act.value:
            ev = self.factory.claim(speaker, [other], self.var.name, act.value)
            self.ref_last_claim[speaker] = ev.event_id
            apply_event(self.state, ev)
        elif act.kind == ActKind.ACKNOWLEDGE and act.value:
            reply = self.ref_last_claim.get(other)
            ev = self.factory.acknowledgment(speaker, [other], self.var.name, act.value, in_reply_to=reply)
            apply_event(self.state, ev)
        elif act.kind == ActKind.RETRACT:
            target = self.ref_last_claim.get(speaker)
            if target:
                ev = self.factory.retraction(speaker, [other], target)
                apply_event(self.state, ev)
            else:
                return
        else:
            return
        log.typed_events.append({"kind": ev.kind.value, "speaker": speaker,
                                 "value": act.value, "event_id": ev.event_id})
