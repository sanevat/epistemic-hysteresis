"""Offline tests for the Codex (GPT) headless adapter. No subprocess, no network."""

import json

import pytest

from epistemic_hysteresis.agents.codex_headless import CodexHeadlessAdapter
from epistemic_hysteresis.agents.headless import BudgetExceeded, InvocationBudget
from epistemic_hysteresis.agents.llm import LLMConfig
from epistemic_hysteresis.agents.providers import adapter_for


def _jsonl(*events):
    return "\n".join(json.dumps(e) for e in events) + "\n"


OK = _jsonl({"type": "thread.started", "thread_id": "t1"}, {"type": "turn.started"},
            {"type": "item.completed", "item": {"id": "i0", "type": "reasoning", "text": "think"}},
            {"type": "item.completed", "item": {"id": "i1", "type": "agent_message", "text": "x\nANSWER: 3"}},
            {"type": "turn.completed", "usage": {"input_tokens": 120, "cached_input_tokens": 0, "output_tokens": 40}})


def _adapter(outputs, budget=None, **extra):
    cfg = LLMConfig(provider="codex_headless", model="gpt-pinned", requires_key=False, max_retries=2,
                    extra={"append_system_prompt": "SYS 'q' \"dq\"", **extra})
    a = CodexHeadlessAdapter(cfg, budget=budget or InvocationBudget())
    calls = []

    def fake(argv, cwd, prompt):
        calls.append((argv, cwd, prompt))
        return outputs[min(len(calls) - 1, len(outputs) - 1)]

    a._run = fake
    return a, calls


def test_dispatch_and_requires_pinned_model():
    cfg = LLMConfig(provider="codex_headless", model="gpt-pinned", requires_key=False)
    assert isinstance(adapter_for(cfg), CodexHeadlessAdapter)
    with pytest.raises(ValueError):
        CodexHeadlessAdapter(LLMConfig(provider="codex_headless", requires_key=False))


def test_success_parses_answer_usage_and_isolation_flags():
    a, calls = _adapter([(0, OK, "")], reasoning_effort="high")
    rec = a.complete("PROMPT", scenario_id="s", agent="A")
    assert rec.error is None and rec.output.endswith("ANSWER: 3")
    assert (rec.input_tokens, rec.output_tokens, rec.cost_usd) == (120, 40, 0.0)
    argv, cwd, prompt = calls[0]
    assert prompt == "PROMPT" and argv[-1] == "-" and "PROMPT" not in argv
    for flag in ("--json", "--ephemeral", "--skip-git-repo-check", "--ignore-user-config", "--ignore-rules"):
        assert flag in argv
    assert argv[argv.index("--sandbox") + 1] == "read-only" and argv[argv.index("-C") + 1] == cwd
    assert "shell_tool" in argv and 'web_search="disabled"' in argv
    assert 'model_reasoning_effort="high"' in argv
    assert 'developer_instructions="SYS \'q\' \\"dq\\""' in argv


def test_tool_use_is_an_error_not_an_answer():
    out = _jsonl({"type": "item.completed", "item": {"type": "command_execution", "command": "ls"}},
                 {"type": "item.completed", "item": {"type": "agent_message", "text": "ANSWER: 1"}},
                 {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}})
    a, _ = _adapter([(0, out, "")])
    rec = a.complete("p", scenario_id="s", agent="A")
    assert rec.output == "" and "command_execution" in rec.error and rec.parse_status == "error"


def test_failures_retry_then_error_and_charge_budget():
    bad = _jsonl({"type": "turn.failed", "error": {"message": "boom"}})
    budget = InvocationBudget(limit=10)
    a, calls = _adapter([(0, bad, ""), (1, "", "nope")], budget=budget)
    a_sleep = __import__("time").sleep
    __import__("time").sleep = lambda s: None
    try:
        rec = a.complete("p", scenario_id="s", agent="A")
    finally:
        __import__("time").sleep = a_sleep
    assert rec.error and len(calls) == 2 and budget.used == 2


def test_usage_limit_is_not_retried():
    a, calls = _adapter([(1, "", "You've hit your usage limit. Upgrade to Pro ... try again at Nov 18th")])
    rec = a.complete("p", scenario_id="s", agent="A")
    assert "usage limit" in rec.error and len(calls) == 1


def test_budget_cap_blocks_before_spending():
    a, calls = _adapter([(0, OK, "")], budget=InvocationBudget(limit=0))
    with pytest.raises(BudgetExceeded):
        a.complete("p", scenario_id="s", agent="A")
    assert calls == []


def test_child_env_strips_api_keys(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-should-not-leak-000000")
    monkeypatch.setenv("CODEX_API_KEY", "x")
    env = CodexHeadlessAdapter._child_env()
    assert "OPENAI_API_KEY" not in env and "CODEX_API_KEY" not in env
