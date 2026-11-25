"""H8-R (reduced exploratory Claude evaluation): selection, budget, analysis on mock data, power. No model call."""

import copy
import json
from pathlib import Path

from epistemic_hysteresis.rich import h8r_analysis as A
from epistemic_hysteresis.rich import h8r_design as D
from epistemic_hysteresis.rich import h8r_power as P
from epistemic_hysteresis.rich.h8_design import asked_agent

ROOT = Path(__file__).resolve().parents[1]


def _frozen():
    return D.load_frozen()


def test_subset_order_and_budget():
    fc = _frozen()["conversations"]
    sub = D.select(fc)
    pos = [fc.index(c) for c in sub]
    assert pos == sorted(pos)
    b = D.budget(sub)
    assert (b["invocations"], b["main_probe_calls"], b["foil_probe_calls"], b["hard_cap_attempts"]) == (1200, 840, 360, 1320)
    assert b["by_arm"] == {"A1|a": 180, "E|a": 180, "PAER11|a": 360, "S0|a": 360, "S0|a_repeat": 60, "S0|b": 60}


def test_role_matched_depths_only():
    sub = D.select(_frozen()["conversations"])
    assert {D.depth_of(c) for c in sub} == {3, 5}
    assert all(asked_agent(D.depth_of(c), c["source"]) != c["source"] for c in sub)   # always the recipient


def test_run_config_keeps_pins():
    f = _frozen()
    cfg = D.run_config(f)
    for k in ("model", "probe_set", "expected_model", "expected_cli_version"):
        assert cfg[k] == f[k]
    assert cfg["authorization_id"] == "h8r-claude" and cfg["authorized_max_attempts"] == 1320


def _gpt():
    p = ROOT / "results/h8_gpt_astra_s1_sessions.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _mock(over_attribute_arms=()):
    out = []
    for s in A.restrict(_gpt()):
        s = copy.deepcopy(s)
        d = D.depth_of(s)
        for p in s["probes"]:
            ans = p["target"]
            if s["arm"] in over_attribute_arms and p["depth"] == d and p["target"] == "UNKNOWN":
                ans = s["truth"]
            p["answer"] = ans
            p["parse_status"] = "unknown" if ans == "UNKNOWN" else "value"
        out.append(s)
    return out


def test_analysis_oracle_mock():
    res = A.analyze(_mock(), _gpt())
    pr = res["per_model"]["claude"]["primary"]
    assert pr["R1_PAER11_minus_S0_J_d5"]["mean"] == 0
    assert pr["R1_PAER11_minus_S0_J_d5"]["decision"].startswith("CONTRADICTED")
    assert pr["R3_PAER11_minus_E_J_pooled_d3_d5"]["decision"].startswith("MATCHED")
    assert all(v["label"] == A.LABEL for v in pr.values())
    assert "claude_minus_gpt" in res


def test_analysis_detects_over_attribution():
    res = A.analyze(_mock(over_attribute_arms=("S0|a", "S0|b", "S0|a_repeat", "E|a")), _gpt())
    pr = res["per_model"]["claude"]["primary"]
    assert pr["R1_PAER11_minus_S0_J_d5"]["mean"] == 1.0 and pr["R1_PAER11_minus_S0_J_d5"]["decision"] == "SUPPORTED"
    assert pr["R3_PAER11_minus_E_J_pooled_d3_d5"]["decision"].startswith("BEYOND")
    assert pr["R4_PAER11_minus_A1_J_pooled_d3_d5"]["decision"].startswith("MATCHED")
    assert pr["R2_depth_BA_d5_minus_d3_S0"]["mean"] == 0


def test_gpt_subset_reproduces_full_gpt_conclusions():
    pr = A.analyze([], _gpt())["per_model"]["gpt_astra"]["primary"]
    assert pr["R1_PAER11_minus_S0_J_d5"]["decision"] == "SUPPORTED"
    assert pr["R2_depth_BA_d5_minus_d3_S0"]["decision"].startswith("CONTRADICTED")


def test_power_null_false_positive_and_calibration():
    sd, curve = P.calibrate()
    assert 0.0 <= sd <= 4.0 and abs(curve[sd] - P.ICC_TARGET["claude_h6_part1"]) < 0.05
    r = P.simulate(P.DESIGNS["R2_S0_PAER__R1_E_A1"], P._null_effect(), sd, n_sim=150, seed=3, hyst_R=1)
    assert all(r[k]["pos"] + r[k]["neg"] <= 0.06 for k in ("paer", "vs_E_pooled", "vs_A1_pooled"))
