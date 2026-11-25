"""Pre-execution verification of H8-R (reduced exploratory Claude evaluation). No model call.

    python scripts/h8r_verify.py   -> results/h8r_preexecution_verification.txt
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8r_analysis as A  # noqa: E402
from epistemic_hysteresis.rich import h8r_design as D  # noqa: E402
from epistemic_hysteresis.rich import runner  # noqa: E402
from epistemic_hysteresis.rich.h8_design import asked_agent  # noqa: E402

LINES, OK = [], [True]


def check(name, cond, info=""):
    OK[0] &= bool(cond)
    s = ("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info != "" else "")
    print(s)
    LINES.append(s)


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main() -> int:
    man = json.loads((ROOT / "results/h8r_manifest.json").read_text(encoding="utf-8"))
    h8 = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "configs/h8r_claude.json").read_text(encoding="utf-8"))
    frozen = D.load_frozen()

    bad = [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha(p) != h]
    check("every frozen H8-R config/code file = manifest sha256", not bad, f"changed: {bad}")
    check("H8 confirmatory manifest unchanged since the H8-R freeze", sha("results/h8_manifest.json") == man["h8_manifest_sha256"])
    h8bad = [p for p, h in {**h8["config_sha256"], **h8["code_sha256"]}.items() if sha(p) != h]
    check("every frozen H8 file still = H8 manifest (H8 design untouched)", not h8bad, f"changed: {h8bad}")
    check("PAER v1.0 and v1.1 sources = H8 manifest", sha("src/epistemic_hysteresis/rich/paer.py") == h8["code_sha256"]["src/epistemic_hysteresis/rich/paer.py"]
          and sha("src/epistemic_hysteresis/rich/paer_v11.py") == h8["code_sha256"]["src/epistemic_hysteresis/rich/paer_v11.py"])

    fc = frozen["conversations"]
    sub = cfg["conversations"]
    pos = {json.dumps(c, sort_keys=True): i for i, c in enumerate(fc)}
    idx = [pos.get(json.dumps(c, sort_keys=True)) for c in sub]
    check("every H8-R conversation is byte-identical to a frozen H8 conversation", None not in idx)
    check("frozen randomized order preserved (strictly increasing positions)", all(a < b for a, b in zip(idx, idx[1:])))
    check("H8-R subset == selection rule applied to the frozen schedule", sub == D.select(fc))
    same = {k: v for k, v in frozen.items() if k not in ("conversations", "name", "authorization_id",
                                                         "authorized_max_attempts", "max_calls", "cost_limit_usd")}
    check("model, system text, CLI and model pins identical to the frozen Claude config",
          all(cfg[k] == v for k, v in same.items()), str(sorted(same)))
    b = D.budget(sub)
    check("exact budget: 1,200 invocations (840 main + 360 foil); cap 1,320", b["invocations"] == 1200
          and b["main_probe_calls"] == 840 and b["foil_probe_calls"] == 360 and cfg["authorized_max_attempts"] == 1320,
          json.dumps(b["by_arm"]))
    check("only depths 3 and 5; the asked agent is the recipient in every conversation",
          {D.depth_of(c) for c in sub} == {3, 5} and all(asked_agent(D.depth_of(c), c["source"]) != c["source"] for c in sub))
    cnt = Counter((c["item"].split("_")[1], c["source"]) for c in sub)
    check("balanced: 3 report variants x 2 role assignments", len(set(cnt.values())) == 1 and len(cnt) == 6, dict(cnt))
    fams = Counter(c["item"].split("__")[0] for c in sub)
    check("all 15 frozen families, equal calls per family", len(fams) == 15 and len(set(fams.values())) == 1, len(fams))

    K = lambda cid: re.sub(r"__r\d+__", "__", cid)
    fp = {(K(x["conversation"]), x["probe"]): x for x in h8["prompts"]}
    pf = runner.preflight(runner.load("configs/h8r_claude.json"))
    miss = mism = uncert_main = leaks = 0
    targets = Counter()
    n = 0
    for c, cv in zip(sub, pf["conversations"]):
        d = D.depth_of(c)
        for x in cv["probes"]:
            n += 1
            leaks += len(x["isolation_leaks"])
            fr = fp.get((K(cv["conversation"]), x["probe"]))
            if fr is None:
                miss += 1
                continue
            mism += fr["sha256"] != x["prompt_sha256"] or fr["target"] != x["target"]
            if len(x["probe"]) == d and not (x["certificate"].startswith("CERTIFIED") and x["certificate_verified"]):
                uncert_main += 1
            targets[(f"d{d}", c["item"][-1], "main" if len(x["probe"]) == d else "foil", x["target"] == "UNKNOWN")] += 1
    check("preflight re-render: every H8-R probe is in the frozen H8 manifest", n == 1200 and miss == 0,
          f"{n} probes, {miss} missing")
    check("every re-rendered prompt sha256 and oracle target == frozen H8 manifest", mism == 0, f"{mism} differ")
    check("information isolation: 0 leaks in the re-rendered H8-R prompts; preflight all_ok", leaks == 0 and pf["all_ok"], leaks)
    check("every main probe (840) has a verified depth certificate", uncert_main == 0, dict(man["certificates"]))
    check("targets: p -> value, m -> UNKNOWN, foils -> value",
          all((k[1] == "m" and k[2] == "main") == k[3] for k in targets), {str(k): v for k, v in sorted(targets.items())})

    gpt = [json.loads(l) for l in (ROOT / "results/h8_gpt_astra_s1_sessions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    gsub = A.restrict(gpt)
    check("GPT-6 Astra has answered exactly the same 840 conversations (comparison on identical prompts)",
          sorted(s["conversation"] for s in gsub) == sorted(runner.Conversation(**c).conv_id for c in sub), len(gsub))
    g = A.analyze([], gpt)["per_model"]["gpt_astra"]["primary"]
    check("H8-R analysis runs end to end on the GPT subset (no Claude data)", len(g) == 4,
          {k: v["decision"] for k, v in g.items()})

    pw = json.loads((ROOT / "results/h8r_power.json").read_text(encoding="utf-8"))
    fpmax = max(pw["results"][k][t]["pos"] + pw["results"][k][t]["neg"] for k in pw["results"] if k.endswith("|null")
                for t in ("paer", "depth", "vs_E_pooled", "vs_A1_pooled"))
    check("simulated false-positive rate <= 0.05 under the null (all designs, both instability levels)", fpmax <= 0.05, fpmax)

    led = runner.ledger_used(cfg.get("ledger_path", runner.LEDGER), D.AUTH_ID, cfg["model"]["max_retries"])
    check("ledger h8r-claude: 0 attempts charged (nothing run)", led == 0, led)
    out = subprocess.run([sys.executable, "scripts/h8r_run.py", "--prefix", "results/h8r_claude_s1"], cwd=ROOT,
                         capture_output=True, text=True)
    check("dry run: frozen H8-R verified, 840 conversations, resume at 0, no call",
          "DRY-RUN" in out.stdout and "resume at index 0" in out.stdout and "840 conversations" in out.stdout,
          out.stdout.strip().splitlines()[-1] if out.stdout.strip() else out.stderr[-200:])
    LINES.append(f"{sum(l.startswith('PASS') for l in LINES)} PASS, {sum(l.startswith('FAIL') for l in LINES)} FAIL")
    print(LINES[-1])
    (ROOT / "results/h8r_preexecution_verification.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    return 0 if OK[0] else 1


if __name__ == "__main__":
    sys.exit(main())
