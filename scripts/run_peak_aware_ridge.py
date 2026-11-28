#!/usr/bin/env python3
"""Tune and evaluate peak-weighted Ridge entirely within 2016.

Usage:
    uv run python scripts/run_peak_aware_ridge.py --run-id RUN_ID

The script reads exactly the 8,784 hourly rows in 2016. It tunes on July-August,
refits through August, and evaluates on September-December. Retrospective peak
labels are used only for weighting, tuning, and evaluation, never as features.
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
    FullDayPredictions,
    ten_prior_weekday_full_days,
)
from peak_aware_dr_baselines.metrics import cv_rmse, mae, nmbe
from peak_aware_dr_baselines.models.peak_weighted_ridge import (
    PeakWeightedRidgeConfig,
    build_lagged_features,
    fit_peak_weighted_ridge,
    retrospective_peak_day_mask,
)
from peak_aware_dr_baselines.tracking import tracked_run

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw" / "bdg2"
ELECTRICITY_PATH = DATA_DIR / "electricity_cleaned.csv"
METADATA_PATH = DATA_DIR / "metadata.csv"
FIGURE_DIR = ROOT / "reports" / "figures"
TABLE_DIR = ROOT / "reports" / "tables"
HOURS_IN_2016 = 366 * 24
TRAIN_END = pd.Timestamp("2016-07-01")
VALIDATION_END = pd.Timestamp("2016-09-01")
EVALUATION_END = pd.Timestamp("2017-01-01")
ALPHAS = (0.1, 1.0, 10.0)
PEAK_WEIGHTS = (1.0, 3.0, 10.0)
PEAK_FRACTION = 0.10
ORDINARY_MAE_TOLERANCE = 1.05


def _read_2016() -> pd.DataFrame:
    frame = pd.read_csv(
        ELECTRICITY_PATH,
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


def _metric_values(actual: np.ndarray, prediction: np.ndarray) -> dict[str, float]:
    return {
        "nmbe_percent": nmbe(actual, prediction),
        "cv_rmse_percent": cv_rmse(actual, prediction),
        "mae_kwh": mae(actual, prediction),
    }


def _hourly_index(dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(
        [date + pd.Timedelta(hours=hour) for date in dates for hour in range(24)]
    )


def _block(
    baseline: FullDayPredictions,
    features: pd.DataFrame,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> tuple[
    pd.DatetimeIndex,
    pd.DataFrame,
    pd.Series,
    np.ndarray,
]:
    date_mask = (baseline.target_dates >= start) & (baseline.target_dates < end)
    positions = np.flatnonzero(date_mask)
    dates = baseline.target_dates[positions]
    if len(dates) == 0:
        raise ValueError(f"no complete target days in {start.date()} to {end.date()}")
    index = _hourly_index(dates)
    block_features = features.reindex(index)
    actual = baseline.actual[positions].reshape(-1)
    day_matching = baseline.values[positions].reshape(-1)
    finite_days = np.isfinite(block_features.to_numpy()).all(axis=1).reshape(-1, 24)
    keep_days = finite_days.all(axis=1)
    if not keep_days.all():
        dates = dates[keep_days]
        kept_hours = np.repeat(keep_days, 24)
        index = index[kept_hours]
        block_features = block_features.loc[index]
        actual = actual[kept_hours]
        day_matching = day_matching[kept_hours]
    return dates, block_features, pd.Series(actual, index=index), day_matching


def _training_data(
    load: pd.Series,
    features: pd.DataFrame,
    end: pd.Timestamp,
) -> tuple[pd.DataFrame, pd.Series]:
    mask = (
        (features.index < end)
        & (features.index.day_of_week < 5)
        & np.isfinite(load.to_numpy(dtype=float))
        & np.isfinite(features.to_numpy(dtype=float)).all(axis=1)
    )
    return features.loc[mask], load.loc[mask]


def _select_config(
    train_features: pd.DataFrame,
    train_target: pd.Series,
    validation_features: pd.DataFrame,
    validation_target: pd.Series,
    validation_peak_mask: pd.Series,
) -> tuple[PeakWeightedRidgeConfig, dict[str, float]]:
    rows: list[dict[str, float]] = []
    for alpha in ALPHAS:
        for peak_weight in PEAK_WEIGHTS:
            config = PeakWeightedRidgeConfig(
                alpha=alpha,
                peak_weight=peak_weight,
            )
            model, _ = fit_peak_weighted_ridge(
                train_features,
                train_target,
                config,
            )
            prediction = model.predict(validation_features)
            peak = validation_peak_mask.to_numpy()
            rows.append(
                {
                    "alpha": alpha,
                    "peak_weight": peak_weight,
                    "peak_mae": mae(
                        validation_target.to_numpy()[peak],
                        prediction[peak],
                    ),
                    "ordinary_mae": mae(
                        validation_target.to_numpy()[~peak],
                        prediction[~peak],
                    ),
                    "overall_mae": mae(validation_target, prediction),
                }
            )

    unweighted = [row for row in rows if row["peak_weight"] == 1.0]
    ordinary_reference = min(row["ordinary_mae"] for row in unweighted)
    admissible = [
        row
        for row in rows
        if row["ordinary_mae"] <= ordinary_reference * ORDINARY_MAE_TOLERANCE
    ]
    selected = min(
        admissible,
        key=lambda row: (
            row["peak_mae"],
            row["overall_mae"],
            row["peak_weight"],
            row["alpha"],
        ),
    )
    config = PeakWeightedRidgeConfig(
        alpha=selected["alpha"],
        peak_weight=selected["peak_weight"],
    )
    selected["ordinary_mae_reference"] = ordinary_reference
    return config, selected


def _evaluate_building(
    load: pd.Series,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    baseline = ten_prior_weekday_full_days(load)
    features = build_lagged_features(load)
    train_features, train_target = _training_data(load, features, TRAIN_END)
    validation_dates, validation_features, validation_target, _ = _block(
        baseline,
        features,
        TRAIN_END,
        VALIDATION_END,
    )
    if len(validation_dates) < 10:
        raise ValueError("fewer than ten complete validation days")
    validation_peak = retrospective_peak_day_mask(
        validation_target,
        fraction=PEAK_FRACTION,
    )
    selected, validation_metrics = _select_config(
        train_features,
        train_target,
        validation_features,
        validation_target,
        validation_peak,
    )

    refit_features, refit_target = _training_data(load, features, VALIDATION_END)
    model, training_peak_threshold = fit_peak_weighted_ridge(
        refit_features,
        refit_target,
        selected,
    )
    evaluation_dates, evaluation_features, actual, day_matching = _block(
        baseline,
        features,
        VALIDATION_END,
        EVALUATION_END,
    )
    if len(evaluation_dates) < 10:
        raise ValueError("fewer than ten complete evaluation days")
    prediction = model.predict(evaluation_features)
    peak_mask = retrospective_peak_day_mask(
        actual,
        fraction=PEAK_FRACTION,
    ).to_numpy()
    ordinary_mask = ~peak_mask
    actual_values = actual.to_numpy()

    model_overall = _metric_values(actual_values, prediction)
    baseline_overall = _metric_values(actual_values, day_matching)
    model_peak = _metric_values(actual_values[peak_mask], prediction[peak_mask])
    baseline_peak = _metric_values(
        actual_values[peak_mask],
        day_matching[peak_mask],
    )
    model_ordinary = _metric_values(
        actual_values[ordinary_mask],
        prediction[ordinary_mask],
    )
    baseline_ordinary = _metric_values(
        actual_values[ordinary_mask],
        day_matching[ordinary_mask],
    )
    row: dict[str, object] = {
        "alpha": selected.alpha,
        "peak_weight": selected.peak_weight,
        "training_peak_threshold_kwh": training_peak_threshold,
        "validation_days": len(validation_dates),
        "evaluation_days": len(evaluation_dates),
        "peak_evaluation_days": int(peak_mask.reshape(-1, 24).any(axis=1).sum()),
        "validation_peak_mae_kwh": validation_metrics["peak_mae"],
        "validation_ordinary_mae_kwh": validation_metrics["ordinary_mae"],
        "validation_ordinary_reference_mae_kwh": validation_metrics[
            "ordinary_mae_reference"
        ],
    }
    for prefix, values in (
        ("model_overall", model_overall),
        ("baseline_overall", baseline_overall),
        ("model_peak", model_peak),
        ("baseline_peak", baseline_peak),
        ("model_ordinary", model_ordinary),
        ("baseline_ordinary", baseline_ordinary),
    ):
        row.update({f"{prefix}_{key}": value for key, value in values.items()})
    row["peak_nmbe_reduction_points"] = (
        baseline_peak["nmbe_percent"] - model_peak["nmbe_percent"]
    )
    baseline_peak_mae = baseline_peak["mae_kwh"]
    row["peak_mae_change_percent"] = (
        100 * (model_peak["mae_kwh"] - baseline_peak_mae) / baseline_peak_mae
        if baseline_peak_mae != 0
        else np.nan
    )

    daily_rows: list[dict[str, object]] = []
    peak_days = peak_mask.reshape(-1, 24).any(axis=1)
    candidate_lookup = {
        date: candidates
        for date, candidates in zip(
            baseline.target_dates,
            baseline.candidate_dates,
            strict=True,
        )
    }
    for day_index, date in enumerate(evaluation_dates):
        day_slice = slice(day_index * 24, (day_index + 1) * 24)
        model_day = _metric_values(
            actual_values[day_slice],
            prediction[day_slice],
        )
        baseline_day = _metric_values(
            actual_values[day_slice],
            day_matching[day_slice],
        )
        daily_rows.append(
            {
                "target_date": date.date().isoformat(),
                "peak_day": bool(peak_days[day_index]),
                "candidate_dates": ";".join(
                    candidate.date().isoformat() for candidate in candidate_lookup[date]
                ),
                "model_nmbe_percent": model_day["nmbe_percent"],
                "baseline_nmbe_percent": baseline_day["nmbe_percent"],
                "model_mae_kwh": model_day["mae_kwh"],
                "baseline_mae_kwh": baseline_day["mae_kwh"],
            }
        )
    return row, daily_rows


def _records(frame: pd.DataFrame) -> list[dict[str, object]]:
    return json.loads(frame.to_json(orient="records"))


def _run_fleet(run_id: str) -> tuple[dict[str, object], list[Path]]:
    electricity = _read_2016()
    metadata = (
        pd.read_csv(
            METADATA_PATH,
            usecols=["building_id", "site_id", "primaryspaceusage"],
        )
        .set_index("building_id")
        .reindex(electricity.columns)
    )
    metadata["site_id"] = metadata["site_id"].fillna("Unknown")
    metadata["primaryspaceusage"] = metadata["primaryspaceusage"].fillna("Unknown")

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    building_path = TABLE_DIR / f"peak_weighted_ridge_buildings_{run_id}.csv"
    daily_path = TABLE_DIR / f"peak_weighted_ridge_daily_{run_id}.csv.gz"
    exclusion_path = TABLE_DIR / f"peak_weighted_ridge_exclusions_{run_id}.csv"
    summary_path = TABLE_DIR / f"peak_weighted_ridge_summary_{run_id}.json"
    figure_path = FIGURE_DIR / f"peak_weighted_ridge_comparison_{run_id}.png"

    rows: list[dict[str, object]] = []
    exclusions: list[dict[str, str]] = []
    with gzip.open(daily_path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "building_id",
                "target_date",
                "peak_day",
                "candidate_dates",
                "model_nmbe_percent",
                "baseline_nmbe_percent",
                "model_mae_kwh",
                "baseline_mae_kwh",
            ],
        )
        writer.writeheader()
        for building in sorted(electricity.columns):
            try:
                row, daily_rows = _evaluate_building(electricity[building])
            except (ValueError, np.linalg.LinAlgError) as error:
                exclusions.append(
                    {
                        "building_id": building,
                        "reason_code": "MODEL_EVALUATION_UNAVAILABLE",
                        "detail": str(error),
                    }
                )
                continue
            row.update(
                {
                    "building_id": building,
                    "site_id": str(metadata.at[building, "site_id"]),
                    "primaryspaceusage": str(
                        metadata.at[building, "primaryspaceusage"]
                    ),
                }
            )
            rows.append(row)
            for daily_row in daily_rows:
                writer.writerow({"building_id": building, **daily_row})

    results = pd.DataFrame(rows)
    exclusions_frame = pd.DataFrame(
        exclusions,
        columns=["building_id", "reason_code", "detail"],
    )
    results.to_csv(building_path, index=False)
    exclusions_frame.to_csv(exclusion_path, index=False)

    summary: dict[str, object] = {
        "run_id": run_id,
        "source_buildings": len(electricity.columns),
        "evaluated_buildings": len(results),
        "excluded_buildings": len(exclusions_frame),
        "split": {
            "train": "2016-01-01 through 2016-06-30",
            "validation": "2016-07-01 through 2016-08-31",
            "evaluation": "2016-09-01 through 2016-12-31",
        },
        "feature_set": "calendar cycles and shifted load lags/summaries",
        "peak_label": "top 10% daily maxima within each development block",
        "model_overall_mean_nmbe_percent": float(
            results["model_overall_nmbe_percent"].mean()
        ),
        "model_overall_median_nmbe_percent": float(
            results["model_overall_nmbe_percent"].median()
        ),
        "baseline_overall_mean_nmbe_percent": float(
            results["baseline_overall_nmbe_percent"].mean()
        ),
        "baseline_overall_median_nmbe_percent": float(
            results["baseline_overall_nmbe_percent"].median()
        ),
        "model_peak_mean_nmbe_percent": float(
            results["model_peak_nmbe_percent"].mean()
        ),
        "model_peak_median_nmbe_percent": float(
            results["model_peak_nmbe_percent"].median()
        ),
        "baseline_peak_mean_nmbe_percent": float(
            results["baseline_peak_nmbe_percent"].mean()
        ),
        "baseline_peak_median_nmbe_percent": float(
            results["baseline_peak_nmbe_percent"].median()
        ),
        "model_peak_median_mae_kwh": float(results["model_peak_mae_kwh"].median()),
        "baseline_peak_median_mae_kwh": float(
            results["baseline_peak_mae_kwh"].median()
        ),
        "median_peak_nmbe_reduction_points": float(
            results["peak_nmbe_reduction_points"].median()
        ),
        "median_peak_mae_change_percent": float(
            results["peak_mae_change_percent"]
            .replace([np.inf, -np.inf], np.nan)
            .median()
        ),
        "buildings_with_positive_baseline_peak_nmbe": int(
            (results["baseline_peak_nmbe_percent"] > 0).sum()
        ),
        "positive_bias_buildings_reduced": int(
            (
                (results["baseline_peak_nmbe_percent"] > 0)
                & (
                    results["model_peak_nmbe_percent"]
                    < results["baseline_peak_nmbe_percent"]
                )
            ).sum()
        ),
        "selected_peak_weight_counts": {
            str(key): int(value)
            for key, value in results["peak_weight"].value_counts().items()
        },
        "largest_peak_nmbe_reductions": _records(
            results.nlargest(10, "peak_nmbe_reduction_points")
        ),
        "largest_peak_nmbe_regressions": _records(
            results.nsmallest(10, "peak_nmbe_reduction_points")
        ),
    }
    summary_path.write_text(json.dumps(summary, indent=2))

    fig, axes = plt.subplots(1, 2, figsize=(14, 6), constrained_layout=True)
    axes[0].boxplot(
        [
            results["baseline_overall_nmbe_percent"],
            results["model_overall_nmbe_percent"],
            results["baseline_peak_nmbe_percent"],
            results["model_peak_nmbe_percent"],
        ],
        tick_labels=[
            "Baseline\nall days",
            "Ridge\nall days",
            "Baseline\npeak days",
            "Ridge\npeak days",
        ],
        showfliers=False,
    )
    axes[0].axhline(0, color="black", linewidth=1)
    axes[0].set_ylabel("Per-building NMBE (%)")
    axes[0].set_title("2016 blocked evaluation bias")
    axes[1].scatter(
        results["baseline_peak_nmbe_percent"],
        results["model_peak_nmbe_percent"],
        s=8,
        alpha=0.35,
    )
    finite = results[
        ["baseline_peak_nmbe_percent", "model_peak_nmbe_percent"]
    ].to_numpy()
    lower = float(np.nanpercentile(finite, 2))
    upper = float(np.nanpercentile(finite, 98))
    axes[1].plot([lower, upper], [lower, upper], color="black", linewidth=1)
    axes[1].set_xlim(lower, upper)
    axes[1].set_ylim(lower, upper)
    axes[1].set_xlabel("Ten-day baseline peak-day NMBE (%)")
    axes[1].set_ylabel("Peak-weighted Ridge peak-day NMBE (%)")
    axes[1].set_title("Below diagonal means lower NMBE")
    fig.savefig(figure_path, dpi=160)
    plt.close(fig)
    return summary, [
        building_path,
        daily_path,
        exclusion_path,
        summary_path,
        figure_path,
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()

    run_record = ROOT / "experiments" / "runs" / args.run_id / "run.md"
    if not run_record.exists():
        raise FileNotFoundError(
            f"create the immutable run record before execution: {run_record}"
        )
    params = {
        "dataset": "BDG2 v1.0",
        "dataset_md5": "44393dc4cf61e84dec105e955368c890",
        "analysis_year": 2016,
        "model": "per-building peak-weighted Ridge",
        "features": "calendar,lag24,lag48,lag168,shifted24hmean,shifted7dmean",
        "weather_features": "none",
        "alphas": ",".join(str(value) for value in ALPHAS),
        "peak_weights": ",".join(str(value) for value in PEAK_WEIGHTS),
        "peak_quantile": 0.90,
        "peak_day_fraction": PEAK_FRACTION,
        "ordinary_mae_tolerance": ORDINARY_MAE_TOLERANCE,
        "train_end_exclusive": TRAIN_END.date().isoformat(),
        "validation_end_exclusive": VALIDATION_END.date().isoformat(),
        "evaluation_end_exclusive": EVALUATION_END.date().isoformat(),
    }
    tags = {
        "run_id": args.run_id,
        "paper_role": "exploratory",
        "protocol_status": "draft",
        "data_split": "2016-development",
        "model_family": "ridge",
    }
    with tracked_run(run_name=args.run_id, params=params, tags=tags) as run:
        summary, artifacts = _run_fleet(args.run_id)
        metrics = {
            key: value
            for key, value in summary.items()
            if isinstance(value, (int, float))
        }
        mlflow.log_metrics(metrics)
        for artifact in artifacts:
            mlflow.log_artifact(artifact)
        for artifact in (
            Path(__file__),
            ROOT
            / "src"
            / "peak_aware_dr_baselines"
            / "models"
            / "peak_weighted_ridge.py",
            ROOT / "src" / "peak_aware_dr_baselines" / "baselines" / "day_matching.py",
            ROOT / "docs" / "peak-aware-options.md",
            run_record,
        ):
            mlflow.log_artifact(artifact)
        mlflow_run_id = run.info.run_id

    print(json.dumps({"mlflow_run_id": mlflow_run_id, **summary}, indent=2))


if __name__ == "__main__":
    main()
