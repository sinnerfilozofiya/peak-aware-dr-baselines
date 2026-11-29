import pandas as pd

from peak_aware_dr_baselines.peak_window import (
    PROTOCOL_VERSION,
    ordinary_window_mask,
    primary_peak_window_mask,
    proxy_peak_day_mask,
)


def test_frozen_peak_window_selects_three_hours_on_top_decile_day() -> None:
    index = pd.date_range("2016-01-04", periods=24 * 10, freq="h")
    actual = pd.Series(1.0, index=index)
    actual.loc["2016-01-08 18:00"] = 20.0

    peak_window = primary_peak_window_mask(actual)

    assert PROTOCOL_VERSION == "peak-window-v1.0"
    assert peak_window.sum() == 3
    assert peak_window[peak_window].index.tolist() == [
        pd.Timestamp("2016-01-08 13:00"),
        pd.Timestamp("2016-01-08 14:00"),
        pd.Timestamp("2016-01-08 15:00"),
    ]


def test_proxy_peak_ties_choose_earlier_date_and_ordinary_excludes_peak_day() -> None:
    index = pd.date_range("2016-01-04", periods=24 * 10, freq="h")
    actual = pd.Series(1.0, index=index)
    actual.loc["2016-01-06 18:00"] = 20.0
    actual.loc["2016-01-08 18:00"] = 20.0

    peak_days = proxy_peak_day_mask(actual)
    ordinary = ordinary_window_mask(actual)

    assert peak_days[peak_days].index.normalize().unique().tolist() == [
        pd.Timestamp("2016-01-06")
    ]
    assert ordinary.sum() == 27
    assert not ordinary.loc["2016-01-06"].any()
