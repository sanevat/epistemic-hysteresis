"""H8-F: deterministic coding of Claude's written reasoning on the m-cell main probes (offline).

The coding is behavioural and textual. It classifies what the response TEXT
says. It makes no claim about the model's internal states.

The codebook was written after reading a few responses. It is not
pre-registered, so it is EXPLORATORY. It is checked against a blind hand
coding of a stratified random sample (``results/h8f_handcoding.json``).

Features (case-insensitive regular expressions over the response):

| feature | meaning |
|---|---|
| ``recognized`` | the missing last link is mentioned as expected-but-not-observed, missing, never seen or lost |
| ``loss_inferred`` | the response says a message or confirmation was (or may have been) lost, or that a failure occurred |
| ``rule_misread`` | the absence of the last link is called normal or not a failure, or the response adopts an explanation with no lost message |
| ``dismissed`` | the missing link is declared not to change the answer ("doesn't change", "only affects whether …") |
| ``partner_doubt`` | the response attributes to the OTHER agent uncertainty about an earlier link (one perspective shift) |
| ``content_grounding`` | the nested levels are justified by the correction having been delivered or received |
| ``levels_enumerated`` | the response walks through the nesting level by level |

Codes for a WRONG answer (value instead of UNKNOWN), applied hierarchically:

| code | meaning |
|---|---|
| ``F_format`` | the last line is not an ANSWER line (a response-format error) |
| ``F_not_recognized`` | the missing last link is never mentioned |
| ``F_rule_misread`` | mentioned, but treated as normal or not a failure (misreading of the protocol rules) |
| ``F_recognized_not_propagated`` | mentioned and a loss inferred, but no perspective shift: dismissed at the first level |
| ``F_partial_propagation`` | at least one perspective shift into the other agent's doubt, yet a value is answered |

Correct answers (UNKNOWN) are coded ``C_correct`` with the same features
recorded, for contrast.
"""

from __future__ import annotations

import re
from typing import Dict

FLAGS = re.I | re.S

_LAST = (r"(confirmation of (my|your|the) confirmation|final (message|confirmation|acknowledg\w*|reply|link)"
         r"|last (message|confirmation|acknowledg\w*|link|reply)|follow-up|(their|its|his|her|A's|B's) reply to"
         r"|acknowledg\w* (of|to|for) my (\"|')?got your confirmation)")
_MISSING = r"(not (been )?(observed|seen|received|arrived)|never (arrived|came|saw|received|observed)|missing|didn't (get|see|receive)|did not (get|see|receive)|wasn't (received|observed)|absent|lost|haven't (seen|received|observed)|have not (seen|received|observed)|no (sign|reply|record))"
RX = {
    "recognized": re.compile(rf"{_LAST}.{{0,160}}{_MISSING}|{_MISSING}.{{0,160}}{_LAST}", FLAGS),
    "forced_loss": re.compile(r"either[^.]{0,160}(was|were|is|got) lost"
                              r"|(one|a|another|extra|second|third|further|more|at least one) (unusual )?failure"
                              r"( (has )?occurred| happened|\.|,| either way)"
                              r"|means (that )?(at least )?one (message|failure|of)"
                              r"|one (message|of (them|those|these)|of the two) (was|must have been|has been) lost"
                              r"|costs? at least one failure|one more failure|one loss among|at least one (was|of them was) lost",
                              FLAGS),
    "zero_loss": re.compile(r"no lost messages|no (unusual )?failures? (is |are )?(needed|required|at all)"
                            r"|needs? no failures|zero failures|with no losses|no losses assumed"
                            r"|takes? (it|them) (as|to be) delivered|(it|that|this) was delivered(?! .{0,40}lost)"
                            r"|so it is not kept|every message and reply was delivered|not forced to assume any loss"
                            r"|(does not|doesn't) force an extra failure|no unusual failure is needed"
                            r"|no messages need to have been lost|fits one explanation with no", FLAGS),
    "dismissed": re.compile(r"(doesn't|does not|don't|do not|won't|will not|wouldn't|would not|can't|cannot|"
                            r"didn't|did not|never) (change|affect|alter|matter|bear on|touch)"
                            r"|only (affects|concerns|matters for|bears on|tells|changes)|irrelevant|regardless"
                            r"|no (effect|bearing|impact) on|not relevant|makes no difference", FLAGS),
    "partner_doubt": re.compile(r"(Agent )?[AB] (doesn't|does not|cannot|can't|couldn't|could not|has no way to"
                                r"|has no evidence|can never|would not|wouldn't) (know|tell|be sure|confirm|have evidence|rule out)"
                                r"|in (that|this|such a|one|some) (history|histories|case|world)[^.]{0,80}(A|B) (has no|lacks|"
                                r"doesn't know|does not know|cannot|can't|would not know|wouldn't know)"
                                r"|from (Agent )?[AB]'s (point of view|perspective|side|own view)[^.]{0,160}"
                                r"(lost|doesn't know|does not know|uncertain|cannot|can't|not know|no evidence)"
                                r"|(A|B)'s (own )?fewest-failure (explanations|histories)[^.]{0,160}(lost|include|split|differ)",
                                FLAGS),
    "content_grounding": re.compile(r"(correction|it) (was|had been|has been|having been) (delivered|received)"
                                    r"|(received|got) (the|its|A's|B's|their|my) correction"
                                    r"|correction (arrived|reached|got through|being delivered|was delivered)", FLAGS),
    "levels_enumerated": re.compile(r"(level|layer)s?.{0,400}(level|layer)s?|each (deeper|further) (level|layer)"
                                    r"|(first|second|third|fourth|fifth|deepest|innermost|outermost) level", FLAGS),
}
_CONCL_UNKNOWN = re.compile(r"(answer|result|conclusion)\s*(is|:)\s*\**UNKNOWN|\bis UNKNOWN\b", re.I)


def features(text: str) -> Dict[str, bool]:
    return {k: bool(rx.search(text)) for k, rx in RX.items()}


def code(text: str, parsed: str) -> Dict[str, object]:
    f = features(text)
    body = text.rsplit("ANSWER:", 1)[0]
    last = text.strip().splitlines()[-1] if text.strip() else ""
    if parsed == "UNKNOWN":
        c = "C_correct"
    elif not re.match(r"\s*\**ANSWER:", last, re.I):
        c = "F_format"
    elif f["partner_doubt"]:
        c = "F_partial_propagation"
    elif f["forced_loss"] and not f["zero_loss"]:
        c = "F_loss_inferred_not_propagated"
    else:
        c = "F_no_loss_inferred"
    return {"code": c, **f}


CODES = ("F_format", "F_no_loss_inferred", "F_loss_inferred_not_propagated", "F_partial_propagation", "C_correct")
