"""Provider-specific LLM adapters (OpenAI, Anthropic, Google, OpenAI-compatible)."""

from __future__ import annotations

from typing import Tuple

from .llm import LLMAdapter, LLMConfig, RemoteAdapter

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
        import google.generativeai as genai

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
    if config.provider == "codex_headless":
        from .codex_headless import CodexHeadlessAdapter

        return CodexHeadlessAdapter(config)
    if config.provider in ("openai_http", "gemini_http"):
        from .http_api import HTTP_ADAPTERS

        return HTTP_ADAPTERS[config.provider](config)
    cls = _ADAPTERS.get(config.provider)
    if cls is None:
        return RemoteAdapter(config)
    return cls(config)


def supported_providers() -> list[str]:
    return sorted(set(_ADAPTERS) | {"claude_headless", "codex_headless"})
