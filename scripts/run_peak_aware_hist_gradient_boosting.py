#!/usr/bin/env python3
"""Run a nonlinear peak-weighted model on the frozen 2016 course-project setup.

Usage:
    uv run python scripts/run_peak_aware_hist_gradient_boosting.py \
        --run-id RUN_ID

The script reads exactly calendar year 2016. It refits the existing Ridge
candidate settings and a fixed histogram gradient-boosting candidate through
August, then compares both with ten-day day matching on the same
September-December proxy peak days and frozen 13:00-16:00 window.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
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
from peak_aware_dr_baselines.models.peak_weighted_hist_gradient_boosting import (
    PeakWeightedHistGradientBoostingConfig,
    fit_peak_weighted_hist_gradient_boosting,
)
from peak_aware_dr_baselines.models.peak_weighted_ridge import (
    PeakWeightedRidgeConfig,
    build_lagged_features,
    fit_peak_weighted_ridge,
)
from peak_aware_dr_baselines.peak_window import (
    PEAK_DAY_FRACTION,
    PEAK_WINDOW_END_HOUR,
    PEAK_WINDOW_START_HOUR,
    PROTOCOL_VERSION,
    ordinary_window_mask,
    primary_peak_window_mask,
    proxy_peak_day_mask,
)
from peak_aware_dr_baselines.tracking import tracked_run

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw" / "bdg2"
ELECTRICITY_PATH = DATA_DIR / "electricity_cleaned.csv"
METADATA_PATH = DATA_DIR / "metadata.csv"
RIDGE_RESULTS_PATH = (
    ROOT
    / "reports"
    / "tables"
    / "peak_weighted_ridge_buildings_20261128T205020Z-peak-ridge.csv"
)
FIGURE_DIR = ROOT / "reports" / "figures"
TABLE_DIR = ROOT / "reports" / "tables"
HOURS_IN_2016 = 366 * 24
REFIT_END = pd.Timestamp("2016-09-01")
EVALUATION_END = pd.Timestamp("2017-01-01")
HGB_CONFIG = PeakWeightedHistGradientBoostingConfig()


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


def _evaluation_block(
    baseline: FullDayPredictions,
    features: pd.DataFrame,
) -> tuple[
    pd.DatetimeIndex,
    pd.DataFrame,
    pd.Series,
    np.ndarray,
]:
    date_mask = (baseline.target_dates >= REFIT_END) & (
        baseline.target_dates < EVALUATION_END
    )
    positions = np.flatnonzero(date_mask)
    dates = baseline.target_dates[positions]
    if len(dates) == 0:
        raise ValueError("no complete September-December target days")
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
    return (
        dates,
        block_features,
        pd.Series(actual, index=index, name="actual"),
        day_matching,
    )


def _training_data(
    load: pd.Series,
    features: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series]:
    mask = (
        (features.index < REFIT_END)
        & (features.index.day_of_week < 5)
        & np.isfinite(load.to_numpy(dtype=float))
        & np.isfinite(features.to_numpy(dtype=float)).all(axis=1)
    )
    return features.loc[mask], load.loc[mask]


def _evaluate_building(
    load: pd.Series,
    ridge_config: PeakWeightedRidgeConfig,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    baseline = ten_prior_weekday_full_days(load)
    features = build_lagged_features(load)
    train_features, train_target = _training_data(load, features)
    if len(train_features) < 500:
        raise ValueError("fewer than 500 finite pre-September training hours")

    hgb, training_peak_threshold = fit_peak_weighted_hist_gradient_boosting(
        train_features,
        train_target,
        HGB_CONFIG,
    )
    ridge, _ = fit_peak_weighted_ridge(
        train_features,
        train_target,
        ridge_config,
    )
    evaluation_dates, evaluation_features, actual, day_matching = _evaluation_block(
        baseline,
        features,
    )
    if len(evaluation_dates) < 10:
        raise ValueError("fewer than ten complete evaluation days")

    hgb_prediction = hgb.predict(evaluation_features)
    ridge_prediction = ridge.predict(evaluation_features)
    actual_values = actual.to_numpy()
    peak_window = primary_peak_window_mask(actual).to_numpy()
    ordinary_window = ordinary_window_mask(actual).to_numpy()
    if not peak_window.any():
        raise ValueError("no frozen peak-window observations")
    if not ordinary_window.any():
        raise ValueError("no ordinary-window observations")

    metrics: dict[str, dict[str, float]] = {}
    for model_name, prediction in (
        ("hgb", hgb_prediction),
        ("ridge", ridge_prediction),
        ("baseline", day_matching),
    ):
        metrics[f"{model_name}_overall"] = _metric_values(
            actual_values,
            prediction,
        )
        metrics[f"{model_name}_peak"] = _metric_values(
            actual_values[peak_window],
            prediction[peak_window],
        )
        metrics[f"{model_name}_ordinary"] = _metric_values(
            actual_values[ordinary_window],
            prediction[ordinary_window],
        )

    peak_days = proxy_peak_day_mask(actual).to_numpy().reshape(-1, 24).any(axis=1)
    row: dict[str, object] = {
        "ridge_alpha": ridge_config.alpha,
        "ridge_peak_weight": ridge_config.peak_weight,
        "hgb_training_peak_threshold_kwh": training_peak_threshold,
        "training_hours": len(train_features),
        "evaluation_days": len(evaluation_dates),
        "peak_evaluation_days": int(peak_days.sum()),
    }
    for prefix, values in metrics.items():
        row.update({f"{prefix}_{key}": value for key, value in values.items()})
    row["hgb_vs_baseline_peak_nmbe_reduction_points"] = (
        metrics["baseline_peak"]["nmbe_percent"]
        - metrics["hgb_peak"]["nmbe_percent"]
    )
    row["hgb_vs_ridge_peak_nmbe_reduction_points"] = (
        metrics["ridge_peak"]["nmbe_percent"] - metrics["hgb_peak"]["nmbe_percent"]
    )

    candidate_lookup = {
        date: candidates
        for date, candidates in zip(
            baseline.target_dates,
            baseline.candidate_dates,
            strict=True,
        )
    }
    event_rows: list[dict[str, object]] = []
    for day_index, date in enumerate(evaluation_dates):
        if not peak_days[day_index]:
            continue
        day_start = day_index * 24
        hours = np.arange(day_start, day_start + 24)
        selected = hours[
            (actual.index[hours].hour >= PEAK_WINDOW_START_HOUR)
            & (actual.index[hours].hour < PEAK_WINDOW_END_HOUR)
        ]
        event_row: dict[str, object] = {
            "target_date": date.date().isoformat(),
            "window": f"{PEAK_WINDOW_START_HOUR:02d}:00-{PEAK_WINDOW_END_HOUR:02d}:00",
            "candidate_dates": ";".join(
                candidate.date().isoformat() for candidate in candidate_lookup[date]
            ),
        }
        for model_name, prediction in (
            ("hgb", hgb_prediction),
            ("ridge", ridge_prediction),
            ("baseline", day_matching),
        ):
            day_metrics = _metric_values(
                actual_values[selected],
                prediction[selected],
            )
            event_row.update(
                {f"{model_name}_{key}": value for key, value in day_metrics.items()}
            )
        event_rows.append(event_row)
    return row, event_rows


def _records(frame: pd.DataFrame) -> list[dict[str, object]]:
    return json.loads(frame.to_json(orient="records"))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run_fleet(run_id: str) -> tuple[dict[str, object], list[Path]]:
    electricity = _read_2016()
    ridge_results = pd.read_csv(RIDGE_RESULTS_PATH).set_index("building_id")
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
    building_path = TABLE_DIR / f"peak_weighted_hgb_buildings_{run_id}.csv"
    event_path = TABLE_DIR / f"peak_weighted_hgb_events_{run_id}.csv.gz"
    exclusion_path = TABLE_DIR / f"peak_weighted_hgb_exclusions_{run_id}.csv"
    summary_path = TABLE_DIR / f"peak_weighted_hgb_summary_{run_id}.json"
    figure_path = FIGURE_DIR / f"peak_weighted_hgb_comparison_{run_id}.png"

    rows: list[dict[str, object]] = []
    exclusions: list[dict[str, str]] = []
    event_fields = [
        "building_id",
        "target_date",
        "window",
        "candidate_dates",
        "hgb_nmbe_percent",
        "hgb_cv_rmse_percent",
        "hgb_mae_kwh",
        "ridge_nmbe_percent",
        "ridge_cv_rmse_percent",
        "ridge_mae_kwh",
        "baseline_nmbe_percent",
        "baseline_cv_rmse_percent",
        "baseline_mae_kwh",
    ]
    with gzip.open(event_path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=event_fields)
        writer.writeheader()
        for building in sorted(ridge_results.index):
            if building not in electricity.columns:
                exclusions.append(
                    {
                        "building_id": building,
                        "reason_code": "SOURCE_BUILDING_MISSING",
                        "detail": (
                            "building from Ridge artifact is absent from electricity"
                        ),
                    }
                )
                continue
            ridge_config = PeakWeightedRidgeConfig(
                alpha=float(ridge_results.at[building, "alpha"]),
                peak_weight=float(ridge_results.at[building, "peak_weight"]),
            )
            try:
                row, event_rows = _evaluate_building(
                    electricity[building],
                    ridge_config,
                )
            except (ValueError, np.linalg.LinAlgError) as error:
                exclusions.append(
                    {
                        "building_id": building,
                        "reason_code": "COMMON_EVALUATION_UNAVAILABLE",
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
            for event_row in event_rows:
                writer.writerow({"building_id": building, **event_row})

    results = pd.DataFrame(rows)
    if results.empty:
        raise RuntimeError("no buildings were evaluable")
    exclusions_frame = pd.DataFrame(
        exclusions,
        columns=["building_id", "reason_code", "detail"],
    )
    results.to_csv(building_path, index=False)
    exclusions_frame.to_csv(exclusion_path, index=False)

    summary: dict[str, object] = {
        "run_id": run_id,
        "course_project": True,
        "protocol_version": PROTOCOL_VERSION,
        "analysis_year": 2016,
        "source_buildings": len(electricity.columns),
        "ridge_candidate_buildings": len(ridge_results),
        "evaluated_buildings": len(results),
        "excluded_from_common_comparison": len(exclusions_frame),
        "split": {
            "ridge_tuning_source": "January-June train; July-August validation",
            "refit": "2016-01-01 through 2016-08-31",
            "evaluation": "2016-09-01 through 2016-12-31",
        },
        "peak_day_rule": "top ceil(10%) eligible weekday daily maxima",
        "peak_window": "13:00 inclusive to 16:00 exclusive",
        "hgb_config": {
            key: value
            for key, value in vars(HGB_CONFIG).items()
        },
        "ridge_config_source": str(RIDGE_RESULTS_PATH.relative_to(ROOT)),
    }
    for model_name in ("hgb", "ridge", "baseline"):
        for scope in ("overall", "peak", "ordinary"):
            for metric in ("nmbe_percent", "cv_rmse_percent", "mae_kwh"):
                column = f"{model_name}_{scope}_{metric}"
                summary[f"{model_name}_{scope}_median_{metric}"] = float(
                    results[column].median()
                )
    summary.update(
        {
            "median_hgb_vs_baseline_peak_nmbe_reduction_points": float(
                results["hgb_vs_baseline_peak_nmbe_reduction_points"].median()
            ),
            "median_hgb_vs_ridge_peak_nmbe_reduction_points": float(
                results["hgb_vs_ridge_peak_nmbe_reduction_points"].median()
            ),
            "hgb_lower_peak_nmbe_than_baseline_count": int(
                (
                    results["hgb_peak_nmbe_percent"]
                    < results["baseline_peak_nmbe_percent"]
                ).sum()
            ),
            "hgb_lower_peak_nmbe_than_ridge_count": int(
                (
                    results["hgb_peak_nmbe_percent"]
                    < results["ridge_peak_nmbe_percent"]
                ).sum()
            ),
            "largest_hgb_peak_nmbe_improvements": _records(
                results.nlargest(
                    10,
                    "hgb_vs_baseline_peak_nmbe_reduction_points",
                )
            ),
            "largest_hgb_peak_nmbe_regressions": _records(
                results.nsmallest(
                    10,
                    "hgb_vs_baseline_peak_nmbe_reduction_points",
                )
            ),
        }
    )
    summary_path.write_text(json.dumps(summary, indent=2))

    fig, axes = plt.subplots(1, 2, figsize=(14, 6), constrained_layout=True)
    axes[0].boxplot(
        [
            results["baseline_peak_nmbe_percent"],
            results["ridge_peak_nmbe_percent"],
            results["hgb_peak_nmbe_percent"],
        ],
        tick_labels=["Day matching", "Ridge", "Histogram GB"],
        showfliers=False,
    )
    axes[0].axhline(0, color="black", linewidth=1)
    axes[0].set_ylabel("Per-building peak-window NMBE (%)")
    axes[0].set_title(f"{PROTOCOL_VERSION}: 13:00-16:00 peak bias")
    axes[1].scatter(
        results["baseline_peak_nmbe_percent"],
        results["hgb_peak_nmbe_percent"],
        s=8,
        alpha=0.35,
    )
    pair = results[
        ["baseline_peak_nmbe_percent", "hgb_peak_nmbe_percent"]
    ].to_numpy()
    lower = float(np.nanpercentile(pair, 2))
    upper = float(np.nanpercentile(pair, 98))
    axes[1].plot([lower, upper], [lower, upper], color="black", linewidth=1)
    axes[1].set_xlim(lower, upper)
    axes[1].set_ylim(lower, upper)
    axes[1].set_xlabel("Day-matching peak-window NMBE (%)")
    axes[1].set_ylabel("Histogram GB peak-window NMBE (%)")
    axes[1].set_title("Below diagonal means lower NMBE")
    fig.savefig(figure_path, dpi=160)
    plt.close(fig)

    artifact_checksums = {
        path.name: f"sha256:{_sha256(path)}"
        for path in (
            building_path,
            event_path,
            exclusion_path,
            figure_path,
        )
    }
    summary["artifact_checksums"] = artifact_checksums
    summary_path.write_text(json.dumps(summary, indent=2))
    return summary, [
        building_path,
        event_path,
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
        "course_context": "masters machine learning course project",
        "dataset": "BDG2 v1.0",
        "dataset_md5": "44393dc4cf61e84dec105e955368c890",
        "analysis_year": 2016,
        "protocol_version": PROTOCOL_VERSION,
        "peak_day_fraction": PEAK_DAY_FRACTION,
        "peak_window_start_hour": PEAK_WINDOW_START_HOUR,
        "peak_window_end_hour": PEAK_WINDOW_END_HOUR,
        "prediction_cutoff": "00:00 target day",
        "model": "per-building peak-weighted HistGradientBoostingRegressor",
        "features": "calendar,lag24,lag48,lag168,shifted24hmean,shifted7dmean",
        "weather_features": "none",
        **{f"hgb_{key}": value for key, value in vars(HGB_CONFIG).items()},
        "ridge_settings_source": str(RIDGE_RESULTS_PATH.relative_to(ROOT)),
        "refit_end_exclusive": REFIT_END.date().isoformat(),
        "evaluation_end_exclusive": EVALUATION_END.date().isoformat(),
    }
    tags = {
        "run_id": args.run_id,
        "paper_role": "exploratory",
        "protocol_status": "peak-window-frozen-broader-draft",
        "data_split": "2016-development",
        "model_family": "histogram-gradient-boosting",
        "course_project": "true",
    }
    with tracked_run(run_name=args.run_id, params=params, tags=tags) as run:
        summary, artifacts = _run_fleet(args.run_id)
        metrics = {
            key: value
            for key, value in summary.items()
            if isinstance(value, (int, float)) and not isinstance(value, bool)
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
            / "peak_weighted_hist_gradient_boosting.py",
            ROOT / "src" / "peak_aware_dr_baselines" / "peak_window.py",
            ROOT
            / "src"
            / "peak_aware_dr_baselines"
            / "models"
            / "peak_weighted_ridge.py",
            ROOT / "src" / "peak_aware_dr_baselines" / "baselines" / "day_matching.py",
            ROOT / "docs" / "peak-window-protocol.md",
            run_record,
        ):
            mlflow.log_artifact(artifact)
        mlflow_run_id = run.info.run_id

    print(json.dumps({"mlflow_run_id": mlflow_run_id, **summary}, indent=2))


if __name__ == "__main__":
    main()
