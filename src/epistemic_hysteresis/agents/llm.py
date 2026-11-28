"""LLM adapter interface, configuration, and run-record logging."""

from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass, field
from typing import Optional, Protocol

from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    """Inference settings for one agent."""

    provider: str = "mock"
    model: str = "mock-deterministic"
    temperature: float = 0.0
    max_tokens: int = 512
    seed: Optional[int] = None
    api_key_env: str = "ANTHROPIC_API_KEY"
    base_url: Optional[str] = None
    requires_key: bool = True
    max_retries: int = 3
    extra: dict = Field(default_factory=dict)

    def resolve_api_key(self) -> Optional[str]:
        """Read the key from the environment at call time (never persisted)."""
        return os.environ.get(self.api_key_env)


@dataclass
class RunRecord:
    """One logged model invocation (serialize to JSONL for reproducibility)."""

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
    model_version: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    parse_status: str = "value"
    raw_response: Optional[str] = None

    def to_json_dict(self) -> dict:
        return asdict(self)


PRICE_PER_1K: dict[str, tuple[float, float]] = {
    "mock-deterministic": (0.0, 0.0),
}
DEFAULT_PRICE: tuple[float, float] = (0.0, 0.0)


def estimate_tokens(text: str) -> int:
    """Crude offline token estimate (~4 chars/token)."""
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
    """Deterministic offline adapter"""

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
    """Scaffold for a real provider adapter (anthropic / openai / gemini / ...)."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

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
    """Factory."""
    if config.provider in {"mock", "echo"}:
        return EchoAdapter(config)
    from .providers import adapter_for

    return adapter_for(config)
