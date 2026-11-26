"""Prepare the separately labelled REDUCED H3 execution (H3-R). No model call.

    python scripts/h3r_prepare.py [--reuse-power]     # write configs, power, manifest
    python scripts/h3r_prepare.py --check             # verify that the H3-R files are up to date

The frozen full H3 design (configs/h3_*.json, results/h3_manifest.json) is read,
never written. Writes
  configs/h3r_claude.json, configs/h3r_gpt_astra.json   run configs (authorization ids h3r-<slot>)
  results/h3r_power.json                                pilot-calibrated power (rich/h3r_power.py)
  results/h3r_manifest.json                             design, exact budgets, caps, prompt equality
                                                        with the frozen manifest, code and config hashes
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import h3_prepare                                                # noqa: E402  (run_config, FROZEN_CODE)
from epistemic_hysteresis.rich import h3_design as D             # noqa: E402
from epistemic_hysteresis.rich import h3_protocol as H           # noqa: E402
from epistemic_hysteresis.rich import h3r_design as RD           # noqa: E402
from epistemic_hysteresis.rich import h3r_power as RP            # noqa: E402
from epistemic_hysteresis.rich.model import h8_probes            # noqa: E402

CAP_FACTOR = h3_prepare.CAP_FACTOR
SLOTS = ("claude", "gpt_astra")
OUT = {"claude": "configs/h3r_claude.json", "gpt_astra": "configs/h3r_gpt_astra.json",
       "power": "results/h3r_power.json", "manifest": "results/h3r_manifest.json"}
CODE = h3_prepare.FROZEN_CODE + ["src/epistemic_hysteresis/rich/h3r_design.py",
                                 "src/epistemic_hysteresis/rich/h3r_power.py",
                                 "scripts/h3r_run.py", "scripts/h3r_analyze.py"]
PILOT = "results/h3f_tidy_rows.json"         # planning input of the power analysis ONLY
P = {p.key: p for p in h8_probes()}


def sha_text(p: str) -> str:
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dump(obj) -> str:
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def build(reuse_power: bool) -> dict:
    fams = D.load_families()
    sched = RD.schedule(fams)
    files = {}
    for slot in SLOTS:
        cfg = h3_prepare.run_config(slot, f"h3r-{slot}", sched, f"h3r-{slot}")
        files[OUT[slot]] = dump(cfg)
    if reuse_power and (ROOT / OUT["power"]).exists():
        files[OUT["power"]] = (ROOT / OUT["power"]).read_text(encoding="utf-8")
    else:
        views = [f["analysis"] for f in fams]
        pilot = json.loads((ROOT / PILOT).read_text(encoding="utf-8"))
        files[OUT["power"]] = dump(RP.grid(pilot, views, n_sim=400, processes=4))
    return {"files": files, "fams": fams, "sched": sched}


def prompt_equality(sched) -> dict:
    """Every H3-R prompt must be byte-identical to a frozen H3 manifest prompt (same sha256)."""
    man = json.loads((ROOT / "results/h3_manifest.json").read_text(encoding="utf-8"))
    frozen = {(p["conversation"], p["probe"]): p["sha256"] for p in man["prompts"]}
    seen, missing, differ = set(), 0, 0
    for c in sched:
        key = f"{c['item']}__{c['layout']}__src{c['source']}__{c['para']}__m{c['method']}"
        for k in c["probes"]:
            if (key, k) in seen:
                continue
            seen.add((key, k))
            it = D.resolve_item(c["item"], c["layout"], c["source"], c["para"])
            s, i = H.build_system(it)
            p = P[k]
            h = hashlib.sha256(H.render_method(c["method"], it, s.runs[i].local(p.agent), p).encode("utf-8")).hexdigest()
            if (key, k) not in frozen:
                missing += 1
            elif frozen[(key, k)] != h:
                differ += 1
    return {"unique_prompts": len(seen), "not_in_frozen_manifest": missing, "hash_differs_from_frozen": differ}


def manifest(fams, sched) -> dict:
    from epistemic_hysteresis.eval.manifest import _git_commit
    b = D.budget(sched)
    reps = Counter(c["replicate"] for c in sched)
    power = json.loads((ROOT / OUT["power"]).read_text(encoding="utf-8"))
    return {
        "label": "H3-R (reduced confirmatory execution; separate from the frozen full design)",
        "git_commit_at_preparation": _git_commit(),
        "design": RD.DESIGN, "seed": RD.SEED, "replicate_ids": dict(sorted(reps.items())),
        "families": [f["family_id"] for f in fams],
        "budget_per_model": b, "hard_cap_attempts_per_model": int(b["invocations"] * CAP_FACTOR),
        "budget_total_two_models": 2 * b["invocations"],
        "hard_cap_total_two_models": 2 * int(b["invocations"] * CAP_FACTOR),
        "frozen_full_design_reference": {"manifest": "results/h3_manifest.json",
                                         "manifest_sha256": sha_text("results/h3_manifest.json"),
                                         "invocations_per_model": json.loads(
                                             (ROOT / "results/h3_manifest.json").read_text(encoding="utf-8"))
                                         ["budget_per_model"]["invocations"]},
        "prompt_equality_with_frozen": prompt_equality(sched),
        "power_reference": {"file": OUT["power"], "sha256": sha_text(OUT["power"]),
                            "pilot_input": PILOT, "pilot_input_sha256": sha_text(PILOT),
                            "n_sim": power["n_sim"]},
        "config_sha256": {OUT[s]: sha_text(OUT[s]) for s in SLOTS},
        "code_sha256": {p: sha_text(p) for p in CODE},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--reuse-power", action="store_true")
    a = ap.parse_args(argv)
    if a.check:
        man = json.loads((ROOT / OUT["manifest"]).read_text(encoding="utf-8"))
        bad = [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha_text(p) != h]
        b = build(reuse_power=True)
        bad += [p for p, txt in b["files"].items() if (ROOT / p).read_text(encoding="utf-8") != txt]
        print("H3-R files up to date" if not bad else f"OUT OF DATE: {bad}")
        return 0 if not bad else 1
    b = build(a.reuse_power)
    for p, txt in b["files"].items():
        (ROOT / p).write_text(txt, encoding="utf-8")
    man = manifest(b["fams"], b["sched"])
    (ROOT / OUT["manifest"]).write_text(dump(man), encoding="utf-8")
    print(json.dumps(man, indent=1)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
