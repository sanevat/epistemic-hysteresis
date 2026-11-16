"""CodexHeadlessAdapter -- drive the local OpenAI Codex CLI in headless mode.

The GPT counterpart of :mod:`.headless` (Claude Code headless). Runs
``codex exec --json`` as an independent, non-persistent subprocess using the
machine's existing Codex login (ChatGPT subscription) instead of a metered
OpenAI API key. Each invocation is isolated:

* a fresh, empty temporary working directory (no ``AGENTS.md`` is discovered)
  and ``--skip-git-repo-check``;
* ``--ephemeral`` (no session files; nothing shared between agents or calls);
* ``--ignore-user-config`` and ``--ignore-rules`` (no user config, profiles,
  MCP servers or exec-policy rules leak in);
* ``--sandbox read-only`` plus every tool-bearing feature disabled
  (:data:`_DISABLED_FEATURES`) and web search off -- the experiment needs no
  tools. Any tool item that still appears in the event stream is a protocol
  violation: the call is recorded as an error, never as an answer;
* ``OPENAI_API_KEY`` / ``CODEX_API_KEY`` are **removed** from the child
  environment, so the CLI can never silently fall back to metered API billing.

The H6 system text is delivered as Codex ``developer_instructions`` (the
analogue of Claude's ``--append-system-prompt``); the prompt arrives on stdin.

Limitation recorded on every record: ``codex exec --json`` does not echo the
serving model, so ``model_version`` is the *requested* ``--model`` value and the
runner's drift guard can only check the request, not the server.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from typing import List, Optional, Tuple

from .headless import GLOBAL_BUDGET, InvocationBudget, QuotaExhausted, _is_rate_limited, _scrub
from .llm import LLMConfig, RunRecord, estimate_tokens

_DISABLED_FEATURES = (
    "shell_tool", "shell_snapshot", "apps", "plugins", "hooks", "image_generation",
    "in_app_browser", "browser_use", "browser_use_external", "computer_use",
    "sleep_tool", "skill_search", "tool_suggest", "view_image", "multi_agent",
)
_ANSWER_ITEMS = {"agent_message", "reasoning"}           # everything else is a tool / side effect
_STRIPPED_ENV = ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL")


def resolve_cli(cli_path: Optional[str] = None) -> List[str]:
    """argv prefix that runs Codex WITHOUT going through cmd.exe.

    On Windows npm installs a ``codex.CMD`` shim; cmd.exe re-parses its
    arguments, so ``<value>`` in the H6 system text becomes an input
    redirection ("The system cannot find the file specified", found in the
    first smoke attempt, 2026-11-16). The shim only runs
    ``node <prefix>/node_modules/@openai/codex/bin/codex.js``; we run that
    launcher directly with an argv list instead."""
    if cli_path:
        return [cli_path]
    found = shutil.which("codex") or "codex"
    if found.lower().endswith((".cmd", ".bat")):
        js = os.path.join(os.path.dirname(found), "node_modules", "@openai", "codex", "bin", "codex.js")
        node = shutil.which("node")
        if node and os.path.isfile(js):
            return [node, js]
    return [found]


def _toml_str(s: str) -> str:
    return json.dumps(s)          # a JSON string literal is a valid TOML basic string


class CodexHeadlessAdapter:
    provider = "codex_headless"

    def __init__(self, config: LLMConfig, budget: Optional[InvocationBudget] = None) -> None:
        if not config.model or config.model == "mock-deterministic":
            raise ValueError("codex_headless needs an explicit, pinned model id (none is guessed)")
        self.config = config
        self.budget = budget or GLOBAL_BUDGET
        self.cli = resolve_cli(config.extra.get("cli_path"))
        self.timeout_s = float(config.extra.get("timeout_s", 300))
        self.model = config.model

    # -- subprocess boundary (tests override) ------------------------------ #
    @staticmethod
    def _child_env() -> dict:
        return {k: v for k, v in os.environ.items() if k not in _STRIPPED_ENV}

    def _run(self, argv: List[str], cwd: str, prompt: str) -> Tuple[int, str, str]:
        proc = subprocess.run(argv, cwd=cwd, env=self._child_env(), input=prompt, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=self.timeout_s)
        return proc.returncode, proc.stdout, proc.stderr

    def _argv(self, cwd: str) -> List[str]:
        argv = [*self.cli, "exec", "--json", "--ephemeral", "--skip-git-repo-check",
                "--ignore-user-config", "--ignore-rules", "--sandbox", "read-only",
                "--color", "never", "-C", cwd, "--model", self.model,
                "-c", 'web_search="disabled"']
        for f in _DISABLED_FEATURES:
            argv += ["--disable", f]
        effort = self.config.extra.get("reasoning_effort")
        if effort:
            argv += ["-c", f"model_reasoning_effort={_toml_str(effort)}"]
        sys_prompt = self.config.extra.get("append_system_prompt") or self.config.extra.get("system_prompt")
        if sys_prompt:
            argv += ["-c", f"developer_instructions={_toml_str(sys_prompt)}"]
        return argv + ["-"]                               # prompt on stdin

    # ---------------------------------------------------------------------- #
    def complete(self, prompt: str, *, scenario_id: str, agent: str) -> RunRecord:
        last_err: Optional[str] = None
        for attempt in range(1, self.config.max_retries + 1):
            self.budget.charge()                          # per real subprocess attempt, before spending
            start = time.time()
            tmp = tempfile.mkdtemp(prefix="eh_codex_")
            try:
                rc, out, err = self._run(self._argv(tmp), cwd=tmp, prompt=prompt)
            except subprocess.TimeoutExpired:
                last_err = f"timeout after {self.timeout_s}s"
                time.sleep(min(2 ** (attempt - 1), 8))
                continue
            except FileNotFoundError:
                return self._err(scenario_id, agent, prompt, "codex CLI not found on PATH", attempt)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            latency = (time.time() - start) * 1000.0
            events = parse_events(out)
            failure = _failure(events)
            if rc != 0 or failure:
                last_err = f"exit {rc}: {_scrub(failure or err)[:300]}"
                if _quota_exhausted((failure or "") + err):      # not transient: never retry
                    raise QuotaExhausted(last_err)                # runner stops; conversation not logged
                time.sleep(min(5 * attempt, 30) if _is_rate_limited((failure or "") + err)
                           else min(2 ** (attempt - 1), 8))
                continue
            text, usage, tools = _summarize(events)
            if not usage:
                last_err = "no turn.completed event in CLI output"
                continue
            error = f"tool use in a no-tool study: {sorted(set(tools))}" if tools else None
            return self._record(scenario_id, agent, prompt, text, usage, latency, attempt, out, error)
        return self._err(scenario_id, agent, prompt, last_err or "unknown failure", self.config.max_retries)

    # ---------------------------------------------------------------------- #
    def _record(self, scenario_id, agent, prompt, text, usage, latency, attempt, raw, error) -> RunRecord:
        return RunRecord(
            scenario_id=scenario_id, agent=agent, provider=self.provider, model=self.model,
            temperature=self.config.temperature, seed=self.config.seed, prompt=prompt,
            output="" if error else text, attempts=attempt, error=error,
            model_version=self.model,                     # requested id; see module docstring
            input_tokens=int(usage.get("input_tokens", estimate_tokens(prompt))),
            output_tokens=int(usage.get("output_tokens", estimate_tokens(text))),
            cost_usd=0.0,                                 # subscription; not metered per call
            latency_ms=latency, parse_status="error" if error else "value",
            raw_response=_scrub(raw)[:64000])

    def _err(self, scenario_id, agent, prompt, msg, attempts) -> RunRecord:
        return RunRecord(scenario_id=scenario_id, agent=agent, provider=self.provider, model=self.model,
                         temperature=self.config.temperature, seed=self.config.seed, prompt=prompt,
                         output="", attempts=attempts, error=_scrub(msg), parse_status="error")


# --------------------------------------------------------------------------- #
def parse_events(stdout: str) -> List[dict]:
    events = []
    for line in (stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return events


def _quota_exhausted(text: str) -> bool:
    t = (text or "").lower()
    return "usage limit" in t or "purchase more credits" in t or "not logged in" in t


def _failure(events: List[dict]) -> Optional[str]:
    for e in events:
        if e.get("type") == "turn.failed":
            return str((e.get("error") or {}).get("message") or "turn.failed")
        if e.get("type") == "error":
            return str(e.get("message") or "error")
    return None


def _summarize(events: List[dict]) -> Tuple[str, dict, List[str]]:
    texts, tools, usage = [], [], {}
    for e in events:
        if e.get("type") == "item.completed":
            item = e.get("item") or {}
            kind = item.get("type") or item.get("item_type")
            if kind == "agent_message":
                texts.append(item.get("text") or "")
            elif kind not in _ANSWER_ITEMS:
                tools.append(str(kind))
        elif e.get("type") == "turn.completed":
            usage = e.get("usage") or {}
    return (texts[-1] if texts else ""), usage, tools


def codex_cli_version() -> Optional[str]:
    try:
        cli = resolve_cli()
        out = subprocess.run([*cli, "--version"], capture_output=True, text=True, timeout=10)
        v = out.stdout.strip()
        return f"{v} [{' '.join(cli)}]" if v else None
    except Exception:
        return None
