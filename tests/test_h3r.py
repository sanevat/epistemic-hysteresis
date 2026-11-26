"""H3-R offline tests: reduced schedule, separation from the feasibility data,
plasmode power model. No model call."""

import json
from pathlib import Path

import numpy as np
import pytest

from epistemic_hysteresis.rich import h3_design as D
from epistemic_hysteresis.rich import h3_power
from epistemic_hysteresis.rich import h3r_design as RD
from epistemic_hysteresis.rich import h3r_power as RP

FAMS = Path("configs/h3_families.json")
PILOT = Path("results/h3f_tidy_rows.json")


def fams():
    if not FAMS.exists():
        pytest.skip("H3 families not frozen")
    return D.load_families(str(FAMS))


def test_full_design_formula_matches_frozen_power_module():
    for R in (1, 2):
        assert RP.calls_per_family(R, "all") == h3_power.calls_per_family(R)
    assert RP.calls(RP.DESIGNS["FULL"]) == 2304


def test_schedule_budget_and_determinism():
    fs = fams()
    s = RD.schedule(fs)
    assert RD.schedule(fs) == s
    n = sum(len(c["probes"]) for c in s)
    assert n == RP.calls({**RD.DESIGN, "F": len(fs)})
    assert D.budget(s)["invocations"] == n
    ids = [(c["item"], c["source"], c["replicate"], c["arm"]) for c in s]
    assert len(ids) == len(set(ids))


def test_contrast_only_option_keeps_the_contrast_probe():
    fs = fams()
    s = RD.schedule(fs, R=1, on_probes="contrast")
    by = {f["family_id"]: f for f in fs}
    for c in s:
        fid, m = c["item"].split("__")
        if m == "on":
            assert c["probes"] == [by[fid]["contrast_probe_by_source"][c["source"]]]
        else:
            assert c["probes"] == by[fid]["probes_by_source"][c["source"]]


def test_replicates_disjoint_from_feasibility():
    fs = fams()
    feas = [c for c in D.schedule(fs, R_=1)]
    assert not any(RD.is_h3r_replicate(c["replicate"]) for c in feas)
    assert all(RD.is_h3r_replicate(c["replicate"]) for c in RD.schedule(fs, R=2))
    # the frozen analysis still pairs H3-R exact repeats with their originals
    s = RD.schedule(fs, R=2)
    assert {c["replicate"] % D.REPEAT_OFFSET for c in s} == {RD.REP_BASE, RD.REP_BASE + 1}
    assert {c["replicate"] >= D.REPEAT_OFFSET for c in s if c["arm"] == "S0rep"} == {True}


def _oracle_pilot(fs):
    """Synthetic 'pilot' that answers every target (oracle policy)."""
    rows = []
    for f in fs[:12]:
        v = f["analysis"]
        for src in "AB":
            for arm, members, off in (("S0", ("o0", "oc", "on"), 0), ("S0rep", ("o0", "oc"), 100)):
                for m in members:
                    for d in v["asked_depths"]:
                        t = v["targets_by_depth"][m][str(d)]
                        rows.append({"family": v["family_id"], "member": m, "arm": arm, "depth": d,
                                     "answer": t, "correct": 1, "source": src})
    return rows


def test_power_model_oracle_pilot_gives_contradicted():
    fs = fams()
    cal = RP.calibrate(_oracle_pilot(fs), [f["analysis"] for f in fs], alpha=0.01)
    r = RP.simulate(cal, RP.DESIGNS["R1"], {"delta": 0.0, "T": None, "g": 0.0}, n_sim=20, seed=1)
    assert r["H3a"].get("CONTRADICTED", 0) >= 0.9
    assert r["H3b"].get("CONTRADICTED", 0) >= 0.9
    assert r["expected"]["T"] > 0.95


def test_power_model_delta_raises_U_and_T_target_is_hit():
    fs = fams()
    if not PILOT.exists():
        pytest.skip("no pilot")
    pilot = json.loads(PILOT.read_text(encoding="utf-8"))["gpt_astra"]
    cal = RP.calibrate(pilot, [f["analysis"] for f in fs])
    r0 = RP.simulate(cal, RP.DESIGNS["R1C"], {"delta": 0.0}, n_sim=15, seed=2)
    r1 = RP.simulate(cal, RP.DESIGNS["R1C"], {"delta": 0.15}, n_sim=15, seed=2)
    assert r1["expected"]["U"] > r0["expected"]["U"] + 0.05
    for tgt in (0.5, 0.9):
        w = RP.solve_w(cal, {}, tgt)
        assert abs(np.mean([RP.expected_T(f, RP._mix_T(f, f["pool"], w)) for f in cal]) - tgt) < 1e-3


def test_paer_shift_is_a_distribution():
    fs = fams()
    cal = RP.calibrate(_oracle_pilot(fs), [f["analysis"] for f in fs], alpha=1.0)
    c = RP.cells_for(cal[0], {"g": 1.0}, 0.0)
    for p in c["PAER"].values():
        assert abs(p.sum() - 1) < 1e-9 and (p >= 0).all()
