"""Minimal MLflow helper for mandatory experiment tracking."""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager

import mlflow
from mlflow.entities import Run

DEFAULT_EXPERIMENT = "peak-aware-dr-baselines"
DEFAULT_TRACKING_URI = "sqlite:///mlflow.db"


@contextmanager
def tracked_run(
    *,
    run_name: str,
    params: Mapping[str, object],
    tags: Mapping[str, str] | None = None,
    experiment_name: str = DEFAULT_EXPERIMENT,
    tracking_uri: str = DEFAULT_TRACKING_URI,
) -> Iterator[Run]:
    """Start, initialize, and reliably end the project's MLflow run.

    Example::

        with tracked_run(run_name=run_id, params=config) as run:
            mlflow.log_metrics({"nmbe": 4.2, "mae": 1.1})
            mlflow.log_artifact("reports/figures/result.png")
            mlflow_run_id = run.info.run_id
    """
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)

    with mlflow.start_run(run_name=run_name, tags=dict(tags or {})) as run:
        mlflow.log_params(dict(params))
        yield run
