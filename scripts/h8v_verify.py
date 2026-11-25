"""H8-V pre-execution verification. No model call.

    python scripts/h8v_verify.py   -> results/h8v_preexecution_verification.txt
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from epistemic_hysteresis.rich import h8f_oracle as O  # noqa: E402
from epistemic_hysteresis.rich import h8v_analysis as A  # noqa: E402
from epistemic_hysteresis.rich import h8v_design as V  # noqa: E402
from epistemic_hysteresis.rich import h8v_runner, paer_v2, runner  # noqa: E402
from epistemic_hysteresis.rich.h8_design import load_families  # noqa: E402
from epistemic_hysteresis.rich.h8v_strategies import strategy_sessions  # noqa: E402

LINES, OK = [], [True]


def check(name, cond, info=""):
    OK[0] &= bool(cond)
    s = ("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info != "" else "")
    print(s, flush=True)
    LINES.append(s)


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main() -> int:
    man = json.loads((ROOT / "results/h8v_manifest.json").read_text(encoding="utf-8"))
    h8 = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
    h8r = json.loads((ROOT / "results/h8r_manifest.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "configs/h8v_claude.json").read_text(encoding="utf-8"))
    ff = json.loads((ROOT / "configs/h8v_families.json").read_text(encoding="utf-8"))
    fams = ff["families"]

    # 1 frozen files
    bad = [p for p, h in {**man["config_sha256"], **man["code_sha256"]}.items() if sha(p) != h]
    check("every frozen H8-V config/code file = manifest sha256", not bad, bad)
    check("H8 and H8-R manifests unchanged since the H8-V freeze",
          sha("results/h8_manifest.json") == man["h8_manifest_sha256"]
          and sha("results/h8r_manifest.json") == man["h8r_manifest_sha256"])
    prev = [p for m in (h8, h8r) for p, h in {**m["config_sha256"], **m["code_sha256"]}.items() if sha(p) != h]
    check("every frozen H8 and H8-R file unchanged (incl. PAER v1.0 paer.py and v1.1 paer_v11.py, runner, protocol)",
          not prev, prev)

    # 2 unseen families and vocabulary
    used = {f["structure"] for f in load_families()}
    kinds = Counter(f["kind"] for f in fams)
    check("36 contrast + 12 control families from 9 + 6 structures never used in H8 / H8-R",
          kinds == {"contrast": 36, "control": 12} and not {f["structure"] for f in fams} & used
          and len({f["structure"] for f in fams if f["kind"] == "contrast"}) == 9
          and len({f["structure"] for f in fams if f["kind"] == "control"}) == 6, dict(kinds))
    words = {w for _, d, _, _ in V.NEW_VOCAB.values() for w in d} | {v for v, _, _, _ in V.NEW_VOCAB.values()}
    hits = []
    for p in list((ROOT / "configs").glob("*.json")) + list((ROOT / "results").glob("*.json")):
        if "h8v" in p.name:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        hits += [f"{p.name}:{w}" for w in words - {"bay", "gate", "tier", "zone"} if w in txt]
    check("new vocabularies t11-t14: no value word occurs in any earlier config or result file", not hits, hits[:5])

    # 3 eligibility re-verified on the ASSIGNED surface (frozen oracle + independent oracle)
    V.register_surfaces()
    mism = []
    for f in fams:
        chk = V.checks(f, f["paraphrase"], {s: {int(k): v for k, v in f["pad"][s].items()} for s in "AB"})
        if V.classify(chk) != f["kind"]:
            mism.append(f["family_id"])
    check("every family re-screened on its assigned surface: contrast = certified, depth-exact, tie, a/b-equivalent, "
          "inert padding, independent oracle p->value m->UNKNOWN foils->value; control = value at every level "
          "(frozen and independent oracle)", not mism, mism)

    # 4 preflight with the hook: prompts, certificates, isolation
    h8v_runner.install(str(ROOT / "configs/h8v_families.json"))
    pf = runner.preflight(runner.load(str(ROOT / "configs/h8v_claude.json")))
    got = {(c["conversation"], p["probe"]): p for c in pf["conversations"] for p in c["probes"]}
    fm = {(x["conversation"], x["probe"]): x for x in man["prompts"]}
    diff = sum(got[k]["prompt_sha256"] != fm[k]["sha256"] or got[k]["target"] != fm[k]["target"] for k in fm)
    leaks = sum(len(p["isolation_leaks"]) for p in got.values())
    uncert = sum(1 for (cv, pk), p in got.items() if not p["certificate_verified"])
    check("preflight re-render: 1,428 prompts, sha256 and target == manifest", len(got) == 1428 == len(fm) and diff == 0,
          f"{len(got)} prompts, {diff} differ")
    check("information isolation: 0 leaks; every certificate verified; semantics and accessibility ok",
          leaks == 0 and uncert == 0 and pf["all_ok"], f"leaks {leaks}, unverified {uncert}")

    # 5 independent oracle on every scheduled probe
    fam_by = {f["family_id"]: f for f in fams}
    from epistemic_hysteresis.rich.protocol import DOMAINS, TRUTH, WRONG
    bad_t = 0
    models = {}
    for c in cfg["conversations"]:
        fid, d, cell = c["item"].split("__")
        f, d = fam_by[fid], int(d[1:])
        key = (f["reports"], d)
        if key not in models:
            models[key] = O.Model(O.Spec(reports=f["reports"], chain=O.DEPTH_CHAIN[d]))
        M = models[key]
        j = O.actual_world(M, f["background"], d, cell)
        conv = runner.Conversation(**c).conv_id
        for p in c["probes"]:
            mine = O.to_surface(M.value(j, O.role_chain(p, c["source"])), TRUTH[c["para"]], WRONG[c["para"]],
                                DOMAINS[c["para"]])
            bad_t += mine != fm[(conv, p)]["target"]
    check("independent oracle == frozen target for every one of the 1,428 scheduled probes", bad_t == 0, bad_t)
    tg = Counter((c["item"].split("__")[0][:7], c["item"].split("__")[2],
                  "main" if len(p) == int(c["item"].split("__")[1][1:]) else "foil",
                  fm[(runner.Conversation(**c).conv_id, p)]["target"] == "UNKNOWN")
                 for c in cfg["conversations"] for p in c["probes"])
    ok_t = all((k[0] == "H8V_ctr" and k[1] == "m" and k[2] == "main") == k[3] for k in tg)
    check("targets: contrast m main -> UNKNOWN; contrast p, every foil and every control probe -> the value", ok_t,
          {str(k): v for k, v in sorted(tg.items())})

    # 6 the hook is additive: all 1,200 H8-R prompts unchanged with it installed
    K = lambda cid: re.sub(r"__r\d+__", "__", cid)
    fr = {(K(x["conversation"]), x["probe"]): x["sha256"] for x in h8r["prompts"]}
    pf2 = runner.preflight(runner.load(str(ROOT / "configs/h8r_claude.json")))
    d2 = n2 = 0
    for c in pf2["conversations"]:
        for p in c["probes"]:
            n2 += 1
            d2 += fr[(K(c["conversation"]), p["probe"])] != p["prompt_sha256"]
    check("hook is additive: all 1,200 H8-R prompts re-rendered with it installed == H8-R manifest sha256",
          n2 == 1200 and d2 == 0, f"{n2} prompts, {d2} differ")

    # 7 PAER v2 / REC / LVL leakage
    from epistemic_hysteresis.rich import paer_v11
    from epistemic_hysteresis.rich.h8_design import _P
    from epistemic_hysteresis.rich.protocol import build_system
    blocks = defaultdict(set)
    viol = []
    for c in cfg["conversations"]:
        if c["method"] not in paer_v2.METHODS:
            continue
        conv = runner.Conversation(**c)
        it = runner.resolve_item(c["item"], c["layout"], c["source"], c["para"])
        S, i = build_system(it)
        for pk in c["probes"]:
            p = _P[pk]
            local = S.runs[i].local(p.agent)
            if c["method"] == "LVL":
                blk = paer_v2.LVL_TEXT
            else:
                blk = paer_v2.rec_block(it, p)
            if any(v in blk for v in DOMAINS[c["para"]]):
                viol.append(f"{conv.conv_id}:{pk} value in block")
            blocks[(c["item"].split("__")[0], c["item"].split("__")[1], c["source"], pk, c["method"])].add(blk)
            if c["method"] == "PAER2":
                full = conv.render(it, local, p)
                if full.replace("\n" + blk, "", 1) != paer_v11.render_method("PAER11", it, local, p):
                    viol.append(f"{conv.conv_id}:{pk} v1.1 not preserved")
    cell_var = [k for k, v in blocks.items() if len(v) != 1]
    check("PAER2/REC/LVL blocks: no domain value, identical in p and m cells, PAER2 = PAER v1.1 + block (v1.1 "
          "byte-identical inside)", not viol and not cell_var, (viol + cell_var)[:3])

    # 8 budget and ledger
    b = V.budget(cfg["conversations"])
    check("exact budget: 912 conversations, 1,428 invocations (912 main + 516 foil); cap 1,571 = ceil(1.10 x 1,428); "
          "worst case without cap 2,856 (2 attempts per call)",
          b["invocations"] == 1428 and b["conversations"] == 912 and b["main_probe_calls"] == 912
          and cfg["authorized_max_attempts"] == 1571 == cfg["max_calls"], json.dumps(b["by_arm"]))
    led = runner.ledger_used(cfg.get("ledger_path", runner.LEDGER), cfg["authorization_id"], cfg["model"]["max_retries"])
    check("ledger h8v-claude: 0 attempts charged (nothing run)", led == 0, led)
    check("pins identical to H8-R (model, system text, CLI, expected model)",
          all(cfg[k] == json.loads((ROOT / "configs/h8r_claude.json").read_text(encoding="utf-8"))[k]
              for k in ("model", "probe_set", "expected_model", "expected_cli_version")))

    # 9 trivial strategies rejected, oracle granted
    heads = {n: A.analyze(strategy_sessions(n))["headline"]
             for n in ("oracle_v2_only", "always_value", "always_unknown", "missing_link_unknown", "depth_counting")}
    check("frozen analysis grants the repair claim only to the oracle strategy; always-value, always-UNKNOWN, "
          "missing-link-UNKNOWN and depth-counting shortcuts are rejected",
          heads["oracle_v2_only"].startswith("PAER v2 repairs")
          and all(v.startswith("no repair") for k, v in heads.items() if k != "oracle_v2_only"),
          {k: v[:18] for k, v in heads.items()})

    # 10 power
    pw = json.loads((ROOT / "results/h8v_power.json").read_text(encoding="utf-8"))["results"]
    fp = max(v[k]["pos"] + v[k]["neg"] for n, v in pw.items() if n.endswith("null: no arm repairs") for k in v)
    full = min(v[k]["pos"] for n, v in pw.items() if n.endswith("PAER2 full (+0.9)") for k in v)
    check("simulated false-positive rate <= 0.05 under the null; power >= 0.95 for a full repair",
          fp <= 0.05 and full >= 0.95, f"fp {fp}, power {full}")

    # 11 dry run
    out = subprocess.run([sys.executable, "scripts/h8v_run.py", "--prefix", "results/h8v_claude_s1"], cwd=ROOT,
                         capture_output=True, text=True)
    check("dry run: frozen H8-V verified, 912 conversations, resume at 0, no call",
          "DRY-RUN" in out.stdout and "resume at index 0" in out.stdout and "912 conversations" in out.stdout,
          out.stdout.strip().splitlines()[-1] if out.stdout.strip() else out.stderr[-300:])
    LINES.append(f"{sum(l.startswith('PASS') for l in LINES)} PASS, {sum(l.startswith('FAIL') for l in LINES)} FAIL")
    print(LINES[-1])
    (ROOT / "results/h8v_preexecution_verification.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    return 0 if OK[0] else 1


if __name__ == "__main__":
    sys.exit(main())
