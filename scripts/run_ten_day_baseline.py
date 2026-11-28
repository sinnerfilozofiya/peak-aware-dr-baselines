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
import csv
import gzip
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd

from peak_aware_dr_baselines.baselines.day_matching import (
    ten_prior_weekday_full_days,
    ten_prior_weekday_mean,
)
from peak_aware_dr_baselines.metrics import cv_rmse, mae, nmbe
from peak_aware_dr_baselines.tracking import tracked_run

ROOT = Path(__file__).resolve().parents[1]
ELECTRICITY_PATH = ROOT / "data" / "raw" / "bdg2" / "electricity_cleaned.csv"
METADATA_PATH = ROOT / "data" / "raw" / "bdg2" / "metadata.csv"
FIGURE_DIR = ROOT / "reports" / "figures"
TABLE_DIR = ROOT / "reports" / "tables"
HOURS_IN_2016 = 366 * 24
SMOKE_CANDIDATE_LIMIT = 100
SEASONS = {
    12: "Winter",
    1: "Winter",
    2: "Winter",
    3: "Spring",
    4: "Spring",
    5: "Spring",
    6: "Summer",
    7: "Summer",
    8: "Summer",
    9: "Autumn",
    10: "Autumn",
    11: "Autumn",
}


def _read_2016(
    building: str | None,
    *,
    all_buildings: bool = False,
) -> pd.DataFrame:
    header = pd.read_csv(ELECTRICITY_PATH, nrows=0).columns.tolist()
    if all_buildings:
        building_columns = header[1:]
    elif building is not None:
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
        if day.day_of_week < 5 and len(values) == 24 and np.isfinite(values).all():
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


def _metric_values(
    actual: np.ndarray,
    prediction: np.ndarray,
) -> dict[str, float] | None:
    observed = actual.reshape(-1)
    estimated = prediction.reshape(-1)
    if observed.size == 0 or observed.sum() == 0:
        return None
    return {
        "nmbe_percent": nmbe(observed, estimated),
        "cv_rmse_percent": cv_rmse(observed, estimated),
        "mae_kwh": mae(observed, estimated),
        "actual_mean_kwh": float(observed.mean()),
        "baseline_mean_kwh": float(estimated.mean()),
    }


def _records(frame: pd.DataFrame) -> list[dict[str, object]]:
    return json.loads(frame.to_json(orient="records"))


def _evaluate_fleet(
    frame: pd.DataFrame,
    run_id: str,
) -> tuple[dict[str, object], list[Path]]:
    metadata = (
        pd.read_csv(
            METADATA_PATH,
            usecols=["building_id", "site_id", "primaryspaceusage"],
        )
        .set_index("building_id")
        .reindex(frame.columns)
    )
    metadata["primaryspaceusage"] = metadata["primaryspaceusage"].fillna("Unknown")
    metadata["site_id"] = metadata["site_id"].fillna("Unknown")

    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    per_building_path = TABLE_DIR / f"ten_day_fleet_buildings_{run_id}.csv"
    building_season_path = TABLE_DIR / f"ten_day_fleet_seasons_{run_id}.csv"
    type_path = TABLE_DIR / f"ten_day_fleet_types_{run_id}.csv"
    type_season_path = TABLE_DIR / f"ten_day_fleet_type_seasons_{run_id}.csv"
    worst_type_season_path = (
        TABLE_DIR / f"ten_day_fleet_worst_by_type_season_{run_id}.csv"
    )
    exclusion_path = TABLE_DIR / f"ten_day_fleet_exclusions_{run_id}.csv"
    candidate_path = TABLE_DIR / f"ten_day_fleet_candidates_{run_id}.csv.gz"
    summary_path = TABLE_DIR / f"ten_day_fleet_summary_{run_id}.json"
    figure_path = FIGURE_DIR / f"ten_day_fleet_diagnostics_{run_id}.png"

    building_rows: list[dict[str, object]] = []
    season_rows: list[dict[str, object]] = []
    exclusions: list[dict[str, str]] = []
    with gzip.open(candidate_path, "wt", encoding="utf-8", newline="") as stream:
        candidate_writer = csv.writer(stream)
        candidate_writer.writerow(["building_id", "target_date", "candidate_dates"])
        for building in sorted(frame.columns):
            building_type = str(metadata.at[building, "primaryspaceusage"])
            site_id = str(metadata.at[building, "site_id"])
            try:
                result = ten_prior_weekday_full_days(frame[building])
            except ValueError as error:
                exclusions.append(
                    {
                        "building_id": building,
                        "reason_code": "INSUFFICIENT_COMPLETE_WEEKDAYS",
                        "detail": str(error),
                    }
                )
                continue

            overall = _metric_values(result.actual, result.values)
            if overall is None:
                exclusions.append(
                    {
                        "building_id": building,
                        "reason_code": "ZERO_ACTUAL_DENOMINATOR",
                        "detail": "All evaluable target-hour actual load sums to zero.",
                    }
                )
                continue

            building_rows.append(
                {
                    "building_id": building,
                    "site_id": site_id,
                    "primaryspaceusage": building_type,
                    "target_days": len(result.target_dates),
                    "first_target_date": result.target_dates.min().date().isoformat(),
                    "last_target_date": result.target_dates.max().date().isoformat(),
                    **overall,
                }
            )
            for target_date, candidate_dates in zip(
                result.target_dates,
                result.candidate_dates,
                strict=True,
            ):
                candidate_writer.writerow(
                    [
                        building,
                        target_date.date().isoformat(),
                        ";".join(day.date().isoformat() for day in candidate_dates),
                    ]
                )

            target_seasons = np.array(
                [SEASONS[date.month] for date in result.target_dates]
            )
            for season in ("Winter", "Spring", "Summer", "Autumn"):
                mask = target_seasons == season
                seasonal = _metric_values(
                    result.actual[mask],
                    result.values[mask],
                )
                if seasonal is None:
                    continue
                season_rows.append(
                    {
                        "building_id": building,
                        "site_id": site_id,
                        "primaryspaceusage": building_type,
                        "season": season,
                        "target_days": int(mask.sum()),
                        **seasonal,
                    }
                )

    per_building = pd.DataFrame(building_rows).sort_values(
        "nmbe_percent", ascending=False
    )
    building_season = pd.DataFrame(season_rows).sort_values(
        "nmbe_percent", ascending=False
    )
    exclusion_frame = pd.DataFrame(
        exclusions,
        columns=["building_id", "reason_code", "detail"],
    )
    per_building.to_csv(per_building_path, index=False)
    building_season.to_csv(building_season_path, index=False)
    exclusion_frame.to_csv(exclusion_path, index=False)

    aggregation = {
        "evaluated_buildings": ("building_id", "nunique"),
        "mean_nmbe_percent": ("nmbe_percent", "mean"),
        "median_nmbe_percent": ("nmbe_percent", "median"),
        "median_cv_rmse_percent": ("cv_rmse_percent", "median"),
        "median_mae_kwh": ("mae_kwh", "median"),
    }
    type_summary = (
        per_building.groupby("primaryspaceusage", dropna=False)
        .agg(**aggregation)
        .reset_index()
        .sort_values("median_nmbe_percent", ascending=False)
    )
    type_season_summary = (
        building_season.groupby(
            ["primaryspaceusage", "season"],
            dropna=False,
        )
        .agg(**aggregation)
        .reset_index()
        .sort_values("median_nmbe_percent", ascending=False)
    )
    type_summary.to_csv(type_path, index=False)
    type_season_summary.to_csv(type_season_path, index=False)

    worst_by_type_season = (
        building_season.sort_values("nmbe_percent", ascending=False)
        .groupby(["primaryspaceusage", "season"], as_index=False)
        .first()
        .sort_values("nmbe_percent", ascending=False)
    )
    worst_by_type_season.to_csv(worst_type_season_path, index=False)

    season_summary = (
        building_season.groupby("season", dropna=False).agg(**aggregation).reset_index()
    )
    season_order = {"Winter": 0, "Spring": 1, "Summer": 2, "Autumn": 3}
    season_summary["_order"] = season_summary["season"].map(season_order)
    season_summary = season_summary.sort_values("_order").drop(columns="_order")

    worst_overall = per_building.head(10)
    worst_by_season = (
        building_season.groupby("season", as_index=False)
        .first()
        .sort_values("nmbe_percent", ascending=False)
    )
    worst_by_type = (
        per_building.groupby("primaryspaceusage", as_index=False)
        .first()
        .sort_values("nmbe_percent", ascending=False)
    )
    summary: dict[str, object] = {
        "run_id": run_id,
        "dataset": "BDG2 v1.0",
        "analysis_year": 2016,
        "source_buildings": len(frame.columns),
        "evaluated_buildings": len(per_building),
        "excluded_buildings": len(exclusion_frame),
        "candidate_rule": "mean of ten prior complete weekdays",
        "holiday_rule": "holidays retained; protocol choice remains open",
        "evaluation_window": "complete 24-hour weekdays",
        "overall_building_mean_nmbe_percent": float(
            per_building["nmbe_percent"].mean()
        ),
        "overall_building_median_nmbe_percent": float(
            per_building["nmbe_percent"].median()
        ),
        "overall_building_median_cv_rmse_percent": float(
            per_building["cv_rmse_percent"].median()
        ),
        "overall_building_median_mae_kwh": float(per_building["mae_kwh"].median()),
        "season_summary": _records(season_summary),
        "worst_underprediction_buildings": _records(worst_overall),
        "worst_underprediction_by_season": _records(worst_by_season),
        "worst_underprediction_by_type": _records(worst_by_type),
        "worst_underprediction_by_type_and_season": _records(worst_by_type_season),
    }
    summary_path.write_text(json.dumps(summary, indent=2))

    fig, axes = plt.subplots(1, 2, figsize=(16, 6), constrained_layout=True)
    season_values = [
        building_season.loc[
            building_season["season"] == season,
            "nmbe_percent",
        ].to_numpy()
        for season in ("Winter", "Spring", "Summer", "Autumn")
    ]
    axes[0].boxplot(season_values, tick_labels=list(season_order), showfliers=False)
    axes[0].axhline(0, color="black", linewidth=1)
    axes[0].set_ylabel("Building-season NMBE (%)")
    axes[0].set_title("2016 full-day baseline bias by season")
    top = building_season.head(15).sort_values("nmbe_percent")
    labels = top["building_id"] + " · " + top["season"]
    axes[1].barh(labels, top["nmbe_percent"], color="#B45309")
    axes[1].set_xlabel("NMBE (%) · positive means underprediction")
    axes[1].set_title("Largest underprediction building-seasons")
    fig.savefig(figure_path, dpi=160)
    plt.close(fig)

    artifacts = [
        per_building_path,
        building_season_path,
        type_path,
        type_season_path,
        worst_type_season_path,
        exclusion_path,
        candidate_path,
        summary_path,
        figure_path,
    ]
    return summary, artifacts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--building")
    parser.add_argument("--target-date")
    parser.add_argument("--all-buildings", action="store_true")
    args = parser.parse_args()

    run_record = ROOT / "experiments" / "runs" / args.run_id / "run.md"
    if not run_record.exists():
        raise FileNotFoundError(
            f"create the immutable run record before execution: {run_record}"
        )

    if args.all_buildings:
        if args.building or args.target_date:
            parser.error(
                "--all-buildings cannot be combined with --building or --target-date"
            )
        frame = _read_2016(None, all_buildings=True)
        params = {
            "dataset": "BDG2 v1.0",
            "dataset_md5": "44393dc4cf61e84dec105e955368c890",
            "analysis_year": 2016,
            "source_buildings": len(frame.columns),
            "evaluation_window": "complete 24-hour weekdays",
            "candidate_rule": "ten prior complete weekdays",
            "candidate_count": 10,
            "holiday_rule": "retained",
            "morning_adjustment": "none",
            "event_selection": "none-fleet-diagnostic",
            "weather_features": "none",
            "season_definition": "meteorological",
        }
        tags = {
            "run_id": args.run_id,
            "paper_role": "exploratory",
            "protocol_status": "draft",
            "data_split": "2016-development",
            "scope": "all-electricity-buildings",
        }
        with tracked_run(run_name=args.run_id, params=params, tags=tags) as run:
            summary, artifacts = _evaluate_fleet(frame, args.run_id)
            metrics = {
                "evaluated_buildings": summary["evaluated_buildings"],
                "excluded_buildings": summary["excluded_buildings"],
                "mean_nmbe_percent": summary["overall_building_mean_nmbe_percent"],
                "median_nmbe_percent": summary["overall_building_median_nmbe_percent"],
                "median_cv_rmse_percent": summary[
                    "overall_building_median_cv_rmse_percent"
                ],
                "median_mae_kwh": summary["overall_building_median_mae_kwh"],
            }
            for season in summary["season_summary"]:
                key = str(season["season"]).lower()
                metrics[f"{key}_mean_nmbe_percent"] = season["mean_nmbe_percent"]
                metrics[f"{key}_median_nmbe_percent"] = season["median_nmbe_percent"]
            mlflow.log_metrics(metrics)
            for path in artifacts:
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
                    **summary,
                },
                indent=2,
            )
        )
        return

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
            ROOT / "src" / "peak_aware_dr_baselines" / "baselines" / "day_matching.py"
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
