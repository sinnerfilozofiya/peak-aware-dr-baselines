"""Event-window error metrics with a single documented sign convention."""

import numpy as np
from numpy.typing import ArrayLike, NDArray


def _validated_pair(
    actual: ArrayLike,
    prediction: ArrayLike,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    observed = np.asarray(actual, dtype=np.float64)
    estimated = np.asarray(prediction, dtype=np.float64)

    if observed.shape != estimated.shape:
        raise ValueError("actual and prediction must have the same shape")
    if observed.ndim != 1:
        raise ValueError("actual and prediction must be one-dimensional")
    if observed.size == 0:
        raise ValueError("the event window must contain at least one observation")
    if not (np.isfinite(observed).all() and np.isfinite(estimated).all()):
        raise ValueError("actual and prediction must contain only finite values")

    return observed, estimated


def nmbe(actual: ArrayLike, prediction: ArrayLike) -> float:
    """Return NMBE in percent; positive values indicate underprediction."""
    observed, estimated = _validated_pair(actual, prediction)
    denominator = observed.sum()
    if denominator == 0:
        raise ValueError("actual load must have a non-zero sum for NMBE")
    return float(100 * (observed - estimated).sum() / denominator)


def cv_rmse(actual: ArrayLike, prediction: ArrayLike) -> float:
    """Return coefficient of variation of RMSE in percent."""
    observed, estimated = _validated_pair(actual, prediction)
    denominator = observed.mean()
    if denominator == 0:
        raise ValueError("actual load must have a non-zero mean for CV(RMSE)")
    rmse = np.sqrt(np.mean(np.square(observed - estimated)))
    return float(100 * rmse / denominator)


def mae(actual: ArrayLike, prediction: ArrayLike) -> float:
    """Return mean absolute error in the load's native unit."""
    observed, estimated = _validated_pair(actual, prediction)
    return float(np.mean(np.abs(observed - estimated)))
