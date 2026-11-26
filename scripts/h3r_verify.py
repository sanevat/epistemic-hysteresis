"""H3-R offline pre-execution verification (no model call).

    python scripts/h3r_verify.py [--out results/h3r_preexecution_verification.txt]

1  frozen full H3 design unchanged (every hash of results/h3_manifest.json) and
   H3-R files = results/h3r_manifest.json
2  H3-R uses the 24 frozen families, both name assignments, all three arms, the
   asked probes at depths 1-3; every prompt is byte-identical to a frozen prompt
3  no H3-R conversation id or replicate id coincides with a feasibility one
4  mock end-to-end (mock provider, oracle policy) through scripts/h3r_run.py's
   route -> frozen h3_analysis: H3a, H3b, H3c CONTRADICTED with U = 0, T = 1, G = 0
5  the H3-R analysis refuses feasibility sessions
6  dry run of both slots: planned invocations = manifest budget, cap = 1.10 x
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from epistemic_hysteresis.rich import h3_analysis as A     # noqa: E402
from epistemic_hysteresis.rich import h3_design as D       # noqa: E402
from epistemic_hysteresis.rich import h3r_design as RD     # noqa: E402

LINES, OK = [], [True]


def check(name, cond, detail=""):
    LINES.append(f"{'PASS' if cond else 'FAIL'} {name}" + (f"  [{detail}]" if detail else ""))
    OK[0] &= bool(cond)
    print(LINES[-1], flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/h3r_preexecution_verification.txt")
    a = ap.parse_args()
    import h3_run
    import h3r_run
    man = json.loads((ROOT / "results/h3r_manifest.json").read_text(encoding="utf-8"))
    # 1
    check("frozen full H3 design unchanged (results/h3_manifest.json hashes)", not h3_run.frozen_ok(),
          str(h3_run.frozen_ok()))
    check("H3-R configs and code = results/h3r_manifest.json", not h3r_run.h3r_ok(), str(h3r_run.h3r_ok()))
    # 2
    fams = D.load_families()
    cfgs = {s: json.loads((ROOT / p).read_text(encoding="utf-8")) for s, p in h3r_run.CONFIG.items()}
    convs = cfgs["claude"]["conversations"]
    check("both slots run the identical schedule", convs == cfgs["gpt_astra"]["conversations"])
    check("all 24 frozen families", {c["item"].split("__")[0] for c in convs} == {f["family_id"] for f in fams},
          f"{len(fams)} families")
    arms = {(c["arm"], c["item"].split("__")[1]) for c in convs}
    check("arms S0 {o0,oc,on}, S0rep {o0,oc}, PAER {o0,oc,on}",
          arms == {(x, m) for x, _, ms, _ in D.ARMS for m in ms})
    check("both name assignments in every family x arm x member",
          all({c["source"] for c in convs if c["item"] == f"{f['family_id']}__{m}" and c["arm"] == x} == {"A", "B"}
              for f in fams for x, _, ms, _ in D.ARMS for m in ms))
    check("asked probes at depths 1-3", {len(k) for c in convs for k in c["probes"]} == {1, 2, 3})
    pe = man["prompt_equality_with_frozen"]
    check("every H3-R prompt byte-identical to a frozen H3 prompt (sha256)",
          pe["not_in_frozen_manifest"] == 0 and pe["hash_differs_from_frozen"] == 0, json.dumps(pe))
    # 3
    feas = json.loads((ROOT / "configs/h3f_claude.json").read_text(encoding="utf-8"))["conversations"]
    cid = lambda c: (c["item"], c["layout"], c["source"], c["para"], c["replicate"], c["arm"])
    check("no H3-R conversation coincides with a feasibility conversation",
          not ({cid(c) for c in convs} & {cid(c) for c in feas}))
    check("H3-R replicate ids disjoint from feasibility ids",
          all(RD.is_h3r_replicate(c["replicate"]) for c in convs)
          and not any(RD.is_h3r_replicate(c["replicate"]) for c in feas),
          json.dumps(man["replicate_ids"]))
    # 4 mock end-to-end
    h3_run.bind_h3()
    from epistemic_hysteresis.rich import runner
    with tempfile.TemporaryDirectory() as td:
        cfg = dict(cfgs["claude"])
        cfg.update({"name": "h3r-mock", "model": {"provider": "mock", "model": "mock"}, "expected_model": None,
                    "expected_cli_version": None, "authorization_id": None, "authorized_max_attempts": None,
                    "cost_limit_usd": 0.0})
        (Path(td) / "cfg.json").write_text(json.dumps(cfg), encoding="utf-8")
        c = runner.load(str(Path(td) / "cfg.json"))
        res = runner.run(c, str(Path(td) / "mock"))
        ses = [json.loads(l) for l in Path(res["sessions.jsonl"]).read_text(encoding="utf-8").splitlines() if l]
    views = [f["analysis"] for f in fams]
    out = A.analyze_model(A.tidy(ses, views, "mock"), views)["primary"]
    check("mock oracle run -> H3a CONTRADICTED, U = 0", out["H3a"]["mean"] == 0
          and out["H3a"]["decision"].startswith("CONTRADICTED"), out["H3a"]["decision"])
    check("mock oracle run -> H3b CONTRADICTED, T = 1", out["H3b"]["T_mean"] == 1.0
          and out["H3b"]["decision"].startswith("CONTRADICTED"), out["H3b"]["decision"])
    check("mock oracle run -> H3c CONTRADICTED (no deficit), G = 0", out["H3c"]["mean"] == 0
          and out["H3c"]["decision"].startswith("CONTRADICTED (no deficit"), out["H3c"]["decision"])
    check("mock run covers the whole H3-R schedule", len(ses) == len(convs), f"{len(ses)} conversations")
    # 5 analysis guard
    import h3r_analyze
    fs = sorted(glob.glob(str(ROOT / "results/h3f_*_s1_sessions.jsonl")))
    refused = False
    if fs:
        try:
            h3r_analyze.load(str(Path(fs[0]).relative_to(ROOT)).replace("\\", "/"))
        except SystemExit:
            refused = True
    check("H3-R analysis refuses feasibility sessions", refused, Path(fs[0]).name if fs else "no feasibility file")
    # 6 dry runs
    for slot, path in h3r_run.CONFIG.items():
        pl = runner.plan(runner.load(str(ROOT / path)))
        check(f"dry run {slot}: planned invocations = manifest budget, cap = 1.10 x",
              pl["planned_invocations"] == man["budget_per_model"]["invocations"]
              and pl["hard_cap_attempts"] == man["hard_cap_attempts_per_model"],
              f"{pl['planned_invocations']} calls, cap {pl['hard_cap_attempts']}, auth {cfgs[slot]['authorization_id']}")
    (ROOT / a.out).write_text("\n".join(LINES) + f"\n\nOVERALL: {'PASS' if OK[0] else 'FAIL'}\n", encoding="utf-8")
    print("OVERALL", "PASS" if OK[0] else "FAIL")
    return 0 if OK[0] else 1


if __name__ == "__main__":
    sys.exit(main())
