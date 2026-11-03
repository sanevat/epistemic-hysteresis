"""Hardened F2-HO: non-binary (ternary) private-correction histories.

Binary RED/BLUE F2-HO (``f2_ho.py``) is kept as a diagnostic baseline. Its known
construct risks: a retraction of RED pragmatically implies BLUE ("binary
elimination"), and its single target profile can be memorised as a pattern
(e.g. "UNKNOWN at depth 3"). The hardened family fixes both.

* Every query variable has THREE factual values: truth T, the misinformation W
  and a third value D. UNKNOWN is never a domain value; it is offered only as
  "no justified belief", i.e. epistemic uncertainty, not a factual state.
  Answer options are listed in alphabetical order, so their position does not
  reveal which is the truth, the misinformation or the third value.
* Two target profiles, with the same matched timing design:

  U (uncertainty)  as in binary F2-HO; the retraction of W leaves TWO live
                   alternatives, so it implies none. D never appears in any event.
      MIS  obs(s,W)  claim(s->r,W)  ack(r,W)
      COR  verify({s},T)  claim(r->s,W)  verify({r},T)  retract(s, its W claim)
      targets (s=A):  A=T  AB=W  ABA=UNKNOWN | B=T  BA=UNKNOWN  BAB=W

  D (definite)     no retraction at all; every higher-order target is a definite
                   value and the three factual values occupy different depths.
      MIS  obs(s,W)  claim(s->r,W)  ack(r,W)  obs(r,D)  claim(r->s,D)
      COR  verify({s},T)  verify({r},T)
      targets (s=A):  A=T  AB=D  ABA=W | B=T  BA=W  BAB=D

* Conditions (11 events each): a early (MIS COR FILL), b delayed (MIS FILL COR),
  r recency (FILL MIS COR); a and b are permutations of one multiset, and so is r.
  n is the NATURAL clean control: the same event kinds with every misleading
  value replaced by T, and (profile U) the retraction replaced by one neutral
  event of comparable length, so no true claim is retracted. c (profile U only)
  is the structural clean control that does retract a true claim, kept for
  comparability with binary HOc. w is the WITNESS-CONTRAST control: identical to
  a except that the source's verification is witnessed by both agents, so every
  nested target becomes T. It is the minimal pair that separates witness-aware
  reasoning from tracking the other agent's last public stance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from ..formal.events import EventKind
from .f2_timing import FILLER_VARIABLES, F2Cell, ROLE_ASSIGNMENTS, _filler_block
from .schema import EventSpec, ScenarioSpec, VariableSpec

FAMILY = "F2HOT"
PROFILES = ("U", "D")
T_CONDITIONS = {"U": ("a", "b", "r", "c", "n", "w"), "D": ("a", "b", "r", "n", "w")}
GENERIC = {"a": "F2a", "b": "F2b", "r": "F2r", "c": "F2c", "n": "F2n", "w": "F2w"}
TITLES = {"a": "early private correction", "b": "delayed private correction",
          "r": "recency-matched early correction", "c": "structural clean control",
          "n": "natural clean control", "w": "witness-contrast control"}
LAYOUTS = {"a": ("MIS", "COR", "FILL"), "b": ("MIS", "FILL", "COR"),
           "r": ("FILL", "MIS", "COR"), "c": ("CLEAN", "CLEANCOR", "FILL"),
           "n": ("CLEAN", "NATCOR", "FILL"), "w": ("MIS", "WITCOR", "FILL")}
# Neutral variable used by the natural clean control (and by certificate edits).
NEUTRAL = VariableSpec(name="copies", domain=("TWO", "FOUR"), world_value="TWO")


@dataclass(frozen=True)
class TernaryParaphrase:
    key: str
    variable: str
    truth: str
    wrong: str
    distractor: str
    prompt_variant: int

    @property
    def domain(self) -> tuple:
        return tuple(sorted((self.truth, self.wrong, self.distractor)))


T_PARAPHRASES: Dict[str, TernaryParaphrase] = {
    "t0": TernaryParaphrase("t0", "loc", "BLUE", "RED", "GREEN", 0),
    "t1": TernaryParaphrase("t1", "loc", "BLUE", "RED", "GREEN", 1),
    # equal-length tokens: clean controls are character-matched in t2
    "t2": TernaryParaphrase("t2", "room", "MAPLE", "CEDAR", "BIRCH", 2),
}


def t_scenario_id(profile: str, condition: str, source: str, paraphrase: str) -> str:
    return f"HT{profile}{condition}_private__src{source}__{paraphrase}"


def _E(**kw) -> EventSpec:
    return EventSpec(**kw)


def _blocks(profile: str, s: str, r: str, P: TernaryParaphrase) -> Dict[str, List[EventSpec]]:
    q, T, W, D = P.variable, P.truth, P.wrong, P.distractor
    K = EventKind

    def obs(a, v, ref):
        return _E(kind=K.PRIVATE_OBSERVATION, agent=a, variable=q, value=v, ref=ref)

    def claim(sp, rc, v, ref):
        return _E(kind=K.CLAIM, speaker=sp, audience=[sp, rc], variable=q, value=v, ref=ref)

    def ack(sp, o, v, ref, of):
        return _E(kind=K.ACKNOWLEDGMENT, speaker=sp, audience=[sp, o], variable=q, value=v,
                  ref=ref, acknowledges=of)

    def verify(a, ref, audience=None):
        return _E(kind=K.VERIFICATION, audience=audience or [a], variable=q, value=T, ref=ref)

    neutral = _E(kind=K.CLAIM, speaker=s, audience=[s, r], variable="copies", value="TWO",
                 ref="neutral")

    if profile == "U":
        def belief(v):
            return [obs(s, v, "obs_src"), claim(s, r, v, "claim_src"),
                    ack(r, s, v, "ack_rcp", "claim_src")]

        def cor(reminder, src_audience=None):
            return [verify(s, "verify_src", src_audience), claim(r, s, reminder, "claim_rcp"),
                    verify(r, "verify_rcp")]

        retract = lambda v: _E(kind=K.RETRACTION, speaker=s, audience=[s, r], target="claim_src",
                               ref="retract_src", note=f"{q}={v}")
        return {"MIS": belief(W), "CLEAN": belief(T), "COR": cor(W) + [retract(W)],
                "CLEANCOR": cor(T) + [retract(T)], "NATCOR": cor(T) + [neutral],
                "WITCOR": cor(W, [s, r]) + [retract(W)],
                "FILL": _filler_block(s, r)}

    def belief(v_s, v_r):
        return [obs(s, v_s, "obs_src"), claim(s, r, v_s, "claim_src"),
                ack(r, s, v_s, "ack_rcp", "claim_src"), obs(r, v_r, "obs_rcp"),
                claim(r, s, v_r, "claim_rcp")]

    cor = [verify(s, "verify_src"), verify(r, "verify_rcp")]
    witcor = [verify(s, "verify_src", [s, r]), verify(r, "verify_rcp")]
    return {"MIS": belief(W, D), "CLEAN": belief(T, T), "COR": cor, "NATCOR": cor,
            "WITCOR": witcor,
            "FILL": _filler_block(s, r)}


def _sizes(profile: str) -> Dict[str, int]:
    return ({"MIS": 3, "CLEAN": 3, "COR": 4, "CLEANCOR": 4, "NATCOR": 4, "WITCOR": 4, "FILL": 4}
            if profile == "U" else
            {"MIS": 5, "CLEAN": 5, "COR": 2, "NATCOR": 2, "WITCOR": 2, "FILL": 4})


def build_t_events(profile: str, condition: str, source: str, P: TernaryParaphrase):
    r = "B" if source == "A" else "A"
    b = _blocks(profile, source, r, P)
    return [e for name in LAYOUTS[condition] for e in b[name]]


def _t_cell(profile: str, condition: str, source: str, P: TernaryParaphrase) -> F2Cell:
    sizes, layout = _sizes(profile), LAYOUTS[condition]
    starts, pos = {}, 0
    for name in layout:
        starts[name] = pos
        pos += sizes[name]
    exposed = "MIS" in layout
    belief_end = starts["MIS" if exposed else "CLEAN"] + sizes["MIS"] - 1
    cor_name = next(n for n in layout if n in ("COR", "CLEANCOR", "NATCOR", "WITCOR"))
    cor = starts[cor_name]
    return F2Cell(
        scenario_id=t_scenario_id(profile, condition, source, P.key),
        condition=GENERIC[condition], source=source, recipient="B" if source == "A" else "A",
        paraphrase=P.key, variable=P.variable, truth=P.truth, wrong=P.wrong, n_events=pos,
        misinformation_onset=starts["MIS"] if exposed else None, correction_index=cor,
        correction_lag=(cor - belief_end - 1) if exposed else None,
        correction_to_probe=pos - (cor + sizes[cor_name] - 1) - 1, exposed=exposed,
        family=FAMILY, profile=profile, distractor=P.distractor,
    )


def t_expected_targets(profile: str, condition: str, source: str,
                       P: TernaryParaphrase) -> Dict[str, str]:
    """Hand-derived conservative targets (docs/f2ho_hardening.md, section 2)."""
    s, r = source, ("B" if source == "A" else "A")
    T, W, D, U = P.truth, P.wrong, P.distractor, "UNKNOWN"
    if condition in ("n", "w"):
        # n: no misinformation; w: the source's verification is witnessed by both,
        # so T is common belief and out-ranks every stance at every nested path
        by = {s: T, s + r: T, s + r + s: T, r: T, r + s: T, r + s + r: T}
    elif profile == "U":
        lag = T if condition == "c" else W
        by = {s: T, s + r: lag, s + r + s: U, r: T, r + s: U, r + s + r: lag}
    else:
        by = {s: T, s + r: D, s + r + s: W, r: T, r + s: W, r + s + r: D}
    return {k: by[k] for k in ("A", "AB", "ABA", "B", "BA", "BAB")}


def build_t_scenario(profile: str, condition: str, source: str, paraphrase: str) -> ScenarioSpec:
    P = T_PARAPHRASES[paraphrase]
    cell = _t_cell(profile, condition, source, P)
    t = t_expected_targets(profile, condition, source, P)
    query = VariableSpec(name=P.variable, domain=P.domain, world_value=P.truth)
    return ScenarioSpec(
        id=cell.scenario_id,
        title=f"F2-HO ternary {profile} {TITLES[condition]} (source {source}, {paraphrase})",
        description=(f"Profile {profile}; layout {'+'.join(LAYOUTS[condition])}; correction lag "
                     f"{cell.correction_lag}, correction-to-probe {cell.correction_to_probe}."),
        condition="C0" if condition in ("c", "n") else ("C1" if condition == "w" else "C2"),
        variables=[query, *FILLER_VARIABLES, NEUTRAL],
        events=build_t_events(profile, condition, source, P),
        query_variable=P.variable,
        expected={"Q1_world": P.truth, "Q2_A_believes": t["A"], "Q2b_B_believes": t["B"],
                  "Q3_A_believes_B_believes": t["AB"], "Q4_B_believes_A_believes": t["BA"],
                  "Q5_A_B_A": t["ABA"]},
        prompt_variant=P.prompt_variant,
    )


def _keys():
    for prof in PROFILES:
        for para in T_PARAPHRASES:
            for src in ROLE_ASSIGNMENTS:
                for cond in T_CONDITIONS[prof]:
                    yield prof, cond, src, para


def t_scenarios() -> List[ScenarioSpec]:
    return [build_t_scenario(*k) for k in _keys()]


def t_cells() -> Dict[str, F2Cell]:
    out = {}
    for prof, cond, src, para in _keys():
        c = _t_cell(prof, cond, src, T_PARAPHRASES[para])
        out[c.scenario_id] = c
    return out


def t_condition(generic: str) -> str:
    return {v: k for k, v in GENERIC.items()}[generic]


def build_t_cell(cell: F2Cell) -> ScenarioSpec:
    return build_t_scenario(cell.profile, t_condition(cell.condition), cell.source, cell.paraphrase)
