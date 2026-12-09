"""
File:    backend/app/providers/anthropic_provider.py
Project: AI Unit Test Generator
Purpose: Connector for Anthropic Claude models, through the official
         Anthropic Python SDK (Messages API).
         Key: entered once in the GUI ("AI models" > "Anthropic Claude"),
         saved on this computer and used on every later start; or the
         ANTHROPIC_API_KEY environment variable.
"""

from __future__ import annotations

import anthropic

from .base import AIProvider, GenerationRequest, ModelInfo, ProviderError

DEFAULT_BASE_URL = "https://api.anthropic.com"

# Shown before a key is saved, or when the model list cannot be fetched.
_FALLBACK_MODELS = [
    ModelInfo("claude-opus-5-5", "Claude Opus 5.5"),
    ModelInfo("claude-sonnet-5-5", "Claude Sonnet 5.5"),
    ModelInfo("claude-haiku-5-5", "Claude Haiku 5.5"),
    ModelInfo("claude-fable-5-2", "Claude Fable 5.2"),
]

# Models that accept the server-side refusal fallback: when the model's
# safety classifier declines a request, the API retries it on a suitable
# model inside the same call instead of returning an empty answer.
_SERVER_FALLBACK_MODELS = {"claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5",
                           "claude-sonnet-5-5"}
_FALLBACK_BETA = "server-side-fallback-2026-07-01"

# Output room per reply (thinking + the test file). Streaming is used, so a
# large value does not cause HTTP timeouts; capped by the model's own limit.
_MAX_OUTPUT_TOKENS = 64000


class AnthropicProvider(AIProvider):
    id = "anthropic"
    label = "Anthropic Claude"
    description = "Claude models through the Anthropic API (needs an Anthropic API key)."
    needs_api_key = True
    api_key_env = "ANTHROPIC_API_KEY"
    base_url = DEFAULT_BASE_URL
    base_url_env = "ANTHROPIC_BASE_URL"
    setup = {
        "intro": "Connect Claude once: paste an Anthropic API key below and press Save & connect. "
                 "The key is saved on this computer, so Claude stays connected every time you open the tool.",
        "steps": [
            "Open the Claude Console (link below) and sign in, or create an account.",
            "Add a payment method or buy credits under Settings > Billing. API usage is paid per token.",
            "Go to Settings > API keys and press Create key. Give it a name such as \"AI Unit Test Generator\".",
            "Copy the key (it starts with sk-ant-). The Console shows it only once.",
            "Paste it into the API key field below and press Save & connect. The key is checked with Anthropic; "
            "the dot next to Anthropic Claude turns green when it is accepted.",
            "Close this dialog, choose Anthropic Claude as the connector and pick a model "
            "(Claude Opus 5.5 is recommended for test generation).",
        ],
        "links": [
            {"label": "Claude Console", "url": "https://platform.claude.com/"},
            {"label": "API keys", "url": "https://platform.claude.com/settings/keys"},
            {"label": "Billing", "url": "https://platform.claude.com/settings/billing"},
            {"label": "Model prices", "url": "https://platform.claude.com/docs/en/about-claude/pricing"},
        ],
        "notes": [
            "A Claude Pro, Max, Team or Enterprise chat subscription (claude.ai or the Claude app) does not "
            "include API access: the API is billed separately in the Claude Console, with its own key.",
            "Keep the server address at https://api.anthropic.com unless you use a company proxy or gateway.",
            "On Windows the key is encrypted for your Windows account. Press Disconnect to remove it from this "
            "computer; you can also delete or revoke the key at any time in the Console.",
            "Instead of saving a key here you can set the ANTHROPIC_API_KEY environment variable before starting.",
        ],
    }

    def __init__(self) -> None:
        super().__init__()
        self._max_output: dict[str, int] = {}

    def _client(self, max_retries: int = 2) -> anthropic.Anthropic:
        # The key is always passed explicitly, so the tool uses only what the
        # user entered here (or ANTHROPIC_API_KEY), never other credentials.
        return anthropic.Anthropic(api_key=self.api_key, base_url=self.base_url, max_retries=max_retries,
                                   timeout=anthropic.Timeout(900.0, connect=30.0))

    def verify(self) -> None:
        if not self.api_key:
            raise ProviderError("Enter an Anthropic API key first.")
        try:
            self._client(max_retries=1).models.list(limit=1)
        except anthropic.AuthenticationError as exc:
            raise ProviderError("Anthropic rejected this API key. Check that it was copied completely "
                                "(it starts with sk-ant-) and has not been deleted in the Claude Console.") from exc
        except anthropic.PermissionDeniedError as exc:
            raise ProviderError(f"This API key is not allowed to use the API: {_message(exc)}") from exc
        except anthropic.APIConnectionError as exc:
            raise ProviderError(f"Could not reach the Anthropic API at {self.base_url}. "
                                "Check the internet connection and the server address.") from exc
        except anthropic.APIStatusError as exc:
            raise ProviderError(f"Anthropic API error {exc.status_code}: {_message(exc)}") from exc

    def list_models(self) -> list[ModelInfo]:
        if not self.api_key:
            return _FALLBACK_MODELS
        try:
            models = []
            for m in self._client(max_retries=1).models.list(limit=100):
                limit = getattr(m, "max_tokens", None)
                if isinstance(limit, int) and limit > 0:
                    self._max_output[m.id] = limit
                models.append(ModelInfo(m.id, getattr(m, "display_name", "") or m.id))
            return models or _FALLBACK_MODELS
        except anthropic.AnthropicError:
            return _FALLBACK_MODELS

    def generate(self, request: GenerationRequest) -> str:
        if not self.api_key:
            raise ProviderError("Anthropic Claude is not connected. Open AI models > Anthropic Claude and "
                                "save an API key.")
        max_tokens = max(request.max_tokens, _MAX_OUTPUT_TOKENS)
        if request.model in self._max_output:
            max_tokens = min(max_tokens, self._max_output[request.model])
        params = {"model": request.model, "max_tokens": max_tokens, "system": request.system,
                  "messages": request.messages}
        client = self._client()
        try:
            if request.model in _SERVER_FALLBACK_MODELS and self.base_url.rstrip("/") == DEFAULT_BASE_URL:
                stream = client.beta.messages.stream(**params, betas=[_FALLBACK_BETA], fallbacks="default")
            else:
                stream = client.messages.stream(**params)
            with stream as events:
                message = events.get_final_message()
        except anthropic.AuthenticationError as exc:
            raise ProviderError("Anthropic rejected the saved API key. Open AI models > Anthropic Claude "
                                "and enter a valid key.") from exc
        except anthropic.NotFoundError as exc:
            raise ProviderError(f"Model '{request.model}' is not available for this API key: "
                                f"{_message(exc)}") from exc
        except anthropic.RateLimitError as exc:
            raise ProviderError(f"Anthropic rate limit reached; wait a minute and try again. "
                                f"{_message(exc)}") from exc
        except anthropic.APIStatusError as exc:
            raise ProviderError(f"Anthropic API error {exc.status_code}: {_message(exc)}") from exc
        except anthropic.APIConnectionError as exc:
            raise ProviderError(f"Could not reach the Anthropic API at {self.base_url}: {exc}") from exc

        if message.stop_reason == "refusal":
            details = getattr(message, "stop_details", None)
            why = getattr(details, "explanation", "") if details else ""
            raise ProviderError("Claude declined this request" + (f": {why}" if why else "."))
        return "".join(block.text for block in message.content if block.type == "text")


def _message(exc: anthropic.APIStatusError) -> str:
    body = exc.body if isinstance(exc.body, dict) else {}
    error = body.get("error") if isinstance(body.get("error"), dict) else {}
    return str(error.get("message") or exc.message)[:500]
