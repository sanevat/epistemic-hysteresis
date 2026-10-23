"""LLM adapter interface, configuration, and run-record logging.

This is the seam between the deterministic framework and real language models.
It is fully specified now so the architecture supports genuine future LLM
experiments, but the only adapter implemented is a deterministic, offline
:class:`EchoAdapter` used for pipeline tests. A real adapter (Anthropic / OpenAI
/ local) is a documented stub: it must read credentials from the environment
(never from source or config files), apply retries with explicit failure
reporting, and emit a :class:`RunRecord` for every call.

Reproducibility requirements captured here:
* separate :class:`LLMConfig` for agent A and agent B;
* every call records prompt, raw output, model id, inference settings, scenario
  id, seed and timestamp;
* secrets come from environment variables named by ``api_key_env`` only.
"""

from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass, field
from typing import Optional, Protocol

from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    """Inference settings for one agent. No secret ever stored here."""

    provider: str = "mock"                 # mock|anthropic|openai|google|deepseek|ollama|openai_compatible
    model: str = "mock-deterministic"      # provider model id (user-supplied; never invented)
    temperature: float = 0.0
    max_tokens: int = 512
    seed: Optional[int] = None
    api_key_env: str = "ANTHROPIC_API_KEY"  # name of the env var holding the key
    base_url: Optional[str] = None          # for openai_compatible / local servers
    requires_key: bool = True               # local backends (e.g. ollama) set False
    max_retries: int = 3
    extra: dict = Field(default_factory=dict)

    def resolve_api_key(self) -> Optional[str]:
        """Read the key from the environment at call time (never persisted)."""
        return os.environ.get(self.api_key_env)


@dataclass
class RunRecord:
    """One logged model invocation (serialize to JSONL for reproducibility).

    Carries the reproducibility + cost metadata required by the cross-model
    protocol: exact model version, token counts, estimated USD cost, latency,
    and retry/error state.
    """

    scenario_id: str
    agent: str
    provider: str
    model: str
    temperature: float
    seed: Optional[int]
    prompt: str
    output: str
    timestamp: float = field(default_factory=time.time)
    attempts: int = 1
    error: Optional[str] = None
    # usage / cost / reproducibility
    model_version: Optional[str] = None   # exact version string returned by the API
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    parse_status: str = "value"            # value | unknown | parse_failure | error
    raw_response: Optional[str] = None     # full provider payload (e.g. CLI JSON) for audit

    def to_json_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------- #
# Cost estimation
# --------------------------------------------------------------------------- #
# USD per 1K tokens (input, output). ILLUSTRATIVE placeholders for offline cost
# *accounting* only -- NOT authoritative prices. Override per ModelSpec. Unknown
# models fall back to DEFAULT_PRICE. Keep this table honest: it estimates spend,
# it is not a price quote.
PRICE_PER_1K: dict[str, tuple[float, float]] = {
    "mock-deterministic": (0.0, 0.0),
}
DEFAULT_PRICE: tuple[float, float] = (0.0, 0.0)


def estimate_tokens(text: str) -> int:
    """Crude offline token estimate (~4 chars/token). Real adapters use the
    provider's reported usage instead of this heuristic."""
    return max(1, len(text) // 4)


def estimate_cost(model: str, input_tokens: int, output_tokens: int,
                  price: Optional[tuple[float, float]] = None) -> float:
    pin, pout = price if price is not None else PRICE_PER_1K.get(model, DEFAULT_PRICE)
    return (input_tokens / 1000.0) * pin + (output_tokens / 1000.0) * pout


class LLMAdapter(Protocol):
    """Minimal text-in/text-out interface an agent backend must implement."""

    config: LLMConfig

    def complete(self, prompt: str, *, scenario_id: str, agent: str) -> RunRecord: ...


class EchoAdapter:
    """Deterministic offline adapter: returns a fixed, prompt-derived string.

    Not a language model -- it exists so the prompt-building / logging path can
    be exercised in tests without network or API keys. It never fabricates an
    epistemic answer that could be mistaken for a model finding.
    """

    def __init__(self, config: Optional[LLMConfig] = None) -> None:
        self.config = config or LLMConfig()

    def complete(self, prompt: str, *, scenario_id: str, agent: str) -> RunRecord:
        output = f"[echo:{self.config.model}] {len(prompt)} chars"
        itok = estimate_tokens(prompt)
        otok = estimate_tokens(output)
        return RunRecord(
            scenario_id=scenario_id, agent=agent, provider=self.config.provider,
            model=self.config.model, temperature=self.config.temperature,
            seed=self.config.seed, prompt=prompt, output=output,
            model_version=self.config.model, input_tokens=itok, output_tokens=otok,
            cost_usd=estimate_cost(self.config.model, itok, otok), latency_ms=0.0,
        )


class RemoteAdapter:
    """Scaffold for a real provider adapter (anthropic / openai / gemini / ...).

    Deliberately not making live calls here: the concrete SDK call is a single
    overridable method ``_invoke``. This class provides the parts that must exist
    regardless of provider -- credential resolution from the environment, retry
    with backoff, latency timing, usage/cost accounting, and explicit failure
    reporting -- so wiring a provider is implementing one method, not re-deriving
    the plumbing. Until ``_invoke`` is implemented, ``complete`` raises with a
    clear message (it never fabricates an answer).
    """

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    # Providers override this to call their SDK and return (text, usage_dict).
    def _invoke(self, prompt: str) -> tuple[str, dict]:  # pragma: no cover - stub
        raise NotImplementedError(
            f"provider {self.config.provider!r}: implement _invoke to call the SDK, "
            "reading the key via self.config.resolve_api_key() (never from source)."
        )

    def complete(self, prompt: str, *, scenario_id: str, agent: str) -> RunRecord:
        if (self.config.requires_key and self.config.resolve_api_key() is None
                and self.config.provider not in {"mock", "echo"}):
            return RunRecord(
                scenario_id=scenario_id, agent=agent, provider=self.config.provider,
                model=self.config.model, temperature=self.config.temperature,
                seed=self.config.seed, prompt=prompt, output="", attempts=0,
                error=f"missing credential: env var {self.config.api_key_env} is not set",
                parse_status="error",
            )
        last_err: Optional[str] = None
        for attempt in range(1, self.config.max_retries + 1):
            start = time.time()
            try:
                text, usage = self._invoke(prompt)
            except NotImplementedError:
                raise
            except Exception as exc:  # pragma: no cover - needs live SDK
                last_err = f"{type(exc).__name__}: {exc}"
                time.sleep(min(2 ** (attempt - 1), 8))
                continue
            latency = (time.time() - start) * 1000.0
            itok = int(usage.get("input_tokens", estimate_tokens(prompt)))
            otok = int(usage.get("output_tokens", estimate_tokens(text)))
            return RunRecord(
                scenario_id=scenario_id, agent=agent, provider=self.config.provider,
                model=self.config.model, temperature=self.config.temperature,
                seed=self.config.seed, prompt=prompt, output=text, attempts=attempt,
                model_version=usage.get("model_version", self.config.model),
                input_tokens=itok, output_tokens=otok,
                cost_usd=estimate_cost(self.config.model, itok, otok,
                                       self.config.extra.get("price")),
                latency_ms=latency,
            )
        return RunRecord(  # pragma: no cover - needs live SDK
            scenario_id=scenario_id, agent=agent, provider=self.config.provider,
            model=self.config.model, temperature=self.config.temperature,
            seed=self.config.seed, prompt=prompt, output="",
            attempts=self.config.max_retries, error=last_err or "unknown failure",
        )


def make_adapter(config: LLMConfig) -> LLMAdapter:
    """Factory.

    ``mock``/``echo`` are available offline. Real providers are dispatched to the
    concrete adapters in :mod:`epistemic_hysteresis.agents.providers`, each of
    which calls its SDK lazily (raising a clear error if the SDK/credential is
    absent) -- all retry/cost/latency plumbing lives in :class:`RemoteAdapter`.
    """
    if config.provider in {"mock", "echo"}:
        return EchoAdapter(config)
    from .providers import adapter_for

    return adapter_for(config)
