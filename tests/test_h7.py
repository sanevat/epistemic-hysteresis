"""Offline tests for H7 (memory arm). No subprocess, no model call."""

import json
import os

import pytest

from epistemic_hysteresis.agents.headless import InvocationBudget
from epistemic_hysteresis.agents.llm import LLMConfig
from epistemic_hysteresis.agents.threads import ClaudeThreads, _store_dir
from epistemic_hysteresis.rich import h7
from epistemic_hysteresis.rich import live as L

FAMS = json.load(open("configs/h6_families.json", encoding="utf-8"))
FAMS = FAMS["families"] if isinstance(FAMS, dict) else FAMS
BY = {f["family_id"]: f for f in FAMS}
DESIGN = json.load(open("configs/h6_live_design.json", encoding="utf-8"))


# ---------------------------------------------------------------- design --- #
def test_test_families_are_disjoint_from_every_h6_live_stage():
    tf = h7.test_families(FAMS, DESIGN)
    assert len(tf) == 8 and not set(tf) & (set(DESIGN["families"]) | set(DESIGN["pilot_families"]))


def test_schedule_is_paired_seeded_and_sized():
    tf = h7.test_families(FAMS, DESIGN)
    s = h7.schedule(FAMS, tf)
    assert len(s) == 8 * 3 * 2 * 2 * 2 and s == h7.schedule(FAMS, tf)
    assert len({x["session"] for x in s}) == len(s)
    units = {}
    for x in s:
        units.setdefault(x["unit"], []).append(x)
    assert all(sorted(v["arm"] for v in u) == ["M", "S"] for u in units.values())
    for u in units.values():
        a, b = ({k: v for k, v in x.items() if k not in ("arm", "session")} for x in u)
        assert a == b                                         # arms differ only in the arm
    assert [x["arm"] for x in s[:20]] != sorted(x["arm"] for x in s[:20])   # interleaved, not blocked


# --------------------------------------------------------------- threads --- #
OK = lambda sid: json.dumps({"result": "ok\nACTION: NOTHING", "session_id": sid, "modelUsage": {
    "m": {"inputTokens": 5, "outputTokens": 2, "canonicalModel": "claude-sonnet-5-5"}}})


def _threads(tmp_path, monkeypatch, fork_sid="f0rk"):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude_home"))
    cfg = LLMConfig(provider="claude_headless", model="sonnet", requires_key=False,
                    extra={"append_system_prompt": "PART-I-SYSTEM"})
    t = ClaudeThreads(cfg, budget=InvocationBudget(), root=str(tmp_path / "root"))
    calls = []

    def fake(argv, cwd, prompt):
        calls.append((argv, cwd, prompt))
        sid = argv[argv.index("--session-id") + 1] if "--session-id" in argv else argv[argv.index("--resume") + 1]
        return 0, OK(fork_sid if "--fork-session" in argv else sid), ""
    t.base._run = fake
    return t, calls


def test_thread_lifecycle_new_resume_fork(tmp_path, monkeypatch):
    t, calls = _threads(tmp_path, monkeypatch)
    k = ("sess1", "A")
    r1 = t.send(k, "p1", "ACT-SYS", scenario_id="sess1", agent="A")
    r2 = t.send(k, "p2", "ACT-SYS", scenario_id="sess1", agent="A")
    r3 = t.fork(k, "probe", "PROBE-SYS", scenario_id="sess1", agent="A")
    assert not (r1.error or r2.error or r3.error)
    (a1, c1, _), (a2, c2, _), (a3, c3, _) = calls
    sid = a1[a1.index("--session-id") + 1]
    assert "--resume" not in a1 and a2[a2.index("--resume") + 1] == sid and "--fork-session" not in a2
    assert a3[a3.index("--resume") + 1] == sid and "--fork-session" in a3
    assert c1 == c2 == c3                                     # one fixed directory per thread
    assert all("--no-session-persistence" not in a for a, _, _ in calls)
    sys_of = lambda a: [a[i + 1] for i, x in enumerate(a) if x == "--append-system-prompt"]
    assert sys_of(a1) == ["ACT-SYS"] and sys_of(a3) == ["PROBE-SYS"]   # per-request, never PART-I twice
    assert t.base.budget.used == 3


def test_fork_that_returns_the_thread_id_is_an_error(tmp_path, monkeypatch):
    t, _ = _threads(tmp_path, monkeypatch)
    t.send(("s", "A"), "p", None, scenario_id="s", agent="A")
    sid = t.threads[("s", "A")][0]
    t.base._run = lambda argv, cwd, prompt: (0, OK(sid), "")
    rec = t.fork(("s", "A"), "q", None, scenario_id="s", agent="A")
    assert rec.error and "fork" in rec.error


def test_fork_without_thread_and_failures_are_errors(tmp_path, monkeypatch):
    t, _ = _threads(tmp_path, monkeypatch)
    assert t.fork(("x", "A"), "q", None, scenario_id="x", agent="A").error
    t.base._run = lambda argv, cwd, prompt: (1, "", "boom")
    assert t.send(("y", "A"), "p", None, scenario_id="y", agent="A").error.startswith("exit 1")


def test_close_removes_only_the_thread_store(tmp_path, monkeypatch):
    t, _ = _threads(tmp_path, monkeypatch)
    t.send(("s", "A"), "p", None, scenario_id="s", agent="A")
    _, cwd = t.threads[("s", "A")]
    store = _store_dir(cwd)
    os.makedirs(store)
    other = os.path.join(os.path.dirname(store), "C--some-real-project")
    os.makedirs(other)
    t.close_session("s")
    assert not os.path.exists(store) and not os.path.exists(cwd) and os.path.exists(other)


# ------------------------------------------------------ arms through live --- #
class FakeThreads:
    def __init__(self):
        self.log = []

    def send(self, key, prompt, system, *, scenario_id, agent):
        self.log.append(("send", key, prompt, system))
        return self._rule(key, prompt)

    def fork(self, key, prompt, system, *, scenario_id, agent):
        self.log.append(("fork", key, prompt, system))
        return L._Out("ANSWER: UNKNOWN")

    def close_session(self, s):
        self.log.append(("close", s))

    def close_all(self):
        self.log.append(("close_all",))

    def _rule(self, key, prompt):
        return self.actor(*self.pending.pop(0))


def test_arms_send_identical_prompts_and_memory_uses_threads(tmp_path):
    fam = DESIGN["pilot_families"][0]
    sch = [s for s in h7.schedule(FAMS, [fam], replicates=1) if s["cell"] == "value:Mm" and s["source"] == "A"]
    assert len(sch) == 2
    rule = L.mock_actor()
    ft = FakeThreads()
    pending = []
    ft.pending, ft.actor = pending, lambda *a: rule(*a)

    def s_act(model, agent, prompt, session, prefix, item):
        return rule(model, agent, prompt, session, prefix, item)

    def s_probe(model, agent, prompt, session):
        return L._Out("ANSWER: UNKNOWN")
    act, probe, finish = h7.arm_actors({s["session"]: s["arm"] for s in sch}, (s_act, s_probe), {"claude": ft},
                                       "ACT", "PROBE")

    def act2(model, agent, prompt, session, prefix=None, item=None):
        if h7_arm[session] == "M":
            pending.append((model, agent, prompt, session, prefix, item))
        return act(model, agent, prompt, session, prefix, item)
    h7_arm = {s["session"]: s["arm"] for s in sch}
    res = L.run_live(sch, FAMS, str(tmp_path / "h7"), act2, probe)
    finish()
    rows = [json.loads(l) for l in open(res["sessions.jsonl"], encoding="utf-8")]
    assert all(r["compliant"] for r in rows) and {r["arm"] for r in rows} == {"S", "M"}
    by_arm = {r["arm"]: r for r in rows}
    assert [s["prompt_sha256"] for s in by_arm["S"]["steps"]] == [s["prompt_sha256"] for s in by_arm["M"]["steps"]]
    assert [p["prompt_sha256"] for p in by_arm["S"]["probes"]] == [p["prompt_sha256"] for p in by_arm["M"]["probes"]]
    sends = [x for x in ft.log if x[0] == "send"]
    forks = [x for x in ft.log if x[0] == "fork"]
    assert len(sends) == len(by_arm["M"]["steps"]) and len(forks) == len(by_arm["M"]["probes"]) == 4
    assert all(x[3] == "ACT" for x in sends) and all(x[3] == "PROBE" for x in forks)
    assert ft.log[-1] == ("close_all",)


# -------------------------------------------------------------- analysis --- #
def _sess(fam, arm, cell, src, rep, rec_ans, target, stale="WRONG", compliant=True, tech=None):
    return {"family": fam, "arm": arm, "cell": f"value:{cell}", "source": src, "replicate": rep,
            "unit": f"{fam}{cell}{src}{rep}", "stale": stale, "compliant": compliant, "technical_failure": tech,
            "probes": [{"role": "recipient", "method": m, "answer": rec_ans, "target": target, "parse_status": "value"}
                       for m in ("S0", "PAER")] +
                      [{"role": "source", "method": m, "answer": "T", "target": "T", "parse_status": "value"}
                       for m in ("S0", "PAER")]}


def _synthetic(memory_fixes: bool):
    out = []
    for f in range(8):
        for src in "AB":
            for rep in range(2):
                for cell, target in (("Mp", "T"), ("Mm", "UNKNOWN"), ("Me", "UNKNOWN")):
                    s_ans = "T"                                          # stateless: over-attributes
                    m_ans = target if (memory_fixes and cell != "Mp") else s_ans
                    out.append(_sess(f"F{f}", "S", cell, src, rep, s_ans, target))
                    out.append(_sess(f"F{f}", "M", cell, src, rep, m_ans, target))
    return out


def test_analysis_detects_a_memory_benefit_and_a_null():
    res = h7.analyze(_synthetic(True))["H7a_primary_recipient_depth3"]["S0"]
    assert res["mean_M_minus_S"] == pytest.approx(0.5) and res["decision"] == "SUPPORTED_MEMORY_HELPS"
    assert res["p_two_sided"] == pytest.approx(2 / 256)
    null = h7.analyze(_synthetic(False))["H7a_primary_recipient_depth3"]["S0"]
    assert null["mean_M_minus_S"] == 0 and null["decision"] == "CONTRADICTED"


def test_noncompliance_scores_zero_and_technical_failures_are_excluded():
    rows = _synthetic(False)
    rows[1] = {**rows[1], "compliant": False}
    rows[3] = {**rows[3], "technical_failure": "exit 1"}
    ba = h7.family_ba(rows)
    assert ba["F0"]["M"] < ba["F0"]["S"]


def test_stale_and_holm():
    rows = [_sess("F0", arm, c, "A", 0, "WRONG" if arm == "M" else "UNKNOWN", "UNKNOWN") for arm in "SM"
            for c in ("Mp", "Mm", "Me")]
    ba = h7.family_ba(rows, fn=h7._stale)
    assert ba["F0"]["M"] == 1.0 and ba["F0"]["S"] == 0.0
    assert h7.holm([0.01, 0.04]) == [0.02, 0.04] and h7.holm([None, 0.03]) == [None, 0.03]
