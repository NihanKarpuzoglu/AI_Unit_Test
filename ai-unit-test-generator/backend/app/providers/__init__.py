"""
File:    backend/app/providers/__init__.py
Project: AI Unit Test Generator
Purpose: Registry of AI model connectors. Loads every ``AIProvider``
         subclass found in this folder plus the OpenAI-compatible endpoints
         listed in ``backend/models.json``.
"""

from __future__ import annotations

import importlib
import inspect
import json
import pkgutil
from pathlib import Path

from .base import AIProvider, GenerationRequest, ModelInfo, ProviderError

MODELS_JSON = Path(__file__).resolve().parents[2] / "models.json"
_registry: dict[str, AIProvider] | None = None


def _load() -> dict[str, AIProvider]:
    found: dict[str, AIProvider] = {}
    order = {"open-models": 0, "ollama": 1, "openai": 2, "anthropic": 3}
    for info in pkgutil.iter_modules([str(Path(__file__).parent)]):
        if info.name in ("base",):
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if issubclass(cls, AIProvider) and cls.__module__ == module.__name__ \
                    and not inspect.isabstract(cls) and cls.id:
                found[cls.id] = cls()
    # Extra endpoints from models.json (no code needed).
    try:
        entries = json.loads(MODELS_JSON.read_text(encoding="utf-8")).get("openai_compatible", [])
    except (OSError, ValueError):
        entries = []
    from .openai_provider import OpenAICompatibleProvider
    for entry in entries:
        if entry.get("id") and entry.get("base_url") and entry["id"] not in found:
            found[entry["id"]] = OpenAICompatibleProvider.from_config(entry)
    for provider in found.values():
        provider.load_saved()   # key / address the user saved in an earlier session
    return dict(sorted(found.items(), key=lambda kv: (order.get(kv[0], 5 if kv[0] != "demo" else 9), kv[0])))


def all_providers() -> dict[str, AIProvider]:
    global _registry
    if _registry is None:
        _registry = _load()
    return _registry


def get(provider_id: str) -> AIProvider:
    providers = all_providers()
    if provider_id not in providers:
        raise ProviderError(f"Unknown AI model connector: {provider_id}")
    return providers[provider_id]


__all__ = ["AIProvider", "GenerationRequest", "ModelInfo", "ProviderError", "all_providers", "get"]
