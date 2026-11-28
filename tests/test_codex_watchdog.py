"""Codex watchdog: policy on a fake process table, and an end-to-end Windows test
that reproduces the H6 Part II pipe hang with harmless python processes (no
model call)."""

import json
import subprocess
import sys
import textwrap
import time

import pytest

from epistemic_hysteresis.agents.codex_watchdog import JsonlLog, Proc, Watchdog


class FakeTable:
    def __init__(self, procs):
        self.procs = {p.pid: p for p in procs}
        self.terminated = []

    def snapshot(self):
        return dict(self.procs)

    def terminate(self, p):
        cur = self.procs.get(p.pid)
        if cur is None:
            return "gone"
        if cur.created != p.created:
            return "pid-reused"
        self.terminated.append(p.pid)
        del self.procs[p.pid]
        return "terminated"


class Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def make(procs, t0=1000.0, **kw):
    table, clock = FakeTable(procs), Clock(t0)
    wd = Watchdog(table, 10, kill_after_s=kw.pop("kill_after_s", 420), clock=clock,
                  min_timeout_s=300, **kw)
    return table, clock, wd


ROOT = Proc(10, 1, "python.exe", 900.0)


def test_kill_after_must_exceed_adapter_timeout():
    with pytest.raises(ValueError):
        Watchdog(FakeTable([ROOT]), 10, kill_after_s=300, min_timeout_s=300)


def test_only_stale_descendants_of_root_are_killed():
    node = Proc(20, 10, "node.exe", 1001.0)
    codex = Proc(21, 20, "codex.exe", 1001.5)
    foreign = Proc(30, 5, "codex.exe", 1001.0)            # an unrelated interactive Codex session
    table, clock, wd = make([ROOT, node, codex, foreign])
    clock.t = 1100
    assert wd.poll() and table.terminated == []            # young: untouched
    clock.t = 1500
    wd.poll()
    assert sorted(table.terminated) == [20, 21]            # whole stalled call, leaves first
    assert table.terminated[0] == 21
    assert 30 in table.procs                               # foreign process never touched
    assert wd.kills == 1 and wd.log.events[-1]["event"] == "kill"


def test_orphaned_grandchild_is_still_killed():
    """The adapter kills node at its timeout; the codex.exe grandchild survives
    with a dead parent and holds the pipe -- exactly the H6 hang."""
    node = Proc(20, 10, "node.exe", 1001.0)
    codex = Proc(21, 20, "codex.exe", 1001.5)
    table, clock, wd = make([ROOT, node, codex])
    clock.t = 1010
    wd.poll()                                              # both registered while chain intact
    del table.procs[20]                                    # adapter timeout killed node
    clock.t = 1500
    wd.poll()
    assert table.terminated == [21]


def test_preexisting_processes_and_pid_reuse_are_safe():
    old = Proc(20, 10, "node.exe", 500.0)                  # older than the watchdog: never tracked
    table, clock, wd = make([ROOT, old])
    clock.t = 2000
    wd.poll()
    assert table.terminated == []
    new = Proc(22, 10, "codex.exe", 1001.0)
    table.procs[22] = new
    clock.t = 1010
    wd.poll()
    table.procs[22] = Proc(22, 10, "codex.exe", 1400.0)    # pid reused by a new process
    clock.t = 1500
    wd.poll()
    assert table.terminated == []                          # the young reused pid is not stale


def test_names_filter_and_dry_run():
    other = Proc(20, 10, "notepad.exe", 1001.0)
    node = Proc(21, 10, "node.exe", 1001.0)
    table, clock, wd = make([ROOT, other, node], dry_run=True)
    clock.t = 1500
    wd.poll()
    assert table.terminated == []
    ev = wd.log.events[-1]
    assert ev["event"] == "kill" and ev["dry_run"] and [p["pid"] for p in ev["processes"]] == [21]


def test_kill_budget_is_bounded():
    procs = [ROOT] + [Proc(20 + i, 10, "node.exe", 1001.0 + i) for i in range(3)]
    table, clock, wd = make(procs, max_kills=2)
    clock.t = 1500
    wd.poll()
    wd.poll()
    assert len(table.terminated) == 2
    assert sum(e["event"] == "kill_budget_exhausted" for e in wd.log.events) == 1


def test_exits_when_root_exits_and_log_is_jsonl(tmp_path):
    log = tmp_path / "wd.jsonl"
    table, clock = FakeTable([ROOT]), Clock(1000.0)
    wd = Watchdog(table, 10, kill_after_s=420, clock=clock, min_timeout_s=300, log=JsonlLog(str(log)))
    assert wd.poll()
    del table.procs[10]
    assert wd.poll() is False
    evs = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()]
    assert [e["event"] for e in evs] == ["start", "root_exit"]


def test_missing_root_is_an_error():
    with pytest.raises(ProcessLookupError):
        Watchdog(FakeTable([]), 10, min_timeout_s=0)


# --------------------------------------------------------------------------- #
FAKE_CLI = textwrap.dedent("""
    import json, subprocess, sys, time, pathlib
    state = pathlib.Path(sys.argv[1])
    sys.stdin.read()
    n = int(state.read_text()) if state.exists() else 0
    state.write_text(str(n + 1))
    if n == 0:   # stall: a grandchild inherits stdout and holds the pipe open
        subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
        time.sleep(120)
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "ANSWER: TRUE"}}))
    print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 5, "output_tokens": 3}}))
""")


@pytest.mark.skipif(sys.platform != "win32", reason="reproduces the Windows pipe hang")
def test_end_to_end_hang_is_released_without_duplicate_calls(tmp_path):
    """Real CodexHeadlessAdapter + fake CLI (python, no model): attempt 1 hangs in
    subprocess.run after its timeout; the watchdog kills the orphan; the adapter's
    own bounded retry answers; exactly 2 attempts are charged, one record returned."""
    import threading

    from epistemic_hysteresis.agents.codex_headless import CodexHeadlessAdapter
    from epistemic_hysteresis.agents.codex_watchdog import WindowsProcessTable
    from epistemic_hysteresis.agents.headless import InvocationBudget
    from epistemic_hysteresis.agents.llm import LLMConfig

    fake = tmp_path / "fake_codex.py"
    fake.write_text(FAKE_CLI, encoding="utf-8")
    state = tmp_path / "state.txt"
    budget = InvocationBudget(limit=5)
    ad = CodexHeadlessAdapter(LLMConfig(provider="codex_headless", model="fake-model", max_retries=2,
                                        extra={"timeout_s": 2}), budget=budget)
    ad.cli = [sys.executable, str(fake), str(state)]
    ad._argv = lambda cwd: [*ad.cli]                       # fake CLI ignores codex flags

    log = tmp_path / "wd.jsonl"
    import os
    wd = Watchdog(WindowsProcessTable(), os.getpid(), kill_after_s=5, names=("python.exe",),
                  min_timeout_s=2, log=JsonlLog(str(log)))
    stop = threading.Event()

    def loop():
        while not stop.is_set():
            wd.poll()
            time.sleep(0.5)

    th = threading.Thread(target=loop, daemon=True)
    th.start()
    t0 = time.time()
    try:
        rec = ad.complete("prompt", scenario_id="s", agent="A")
    finally:
        stop.set()
        th.join(5)
    assert time.time() - t0 < 60
    assert rec.error is None and "ANSWER: TRUE" in rec.output
    assert rec.attempts == 2 and budget.used == 2          # one retry, no duplicate answer
    assert int(state.read_text()) == 2                     # the CLI ran exactly twice
    kills = [e for e in wd.log.events if e["event"] == "kill"]
    assert len(kills) == 1
    assert all(p["result"] == "terminated" for p in kills[0]["processes"])
