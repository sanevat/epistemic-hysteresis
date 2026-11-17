"""Offline verification of the frozen H6 Part I design (no model calls)."""
import hashlib, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

from epistemic_hysteresis.rich import runner, h6_prepare as P
from epistemic_hysteresis.rich.h6_methods import HINT
from epistemic_hysteresis.rich.protocol import build_system
from epistemic_hysteresis.rich.baselines import all_answers

ok = True
def check(name, cond, extra=""):
    global ok
    ok &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name + (f"  [{extra}]" if extra else ""))

man = json.loads(Path("results/h6_manifest.json").read_text(encoding="utf-8"))
for p, h in man["config_sha256"].items():
    b = Path(p).read_bytes()
    check(f"sha256 {p}", hashlib.sha256(b).hexdigest() == h)
paer = Path("src/epistemic_hysteresis/rich/paer.py").read_bytes().replace(b"\r\n", b"\n")
check("PAER v1.0 source sha256 (= 70cf82d)", hashlib.sha256(paer).hexdigest() == man["paer_source_sha256"])
check("baseline E text sha256", hashlib.sha256(HINT.encode()).hexdigest() == man["baseline_E_text_sha256"])
models = json.loads(Path(P.MODELS).read_text(encoding="utf-8"))
check("system text unchanged", models["system_text"] == P.SYSTEM)

sched = json.loads(Path(P.SCHEDULE).read_text(encoding="utf-8"))
convs = [runner.Conversation(**c) for c in sched["conversations"]]
fams = {f["family_id"]: f for f in json.loads(Path(P.FAMILIES).read_text(encoding="utf-8"))["families"]}
check("3,456 conversations, 1 probe each", len(convs) == 3456 and all(len(c.probes) == 1 for c in convs))
check("conversation ids unique", len({c.conv_id for c in convs}) == len(convs))

# re-render every scheduled prompt; compare with the frozen manifest hashes and oracle targets
K = lambda cid: re.sub(r"__r\d+__", "__", cid)
frozen = {(K(x["conversation"]), x["probe"]): x for x in man["prompts"]}
probes = {p.key: p for p in runner.RichConfig(name="x", conversations=convs[:1], probe_set="extended").probes()}
miss = bad_sha = bad_tgt = 0
tab = defaultdict(Counter)
uniq = set()
for c in convs:
    item = runner.resolve_item(c.item, c.layout, c.source, c.para)
    s, i = build_system(item)
    p = probes[c.probes[0]]
    text = c.render(item, s.runs[i].local(p.agent), p)
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()
    uniq.add(h)
    key = (K(c.conv_id), p.key)
    tgt = all_answers(item, p, s, i)["epistemic_oracle"]
    fr = frozen.get(key)
    if fr is None:
        miss += 1
    else:
        bad_sha += fr["sha256"] != h
        bad_tgt += fr["target"] != str(tgt)
    fam = c.item.split("__")[0]
    tab[(fams[fam]["block"], c.method)][c.arm.split("|", 1)[1]] += 1
check("every scheduled prompt is in the manifest", miss == 0, f"missing {miss}")
check("re-rendered prompt sha256 == frozen", bad_sha == 0, f"{bad_sha} differ")
check("oracle targets == frozen", bad_tgt == 0, f"{bad_tgt} differ")
check("1,152 frozen prompt slots; 992 distinct byte strings (160 licD/invR pairs shared by 2 families, same target)", man["unique_prompts"] == 1152 and len(uniq) == 992 == len({x["sha256"] for x in man["prompts"]}), str(len(uniq)))

seen = {}
for c in sched["conversations"]:
    seen.setdefault((c["item"], c["layout"], c["source"], c["para"], c["method"]), set()).update(c["probes"])
u = [runner.Conversation(item=a, layout=b, source=s_, para=p_, method=m, probes=sorted(k)) for (a, b, s_, p_, m), k in sorted(seen.items())]
pf = runner.preflight(runner.RichConfig(name="h6-verify", conversations=u, probe_set="extended"))
leaks = sum(len(x["isolation_leaks"]) for cv in pf["conversations"] for x in cv["probes"])
cert = Counter(x["certificate"] for cv in pf["conversations"] for x in cv["probes"])
check("preflight all_ok", pf["all_ok"])
check("0 isolation leaks", leaks == 0, str(leaks))
check("all certificates verified", all(x["certificate_verified"] for cv in pf["conversations"] for x in cv["probes"]), str(dict(cert)))
earlier = P._earlier_hashes()
check("0 prompts identical to H4/H5", not (uniq & earlier), f"{len(uniq & earlier)}")

# run configs
mc = json.loads(Path("configs/h6_models_codex.json").read_text(encoding="utf-8"))
for slot, mfile in (("claude", models), ("gpt_astra", mc)):
    cfg = P.model_config(slot, mfile, sched)
    check(f"{slot}: config conversations == frozen order", cfg["conversations"] == sched["conversations"])
    print(f"     {slot}: model={cfg['model']['model']} expected={cfg['expected_model']} cli={cfg['expected_cli_version']} "
          f"cap={cfg['authorized_max_attempts']} auth={cfg['authorization_id']} extra={ {k: v for k, v in cfg['model']['extra'].items() if k != 'append_system_prompt'} }")
ex = json.loads(Path("configs/h6_single_gpt_astra.json").read_text(encoding="utf-8"))
check("configs/h6_single_gpt_astra.json == regenerated", ex == P.model_config("gpt_astra", mc, sched))

print("\nper block x method (cells):")
for k in sorted(tab):
    print("  ", k, dict(sorted(tab[k].items())), sum(tab[k].values()))
print("\nALL PASS" if ok else "\nSOME CHECKS FAILED")
sys.exit(0 if ok else 1)
