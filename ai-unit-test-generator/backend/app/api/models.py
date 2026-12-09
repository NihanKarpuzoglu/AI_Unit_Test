"""
File:    backend/app/api/models.py
Project: AI Unit Test Generator
Purpose: Routes for the AI model chooser: list connectors and their models,
         save (and check) an API key or endpoint so it is used on every
         later start, disconnect a connector, and download one of the
         shipped open-source models through Ollama.
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from .. import providers
from . import errors

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("")
def list_models():
    """All connectors with the models the user can choose (requirement 8)."""
    return {"providers": [p.describe() for p in providers.all_providers().values()]}


class ConfigureBody(BaseModel):
    provider: str
    api_key: str | None = None
    base_url: str | None = None


@router.post("/configure")
def configure(body: ConfigureBody):
    """Check a key / endpoint and save it on this computer (kept until Disconnect)."""
    with errors():
        provider = providers.get(body.provider)
        provider.connect(body.api_key, body.base_url)
        return provider.describe()


class ProviderBody(BaseModel):
    provider: str


@router.post("/disconnect")
def disconnect(body: ProviderBody):
    """Remove the saved key and server address of one connector."""
    with errors():
        provider = providers.get(body.provider)
        provider.disconnect()
        return provider.describe()


class PullBody(BaseModel):
    provider: str = "open-models"
    model: str


@router.post("/pull")
def pull(body: PullBody):
    with errors():
        provider = providers.get(body.provider)
        if not hasattr(provider, "pull"):
            raise ValueError("This connector cannot download models")
        return provider.pull(body.model)


@router.get("/pull")
def pull_status(model: str, provider: str = "open-models"):
    with errors():
        p = providers.get(provider)
        return p.pull_status(model) if hasattr(p, "pull_status") else {"status": "idle"}
