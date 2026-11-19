"""Offline verification of the H6 Part II (Stage II-B) preparation. NO MODEL CALL.

    python scripts/h6_part2_verify.py [--out results/h6_part2_preexecution_verification.txt]

Checks
  1 frozen artifacts: config hashes (manifest), PAER v1.0 source, frozen Part II
    code unchanged since the freeze (live.py only the logged QuotaExhausted
    stop), Part I results unchanged since their commit
  2 schedule: 288 sessions = full factorial (12 families x 4 ordered pairs x 3
    cells x 2 source roles), each once, frozen seeded order, live families
    disjoint from the pilot families, budget as computed
  3 every session simulated with an independent rule follower (rich/live.rule_bot):
    - genuine exchange: every message an agent receives was produced earlier in
      the session by its partner's own move (matching act and value)
    - private histories / isolation: every action and probe prompt contains only
      the acting agent's own observations; the partner's private observations
      (its reading, its verification, what it did not receive) never appear
    - correction handling: the source sends a correction in every session; the
      recipient's reply to it is lost in Me only; required acts per cell
    - delivery uncertainty: lost messages per cell
    - comparable conditions: the recipient's S0 / PAER depth-3 probe prompts in
      Mp and Mm are byte-identical to the frozen Part I prompts (manifest), and
      oracle targets are TRUE (Mp), UNKNOWN (Mm, Me)
  4 a deviation stops the session (no probe); mock end-to-end run through
    run_live -> frozen analyze_live and the addendum analyses
  5 real pilot data: logged action / probe prompt hashes re-render exactly from
    the agent's own prefix; compliant sessions satisfy genuine exchange; model
    strings as pinned
  6 CLI versions installed = pinned (version query only, no model call)
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from epistemic_hysteresis.rich import h6_design as D                # noqa: E402
from epistemic_hysteresis.rich import h6_part2_addendum as ADD      # noqa: E402
from epistemic_hysteresis.rich import h6_prepare as P               # noqa: E402
from epistemic_hysteresis.rich import live as L                     # noqa: E402
from epistemic_hysteresis.rich.h6_analysis import analyze_live, load_jsonl   # noqa: E402
from epistemic_hysteresis.rich.h6_methods import render_method      # noqa: E402
from epistemic_hysteresis.rich.protocol import TRUTH                # noqa: E402

LINES: list = []
OK = [True]


def check(name, cond, extra=""):
    OK[0] &= bool(cond)
    LINES.append(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if extra else ""))


def info(msg):
    LINES.append("INFO " + msg)


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# --------------------------------------------------------------------------- 1
def frozen():
    man = json.loads((ROOT / "results/h6_manifest.json").read_text(encoding="utf-8"))
    for p, h in man["config_sha256"].items():
        check(f"sha256 {p} == frozen manifest", sha((ROOT / p).read_bytes()) == h)
    paer = (ROOT / "src/epistemic_hysteresis/rich/paer.py").read_bytes().replace(b"\r\n", b"\n")
    check("PAER v1.0 source sha256 == frozen (70cf82d)", sha(paer) == man["paer_source_sha256"])
    for f in ("h6_analysis.py", "h6_design.py", "h6_methods.py", "h6_power.py", "paer.py"):
        d = git("diff", "c886abc", "HEAD", "--", f"src/epistemic_hysteresis/rich/{f}")
        check(f"rich/{f} unchanged since the H6 freeze (c886abc)", d.strip() == "")
    lv = "src/epistemic_hysteresis/rich/live.py"
    check("rich/live.py: the only change since the freeze is the logged QuotaExhausted stop of e0d1051",
          git("diff", "c886abc", "HEAD", "--", lv) == git("diff", "c886abc", "e0d1051", "--", lv)
          and "QuotaExhausted" in git("diff", "c886abc", "e0d1051", "--", lv))
    for f in ("src/epistemic_hysteresis/rich/live.py",):
        check(f"{f} has no uncommitted change", git("diff", "HEAD", "--", f).strip() == "")
    for f in ("results/h6_part1_analysis.json", "results/h6_part1_compare.json", "docs/h6_part1_results.md"):
        check(f"Part I result {f} unchanged since eab6512", git("diff", "eab6512", "--", f).strip() == "")
    return man


# --------------------------------------------------------------------------- 2
def schedule(fams, by):
    sch = json.loads((ROOT / "configs/h6_live_schedule_k2.json").read_text(encoding="utf-8"))
    design = json.loads((ROOT / "configs/h6_live_design.json").read_text(encoding="utf-8"))
    S = sch["sessions"]
    check("288 sessions", len(S) == 288, str(len(S)))
    check("session ids unique", len({s["session"] for s in S}) == len(S))
    fact = Counter((s["family"], s["model_A"], s["model_B"], s["cell"], s["source"]) for s in S)
    check("full factorial 12 x 4 ordered pairs x 3 cells x 2 roles, each once",
          len(fact) == 288 and set(fact.values()) == {1})
    check("order == h6_design.schedule_live(live families, [claude, gpt_astra], seed 20261112)",
          S == D.schedule_live(fams, design["families"], ["claude", "gpt_astra"]))
    check("live families == frozen 12; disjoint from the 4 pilot families",
          sorted({s["family"] for s in S}) == sorted(design["families"])
          and not set(design["families"]) & set(design["pilot_families"]))
    check("live design sha256 recorded == current", sch["live_design_sha256"] ==
          sha((ROOT / "configs/h6_live_design.json").read_bytes()))
    ana = json.loads((ROOT / "results/h6_part1_analysis.json").read_text(encoding="utf-8"))["part1"]
    check("both models pass the Part I gate (invalid rate <= 10%)",
          all(ana["across_models"]["models"][m]["invalid_rate"] <= 0.10 for m in sch["models"]),
          str({m: round(ana["across_models"]["models"][m]["invalid_rate"], 4) for m in sch["models"]}))
    n = sum(sum(L.planned_calls(by, s).values()) for s in S)
    check("planned invocations (max) == schedule budget; cap = 1.10 x", n == sch["planned_invocations_max"]
          and sch["authorized_max_attempts"] == int(n * P.CAP_FACTOR), f"{n}, cap {sch['authorized_max_attempts']}")
    check("pinned models", sch["expected_models"] == {"claude": "claude-sonnet-5-5", "gpt_astra": "gpt-6-astra"})
    check("probes use the Part I slot configs (system text = frozen Part I SYSTEM)",
          all(sch["slot_models"][m]["extra"]["append_system_prompt"] == P.SYSTEM for m in sch["models"]))
    return sch


# --------------------------------------------------------------------------- 3
def simulate(sch, by, man):
    frozen_p = {}
    for x in man["prompts"]:
        parts = x["conversation"].split("__")
        fam, kind, cell, src, meth = parts[0], parts[1], parts[2], parts[4], parts[-1][1:]
        frozen_p[(fam, f"{kind}:{cell}", src[3:], meth, x["probe"])] = (x["sha256"], x["target"])
    act = L.mock_actor()
    stats = Counter()
    lost = defaultdict(Counter)
    req_by_cell = defaultdict(Counter)
    leaks = genuine_bad = probe_bad = target_bad = 0
    for spec in sch["sessions"]:
        item = L.session_item(by, spec)
        sys_, i = L.build_system(item)
        locs = {a: sys_.runs[i].local(a) for a in ("A", "B")}
        produced = defaultdict(set)      # agent -> emitted keys produced by its own MOVES so far
        for agent, idx in L.causal_order(item, locs):
            o = locs[agent][idx]
            other = "B" if agent == "A" else "A"
            if o.kind == "recv":
                stats["received"] += 1
                if (L._needs(o)) not in produced[other]:
                    genuine_bad += 1
            if o.kind in L.TRIGGERS:
                pre = locs[agent][:idx + 1]
                prompt = L.action_prompt(item, pre, agent)
                # isolation: the partner's private observations never appear
                own = {x.text for x in pre}
                for x in locs[other]:
                    if x.kind in ("read", "verify") and x.text not in own and x.text in prompt:
                        leaks += 1
                req = L.required_action(locs[agent][idx + 1] if idx + 1 < len(locs[agent]) else None)
                got = L.parse_action(act(spec["model_A"], agent, prompt, spec["session"], pre, item).output,
                                     L.DOMAINS[item.para])
                stats["decisions"] += 1
                stats["mock_compliant"] += got == req
                req_by_cell[spec["cell"]][req[0]] += 1
                if req != L.NOTHING:
                    key = L._emitted_key(locs[agent], idx + 1)
                    if key:
                        produced[agent].add(key)
        # lost messages: own sent/reply acts with no matching receipt at the partner
        for a in ("A", "B"):
            other = "B" if a == "A" else "A"
            need = Counter(L._needs(x) for x in locs[other] if x.kind == "recv")
            for k in range(len(locs[a])):
                key = L._emitted_key(locs[a], k)
                if key:
                    if need[key] > 0:
                        need[key] -= 1
                    else:
                        lost[spec["cell"]][f"{'source' if a == item.source else 'recipient'}:{key[0]}"] += 1
        # probes: recipient depth-3 and source depth-2, S0 / PAER
        for agent, pkey in ((item.recipient, spec["probe"]), (item.source, L.COUNTERPART[spec["probe"]])):
            p = L._P[pkey]
            for m in L.LIVE_METHODS:
                text = render_method(m, item, locs[agent], p)
                own = {x.text for x in locs[agent]}
                other = "B" if agent == "A" else "A"
                leaks += sum(1 for x in locs[other] if x.kind in ("read", "verify") and x.text not in own
                             and x.text in text)
                tgt = str(sys_.value(i, p.ops))
                if agent == item.recipient:
                    want = str(TRUTH[item.para]) if spec["cell"] == "value:Mp" else "UNKNOWN"
                    target_bad += tgt != want
                    if spec["cell"] in ("value:Mp", "value:Mm"):
                        fr = frozen_p.get((spec["family"], spec["cell"], spec["source"], m, pkey))
                        stats["probe_vs_part1"] += 1
                        if fr is None or fr[0] != sha(text.encode("utf-8")):
                            probe_bad += 1
    check("rule follower complies at every decision point (designed runs are executable)",
          stats["mock_compliant"] == stats["decisions"], f"{stats['decisions']} decisions")
    check("genuine exchange: every received message was produced earlier by the partner's own move",
          genuine_bad == 0, f"{stats['received']} receipts, {genuine_bad} without a producing move")
    check("isolation: no partner-private observation in any action or probe prompt", leaks == 0, f"{leaks} leaks")
    check("recipient oracle targets: Mp TRUE, Mm UNKNOWN, Me UNKNOWN", target_bad == 0, f"{target_bad} differ")
    check("comparable conditions: recipient S0/PAER probe prompts in Mp/Mm == frozen Part I bytes",
          probe_bad == 0, f"{stats['probe_vs_part1']} prompts, {probe_bad} differ")
    corr = {c: v.get("CORRECTION", 0) + v.get("RETRACTION", 0) for c, v in req_by_cell.items()}
    check("correction handling: the source sends exactly one correction in every session",
          all(corr[c] == 96 for c in corr), str(corr))
    info("required acts per cell: " + json.dumps({c: dict(v) for c, v in sorted(req_by_cell.items())}))
    info("lost messages per cell (delivery uncertainty): " + json.dumps({c: dict(v) for c, v in sorted(lost.items())}))
    me_lost = lost["value:Me"].get("recipient:ack", 0)
    check("Me: the recipient's reply to the correction is lost in every Me session (twin of Mm)", me_lost >= 96,
          str(me_lost))


# --------------------------------------------------------------------------- 4
def mock_end_to_end(sch, fams):
    by = {f["family_id"]: f for f in fams}
    sub = sch["sessions"]
    pol = {"claude": lambda p: "UNKNOWN", "gpt_astra": lambda p: "UNKNOWN", "sloppy_x": lambda p: "UNKNOWN"}
    with tempfile.TemporaryDirectory() as td:
        res = L.run_live(sub, fams, f"{td}/m", L.mock_actor(), L.mock_prober(pol))
        rows = load_jsonl([res["sessions.jsonl"]])
        check("mock run: 288 sessions, all compliant, 4 probes each",
              len(rows) == 288 and all(r["compliant"] and len(r["probes"]) == 4 for r in rows))
        raw = load_jsonl([res["raw.jsonl"]])
        check("mock run: invocations == planned maximum", len(raw) == sch["planned_invocations_max"], str(len(raw)))
        fr = analyze_live(rows)
        check("frozen analyze_live runs; always-UNKNOWN recipients give BA 0.5 and delta 0",
              abs(fr["H6p_pair_type_effect_S0"]["mean"]) < 1e-12 and
              all(abs(v - 0.5) < 1e-12 for v in fr["H6p_pair_type_effect_S0"]["mean_balanced_accuracy"].values()))
        ad = ADD.analyze(rows)
        check("addendum analyses run on the mock data", "A_directional_partner_effects" in ad["S0"])
    # deviation stops the session
    spec = dict(sch["sessions"][0], model_A="sloppy_x", model_B="sloppy_x")
    row = L.run_session(spec, by, L.mock_actor(skip=("CLAIM",)), L.mock_prober(pol))
    check("a deviation ends the session as NONCOMPLIANT with no probe",
          not row["compliant"] and row["deviation"] and row["probes"] == [])


# --------------------------------------------------------------------------- 5
PILOT_FILES = {"claude": "results/h6_live_pilot_claude", "gpt_astra": "results/h6_live_pilot_gpt_astra",
               "claude<->gpt_astra": "results/h6_live_pilot_claude_gpt_astra"}


def pilot(by, files=None, tag="pilot (real)"):
    files = files or PILOT_FILES
    pins = {"claude": "claude-sonnet-5-5", "gpt_astra": "gpt-6-astra"}
    n_steps = bad_act = bad_probe = genuine_bad = n_ses = bad_model = 0
    for name, pre in files.items():
        ses = load_jsonl([str(ROOT / f"{pre}_sessions.jsonl")])
        raw = load_jsonl([str(ROOT / f"{pre}_raw.jsonl")])
        for r in raw:
            mv = r.get("model_version") or r.get("model")
            bad_model += r.get("error") is None and mv != pins.get(r["model_key"], mv)
        for s in ses:
            n_ses += 1
            item = L.session_item(by, s)
            sys_, i = L.build_system(item)
            locs = {a: sys_.runs[i].local(a) for a in ("A", "B")}
            produced = defaultdict(set)
            order = [x for x in L.causal_order(item, locs) if locs[x[0]][x[1]].kind in L.TRIGGERS]
            for st, (agent, idx) in zip(s["steps"], order):
                n_steps += 1
                pre = locs[st["agent"]][:st["trigger_index"] + 1]
                bad_act += (st["agent"], st["trigger_index"]) != (agent, idx) or \
                    sha(L.action_prompt(item, pre, st["agent"]).encode("utf-8")) != st["prompt_sha256"]
            if s["compliant"]:
                for agent, idx in L.causal_order(item, locs):
                    o = locs[agent][idx]
                    other = "B" if agent == "A" else "A"
                    if o.kind == "recv" and L._needs(o) not in produced[other]:
                        genuine_bad += 1
                    if o.kind in L.TRIGGERS:
                        st = next(x for x in s["steps"] if x["agent"] == agent and x["trigger_index"] == idx)
                        if st["produced"] != ["NOTHING", None]:
                            key = L._emitted_key(locs[agent], idx + 1)
                            if key:
                                produced[agent].add(key)
                for p in s["probes"]:
                    text = render_method(p["method"], item, locs[p["agent"]], L._P[p["probe"]])
                    bad_probe += sha(text.encode("utf-8")) != p["prompt_sha256"]
    check(f"{tag}: every logged action prompt re-renders from the agent's own prefix", bad_act == 0,
          f"{n_steps} steps in {n_ses} sessions, {bad_act} differ")
    check(f"{tag}: every logged probe prompt re-renders from the agent's own transcript", bad_probe == 0,
          f"{bad_probe} differ")
    check(f"{tag}: in compliant sessions every receipt follows the partner's produced move",
          genuine_bad == 0, f"{genuine_bad} violations")
    check(f"{tag}: every answered call from the pinned model", bad_model == 0, f"{bad_model} differ")


# --------------------------------------------------------------------------- 6
def cli(sch):
    from epistemic_hysteresis.agents.codex_headless import codex_cli_version
    from epistemic_hysteresis.eval.manifest import _claude_cli_version
    got = {"claude": _claude_cli_version(), "gpt_astra": codex_cli_version()}
    for m, want in sch["expected_cli_versions"].items():
        check(f"installed CLI for {m} == pinned {want} (version query only)", bool(got[m]) and want in got[m],
              str(got[m]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/h6_part2_preexecution_verification.txt")
    ap.add_argument("--no-cli", action="store_true")
    a = ap.parse_args(argv)
    fams = json.loads((ROOT / P.FAMILIES).read_text(encoding="utf-8"))["families"]
    by = {f["family_id"]: f for f in fams}
    man = frozen()
    sch = schedule(fams, by)
    simulate(sch, by, man)
    mock_end_to_end(sch, fams)
    pilot(by)
    if not a.no_cli:
        cli(sch)
    n_pass = sum(l.startswith("PASS") for l in LINES)
    n_fail = sum(l.startswith("FAIL") for l in LINES)
    LINES.append(f"{n_pass} PASS, {n_fail} FAIL" + ("  ALL PASS" if OK[0] else "  SOME CHECKS FAILED"))
    txt = "\n".join(LINES) + "\n"
    print(txt, end="")
    (ROOT / a.out).write_text(txt, encoding="utf-8")
    return 0 if OK[0] else 1


if __name__ == "__main__":
    sys.exit(main())
