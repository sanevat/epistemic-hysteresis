"""Paraphrase-robustness harness and higher-order depth-foil validation."""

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
    """True when the higher-order target differs from the first-order target, so a"""
    return str(first_order_oracle) != str(higher_order_oracle)


def depth_discrimination(probes: Sequence[dict], first_order_by_agent: Dict[str, str]) -> Optional[float]:
    """Among higher-order probes, the fraction that are depth foils (oracle higher-order"""
    foils = []
    for p in probes:
        if p["order"] < 2:
            continue
        fo = first_order_by_agent.get(p["agent"])
        if fo is None:
            continue
        foils.append(is_depth_foil(fo, p["oracle_value"]))
    return None if not foils else sum(foils) / len(foils)
