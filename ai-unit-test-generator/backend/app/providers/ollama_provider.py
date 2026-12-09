"""
File:    backend/app/providers/ollama_provider.py
Project: AI Unit Test Generator
Purpose: Connector for locally hosted models served by Ollama
         (https://ollama.com). No API key; default address
         http://localhost:11434 (override with OLLAMA_BASE_URL or in the GUI).
"""

from __future__ import annotations

import httpx

from .base import AIProvider, GenerationRequest, ModelInfo, ProviderError


class OllamaProvider(AIProvider):
    id = "ollama"
    label = "Ollama (local)"
    description = "Open models running on your own machine with Ollama."
    base_url = "http://localhost:11434"
    base_url_env = "OLLAMA_BASE_URL"

    def status(self) -> tuple[bool, str]:
        try:
            httpx.get(f"{self.base_url}/api/tags", timeout=2).raise_for_status()
            return True, ""
        except httpx.HTTPError:
            return False, f"Ollama is not reachable at {self.base_url}"

    def list_models(self) -> list[ModelInfo]:
        try:
            resp = httpx.get(f"{self.base_url}/api/tags", timeout=3)
            resp.raise_for_status()
            return [ModelInfo(m["name"]) for m in resp.json().get("models", [])]
        except (httpx.HTTPError, ValueError, KeyError):
            return []

    def generate(self, request: GenerationRequest) -> str:
        body = {"model": request.model, "stream": False,
                "messages": [{"role": "system", "content": request.system}, *request.messages],
                "options": {"temperature": request.temperature}}
        try:
            resp = httpx.post(f"{self.base_url}/api/chat", json=body, timeout=httpx.Timeout(1800, connect=10))
        except httpx.HTTPError as exc:
            raise ProviderError(f"Could not reach Ollama at {self.base_url}: {exc}") from exc
        if resp.status_code >= 400:
            raise ProviderError(f"Ollama error {resp.status_code}: {resp.text[:500]}")
        try:
            return resp.json()["message"]["content"]
        except (ValueError, KeyError) as exc:
            raise ProviderError(f"Unexpected reply from Ollama: {resp.text[:300]}") from exc
