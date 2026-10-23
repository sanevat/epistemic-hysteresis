"""Unit tests for ClaudeHeadlessAdapter (no real CLI calls).

The subprocess boundary ``_run`` is monkeypatched so these tests exercise
parsing, error handling, retries, budget enforcement, credential stripping, and
information isolation deterministically and offline.
"""

import subprocess

import pytest

from epistemic_hysteresis.agents.headless import (
    BudgetExceeded,
    ClaudeHeadlessAdapter,
    InvocationBudget,
    _scrub,
)
from epistemic_hysteresis.agents.llm import LLMConfig, make_adapter

_GOOD_JSON = (
    '{"result":"The document is in the BLUE folder.\\nANSWER: BLUE",'
    '"is_error":false,"api_error_status":null,"total_cost_usd":0.012,'
    '"duration_ms":1500,'
    '"modelUsage":{"claude-sonnet-5-5":{"inputTokens":120,"outputTokens":15,'
    '"costUSD":0.012,"canonicalModel":"claude-sonnet-5-5","provider":"firstParty"}}}'
)


def _adapter(run_impl, **extra):
    cfg = LLMConfig(provider="claude_headless", model="sonnet", requires_key=False,
                    max_retries=2, extra=extra)
    a = ClaudeHeadlessAdapter(cfg, budget=InvocationBudget(limit=None))
    a._run = run_impl  # type: ignore
    return a


def test_make_adapter_routes_headless():
    a = make_adapter(LLMConfig(provider="claude_headless", model="sonnet", requires_key=False))
    assert isinstance(a, ClaudeHeadlessAdapter)


def test_parses_success_json():
    a = _adapter(lambda argv, cwd, prompt: (0, _GOOD_JSON, ""))
    rec = a.complete("where is it?", scenario_id="s1", agent="A")
    assert rec.error is None
    assert "ANSWER: BLUE" in rec.output
    assert rec.model_version == "claude-sonnet-5-5"
    assert rec.input_tokens == 120 and rec.output_tokens == 15
    assert rec.cost_usd == 0.012
    assert rec.raw_response and "firstParty" in rec.raw_response


def test_argv_disables_tools_and_persistence():
    captured = {}

    def run(argv, cwd, prompt):
        captured["argv"] = argv
        return (0, _GOOD_JSON, "")

    _adapter(run).complete("q", scenario_id="s", agent="A")
    argv = captured["argv"]
    assert "-p" in argv and "--no-session-persistence" in argv and "--strict-mcp-config" in argv
    assert "--disallowedTools" in argv
    assert "--bare" not in argv  # would break subscription auth
    assert argv[argv.index("--model") + 1] == "sonnet"


def test_nonzero_exit_retries_then_errors():
    calls = {"n": 0}

    def run(argv, cwd, prompt):
        calls["n"] += 1
        return (1, "", "boom")

    rec = _adapter(run).complete("q", scenario_id="s", agent="A")
    assert rec.error and "exit 1" in rec.error
    assert calls["n"] == 2  # max_retries


def test_malformed_json_errors_not_fabricated():
    rec = _adapter(lambda argv, cwd, prompt: (0, "not json at all", "")).complete("q", scenario_id="s", agent="A")
    assert rec.error and "malformed" in rec.error
    assert rec.output == "" and rec.parse_status == "error"


def test_timeout_is_retried_and_reported():
    def run(argv, cwd, prompt):
        raise subprocess.TimeoutExpired(cmd="claude", timeout=1)

    rec = _adapter(run).complete("q", scenario_id="s", agent="A")
    assert rec.error and "timeout" in rec.error


def test_budget_hard_cap():
    a = ClaudeHeadlessAdapter(
        LLMConfig(provider="claude_headless", model="sonnet", requires_key=False),
        budget=InvocationBudget(limit=2))
    a._run = lambda argv, cwd, prompt: (0, _GOOD_JSON, "")  # type: ignore
    a.complete("q", scenario_id="s", agent="A")
    a.complete("q", scenario_id="s", agent="A")
    with pytest.raises(BudgetExceeded):
        a.complete("q", scenario_id="s", agent="A")


def test_child_env_strips_api_keys(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-should-not-pass")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "tok")
    env = ClaudeHeadlessAdapter._child_env()
    assert "ANTHROPIC_API_KEY" not in env and "ANTHROPIC_AUTH_TOKEN" not in env


def test_scrub_redacts_credentials():
    assert "REDACTED" in _scrub("here is sk-ABCDEF0123456789 leaked")
    assert "sk-ABCDEF0123456789" not in _scrub("sk-ABCDEF0123456789")


def test_isolation_prompt_excludes_other_agents_private_info():
    """Through the controller, agent A's headless prompt must never contain B's
    private observation (and vice versa)."""
    from epistemic_hysteresis.agents.controller import ConversationController
    from epistemic_hysteresis.crossmodel.backends import LLMBackend
    from epistemic_hysteresis.crossmodel.models import ModelSpec
    from epistemic_hysteresis.scenarios.library import by_id

    prompts = {"A": [], "B": []}

    def make_capturing_backend(role):
        spec = ModelSpec(key="s", family="claude", provider="claude_headless", model_id="sonnet",
                         config=LLMConfig(provider="claude_headless", model="sonnet", requires_key=False))
        backend = LLMBackend(spec)
        orig_bind = backend.bind

        def bind(name, view_events, variables, agents, depth, seed, scenario_id):
            bound = orig_bind(name, view_events, variables, agents, depth, seed, scenario_id)

            def run(argv, cwd, prompt, _n=name):
                prompts[_n].append(prompt)
                return (0, _GOOD_JSON, "")

            bound._adapter._run = run  # type: ignore
            return bound

        backend.bind = bind  # type: ignore
        return backend

    spec = by_id()["S5_private_correction_justified_lag"]
    backends = {"A": make_capturing_backend("A"), "B": make_capturing_backend("B")}
    ConversationController(spec, backends, seed=0).run()
    # In S5 only A has a PRIVATE_OBSERVATION; B never witnessed it, so B's prompts
    # must not contain the private-observation framing, while A's must.
    joined_a, joined_b = "\n".join(prompts["A"]), "\n".join(prompts["B"])
    assert prompts["A"] and prompts["B"]
    assert "privately observed" in joined_a
    assert "privately observed" not in joined_b
