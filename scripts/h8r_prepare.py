"""Freeze H8-R, the reduced exploratory Claude evaluation. No model call.

    python scripts/h8r_prepare.py           # write configs/h8r_claude.json, results/h8r_power.json, results/h8r_manifest.json
    python scripts/h8r_prepare.py --check   # verify the frozen files are up to date

The run config is a subset of the frozen configs/h8_claude.json, with conversation
dicts copied verbatim. Every prompt sha256 is taken from the H8 manifest (results/h8_manifest.json),
which is not modified.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8r_design as D   # noqa: E402
from epistemic_hysteresis.rich import h8r_power as P    # noqa: E402

N_SIM = 600
FROZEN_CODE = ["src/epistemic_hysteresis/rich/h8r_design.py", "src/epistemic_hysteresis/rich/h8r_analysis.py",
               "src/epistemic_hysteresis/rich/h8r_power.py", "src/epistemic_hysteresis/rich/h8_analysis.py",
               "src/epistemic_hysteresis/rich/paer.py", "src/epistemic_hysteresis/rich/paer_v11.py",
               "src/epistemic_hysteresis/rich/runner.py", "src/epistemic_hysteresis/rich/protocol.py",
               "src/epistemic_hysteresis/rich/model.py", "src/epistemic_hysteresis/rich/render.py",
               "src/epistemic_hysteresis/agents/prompting.py", "scripts/h8r_run.py"]
OUT = {"config": "configs/h8r_claude.json", "power": "results/h8r_power.json", "manifest": "results/h8r_manifest.json"}


def sha_text(p: str) -> str:
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dump(obj) -> str:
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def build(power: dict = None) -> dict:
    frozen = D.load_frozen()
    cfg = D.run_config(frozen)
    h8man = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
    K = lambda cid: re.sub(r"__r\d+__", "__", cid)
    frozen_prompts = {(K(x["conversation"]), x["probe"]): x for x in h8man["prompts"]}
    prompts, seen = [], set()
    for c in cfg["conversations"]:
        from epistemic_hysteresis.rich import runner
        cid = runner.Conversation(**c).conv_id
        for p in c["probes"]:
            x = frozen_prompts[(K(cid), p)]
            key = (K(cid), p)
            if key not in seen:
                seen.add(key)
                prompts.append(x)
    files = {OUT["config"]: dump(cfg)}
    if power is not None:
        files[OUT["power"]] = dump(power)
    b = D.budget(cfg["conversations"])
    man = {
        "status": "EXPLORATORY reduced Claude evaluation (H8-R); the confirmatory H8 design remains results/h8_manifest.json",
        "h8_freeze_commit": "1d2cff7",
        "h8_manifest_sha256": sha_text("results/h8_manifest.json"),
        "frozen_source_config": D.FROZEN_CONFIG, "frozen_source_config_sha256": sha_text(D.FROZEN_CONFIG),
        "selection": {a: {f"d{d}": list(r) for d, r in v.items()} for a, v in D.SELECT.items()},
        "authorization_id": D.AUTH_ID, "budget": b,
        "unique_prompts": len(prompts),
        "certificates": {k: sum(1 for x in prompts if x["certificate"] == k) for k in sorted({x["certificate"] for x in prompts})},
        "certificates_verified": all(x["certificate_verified"] for x in prompts),
        "prompts": prompts,
    }
    return {"files": files, "manifest": man}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if a.check:
        b = build()
        bad = [p for p, txt in b["files"].items() if (ROOT / p).read_text(encoding="utf-8") != txt]
        man = json.loads((ROOT / OUT["manifest"]).read_text(encoding="utf-8"))
        bad += [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha_text(p) != h]
        print("H8-R frozen files up to date" if not bad else f"STALE: {bad}")
        return 1 if bad else 0
    power = P.grid(n_sim=N_SIM, hyst_R=1)
    b = build(power)
    for p, txt in b["files"].items():
        (ROOT / p).write_text(txt, encoding="utf-8", newline="\n")
    man = b["manifest"]
    man["git_commit_at_preparation"] = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                                      capture_output=True, text=True).stdout.strip()
    man["config_sha256"] = {OUT["config"]: sha_text(OUT["config"]), OUT["power"]: sha_text(OUT["power"])}
    man["code_sha256"] = {p: sha_text(p) for p in FROZEN_CODE}
    (ROOT / OUT["manifest"]).write_text(dump(man), encoding="utf-8", newline="\n")
    print(json.dumps(man["budget"], indent=1))
    print("wrote", *b["files"], OUT["manifest"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
