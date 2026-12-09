"""Keeps the active risk model in memory and reloads it after retraining."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from clear_to_close.infrastructure.ml.risk_model import LightGbmRiskModel

logger = logging.getLogger(__name__)


class ActiveModelProvider:
    """Loads the active model lazily, once; thread-safe."""

    def __init__(self, session_factory: sessionmaker[Session], model_dir: Path) -> None:
        self._sessions = session_factory
        self._model_dir = model_dir
        self._model: LightGbmRiskModel | None = None
        self._loaded = False
        self._lock = threading.Lock()

    def current(self) -> LightGbmRiskModel | None:
        """The active model, or None if none is trained."""
        if not self._loaded:
            self.reload()
        return self._model

    def reload(self) -> None:
        """Load whatever model version is active now."""
        with self._lock:
            self._model = LightGbmRiskModel.load_active(self._sessions, self._model_dir)
            self._loaded = True
        logger.info(
            "Risk model loaded",
            extra={"model_version": self._model.version if self._model else None},
        )
