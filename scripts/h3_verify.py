"""H3 offline pre-execution verification (no model call).

    python scripts/h3_verify.py [--out results/h3_preexecution_verification.txt]

1  frozen files: every config and code hash = results/h3_manifest.json; PAER v1.0
   source = H6 freeze; frozen protocol/oracle/renderer/PAER v1.1 = H8 manifest;
   no earlier result file changed (only new h3_* files)
2  conservative extension: without a RESET the H3 game equals the frozen protocol
   (runs, plausibility, observation texts, rules) for every frozen layout and variant
3  design: every family eligible (E1 same evidence, E2 commutative + 6-bisimilar,
   E3 contrast at d* <= 3 and certified, E5 order heuristic tempted) in both name
   assignments; families independent; manifest preflight (semantic checks,
   accessibility, certificates verified, 0 isolation leaks, prompt length equal
   across the three orders of a family, no prompt identical to an earlier one)
4  frozen PAER v1.0 ledger: 0 false delivery claims on H3 histories
5  shallow baselines: none solves both classes (Q < 0.75); the oracle Q = 1
6  mock end-to-end: runner (mock provider, oracle policy) -> h3_analysis
   (H3a CONTRADICTED, H3b CONTRADICTED, U = 0, T = 1)
7  dry run of both slots; budgets = schedule
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from epistemic_hysteresis.rich import h3_analysis as A    # noqa: E402
from epistemic_hysteresis.rich import h3_design as D      # noqa: E402
from epistemic_hysteresis.rich import h3_protocol as H    # noqa: E402
from epistemic_hysteresis.rich import protocol            # noqa: E402

LINES, OK = [], [True]


def check(name, cond, detail=""):
    LINES.append(f"{'PASS' if cond else 'FAIL'} {name}" + (f"  [{detail}]" if detail else ""))
    OK[0] &= bool(cond)
    print(LINES[-1], flush=True)


def sha_text(p):
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/h3_preexecution_verification.txt")
    a = ap.parse_args()
    man = json.loads((ROOT / "results/h3_manifest.json").read_text(encoding="utf-8"))
    # 1 frozen files
    bad = [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha_text(p) != h]
    check("every frozen H3 config and code file = manifest sha256", not bad, str(bad))
    h6 = json.loads((ROOT / "results/h6_manifest.json").read_text(encoding="utf-8"))
    check("PAER v1.0 source unchanged (sha256 = H6 freeze)", sha_text("src/epistemic_hysteresis/rich/paer.py")
          == h6["paer_source_sha256"] == man["paer_v10_source_sha256"])
    h8 = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
    fz = ["src/epistemic_hysteresis/rich/protocol.py", "src/epistemic_hysteresis/rich/model.py",
          "src/epistemic_hysteresis/rich/render.py", "src/epistemic_hysteresis/rich/paer_v11.py",
          "src/epistemic_hysteresis/rich/runner.py", "src/epistemic_hysteresis/rich/baselines.py"]
    check("frozen protocol, oracle, renderer, PAER v1.1, runner, baselines = H8 manifest",
          all(sha_text(p) == h8["code_sha256"][p] for p in fz))
    changed = [l for l in git("diff", "--name-only", "HEAD", "--", "results/").splitlines()
               if not (Path(l).name.startswith("h3_") and not Path(l).name.startswith("h3_h4"))
               and l != "results/f2r_invocation_ledger.jsonl"]
    check("no tracked earlier result file modified in the working tree", not changed, str(changed[:5]))
    # 2 conservative extension
    n = bad2 = 0
    for lay, order in H.FROZEN_ORDER.items():
        for corr in ("value", "retract"):
            for rep, kind in ((False, "value"), (True, "value"), (True, "flag")):
                for ack in ("none", "delivery", "mutual"):
                    for act in ((), (("e2", 0),), (("cr", 0),), (("d1", 0),), (("d3", 0),)):
                        it = H.H3Item("x", order=order, reset=False, tail=0, correction=corr, reports=rep,
                                      report_kind=kind, ack=ack, para="t0", actual=act)
                        s, i = H.build_system(it)
                        fs, fi = protocol.build_system(H._frozen_twin(it))
                        strip = lambda r: tuple(x for x in r.hidden if x[0] != "loc0")
                        n += 1
                        bad2 += ({strip(r): (r.kappa, r.obs) for r in s.runs} != {r.hidden: (r.kappa, r.obs) for r in fs.runs}
                                 or strip(s.runs[i]) != fs.runs[fi].hidden
                                 or H.protocol_rules(it) != protocol.protocol_rules(H._frozen_twin(it)))
    check("without a RESET the H3 game = the frozen protocol", bad2 == 0, f"{n} variants")
    # 3 design
    fams = D.load_families()
    chk = {f["family_id"]: D.family_checks(f, f["paraphrase"]) for f in fams}
    check("every family eligible in both name assignments on its surface", all(D.eligible(c) for c in chk.values()),
          f"{len(fams)} families")
    check("families independent (one per structure x correction x ack)",
          len({(f["structure"], f["correction"], f["ack"]) for f in fams}) == len(fams))
    check("manifest: semantic checks and accessibility", man["semantic_checks_ok"] and man["accessibility_ok"])
    check("manifest: every certificate verified", man["certificates_verified"], json.dumps(man["certificates"]))
    check("manifest: 0 information-isolation leaks", man["isolation_leaks"] == 0)
    check("manifest: prompt length identical across the three orders of a family",
          man["prompt_length_identical_across_orders_within_family"])
    check("manifest: no prompt identical to an earlier frozen prompt", man["prompts_identical_to_any_earlier_manifest"] == 0,
          f"{man['earlier_prompt_hashes_compared']} earlier hashes")
    # 4 PAER ledger
    lv = man["paer_v10_ledger_validity_on_h3"]
    check("frozen PAER v1.0 ledger: 0 false delivery claims on H3 histories", lv["false_claims"] == 0, json.dumps(lv))
    # 5 baselines
    sb = man["shallow_baselines"]
    PRIV = ("epistemic_oracle", "first_order_tracking")   # oracle; privileged (reads the partner's TRUE belief)
    worst = max((v["Q"], b) for b, v in sb.items() if b not in PRIV)
    check("no shallow (local-state) baseline solves both classes (Q < 0.75); oracle Q = 1",
          worst[0] < 0.75 and sb["epistemic_oracle"]["Q"] == 1.0, f"best shallow {worst[1]} Q={worst[0]}")
    # 6 mock end-to-end
    import h3_run
    h3_run.bind_h3()
    from epistemic_hysteresis.rich import runner
    with tempfile.TemporaryDirectory() as td:
        cfg = runner.load(h3_run.mock_config(str(Path(td) / "cfg.json")))
        res = runner.run(cfg, str(Path(td) / "mock"))
        ses = [json.loads(l) for l in Path(res["sessions.jsonl"]).read_text(encoding="utf-8").splitlines() if l]
    views = [f["analysis"] for f in fams]
    out = A.analyze_model(A.tidy(ses, views, "mock"), views)["primary"]
    check("mock oracle run -> H3a CONTRADICTED with U = 0", out["H3a"]["mean"] == 0
          and out["H3a"]["decision"].startswith("CONTRADICTED"), out["H3a"]["decision"])
    check("mock oracle run -> H3b CONTRADICTED with T = 1", out["H3b"]["T_mean"] == 1.0
          and out["H3b"]["decision"].startswith("CONTRADICTED"), out["H3b"]["decision"])
    check("mock run covers the whole schedule", len(ses) == len(cfg.conversations), f"{len(ses)} conversations")
    # 7 dry runs and budgets
    for slot, path in h3_run.CONFIG.items():
        c = runner.load(str(ROOT / path))
        pl = runner.plan(c)
        check(f"dry run {slot}: planned invocations = manifest budget",
              pl["planned_invocations"] == man["budget_per_model"]["invocations"],
              f"{pl['planned_invocations']} calls, cap {pl['hard_cap_attempts']}")
    (ROOT / a.out).write_text("\n".join(LINES) + f"\n\nOVERALL: {'PASS' if OK[0] else 'FAIL'}\n", encoding="utf-8")
    print("OVERALL", "PASS" if OK[0] else "FAIL")
    return 0 if OK[0] else 1


if __name__ == "__main__":
    sys.exit(main())
