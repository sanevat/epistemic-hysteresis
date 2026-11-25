"""Freeze the H3 design (no model call).

    python scripts/h3_prepare.py                       # write families, schedule, configs, power, manifest
    python scripts/h3_prepare.py --check               # verify that the frozen files are up to date
    python scripts/h3_prepare.py --candidates FILE     # reuse a candidate list (JSON) computed by h3_design.candidates

Writes
  configs/h3_families.json        frozen families (formal eligibility E1-E5, both name assignments)
  configs/h3_schedule.json        one seeded order, identical for both models (full design)
  configs/h3_claude.json          run config, Claude Sonnet 5.5 via Claude Code (H6 Part I harness)
  configs/h3_gpt_astra.json       run config, GPT-6 Astra via Codex CLI (H6 Part I harness)
  configs/h3f_claude.json         FEASIBILITY option (smaller; separate authorization id)
  configs/h3f_gpt_astra.json      FEASIBILITY option
  results/h3_power.json           simulation-based power (h3_power.grid)
  results/h3_manifest.json        prompts (sha256, target, certificate, isolation), formal checks,
                                  budgets, shallow baselines, PAER ledger validity, code hashes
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

from epistemic_hysteresis.rich import h3_design as D            # noqa: E402
from epistemic_hysteresis.rich import h3_power, paer             # noqa: E402
from epistemic_hysteresis.rich import h3_protocol as H           # noqa: E402
from epistemic_hysteresis.rich.model import h8_probes            # noqa: E402

CAP_FACTOR = 1.10
SLOTS = {"claude": "configs/h8_claude.json", "gpt_astra": "configs/h8_gpt_astra.json"}   # same harness as H6/H8
FEAS = {"families": 12, "R": 1, "arms": ("S0", "S0rep")}       # feasibility option: H3a and H3b only
FROZEN_CODE = ["src/epistemic_hysteresis/rich/h3_protocol.py", "src/epistemic_hysteresis/rich/h3_design.py",
               "src/epistemic_hysteresis/rich/h3_analysis.py", "src/epistemic_hysteresis/rich/h3_power.py",
               "src/epistemic_hysteresis/rich/paer.py", "src/epistemic_hysteresis/rich/protocol.py",
               "src/epistemic_hysteresis/rich/model.py", "src/epistemic_hysteresis/rich/runner.py",
               "src/epistemic_hysteresis/rich/baselines.py", "src/epistemic_hysteresis/rich/selection.py",
               "src/epistemic_hysteresis/rich/h34_design.py", "src/epistemic_hysteresis/agents/prompting.py",
               "scripts/h3_run.py", "scripts/h3_analyze.py", "scripts/h6_part1_run.py"]
# figure code (paper/figure_scripts/figs_h3.py) is presentation, not inference: not frozen
OUT = {"families": "configs/h3_families.json", "schedule": "configs/h3_schedule.json",
       "claude": "configs/h3_claude.json", "gpt_astra": "configs/h3_gpt_astra.json",
       "f_claude": "configs/h3f_claude.json", "f_gpt_astra": "configs/h3f_gpt_astra.json",
       "power": "results/h3_power.json", "manifest": "results/h3_manifest.json"}
P = {p.key: p for p in h8_probes()}
REUSE_POWER = False


def sha_text(p: str) -> str:
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def dump(obj) -> str:
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def run_config(slot: str, name: str, sched, auth: str) -> dict:
    base = json.loads((ROOT / SLOTS[slot]).read_text(encoding="utf-8"))
    n = sum(len(c["probes"]) for c in sched)
    cap = int(n * CAP_FACTOR)
    return {"name": name, "model": base["model"], "conversations": sched, "probe_set": "h8", "max_calls": cap,
            "cost_limit_usd": round(n * 0.2, 0), "expected_model": base["expected_model"],
            "expected_cli_version": base["expected_cli_version"], "authorization_id": auth,
            "authorized_max_attempts": cap}


def build(cands=None) -> dict:
    fams, screen = D.generate(cands=cands)
    for f in fams:
        f["analysis"] = D.analysis_view(f)
    files = {}
    files[OUT["families"]] = dump({
        "_README": ("FROZEN H3 families (seed %d): independent protocol variants, each with a reference order o0, "
                    "an oracle-commutative swap oc and an oracle-noncommutative swap on of the same blocks; "
                    "eligibility E1-E5 checked in both name assignments on the assigned surface. Deterministic "
                    "function of the oracle; no model data consulted." % D.SEED),
        "seed": D.SEED, "families": fams, "screen": screen})
    sched = D.schedule(fams)
    b = D.budget(sched)
    files[OUT["schedule"]] = dump({"_README": f"FROZEN H3 schedule: one randomized order, identical for both "
                                              f"models. R={D.R}. {b['invocations']} invocations per model.",
                                   "seed": D.SEED, "R": D.R, "arms": [list(a) for a in D.ARMS], "conversations": sched})
    for slot in SLOTS:
        files[OUT[slot]] = dump(run_config(slot, f"h3-{slot}", sched, f"h3-{slot}"))
    keep = {f["family_id"] for f in fams[:FEAS["families"]]}
    fsched = [c for c in D.schedule(fams, R_=FEAS["R"]) if c["item"].split("__")[0] in keep and c["arm"] in FEAS["arms"]]
    for slot in SLOTS:
        files[OUT["f_" + slot]] = dump(run_config(slot, f"h3f-{slot}", fsched, f"h3f-{slot}"))
    if REUSE_POWER and (ROOT / OUT["power"]).exists():          # deterministic (seeded); reuse a computed grid
        files[OUT["power"]] = (ROOT / OUT["power"]).read_text(encoding="utf-8")
    else:
        files[OUT["power"]] = dump({**h3_power.grid(n_sim=200),
                                    "effect_scale": {m: h3_power.effect_scale(m) for m in h3_power.ANCHORS}})
    return {"files": files, "fams": fams, "sched": sched, "budget": b, "fbudget": D.budget(fsched),
            "screen": screen}


def manifest(fams, sched, budget, fbudget, screen) -> dict:
    from epistemic_hysteresis.eval.manifest import _git_commit
    prompts, leaks, lengths, cert_kinds = [], 0, defaultdict(list), Counter()
    sem_ok = acc_ok = True
    same_len_within_family = True
    uniq = {}
    for c in sched:
        uniq.setdefault((c["item"], c["layout"], c["source"], c["para"], c["method"]), c["probes"])
    certs = {}
    for (item, lay, src, para, method), keys in sorted(uniq.items()):
        it = D.resolve_item(item, lay, src, para)
        s, i = H.build_system(it)
        if (item, src) not in certs:
            sem_ok &= all(D.semantic_checks(it).values())
            acc = D.accessibility(it, keys)
            acc_ok &= acc["target_constant_on_cells"] and acc["rendering_injective"]
            certs[(item, src)] = {k: D.certificate(it, k) for k in keys}
        for k in keys:
            p = P[k]
            local = s.runs[i].local(p.agent)
            text = H.render_method(method, it, local, p)
            other = "B" if p.agent == "A" else "A"
            mine = {o.text for o in local}
            lk = [o.text for o in s.runs[i].local(other) if o.text not in mine and o.text in text]
            leaks += len(lk)
            cert = certs[(item, src)][k]
            ok = cert["status"] is None or cert["status"] == "NONE" or D.verify_certificate(it, cert)
            cert_kinds[f"d{p.depth}|{cert['status']}"] += 1
            lengths[(item.split("__")[0], src, method, k)].append(len(text))
            prompts.append({"conversation": f"{item}__{lay}__src{src}__{para}__m{method}", "method": method,
                            "probe": k, "depth": p.depth, "target": s.value(i, p.ops),
                            "certificate": cert["status"], "certificate_verified": ok,
                            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
    same_len_within_family = all(len(set(v)) == 1 for v in lengths.values())
    earlier = set()
    for p in sorted((ROOT / "results").glob("*manifest*.json")):
        if p.name.startswith("h3_") and not p.name.startswith("h3_h4"):   # only the new H3 files
            continue
        try:
            earlier |= {x["sha256"] for x in json.loads(p.read_text(encoding="utf-8")).get("prompts", [])
                        if isinstance(x, dict) and "sha256" in x}
        except Exception:
            pass
    lv = Counter()
    for fam in fams:
        for src in "AB":
            for m in ("o0", "oc", "on"):
                it = D.make_item(fam, m, src)
                r = D.ledger_validity(it, D.asked_agent(fam, src))
                lv["prompts"] += 1
                lv["claims"] += r["claims"]
                lv["false_claims"] += len(r["false_claims"])
    chk_all = {f["family_id"]: D.family_checks(f, f["paraphrase"]) for f in fams}
    return {
        "git_commit_at_preparation": _git_commit(), "seed": D.SEED,
        "paer_v10_source_sha256": sha_text("src/epistemic_hysteresis/rich/paer.py"), "paer_version": paer.PAER_VERSION,
        "screen": screen,
        "families": {"n": len(fams), "contrast_depth": dict(Counter(str(f["contrast_depth"]) for f in fams)),
                     "asked_role": dict(Counter(f["asked_role"] for f in fams)),
                     "reports": dict(Counter(f["reports"] for f in fams)),
                     "correction": dict(Counter(f["correction"] for f in fams)),
                     "ack": dict(Counter(f["ack"] for f in fams)),
                     "swaps": dict(Counter(f"{f['cm_swap']}|{f['nc_swap']}" for f in fams)),
                     "surfaces": dict(Counter(f["paraphrase"] for f in fams))},
        "formal_checks": {f: {s: {k: v for k, v in r.items() if k != "targets"} for s, r in c.items()}
                          for f, c in chk_all.items()},
        "all_families_eligible": all(D.eligible(c) for c in chk_all.values()),
        "cm_probe_certification": dict(Counter(f"d{d}:{c['A']['E4_cm_probe_certified_by_depth'][str(d)]}"
                                               for c in chk_all.values() for d in (2, 3))),
        "budget_per_model": budget, "hard_cap_attempts_per_model": int(budget["invocations"] * CAP_FACTOR),
        "budget_total_two_models": 2 * budget["invocations"],
        "feasibility_option": {**FEAS, "budget_per_model": fbudget,
                               "hard_cap_attempts_per_model": int(fbudget["invocations"] * CAP_FACTOR)},
        "unique_prompts": len(prompts), "semantic_checks_ok": sem_ok, "accessibility_ok": acc_ok,
        "isolation_leaks": leaks, "certificates": dict(sorted(cert_kinds.items())),
        "certificates_verified": all(x["certificate_verified"] for x in prompts),
        "prompt_length_identical_across_orders_within_family": same_len_within_family,
        "prompts_identical_to_any_earlier_manifest": sum(x["sha256"] in earlier for x in prompts),
        "earlier_prompt_hashes_compared": len(earlier),
        "paer_v10_ledger_validity_on_h3": dict(lv),
        "shallow_baselines": D.shallow_baselines(fams),
        "prompt_length_chars_by_method": {m: round(statistics.fmean(len_ for (f, s, mm, k), v in lengths.items()
                                                                    if mm == m for len_ in v))
                                          for m in ("S0", "PAER")},
        "config_sha256": {p: sha_text(p) for p in (OUT["families"], OUT["schedule"], OUT["claude"], OUT["gpt_astra"],
                                                   OUT["f_claude"], OUT["f_gpt_astra"])},
        "code_sha256": {p: sha_text(p) for p in FROZEN_CODE},
        "prompts": prompts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--candidates")
    ap.add_argument("--reuse-power", action="store_true",
                    help="keep results/h3_power.json (seeded, deterministic) instead of recomputing it")
    a = ap.parse_args(argv)
    global REUSE_POWER
    REUSE_POWER = a.reuse_power
    cands = json.loads(Path(a.candidates).read_text(encoding="utf-8")) if a.candidates else None
    if a.check:
        man = json.loads((ROOT / OUT["manifest"]).read_text(encoding="utf-8"))
        bad = [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha_text(p) != h]
        if cands is not None or not bad:
            b = build(cands)
            bad += [p for p, txt in b["files"].items() if p != OUT["power"] and
                    (not (ROOT / p).exists() or (ROOT / p).read_text(encoding="utf-8") != txt)]
        print("H3 frozen files up to date" if not bad else f"OUT OF DATE: {bad}")
        return 0 if not bad else 1
    b = build(cands)
    for p, txt in b["files"].items():
        (ROOT / p).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / p).write_text(txt, encoding="utf-8")
    man = manifest(b["fams"], b["sched"], b["budget"], b["fbudget"], b["screen"])
    (ROOT / OUT["manifest"]).write_text(dump(man), encoding="utf-8")
    print(json.dumps({k: v for k, v in man.items()
                      if k not in ("prompts", "shallow_baselines", "code_sha256", "formal_checks")}, indent=1)[:8000])
    print(json.dumps(man["shallow_baselines"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
