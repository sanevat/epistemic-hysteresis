"""Post-execution integrity check of the H6 Part I GPT run (no model calls).

    python scripts/h6_part1_integrity.py [--slot gpt_astra] [--segments s1,s2,s3,s4]
"""
import argparse, hashlib, json, re, sys
from collections import Counter
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--slot", default="gpt_astra")
ap.add_argument("--segments", default="s1,s2,s3,s4")
a = ap.parse_args()
segs = a.segments.split(",")
cfg = json.loads(Path(f"configs/h6_single_{a.slot}.json").read_text(encoding="utf-8"))
man = json.loads(Path("results/h6_manifest.json").read_text(encoding="utf-8"))
K = lambda cid: re.sub(r"__r\d+__", "__", cid)
frozen = {(K(x["conversation"]), x["probe"]): x for x in man["prompts"]}
ok = True
def check(name, cond, info=""):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  [{info}]" if info else ""))

raw, ses = [], []
for s in segs:
    raw += [json.loads(l) for l in Path(f"results/h6_single_{a.slot}_{s}_raw.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ses += [json.loads(l) for l in Path(f"results/h6_single_{a.slot}_{s}_sessions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
sys.path.insert(0, "src")
from epistemic_hysteresis.rich import runner
order = [runner.Conversation(**c).conv_id for c in cfg["conversations"]]
rc = [r["conversation"] for r in raw]
check("3,456 raw records", len(raw) == 3456, str(len(raw)))
check("3,456 session records", len(ses) == 3456, str(len(ses)))
check("no duplicate conversation", len(set(rc)) == len(rc))
check("raw order == frozen order (prefix-resumed)", rc == order[:len(rc)])
check("sessions match raw", [s["conversation"] for s in ses] == rc)
check("all answered responses from " + cfg["expected_model"], {(r.get("model_version") or r["model"]) for r in raw if not r.get("error")} == {cfg["expected_model"]}, str(Counter((r.get("model_version") or r["model"]) for r in raw if not r.get("error"))))
check("one CLI version", len({r["cli_version"].split(" [")[0] for r in raw}) == 1, str({r["cli_version"].split(" [")[0] for r in raw}))
errs = [r for r in raw if r["error"]]
print(f"INFO technical failures logged: {len(errs)}  " + "; ".join(f"{r['conversation']}: {r['error'][:80]}" for r in errs))
bad = 0
for r in raw:
    fr = frozen.get((K(r["conversation"]), r["probe"]))
    bad += fr is None or fr["sha256"] != r["prompt_sha256"] or hashlib.sha256(r["prompt"].encode("utf-8")).hexdigest() != r["prompt_sha256"]
check("executed prompt sha256 == frozen manifest (every call)", bad == 0, f"{bad} differ")
led = [json.loads(l) for l in Path("results/f2r_invocation_ledger.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
mine = [e for e in led if e.get("authorization_id") == cfg["authorization_id"]]
fin = [e for e in mine if e["event"] == "finish"]
charged = sum(e.get("attempts_charged", 0) for e in fin)
print(f"INFO ledger: {sum(e['event']=='start' for e in mine)} start / {len(fin)} finish events; attempts charged in finish events {charged}; authorized cap {cfg['authorized_max_attempts']}")
check("attempts within authorized cap", charged <= cfg["authorized_max_attempts"])
pc = Counter(r["parse_status"] for r in raw)
print("INFO parse_status:", dict(pc))
tok_in = sum(r["input_tokens"] or 0 for r in raw); tok_out = sum(r["output_tokens"] or 0 for r in raw)
print(f"INFO tokens in {tok_in:,} out {tok_out:,}; cost_usd reported {sum(r['cost_usd'] or 0 for r in raw)} (subscription)")
print("ALL PASS" if ok else "SOME CHECKS FAILED")
sys.exit(0 if ok else 1)
