from pathlib import Path

import mlflow
from mlflow import MlflowClient

from peak_aware_dr_baselines.tracking import tracked_run


def test_tracked_run_logs_params_metrics_and_artifacts(tmp_path: Path) -> None:
    tracking_uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    artifact = tmp_path / "metrics.csv"
    artifact.write_text("nmbe\n4.2\n")

    with tracked_run(
        run_name="test-run",
        params={"model": "day-matching"},
        tags={"protocol_version": "draft"},
        tracking_uri=tracking_uri,
    ) as run:
        mlflow.log_metric("nmbe", 4.2)
        mlflow.log_artifact(str(artifact), artifact_path="tables")
        run_id = run.info.run_id

    client = MlflowClient(tracking_uri=tracking_uri)
    logged = client.get_run(run_id)

    assert logged.data.params["model"] == "day-matching"
    assert logged.data.metrics["nmbe"] == 4.2
    assert logged.data.tags["protocol_version"] == "draft"
    assert client.list_artifacts(run_id, "tables")[0].path == "tables/metrics.csv"
