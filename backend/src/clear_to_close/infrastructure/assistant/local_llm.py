"""An open-weights model served on this machine by Ollama (ADR-0012).

Same ``JsonLlm`` contract as the external providers, so every AI feature and its offline
fallback work unchanged. The server must be on a loopback address: prompts never leave the
machine. Prompts and replies are never logged, only status and timing.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from typing import Any
from urllib.parse import urlsplit

import httpx

from clear_to_close.infrastructure.assistant.llm_client import (
    MAX_OUTPUT_TOKENS,
    LlmError,
    parse_json_object,
)

logger = logging.getLogger(__name__)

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
        # The whole answer must arrive within this many seconds, however the model streams it.
        self._budget = timeout
        # trust_env=False: never route local traffic through a proxy from the environment.
        self._client = client or httpx.Client(
            timeout=httpx.Timeout(timeout, connect=5.0), trust_env=False
        )

    @property
    def name(self) -> str:
        """``local:<model>``, shown to users as the engine."""
        return f"{LOCAL_PREFIX}{self._model}"

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        """One chat turn; Ollama's ``format: json`` keeps the reply a JSON object.

        The reply is streamed so the time limit covers the whole answer. When the limit passes,
        the connection is closed, which also makes Ollama drop the job, so a slow answer never
        queues up behind the next request. Raises LlmError; the caller then falls back.
        """
        body = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": True,
            # Qwen3 and similar "thinking" models otherwise spend the whole token budget
            # reasoning on a CPU and return an empty answer.
            "think": False,
            "format": "json",
            "keep_alive": _KEEP_ALIVE,
            "options": {"temperature": 0.2, "num_predict": MAX_OUTPUT_TOKENS},
        }
        started = time.monotonic()
        parts: list[str] = []
        timed_out = threading.Event()
        try:
            with self._client.stream(
                "POST", self._url, headers={"content-type": "application/json"}, json=body
            ) as response:
                # A watchdog closes the stream at the deadline, even while the model is silent.
                def stop() -> None:
                    timed_out.set()
                    response.close()

                watchdog = threading.Timer(self._budget, stop)
                watchdog.daemon = True
                watchdog.start()
                try:
                    if response.status_code != httpx.codes.OK:
                        raise LlmError(f"Local model returned HTTP {response.status_code}.")
                    for line in response.iter_lines():
                        if timed_out.is_set() or time.monotonic() - started > self._budget:
                            timed_out.set()
                            break
                        if line.strip() and self._read_chunk(line, parts):
                            break
                finally:
                    watchdog.cancel()
        except httpx.HTTPError as exc:
            if not timed_out.is_set():
                self._log(started, "unreachable")
                raise LlmError("Local model could not be reached.") from exc
        if timed_out.is_set():
            self._log(started, "timed_out")
            raise LlmError(f"Local model took longer than {self._budget:.0f} seconds.")
        self._log(started, "ok")
        return parse_json_object("".join(parts))

    @staticmethod
    def _read_chunk(line: str, parts: list[str]) -> bool:
        """Adds one streamed chunk's text to ``parts``; True when the model says it is done."""
        try:
            chunk = json.loads(line)
        except json.JSONDecodeError as exc:
            raise LlmError("Unexpected local model response.") from exc
        if not isinstance(chunk, dict):
            raise LlmError("Unexpected local model response.")
        if "error" in chunk:
            raise LlmError("The local model reported an error.")
        message = chunk.get("message")
        if isinstance(message, dict):
            parts.append(str(message.get("content", "")))
        return bool(chunk.get("done"))

    def _log(self, started: float, outcome: str) -> None:
        # Status and timing only: prompts and replies are never logged.
        logger.info(
            "LLM call",
            extra={
                "provider": "Local model",
                "outcome": outcome,
                "elapsed_ms": round((time.monotonic() - started) * 1000),
            },
        )
