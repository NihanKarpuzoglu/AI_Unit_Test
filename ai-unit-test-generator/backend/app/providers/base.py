"""
File:    backend/app/providers/base.py
Project: AI Unit Test Generator
Purpose: The standard interface every AI model connector implements
         (requirement 7). To integrate a new model, subclass ``AIProvider``
         in a new file inside this folder - it is picked up automatically -
         or, for servers that speak the OpenAI chat API, just add an entry
         to ``models.json`` (no code needed).

Minimal connector
-----------------
    from .base import AIProvider, GenerationRequest, ModelInfo

    class MyProvider(AIProvider):
        id = "my-model"
        label = "My model"

        def list_models(self):
            return [ModelInfo("my-model-v1", "My model v1")]

        def generate(self, request: GenerationRequest) -> str:
            return call_my_model(request.system, request.messages)
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from .. import settings_store


class ProviderError(RuntimeError):
    """Raised when a model call fails; the message is shown to the user."""


@dataclass
class ModelInfo:
    id: str
    label: str = ""
    meta: dict = field(default_factory=dict)   # optional extra facts shown in the GUI

    def to_dict(self) -> dict:
        return {"id": self.id, "label": self.label or self.id, **({"meta": self.meta} if self.meta else {})}


@dataclass
class GenerationRequest:
    """One request to a model. Connectors must return the model's text reply."""

    model: str
    system: str                               # instructions for the model
    messages: list[dict]                      # [{"role": "user"|"assistant", "content": str}]
    max_tokens: int = 16000
    temperature: float = 0.2
    # Structured copy of what the prompt says (targets, sources, feedback).
    # Normal connectors ignore it; the offline demo model uses it.
    context: dict = field(default_factory=dict)


class AIProvider(ABC):
    """Base class of all model connectors."""

    id: str = ""                  # unique key, e.g. "anthropic"
    label: str = ""               # name shown in the GUI
    description: str = ""
    needs_api_key: bool = False
    api_key_env: str = ""         # environment variable that may hold the key
    base_url: str = ""            # default endpoint, editable in the GUI if set
    base_url_env: str = ""
    allow_custom_model: bool = True
    # Optional set-up guide shown in the "AI models" dialog:
    # {"intro": str, "steps": [str], "links": [{"label": str, "url": str}], "notes": [str]}
    setup: dict = {}

    def __init__(self) -> None:
        self._api_key = ""
        if self.base_url_env and os.environ.get(self.base_url_env):
            self.base_url = os.environ[self.base_url_env]

    # -- configuration ---------------------------------------------------
    @property
    def api_key(self) -> str:
        return self._api_key or (os.environ.get(self.api_key_env, "") if self.api_key_env else "")

    @property
    def key_source(self) -> str:
        """Where the key comes from: "saved" (GUI), "env" (environment variable) or ""."""
        if self._api_key:
            return "saved"
        return "env" if self.api_key_env and os.environ.get(self.api_key_env) else ""

    def load_saved(self) -> None:
        """Apply the settings the user saved in an earlier session (called once at start)."""
        if not hasattr(self, "_default_base_url"):
            self._default_base_url = self.base_url
        saved = settings_store.load(self.id)
        self._api_key = saved.get("api_key", "")
        if saved.get("base_url") and self.base_url:
            self.base_url = saved["base_url"]

    def configure(self, api_key: str | None = None, base_url: str | None = None, persist: bool = True) -> None:
        """Called when the user saves settings in the GUI. With ``persist`` the
        values are also written to the settings file, so they are used again
        on every later start until the user disconnects."""
        if not hasattr(self, "_default_base_url"):
            self._default_base_url = self.base_url
        key = api_key.strip() if api_key is not None else None
        url = base_url.strip().rstrip("/") if base_url is not None and base_url.strip() else None
        if key is not None:
            self._api_key = key
        if url is not None:
            self.base_url = url
        if persist and (key is not None or url is not None):
            settings_store.save(self.id, api_key=key,
                                base_url=None if url is None else ("" if url == self._default_base_url else url))

    def connect(self, api_key: str | None = None, base_url: str | None = None) -> None:
        """Apply new settings, check them with ``verify`` and save them only if
        they work. On failure the previous settings stay in place."""
        previous = (self._api_key, self.base_url)
        self.configure(api_key, base_url, persist=False)
        if self.needs_api_key and self.api_key:
            try:
                self.verify()
            except ProviderError:
                self._api_key, self.base_url = previous
                raise
        self.configure(api_key, base_url, persist=True)

    def disconnect(self) -> None:
        """Forget the saved key and server address (back to the state after installation)."""
        settings_store.forget(self.id)
        self._api_key = ""
        self.base_url = getattr(self, "_default_base_url", self.base_url)

    def verify(self) -> None:
        """Check the credentials with a cheap request; raise ProviderError when
        they are rejected. Connectors that cannot check do nothing."""

    def status(self) -> tuple[bool, str]:
        """(ready to use?, short reason when not ready)."""
        if self.needs_api_key and not self.api_key:
            return False, "API key required"
        return True, ""

    # -- the two methods a connector provides ----------------------------
    @abstractmethod
    def list_models(self) -> list[ModelInfo]:
        """Models the user can choose from."""

    @abstractmethod
    def generate(self, request: GenerationRequest) -> str:
        """Send the request and return the model's reply text."""

    def describe(self, with_models: bool = True) -> dict:
        ready, reason = self.status()
        models: list[dict] = []
        error = ""
        if with_models:
            try:
                models = [m.to_dict() for m in self.list_models()]
            except Exception as exc:  # noqa: BLE001 - shown in the GUI
                error = str(exc)
        key = self.api_key
        return {"id": self.id, "label": self.label, "description": self.description,
                "needs_api_key": self.needs_api_key, "has_api_key": bool(key),
                "key_source": self.key_source if key else "",
                "key_hint": f"…{key[-4:]}" if len(key) >= 12 else "",
                "api_key_env": self.api_key_env, "base_url": self.base_url,
                "setup": self.setup,
                "base_url_editable": bool(self.base_url), "ready": ready, "reason": reason or error,
                "allow_custom_model": self.allow_custom_model, "models": models}
