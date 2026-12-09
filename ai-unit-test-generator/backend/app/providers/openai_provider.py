"""
File:    backend/app/providers/openai_provider.py
Project: AI Unit Test Generator
Purpose: Connector for OpenAI and every server that speaks the OpenAI
         "chat completions" API (Azure OpenAI, vLLM, LM Studio, OpenRouter,
         llama.cpp server, ...). Extra endpoints can be added in
         ``backend/models.json`` without writing code.
"""

from __future__ import annotations

import httpx

from .base import AIProvider, GenerationRequest, ModelInfo, ProviderError


class OpenAICompatibleProvider(AIProvider):
    id = "openai"
    label = "OpenAI-compatible"
    description = "OpenAI, or any server with the OpenAI chat completions API (set the base URL)."
    needs_api_key = True
    api_key_env = "OPENAI_API_KEY"
    base_url = "https://api.openai.com/v1"
    base_url_env = "OPENAI_BASE_URL"
    fallback_models: list[str] = []   # listed live from the server once a key is set

    @classmethod
    def from_config(cls, entry: dict) -> "OpenAICompatibleProvider":
        """Build a connector from one ``models.json`` entry."""
        provider = cls()
        provider.id = entry["id"]
        provider.label = entry.get("label", entry["id"])
        provider.description = entry.get("description", "OpenAI-compatible endpoint from models.json.")
        provider.base_url = entry["base_url"].rstrip("/")
        provider.api_key_env = entry.get("api_key_env", "")
        provider.needs_api_key = bool(entry.get("needs_api_key", bool(provider.api_key_env)))
        provider.fallback_models = list(entry.get("models", []))
        return provider

    def _headers(self) -> dict:
        headers = {"content-type": "application/json"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"
        return headers

    def list_models(self) -> list[ModelInfo]:
        fallback = [ModelInfo(m) for m in self.fallback_models]
        if self.needs_api_key and not self.api_key:
            return fallback
        try:
            resp = httpx.get(f"{self.base_url}/models", headers=self._headers(), timeout=10)
            resp.raise_for_status()
            ids = sorted(m["id"] for m in resp.json().get("data", []) if "id" in m)
            chat = [i for i in ids if not any(x in i for x in ("embedding", "whisper", "tts", "dall-e",
                                                               "moderation", "image", "audio", "realtime"))]
            return [ModelInfo(i) for i in chat] or fallback
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return fallback

    def generate(self, request: GenerationRequest) -> str:
        messages = [{"role": "system", "content": request.system}, *request.messages]
        body: dict = {"model": request.model, "messages": messages}
        try:
            resp = httpx.post(f"{self.base_url}/chat/completions", headers=self._headers(), json=body,
                              timeout=httpx.Timeout(600, connect=30))
        except httpx.HTTPError as exc:
            raise ProviderError(f"Could not reach {self.base_url}: {exc}") from exc
        if resp.status_code >= 400:
            raise ProviderError(f"{self.label} API error {resp.status_code}: {resp.text[:500]}")
        try:
            return resp.json()["choices"][0]["message"]["content"] or ""
        except (ValueError, KeyError, IndexError) as exc:
            raise ProviderError(f"Unexpected reply from {self.label}: {resp.text[:300]}") from exc
