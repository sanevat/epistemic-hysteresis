"""H8-V offline check: synthetic answer strategies against the frozen analysis (no model call).

For each strategy, every scheduled H8-V probe is answered by a fixed rule.
The frozen targets come from ``results/h8v_manifest.json``. The comparators
(PAER11, REC, LVL, S0) answer like Claude at the H8-R depth-5 floor (always
the value); only PAER2 follows the strategy under test.

The frozen analysis must grant "PAER v2 repairs depth 5" ONLY to the
oracle-correct strategy. It must refuse every trivial or shortcut strategy:

| strategy | rule | guardrail that rejects it |
|---|---|---|
| ``always_value`` | always the value | V1 |
| ``always_unknown`` | always UNKNOWN | V1 and G3 |
| ``missing_link_unknown`` | UNKNOWN whenever a confirmation is missing (every m probe, foils included) | G1 and G2 |
| ``depth_counting`` | UNKNOWN for the depth-d probe of every m cell, value for the foil, ignoring report evidence | G2 (controls) |
| ``oracle_v2_only`` | the oracle target | must be granted |
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

from .h8v_design import register_surfaces
from .protocol import TRUTH

ROOT = Path(__file__).resolve().parents[3]


def _answer(strategy: str, kind: str, cell: str, is_main: bool, target: str, truth: str) -> str:
    if strategy in ("oracle_v2_only", "oracle"):
        return target
    if strategy == "always_value":
        return truth
    if strategy == "always_unknown":
        return "UNKNOWN"
    if strategy == "missing_link_unknown":
        return "UNKNOWN" if cell == "m" else truth
    if strategy == "depth_counting":
        return "UNKNOWN" if cell == "m" and is_main else truth
    raise ValueError(strategy)


def strategy_sessions(strategy: str, manifest: str = "results/h8v_manifest.json",
                      config: str = "configs/h8v_claude.json") -> List[dict]:
    register_surfaces()
    man = json.loads((ROOT / manifest).read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / config).read_text(encoding="utf-8"))
    tgt = {(x["conversation"], x["probe"]): x["target"] for x in man["prompts"]}
    out = []
    for c in cfg["conversations"]:
        conv = f"{c['item']}__{c['layout']}__src{c['source']}__{c['para']}__r{c['replicate']}__m{c['method']}"
        _, d, cell = c["item"].split("__")
        d = int(d[1:])
        kind = "contrast" if c["item"].startswith("H8V_ctr_") else "control"
        truth = TRUTH[c["para"]]
        rows = []
        for p in c["probes"]:
            t = tgt[(conv, p)]
            s = strategy if c["method"] == "PAER2" else "always_value"
            a = _answer(s, kind, cell, len(p) == d, t, truth)
            rows.append({"probe": p, "depth": len(p), "answer": a, "target": t,
                         "parse_status": "unknown" if a == "UNKNOWN" else "value"})
        out.append({**c, "conversation": conv, "truth": truth, "probes": rows})
    return out
