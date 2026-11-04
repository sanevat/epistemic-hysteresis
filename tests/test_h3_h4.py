"""H3/H4 repair-protocol experiment: protocol extension, taxonomy, design, power, analysis."""

import hashlib
import json
from collections import Counter

import pytest

from epistemic_hysteresis.rich import runner
from epistemic_hysteresis.rich.h34_analysis import analyze, baseline_table, holm, load_families
from epistemic_hysteresis.rich.h34_design import CELL_CLASSES, budget, cell_item, schedule
from epistemic_hysteresis.rich.model import UNKNOWN, extended_probes
from epistemic_hysteresis.rich.protocol import Item, build_system, protocol_rules

FAMS = json.load(open("configs/h3_h4_items.json", encoding="utf-8"))["families"]
P = {p.key: p for p in extended_probes()}


# --------------------------------------------------------------------------- #
# Protocol extension preserves the frozen oracle
# --------------------------------------------------------------------------- #
def test_frozen_oracle_and_prompts_unchanged():
    """Digest of runs, kappas, prompts and targets over a candidate subset; the
    value was computed with the code at commit 925761c (before the extension)."""
    from epistemic_hysteresis.rich.render import render_prompt
    from epistemic_hysteresis.rich.selection import candidate_items
    H = hashlib.sha256()
    for it in candidate_items()[::6]:
        for lay in "ab":
            for src in "AB":
                for para in ("t0", "t2"):
                    x = it.with_(layout=lay, source=src, para=para)
                    s, i = build_system(x)
                    H.update(repr((len(s.runs), i, [r.kappa for r in s.runs])).encode())
                    for p in extended_probes():
                        H.update(render_prompt(x, s.runs[i].local(p.agent), p, 0).encode())
                        H.update(s.value(i, p.ops).encode())
    assert H.hexdigest() == "8ce5ca5cd3b1cda39b9167ce9e7fad3c40896d44987821c67a7bbc513a155456"


def test_ack_regimes_semantics_and_rendering():
    from epistemic_hysteresis.rich.validation import accessibility, semantic_checks
    for ack in ("none", "delivery", "mutual"):
        it = Item("x", ack=ack, reports=True, report_kind="flag")
        assert all(semantic_checks(it).values())
        acc = accessibility(it)
        assert acc["target_constant_on_cells"] and acc["rendering_injective"]
    s, i = build_system(Item("x", ack="none"))
    texts = [o.text for o in s.runs[i].local("B")]
    assert not any("replied to Agent A" in t and "received" in t and k > 2 for k, t in enumerate(texts))
    s, i = build_system(Item("x", ack="mutual"))
    assert any("Got your 'received'" in o.text for o in s.runs[i].local("B"))
    s, i = build_system(Item("x", ack="mutual", actual=(("f2", 0),)))
    assert not any("Got your 'received'" in o.text for o in s.runs[i].local("B"))
    assert any("Got your 'received'" in o.text for o in s.runs[i].local("A"))
    assert "Exception" in protocol_rules(Item("x", ack="none"))
    assert "confirms it" in protocol_rules(Item("x", ack="mutual"))
    assert "Exception" not in protocol_rules(Item("x")) and "confirms" not in protocol_rules(Item("x"))


def test_presumption_is_offline_only_and_shifts_plausibility():
    it = Item("x", reports=False, actual=(("e2", 0),))
    s0, i0 = build_system(it)
    s1, i1 = build_system(it.with_(presume=(("d2", 1),)))
    assert s0.value(i0, P["AB"].ops) == UNKNOWN          # correction or its reply lost: tie
    assert s1.value(i1, P["AB"].ops) == "BLUE"           # presuming the correction arrived resolves it
    from epistemic_hysteresis.rich.render import render_prompt
    assert render_prompt(it, s0.runs[i0].local("A"), P["AB"]) == render_prompt(
        it.with_(presume=(("d2", 1),)), s1.runs[i1].local("A"), P["AB"])


# --------------------------------------------------------------------------- #
# Taxonomy
# --------------------------------------------------------------------------- #
def test_overattribution_taxonomy_frozen_counts():
    t = json.load(open("results/h3_h4_overattribution_taxonomy.json", encoding="utf-8"))
    s = t["summary"]
    assert s["error_types"] == {"over_attribution": 257, "under_attribution": 18, "stale": 2}
    assert s["over_attribution"]["rationalizer_size"] == {"1": 257}
    assert s["over_attribution"]["rationalizers"]["d2=1"] == 138
    rep = t["baseline_reproduction"]
    assert rep["presumptive_content_delivery"]["over_attribution"]["matches"] == 255
    assert rep["recursive_pessimistic"]["over_attribution"]["matches"] == 1


def test_classify_single_error():
    from epistemic_hysteresis.rich.h3_taxonomy import classify
    r = classify(Item("x", reports=False, actual=(("e2", 0),)), "AB", "BLUE")
    assert r["error_type"] == "over_attribution" and r["tie_level"] == 1
    assert "d2=1" in r["rationalizers"] and set(r["tie_variables"]) >= {"d2", "e2"}


# --------------------------------------------------------------------------- #
# Design
# --------------------------------------------------------------------------- #
def test_frozen_families_classes_and_certificates():
    from epistemic_hysteresis.rich.h34_design import _cert, _target
    from epistemic_hysteresis.rich.protocol import TRUTH
    assert len(FAMS) == 18 and Counter(f["reports"] for f in FAMS) == {"none": 6, "value": 6, "flag": 6}
    for f in FAMS[:4]:
        for role in "AB":
            al = f["allocation"][role]
            for k in al["licD"]:
                assert _target(cell_item(f, "value", "Dp", role), k)[0] == TRUTH["t0"]
                assert _target(cell_item(f, "value", "Dm", role), k)[0] == UNKNOWN
            for k in al["licM"]:
                assert _target(cell_item(f, "value", "Mm", role), k)[0] == UNKNOWN
                assert P[k].depth == 3
            for k in al["invR"]:
                ts = {_target(cell_item(f, "retract", c, role), k) for c in ("N", "Dp", "Mp")}
                assert len(ts) == 1 and next(iter(ts))[0] == UNKNOWN
                assert _cert(cell_item(f, "retract", "N", role), k)


def test_ordering_reproducible():
    from epistemic_hysteresis.rich.h34_design import ordered_families
    assert [f["family_id"] for f in ordered_families()] == [f["family_id"] for f in FAMS]


def test_schedule_budget_and_configs():
    b = budget(schedule(FAMS, 18, 3, 8))
    assert b["invocations"] == 1224
    assert b["invocations_by_cell"]["retract:N"] == 288 and b["invocations_by_cell"]["value:Dm"] == 108
    assert budget(schedule(FAMS, 18, 2, 4))["invocations"] == 720
    main = runner.load("configs/h3_h4_claude_headless.json")
    feas = runner.load("configs/h3_h4_feasibility_claude_headless.json")
    assert runner.plan(main)["planned_invocations"] == 1224 and main.authorized_max_attempts == 1346
    assert runner.plan(feas)["planned_invocations"] == 720 and feas.authorized_max_attempts == 792
    assert main.authorization_id == "h3-h4-main" and main.expected_model == "claude-sonnet-5-5"
    convs = schedule(FAMS, 18, 3, 8)
    q = len(convs) // 4
    for k in range(4):
        assert len({c["arm"] for c in convs[k * q:(k + 1) * q]}) == 8


def test_manifest_clean_all_certified():
    m = json.load(open("results/h3_h4_manifest.json", encoding="utf-8"))
    assert m["preflight_all_ok"] and m["isolation_leaks"] == 0 and m["unique_prompts"] == 288
    assert set(m["certificates"]) <= {"CERTIFIED", "CERTIFIED_SURFACE_MATCHED"}


def test_baseline_signatures():
    bt = baseline_table({f["family_id"]: f for f in FAMS})
    sig = lambda b: (bt[b]["J_D"], bt[b]["J_M"], bt[b]["J_K"])
    assert sig("epistemic_oracle") == (1.0, 1.0, 1.0)
    assert sig("world_truth") == (0.0, 0.0, 0.0) and sig("credulous_oracle") == (0.0, 0.0, 0.0)
    assert sig("recursive_pessimistic") == (1.0, 0.0, 0.0)
    assert sig("presumptive_content_delivery") == (0.0, 0.0, 1.0)


def test_resolve_cell_item():
    from epistemic_hysteresis.rich.heldout import resolve_item
    f = FAMS[0]
    it = resolve_item(f"{f['family_id']}__value__Mm", "a", "B", "t2")
    assert it.ack == "mutual" and ("f2", 0) in it.actual and it.source == "B" and it.para == "t2"


# --------------------------------------------------------------------------- #
# Power
# --------------------------------------------------------------------------- #
def test_power_properties():
    from epistemic_hysteresis.rich.h34_power import invocations, operating
    assert invocations(18, 3, 8) == 1224 and invocations(18, 2, 4) == 720
    null = operating(18, 4, "paired", 0.03, 0.03, n_sims=200, seed=1)
    eff = operating(18, 8, "paired", 0.23, 0.03, n_sims=200, seed=2)
    assert null["p_supported"] <= 0.08 and eff["p_supported"] > 0.8


# --------------------------------------------------------------------------- #
# Analysis
# --------------------------------------------------------------------------- #
def _mock(tmp_path, policy, n=6, R=2, R3=2):
    convs = [runner.Conversation(**c) for c in schedule(FAMS, n, R, R3)]
    cfg = runner.RichConfig(name=f"h34{policy}", conversations=convs, probe_set="extended", mock_policy=policy)
    res = runner.run(cfg, str(tmp_path / policy))
    return [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")]


def test_analysis_oracle_supports_J_and_contradicts_H3(tmp_path):
    # >= 7 families are needed: the minimum exact sign-flip p with 6 is 2/64, x3 (Holm) > .05
    small = analyze(_mock(tmp_path / "s", "epistemic_oracle", n=6, R=1, R3=2), load_families(), R3=2)
    assert small["H4a_J_D_decision"].startswith("INCONCLUSIVE")
    r = analyze(_mock(tmp_path, "epistemic_oracle", n=8, R=1, R3=2), load_families(), R3=2)
    for k in ("H4a_J_D", "H4b_J_M", "H4c_J_K"):
        assert r[k]["mean"] == 1.0 and r[k + "_decision"].startswith("SUPPORTED")
    assert r["PI_Mp_minus_N"]["mean"] == 0 and r["PI_decision"].startswith("CONTRADICTED")
    c = r["H4a_J_D"]["components"]
    assert c["misses_1_minus_attrib_licensed"] == 0 and c["over_attribution_attrib_unlicensed"] == 0


def test_analysis_fixed_presumption_contradicts_J(tmp_path):
    r = analyze(_mock(tmp_path, "world_truth"), load_families(), R3=2)
    for k in ("H4a_J_D", "H4b_J_M", "H4c_J_K"):
        assert r[k]["mean"] == 0.0 and r[k + "_decision"].startswith("CONTRADICTED")
    d = r["secondary"]["decomposition"]["protocols"]
    assert d["ordinary_correction"]["share_UNKNOWN_target"] == 0


def test_analysis_ack_heuristic_signature(tmp_path):
    r = analyze(_mock(tmp_path, "recursive_pessimistic"), load_families(), R3=2)
    assert r["H4a_J_D"]["mean"] == 1.0 and r["H4b_J_M"]["mean"] == 0.0
    assert r["PI_Mp_minus_N"]["mean"] != 0          # protocol-sensitive where the oracle is not
    ag = r["secondary"]["baseline_agreement_by_class_cell"]
    assert all(v["recursive_pessimistic"] == 1.0 for v in ag.values())


def test_holm():
    assert holm({"a": 0.01, "b": 0.04, "c": 0.03}) == {"a": 0.03, "b": 0.06, "c": 0.06}


def test_j_decision_reversed_and_components():
    from epistemic_hysteresis.rich.h34_analysis import _j_decision
    neg = {"ci95_item_bootstrap": [-0.6, -0.3]}
    assert _j_decision(neg, 0.01).startswith("REVERSED")
    assert _j_decision({"ci95_item_bootstrap": [0.3, 0.6]}, 0.01).startswith("SUPPORTED")
    assert _j_decision({"ci95_item_bootstrap": [-0.1, 0.15]}, 0.5).startswith("CONTRADICTED")
    assert _j_decision({"ci95_item_bootstrap": [-0.1, 0.5]}, 0.5).startswith("INCONCLUSIVE")
