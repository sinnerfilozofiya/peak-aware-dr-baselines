import numpy as np
import pandas as pd

from peak_aware_dr_baselines.models.peak_weighted_ridge import (
    PeakWeightedRidgeConfig,
    build_lagged_features,
    fit_peak_weighted_ridge,
    retrospective_peak_day_mask,
)


def test_target_day_load_cannot_change_target_day_features() -> None:
    index = pd.date_range("2016-01-01", periods=24 * 12, freq="h")
    load = pd.Series(np.arange(len(index), dtype=float), index=index)
    target_day = pd.Timestamp("2016-01-12")
    target_index = pd.date_range(target_day, periods=24, freq="h")

    original = build_lagged_features(load).loc[target_index]
    changed = load.copy()
    changed.loc[changed.index >= target_day] = 1_000_000.0
    perturbed = build_lagged_features(changed).loc[target_index]

    pd.testing.assert_frame_equal(original, perturbed)


def test_peak_day_mask_selects_largest_daily_max_with_date_tie_break() -> None:
    index = pd.date_range("2016-01-01", periods=24 * 10, freq="h")
    actual = pd.Series(1.0, index=index)
    actual.loc["2016-01-03 12:00"] = 10.0
    actual.loc["2016-01-05 12:00"] = 10.0

    mask = retrospective_peak_day_mask(actual, fraction=0.10)

    selected_days = mask[mask].index.normalize().unique()
    assert selected_days.tolist() == [pd.Timestamp("2016-01-03")]


def test_peak_weight_raises_fit_toward_high_training_loads() -> None:
    index = pd.date_range("2016-01-01", periods=20, freq="h")
    features = pd.DataFrame({"constant_feature": np.zeros(20)}, index=index)
    target = pd.Series([1.0] * 18 + [10.0, 10.0], index=index)

    unweighted, _ = fit_peak_weighted_ridge(
        features,
        target,
        PeakWeightedRidgeConfig(alpha=1.0, peak_weight=1.0),
    )
    weighted, threshold = fit_peak_weighted_ridge(
        features,
        target,
        PeakWeightedRidgeConfig(alpha=1.0, peak_weight=10.0),
    )

    assert threshold > 1.0
    assert weighted.predict(features).mean() > unweighted.predict(features).mean()
