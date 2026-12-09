"""Configures the root logger once at application start-up."""

from __future__ import annotations

import logging
import sys

from clear_to_close.infrastructure.config import LogFormat, Settings
from clear_to_close.infrastructure.logging.filters import RedactSecretsFilter, RequestIdFilter
from clear_to_close.infrastructure.logging.formatters import ConsoleFormatter, JsonFormatter

_NOISY_LOGGERS = ("uvicorn.access", "sqlalchemy.engine", "httpx")


def configure_logging(settings: Settings) -> None:
    """Route all logs through one handler with correlation IDs and redaction."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        JsonFormatter() if settings.log_format is LogFormat.JSON else ConsoleFormatter()
    )
    handler.addFilter(RequestIdFilter())
    handler.addFilter(RedactSecretsFilter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(settings.log_level)

    # Our request middleware logs every request, so uvicorn's access log is redundant.
    for name in _NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
