"""ClaudeHeadlessAdapter -- drive the local Claude Code CLI in headless mode.

Runs ``claude -p`` as an independent, non-persistent subprocess using the
machine's existing Claude Code login (OAuth subscription), instead of a
separately billed Anthropic API key. Each invocation is isolated:

* a fresh temporary working directory (no project ``CLAUDE.md`` is discovered);
* ``--strict-mcp-config`` (no MCP servers) and a broad ``--disallowedTools`` list
  (the experiment needs no tools);
* ``--no-session-persistence`` and no ``--continue``/``--resume`` (nothing shared
  between agents or calls);
* ``ANTHROPIC_API_KEY`` / ``ANTHROPIC_AUTH_TOKEN`` are **removed** from the child
  environment, so the CLI uses the subscription login and can never silently
  fall back to metered API billing. If the login is unavailable the call fails
  and is reported; it never switches billing modes.

``--bare`` is intentionally NOT used: it forces API-key auth and would break
subscription login.

Robustness: subprocess timeout, bounded retries with backoff for timeouts /
nonzero exits / rate limits / malformed JSON; raw CLI JSON is preserved on the
:class:`RunRecord` for independent audit; no credentials are ever logged.

A process-wide :class:`InvocationBudget` hard-caps the number of real model
calls (used to enforce the smoke-test limit).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from typing import List, Optional

from .llm import LLMConfig, RunRecord, estimate_tokens

# Built-in tools denied for the experiment (pure Q&A; no tool use required).
_DISALLOWED_TOOLS = (
    "Bash Edit Write Read Glob Grep WebFetch WebSearch NotebookEdit Task "
    "TodoWrite MultiEdit"
)


class BudgetExceeded(RuntimeError):
    pass


class QuotaExhausted(RuntimeError):
    """The provider's subscription usage limit is reached (not transient).

    Raised by an adapter INSTEAD of returning an error record, so the runner
    stops at once and the conversation is NOT logged as failed: under the
    missing-data rule a failed conversation is never re-run, whereas an
    unlogged one is simply executed after the limit resets."""


@dataclass
class InvocationBudget:
    """Process-wide hard cap on real Claude CLI model invocations."""

    limit: Optional[int] = None   # None = unlimited
    used: int = 0

    def charge(self) -> None:
        if self.limit is not None and self.used >= self.limit:
            raise BudgetExceeded(f"Claude invocation budget of {self.limit} reached")
        self.used += 1

    def reset(self, limit: Optional[int]) -> None:
        self.limit = limit
        self.used = 0


# A single process-wide budget the runner/CLI configures before a real run.
GLOBAL_BUDGET = InvocationBudget()


class ClaudeHeadlessAdapter:
    def __init__(self, config: LLMConfig, budget: Optional[InvocationBudget] = None) -> None:
        self.config = config
        self.budget = budget or GLOBAL_BUDGET
        self.cli = config.extra.get("cli_path") or shutil.which("claude") or "claude"
        self.timeout_s = float(config.extra.get("timeout_s", 120))
        self.model = config.model if config.model and config.model != "mock-deterministic" else "sonnet"

    # ------------------------------------------------------------------ #
    # subprocess boundary (overridable in tests to avoid real calls)
    # ------------------------------------------------------------------ #
    @staticmethod
    def _child_env() -> dict:
        """Child environment with API-key vars stripped, forcing OAuth login so
        the CLI can never silently switch to metered API billing."""
        return {k: v for k, v in os.environ.items()
                if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}

    def _run(self, argv: List[str], cwd: str, prompt: str) -> tuple[int, str, str]:
        # The prompt is delivered on STDIN, never as an argv element: on Windows
        # the `claude.CMD` shim mangles multi-line argv values (splitting the
        # prompt and corrupting later flags). stdin is robust cross-platform.
        env = self._child_env()
        proc = subprocess.run(
            argv, cwd=cwd, env=env, input=prompt,
            capture_output=True, text=True, timeout=self.timeout_s,
        )
        return proc.returncode, proc.stdout, proc.stderr

    def _argv(self) -> List[str]:
        argv = [
            self.cli, "-p",            # prompt arrives on stdin
            "--model", self.model,
            "--output-format", "json",
            "--strict-mcp-config",
            "--no-session-persistence",
            "--disallowedTools", _DISALLOWED_TOOLS,
            "--setting-sources", "user",  # skip project/local CLAUDE.md, hooks, memory
        ]
        sys_prompt = self.config.extra.get("append_system_prompt")
        if sys_prompt:
            argv += ["--append-system-prompt", sys_prompt]
        return argv

    # ------------------------------------------------------------------ #
    def complete(self, prompt: str, *, scenario_id: str, agent: str) -> RunRecord:
        argv = self._argv()
        last_err: Optional[str] = None
        for attempt in range(1, self.config.max_retries + 1):
            # Charge the budget per ACTUAL subprocess attempt, so the hard cap
            # counts failed calls and retries, not just logical probes.
            self.budget.charge()  # raises BudgetExceeded past the cap (before spending)
            start = time.time()
            tmp = tempfile.mkdtemp(prefix="eh_headless_")
            try:
                rc, out, err = self._run(argv, cwd=tmp, prompt=prompt)
            except subprocess.TimeoutExpired:
                last_err = f"timeout after {self.timeout_s}s"
                time.sleep(min(2 ** (attempt - 1), 8))
                continue
            except FileNotFoundError:
                return self._err_record(scenario_id, agent, prompt,
                                        "claude CLI not found on PATH", attempt)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            latency = (time.time() - start) * 1000.0

            if rc != 0:
                last_err = f"exit {rc}: {_scrub(err)[:300]}"
                if _is_rate_limited(err):
                    time.sleep(min(5 * attempt, 30))
                else:
                    time.sleep(min(2 ** (attempt - 1), 8))
                continue

            parsed = _safe_json(out)
            if parsed is None:
                last_err = "malformed JSON from CLI"
                continue
            if parsed.get("is_error") or parsed.get("api_error_status"):
                last_err = f"CLI error: {parsed.get('api_error_status') or parsed.get('subtype')}"
                if _is_rate_limited(json.dumps(parsed)):
                    time.sleep(min(5 * attempt, 30))
                    continue
                return self._from_json(scenario_id, agent, prompt, parsed, latency, attempt,
                                       error=last_err)
            return self._from_json(scenario_id, agent, prompt, parsed, latency, attempt)

        return self._err_record(scenario_id, agent, prompt,
                                last_err or "unknown failure", self.config.max_retries)

    # ------------------------------------------------------------------ #
    def _from_json(self, scenario_id, agent, prompt, parsed, latency, attempt, error=None) -> RunRecord:
        text = parsed.get("result", "") or ""
        mu = parsed.get("modelUsage") or {}
        first = next(iter(mu.values()), {}) if mu else {}
        usage = parsed.get("usage") or {}
        itok = int(first.get("inputTokens", usage.get("input_tokens", estimate_tokens(prompt))))
        otok = int(first.get("outputTokens", usage.get("output_tokens", estimate_tokens(text))))
        model_version = first.get("canonicalModel") or parsed.get("model") or self.model
        cost = float(parsed.get("total_cost_usd", first.get("costUSD", 0.0)) or 0.0)
        return RunRecord(
            scenario_id=scenario_id, agent=agent, provider="claude_headless",
            model=self.model, temperature=self.config.temperature, seed=self.config.seed,
            prompt=prompt, output=text, attempts=attempt, error=error,
            model_version=model_version, input_tokens=itok, output_tokens=otok,
            cost_usd=cost, latency_ms=latency,
            parse_status="error" if error else "value",
            raw_response=_scrub(json.dumps(parsed))[:64000],  # full payload for audit
        )

    def _err_record(self, scenario_id, agent, prompt, msg, attempts) -> RunRecord:
        return RunRecord(
            scenario_id=scenario_id, agent=agent, provider="claude_headless",
            model=self.model, temperature=self.config.temperature, seed=self.config.seed,
            prompt=prompt, output="", attempts=attempts, error=_scrub(msg),
            parse_status="error",
        )


# --------------------------------------------------------------------------- #
def _safe_json(text: str) -> Optional[dict]:
    text = (text or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # tolerate trailing/leading noise: take the last balanced {...}
        start = text.rfind("{")
        while start != -1:
            try:
                return json.loads(text[start:])
            except json.JSONDecodeError:
                start = text.rfind("{", 0, start)
        return None


def _is_rate_limited(text: str) -> bool:
    t = (text or "").lower()
    return any(s in t for s in ("rate limit", "rate_limit", "429", "overloaded", "too many requests"))


def _scrub(text: str) -> str:
    """Remove anything that looks like a credential before logging."""
    import re

    if not text:
        return text
    text = re.sub(r"sk-[A-Za-z0-9_\-]{10,}", "sk-***REDACTED***", text)
    text = re.sub(r"(Bearer|token|api[_-]?key)\s*[:=]\s*\S+", r"\1 ***REDACTED***", text, flags=re.I)
    return text
