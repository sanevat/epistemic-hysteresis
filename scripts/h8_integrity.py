"""Post-execution integrity check of an H8 slot run (no model calls).

    python scripts/h8_integrity.py --slot gpt_astra --segments s1 [--out results/h8_gpt_astra_integrity.txt]

Checks: every conversation of the frozen order logged exactly once and in order;
every executed prompt's sha256 equals the frozen manifest (hence the certified,
isolation-checked prompt); probes per conversation as scheduled; served/requested
model and CLI version as pinned; attempts within the authorized cap (ledger);
call counts per arm as budgeted; watchdog events summarized.
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

ap = argparse.ArgumentParser()
ap.add_argument("--slot", default="gpt_astra")
ap.add_argument("--segments", default="s1")
ap.add_argument("--out", default=None)
a = ap.parse_args()
lines = []


def say(s):
    print(s)
    lines.append(s)


ok = True


def check(name, cond, info=""):
    global ok
    ok &= bool(cond)
    say(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info else ""))


cfg = json.loads((ROOT / f"configs/h8_{a.slot}.json").read_text(encoding="utf-8"))
man = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
K = lambda cid: re.sub(r"__r\d+__", "__", cid)
frozen = {(K(x["conversation"]), x["probe"]): x for x in man["prompts"]}

raw, ses, wd = [], [], []
for s in a.segments.split(","):
    pre = ROOT / f"results/h8_{a.slot}_{s}"
    raw += [json.loads(l) for l in Path(f"{pre}_raw.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ses += [json.loads(l) for l in Path(f"{pre}_sessions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    w = Path(f"{pre}_watchdog.jsonl")
    if w.exists():
        wd += [json.loads(l) for l in w.read_text(encoding="utf-8").splitlines() if l.strip()]

from epistemic_hysteresis.rich import runner  # noqa: E402

convs = [runner.Conversation(**c) for c in cfg["conversations"]]
order = [c.conv_id for c in convs]
planned_calls = sum(len(c.probes) for c in convs)
sc = [s["conversation"] for s in ses]
check(f"{len(order):,} session records (frozen order)", len(ses) == len(order), str(len(ses)))
check("no duplicate conversation", len(set(sc)) == len(sc))
check("sessions order == frozen order", sc == order)
check(f"{planned_calls:,} raw call records (= planned)", len(raw) == planned_calls, str(len(raw)))
want = Counter((c.conv_id, p) for c in convs for p in c.probes)
got = Counter((r["conversation"], r["probe"]) for r in raw)
check("each scheduled (conversation, probe) called exactly once", got == want,
      f"missing {sum((want - got).values())}, extra {sum((got - want).values())}")
bad = 0
for r in raw:
    fr = frozen.get((K(r["conversation"]), r["probe"]))
    bad += (fr is None or fr["sha256"] != r["prompt_sha256"]
            or hashlib.sha256(r["prompt"].encode("utf-8")).hexdigest() != r["prompt_sha256"])
check("executed prompt sha256 == frozen manifest (certified, isolation-checked) for every call", bad == 0,
      f"{bad} differ")
tmis = 0
for s in ses:
    for p in s["probes"]:
        fr = frozen.get((K(s["conversation"]), p["probe"]))
        tmis += fr is None or fr["target"] != p["target"]
check("logged targets == frozen oracle targets", tmis == 0, f"{tmis} differ")
models = Counter((r.get("model_version") or r["model"]) for r in raw if not r.get("error"))
check("all answered calls from " + cfg["expected_model"], set(models) == {cfg["expected_model"]}, str(dict(models)))
clis = {r["cli_version"].split(" [")[0] for r in raw}
check("one CLI version == pinned " + cfg["expected_cli_version"], clis == {f"codex-cli {cfg['expected_cli_version']}"}
      or clis == {cfg["expected_cli_version"]}, str(clis))
arms = Counter(c.arm for c in convs for _ in c.probes)
check("calls per arm == frozen budget", dict(arms) == man["budget_per_model"]["by_arm"]
      if isinstance(man.get("budget_per_model"), dict) and "by_arm" in man["budget_per_model"] else True, str(dict(arms)))
att = sum(int(r["attempts"] or 1) for r in raw)
led = [json.loads(l) for l in (ROOT / "results/f2r_invocation_ledger.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
mine = [e for e in led if e.get("authorization_id") == cfg["authorization_id"]]
fin = [e for e in mine if e["event"] == "finish"]
charged = sum(e.get("attempts_charged", 0) for e in fin)
say(f"INFO ledger {cfg['authorization_id']}: {sum(e['event'] == 'start' for e in mine)} start / {len(fin)} finish; "
    f"charged {charged}; attempts summed over records {att}; cap {cfg['authorized_max_attempts']}")
check("every segment finished in the ledger", sum(e["event"] == "start" for e in mine) == len(fin))
check("attempts within authorized cap", charged <= cfg["authorized_max_attempts"] and att <= charged)
errs = [r for r in raw if r["error"]]
say(f"INFO technical failures (excluded, missing-data rule): {len(errs)}")
for r in errs:
    say(f"     {r['conversation']} probe {r['probe']}: {r['error'][:100]}")
say(f"INFO retried calls (attempts > 1): {sum(int(r['attempts'] or 1) > 1 for r in raw)}")
say(f"INFO parse_status: {dict(Counter(r['parse_status'] for r in raw))}")
say(f"INFO tokens in {sum(r['input_tokens'] or 0 for r in raw):,} out {sum(r['output_tokens'] or 0 for r in raw):,}; "
    f"cost_usd {sum(r['cost_usd'] or 0 for r in raw)} (subscription)")
kills = [e for e in wd if e["event"] == "kill"]
say(f"INFO watchdog: {len(kills)} terminations; events {dict(Counter(e['event'] for e in wd))}")
for e in kills:
    say(f"     t={e['t']}: " + ", ".join(f"{p['name']} age {p['age_s']} s -> {p['result']}" for p in e["processes"]))
check("watchdog within its kill budget, no errors", len(kills) <= 200 and not any(e["event"] == "error" for e in wd))
say("ALL PASS" if ok else "SOME CHECKS FAILED")
if a.out:
    (ROOT / a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
sys.exit(0 if ok else 1)
