"""F2-HO-R proof-of-concept item catalogue."""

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
