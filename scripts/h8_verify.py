"""H8 offline pre-execution verification (no model call).

    python scripts/h8_verify.py [--out results/h8_preexecution_verification.txt] [--quick]

1  frozen files: every config and code hash = results/h8_manifest.json; PAER v1.0
   source unchanged since the H6 freeze; earlier results untouched
2  regression: every prompt (and oracle target) of every earlier frozen run
   config re-renders byte-identically after the additive H8 extension
3  design: 15 families eligible at depths 3-5 in both roles on their surfaces
   (certified, depth-exact, early/delayed (d+1)-bisimilar, padding inert);
   targets balanced; foils TRUE; manifest preflight (certificates verified,
   0 isolation leaks); no prompt identical to an earlier one
4  PAER: v1.1 = v1.0 on every v1.0 regime; ledger validity (v1.1 0 false claims;
   v1.0 verbatim: valid at d3, incomplete at d4, one false sentence at d5)
5  shallow baselines: none discriminates p from m (J = 0)
6  mock end-to-end: runner (mock provider) -> h8_analysis for 3 policies
7  runner dry run for both slots; installed CLI versions = pinned
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8_analysis as A     # noqa: E402
from epistemic_hysteresis.rich import h8_design as D       # noqa: E402
from epistemic_hysteresis.rich import paer, paer_v11, runner   # noqa: E402
from epistemic_hysteresis.rich.protocol import build_system    # noqa: E402

LINES, OK = [], [True]


def check(name, cond, detail=""):
    LINES.append(f"{'PASS' if cond else 'FAIL'} {name}" + (f"  [{detail}]" if detail else ""))
    OK[0] &= bool(cond)
    print(LINES[-1], flush=True)


def info(s):
    LINES.append("INFO " + s)
    print(LINES[-1], flush=True)


def sha_text(p):
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def frozen():
    man = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
    bad = [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha_text(p) != h]
    check("every frozen H8 config and code file = manifest sha256", not bad, f"{len(man['code_sha256'])} code, "
          f"{len(man['config_sha256'])} configs; changed: {bad}")
    h6 = json.loads((ROOT / "results/h6_manifest.json").read_text(encoding="utf-8"))
    check("PAER v1.0 source unchanged (sha256 = H6 freeze)", sha_text("src/epistemic_hysteresis/rich/paer.py")
          == h6["paer_source_sha256"] == man["paer_v10_source_sha256"])
    tracked_changed = [l for l in git("diff", "--name-only", "fb4b9c7", "--", "results/").splitlines()
                       if not Path(l).name.startswith("h8_") and l != "results/f2r_invocation_ledger.jsonl"]
    check("no earlier result file changed since fb4b9c7 (only new h8_* files)", not tracked_changed, str(tracked_changed[:5]))
    return man


def regression(quick):
    base = json.loads((ROOT / "results/h8_prior_prompt_hashes_before.json").read_text(encoding="utf-8"))["configs"]
    if quick:
        info("regression skipped (--quick)")
        return
    bad, n = [], 0
    for path, want in sorted(base.items()):
        raw = json.loads((ROOT / path).read_text(encoding="utf-8"))
        cfg = runner.RichConfig.model_validate({"name": path, "conversations": raw["conversations"],
                                                "probe_set": raw.get("probe_set", "standard")})
        hs = []
        for conv in cfg.conversations:
            item = runner.resolve_item(conv.item, conv.layout, conv.source, conv.para)
            s, i = build_system(item)
            for p in conv.select(cfg.probes()):
                txt = conv.render(item, s.runs[i].local(p.agent), p)
                hs.append(hashlib.sha256(txt.encode("utf-8")).hexdigest() + "|" + str(s.value(i, p.ops)))
        n += len(hs)
        got = hashlib.sha256("\n".join(hs).encode()).hexdigest() + f" n={len(hs)}"
        if got != want:
            bad.append(path)
    check("every earlier frozen prompt and target re-renders identically after the H8 extension",
          not bad, f"{len(base)} run configs, {n} prompts; differ: {bad}")


def design(man):
    fams = D.load_families()
    check("15 families, 5 per report variant", len(fams) == 15 and
          sorted(man["families"]["reports"].values()) == [5, 5, 5], json.dumps(man["families"]["reports"]))
    bad = []
    for f in fams:
        chk = D.family_checks(f, f["paraphrase"], f["pad"])
        if not D.eligible(chk):
            bad.append(f["family_id"])
    check("every family on its surface: certified, depth-exact, early/delayed (d+1)-bisimilar, padding inert (<= 3)",
          not bad, f"{len(fams)} families x 2 roles x 3 depths; failing: {bad}")
    check("manifest preflight: all ok, every certificate verified, 0 isolation leaks",
          man["preflight_all_ok"] and man["certificates_verified"] and man["isolation_leaks"] == 0,
          f"{man['unique_prompts']} unique prompts; certificates {man['certificates']}")
    main_ok = foil_none = 0
    for x in man["prompts"]:
        d = int(x["conversation"].split("__")[1][1:])
        if len(x["probe"]) == d:
            main_ok += x["certificate"] == "CERTIFIED_SURFACE_MATCHED" and x["certificate_verified"]
        else:
            foil_none += x["certificate"] == "NONE"
    n_main = sum(len(x["probe"]) == int(x["conversation"].split("__")[1][1:]) for x in man["prompts"])
    check("every main-probe prompt has a verified surface-matched depth certificate (uncertified = foils only)",
          main_ok == n_main and man["certificates"].get("NONE", 0) == foil_none,
          f"main {main_ok}/{n_main}; uncertified foils {foil_none}")
    t = man["targets_S0"]
    bal = all(t.get(f"d{d}|p|main=TRUE", 0) == t.get(f"d{d}|m|main=UNKNOWN", 0) > 0 for d in D.DEPTHS)
    foils = all(t.get(f"d{d}|m|foil=TRUE", 0) > 0 and not t.get(f"d{d}|m|foil=UNKNOWN") for d in D.DEPTHS)
    check("targets balanced (p TRUE = m UNKNOWN at every depth) and every foil target TRUE", bal and foils, json.dumps(t))
    check("no H8 prompt identical to any earlier prompt", man["prompts_identical_to_any_earlier_manifest"] == 0,
          f"compared with {man['earlier_prompt_hashes_compared']} earlier prompt hashes")
    b = man["budget_per_model"]
    check("budget per model = 4,680 invocations (3,600 main + 1,080 foil); cap 5,148",
          b["invocations"] == 4680 and b["main_probe_calls"] == 3600 and b["foil_probe_calls"] == 1080
          and man["hard_cap_attempts_per_model"] == 5148, json.dumps(b["by_arm"]))
    return fams


def paer_checks(man, fams):
    from epistemic_hysteresis.rich.h6_design import cell_item, load_families
    from epistemic_hysteresis.rich.model import h8_probes
    P = {p.key: p for p in h8_probes()}
    n = diff = 0
    for fam in load_families("configs/h6_families.json"):
        for c in ("N", "Dp", "Dm", "Mp", "Mm"):
            for src in ("A", "B"):
                it = cell_item(fam, "value", c, src)
                s, i = build_system(it)
                for key in ("AB", "BA", "ABA", "BAB"):
                    p = P[key]
                    loc = s.runs[i].local(p.agent)
                    n += 1
                    diff += paer.render_method("PAER", it, loc, p) != paer_v11.render_method("PAER11", it, loc, p)
    check("PAER v1.1 renders exactly the v1.0 prompt on every v1.0 regime (all 24 H6 families)", diff == 0,
          f"{n} prompts compared")
    lv = man["paer_ledger_validity"]
    v11_ok = all(lv[f"v1.1|d{d}"]["false_claims"] == 0 and lv[f"v1.1|d{d}"]["prompts_with_unmentioned_links"] == 0
                 for d in D.DEPTHS)
    check("PAER v1.1 ledger: 0 false claims and complete at depths 3-5", v11_ok, json.dumps({k: v for k, v in lv.items() if k.startswith("v1.1")}))
    v10 = (lv["v1.0|d3"]["false_claims"] == 0 and lv["v1.0|d3"]["prompts_with_unmentioned_links"] == 0
           and lv["v1.0|d4"]["false_claims"] == 0 and lv["v1.0|d4"]["prompts_with_unmentioned_links"] == lv["v1.0|d4"]["prompts"]
           and lv["v1.0|d5"]["prompts_with_a_false_claim"] == lv["v1.0|d5"]["prompts"] == lv["v1.0|d5"]["false_claims"])
    check("PAER v1.0 verbatim (pre-declared): valid and complete at d3, incomplete at d4, one false sentence per d5 prompt",
          v10, json.dumps({k: v for k, v in lv.items() if k.startswith("v1.0")}))


def baselines(man):
    sb = man["shallow_baselines"]
    J = {b: max(abs(v[f"d{d}"]["J"]) for d in D.DEPTHS) for b, v in sb.items() if b != "epistemic_oracle"}
    ba = {b: max(v[f"d{d}"]["balanced_accuracy"] for d in D.DEPTHS) for b, v in sb.items() if b != "epistemic_oracle"}
    check("no shallow baseline discriminates p from m (J = 0, balanced accuracy <= 0.5 at every depth)",
          max(J.values()) == 0 and max(ba.values()) <= 0.5, f"{len(J)} baselines; oracle J = 1")


def mock(fams):
    sch = json.loads((ROOT / "configs/h8_schedule.json").read_text(encoding="utf-8"))["conversations"]
    keep = {f["family_id"] for f in fams[:3]}
    sub = [c for c in sch if c["item"].split("__")[0] in keep]
    out = {}
    with tempfile.TemporaryDirectory() as td:
        for pol in ("epistemic_oracle", "recursive_perspective", "always_unknown"):
            cfg = runner.RichConfig(name=f"h8-mock-{pol}", model={"provider": "mock", "model": "mock"},
                                    mock_policy=pol, conversations=sub, probe_set="h8")
            res = runner.run(cfg, str(Path(td) / pol))
            ses = [json.loads(l) for l in Path(res["sessions.jsonl"]).read_text(encoding="utf-8").splitlines()]
            r = A.analyze({"mock": A.tidy(ses, "mock")})["per_model"]["mock"]
            pd = r["secondary"]["per_depth"]
            out[pol] = (pd["S0|a|d5|BA"]["mean"], pd["S0|a|d5|J"]["mean"], res["invocations"])
    info("mock (3 families, every arm): " + json.dumps(out))
    check("mock end-to-end: oracle BA 1 / J 1; recursive_perspective and always_unknown BA 0.5 / J 0",
          out["epistemic_oracle"][:2] == (1.0, 1.0) and out["recursive_perspective"][:2] == (0.5, 0.0)
          and out["always_unknown"][:2] == (0.5, 0.0))


def dry_and_cli():
    for slot in ("claude", "gpt_astra"):
        r = subprocess.run([sys.executable, "scripts/h8_run.py", "--slot", slot, "--prefix", f"results/h8_{slot}_s1"],
                           cwd=ROOT, capture_output=True, text=True)
        check(f"dry run {slot}: frozen design verified, 0 attempts charged, resume at 0, no call",
              r.returncode == 0 and "frozen H8 design verified" in r.stdout and "charged 0" in r.stdout
              and "resume at index 0" in r.stdout and "DRY-RUN" in r.stdout, r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr[-200:])
    from epistemic_hysteresis.eval.manifest import _claude_cli_version
    from epistemic_hysteresis.agents.codex_headless import codex_cli_version
    for slot, fn in (("claude", _claude_cli_version), ("gpt_astra", codex_cli_version)):
        cfg = json.loads((ROOT / f"configs/h8_{slot}.json").read_text(encoding="utf-8"))
        v = fn() or ""
        check(f"installed CLI for {slot} == pinned {cfg['expected_cli_version']} (version query only)",
              cfg["expected_cli_version"] in v, v.strip())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/h8_preexecution_verification.txt")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    man = frozen()
    regression(a.quick)
    fams = design(man)
    paer_checks(man, fams)
    baselines(man)
    mock(fams)
    dry_and_cli()
    n_fail = sum(l.startswith("FAIL") for l in LINES)
    n_pass = sum(l.startswith("PASS") for l in LINES)
    LINES.append(f"{n_pass} PASS, {n_fail} FAIL  " + ("ALL PASS" if OK[0] else "CHECKS FAILED"))
    print(LINES[-1])
    (ROOT / a.out).write_text("\n".join(LINES) + "\n", encoding="utf-8")
    return 0 if OK[0] else 1


if __name__ == "__main__":
    sys.exit(main())
