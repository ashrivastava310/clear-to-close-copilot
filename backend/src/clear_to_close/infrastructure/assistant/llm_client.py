"""Minimal JSON-returning clients for the supported LLM providers (ADR-0010).

Plain HTTPS calls with httpx, so no vendor SDK is needed. Prompts and responses are never
logged: only the provider, status code and timing.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Protocol

import httpx

logger = logging.getLogger(__name__)

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-5-5"
AZURE_API_VERSION = "2024-10-21"
MAX_OUTPUT_TOKENS = 1500


class LlmError(Exception):
    """The provider failed or returned something unusable."""


class JsonLlm(Protocol):
    """Sends a system + user prompt and returns the JSON object the model replied with."""

    @property
    def name(self) -> str:
        """Engine name shown to users, e.g. the model id."""
        ...

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        """The parsed JSON object. Raises LlmError."""
        ...


def parse_json_object(text: str) -> dict[str, Any]:
    """The JSON object in a model reply, tolerating code fences or text around it."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise LlmError("The model did not return JSON.")
    try:
        value = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise LlmError("The model returned invalid JSON.") from exc
    if not isinstance(value, dict):
        raise LlmError("The model did not return a JSON object.")
    return value


def _post(
    client: httpx.Client, provider: str, url: str, headers: dict[str, str], body: dict[str, Any]
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        response = client.post(url, headers=headers, json=body)
    except httpx.HTTPError as exc:
        logger.warning(
            "LLM request failed", extra={"provider": provider, "error": type(exc).__name__}
        )
        raise LlmError(f"{provider} could not be reached.") from exc
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    logger.info(
        "LLM call",
        extra={"provider": provider, "status": response.status_code, "elapsed_ms": elapsed_ms},
    )
    if response.status_code != httpx.codes.OK:
        raise LlmError(f"{provider} returned HTTP {response.status_code}.")
    data: dict[str, Any] = response.json()
    return data


class AnthropicJsonLlm:
    """Claude through the Anthropic Messages API."""

    def __init__(
        self, api_key: str, model: str | None, timeout: float, client: httpx.Client | None = None
    ) -> None:
        self._key = api_key
        self._model = model or DEFAULT_ANTHROPIC_MODEL
        self._client = client or httpx.Client(timeout=timeout)

    @property
    def name(self) -> str:
        """The model id."""
        return self._model

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        """One message; the reply must be a JSON object."""
        data = _post(
            self._client,
            "Anthropic",
            ANTHROPIC_URL,
            {
                "x-api-key": self._key,
                "anthropic-version": ANTHROPIC_VERSION,
                "content-type": "application/json",
            },
            {
                "model": self._model,
                "max_tokens": MAX_OUTPUT_TOKENS,
                "temperature": 0.2,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )
        try:
            text = "".join(
                block["text"] for block in data["content"] if block.get("type") == "text"
            )
        except (KeyError, TypeError) as exc:
            raise LlmError("Unexpected Anthropic response.") from exc
        return parse_json_object(text)


class AzureOpenAiJsonLlm:
    """A chat model deployed in Azure OpenAI, in JSON mode."""

    def __init__(
        self,
        api_key: str,
        endpoint: str,
        deployment: str,
        timeout: float,
        client: httpx.Client | None = None,
    ) -> None:
        self._key = api_key
        self._url = (
            f"{endpoint.rstrip('/')}/openai/deployments/{deployment}/chat/completions"
            f"?api-version={AZURE_API_VERSION}"
        )
        self._deployment = deployment
        self._client = client or httpx.Client(timeout=timeout)

    @property
    def name(self) -> str:
        """The deployment name."""
        return f"azure:{self._deployment}"

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        """One chat completion in JSON mode."""
        data = _post(
            self._client,
            "Azure OpenAI",
            self._url,
            {"api-key": self._key, "content-type": "application/json"},
            {
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.2,
                "max_tokens": MAX_OUTPUT_TOKENS,
                "response_format": {"type": "json_object"},
            },
        )
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LlmError("Unexpected Azure OpenAI response.") from exc
        return parse_json_object(str(text))
