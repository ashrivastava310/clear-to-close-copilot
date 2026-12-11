"""Trains the delay and cause models on closed synthetic orders and registers them.

- Delay model: binary LightGBM classifier, "will this order miss its scheduled close?"
- Cause model: multiclass LightGBM classifier on delayed orders, "what will hold it up?"

Evaluation uses a time split (oldest 80% train, newest 20% test) so the test set is "the
future". Metrics on synthetic data prove the pipeline, not real-world accuracy (ADR-0005).
Both models are then refitted on all data and saved as LightGBM text files.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.features import FEATURE_NAMES
from clear_to_close.infrastructure.ml.feature_builder import (
    build_features,
    outcome,
    training_snapshot,
)
from clear_to_close.infrastructure.persistence.models import (
    CountyModel,
    ModelVersionModel,
    OrderModel,
)

logger = logging.getLogger(__name__)

DELAY_MODEL = "delay"
CAUSE_MODEL = "cause"
TEST_SHARE = 0.2
TOP_SHARE = 0.2
CAUSE_CLASSES: tuple[str, ...] = tuple(c.value for c in DelayCause)

_PARAMS: dict[str, Any] = {
    "n_estimators": 300,
    "learning_rate": 0.05,
    "num_leaves": 31,
    "min_child_samples": 30,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "verbose": -1,
}


@dataclass(slots=True)
class TrainingResult:
    """What a training run produced."""

    version: str
    delay_metrics: dict[str, float]
    cause_metrics: dict[str, float]
    artifacts: list[Path] = field(default_factory=list)


def load_orders(session: Session, *, closed: bool) -> list[OrderModel]:
    """Orders with everything feature building needs, loaded in a few queries."""
    query = (
        select(OrderModel)
        .options(
            selectinload(OrderModel.title_record),
            selectinload(OrderModel.tax_record),
            selectinload(OrderModel.title_items),
            selectinload(OrderModel.conditions),
            selectinload(OrderModel.documents),
            selectinload(OrderModel.status_history),
        )
        .where(
            OrderModel.actual_close_date.is_not(None)
            if closed
            else OrderModel.actual_close_date.is_(None)
        )
        .order_by(OrderModel.opened_at)
    )
    return list(session.scalars(query))


def county_backlogs(session: Session) -> dict[int, int]:
    """County id -> recording backlog in days."""
    rows = session.execute(select(CountyModel.id, CountyModel.recording_backlog_days)).all()
    return {int(county_id): int(days) for county_id, days in rows}


def _dataset(session: Session) -> tuple[pd.DataFrame, np.ndarray, list[str | None]]:
    backlog = county_backlogs(session)
    rows, delayed, causes = [], [], []
    for order in load_orders(session, closed=True):
        rows.append(build_features(order, training_snapshot(order), backlog[order.county_id]))
        is_delayed, cause = outcome(order)
        delayed.append(int(is_delayed))
        causes.append(cause.value if cause else None)
    return pd.DataFrame(rows, columns=list(FEATURE_NAMES)), np.array(delayed), causes


def _precision_at_top(y_true: np.ndarray, scores: np.ndarray, share: float) -> float:
    k = max(1, int(len(scores) * share))
    top = np.argsort(-scores)[:k]
    return float(y_true[top].mean())


CALIBRATION_EDGES = (0.0, 0.1, 0.2, 0.35, 0.5, 0.7, 1.0)
TOP_DRIVERS = 8


def calibration_bins(y_true: np.ndarray, scores: np.ndarray) -> list[dict[str, float]]:
    """Predicted vs actual delay rate per score band on held-out orders (for Insights)."""
    bins: list[dict[str, float]] = []
    for low, high in pairwise(CALIBRATION_EDGES):
        mask = (scores >= low) & ((scores < high) if high < 1 else (scores <= high))
        if mask.any():
            bins.append(
                {
                    "low": low,
                    "high": high,
                    "orders": float(mask.sum()),
                    "predicted": float(scores[mask].mean()),
                    "actual": float(y_true[mask].mean()),
                }
            )
    return bins


def driver_shares(model: lgb.LGBMClassifier) -> list[dict[str, float | str]]:
    """Each feature's share of the model's total split gain, largest first."""
    gains = np.asarray(model.booster_.feature_importance(importance_type="gain"), dtype=float)
    total = float(gains.sum()) or 1.0
    ranked = sorted(zip(FEATURE_NAMES, gains, strict=True), key=lambda p: -p[1])
    return [{"feature": name, "share": float(g / total)} for name, g in ranked[:TOP_DRIVERS]]


def train_models(
    session: Session, model_dir: Path, now: datetime, seed: int = 42
) -> TrainingResult:
    """Train, evaluate, save and register both models. Commits nothing; the caller does."""
    x, y, causes = _dataset(session)
    if len(x) < 100 or y.sum() < 20:  # noqa: PLR2004
        raise ValueError("Not enough closed orders to train; generate synthetic data first.")
    split = int(len(x) * (1 - TEST_SHARE))
    params = {**_PARAMS, "random_state": seed}

    # Delay model: evaluate on the newest orders, then refit on everything.
    probe = lgb.LGBMClassifier(**params).fit(x.iloc[:split], y[:split])
    test_scores = np.asarray(probe.predict_proba(x.iloc[split:]))[:, 1]
    delay_metrics = {
        "rows": float(len(x)),
        "delay_rate": float(y.mean()),
        "test_auc": float(roc_auc_score(y[split:], test_scores)),
        "test_precision_top_20pct": _precision_at_top(y[split:], test_scores, TOP_SHARE),
        "test_brier": float(brier_score_loss(y[split:], test_scores)),
    }
    delay_model = lgb.LGBMClassifier(**params).fit(x, y)
    # Extra keys for the Insights page (Phase 6); scoring does not use them.
    insights = {
        "calibration": calibration_bins(y[split:], test_scores),
        "drivers": driver_shares(delay_model),
        "test_rows": float(len(x) - split),
    }

    # Cause model: only delayed orders have a cause.
    mask = y == 1
    xc = x[mask].reset_index(drop=True)
    yc = np.array([CAUSE_CLASSES.index(c) for c in np.array(causes, dtype=object)[mask]])
    csplit = int(len(xc) * (1 - TEST_SHARE))
    cause_params = {**params, "objective": "multiclass", "num_class": len(CAUSE_CLASSES)}
    cprobe = lgb.LGBMClassifier(**cause_params).fit(xc.iloc[:csplit], yc[:csplit])
    cause_metrics = {
        "rows": float(len(xc)),
        "test_accuracy": float(accuracy_score(yc[csplit:], cprobe.predict(xc.iloc[csplit:]))),
        "majority_baseline": float(np.max(np.bincount(yc[csplit:])) / max(1, len(yc[csplit:]))),
    }
    cause_model = lgb.LGBMClassifier(**cause_params).fit(xc, yc)

    version = now.strftime("v%Y%m%d-%H%M%S")
    model_dir.mkdir(parents=True, exist_ok=True)
    delay_path = model_dir / f"{DELAY_MODEL}-{version}.txt"
    cause_path = model_dir / f"{CAUSE_MODEL}-{version}.txt"
    delay_model.booster_.save_model(str(delay_path))
    cause_model.booster_.save_model(str(cause_path))

    session.execute(update(ModelVersionModel).values(is_active=False))
    session.add_all(
        [
            ModelVersionModel(
                model_name=DELAY_MODEL,
                version=version,
                trained_at=now,
                is_active=True,
                artifact_path=delay_path.name,
                metrics_json={**delay_metrics, **insights, "features": list(FEATURE_NAMES)},
            ),
            ModelVersionModel(
                model_name=CAUSE_MODEL,
                version=version,
                trained_at=now,
                is_active=True,
                artifact_path=cause_path.name,
                metrics_json={**cause_metrics, "classes": list(CAUSE_CLASSES)},
            ),
        ]
    )
    session.flush()
    logger.info(
        "Models trained",
        extra={
            "version": version,
            **delay_metrics,
            "cause_accuracy": cause_metrics["test_accuracy"],
        },
    )
    return TrainingResult(version, delay_metrics, cause_metrics, [delay_path, cause_path])
