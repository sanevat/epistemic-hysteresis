"""Offline tests for H8-F (failure analysis), PAER v2 (proposed) and the H8-V design. No model call."""

import hashlib
import json
from pathlib import Path

import pytest

from epistemic_hysteresis.rich import h8f_coding as C
from epistemic_hysteresis.rich import h8f_oracle as O
from epistemic_hysteresis.rich import paer_v2, paer_v11
from epistemic_hysteresis.rich.h8_design import _P, CELLS, cell_item, load_families, probe_key
from epistemic_hysteresis.rich.protocol import DOMAINS, TRUTH, WRONG, build_system

ROOT = Path(__file__).resolve().parents[1]


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_frozen_sources_and_manifests_untouched():
    h8 = json.loads((ROOT / "results/h8_manifest.json").read_text(encoding="utf-8"))
    for p, h in {**h8["config_sha256"], **h8["code_sha256"]}.items():
        assert sha(p) == h, p
    r = json.loads((ROOT / "results/h8r_manifest.json").read_text(encoding="utf-8"))
    for p, h in {**r["config_sha256"], **r["code_sha256"]}.items():
        assert sha(p) == h, p


@pytest.mark.parametrize("fam_idx", [0, 7])
def test_independent_oracle_matches_frozen_on_main_and_foil(fam_idx):
    fam = load_families()[fam_idx]
    para = fam["paraphrase"]
    for source in "AB":
        for d in (3, 5):
            M = O.Model(O.Spec(reports=fam["reports"], chain=O.DEPTH_CHAIN[d]))
            for c in CELLS:
                it = cell_item(fam, d, c, source, para, "a" if not fam["pad"][source][str(d)] else
                               f"a{fam['pad'][source][str(d)]}")
                S, i = build_system(it)
                j = O.actual_world(M, fam["background"], d, c)
                for key in (probe_key(d, source), probe_key(d, source)[:-1]):
                    mine = O.to_surface(M.value(j, O.role_chain(key, source)), TRUTH[para], WRONG[para], DOMAINS[para])
                    assert mine == S.value(i, tuple(("B", a) for a in key))


def test_depth5_ladder_moves_doubt_one_link_per_level():
    fam = next(f for f in load_families() if f["reports"] == "none")
    M = O.Model(O.Spec(reports="none", chain=3))
    i = O.actual_world(M, fam["background"], 5, "m")
    tr = M.trace(i, O.role_chain(probe_key(5, "A"), "A"), O.TRUE)
    lost = [[x for x in t["witness"] if x not in ("misreading", "m1")] for t in tr[:4]]
    assert lost == [["conf2"], ["conf1"], ["reply_corr"], ["corr"]]


def test_coder_examples():
    dismiss = ("Either my \"Got your confirmation\" was lost or A's final message was lost, which is one failure "
               "either way. This doesn't change the lane value.\n\nANSWER: RAVEN")
    assert C.code(dismiss, "RAVEN")["code"] == "F_loss_inferred_not_propagated"
    zero = "The simplest explanation has no lost messages, so every level is RAVEN.\n\nANSWER: RAVEN"
    assert C.code(zero, "RAVEN")["code"] == "F_no_loss_inferred"
    shift = ("Either my reply or the confirmation was lost. In that history B cannot tell whether I received the "
             "correction, but B would still believe it.\n\nANSWER: RAVEN")
    assert C.code(shift, "RAVEN")["code"] == "F_partial_propagation"
    assert C.code("... so the answer is UNKNOWN.\n\nANSWER: UNKNOWN", "UNKNOWN")["code"] == "C_correct"


def _items(fam, d, source):
    para = fam["paraphrase"]
    pad = fam["pad"][source][str(d)]
    lay = "a" if not pad else f"a{pad}"
    return {c: cell_item(fam, d, c, source, para, lay) for c in CELLS}


def test_paer2_keeps_v11_prefix_is_cell_invariant_and_leaks_nothing():
    for fam in load_families()[:4]:
        para = fam["paraphrase"]
        for source in "AB":
            for d in (3, 5):
                key = probe_key(d, source)
                p = _P[key]
                blocks = {}
                for c, it in _items(fam, d, source).items():
                    S, i = build_system(it)
                    local = S.runs[i].local(p.agent)
                    v11 = paer_v11.render_method("PAER11", it, local, p)
                    v2 = paer_v2.render_method("PAER2", it, local, p)
                    rec = paer_v2.rec_block(it, p)
                    assert v2.replace("\n" + rec, "", 1) == v11          # v1.1 untouched inside v2
                    blocks[c] = rec
                    for v in DOMAINS[para]:
                        assert v not in rec                              # no value of the domain
                    assert paer_v2.render_method("REC", it, local, p).count("Provenance ledger") == 0
                assert blocks["p"] == blocks["m"]                        # same text in both cells
                assert blocks["p"].count("Level ") == d


def test_h8v_frozen_budget_families_and_vocabulary():
    from epistemic_hysteresis.rich import h8v_design as V
    man = json.loads((ROOT / "results/h8v_manifest.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "configs/h8v_claude.json").read_text(encoding="utf-8"))
    b = V.budget(cfg["conversations"])
    assert b["invocations"] == 1428 and b["authorized_max_attempts"] == 1571 == cfg["authorized_max_attempts"]
    assert man["n_prompts"] == 1428 and man["preflight_all_ok"]
    used = {f["structure"] for f in load_families()}
    fams = json.loads((ROOT / "configs/h8v_families.json").read_text(encoding="utf-8"))["families"]
    assert sum(f["kind"] == "contrast" for f in fams) == 36 and sum(f["kind"] == "control" for f in fams) == 12
    assert not {f["structure"] for f in fams} & used                    # no H8 / H8-R structure reused
    assert {f["paraphrase"] for f in fams} == set(V.NEW_SURFACES)
    for p, h in {**man["config_sha256"], **man["code_sha256"]}.items():
        assert sha(p) == h, p


def test_h8v_hook_is_additive_and_trivial_strategies_fail_guardrails():
    """With the hook installed, earlier prompts are unchanged (spot check on H8-R prompts), and the
    frozen analysis rejects always-value, always-UNKNOWN and the counting shortcut."""
    from epistemic_hysteresis.rich import h8v_analysis as A
    from epistemic_hysteresis.rich import h8v_runner, runner
    h8v_runner.install(str(ROOT / "configs/h8v_families.json"))
    r = json.loads((ROOT / "results/h8r_manifest.json").read_text(encoding="utf-8"))
    cfg = runner.load(str(ROOT / "configs/h8r_claude.json"))
    sub = cfg.model_copy(update={"conversations": cfg.conversations[:20]})
    pf = runner.preflight(sub)
    import re
    K = lambda cid: re.sub(r"__r\d+__", "__", cid)
    frozen = {(K(x["conversation"]), x["probe"]): x["sha256"] for x in r["prompts"]}
    for c in pf["conversations"]:
        for p in c["probes"]:
            assert frozen[(K(c["conversation"]), p["probe"])] == p["prompt_sha256"]
    from epistemic_hysteresis.rich.h8v_strategies import strategy_sessions
    for name in ("always_value", "always_unknown", "missing_link_unknown", "depth_counting"):
        res = A.analyze(strategy_sessions(name))
        assert res["headline"].startswith("no repair claim"), name
    assert A.analyze(strategy_sessions("oracle_v2_only"))["headline"].startswith("PAER v2 repairs")
