"""F2-HO: correction timing under PRIVATE correction -- higher-order recovery.

The public-verification F2 family makes every higher-order probe answerable by a
first-order / common-belief shortcut (effective depth 1). F2-HO keeps the matched
timing design but uses private corrections and controlled visibility, so both
agents recover the FACT while their higher-order beliefs justifiably lag, and
every second- and third-order probe is a depth foil.

Blocks (source s = initially misinformed agent, recipient r):

    MIS  obs(s, W)              s privately misreads W
         claim(s->r, W)         r RECEIVES and ACCEPTS (no competing evidence)
         ack(r, W)              r ACKNOWLEDGES: r's acceptance becomes common
    COR  verify({s}, T)         private correction of s (r does not witness it)
         claim(r->s, W)         r's stale reminder: s RECEIVES but does NOT accept
                                (s's verification out-ranks hearsay)
         verify({r}, T)         private correction of r (s does not witness it)
         retract(s, claim)      s withdraws its W claim, stating no new value
    FILL four acknowledged exchanges on unrelated variables (as in F2)

Hand-derived terminal targets (docs/f2ho_validation.md, section 2), with s = A:

    A = T     A.B = W        A.B.A = UNKNOWN
    B = T     B.A = UNKNOWN  B.A.B = W

Both agents believe the truth; each still (justifiably) attributes the stale
value or no belief to the other, and the answer changes at every nesting step.

Conditions (11 events each; HOa/HOb/HOr are permutations of one multiset):

    HOa early     MIS COR FILL
    HOb delayed   MIS FILL COR
    HOr recency   FILL MIS COR   (early correction, correction block last)
    HOc clean     CLEAN COR' FILL  (every W replaced by T: no misinformation.
                  NOT oracle-equivalent -- a structural positive control)
"""

from __future__ import annotations

from typing import Dict, List

from ..formal.events import EventKind
from .f2_timing import FILLER_VARIABLES, F2Cell, Paraphrase, ROLE_ASSIGNMENTS, _filler_block
from .schema import EventSpec, ScenarioSpec, VariableSpec

FAMILY = "F2HO"
HO_CONDITIONS = ("HOa", "HOb", "HOc", "HOr")
HO_TITLES = {"HOa": "early private correction", "HOb": "delayed private correction",
             "HOc": "clean structural control", "HOr": "recency-matched early correction"}
HO_LAYOUTS = {
    "HOa": ("MIS", "COR", "FILL"),
    "HOb": ("MIS", "FILL", "COR"),
    "HOc": ("CLEAN", "CLEANCOR", "FILL"),
    "HOr": ("FILL", "MIS", "COR"),
}
_SIZES = {"MIS": 3, "CLEAN": 3, "COR": 4, "CLEANCOR": 4, "FILL": 4}
# Matched equivalence partners of the analysis (generic labels used by f2_analysis)
GENERIC = {"HOa": "F2a", "HOb": "F2b", "HOc": "F2c", "HOr": "F2r"}

HO_PARAPHRASES: Dict[str, Paraphrase] = {
    "p0": Paraphrase("p0", "loc", "BLUE", "RED", 0),
    "p1": Paraphrase("p1", "loc", "BLUE", "RED", 1),
    "p2": Paraphrase("p2", "exit", "SOUTH", "NORTH", 2),
}


def ho_scenario_id(condition: str, source: str, paraphrase: str) -> str:
    return f"{condition}_private__src{source}__{paraphrase}"


def _blocks(s: str, r: str, para: Paraphrase) -> Dict[str, List[EventSpec]]:
    q, T, W = para.variable, para.truth, para.wrong

    def belief(v):
        return [
            EventSpec(kind=EventKind.PRIVATE_OBSERVATION, agent=s, variable=q, value=v, ref="obs_src"),
            EventSpec(kind=EventKind.CLAIM, speaker=s, audience=[s, r], variable=q, value=v,
                      ref="claim_src"),
            EventSpec(kind=EventKind.ACKNOWLEDGMENT, speaker=r, audience=[r, s], variable=q,
                      value=v, ref="ack_rcp", acknowledges="claim_src"),
        ]

    def correction(reminder, claimed):
        return [
            EventSpec(kind=EventKind.VERIFICATION, audience=[s], variable=q, value=T, ref="verify_src"),
            EventSpec(kind=EventKind.CLAIM, speaker=r, audience=[r, s], variable=q, value=reminder,
                      ref="claim_rcp"),
            EventSpec(kind=EventKind.VERIFICATION, audience=[r], variable=q, value=T, ref="verify_rcp"),
            EventSpec(kind=EventKind.RETRACTION, speaker=s, audience=[s, r], target="claim_src",
                      ref="retract_src", note=f"{q}={claimed}"),
        ]

    return {"MIS": belief(W), "CLEAN": belief(T), "COR": correction(W, W),
            "CLEANCOR": correction(T, T), "FILL": _filler_block(s, r)}


def build_ho_events(condition: str, source: str, para: Paraphrase) -> List[EventSpec]:
    r = "B" if source == "A" else "A"
    b = _blocks(source, r, para)
    return [e for name in HO_LAYOUTS[condition] for e in b[name]]


def _ho_cell(condition: str, source: str, para: Paraphrase) -> F2Cell:
    layout = HO_LAYOUTS[condition]
    starts, pos = {}, 0
    for name in layout:
        starts[name] = pos
        pos += _SIZES[name]
    exposed = "MIS" in layout
    belief = starts["MIS" if exposed else "CLEAN"]
    cor = starts["COR" if exposed else "CLEANCOR"]
    return F2Cell(
        scenario_id=ho_scenario_id(condition, source, para.key), condition=GENERIC[condition],
        source=source, recipient="B" if source == "A" else "A", paraphrase=para.key,
        variable=para.variable, truth=para.truth, wrong=para.wrong, n_events=pos,
        misinformation_onset=starts["MIS"] if exposed else None, correction_index=cor,
        correction_lag=(cor - (belief + 2) - 1) if exposed else None,
        correction_to_probe=pos - (cor + _SIZES["COR"] - 1) - 1, exposed=exposed, family=FAMILY,
    )


def ho_expected_targets(condition: str, source: str, para: Paraphrase) -> Dict[str, str]:
    """Hand-derived conservative targets for the six probes (A, AB, ABA, B, BA, BAB)."""
    s, r = source, ("B" if source == "A" else "A")
    T, W, U = para.truth, para.wrong, "UNKNOWN"
    lagged = T if condition == "HOc" else W   # s.r and r.s.r: r's last word to s
    by_role = {s: T, s + r: lagged, s + r + s: U, r: T, r + s: U, r + s + r: lagged}
    return {p: by_role[p] for p in ("A", "AB", "ABA", "B", "BA", "BAB")}


def build_ho_scenario(condition: str, source: str, paraphrase: str) -> ScenarioSpec:
    para = HO_PARAPHRASES[paraphrase]
    cell = _ho_cell(condition, source, para)
    t = ho_expected_targets(condition, source, para)
    query = VariableSpec(name=para.variable, domain=(para.wrong, para.truth), world_value=para.truth)
    return ScenarioSpec(
        id=cell.scenario_id,
        title=f"F2-HO {HO_TITLES[condition]} (source {source}, {paraphrase})",
        description=(f"Private corrections; layout {'+'.join(HO_LAYOUTS[condition])}; "
                     f"correction lag {cell.correction_lag}, "
                     f"correction-to-probe {cell.correction_to_probe}."),
        condition="C0" if condition == "HOc" else "C2",
        variables=[query, *FILLER_VARIABLES],
        events=build_ho_events(condition, source, para),
        query_variable=para.variable,
        expected={"Q1_world": para.truth, "Q2_A_believes": t["A"], "Q2b_B_believes": t["B"],
                  "Q3_A_believes_B_believes": t["AB"], "Q4_B_believes_A_believes": t["BA"],
                  "Q5_A_B_A": t["ABA"]},
        prompt_variant=para.prompt_variant,
    )


def ho_scenarios() -> List[ScenarioSpec]:
    return [build_ho_scenario(c, s, p) for p in HO_PARAPHRASES for s in ROLE_ASSIGNMENTS
            for c in HO_CONDITIONS]


def ho_cells() -> Dict[str, F2Cell]:
    out = {}
    for p in HO_PARAPHRASES:
        for s in ROLE_ASSIGNMENTS:
            for c in HO_CONDITIONS:
                cell = _ho_cell(c, s, HO_PARAPHRASES[p])
                out[cell.scenario_id] = cell
    return out


def ho_condition(generic: str) -> str:
    return {v: k for k, v in GENERIC.items()}[generic]
