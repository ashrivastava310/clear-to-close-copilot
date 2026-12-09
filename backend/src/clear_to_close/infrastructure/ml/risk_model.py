"""LightGBM implementation of the RiskModel port.

Explanations use LightGBM's built-in TreeSHAP contributions (`pred_contrib=True`), which are in
log-odds. To show them as percentage points that add up exactly, factors are applied one by one
from the base rate, largest first, converting the running log-odds to a probability each step.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

import lightgbm as lgb
import numpy as np
from sqlalchemy import select, true
from sqlalchemy.orm import Session, sessionmaker

from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.features import (
    FEATURE_NAMES,
    RESOLUTION_FOR_FEATURE,
    OrderFeatures,
    describe,
)
from clear_to_close.domain.risk import DelayProbability
from clear_to_close.domain.scoring import RiskAssessment, RiskFactor
from clear_to_close.infrastructure.ml.training import CAUSE_MODEL, DELAY_MODEL
from clear_to_close.infrastructure.persistence.models import ModelVersionModel

MAX_FACTORS = 7
MIN_POINTS = 0.5  # factors smaller than half a point are grouped as "Other factors"
OTHER = "_other"


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


class LightGbmRiskModel:
    """Scores orders with the active delay and cause models."""

    def __init__(
        self, delay: lgb.Booster, cause: lgb.Booster, classes: Sequence[str], version: str
    ) -> None:
        self._delay = delay
        self._cause = cause
        self._classes = [DelayCause(c) for c in classes]
        self._version = version

    @property
    def version(self) -> str:
        """Version string of the active models."""
        return self._version

    @classmethod
    def load_active(
        cls, session_factory: sessionmaker[Session], model_dir: Path
    ) -> LightGbmRiskModel | None:
        """The active models, or None if none have been trained yet."""
        with session_factory() as session:
            rows = {
                r.model_name: r
                for r in session.scalars(
                    select(ModelVersionModel).where(ModelVersionModel.is_active == true())
                )
            }
        delay, cause = rows.get(DELAY_MODEL), rows.get(CAUSE_MODEL)
        if delay is None or cause is None:
            return None
        delay_file, cause_file = model_dir / delay.artifact_path, model_dir / cause.artifact_path
        if not delay_file.exists() or not cause_file.exists():
            return None
        return cls(
            lgb.Booster(model_file=str(delay_file)),
            lgb.Booster(model_file=str(cause_file)),
            cause.metrics_json["classes"],
            delay.version,
        )

    def assess(self, features: OrderFeatures) -> RiskAssessment:
        """Probability, likely cause and ledger factors for one order."""
        row = np.array([[float(features[name]) for name in FEATURE_NAMES]])
        contrib = self._delay.predict(row, pred_contrib=True)[0]
        base_logit, shap = float(contrib[-1]), contrib[:-1]

        order = sorted(range(len(shap)), key=lambda i: -abs(shap[i]))
        factors: list[RiskFactor] = []
        logit, previous = base_logit, _sigmoid(base_logit)
        other_points = 0.0
        for rank, i in enumerate(order):
            logit += float(shap[i])
            current = _sigmoid(logit)
            points = (current - previous) * 100
            previous = current
            name = FEATURE_NAMES[i]
            if rank < MAX_FACTORS and abs(points) >= MIN_POINTS:
                value = float(features[name])
                factors.append(
                    RiskFactor(
                        name, value, describe(name, value), points, RESOLUTION_FOR_FEATURE.get(name)
                    )
                )
            else:
                other_points += points
        if abs(other_points) >= 0.05:  # noqa: PLR2004
            factors.append(RiskFactor(OTHER, 0.0, "Other factors combined", other_points))

        cause_probs = np.asarray(self._cause.predict(row))[0]
        best = int(np.argmax(cause_probs))
        return RiskAssessment(
            probability=DelayProbability(min(1.0, max(0.0, previous))),
            base_rate=_sigmoid(base_logit),
            cause=self._classes[best],
            cause_confidence=float(cause_probs[best]),
            factors=tuple(factors),
            model_version=self._version,
        )
