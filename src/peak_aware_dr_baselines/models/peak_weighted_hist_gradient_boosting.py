"""Peak-weighted nonlinear histogram gradient boosting."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor


@dataclass(frozen=True)
class PeakWeightedHistGradientBoostingConfig:
    """Fixed exploratory configuration selected before the 2016 run."""

    learning_rate: float = 0.05
    max_iter: int = 60
    max_leaf_nodes: int = 15
    min_samples_leaf: int = 40
    l2_regularization: float = 1.0
    peak_weight: float = 3.0
    peak_quantile: float = 0.90
    random_state: int = 20261128


def fit_peak_weighted_hist_gradient_boosting(
    features: pd.DataFrame,
    target: pd.Series,
    config: PeakWeightedHistGradientBoostingConfig,
) -> tuple[HistGradientBoostingRegressor, float]:
    """Fit a deterministic nonlinear model with training-fold peak weights."""
    if not features.index.equals(target.index):
        raise ValueError("features and target indexes must match")
    if len(features) == 0:
        raise ValueError("training data must not be empty")
    if not np.isfinite(features.to_numpy(dtype=float)).all():
        raise ValueError("features must be finite")
    if not np.isfinite(target.to_numpy(dtype=float)).all():
        raise ValueError("target must be finite")
    if config.learning_rate <= 0:
        raise ValueError("learning_rate must be positive")
    if config.max_iter < 1:
        raise ValueError("max_iter must be at least one")
    if config.max_leaf_nodes < 2:
        raise ValueError("max_leaf_nodes must be at least two")
    if config.min_samples_leaf < 1:
        raise ValueError("min_samples_leaf must be at least one")
    if config.l2_regularization < 0:
        raise ValueError("l2_regularization must be non-negative")
    if config.peak_weight < 1:
        raise ValueError("peak_weight must be at least one")
    if not 0 < config.peak_quantile < 1:
        raise ValueError("peak_quantile must be in (0, 1)")

    threshold = float(target.quantile(config.peak_quantile))
    sample_weight = np.where(
        target.to_numpy(dtype=float) >= threshold,
        config.peak_weight,
        1.0,
    )
    model = HistGradientBoostingRegressor(
        loss="squared_error",
        learning_rate=config.learning_rate,
        max_iter=config.max_iter,
        max_leaf_nodes=config.max_leaf_nodes,
        min_samples_leaf=config.min_samples_leaf,
        l2_regularization=config.l2_regularization,
        early_stopping=False,
        random_state=config.random_state,
    )
    model.fit(features, target, sample_weight=sample_weight)
    return model, threshold
