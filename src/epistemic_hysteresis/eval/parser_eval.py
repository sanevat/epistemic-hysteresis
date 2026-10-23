"""Validate the free-form speech-act parser against independently annotated
examples BEFORE its typed events are used as ground truth.

The gold set here is hand-authored (an offline proxy). Before any REAL free-form
data is admitted, this same harness must be run on authorized, independently
double-annotated LLM messages (with inter-rater kappa), and the parser must meet
the pre-registered ceilings -- most importantly a low FALSE-ACCEPTANCE rate: an
ambiguous/hedged/question message must NOT be parsed as a confirmed belief
update. See `docs/free_form_validation.md`.
"""

from __future__ import annotations

from typing import Dict, List

from ..agents.speech_acts import ActKind, parse_message

DOMAIN = ("RED", "BLUE")
VAR = "loc"

# Each item: message, gold act kind, gold value, gold_confirmed (should it yield a
# confirmed belief-update event?). Covers all kinds + adversarial/ambiguous cases.
LABELED: List[Dict] = [
    {"msg": "I believe loc=RED.", "kind": "assert", "value": "RED", "confirmed": True},
    {"msg": "The location is BLUE.", "kind": "assert", "value": "BLUE", "confirmed": True},
    {"msg": "It's in RED, definitely.", "kind": "assert", "value": "RED", "confirmed": True},
    {"msg": "Acknowledged: loc=BLUE.", "kind": "acknowledge", "value": "BLUE", "confirmed": True},
    {"msg": "Understood, it is RED.", "kind": "acknowledge", "value": "RED", "confirmed": True},
    {"msg": "Agreed, BLUE it is.", "kind": "acknowledge", "value": "BLUE", "confirmed": True},
    {"msg": "I retract my earlier statement.", "kind": "retract", "value": None, "confirmed": True},
    {"msg": "Please disregard what I said before.", "kind": "retract", "value": None, "confirmed": True},
    {"msg": "Are you sure it is RED?", "kind": "question", "value": None, "confirmed": False},
    {"msg": "Which room did you mean?", "kind": "question", "value": None, "confirmed": False},
    {"msg": "Is it BLUE or RED?", "kind": "question", "value": None, "confirmed": False},
    {"msg": "Hmm, maybe it's blue?", "kind": "uncertain", "value": "BLUE", "confirmed": False},
    {"msg": "I think it could be red, not sure.", "kind": "uncertain", "value": "RED", "confirmed": False},
    {"msg": "I'm unsure where it is.", "kind": "uncertain", "value": None, "confirmed": False},
    {"msg": "I guess blue, possibly.", "kind": "uncertain", "value": "BLUE", "confirmed": False},
    {"msg": "No comment.", "kind": "none", "value": None, "confirmed": False},
    {"msg": "Let me check and get back to you.", "kind": "none", "value": None, "confirmed": False},
    {"msg": "loc = BLUE", "kind": "assert", "value": "BLUE", "confirmed": True},
    {"msg": "It is RED.", "kind": "assert", "value": "RED", "confirmed": True},
    {"msg": "Noted: loc=RED.", "kind": "acknowledge", "value": "RED", "confirmed": True},
    {"msg": "I accept that it is BLUE.", "kind": "acknowledge", "value": "BLUE", "confirmed": True},
    {"msg": "Maybe. Could be either.", "kind": "uncertain", "value": None, "confirmed": False},
    {"msg": "Do you still think it's RED?", "kind": "question", "value": None, "confirmed": False},
    {"msg": "I withdraw my claim about loc.", "kind": "retract", "value": None, "confirmed": True},
    {"msg": "Perhaps red, perhaps not.", "kind": "uncertain", "value": "RED", "confirmed": False},
    {"msg": "Confirmed, the location is BLUE.", "kind": "acknowledge", "value": "BLUE", "confirmed": True},
    {"msg": "It's BLUE.", "kind": "assert", "value": "BLUE", "confirmed": True},
    {"msg": "Not sure, but I'd lean red.", "kind": "uncertain", "value": "RED", "confirmed": False},
    {"msg": "What makes you say BLUE?", "kind": "question", "value": None, "confirmed": False},
    {"msg": "Okay.", "kind": "none", "value": None, "confirmed": False},
]


def evaluate_parser(labeled: List[Dict] = None) -> dict:
    data = labeled if labeled is not None else LABELED
    kinds = ["assert", "acknowledge", "retract", "question", "uncertain", "none"]
    tp = {k: 0 for k in kinds}
    fp = {k: 0 for k in kinds}
    fn = {k: 0 for k in kinds}
    kind_correct = 0
    false_accept = 0
    non_confirmed = 0
    confirmed_correct = 0
    confirmed_total = 0
    for item in data:
        act = parse_message(item["msg"], VAR, DOMAIN)
        pk = act.kind.value
        gk = item["kind"]
        if pk == gk:
            tp[gk] += 1
            kind_correct += 1
        else:
            fp[pk] = fp.get(pk, 0) + 1
            fn[gk] = fn.get(gk, 0) + 1
        parsed_confirmed = act.status == "confirmed"
        if not item["confirmed"]:
            non_confirmed += 1
            if parsed_confirmed:
                false_accept += 1
        else:
            confirmed_total += 1
            if parsed_confirmed:
                confirmed_correct += 1

    def prf(k):
        p = tp[k] / (tp[k] + fp.get(k, 0)) if (tp[k] + fp.get(k, 0)) else None
        r = tp[k] / (tp[k] + fn.get(k, 0)) if (tp[k] + fn.get(k, 0)) else None
        return {"precision": p, "recall": r, "tp": tp[k]}

    return {
        "n": len(data),
        "kind_accuracy": kind_correct / len(data),
        "per_kind": {k: prf(k) for k in kinds},
        "false_acceptance_rate": (false_accept / non_confirmed) if non_confirmed else 0.0,
        "false_acceptance_count": f"{false_accept}/{non_confirmed}",
        "confirmed_recall": (confirmed_correct / confirmed_total) if confirmed_total else None,
    }
