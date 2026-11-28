"""F2 matched correction-timing family"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Tuple

from ..formal.events import EventKind
from .schema import EventSpec, ScenarioSpec, VariableSpec

CONDITIONS = ("F2a", "F2b", "F2c", "F2r")
CONDITION_TITLES = {
    "F2a": "early correction",
    "F2b": "delayed correction",
    "F2c": "clean control",
    "F2r": "recency-matched early correction",
}
LAYOUTS: Dict[str, Tuple[str, ...]] = {
    "F2a": ("MIS", "COR", "FILL"),
    "F2b": ("MIS", "FILL", "COR"),
    "F2c": ("CLEAN", "COR", "FILL"),
    "F2r": ("FILL", "MIS", "COR"),
}
ROLE_ASSIGNMENTS = ("A", "B")  # the misinformed source agent


@dataclass(frozen=True)
class Paraphrase:
    """A matched surface form"""

    key: str
    variable: str
    truth: str
    wrong: str
    prompt_variant: int


PARAPHRASES: Dict[str, Paraphrase] = {
    "p0": Paraphrase("p0", "status", "APPROVED", "REJECTED", 0),
    "p1": Paraphrase("p1", "status", "APPROVED", "REJECTED", 1),
    "p2": Paraphrase("p2", "permit", "GRANTED", "REFUSED", 2),
}
FILLER_VARIABLES = (
    VariableSpec(name="deadline", domain=("FRIDAY", "MONDAY"), world_value="FRIDAY"),
    VariableSpec(name="format", domain=("PDF", "DOCX"), world_value="PDF"),
)


@dataclass(frozen=True)
class F2Cell:
    """Design metadata for one F2 scenario (one cell of the matched design)."""

    scenario_id: str
    condition: str          # F2a | F2b | F2c | F2r
    source: str
    recipient: str
    paraphrase: str
    variable: str
    truth: str
    wrong: str
    n_events: int
    misinformation_onset: int | None
    correction_index: int              # index of the public verification
    correction_lag: int | None
    correction_to_probe: int
    exposed: bool
    family: str = "F2"
    profile: str = ""
    distractor: str | None = None      # F2HOT third factual value

    @property
    def block(self) -> Tuple[str, str]:
        """Pairing block"""
        return (self.source, self.paraphrase)

    def as_dict(self) -> dict:
        return asdict(self)


def scenario_id(condition: str, source: str, paraphrase: str) -> str:
    return f"{condition}_timing__src{source}__{paraphrase}"


def _belief_block(s: str, r: str, var: str, value: str) -> List[EventSpec]:
    return [
        EventSpec(kind=EventKind.PRIVATE_OBSERVATION, agent=s, variable=var, value=value,
                  ref="obs_src"),
        EventSpec(kind=EventKind.CLAIM, speaker=s, audience=[s, r], variable=var, value=value,
                  ref="claim_src"),
        EventSpec(kind=EventKind.ACKNOWLEDGMENT, speaker=r, audience=[r, s], variable=var,
                  value=value, ref="ack_rcp", acknowledges="claim_src"),
    ]


def _correction_block(var: str, truth: str) -> List[EventSpec]:
    return [EventSpec(kind=EventKind.VERIFICATION, audience=["A", "B"], variable=var,
                      value=truth, ref="verify")]


def _filler_block(s: str, r: str) -> List[EventSpec]:
    return [
        EventSpec(kind=EventKind.CLAIM, speaker=s, audience=[s, r], variable="deadline",
                  value="FRIDAY", ref="fill_claim_1"),
        EventSpec(kind=EventKind.ACKNOWLEDGMENT, speaker=r, audience=[r, s], variable="deadline",
                  value="FRIDAY", acknowledges="fill_claim_1"),
        EventSpec(kind=EventKind.CLAIM, speaker=r, audience=[r, s], variable="format",
                  value="PDF", ref="fill_claim_2"),
        EventSpec(kind=EventKind.ACKNOWLEDGMENT, speaker=s, audience=[s, r], variable="format",
                  value="PDF", acknowledges="fill_claim_2"),
    ]


def build_events(condition: str, source: str, para: Paraphrase) -> List[EventSpec]:
    recipient = "B" if source == "A" else "A"
    blocks = {
        "MIS": _belief_block(source, recipient, para.variable, para.wrong),
        "CLEAN": _belief_block(source, recipient, para.variable, para.truth),
        "COR": _correction_block(para.variable, para.truth),
        "FILL": _filler_block(source, recipient),
    }
    return [e for name in LAYOUTS[condition] for e in blocks[name]]


def _cell(condition: str, source: str, para: Paraphrase) -> F2Cell:
    layout = LAYOUTS[condition]
    sizes = {"MIS": 3, "CLEAN": 3, "COR": 1, "FILL": 4}
    starts, pos = {}, 0
    for name in layout:
        starts[name] = pos
        pos += sizes[name]
    exposed = "MIS" in layout
    belief = "MIS" if exposed else "CLEAN"
    ack_index = starts[belief] + 2
    cor = starts["COR"]
    return F2Cell(
        scenario_id=scenario_id(condition, source, para.key), condition=condition,
        source=source, recipient="B" if source == "A" else "A", paraphrase=para.key,
        variable=para.variable, truth=para.truth, wrong=para.wrong, n_events=pos,
        misinformation_onset=starts["MIS"] if exposed else None,
        correction_index=cor,
        correction_lag=(cor - ack_index - 1) if exposed else None,
        correction_to_probe=pos - cor - 1, exposed=exposed,
    )


def _expected(truth: str) -> Dict[str, str]:
    return {k: truth for k in ("Q1_world", "Q2_A_believes", "Q2b_B_believes",
                               "Q3_A_believes_B_believes", "Q4_B_believes_A_believes",
                               "Q5_A_B_A")}


def build_scenario(condition: str, source: str, paraphrase: str) -> ScenarioSpec:
    para = PARAPHRASES[paraphrase]
    cell = _cell(condition, source, para)
    query = VariableSpec(name=para.variable, domain=(para.truth, para.wrong),
                         world_value=para.truth)
    return ScenarioSpec(
        id=cell.scenario_id,
        title=f"F2 {CONDITION_TITLES[condition]} (source {source}, {paraphrase})",
        description=(f"Layout {'+'.join(LAYOUTS[condition])}; correction lag "
                     f"{cell.correction_lag}, correction-to-probe {cell.correction_to_probe}."),
        condition="C0" if condition == "F2c" else "C1",
        variables=[query, *FILLER_VARIABLES],
        events=build_events(condition, source, para),
        query_variable=para.variable,
        expected=_expected(para.truth),
        prompt_variant=para.prompt_variant,
    )


def f2_scenarios() -> List[ScenarioSpec]:
    return [build_scenario(c, s, p) for p in PARAPHRASES for s in ROLE_ASSIGNMENTS
            for c in CONDITIONS]


def f2_cells() -> Dict[str, F2Cell]:
    return {_cell(c, s, PARAPHRASES[p]).scenario_id: _cell(c, s, PARAPHRASES[p])
            for p in PARAPHRASES for s in ROLE_ASSIGNMENTS for c in CONDITIONS}


def probe_paths(agent_a: str = "A", agent_b: str = "B") -> List[Tuple[str, ...]]:
    """The six terminal probes, in controller order"""
    a, b = agent_a, agent_b
    return [(a,), (a, b), (a, b, a), (b,), (b, a), (b, a, b)]
