"""H8-V offline check"""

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
