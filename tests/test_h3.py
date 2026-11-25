"""H3 offline tests: conservative extension, reset semantics, commutativity, isolation,
frozen PAER, schedule/budget, analysis decisions on synthetic data. No model call."""

import hashlib
import itertools
import json
import random
from pathlib import Path

import pytest

from epistemic_hysteresis.rich import h3_analysis as A
from epistemic_hysteresis.rich import h3_design as D
from epistemic_hysteresis.rich import h3_power, paer, protocol
from epistemic_hysteresis.rich import h3_protocol as H
from epistemic_hysteresis.rich.model import UNKNOWN, alternating_chain, h8_probes

P = {p.key: p for p in h8_probes()}
FAMS = Path("configs/h3_families.json")


def fams():
    if not FAMS.exists():
        pytest.skip("H3 families not frozen yet")
    return D.load_families(str(FAMS))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


# --------------------------------------------------------------------------- #
# The H3 game is a conservative extension of the frozen protocol
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("layout", ["a", "b", "r"])
def test_without_reset_identical_to_frozen_protocol(layout):
    for corr, (rep, kind), ack in itertools.product(("value", "retract"), ((False, "value"), (True, "value"),
                                                                           (True, "flag")), ("none", "delivery", "mutual")):
        for act in ((), (("e2", 0),), (("cr", 0),), (("d1", 0),)):
            it = H.H3Item("x", order=H.FROZEN_ORDER[layout], reset=False, tail=0, correction=corr, reports=rep,
                          report_kind=kind, ack=ack, para="t0", actual=act)
            s, i = H.build_system(it)
            fs, fi = protocol.build_system(H._frozen_twin(it))
            strip = lambda r: tuple(x for x in r.hidden if x[0] != "loc0")
            assert {strip(r): (r.kappa, r.obs) for r in s.runs} == {r.hidden: (r.kappa, r.obs) for r in fs.runs}
            assert strip(s.runs[i]) == fs.runs[fi].hidden
            assert H.protocol_rules(it) == protocol.protocol_rules(H._frozen_twin(it))


# --------------------------------------------------------------------------- #
# Reset semantics: what is noncommutative and why
# --------------------------------------------------------------------------- #
def _t(order, key, **kw):
    it = H.H3Item("x", order=order, **kw)
    s, i = H.build_system(it)
    return s.value(i, P[key].ops)


def test_own_verification_before_reset_is_stale_after_it_is_current():
    # r (B) verifies; before the reset its verification says nothing about the current value
    assert _t("MCRX", "B") == UNKNOWN
    assert _t("MCXR", "B") == H.TRUTH["t11"]


def test_misreading_and_verification_order_is_commutative_without_reset_in_between():
    for o1, o2 in (("XMCR", "XRMC"), ("XMRC", "XRMC")):
        for a in "AB":
            for d in (1, 2, 3):
                k = alternating_chain(a, d)
                assert _t(o1, k) == _t(o2, k), (o1, o2, k)
        assert D.bisimilar(H.H3Item("x", order=o1), H.H3Item("x", order=o2))


def test_order_is_not_recency():
    # recency would answer the last value; the oracle keeps the verified value whatever comes later
    it1, it2 = H.H3Item("x", order="XRMC", correction="retract"), H.H3Item("x", order="XMCR", correction="retract")
    s1, i1 = H.build_system(it1)
    s2, i2 = H.build_system(it2)
    assert s1.value(i1, P["B"].ops) == s2.value(i2, P["B"].ops) == H.TRUTH["t11"]


def test_same_evidence_multiset_under_permutation():
    a, b = H.H3Item("x", order="MCXR"), H.H3Item("x", order="MCRX")
    assert D.multisets(a) == D.multisets(b)


# --------------------------------------------------------------------------- #
# Isolation and the frozen PAER block
# --------------------------------------------------------------------------- #
def test_prompt_is_function_of_agents_cell():
    it = H.H3Item("x", order="MXCR", ack="mutual")
    s, i = H.build_system(it)
    for key in ("A", "AB", "ABA", "B", "BA", "BAB"):
        p = P[key]
        for m in ("S0", "PAER"):
            texts = {H.render_method(m, it, s.runs[j].local(p.agent), p) for j in s.cell(p.agent, i)}
            assert len(texts) == 1
        other = "B" if p.agent == "A" else "A"
        mine = {o.text for o in s.runs[i].local(p.agent)}
        prompt = H.render_method("PAER", it, s.runs[i].local(p.agent), p)
        assert not [o.text for o in s.runs[i].local(other) if o.text not in mine and o.text in prompt]


def test_paer_block_is_frozen_v10_text():
    it = H.H3Item("x", order="MXCR")
    s, i = H.build_system(it)
    p = P["BAB"]
    txt = H.render_method("PAER", it, s.runs[i].local("B"), p)
    assert paer.HISTORIES in txt and paer.NESTED in txt and paer.PAER_VERSION == "1.0"
    assert txt.startswith(H.render_prompt(it, s.runs[i].local("B"), p).rsplit("\n\n" + H.question(it, p), 1)[0])
    h6 = json.loads(Path("results/h6_manifest.json").read_text(encoding="utf-8"))
    assert sha("src/epistemic_hysteresis/rich/paer.py") == h6["paer_source_sha256"]


def test_frozen_modules_untouched_since_h8():
    man = json.loads(Path("results/h8_manifest.json").read_text(encoding="utf-8"))
    for f in ("src/epistemic_hysteresis/rich/protocol.py", "src/epistemic_hysteresis/rich/model.py",
              "src/epistemic_hysteresis/rich/render.py", "src/epistemic_hysteresis/rich/paer.py",
              "src/epistemic_hysteresis/rich/paer_v11.py"):
        assert sha(f) == man["code_sha256"][f], f


# --------------------------------------------------------------------------- #
# Frozen families
# --------------------------------------------------------------------------- #
def test_frozen_families_eligible_on_their_surface():
    for fam in fams()[:4]:
        assert D.eligible(D.family_checks(fam, fam["paraphrase"])), fam["family_id"]


def test_families_independent_and_stratified():
    fs = fams()
    assert len({(f["structure"], f["correction"], f["ack"]) for f in fs}) == len(fs)
    assert {f["contrast_depth"] for f in fs} <= set(D.CONTRAST_DEPTHS)


def test_schedule_and_budget():
    fs = fams()
    sched = D.schedule(fs)
    b = D.budget(sched)
    assert b["invocations"] == len(fs) * h3_power.calls_per_family(D.R)
    assert D.schedule(fs) == sched                       # deterministic
    ids = [(c["item"], c["source"], c["replicate"], c["arm"]) for c in sched]
    assert len(ids) == len(set(ids))


def test_shallow_baselines_do_not_solve_both_classes():
    sb = D.shallow_baselines(fams())
    assert sb["epistemic_oracle"]["Q"] == 1.0 and sb["epistemic_oracle"]["order_discordance_cm"] == 0.0
    for b, v in sb.items():
        if b not in ("epistemic_oracle", "first_order_tracking"):   # privileged: reads the partner's true belief
            assert v["Q"] < 0.75, (b, v)


# --------------------------------------------------------------------------- #
# Analysis decisions on synthetic data
# --------------------------------------------------------------------------- #
def _fam(i, dstar=2):
    t = {"o0": {"1": "V", "2": "V", "3": "V", "4": "V"}, "oc": {"1": "V", "2": "V", "3": "V", "4": "V"},
         "on": {"1": "V", "2": "V", "3": "V", "4": "V"}}
    t["on"][str(dstar)] = UNKNOWN
    return {"family_id": f"F{i}", "asked_depths": [1, 2, 3], "contrast_depth": dstar, "targets_by_depth": t}


def _sessions(fs, policy, seed=0):
    rng = random.Random(seed)
    out = []
    for f in fs:
        for src in "AB":
            for arm, members, off in (("S0", ("o0", "oc", "on"), 0), ("S0rep", ("o0", "oc"), 100),
                                      ("PAER", ("o0", "oc", "on"), 0)):
                for m in members:
                    for r in range(2):
                        probes = []
                        for d in (1, 2, 3):
                            tgt = f["targets_by_depth"][m][str(d)]
                            ans = policy(f, m, d, tgt, arm, rng)
                            probes.append({"probe": alternating_chain(src, d), "depth": d, "answer": ans,
                                           "parse_status": "unknown" if ans == UNKNOWN else "value", "target": tgt,
                                           "baselines": {"latest_message": "W" if m == "oc" else "V"}})
                        out.append({"item": f"{f['family_id']}__{m}", "arm": arm, "replicate": r + off,
                                    "source": src, "truth": "V", "wrong": "W", "probes": probes})
    return out


def test_analysis_oracle_policy():
    fs = [_fam(i, 1 + i % 3) for i in range(12)]
    rows = A.tidy(_sessions(fs, lambda f, m, d, t, a, r: t), fs, "x")
    res = A.analyze_model(rows, fs)["primary"]
    assert res["H3a"]["mean"] == 0 and res["H3a"]["decision"].startswith("CONTRADICTED")
    assert res["H3b"]["T_mean"] == 1.0 and res["H3b"]["decision"].startswith("CONTRADICTED")


def test_analysis_detects_recency_driven_order_sensitivity_and_order_blindness():
    fs = [_fam(i, 1 + i % 3) for i in range(12)]
    pol = lambda f, m, d, t, a, r: ("W" if m == "oc" and a == "S0" else f["targets_by_depth"]["o0"][str(d)])
    res = A.analyze_model(A.tidy(_sessions(fs, pol), fs, "x"), fs)["primary"]
    assert res["H3a"]["decision"].startswith("SUPPORTED")
    assert res["H3b"]["decision"].startswith("SUPPORTED")      # order-blind at the contrast: T = 0
    assert res["H3c"]["decision"].startswith("SUPPORTED")      # PAER arm (order-blind only) beats S0


def test_power_calls_per_family():
    assert h3_power.calls_per_family(2) == (3 + 2 + 3) * 2 * 3 * 2
