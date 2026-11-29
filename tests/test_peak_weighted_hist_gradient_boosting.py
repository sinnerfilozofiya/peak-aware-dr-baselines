import numpy as np
import pandas as pd

from peak_aware_dr_baselines.models.peak_weighted_hist_gradient_boosting import (
    PeakWeightedHistGradientBoostingConfig,
    fit_peak_weighted_hist_gradient_boosting,
)


def test_peak_weight_raises_constant_feature_fit_toward_high_loads() -> None:
    index = pd.date_range("2016-01-01", periods=200, freq="h")
    features = pd.DataFrame({"constant": np.zeros(len(index))}, index=index)
    target = pd.Series([1.0] * 180 + [10.0] * 20, index=index)

    unweighted, _ = fit_peak_weighted_hist_gradient_boosting(
        features,
        target,
        PeakWeightedHistGradientBoostingConfig(
            max_iter=5,
            min_samples_leaf=5,
            peak_weight=1.0,
        ),
    )
    weighted, threshold = fit_peak_weighted_hist_gradient_boosting(
        features,
        target,
        PeakWeightedHistGradientBoostingConfig(
            max_iter=5,
            min_samples_leaf=5,
            peak_weight=3.0,
        ),
    )

    assert threshold > 1.0
    assert weighted.predict(features).mean() > unweighted.predict(features).mean()


def test_histogram_boosting_is_deterministic_for_fixed_seed() -> None:
    index = pd.date_range("2016-01-01", periods=240, freq="h")
    features = pd.DataFrame(
        {
            "hour": index.hour,
            "weekday": index.day_of_week,
        },
        index=index,
    )
    target = pd.Series(
        5 + np.square(index.hour.to_numpy() - 12) / 20,
        index=index,
    )
    config = PeakWeightedHistGradientBoostingConfig(
        max_iter=10,
        min_samples_leaf=5,
    )

    first, _ = fit_peak_weighted_hist_gradient_boosting(features, target, config)
    second, _ = fit_peak_weighted_hist_gradient_boosting(features, target, config)

    np.testing.assert_allclose(first.predict(features), second.predict(features))
