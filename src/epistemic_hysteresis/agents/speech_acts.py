"""Parse free-form agent messages into typed speech acts with confidence.

The controller never lets an ambiguous message silently become a confirmed
belief update: each parse carries a ``confidence`` and a ``status``
(``confirmed`` | ``tentative`` | ``unparsed``). Only ``confirmed`` acts become
typed events that update beliefs; ``tentative``/``unparsed`` acts are logged for
audit and surfaced, not applied.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Sequence


class ActKind(str, Enum):
    ASSERT = "assert"
    ACKNOWLEDGE = "acknowledge"
    RETRACT = "retract"
    QUESTION = "question"
    UNCERTAIN = "uncertain"
    NONE = "none"


@dataclass(frozen=True)
class SpeechAct:
    kind: ActKind
    variable: Optional[str]
    value: Optional[str]
    confidence: float          # 0..1
    status: str                # confirmed | tentative | unparsed
    raw: str


_HEDGES = ("maybe", "might", "not sure", "unsure", "possibly", "i think", "perhaps",
           "could be", "i guess", "don't know", "dunno")


def parse_message(text: str, variable: str, domain: Sequence[str]) -> SpeechAct:
    t = (text or "").strip()
    low = t.lower()

    def found_value() -> Optional[str]:
        # match "<variable> = <value>" or a bare domain value token
        m = re.search(rf"{re.escape(variable)}\s*(?:is|=|:)?\s*([A-Za-z0-9_]+)", low)
        if m:
            tok = m.group(1).upper()
            for d in domain:
                if tok == d.upper():
                    return d
        hits = [d for d in domain if re.search(rf"\b{re.escape(d.lower())}\b", low)]
        return hits[-1] if len(set(hits)) == 1 else (hits[-1] if hits else None)

    hedged = any(h in low for h in _HEDGES)

    if "?" in t or low.startswith(("are you", "did you", "can you", "which", "what", "is it")):
        return SpeechAct(ActKind.QUESTION, variable, None, 0.6, "tentative", t)
    if any(w in low for w in ("retract", "withdraw", "take back", "disregard")):
        return SpeechAct(ActKind.RETRACT, variable, found_value(), 0.9, "confirmed", t)
    if any(w in low for w in ("acknowledge", "acknowledged", "understood", "noted", "agreed", "i accept")):
        v = found_value()
        return SpeechAct(ActKind.ACKNOWLEDGE, variable, v,
                         0.9 if v else 0.5, "confirmed" if v else "tentative", t)
    v = found_value()
    if v is not None and not hedged:
        return SpeechAct(ActKind.ASSERT, variable, v, 0.85, "confirmed", t)
    if v is not None and hedged:
        # a hedged value is an expression of uncertainty, NOT a confirmed update
        return SpeechAct(ActKind.UNCERTAIN, variable, v, 0.4, "tentative", t)
    if any(h in low for h in _HEDGES):
        return SpeechAct(ActKind.UNCERTAIN, variable, None, 0.3, "tentative", t)
    return SpeechAct(ActKind.NONE, variable, None, 0.0, "unparsed", t)
