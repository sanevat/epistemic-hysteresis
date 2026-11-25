"""H8-R: reduced, EXPLORATORY Claude evaluation drawn from the frozen H8 schedule.

Nothing here creates or edits a prompt. H8-R is a fixed subset of the
conversations in ``configs/h8_claude.json`` (H8 freeze ``1d2cff7``):
- every selected conversation dict is byte-identical to the frozen one;
- the relative order of the frozen randomized schedule is kept;
- therefore every prompt equals a prompt of the H8 manifest, which is certified
  and isolation-checked, and every target equals the oracle.

GPT-6 Astra has already answered the same conversations (results/h8_gpt_astra_s1),
so the Claude-GPT comparison is on identical prompts.

Selection (15 families, both roles, cells p and m, layout a = early correction):

| arm | depths | replicates | foil (m cells) | calls |
|---|---|---|---|---|
| S0\\|a | 3, 5 | r0, r1 | yes | 360 |
| PAER11\\|a | 3, 5 | r0, r1 | yes | 360 |
| E\\|a | 3, 5 | r0 | yes | 180 |
| A1\\|a | 3, 5 | r0 | yes | 180 |
| S0\\|b (delayed, hysteresis, secondary) | 5 | r0 | no | 60 |
| S0\\|a_repeat (exact-repeat placebo, secondary) | 5 | r100 | no | 60 |
| **total** | | | | **1,200** |

Why depths 3 and 5 only: the asked agent is the recipient at both
(docs/h8_depth_role_confound.md); depth 4 is the source and is confounded.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[3]
FROZEN_CONFIG = "configs/h8_claude.json"
DEPTHS = (3, 5)
SELECT: Dict[str, Dict[int, tuple]] = {          # arm -> depth -> replicates
    "S0|a": {3: (0, 1), 5: (0, 1)},
    "PAER11|a": {3: (0, 1), 5: (0, 1)},
    "E|a": {3: (0,), 5: (0,)},
    "A1|a": {3: (0,), 5: (0,)},
    "S0|b": {5: (0,)},
    "S0|a_repeat": {5: (100,)},
}
AUTH_ID = "h8r-claude"
CAP_FACTOR = 1.10


def depth_of(conv: dict) -> int:
    return int(conv["item"].split("__")[1][1:])


def selected(conv: dict) -> bool:
    reps = SELECT.get(conv["arm"], {}).get(depth_of(conv))
    return reps is not None and conv["replicate"] in reps


def select(frozen_convs: List[dict]) -> List[dict]:
    return [c for c in frozen_convs if selected(c)]


def load_frozen(path: str = FROZEN_CONFIG) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def budget(convs: List[dict]) -> dict:
    by_arm, by_depth = {}, {}
    main = foil = 0
    for c in convs:
        n = len(c["probes"])
        by_arm[c["arm"]] = by_arm.get(c["arm"], 0) + n
        d = f"d{depth_of(c)}"
        by_depth[d] = by_depth.get(d, 0) + n
        main += 1
        foil += n - 1
    total = main + foil
    return {"conversations": len(convs), "invocations": total, "main_probe_calls": main, "foil_probe_calls": foil,
            "by_arm": dict(sorted(by_arm.items())), "by_depth": dict(sorted(by_depth.items())),
            "hard_cap_attempts": int(round(total * CAP_FACTOR))}


def run_config(frozen: dict) -> dict:
    convs = select(frozen["conversations"])
    b = budget(convs)
    cfg = {k: v for k, v in frozen.items() if k != "conversations"}
    cfg.update({"name": AUTH_ID, "authorization_id": AUTH_ID, "authorized_max_attempts": b["hard_cap_attempts"],
                "max_calls": b["hard_cap_attempts"],
                "cost_limit_usd": round(frozen["cost_limit_usd"] * b["hard_cap_attempts"] / frozen["max_calls"], 2)})
    cfg["conversations"] = convs
    return cfg
