"""Post-execution integrity check of the H8-R Claude run (no model calls).

    python scripts/h8r_integrity.py --segments s1,s2 [--out results/h8r_claude_integrity.txt]

Checks, over all segments:
- every conversation of the frozen H8-R order is logged exactly once and in order;
- no (conversation, probe) is called twice; unexecuted calls are reported only
  under the frozen runner's usage-limit rule (an incomplete conversation is
  logged with complete=false);
- every executed prompt's sha256 equals the H8-R and H8 manifests;
- logged targets equal the frozen oracle;
- served model and CLI are as pinned;
- attempts are within the 1,320 cap (ledger h8r-claude).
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
from epistemic_hysteresis.rich import runner  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--segments", default="s1,s2")
ap.add_argument("--out", default=None)
a = ap.parse_args()
lines, ok = [], [True]


def say(s):
    print(s)
    lines.append(s)


def check(name, cond, info=""):
    ok[0] &= bool(cond)
    say(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info != "" else ""))


cfg = json.loads((ROOT / "configs/h8r_claude.json").read_text(encoding="utf-8"))
rman = json.loads((ROOT / "results/h8r_manifest.json").read_text(encoding="utf-8"))
h8 = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
K = lambda cid: re.sub(r"__r\d+__", "__", cid)
frozen = {(K(x["conversation"]), x["probe"]): x for x in h8["prompts"]}
rfrozen = {(K(x["conversation"]), x["probe"]): x for x in rman["prompts"]}

raw, ses = [], []
for s in a.segments.split(","):
    pre = ROOT / f"results/h8r_claude_{s}"
    raw += [dict(json.loads(l), _seg=s) for l in Path(f"{pre}_raw.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ses += [dict(json.loads(l), _seg=s) for l in Path(f"{pre}_sessions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

convs = [runner.Conversation(**c) for c in cfg["conversations"]]
order = [c.conv_id for c in convs]
sc = [s["conversation"] for s in ses]
check(f"{len(order)} session records over segments {a.segments}", len(ses) == len(order), len(ses))
check("no duplicate conversation across segments", len(set(sc)) == len(sc))
check("sessions order == frozen H8-R order", sc == order)
want = Counter((c.conv_id, p) for c in convs for p in c.probes)
got = Counter((r["conversation"], r["probe"]) for r in raw)
missing, extra = want - got, got - want
check("no (conversation, probe) called twice; no unscheduled call", not extra and max(got.values()) == 1,
      f"extra {sum(extra.values())}")
incomplete = [s for s in ses if not s["complete"]]
inc_ids = {s["conversation"] for s in incomplete}
check("every unexecuted call lies in a conversation logged incomplete at a usage-limit stop",
      all(c in inc_ids for c, _ in missing), f"{sum(missing.values())} unexecuted")
say(f"INFO raw call records {len(raw)} of {sum(want.values())} planned; unexecuted {sum(missing.values())}")
for (c, p) in sorted(missing):
    say(f"     unexecuted: {c} probe {p}")
for s in incomplete:
    say(f"     incomplete conversation ({s['_seg']}): {s['conversation']}")
bad = 0
for r in raw:
    k = (K(r["conversation"]), r["probe"])
    fr, rr = frozen.get(k), rfrozen.get(k)
    bad += (fr is None or rr is None or fr["sha256"] != r["prompt_sha256"] or rr["sha256"] != r["prompt_sha256"]
            or hashlib.sha256(r["prompt"].encode("utf-8")).hexdigest() != r["prompt_sha256"])
check("executed prompt sha256 == H8-R and H8 manifests for every call", bad == 0, f"{bad} differ")
tmis = sum(frozen.get((K(s["conversation"]), p["probe"]), {}).get("target") != p["target"]
           for s in ses for p in s["probes"])
check("logged targets == frozen oracle targets", tmis == 0, f"{tmis} differ")
models = Counter((r.get("model_version") or r["model"]) for r in raw if not r.get("error"))
check("all answered calls from " + cfg["expected_model"], set(models) == {cfg["expected_model"]}, dict(models))
clis = {r["cli_version"].split(" [")[0].replace(" (Claude Code)", "") for r in raw}
check("one CLI version == pinned " + cfg["expected_cli_version"], clis == {cfg["expected_cli_version"]}, clis)
led = [json.loads(l) for l in (ROOT / "results/f2r_invocation_ledger.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
mine = [e for e in led if e.get("authorization_id") == cfg["authorization_id"]]
fin = [e for e in mine if e["event"] == "finish"]
charged = sum(e.get("attempts_charged", 0) for e in fin)
att = sum(int(r["attempts"] or 1) for r in raw)
say(f"INFO ledger {cfg['authorization_id']}: {sum(e['event'] == 'start' for e in mine)} start / {len(fin)} finish; "
    f"charged {charged}; attempts summed over records {att}; cap {cfg['authorized_max_attempts']}")
for e in fin:
    say(f"     {e['prefix']}: invocations {e['invocations']}, charged {e['attempts_charged']}, stopped '{e['stopped']}'")
check("every segment finished in the ledger", sum(e["event"] == "start" for e in mine) == len(fin))
check("attempts within authorized cap", charged <= cfg["authorized_max_attempts"] and att <= charged)
errs = [r for r in raw if r["error"]]
say(f"INFO technical failures (excluded, missing-data rule): {len(errs)}")
for r in errs:
    say(f"     ({r['_seg']}) {r['conversation']} probe {r['probe']}: attempts {r['attempts']}: {r['error'][:80]!r}")
say(f"INFO retried calls (attempts > 1): {sum(int(r['attempts'] or 1) > 1 for r in raw)}")
say(f"INFO parse_status: {dict(Counter(r['parse_status'] for r in raw))}")
say(f"INFO tokens in {sum(r['input_tokens'] or 0 for r in raw):,} out {sum(r['output_tokens'] or 0 for r in raw):,}; "
    f"cost_usd {round(sum(r['cost_usd'] or 0 for r in raw), 2)} (CLI estimate; subscription)")
say("ALL PASS" if ok[0] else "SOME CHECKS FAILED")
if a.out:
    (ROOT / a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
sys.exit(0 if ok[0] else 1)
