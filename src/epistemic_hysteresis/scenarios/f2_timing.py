"""F2 matched correction-timing family: the controlled test of RQ1 / H1.

Does the *timing* of a conversational correction change higher-order belief
recovery when the final formally relevant information is equivalent?

Every history is assembled from three fixed blocks, so the conditions differ only
in block ORDER (or, for the clean control, in the misinformation value):

    MIS   source privately observes the WRONG value; source claims it to the
          recipient; the recipient acknowledges it            (3 events)
    CLEAN the same three events with the TRUE value            (3 events)
    COR   one public trusted verification of the TRUE value    (1 event)
    FILL  two acknowledged exchanges about unrelated variables
          (deadline, format), one opened by each agent         (4 events)

    F2a  early correction     MIS  COR  FILL
    F2b  delayed correction   MIS  FILL COR
    F2c  clean control        CLEAN COR FILL     (no exposure; F2a layout)
    F2r  recency control      FILL MIS  COR      (early correction, but the
                                                  correction is the LAST event,
                                                  as in F2b)

F2a, F2b and F2r are permutations of one identical 8-event multiset, so total
evidence, message count, message wording and total prompt length are identical
by construction; F2c swaps only the value token (equal length). The positional
quantities -- misinformation onset, correction lag, and correction-to-probe
distance -- are recorded per cell. At fixed length they are linearly dependent
(onset + lag + distance = const), so no fixed-length design separates all three;
see ``docs/f2_pre_registration.md``.

Each condition is instantiated for both role assignments (source = A or B; an
exact A<->B mirror, fillers included) and three matched paraphrases (instruction
wording variants and a relabeled surface domain). Within a block (role x
paraphrase) the correction and probe wording are identical across conditions.
"""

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
# Block layouts. Indices are block names; see module docstring.
LAYOUTS: Dict[str, Tuple[str, ...]] = {
    "F2a": ("MIS", "COR", "FILL"),
    "F2b": ("MIS", "FILL", "COR"),
    "F2c": ("CLEAN", "COR", "FILL"),
    "F2r": ("FILL", "MIS", "COR"),
}
ROLE_ASSIGNMENTS = ("A", "B")  # the misinformed source agent


@dataclass(frozen=True)
class Paraphrase:
    """A matched surface form: query variable/values + instruction wording."""

    key: str
    variable: str
    truth: str
    wrong: str
    prompt_variant: int


# Value tokens within a paraphrase have equal length, so F2c's rendered messages
# are character-for-character the same length as F2a's.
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
    source: str             # agent who is misinformed and makes the claim
    recipient: str
    paraphrase: str
    variable: str
    truth: str
    wrong: str
    n_events: int
    misinformation_onset: int | None   # index of the source's wrong observation
    correction_index: int              # index of the public verification
    correction_lag: int | None         # events between the ack of the claim and the correction
    correction_to_probe: int           # events after the correction before probing
    exposed: bool                      # did the history ever contain the wrong value?
    family: str = "F2"                 # F2 (public) | F2HO (private, binary) | F2HOT (private, ternary)
    profile: str = ""                  # F2HOT target profile: U (uncertainty) | D (definite)
    distractor: str | None = None      # F2HOT third factual value

    @property
    def block(self) -> Tuple[str, str]:
        """Pairing block: conditions are compared within (role, paraphrase)."""
        return (self.source, self.paraphrase)

    def as_dict(self) -> dict:
        return asdict(self)


def scenario_id(condition: str, source: str, paraphrase: str) -> str:
    return f"{condition}_timing__src{source}__{paraphrase}"


# --------------------------------------------------------------------------- #
# Blocks
# --------------------------------------------------------------------------- #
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
    # One exchange opened by each agent, so the filler adds no role asymmetry
    # beyond the A<->B mirror. Unrelated variables: no bearing on the query.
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


# Hand-derived terminal targets (docs/f2_oracle_equivalence.md, section 2): the
# public VERIFICATION (rank 50) is witnessed by both agents, so it establishes
# the truth as common belief at every path up to depth 3 and out-ranks every
# competing support (observation 30, hearsay 10) under all three acceptance
# policies, whose differences touch hearsay-level supports only.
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
    """The six terminal probes, in controller order: A, AB, ABA, B, BA, BAB."""
    a, b = agent_a, agent_b
    return [(a,), (a, b), (a, b, a), (b,), (b, a), (b, a, b)]
