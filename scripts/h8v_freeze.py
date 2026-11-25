"""Freeze H8-V (validation of PAER v2 on unseen families). No model call.

    python scripts/h8v_freeze.py           # write the frozen files and the manifest
    python scripts/h8v_freeze.py --check   # verify that the frozen files are up to date

Writes:
- configs/h8v_families.json (screened families on the new surfaces);
- configs/h8v_claude.json (run config: seeded order, pins and cap);
- results/h8v_power.json (simulation, 1,000 runs per point);
- results/h8v_manifest.json (sha256 of every config and code file, every prompt sha256 and target,
  the budget, and the sha256 of the H8 and H8-R manifests).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8v_design as V  # noqa: E402

AUTH_ID = "h8v-claude"
N_SIM = 1000
OUT = {"families": "configs/h8v_families.json", "config": "configs/h8v_claude.json",
       "power": "results/h8v_power.json", "manifest": "results/h8v_manifest.json"}
FROZEN_CODE = [
    "src/epistemic_hysteresis/rich/h8v_design.py", "src/epistemic_hysteresis/rich/h8v_runner.py",
    "src/epistemic_hysteresis/rich/h8v_analysis.py", "src/epistemic_hysteresis/rich/paer_v2.py",
    "src/epistemic_hysteresis/rich/paer_v11.py", "src/epistemic_hysteresis/rich/paer.py",
    "src/epistemic_hysteresis/rich/h6_methods.py", "src/epistemic_hysteresis/rich/runner.py",
    "src/epistemic_hysteresis/rich/heldout.py", "src/epistemic_hysteresis/rich/protocol.py",
    "src/epistemic_hysteresis/rich/render.py", "src/epistemic_hysteresis/rich/model.py",
    "src/epistemic_hysteresis/rich/h8_design.py", "src/epistemic_hysteresis/rich/h8_analysis.py",
    "src/epistemic_hysteresis/rich/h1_analysis.py", "src/epistemic_hysteresis/rich/h34_analysis.py",
    "src/epistemic_hysteresis/rich/h8f_oracle.py", "src/epistemic_hysteresis/rich/h8f_coding.py",
    "src/epistemic_hysteresis/agents/prompting.py", "scripts/h8v_run.py", "scripts/h8v_analyze.py",
]


def sha(p: str) -> str:
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dump(obj) -> str:
    return json.dumps(obj, indent=1, ensure_ascii=False, default=str) + "\n"


def build(power=None) -> dict:
    scr = V.screen()
    fams = V.families(scr)
    convs = V.schedule(fams)
    b = V.budget(convs)
    base = json.loads((ROOT / "configs/h8r_claude.json").read_text(encoding="utf-8"))
    cfg = {k: v for k, v in base.items() if k != "conversations"}
    cfg.update({"name": AUTH_ID, "authorization_id": AUTH_ID, "authorized_max_attempts": b["authorized_max_attempts"],
                "max_calls": b["authorized_max_attempts"], "cost_limit_usd": 300.0, "conversations": convs})
    fam_file = {"_README": "FROZEN H8-V families: H3/H4 structures never used in H8/H8-R, screened at depths 3 and 5 "
                           "(frozen and independent oracle), on the new surfaces t11-t14. Contrast families carry the "
                           "depth-d contrast; control families keep the value justified although the last link is lost.",
                "seed": V.SEED, "vocabularies": {k: list(v) for k, v in V.NEW_VOCAB.items()},
                "screen": {k: [{"structure": r["structure"], "checks": r["checks"]} for r in v] for k, v in scr.items()},
                "families": fams}
    files = {OUT["families"]: dump(fam_file), OUT["config"]: dump(cfg)}
    if power is not None:
        files[OUT["power"]] = dump(power)
    return {"files": files, "budget": b, "screen": {k: [r["structure"] for r in v] for k, v in scr.items()}}


def prompts_manifest() -> list:
    from epistemic_hysteresis.rich import h8v_runner, runner
    h8v_runner.install(str(ROOT / OUT["families"]))
    pf = runner.preflight(runner.load(str(ROOT / OUT["config"])))
    rows = []
    for c in pf["conversations"]:
        for p in c["probes"]:
            rows.append({"conversation": c["conversation"], "probe": p["probe"], "target": p["target"],
                         "certificate": p["certificate"], "certificate_verified": p["certificate_verified"],
                         "isolation_leaks": len(p["isolation_leaks"]), "sha256": p["prompt_sha256"]})
    return rows, pf["all_ok"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if a.check:
        b = build()
        bad = [p for p, txt in b["files"].items() if (ROOT / p).read_text(encoding="utf-8") != txt]
        man = json.loads((ROOT / OUT["manifest"]).read_text(encoding="utf-8"))
        bad += [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha(p) != h]
        print("H8-V frozen files up to date" if not bad else f"STALE: {bad}")
        return 1 if bad else 0
    power = {"_README": "P(decision inputs) for V1-V3 at Holm-first alpha 0.05/3: pos = significant positive with CI "
                        "above 0, neg = significant negative, equiv = 95% CI inside +-0.20. 9 structures x 8 distinct "
                        "prompts per arm and cell (4 surfaces x 2 roles), one call per prompt; comparators at the "
                        "H8-R depth-5 floor unless the scenario says otherwise (rich/h8v_design.simulate).",
             "n_sim": N_SIM, "sd_prompt": V.SD_PROMPT, "results": V.power_grid(n_sim=N_SIM)}
    b = build(power)
    for p, txt in b["files"].items():
        (ROOT / p).write_text(txt, encoding="utf-8", newline="\n")
    rows, ok = prompts_manifest()
    man = {"status": "FROZEN H8-V design (validation of PAER v2 on unseen families); NOT RUN; needs authorization",
           "authorization_id": AUTH_ID, "budget": b["budget"], "screen": b["screen"],
           "h8_manifest_sha256": sha("results/h8_manifest.json"),
           "h8r_manifest_sha256": sha("results/h8r_manifest.json"),
           "git_commit_at_freeze": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                                  capture_output=True, text=True).stdout.strip(),
           "config_sha256": {OUT[k]: sha(OUT[k]) for k in ("families", "config", "power")},
           "code_sha256": {p: sha(p) for p in FROZEN_CODE},
           "preflight_all_ok": ok, "n_prompts": len(rows), "prompts": rows}
    (ROOT / OUT["manifest"]).write_text(dump(man), encoding="utf-8", newline="\n")
    print(json.dumps(b["budget"], indent=1))
    print("preflight all_ok:", ok, "prompts:", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
