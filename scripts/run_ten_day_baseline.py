#!/usr/bin/env python3
"""Run one deterministic 2016 ten-prior-weekday baseline smoke case.

Usage:
    uv run python scripts/run_ten_day_baseline.py --run-id RUN_ID

The default building and target day are chosen only from identifier order and
data completeness. This is a mechanics test, not a frozen eligibility rule or
peak-day result. The script reads exactly the 8,784 hourly rows in leap-year
2016 and never reads or modifies a 2017 row.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd

from peak_aware_dr_baselines.baselines.day_matching import (
    ten_prior_weekday_mean,
)
from peak_aware_dr_baselines.metrics import cv_rmse, mae, nmbe
from peak_aware_dr_baselines.tracking import tracked_run

ROOT = Path(__file__).resolve().parents[1]
ELECTRICITY_PATH = ROOT / "data" / "raw" / "bdg2" / "electricity_cleaned.csv"
FIGURE_DIR = ROOT / "reports" / "figures"
TABLE_DIR = ROOT / "reports" / "tables"
HOURS_IN_2016 = 366 * 24
SMOKE_CANDIDATE_LIMIT = 100


def _read_2016(building: str | None) -> pd.DataFrame:
    header = pd.read_csv(ELECTRICITY_PATH, nrows=0).columns.tolist()
    if building is not None:
        if building not in header:
            raise ValueError(f"unknown electricity building: {building}")
        building_columns = [building]
    else:
        building_columns = sorted(header[1:])[:SMOKE_CANDIDATE_LIMIT]

    frame = pd.read_csv(
        ELECTRICITY_PATH,
        usecols=["timestamp", *building_columns],
        nrows=HOURS_IN_2016,
        parse_dates=["timestamp"],
        index_col="timestamp",
    ).sort_index()
    if len(frame) != HOURS_IN_2016:
        raise ValueError(f"expected {HOURS_IN_2016} rows for 2016, found {len(frame)}")
    if frame.index.min() != pd.Timestamp("2016-01-01 00:00:00"):
        raise ValueError("the electricity file does not start at 2016-01-01 00:00")
    if frame.index.max() != pd.Timestamp("2016-12-31 23:00:00"):
        raise ValueError("the first 8,784 rows are not exactly calendar year 2016")
    return frame


def _complete_weekdays(load: pd.Series) -> list[pd.Timestamp]:
    result: list[pd.Timestamp] = []
    for day, values in load.groupby(load.index.normalize()):
        day = pd.Timestamp(day)
        if (
            day.day_of_week < 5
            and len(values) == 24
            and np.isfinite(values).all()
        ):
            result.append(day)
    return result


def _select_smoke_case(
    frame: pd.DataFrame,
    requested_date: str | None,
) -> tuple[str, pd.Timestamp]:
    target = pd.Timestamp(requested_date).normalize() if requested_date else None
    for building in sorted(frame.columns):
        complete_days = _complete_weekdays(frame[building])
        eligible_targets = complete_days[10:]
        if target is not None:
            eligible_targets = [day for day in eligible_targets if day == target]
        for day in eligible_targets:
            actual = frame[building].loc[day : day + pd.Timedelta(hours=23)]
            if np.isfinite(actual).all() and actual.sum() > 0:
                return building, day
    raise ValueError(
        "no deterministic smoke case has ten complete prior weekdays and a "
        "complete non-zero target day"
    )


def _write_outputs(
    *,
    run_id: str,
    building: str,
    target_day: pd.Timestamp,
    candidate_dates: tuple[pd.Timestamp, ...],
    actual: pd.Series,
    prediction: pd.Series,
    metrics: dict[str, float],
) -> tuple[Path, Path, Path]:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    figure_path = FIGURE_DIR / f"ten_day_smoke_{run_id}.png"
    detail_path = TABLE_DIR / f"ten_day_smoke_predictions_{run_id}.csv"
    summary_path = TABLE_DIR / f"ten_day_smoke_summary_{run_id}.json"

    detail = pd.DataFrame({"actual_kwh": actual, "baseline_kwh": prediction})
    detail.index.name = "timestamp"
    detail.to_csv(detail_path)

    summary = {
        "run_id": run_id,
        "building_id": building,
        "target_date": target_day.date().isoformat(),
        "window": "00:00-24:00 full-day mechanics smoke test",
        "candidate_rule": "mean of ten prior complete weekdays",
        "candidate_dates": [day.date().isoformat() for day in candidate_dates],
        "holiday_rule": "holidays retained; protocol choice remains open",
        "morning_adjustment": "none",
        "event_selection": "none; target selected by order and completeness",
        "actual_mean_kwh": float(actual.mean()),
        "baseline_mean_kwh": float(prediction.mean()),
        **metrics,
    }
    summary_path.write_text(json.dumps(summary, indent=2))

    fig, axis = plt.subplots(figsize=(10, 5), constrained_layout=True)
    axis.plot(actual.index, actual, label="Actual", marker="o", markersize=3)
    axis.plot(
        prediction.index,
        prediction,
        label="Ten-prior-weekday mean",
        marker="o",
        markersize=3,
    )
    axis.set_title(f"2016 mechanics smoke test · {building}")
    axis.set_xlabel(f"Target day: {target_day.date().isoformat()}")
    axis.set_ylabel("Hourly electricity (kWh)")
    axis.grid(alpha=0.25)
    axis.legend()
    fig.savefig(figure_path, dpi=160)
    plt.close(fig)
    return figure_path, detail_path, summary_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--building")
    parser.add_argument("--target-date")
    args = parser.parse_args()

    run_record = ROOT / "experiments" / "runs" / args.run_id / "run.md"
    if not run_record.exists():
        raise FileNotFoundError(
            f"create the immutable run record before execution: {run_record}"
        )

    frame = _read_2016(args.building)
    building, target_day = _select_smoke_case(frame, args.target_date)
    target_index = pd.date_range(target_day, periods=24, freq="h")
    result = ten_prior_weekday_mean(frame[building], target_index)
    actual = frame[building].reindex(target_index)
    metric_values = {
        "nmbe_percent": nmbe(actual, result.values),
        "cv_rmse_percent": cv_rmse(actual, result.values),
        "mae_kwh": mae(actual, result.values),
    }

    params = {
        "dataset": "BDG2 v1.0",
        "dataset_md5": "44393dc4cf61e84dec105e955368c890",
        "analysis_year": 2016,
        "building_id": building,
        "target_date": target_day.date().isoformat(),
        "evaluation_window": "full-day",
        "candidate_rule": "ten prior complete weekdays",
        "candidate_count": 10,
        "holiday_rule": "retained",
        "morning_adjustment": "none",
        "event_selection": "none-mechanics-smoke",
        "weather_features": "none",
    }
    tags = {
        "run_id": args.run_id,
        "paper_role": "exploratory",
        "protocol_status": "draft",
        "data_split": "2016-development",
    }
    with tracked_run(run_name=args.run_id, params=params, tags=tags) as run:
        figure_path, detail_path, summary_path = _write_outputs(
            run_id=args.run_id,
            building=building,
            target_day=target_day,
            candidate_dates=result.candidate_dates,
            actual=actual,
            prediction=result.values,
            metrics=metric_values,
        )
        mlflow.log_metrics(metric_values)
        for path in (figure_path, detail_path, summary_path):
            mlflow.log_artifact(path)
        mlflow.log_artifact(Path(__file__))
        mlflow.log_artifact(
            ROOT
            / "src"
            / "peak_aware_dr_baselines"
            / "baselines"
            / "day_matching.py"
        )
        mlflow.log_artifact(run_record)
        mlflow_run_id = run.info.run_id

    print(
        json.dumps(
            {
                "mlflow_run_id": mlflow_run_id,
                "building_id": building,
                "target_date": target_day.date().isoformat(),
                **metric_values,
                "summary_path": str(summary_path),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
