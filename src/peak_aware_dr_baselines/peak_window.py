"""Frozen proxy peak-day and peak-window endpoint for the course project."""

from __future__ import annotations

import pandas as pd

from peak_aware_dr_baselines.models.peak_weighted_ridge import (
    retrospective_peak_day_mask,
)

PROTOCOL_VERSION = "peak-window-v1.0"
PEAK_DAY_FRACTION = 0.10
PEAK_WINDOW_START_HOUR = 13
PEAK_WINDOW_END_HOUR = 16


def proxy_peak_day_mask(actual: pd.Series) -> pd.Series:
    """Return the frozen top-decile retrospective proxy-day labels.

    ``actual`` must contain only the complete eligible days in one validation
    or evaluation block. Daily maxima are ranked descending and equal maxima
    are resolved by earlier date, as implemented by
    :func:`retrospective_peak_day_mask`.
    """
    return retrospective_peak_day_mask(actual, fraction=PEAK_DAY_FRACTION)


def primary_peak_window_mask(actual: pd.Series) -> pd.Series:
    """Select 13:00, 14:00, and 15:00 on frozen proxy peak days."""
    peak_days = proxy_peak_day_mask(actual)
    window_hours = (actual.index.hour >= PEAK_WINDOW_START_HOUR) & (
        actual.index.hour < PEAK_WINDOW_END_HOUR
    )
    return pd.Series(
        peak_days.to_numpy() & window_hours,
        index=actual.index,
        name="primary_peak_window",
    )


def ordinary_window_mask(actual: pd.Series) -> pd.Series:
    """Select the primary clock window on eligible non-proxy-peak days."""
    peak_days = proxy_peak_day_mask(actual)
    window_hours = (actual.index.hour >= PEAK_WINDOW_START_HOUR) & (
        actual.index.hour < PEAK_WINDOW_END_HOUR
    )
    return pd.Series(
        ~peak_days.to_numpy() & window_hours,
        index=actual.index,
        name="ordinary_window",
    )
