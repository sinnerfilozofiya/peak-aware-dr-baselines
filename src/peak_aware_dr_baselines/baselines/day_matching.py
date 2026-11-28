"""Leakage-safe historical day-matching baselines."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class DayMatchingPrediction:
    """A baseline prediction and the historical dates used to create it."""

    values: pd.Series
    candidate_dates: tuple[pd.Timestamp, ...]


@dataclass(frozen=True)
class FullDayPredictions:
    """All evaluable full-day predictions for one building."""

    target_dates: pd.DatetimeIndex
    actual: np.ndarray
    values: np.ndarray
    candidate_dates: tuple[tuple[pd.Timestamp, ...], ...]


def ten_prior_weekday_mean(
    load: pd.Series,
    target_index: pd.DatetimeIndex,
    *,
    n_days: int = 10,
) -> DayMatchingPrediction:
    """Average the same clock hours from the prior complete weekdays.

    Candidate dates are considered from most recent to oldest. A date is used
    only when every requested target clock hour has a finite value. Target-day
    and future values are never read into the candidate matrix.

    Holidays are not removed here because the project has not yet selected a
    versioned holiday calendar. Morning adjustment is also intentionally
    separate.
    """
    if not isinstance(load.index, pd.DatetimeIndex):
        raise TypeError("load must have a DatetimeIndex")
    if not isinstance(target_index, pd.DatetimeIndex):
        raise TypeError("target_index must be a DatetimeIndex")
    if load.index.has_duplicates:
        raise ValueError("load timestamps must be unique")
    if target_index.empty:
        raise ValueError("target_index must contain at least one timestamp")
    if target_index.has_duplicates:
        raise ValueError("target_index timestamps must be unique")
    if n_days < 1:
        raise ValueError("n_days must be at least one")

    target_days = target_index.normalize().unique()
    if len(target_days) != 1:
        raise ValueError("all target timestamps must belong to one local day")
    target_day = pd.Timestamp(target_days[0])
    if target_day.day_of_week >= 5:
        raise ValueError("the ten-prior-weekday baseline requires a weekday target")

    numeric_load = pd.to_numeric(load, errors="raise").sort_index()
    history = numeric_load.loc[numeric_load.index < target_day]
    clock_offsets = target_index - target_day
    historical_days = sorted(
        {
            pd.Timestamp(day)
            for day in history.index.normalize().unique()
            if pd.Timestamp(day).day_of_week < 5
        },
        reverse=True,
    )

    candidate_dates: list[pd.Timestamp] = []
    candidate_values: list[np.ndarray] = []
    for candidate_day in historical_days:
        candidate_index = pd.DatetimeIndex(candidate_day + clock_offsets)
        values = history.reindex(candidate_index).to_numpy(dtype=np.float64)
        if np.isfinite(values).all():
            candidate_dates.append(candidate_day)
            candidate_values.append(values)
        if len(candidate_dates) == n_days:
            break

    if len(candidate_dates) < n_days:
        raise ValueError(
            f"only {len(candidate_dates)} complete prior weekdays are available; "
            f"{n_days} are required"
        )

    prediction = pd.Series(
        np.mean(np.vstack(candidate_values), axis=0),
        index=target_index,
        name="baseline",
    )
    return DayMatchingPrediction(
        values=prediction,
        candidate_dates=tuple(sorted(candidate_dates)),
    )


def ten_prior_weekday_full_days(
    load: pd.Series,
    *,
    n_days: int = 10,
) -> FullDayPredictions:
    """Predict every complete weekday after ``n_days`` complete predecessors.

    This is the fleet-evaluation counterpart to :func:`ten_prior_weekday_mean`.
    It applies the same candidate rule but uses cumulative sums for efficiency.
    Incomplete weekdays are skipped as candidates and targets.
    """
    if not isinstance(load.index, pd.DatetimeIndex):
        raise TypeError("load must have a DatetimeIndex")
    if load.index.has_duplicates:
        raise ValueError("load timestamps must be unique")
    if n_days < 1:
        raise ValueError("n_days must be at least one")

    numeric_load = pd.to_numeric(load, errors="raise").sort_index()
    index = numeric_load.index
    normalized = index.normalize()
    unique_days = pd.DatetimeIndex(normalized.unique())
    day_codes = pd.factorize(normalized, sort=False)[0]
    counts = np.bincount(day_codes, minlength=len(unique_days))
    expected_hours = np.tile(np.arange(24), len(unique_days))
    if (
        not np.all(counts == 24)
        or len(index) != len(expected_hours)
        or not np.array_equal(index.hour, expected_hours)
        or not np.all(index.minute == 0)
        or not np.all(index.second == 0)
    ):
        raise ValueError(
            "full-day evaluation requires exactly 24 hourly timestamps per source day"
        )

    daily = numeric_load.to_numpy(dtype=np.float64).reshape(len(unique_days), 24)
    weekday_mask = unique_days.day_of_week < 5
    complete_mask = np.isfinite(daily).all(axis=1)
    usable_mask = weekday_mask & complete_mask
    usable_dates = unique_days[usable_mask]
    usable_values = daily[usable_mask]
    if len(usable_dates) <= n_days:
        available = max(0, len(usable_dates) - 1)
        raise ValueError(
            f"only {available} evaluable target days are available after "
            f"requiring {n_days} complete prior weekdays"
        )

    cumulative = np.vstack(
        [np.zeros((1, 24), dtype=np.float64), np.cumsum(usable_values, axis=0)]
    )
    predictions = (
        cumulative[n_days : len(usable_values)]
        - cumulative[: len(usable_values) - n_days]
    ) / n_days
    targets = usable_values[n_days:]
    target_dates = usable_dates[n_days:]
    candidates = tuple(
        tuple(pd.Timestamp(day) for day in usable_dates[index - n_days : index])
        for index in range(n_days, len(usable_dates))
    )
    return FullDayPredictions(
        target_dates=target_dates,
        actual=targets,
        values=predictions,
        candidate_dates=candidates,
    )
