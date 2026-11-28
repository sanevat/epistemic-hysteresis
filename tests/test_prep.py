"""Tests for the experiment-preparation milestone"""

import pytest

from epistemic_hysteresis.scenarios.families import families
from epistemic_hysteresis.scenarios.library import by_id
from epistemic_hysteresis.scenarios import replay


@pytest.mark.parametrize("spec", families(), ids=lambda s: s.id)
def test_family_matches_hand_verified(spec):
    orc = spec.oracle()
    ans = spec.queries().answers(orc)
    for k, v in spec.expected.items():
        assert str(ans[k]) == v, f"{spec.id}:{k}"


def test_families_registered_in_library():
    ids = set(by_id())
    assert {"F1_conflicting_sources", "F3_dependent_claims_cascade", "F4_depth3_foil"} <= ids


def test_delayed_correction_equivalent_to_immediate():
    """F2a (immediate) and F2b (delayed) are oracle-equivalent"""
    s = by_id()
    assert replay.oracle_equivalent(s["F2a_immediate_public_correction"],
                                    s["F2b_delayed_public_correction"])


def test_dependent_claim_cascade_unwinds():
    """F3"""
    spec = by_id()["F3_dependent_claims_cascade"]
    orc = spec.oracle()
    from epistemic_hysteresis.formal.language import UNKNOWN
    assert orc.value(("A",), "action") is UNKNOWN
    assert orc.value(("A", "B"), "action") is UNKNOWN
    # and the sensor belief it rested on is also undermined
    assert orc.value(("A", "B"), "sensor") is UNKNOWN


def test_depth3_foil_dissociates_orders():
    """F4"""
    orc = by_id()["F4_depth3_foil"].oracle()
    assert orc.value(("A",), "room") != orc.value(("A", "B"), "room")


def test_shortcut_most_recent_message_fails_on_foil():
    """A 'most recent asserted value' heuristic gives the wrong higher-order answer"""
    orc = by_id()["F4_depth3_foil"].oracle()
    assert str(orc.value(("A",), "room")) == "ROOM_B"  # not the last asserted ROOM_A


def test_relabel_preserves_projection():
    spec = by_id()["C1_misinformation_then_correction"]
    vmap = {"loc": "folder"}
    valmap = {"RED": "LEFT", "BLUE": "RIGHT"}
    rel = replay.relabel(spec, vmap, valmap)
    assert rel.query_variable == "folder"
    assert replay.projection_isomorphic(spec, rel, valmap)


def test_stageA_budget_within_60():
    from epistemic_hysteresis.crossmodel.budget import estimate_invocations
    est = estimate_invocations(n_scenarios=6, n_pairs=1, n_trials=1, depth=3,
                               freeform_scenarios=1, freeform_turns=8, max_retries=2)
    assert est.scripted_probe_calls == 36
    assert est.total_with_retries <= 60


def test_power_monotone_in_n():
    from epistemic_hysteresis.crossmodel.power import estimate_power
    lo = estimate_power(n_conversations=10, effect=0.2, n_sims=300, seed=1).power
    hi = estimate_power(n_conversations=60, effect=0.2, n_sims=300, seed=1).power
    assert hi > lo  # more conversations -> more power
    assert 0.0 <= lo <= 1.0 and 0.0 <= hi <= 1.0


def test_check_all_scenarios_pass():
    """eh check equivalent"""
    from epistemic_hysteresis.scenarios.library import all_scenarios
    for spec in all_scenarios():
        ans = spec.queries().answers(spec.oracle())
        for k, v in spec.expected.items():
            assert str(ans[k]) == v, f"{spec.id}:{k}"
