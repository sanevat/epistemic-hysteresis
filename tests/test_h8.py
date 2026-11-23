"""H8 offline tests: depth ladder, PAER v1.1 vs frozen v1.0, isolation, schedule, analysis."""

import json
from pathlib import Path

import pytest

from epistemic_hysteresis.rich import h8_analysis as A
from epistemic_hysteresis.rich import h8_design as D
from epistemic_hysteresis.rich import paer, paer_v11, protocol
from epistemic_hysteresis.rich.h34_design import families as structures30
from epistemic_hysteresis.rich.model import UNKNOWN, h8_probes

FAMS = Path("configs/h8_families.json")
P = {p.key: p for p in h8_probes()}


def fams():
    if not FAMS.exists():
        pytest.skip("H8 families not frozen yet")
    return D.load_families(str(FAMS))


def test_mutual_is_chain_of_length_one_and_frozen_regimes_unchanged():
    st = structures30()[3]
    for ack in ("none", "delivery", "mutual"):
        it = protocol.Item("x", ack=ack, actual=tuple(tuple(x) for x in st["background"]))
        s, i = protocol.build_system(it)
        assert not any(k in dict(s.runs[i].hidden) for k in ("f3", "f4"))
    assert protocol.chain_len(protocol.Item("x", ack="mutual")) == 1
    assert protocol.chain_len(protocol.Item("x", ack="mutual3")) == 3


def test_depth_ladder_contrast_lives_exactly_at_depth_d():
    for fam in fams()[:3]:
        for src in ("A", "B"):
            for d in D.DEPTHS:
                r = D.depth_check(fam, d, src, fam["paraphrase"], D.layout_code("a", fam["pad"][src][str(d)]))
                assert all(r.values()), (fam["family_id"], src, d, r)


def test_early_delayed_equivalent_and_padding_inert():
    fam = fams()[0]
    chk = D.family_checks(fam, fam["paraphrase"], fam["pad"])
    assert D.eligible(chk)
    assert all(r["ab_equivalent"] and r["pad_inert"] for r in chk.values())


def test_paer_v11_is_identical_to_v10_on_v10_regimes():
    from epistemic_hysteresis.rich.h6_design import cell_item, load_families
    h6 = load_families("configs/h6_families.json")
    n = 0
    for fam in h6[:6]:
        for c in ("Mp", "Mm", "Dp", "Dm", "N"):
            it = cell_item(fam, "value", c, "A")
            s, i = protocol.build_system(it)
            for key in ("ABA", "BAB", "AB", "BA"):
                p = P[key]
                loc = s.runs[i].local(p.agent)
                v10 = paer.render_method("PAER", it, loc, p)
                v11 = paer_v11.render_method("PAER11", it, loc, p)
                assert v10 == v11
                n += 1
    assert n > 0


def test_ledger_validity_v10_false_at_depth5_v11_valid_everywhere():
    fam = fams()[0]
    for src in ("A", "B"):
        for d in D.DEPTHS:
            for cell in D.CELLS:
                it = D.cell_item(fam, d, cell, src, fam["paraphrase"], D.layout_code("a", fam["pad"][src][str(d)]))
                me = D.asked_agent(d, src)
                v11 = D.ledger_validity(it, me, "1.1")
                v10 = D.ledger_validity(it, me, "1.0")
                assert v11["false_claims"] == [] and v11["unmentioned_links"] == []
                if d == 3:
                    assert v10["false_claims"] == [] and v10["unmentioned_links"] == []
                if d == 4:
                    assert v10["false_claims"] == [] and v10["unmentioned_links"]
                if d == 5:
                    assert len(v10["false_claims"]) == 1


def test_ledger_validator_detects_a_planted_false_claim(monkeypatch):
    fam = fams()[0]
    it = D.cell_item(fam, 3, "m", "A", fam["paraphrase"], D.layout_code("a", fam["pad"]["A"]["3"]))
    real = paer_v11.ledger

    def lie(item, local, me, flags=True):
        return [l.replace("confirmation observed: NO -- EXPECTED BUT NOT OBSERVED.",
                          "confirmation observed: yes, so your reply was delivered.") for l in real(item, local, me, flags)]
    monkeypatch.setattr(paer_v11, "ledger", lie)
    assert D.ledger_validity(it, D.asked_agent(3, "A"), "1.1")["false_claims"]


def test_prompts_are_functions_of_the_agents_own_observations(monkeypatch):
    fam = fams()[1]
    it = D.cell_item(fam, 5, "m", "B", fam["paraphrase"], D.layout_code("a", fam["pad"]["B"]["5"]))
    s, i = protocol.build_system(it)
    me = D.asked_agent(5, "B")
    other = "A" if me == "B" else "B"
    loc = s.runs[i].local(me)
    p = P[D.probe_key(5, "B")]
    from epistemic_hysteresis.rich import h6_methods
    texts = {}

    def boom(*a, **k):
        raise AssertionError("renderer touched the hidden system")
    monkeypatch.setattr(protocol, "build_system", boom)
    for m in ("S0", "PAER", "E", "A1"):
        texts[m] = h6_methods.render_method(m, it, loc, p)
    texts["PAER11"] = paer_v11.render_method("PAER11", it, loc, p)
    mine = {o.text for o in loc}
    for t in texts.values():
        assert not [o.text for o in s.runs[i].local(other) if o.text not in mine and o.text in t]
    # every run in the agent's information cell gives the same local state, hence the same prompt
    assert len({s.runs[j].local(me) for j in s.cell(me, i)}) == 1


def test_schedule_structure_and_budget():
    f = fams()
    sch = D.schedule(f)
    b = D.budget(sch)
    n_cells = len(f) * 2 * 3 * 2
    per_cell = sum((D.R_PRIMARY if rc == "primary" else D.R_SECONDARY) for _, _, _, _, rc, _ in D.ARMS)
    foil_per_m = sum((D.R_PRIMARY if rc == "primary" else D.R_SECONDARY) for _, _, _, _, rc, fo in D.ARMS if fo)
    assert b["main_probe_calls"] == n_cells * per_cell
    assert b["foil_probe_calls"] == (n_cells // 2) * foil_per_m
    ids = [json.dumps(c, sort_keys=True) for c in sch]
    assert len(ids) == len(set(ids))
    for c in sch:
        cell = c["item"].split("__")[2]
        assert (len(c["probes"]) == 2) == (cell == "m" and c["arm"] in ("S0|a", "PAER11|a", "PAER10|a", "E|a", "A1|a"))
        if c["arm"] == "S0|a_repeat":
            assert c["replicate"] >= D.REPEAT_OFFSET
    assert D.schedule(f) == sch                       # deterministic, identical for every model


def _rows(policy):
    """Synthetic call rows for the analysis: policy(depth, cell, foil, arm) -> answer."""
    rows = []
    for fam in range(15):
        for d in D.DEPTHS:
            for cell in ("p", "m"):
                for arm in ("S0|a", "S0|b", "S0|a_repeat", "PAER11|a", "PAER11|b", "PAER10|a", "E|a", "A1|a"):
                    for src in "AB":
                        conv = f"F{fam}|{d}|{cell}|{arm}|{src}"
                        tgt = "T" if cell == "p" else UNKNOWN
                        for foil in ((False, True) if cell == "m" else (False,)):
                            a = policy(d, cell, foil, arm)
                            t = "T" if foil else tgt
                            rows.append({"model": "x", "family": f"F{fam}", "depth": d, "cell": cell, "arm": arm,
                                         "method": arm.split("|")[0], "source": src, "rep": 0, "conversation": conv,
                                         "probe": "k", "foil": foil, "valid": True, "answer": a, "target": t,
                                         "truth": "T", "wrong": "W", "correct": int(a == t), "attrib": int(a == "T")})
    return rows


def test_analysis_oracle_and_constant_policies():
    oracle = A.analyze_model(_rows(lambda d, c, foil, arm: "T" if (c == "p" or foil) else UNKNOWN))
    assert oracle["secondary"]["per_depth"]["S0|a|d5|BA"]["mean"] == 1.0
    assert oracle["primary"]["H8a_depth_BA_d5_minus_d3_S0"]["mean"] == 0.0
    always_true = A.analyze_model(_rows(lambda d, c, foil, arm: "T"))
    assert always_true["secondary"]["per_depth"]["S0|a|d4|BA"]["mean"] == 0.5
    assert always_true["secondary"]["per_depth"]["S0|a|d4|J"]["mean"] == 0.0


def test_analysis_detects_a_planted_depth_and_paer_effect():
    import random
    rng = random.Random(1)

    def pol(d, c, foil, arm):
        if c == "p" or foil:
            return "T"
        good = 0.9 if arm.startswith("PAER11") else (0.9 if d == 3 else 0.2)
        return UNKNOWN if rng.random() < good else "T"
    r = A.analyze_model(_rows(pol))["primary"]
    assert r["H8a_depth_BA_d5_minus_d3_S0"]["decision"].startswith("SUPPORTED")
    assert r["H8c_PAER11_minus_S0_J_d45"]["decision"] == "SUPPORTED"
