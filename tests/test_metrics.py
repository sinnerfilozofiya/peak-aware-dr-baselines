import numpy as np
import pytest

from peak_aware_dr_baselines.metrics import cv_rmse, mae, nmbe


def test_underprediction_has_positive_nmbe() -> None:
    actual = [10.0, 20.0]
    prediction = [8.0, 18.0]

    assert nmbe(actual, prediction) == pytest.approx(100 * 4 / 30)


def test_metrics_match_hand_calculation() -> None:
    actual = [10.0, 20.0]
    prediction = [8.0, 18.0]

    assert mae(actual, prediction) == pytest.approx(2.0)
    assert cv_rmse(actual, prediction) == pytest.approx(100 * 2 / 15)


def test_overprediction_has_negative_nmbe() -> None:
    assert nmbe([10.0, 20.0], [11.0, 22.0]) == pytest.approx(-10.0)


@pytest.mark.parametrize("metric", [nmbe, cv_rmse, mae])
def test_metrics_reject_empty_windows(metric) -> None:
    with pytest.raises(ValueError, match="at least one"):
        metric([], [])


@pytest.mark.parametrize("metric", [nmbe, cv_rmse, mae])
def test_metrics_reject_different_shapes(metric) -> None:
    with pytest.raises(ValueError, match="same shape"):
        metric([1.0, 2.0], [1.0])


@pytest.mark.parametrize("metric", [nmbe, cv_rmse, mae])
def test_metrics_reject_non_finite_values(metric) -> None:
    with pytest.raises(ValueError, match="finite"):
        metric([1.0, np.nan], [1.0, 2.0])


@pytest.mark.parametrize("metric", [nmbe, cv_rmse])
def test_normalized_metrics_reject_zero_actual_denominator(metric) -> None:
    with pytest.raises(ValueError, match="non-zero"):
        metric([0.0, 0.0], [0.0, 0.0])
