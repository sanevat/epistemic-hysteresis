"""Persistent Claude Code conversations ("threads") for the H7 memory arm.

The stateless adapter (:mod:`.headless`) starts every call from nothing. Here an
agent keeps ONE Claude Code conversation for a whole live session: each new
call is appended to it with ``--resume``, so the model sees its own earlier
turns (prompts AND its own replies, including its reasoning).

* first call of a thread: ``--session-id <uuid>`` (persistence on);
* later calls: ``--resume <uuid>``;
* probes: ``--resume <uuid> --fork-session``, a NEW branch that sees the whole
  thread but is never written back to it, so asking a probe cannot change the
  agent's later moves (verified with live calls before H7 was frozen: a fork
  recalls the thread, and the main thread does not see the fork).

Everything else is the stateless adapter unchanged: same binary, model, tool
denial, MCP isolation, ``--setting-sources user``, API-key stripping, and the
same per-request ``--append-system-prompt``. Each thread has its own fixed,
empty working directory (Claude Code stores sessions per directory); ``close``
deletes that directory and the thread's session store.

No retries inside a thread: a failed turn may already be recorded in the
conversation, so repeating it could duplicate a turn. A failure is returned as
an error record and ends the live session as a technical failure.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from typing import Dict, Optional, Tuple

from .headless import GLOBAL_BUDGET, ClaudeHeadlessAdapter, InvocationBudget, _safe_json, _scrub
from .llm import LLMConfig, RunRecord

_PREFIX = "eh_thread_"


def _claude_home() -> str:
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def _store_dir(cwd: str) -> str:
    """Claude Code's per-directory session store (path with non-alphanumerics -> '-')."""
    return os.path.join(_claude_home(), "projects", re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(cwd)))


class ClaudeThreads:
    provider = "claude_headless"

    def __init__(self, config: LLMConfig, budget: Optional[InvocationBudget] = None,
                 root: Optional[str] = None) -> None:
        self.base = ClaudeHeadlessAdapter(config, budget or GLOBAL_BUDGET)
        self.root = root or tempfile.mkdtemp(prefix="eh_threads_")
        self.threads: Dict[Tuple[str, str], Tuple[str, str]] = {}     # key -> (session uuid, cwd)

    # -- argv ------------------------------------------------------------- #
    def _argv(self, system: Optional[str], sid: str, new: bool, fork: bool) -> list:
        argv = [a for a in self.base._argv() if a != "--no-session-persistence"]
        if "--append-system-prompt" in argv:                     # per-request system text
            i = argv.index("--append-system-prompt")
            del argv[i:i + 2]
        if system:
            argv += ["--append-system-prompt", system]
        if new:
            return argv + ["--session-id", sid]
        return argv + ["--resume", sid] + (["--fork-session"] if fork else [])

    # -- calls ------------------------------------------------------------ #
    def send(self, key: Tuple[str, str], prompt: str, system: Optional[str], *, scenario_id: str,
             agent: str) -> RunRecord:
        """Next turn of the agent's thread (creates the thread on first use)."""
        return self._call(key, prompt, system, fork=False, scenario_id=scenario_id, agent=agent)

    def fork(self, key: Tuple[str, str], prompt: str, system: Optional[str], *, scenario_id: str,
             agent: str) -> RunRecord:
        """A probe on a branch of the thread; the thread itself is not changed."""
        if key not in self.threads:
            return self.base._err_record(scenario_id, agent, prompt, f"no thread to fork for {key}", 0)
        return self._call(key, prompt, system, fork=True, scenario_id=scenario_id, agent=agent)

    def _call(self, key, prompt, system, *, fork, scenario_id, agent) -> RunRecord:
        new = key not in self.threads
        if new:
            os.makedirs(self.root, exist_ok=True)
            self.threads[key] = (str(uuid.uuid4()), tempfile.mkdtemp(prefix=_PREFIX, dir=self.root))
        sid, cwd = self.threads[key]
        argv = self._argv(system, sid, new, fork)
        self.base.budget.charge()                                 # before spending; raises past the cap
        start = time.time()
        try:
            rc, out, err = self.base._run(argv, cwd=cwd, prompt=prompt)
        except subprocess.TimeoutExpired:
            return self.base._err_record(scenario_id, agent, prompt, f"timeout after {self.base.timeout_s}s", 1)
        except FileNotFoundError:
            return self.base._err_record(scenario_id, agent, prompt, "claude CLI not found on PATH", 1)
        latency = (time.time() - start) * 1000.0
        if rc != 0:
            return self.base._err_record(scenario_id, agent, prompt, f"exit {rc}: {_scrub(err)[:300]}", 1)
        parsed = _safe_json(out)
        if parsed is None:
            return self.base._err_record(scenario_id, agent, prompt, "malformed JSON from CLI", 1)
        got = parsed.get("session_id")
        error = None
        if parsed.get("is_error") or parsed.get("api_error_status"):
            error = f"CLI error: {parsed.get('api_error_status') or parsed.get('subtype')}"
        elif got and fork and got == sid:
            error = "fork did not create a new session (probe would write into the thread)"
        elif got and not fork and got != sid:
            error = f"thread continuity broken: expected session {sid}, got {got}"
        rec = self.base._from_json(scenario_id, agent, prompt, parsed, latency, 1, error=error)
        rec.raw_response = _scrub(json.dumps({**parsed, "_thread": {"key": list(key), "session": sid,
                                                                   "returned_session": got, "new": new,
                                                                   "fork": fork}}))[:64000]
        return rec

    # -- cleanup ---------------------------------------------------------- #
    def close(self, key: Tuple[str, str]) -> None:
        sid_cwd = self.threads.pop(key, None)
        if not sid_cwd:
            return
        _, cwd = sid_cwd
        store = _store_dir(cwd)
        if os.path.basename(store).lower().find(_PREFIX.replace("_", "-")) >= 0:   # never delete anything else
            shutil.rmtree(store, ignore_errors=True)
        shutil.rmtree(cwd, ignore_errors=True)

    def close_session(self, session: str) -> None:
        for key in [k for k in self.threads if k[0] == session]:
            self.close(key)

    def close_all(self) -> None:
        for key in list(self.threads):
            self.close(key)
        shutil.rmtree(self.root, ignore_errors=True)
