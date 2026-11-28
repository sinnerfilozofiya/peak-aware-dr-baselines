"""Leakage-safe features and a peak-weighted Ridge candidate."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


@dataclass(frozen=True)
class PeakWeightedRidgeConfig:
    """Hyperparameters selected only within development data."""

    alpha: float
    peak_weight: float
    peak_quantile: float = 0.90


def build_lagged_features(load: pd.Series) -> pd.DataFrame:
    """Create calendar and lagged-load features available one day ahead."""
    if not isinstance(load.index, pd.DatetimeIndex):
        raise TypeError("load must have a DatetimeIndex")
    if load.index.has_duplicates:
        raise ValueError("load timestamps must be unique")

    values = pd.to_numeric(load, errors="raise").sort_index()
    index = values.index
    hour_angle = 2 * np.pi * index.hour / 24
    weekday_angle = 2 * np.pi * index.day_of_week / 7
    year_angle = 2 * np.pi * (index.day_of_year - 1) / 366
    lagged_one_day = values.shift(24)
    return pd.DataFrame(
        {
            "hour_sin": np.sin(hour_angle),
            "hour_cos": np.cos(hour_angle),
            "weekday_sin": np.sin(weekday_angle),
            "weekday_cos": np.cos(weekday_angle),
            "year_sin": np.sin(year_angle),
            "year_cos": np.cos(year_angle),
            "lag_24h": lagged_one_day,
            "lag_48h": values.shift(48),
            "lag_168h": values.shift(168),
            "prior_24h_mean": lagged_one_day.rolling(24, min_periods=24).mean(),
            "prior_7d_mean": lagged_one_day.rolling(168, min_periods=168).mean(),
        },
        index=index,
    )


def retrospective_peak_day_mask(
    actual: pd.Series,
    *,
    fraction: float = 0.10,
) -> pd.Series:
    """Label the largest daily maxima with deterministic date tie-breaking."""
    if not isinstance(actual.index, pd.DatetimeIndex):
        raise TypeError("actual must have a DatetimeIndex")
    if not 0 < fraction <= 1:
        raise ValueError("fraction must be in (0, 1]")
    daily_max = actual.groupby(actual.index.normalize()).max()
    if daily_max.empty:
        raise ValueError("actual must contain at least one day")
    count = max(1, int(np.ceil(len(daily_max) * fraction)))
    ranking = (
        daily_max.rename("daily_max")
        .rename_axis("date")
        .reset_index()
        .sort_values(
            ["daily_max", "date"],
            ascending=[False, True],
            kind="mergesort",
        )
    )
    selected_dates = pd.DatetimeIndex(ranking.head(count)["date"])
    return pd.Series(
        actual.index.normalize().isin(selected_dates),
        index=actual.index,
        name="peak_day",
    )


def fit_peak_weighted_ridge(
    features: pd.DataFrame,
    target: pd.Series,
    config: PeakWeightedRidgeConfig,
) -> tuple[Pipeline, float]:
    """Fit Ridge with extra weight on high training-fold loads."""
    if not features.index.equals(target.index):
        raise ValueError("features and target indexes must match")
    if len(features) == 0:
        raise ValueError("training data must not be empty")
    if not np.isfinite(features.to_numpy(dtype=float)).all():
        raise ValueError("features must be finite")
    if not np.isfinite(target.to_numpy(dtype=float)).all():
        raise ValueError("target must be finite")
    if config.alpha < 0:
        raise ValueError("alpha must be non-negative")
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
    model = Pipeline(
        [
            ("scale", StandardScaler()),
            ("ridge", Ridge(alpha=config.alpha)),
        ]
    )
    model.fit(features, target, ridge__sample_weight=sample_weight)
    return model, threshold
