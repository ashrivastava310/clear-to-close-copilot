"""An open-weights model served on this machine by Ollama (ADR-0012).

Same ``JsonLlm`` contract as the external providers, so every AI feature and its offline
fallback work unchanged. The server must be on a loopback address: prompts never leave the
machine. Prompts and replies are never logged, only status and timing.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import httpx

from clear_to_close.infrastructure.assistant.llm_client import (
    MAX_OUTPUT_TOKENS,
    LlmError,
    _post,
    parse_json_object,
)

DEFAULT_LOCAL_MODEL = "qwen3:8b"
LOCAL_PREFIX = "local:"
_LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1"})
# Keep the model in memory between requests so later answers are quick.
_KEEP_ALIVE = "30m"


class LocalJsonLlm:
    """Chat completion from a local Ollama server, constrained to JSON output."""

    def __init__(
        self,
        base_url: str,
        model: str | None,
        timeout: float,
        client: httpx.Client | None = None,
    ) -> None:
        if urlsplit(base_url).hostname not in _LOOPBACK:
            raise ValueError("The local model server must be on this machine (loopback only).")
        self._url = f"{base_url.rstrip('/')}/api/chat"
        self._model = model or DEFAULT_LOCAL_MODEL
        # trust_env=False: never route local traffic through a proxy from the environment.
        self._client = client or httpx.Client(timeout=timeout, trust_env=False)

    @property
    def name(self) -> str:
        """``local:<model>``, shown to users as the engine."""
        return f"{LOCAL_PREFIX}{self._model}"

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        """One chat turn; Ollama's ``format: json`` keeps the reply a JSON object."""
        data = _post(
            self._client,
            "Local model",
            self._url,
            {"content-type": "application/json"},
            {
                "model": self._model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "stream": False,
                # Qwen3 and similar "thinking" models otherwise spend the whole token budget
                # reasoning on a CPU and return an empty answer.
                "think": False,
                "format": "json",
                "keep_alive": _KEEP_ALIVE,
                "options": {"temperature": 0.2, "num_predict": MAX_OUTPUT_TOKENS},
            },
        )
        try:
            text = data["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise LlmError("Unexpected local model response.") from exc
        return parse_json_object(str(text))
