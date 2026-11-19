"""Offline tests of the H6 Part II (Stage II-B) preparation: resume runner,
shared watcher, addendum analyses. No model is called."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from epistemic_hysteresis.agents.headless import QuotaExhausted   # noqa: E402
from epistemic_hysteresis.rich import h6_part2_addendum as ADD     # noqa: E402
from epistemic_hysteresis.rich import live as L                    # noqa: E402
from epistemic_hysteresis.rich import runner as R                  # noqa: E402
from epistemic_hysteresis.rich.h6_analysis import analyze_live, load_jsonl   # noqa: E402

import h6_part2_run as RUN                                          # noqa: E402


def _fams_sched():
    fams = json.loads((ROOT / "configs/h6_families.json").read_text(encoding="utf-8"))["families"]
    sch = json.loads((ROOT / "configs/h6_live_schedule_k2.json").read_text(encoding="utf-8"))
    return fams, sch


def test_schedule_file_is_up_to_date():
    import h6_part2_prepare as PREP
    assert PREP.main(["--check"]) == 0


def test_resume_starts_after_logged_sessions_and_refuses_gaps(tmp_path):
    fams, sch = _fams_sched()
    S = sch["sessions"][:6]
    ledger = str(tmp_path / "ledger.jsonl")
    pre = str(tmp_path / "s1")
    R._ledger_append(ledger, {"event": "start", "authorization_id": "x", "prefix": pre, "conversations": []})
    Path(f"{pre}_sessions.jsonl").write_text(
        "".join(json.dumps({"conversation": s["session"], "complete": True}) + "\n" for s in S[:2]), encoding="utf-8")
    # a session killed mid-way: logged calls, no session row -> counted as logged, never re-run
    Path(f"{pre}_raw.jsonl").write_text(json.dumps({"conversation": S[2]["session"], "attempts": 1}) + "\n",
                                        encoding="utf-8")
    start, todo = RUN.remaining(S, ledger, "x")
    assert start == 3 and [t["session"] for t in todo] == [s["session"] for s in S[3:]]
    Path(f"{pre}_raw.jsonl").write_text(json.dumps({"conversation": S[4]["session"], "attempts": 1}) + "\n",
                                        encoding="utf-8")
    with pytest.raises(RuntimeError):
        RUN.remaining(S, ledger, "x")


def test_watcher_streak_is_shared_by_moves_and_probes():
    streak = [0]
    bad = lambda *a, **k: L._Out("", error="exit 1: ")
    a, p = RUN.watched(bad, 3, streak), RUN.watched(bad, 3, streak)
    a()
    p()
    with pytest.raises(QuotaExhausted):
        a()
    good = RUN.watched(lambda *x, **k: L._Out("ACTION: NOTHING"), 3, streak)
    good()
    assert streak[0] == 0


def _mock_run(tmp_path, answer):
    fams, sch = _fams_sched()

    def probe(model, agent, prompt, session):
        return L._Out("ANSWER: " + answer(model, agent, prompt, session))
    res = L.run_live(sch["sessions"], fams, str(tmp_path / "m"), L.mock_actor(), probe)
    return load_jsonl([res["sessions.jsonl"]])


def test_addendum_partner_effect_detects_a_partner_dependent_recipient(tmp_path):
    # Claude as recipient over-attributes (answers the true value) only with a GPT source
    rows = _mock_run(tmp_path, lambda m, a, p, s: "UNKNOWN")
    for r in rows:
        src, rcp = ADD.roles(r)
        for p in r["probes"]:
            if p["role"] == "recipient" and rcp == "claude" and src == "gpt_astra" and p["target"] == "UNKNOWN":
                p["answer"] = "TRUE_VALUE"
    ad = ADD.analyze(rows)
    pe = ad["S0"]["A_directional_partner_effects"]
    assert pe["partner_effect_on_recipient_claude"]["mean"] == pytest.approx(-0.5)
    assert pe["partner_effect_on_recipient_gpt_astra"]["mean"] == pytest.approx(0.0)
    assert pe["partner_effect_on_recipient_claude"]["p_holm"] < 0.05
    fr = analyze_live(rows)
    assert fr["H6p_pair_type_effect_S0"]["mean"] == pytest.approx(-0.25)


def test_addendum_null_when_answers_ignore_the_partner(tmp_path):
    rows = _mock_run(tmp_path, lambda m, a, p, s: "UNKNOWN")
    ad = ADD.analyze(rows)
    for fam in ("A_directional_partner_effects", "B_pair_type_on_over_attribution", "C_pair_type_on_recovery"):
        for v in ad["S0"][fam].values():
            assert v["mean"] == pytest.approx(0.0)
    e = ad["S0"]["episode_level_sensitivity"]
    assert e["diff"] == pytest.approx(0.0) and e["n_sessions"] == 288


def test_roles_follow_the_source_position():
    s = {"model_A": "claude", "model_B": "gpt_astra", "source": "B"}
    assert ADD.roles(s) == ("gpt_astra", "claude")
