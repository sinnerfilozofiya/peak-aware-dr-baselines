import numpy as np
import pandas as pd
import pytest

from peak_aware_dr_baselines.baselines.day_matching import (
    ten_prior_weekday_full_days,
    ten_prior_weekday_mean,
)


def _hourly_business_days(start: str, periods: int) -> pd.Series:
    days = pd.bdate_range(start, periods=periods)
    index = pd.DatetimeIndex(
        [day + pd.Timedelta(hours=hour) for day in days for hour in range(24)]
    )
    values = [
        float(day_number + hour) for day_number in range(periods) for hour in range(24)
    ]
    return pd.Series(values, index=index, name="load")


def test_averages_same_hours_from_ten_prior_weekdays() -> None:
    load = _hourly_business_days("2016-01-04", periods=11)
    target_day = pd.Timestamp("2016-01-18")
    target_index = pd.date_range(target_day, periods=24, freq="h")

    result = ten_prior_weekday_mean(load, target_index)

    expected = np.arange(24, dtype=float) + 4.5
    np.testing.assert_allclose(result.values.to_numpy(), expected)
    assert len(result.candidate_dates) == 10
    assert max(result.candidate_dates) < target_day


def test_target_and_future_values_cannot_change_prediction() -> None:
    load = _hourly_business_days("2016-01-04", periods=12)
    target_day = pd.Timestamp("2016-01-18")
    target_index = pd.date_range(target_day, periods=24, freq="h")

    original = ten_prior_weekday_mean(load, target_index)
    changed = load.copy()
    changed.loc[changed.index >= target_day] = 1_000_000.0
    perturbed = ten_prior_weekday_mean(changed, target_index)

    pd.testing.assert_series_equal(original.values, perturbed.values)
    assert original.candidate_dates == perturbed.candidate_dates


def test_weekends_are_never_candidates() -> None:
    load = _hourly_business_days("2016-01-04", periods=11)
    weekend = pd.date_range("2016-01-09", periods=48, freq="h")
    load = pd.concat([load, pd.Series(999_999.0, index=weekend)]).sort_index()
    target_index = pd.date_range("2016-01-18", periods=24, freq="h")

    result = ten_prior_weekday_mean(load, target_index)

    assert all(day.day_of_week < 5 for day in result.candidate_dates)
    assert result.values.max() < 999_999.0


def test_incomplete_candidate_is_skipped_deterministically() -> None:
    load = _hourly_business_days("2016-01-01", periods=12)
    missing_day = pd.Timestamp("2016-01-14")
    load = load.drop(missing_day + pd.Timedelta(hours=8))
    target_index = pd.date_range("2016-01-18", periods=24, freq="h")

    result = ten_prior_weekday_mean(load, target_index)

    assert missing_day not in result.candidate_dates
    assert len(result.candidate_dates) == 10


def test_rejects_insufficient_history_and_duplicate_timestamps() -> None:
    load = _hourly_business_days("2016-01-04", periods=5)
    target_index = pd.date_range("2016-01-11", periods=24, freq="h")

    with pytest.raises(ValueError, match="only 5 complete"):
        ten_prior_weekday_mean(load, target_index)

    duplicate = pd.concat([load, load.iloc[[0]]])
    with pytest.raises(ValueError, match="unique"):
        ten_prior_weekday_mean(duplicate, target_index)


def test_full_day_batch_matches_single_day_predictions() -> None:
    load = _hourly_business_days("2016-01-04", periods=15)

    batch = ten_prior_weekday_full_days(load)

    assert len(batch.target_dates) == 5
    for row, target_day in enumerate(batch.target_dates):
        target_index = pd.date_range(target_day, periods=24, freq="h")
        single = ten_prior_weekday_mean(load, target_index)
        np.testing.assert_allclose(batch.values[row], single.values)
        assert batch.candidate_dates[row] == single.candidate_dates


def test_full_day_batch_skips_incomplete_weekdays() -> None:
    load = _hourly_business_days("2016-01-01", periods=13)
    incomplete_day = pd.Timestamp("2016-01-14")
    load.loc[incomplete_day + pd.Timedelta(hours=8)] = np.nan

    batch = ten_prior_weekday_full_days(load)

    assert incomplete_day not in batch.target_dates
    assert all(
        incomplete_day not in candidate_dates
        for candidate_dates in batch.candidate_dates
    )


def test_full_day_batch_requires_complete_hourly_source_days() -> None:
    load = _hourly_business_days("2016-01-04", periods=11)
    shifted = load.copy()
    shifted.index = shifted.index + pd.Timedelta(minutes=30)

    with pytest.raises(ValueError, match="exactly 24 hourly"):
        ten_prior_weekday_full_days(shifted)
