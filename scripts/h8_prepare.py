"""Freeze the H8 design (no model call).

    python scripts/h8_prepare.py            # write families, schedule, run configs, power, manifest
    python scripts/h8_prepare.py --check    # verify that the frozen files are up to date

Writes
  configs/h8_families.json     15 depth-ladder families on new surfaces
  configs/h8_schedule.json     one seeded order, identical for both models
  configs/h8_claude.json       run config, Claude Sonnet 5.5 via Claude Code (H6 Part I harness)
  configs/h8_gpt_astra.json    run config, GPT-6 Astra via Codex CLI (H6 Part I harness)
  results/h8_power.json        simulation-based power (h8_power.grid)
  results/h8_manifest.json     prompts (sha256, target, certificate, isolation), formal checks,
                               budgets, code hashes of the frozen H8 code
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8_design as D            # noqa: E402
from epistemic_hysteresis.rich import h8_power, paer, paer_v11, runner   # noqa: E402
from epistemic_hysteresis.rich.h6_methods import HINT          # noqa: E402
from epistemic_hysteresis.rich.protocol import build_system    # noqa: E402

CAP_FACTOR = 1.10
SLOTS = {"claude": "configs/h6_single_claude.json", "gpt_astra": "configs/h6_single_gpt_astra.json"}
FROZEN_CODE = ["src/epistemic_hysteresis/rich/h8_design.py", "src/epistemic_hysteresis/rich/h8_analysis.py",
               "src/epistemic_hysteresis/rich/h8_power.py", "src/epistemic_hysteresis/rich/paer_v11.py",
               "src/epistemic_hysteresis/rich/paer.py", "src/epistemic_hysteresis/rich/h6_methods.py",
               "src/epistemic_hysteresis/rich/protocol.py", "src/epistemic_hysteresis/rich/model.py",
               "src/epistemic_hysteresis/rich/render.py", "src/epistemic_hysteresis/rich/runner.py",
               "src/epistemic_hysteresis/rich/heldout.py", "src/epistemic_hysteresis/rich/baselines.py",
               "src/epistemic_hysteresis/rich/validation.py", "src/epistemic_hysteresis/rich/selection.py",
               "src/epistemic_hysteresis/rich/h3_taxonomy.py",
               "src/epistemic_hysteresis/agents/prompting.py", "scripts/h8_run.py"]
OUT = {"families": "configs/h8_families.json", "schedule": "configs/h8_schedule.json",
       "claude": "configs/h8_claude.json", "gpt_astra": "configs/h8_gpt_astra.json",
       "power": "results/h8_power.json", "manifest": "results/h8_manifest.json"}


def sha_text(p: str) -> str:
    """sha256 of a text file with normalized line endings (stable across checkouts)."""
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dump(obj) -> str:
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def build() -> dict:
    fams, screen = D.generate()
    files = {}
    files[OUT["families"]] = dump({
        "_README": ("FROZEN H8 families (seed %d): every H3/H4 structure eligible at depths 3, 4 and 5 in both "
                    "role assignments (certified, depth-exact, early/delayed bisimilar, inert padding), on the "
                    "new surfaces t7-t10. Deterministic function of the oracle; no model data consulted." % D.SEED),
        "seed": D.SEED, "families": fams,
        "screen_on_reference_surface": screen})
    sched = D.schedule(fams)
    b = D.budget(sched)
    files[OUT["schedule"]] = dump({
        "_README": (f"FROZEN H8 schedule: one randomized order, identical for both models. R_primary="
                    f"{D.R_PRIMARY}, R_secondary={D.R_SECONDARY}. {b['invocations']} invocations per model."),
        "seed": D.SEED, "R_primary": D.R_PRIMARY, "R_secondary": D.R_SECONDARY, "arms": [list(a) for a in D.ARMS],
        "conversations": sched})
    n = b["invocations"]
    cap = int(n * CAP_FACTOR)
    for slot, src in SLOTS.items():
        base = json.loads((ROOT / src).read_text(encoding="utf-8"))
        cfg = {"name": f"h8-{slot}", "model": base["model"], "conversations": sched, "probe_set": "h8",
               "max_calls": cap, "cost_limit_usd": round(n * 0.2, 0), "expected_model": base["expected_model"],
               "expected_cli_version": base["expected_cli_version"], "authorization_id": f"h8-{slot}",
               "authorized_max_attempts": cap}
        files[OUT[slot]] = dump(cfg)
    files[OUT["power"]] = dump(h8_power.grid(n_sim=400))
    return {"files": files, "fams": fams, "sched": sched, "budget": b, "cap": cap}


def manifest(fams, sched, budget, cap) -> dict:
    from epistemic_hysteresis.eval.manifest import _git_commit
    # write families first so runner.resolve_item can see them
    seen = {}
    for c in sched:
        seen.setdefault((c["item"], c["layout"], c["source"], c["para"], c["method"]), set()).update(c["probes"])
    uniq = [runner.Conversation(item=it, layout=lay, source=src, para=para, method=m, probes=sorted(k))
            for (it, lay, src, para, m), k in sorted(seen.items())]
    cfg = runner.RichConfig(name="h8-preflight", conversations=uniq, probe_set="h8")
    pf = runner.preflight(cfg)
    P = {p.key: p for p in cfg.probes()}
    prompts, lengths, leaks = [], defaultdict(list), 0
    for conv, cv in zip(uniq, pf["conversations"]):
        item = runner.resolve_item(conv.item, conv.layout, conv.source, conv.para)
        s, i = build_system(item)
        for x in cv["probes"]:
            leaks += len(x["isolation_leaks"])
            text = conv.render(item, s.runs[i].local(P[x["probe"]].agent), P[x["probe"]])
            d = int(conv.item.split("__")[1][1:])
            lengths[(conv.method, d)].append(len(text))
            prompts.append({"conversation": cv["conversation"], "method": conv.method, "probe": x["probe"],
                            "target": x["target"], "certificate": x["certificate"],
                            "certificate_verified": x["certificate_verified"], "sha256": x["prompt_sha256"]})
    earlier = set()
    for p in sorted((ROOT / "results").glob("*manifest*.json")):
        if p.name.startswith("h8"):
            continue
        try:
            earlier |= {x["sha256"] for x in json.loads(p.read_text(encoding="utf-8")).get("prompts", [])
                        if isinstance(x, dict) and "sha256" in x}
        except Exception:
            pass
    # ledger validity of PAER v1.0 verbatim and v1.1, every cell x layout x role
    lv = defaultdict(lambda: Counter())
    for fam in fams:
        for src in ("A", "B"):
            for d in D.DEPTHS:
                for cell in D.CELLS:
                    for let in ("a", "b"):
                        it = D.cell_item(fam, d, cell, src, fam["paraphrase"], D.layout_code(let, fam["pad"][src][str(d)]))
                        for v in ("1.0", "1.1"):
                            r = D.ledger_validity(it, D.asked_agent(d, src), v)
                            c = lv[f"v{v}|d{d}"]
                            c["prompts"] += 1
                            c["claims"] += r["claims"]
                            c["false_claims"] += len(r["false_claims"])
                            c["prompts_with_a_false_claim"] += bool(r["false_claims"])
                            c["prompts_with_unmentioned_links"] += bool(r["unmentioned_links"])
    targets = Counter()
    for x in prompts:
        if x["method"] == "S0":
            _, d, cell = x["conversation"].split("__")[:3]
            foil = len(x["probe"]) == int(d[1:]) - 1
            targets[f"{d}|{cell}|{'foil' if foil else 'main'}={'UNKNOWN' if x['target'] == 'UNKNOWN' else 'TRUE'}"] += 1
    return {
        "git_commit_at_preparation": _git_commit(), "seed": D.SEED,
        "paer_v10_source_sha256": sha_text("src/epistemic_hysteresis/rich/paer.py"),
        "paer_v10_version": paer.PAER_VERSION, "paer_v11_version": paer_v11.PAER_VERSION,
        "baseline_E_text_sha256": hashlib.sha256(HINT.encode("utf-8")).hexdigest(),
        "families": {"n": len(fams), "reports": dict(Counter(f["reports"] for f in fams)),
                     "surfaces": dict(Counter(f["paraphrase"] for f in fams)),
                     "pads": dict(Counter(f"{s}:{json.dumps(f['pad'][s], sort_keys=True)}" for f in fams for s in "AB"))},
        "budget_per_model": budget, "hard_cap_attempts_per_model": cap,
        "budget_total_two_models": 2 * budget["invocations"],
        "unique_prompts": len(prompts), "preflight_all_ok": pf["all_ok"], "isolation_leaks": leaks,
        "certificates": dict(Counter(x["certificate"] for x in prompts)),
        "certificates_verified": all(x["certificate_verified"] for x in prompts),
        "prompts_identical_to_any_earlier_manifest": sum(x["sha256"] in earlier for x in prompts),
        "earlier_prompt_hashes_compared": len(earlier),
        "targets_S0": dict(sorted(targets.items())),
        "paer_ledger_validity": {k: dict(v) for k, v in sorted(lv.items())},
        "shallow_baselines": D.shallow_baselines(fams),
        "prompt_length_chars_by_method_depth": {f"{m}|d{d}": round(statistics.fmean(v))
                                                for (m, d), v in sorted(lengths.items())},
        "config_sha256": {p: sha_text(p) for p in (OUT["families"], OUT["schedule"], OUT["claude"], OUT["gpt_astra"])},
        "code_sha256": {p: sha_text(p) for p in FROZEN_CODE},
        "prompts": prompts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    b = build()
    if a.check:
        bad = [p for p, txt in b["files"].items()
               if not (ROOT / p).exists() or (ROOT / p).read_text(encoding="utf-8") != txt]
        man = json.loads((ROOT / OUT["manifest"]).read_text(encoding="utf-8"))
        bad += [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha_text(p) != h]
        print("H8 frozen files up to date" if not bad else f"OUT OF DATE: {bad}")
        return 0 if not bad else 1
    for p, txt in b["files"].items():
        (ROOT / p).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / p).write_text(txt, encoding="utf-8")
    man = manifest(b["fams"], b["sched"], b["budget"], b["cap"])
    (ROOT / OUT["manifest"]).write_text(dump(man), encoding="utf-8")
    print(json.dumps({k: v for k, v in man.items() if k not in ("prompts", "shallow_baselines", "code_sha256")},
                     indent=1)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
