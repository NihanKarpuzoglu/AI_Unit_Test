"""
File:    backend/app/providers/open_models_provider.py
Project: AI Unit Test Generator
Purpose: The ten open-source models that ship out of the box. The list is
         read from ``backend/model_catalog.json`` and every model is served
         through Ollama: "local" models run on your machine (one-click
         download from the GUI), "cloud" models are open-weight models too
         big for a PC that Ollama hosts after ``ollama signin`` (they also
         need Ollama usage credits or a paid plan).
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

import httpx

from .base import ModelInfo, ProviderError
from .ollama_provider import OllamaProvider

CATALOG = Path(__file__).resolve().parents[2] / "model_catalog.json"


def load_catalog() -> list[dict]:
    try:
        return list(json.loads(CATALOG.read_text(encoding="utf-8")).get("models", []))
    except (OSError, ValueError):
        return []


class OpenModelsProvider(OllamaProvider):
    id = "open-models"
    label = "Open-source models (top 10)"
    description = ("Ten of the newest open-source coding models, ready to pick. They run through Ollama: "
                   "local ones are downloaded to this machine, cloud ones need 'ollama signin' and Ollama credits or a paid plan.")
    allow_custom_model = False

    def __init__(self) -> None:
        super().__init__()
        self._pulls: dict[str, dict] = {}
        self._lock = threading.Lock()

    def _installed(self) -> set[str] | None:
        try:
            resp = httpx.get(f"{self.base_url}/api/tags", timeout=3)
            resp.raise_for_status()
            names = {m["name"] for m in resp.json().get("models", [])}
            return names | {n[:-7] for n in names if n.endswith(":latest")}
        except (httpx.HTTPError, ValueError, KeyError):
            return None

    def list_models(self) -> list[ModelInfo]:
        installed = self._installed()
        models = []
        for m in load_catalog():
            meta = {k: m.get(k, "") for k in ("maker", "released", "runs", "size", "license", "note", "hf")}
            meta["installed"] = bool(installed and m["id"] in installed)
            meta["pull"] = self._pulls.get(m["id"])
            models.append(ModelInfo(m["id"], m.get("label", m["id"]), meta))
        return models

    # -- one-click download ----------------------------------------------
    def pull(self, model: str) -> dict:
        """Start ``ollama pull`` in the background; progress via pull_status."""
        if model not in {m["id"] for m in load_catalog()}:
            raise ProviderError("Model is not in the catalog")
        with self._lock:
            state = self._pulls.get(model)
            if state and state["status"] == "running":
                return state
            state = {"status": "running", "detail": "starting", "percent": 0}
            self._pulls[model] = state

        def work() -> None:
            try:
                with httpx.stream("POST", f"{self.base_url}/api/pull", json={"model": model, "stream": True},
                                  timeout=httpx.Timeout(None, connect=10)) as resp:
                    if resp.status_code >= 400:
                        resp.read()
                        raise ProviderError(resp.text[:300])
                    for line in resp.iter_lines():
                        if not line.strip():
                            continue
                        event = json.loads(line)
                        if event.get("error"):
                            raise ProviderError(event["error"])
                        state["detail"] = event.get("status", "")
                        if event.get("total"):
                            state["percent"] = round(100 * event.get("completed", 0) / event["total"], 1)
                state.update(status="done", percent=100, detail="ready")
            except Exception as exc:  # noqa: BLE001 - reported to the GUI
                state.update(status="error", detail=str(exc) or "download failed")

        threading.Thread(target=work, daemon=True).start()
        return state

    def pull_status(self, model: str) -> dict:
        return self._pulls.get(model) or {"status": "idle", "detail": "", "percent": 0}
