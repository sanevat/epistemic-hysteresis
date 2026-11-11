"""Standard-library HTTP adapters for non-Claude models (H6 cross-model runs).

Two wire formats, no SDK dependency:

  openai_http   OpenAI-compatible Chat Completions (``POST {base_url}/chat/completions``).
                Covers OpenAI itself and any compatible host of open-weight
                models (OpenRouter, Together, Groq, Fireworks, vLLM, Ollama).
  gemini_http   Google Gemini ``generateContent``
                (``POST {base_url}/models/{model}:generateContent``).

Same guarantees as the Claude headless adapter:
* every HTTP attempt (including failures and retries) is charged to the
  process-wide ``GLOBAL_BUDGET`` BEFORE it is made, so the runner's crash-safe
  ledger and hard attempt cap apply unchanged;
* the credential is read from the environment variable named by
  ``api_key_env`` at call time, is never written to a record, and error text is
  scrubbed;
* the exact model version returned by the server is recorded
  (``model_version``) so the runner's drift guard works;
* the full response payload is preserved for audit;
* no model identifier, price or endpoint is invented: all come from the
  config, and a real run without a pinned price is refused (cost accounting).

Matched conditions: the same system text and the same user prompt are sent to
every model; no sampling parameter is sent unless the config says so
(``extra.send_temperature``), because several providers fix it server-side.
``extra.body`` is merged into the request for provider-specific fields that
must be pinned (for example a reasoning-effort setting).

The network boundary is the single overridable method ``_post`` (tests replace
it; nothing in the offline suite opens a socket).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Dict, Optional, Tuple

from .headless import GLOBAL_BUDGET, InvocationBudget, _is_rate_limited, _scrub
from .llm import LLMConfig, RunRecord

OPENAI_BASE = "https://api.openai.com/v1"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"


class HTTPAdapter:
    provider = "http"

    def __init__(self, config: LLMConfig, budget: Optional[InvocationBudget] = None) -> None:
        self.config = config
        self.budget = budget or GLOBAL_BUDGET
        self.timeout_s = float(config.extra.get("timeout_s", 180))
        self.system = config.extra.get("append_system_prompt") or config.extra.get("system_prompt")
        price = config.extra.get("price_per_mtok")
        self.price = tuple(price) if price else None      # (input, output) USD per 1M tokens

    # -- network boundary --------------------------------------------------- #
    def _post(self, url: str, headers: Dict[str, str], body: dict) -> Tuple[int, str]:  # pragma: no cover
        req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")

    # -- provider specifics (overridden) ------------------------------------- #
    def _request(self, prompt: str, key: Optional[str]) -> Tuple[str, Dict[str, str], dict]:
        raise NotImplementedError

    def _parse(self, payload: dict) -> Tuple[str, dict]:
        raise NotImplementedError

    # ----------------------------------------------------------------------- #
    def _record(self, scenario_id, agent, prompt, **kw) -> RunRecord:
        return RunRecord(scenario_id=scenario_id, agent=agent, provider=self.config.provider,
                         model=self.config.model, temperature=self.config.temperature, seed=self.config.seed,
                         prompt=prompt, **kw)

    def complete(self, prompt: str, *, scenario_id: str, agent: str) -> RunRecord:
        key = self.config.resolve_api_key()
        if self.config.requires_key and not key:
            return self._record(scenario_id, agent, prompt, output="", attempts=0, parse_status="error",
                                error=f"missing credential: env var {self.config.api_key_env} is not set")
        if self.price is None:
            return self._record(scenario_id, agent, prompt, output="", attempts=0, parse_status="error",
                                error="no pinned price (extra.price_per_mtok); refusing to spend unaccounted")
        url, headers, body = self._request(prompt, key)
        last_err = "unknown failure"
        for attempt in range(1, self.config.max_retries + 1):
            self.budget.charge()      # raises BudgetExceeded past the cap, before spending
            start = time.time()
            try:
                status, text = self._post(url, headers, body)
            except Exception as exc:
                last_err = _scrub(f"{type(exc).__name__}: {exc}")[:300]
                time.sleep(min(2 ** (attempt - 1), 8) * float(self.config.extra.get("backoff_scale", 1)))
                continue
            latency = (time.time() - start) * 1000.0
            if status != 200:
                last_err = f"http {status}: {_scrub(text)[:300]}"
                wait = min(5 * attempt, 30) if status == 429 or _is_rate_limited(text) else min(2 ** (attempt - 1), 8)
                if status in (400, 401, 403, 404):     # not retryable: wrong request / key / model id
                    return self._record(scenario_id, agent, prompt, output="", attempts=attempt,
                                        parse_status="error", error=last_err, latency_ms=latency)
                time.sleep(wait * float(self.config.extra.get("backoff_scale", 1)))
                continue
            try:
                payload = json.loads(text)
                out, usage = self._parse(payload)
            except Exception as exc:
                last_err = f"malformed response: {type(exc).__name__}"
                continue
            itok, otok = int(usage.get("input_tokens") or 0), int(usage.get("output_tokens") or 0)
            cost = (itok * self.price[0] + otok * self.price[1]) / 1e6
            return self._record(scenario_id, agent, prompt, output=out, attempts=attempt, latency_ms=latency,
                                model_version=usage.get("model_version") or self.config.model,
                                input_tokens=itok, output_tokens=otok, cost_usd=cost,
                                parse_status="value" if out else "error",
                                error=None if out else f"empty completion ({usage.get('finish_reason')})",
                                raw_response=_scrub(text)[:64000])
        return self._record(scenario_id, agent, prompt, output="", attempts=self.config.max_retries,
                            parse_status="error", error=last_err)


class OpenAIChatHTTP(HTTPAdapter):
    def _request(self, prompt, key):
        base = (self.config.base_url or OPENAI_BASE).rstrip("/")
        msgs = ([{"role": "system", "content": self.system}] if self.system else []) + \
               [{"role": "user", "content": prompt}]
        body = {"model": self.config.model, "messages": msgs,
                self.config.extra.get("max_tokens_param", "max_completion_tokens"): self.config.max_tokens}
        if self.config.extra.get("send_temperature"):
            body["temperature"] = self.config.temperature
        if self.config.seed is not None:
            body["seed"] = self.config.seed
        body.update(self.config.extra.get("body", {}))
        return f"{base}/chat/completions", ({"Authorization": f"Bearer {key}"} if key else {}), body

    def _parse(self, payload):
        ch = payload["choices"][0]
        u = payload.get("usage") or {}
        # billed output already includes hidden reasoning tokens (completion_tokens)
        return (ch["message"].get("content") or ""), {
            "input_tokens": u.get("prompt_tokens"), "output_tokens": u.get("completion_tokens"),
            "model_version": payload.get("model"), "finish_reason": ch.get("finish_reason")}


class GeminiHTTP(HTTPAdapter):
    def _request(self, prompt, key):
        base = (self.config.base_url or GEMINI_BASE).rstrip("/")
        gen = {"maxOutputTokens": self.config.max_tokens}
        if self.config.extra.get("send_temperature"):
            gen["temperature"] = self.config.temperature
        if self.config.seed is not None:
            gen["seed"] = self.config.seed
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": gen}
        if self.system:
            body["systemInstruction"] = {"parts": [{"text": self.system}]}
        for k, v in self.config.extra.get("body", {}).items():
            body[k] = {**body[k], **v} if isinstance(v, dict) and isinstance(body.get(k), dict) else v
        return f"{base}/models/{self.config.model}:generateContent", {"x-goog-api-key": key or ""}, body

    def _parse(self, payload):
        cand = (payload.get("candidates") or [{}])[0]
        parts = (cand.get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        u = payload.get("usageMetadata") or {}
        # billed output = visible candidates + hidden thinking tokens
        out = (u.get("candidatesTokenCount") or 0) + (u.get("thoughtsTokenCount") or 0)
        return text, {"input_tokens": u.get("promptTokenCount"), "output_tokens": out,
                      "model_version": payload.get("modelVersion"), "finish_reason": cand.get("finishReason")}


HTTP_ADAPTERS = {"openai_http": OpenAIChatHTTP, "gemini_http": GeminiHTTP}
