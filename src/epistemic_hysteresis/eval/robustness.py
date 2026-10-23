"""Paraphrase-robustness harness and higher-order depth-foil validation.

* ``paraphrase_prompts`` renders k semantically-equivalent paraphrases of a probe
  (varying instruction wording), for checking that a model's answer is stable to
  surface form rather than cued by it.
* ``answer_stability`` reports the agreement rate of a set of answers (1.0 = all
  identical). A real-model robustness run queries the paraphrases and feeds the
  answers here; with deterministic mocks that read structured state, stability is
  trivially 1.0 (the harness itself is validated offline).
* ``is_depth_foil`` / ``depth_discrimination`` identify probes where the correct
  higher-order answer DIFFERS from the agent's own first-order answer, so a
  first-order-echo shortcut cannot score — the HopToM-style effective-depth check.
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional, Sequence

from ..formal.language import Variable
from ..agents.prompting import render_prompt


def paraphrase_prompts(me, view_events, variables: Sequence[Variable], path, var,
                       all_agents=("A", "B"), k: int = 3) -> List[str]:
    return [render_prompt(me, view_events, variables, path, var, all_agents, variant=i)
            for i in range(k)]


def answer_stability(answers: Sequence[str]) -> Optional[float]:
    """Fraction of answers equal to the modal answer (1.0 = perfectly stable)."""
    xs = [str(a) for a in answers]
    if not xs:
        return None
    return Counter(xs).most_common(1)[0][1] / len(xs)


def is_depth_foil(first_order_oracle: str, higher_order_oracle: str) -> bool:
    """True when the higher-order target differs from the first-order target, so a
    first-order-echo heuristic would fail — the probe genuinely tests depth."""
    return str(first_order_oracle) != str(higher_order_oracle)


def depth_discrimination(probes: Sequence[dict], first_order_by_agent: Dict[str, str]) -> Optional[float]:
    """Among higher-order probes, the fraction that are depth foils (oracle higher-order
    value differs from the predicting agent's first-order oracle value)."""
    foils = []
    for p in probes:
        if p["order"] < 2:
            continue
        fo = first_order_by_agent.get(p["agent"])
        if fo is None:
            continue
        foils.append(is_depth_foil(fo, p["oracle_value"]))
    return None if not foils else sum(foils) / len(foils)
