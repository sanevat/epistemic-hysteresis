"""Provider-specific LLM adapters (OpenAI, Anthropic, Google, OpenAI-compatible).

Each adapter subclasses :class:`RemoteAdapter` and implements only ``_invoke``:
make the SDK call, return ``(text, usage_dict)``. All retry/backoff, latency,
token/cost accounting, credential gating and failure reporting are inherited.

Principles honored:
* **No credentials assumed** -- the key is read from the environment at call time
  via ``config.resolve_api_key()``; a missing key yields an error RunRecord, not
  a crash and not a fabricated answer.
* **No invented model identifiers** -- ``config.model`` is user-supplied and
  passed through verbatim. These adapters never default to a guessed model name.
* **Lazy imports** -- SDKs are imported inside ``_invoke`` so the package (and
  the whole offline test suite) works without any provider SDK installed; a
  missing SDK produces a clear, actionable error.

Covered backends:
  anthropic            -> Anthropic Messages API (SDK: `anthropic`)
  openai               -> OpenAI Chat Completions (SDK: `openai`)
  google               -> Google Gemini (SDK: `google-generativeai`)
  deepseek             -> DeepSeek via its OpenAI-compatible endpoint
  ollama               -> local models (Llama/Qwen/DeepSeek) via Ollama's
                          OpenAI-compatible server (no key required)
  openai_compatible    -> any OpenAI-compatible endpoint (Qwen/DashScope-compat,
                          Together, Groq, vLLM, LM Studio, ...): set base_url
"""

from __future__ import annotations

from typing import Tuple

from .llm import LLMAdapter, LLMConfig, RemoteAdapter

# Well-known OpenAI-compatible base URLs (used only when base_url is not set).
_DEFAULT_BASE_URLS = {
    "deepseek": "https://api.deepseek.com",
    "ollama": "http://localhost:11434/v1",
}


class AnthropicAdapter(RemoteAdapter):
    def _invoke(self, prompt: str) -> Tuple[str, dict]:
        import anthropic  # lazy

        client = anthropic.Anthropic(api_key=self.config.resolve_api_key())
        msg = client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(block.text for block in msg.content if getattr(block, "type", "") == "text")
        return text, {
            "input_tokens": msg.usage.input_tokens,
            "output_tokens": msg.usage.output_tokens,
            "model_version": msg.model,
        }


class OpenAICompatibleAdapter(RemoteAdapter):
    """OpenAI Chat Completions, for OpenAI itself and any compatible endpoint."""

    def _invoke(self, prompt: str) -> Tuple[str, dict]:
        import openai  # lazy

        base_url = self.config.base_url or _DEFAULT_BASE_URLS.get(self.config.provider)
        client = openai.OpenAI(api_key=self.config.resolve_api_key() or "not-needed",
                               base_url=base_url)
        r = client.chat.completions.create(
            model=self.config.model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        text = r.choices[0].message.content or ""
        usage = getattr(r, "usage", None)
        return text, {
            "input_tokens": getattr(usage, "prompt_tokens", 0) if usage else 0,
            "output_tokens": getattr(usage, "completion_tokens", 0) if usage else 0,
            "model_version": getattr(r, "model", self.config.model),
        }


class GeminiAdapter(RemoteAdapter):
    def _invoke(self, prompt: str) -> Tuple[str, dict]:
        import google.generativeai as genai  # lazy; pip install google-generativeai

        genai.configure(api_key=self.config.resolve_api_key())
        model = genai.GenerativeModel(self.config.model)
        r = model.generate_content(
            prompt,
            generation_config={"temperature": self.config.temperature,
                               "max_output_tokens": self.config.max_tokens},
        )
        meta = getattr(r, "usage_metadata", None)
        return r.text, {
            "input_tokens": getattr(meta, "prompt_token_count", 0) if meta else 0,
            "output_tokens": getattr(meta, "candidates_token_count", 0) if meta else 0,
            "model_version": self.config.model,
        }


_ADAPTERS = {
    "anthropic": AnthropicAdapter,
    "openai": OpenAICompatibleAdapter,
    "google": GeminiAdapter,
    "gemini": GeminiAdapter,
    "deepseek": OpenAICompatibleAdapter,
    "ollama": OpenAICompatibleAdapter,
    "openai_compatible": OpenAICompatibleAdapter,
}


def adapter_for(config: LLMConfig) -> LLMAdapter:
    if config.provider == "claude_headless":
        from .headless import ClaudeHeadlessAdapter

        return ClaudeHeadlessAdapter(config)
    if config.provider == "codex_headless":   # GPT via the Codex CLI (ChatGPT login, no API key)
        from .codex_headless import CodexHeadlessAdapter

        return CodexHeadlessAdapter(config)
    if config.provider in ("openai_http", "gemini_http"):   # stdlib adapters with budget/ledger accounting
        from .http_api import HTTP_ADAPTERS

        return HTTP_ADAPTERS[config.provider](config)
    cls = _ADAPTERS.get(config.provider)
    if cls is None:
        # Unknown provider: fall back to the base RemoteAdapter, whose _invoke
        # raises a clear NotImplementedError rather than guessing an API shape.
        return RemoteAdapter(config)
    return cls(config)


def supported_providers() -> list[str]:
    return sorted(set(_ADAPTERS) | {"claude_headless", "codex_headless"})
