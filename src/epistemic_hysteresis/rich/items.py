"""F2-HO-R proof-of-concept item catalogue.

Core items (layout, role and paraphrase vary separately): protocol variant
(correction states the value | bare retraction) x actual run, with reports off:

    full      every message and reply delivered
    ackloss   r's reply to the correction is lost (s cannot tell whether the
              correction arrived)
    corrloss  the correction itself is lost (s's local state is IDENTICAL to
              ackloss; r's is not)

Plus the natural clean control: s reads correctly, so no correction is ever sent.
"""

from __future__ import annotations

from typing import Dict, List

from .protocol import Item

ACTUAL = {
    "full": (),
    "ackloss": (("e2", 0),),
    "corrloss": (("d2", 0),),
}
CORE = [(c, a) for c in ("value", "retract") for a in ("full", "ackloss", "corrloss")]


def core_item(correction: str, actual: str, layout: str = "a", source: str = "A",
              para: str = "t0", plausibility: str = "default") -> Item:
    return Item(item_id=f"R_{correction}_{actual}__{layout}__src{source}__{para}",
                source=source, layout=layout, correction=correction, reports=False, para=para,
                actual=ACTUAL[actual], plausibility=plausibility)


def clean_item(layout: str = "a", source: str = "A", para: str = "t0") -> Item:
    from .protocol import TRUTH
    return Item(item_id=f"R_clean__{layout}__src{source}__{para}", source=source, layout=layout,
                correction="value", reports=False, para=para, actual=(("ra", TRUTH[para]),))


def catalogue(layouts=("a", "b", "r"), sources=("A", "B"), paras=("t0", "t2")) -> Dict[str, Item]:
    out = {}
    for para in paras:
        for src in sources:
            for lay in layouts:
                for c, a in CORE:
                    it = core_item(c, a, lay, src, para)
                    out[it.item_id] = it
                it = clean_item(lay, src, para)
                out[it.item_id] = it
    return out


# --------------------------------------------------------------------------- #
# Frozen evaluation set v2 (rich/selection.select, size 8, certified_only=True,
# min_certified=4): adversarially selected to minimise the best shallow baseline
# AND post-hoc mixture, scored on depth-certifiable probes of both role
# assignments; reproduced by `eh f2r-audit`. Values: (correction, reports,
# report_kind, hidden variables of the ACTUAL run that differ from "all
# delivered"; cs = cr = 1, loc = truth, ra = misreading throughout).
#
# v1 (selected before flag reports existed) was DISCARDED: none of its depth-3
# belief probes was certifiable (docs/f2r_design.md, section 4).
# --------------------------------------------------------------------------- #
SELECTED = {
    "S1_value_flag_corrloss":        ("value",   True,  "flag",  (("d2", 0),)),
    "S2_value_norep_corrreplyloss":  ("value",   False, "value", (("e2", 0),)),
    "S3_value_rep_corrloss_ackloss": ("value",   True,  "value", (("d2", 0), ("e3", 0))),
    "S4_retract_norep_full":         ("retract", False, "value", ()),
    "S5_retract_rep_full":           ("retract", True,  "value", ()),
    "S6_value_rep_corrloss_reploss": ("value",   True,  "value", (("d2", 0), ("d3", 0))),
    "S7_value_rep_three_losses":     ("value",   True,  "value", (("e1", 0), ("d2", 0), ("d3", 0))),
    "S8_retract_flag_reportackloss": ("retract", True,  "flag",  (("e3", 0),)),
}
SELECTED_V1_DISCARDED = {
    "S1_retract_rep_replyloss1": ("retract", True, (("e1", 0),)),
    "S2_value_norep_corrloss": ("value", False, (("d2", 0),)),
    "S3_retract_rep_corrloss_repl": ("retract", True, (("d2", 0), ("d3", 0))),
    "S4_value_rep_corrloss_reploss": ("value", True, (("d2", 0), ("d3", 0))),
    "S5_retract_rep_full": ("retract", True, ()),
    "S6_retract_rep_m1loss": ("retract", True, (("d1", 0),)),
    "S7_value_rep_corr_report_acks": ("value", True, (("e1", 0), ("d2", 0), ("e3", 0))),
    "S8_value_rep_reply1_corr_rep": ("value", True, (("e1", 0), ("d2", 0), ("d3", 0))),
}


def selected_item(name: str, layout: str = "a", source: str = "A", para: str = "t0") -> Item:
    corr, rep, kind, act = SELECTED[name]
    return Item(item_id=f"{name}__{layout}__src{source}__{para}", source=source, layout=layout,
                correction=corr, reports=rep, report_kind=kind, para=para, actual=act)
