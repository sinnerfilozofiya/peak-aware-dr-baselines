#!/usr/bin/env python3
"""Create a reproducible, 2016-only visual overview of downloaded BDG2 data."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd
import seaborn as sns

from peak_aware_dr_baselines.tracking import tracked_run

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw" / "bdg2"
FIGURE_DIR = ROOT / "reports" / "figures"
TABLE_DIR = ROOT / "reports" / "tables"
RUN_ID = "20261128T192200Z-data-overview"
RUN_RECORD = ROOT / "experiments" / "runs" / RUN_ID / "run.md"

FIGURES = {
    "summer": FIGURE_DIR / f"bdg2_2016_summer_load_examples_{RUN_ID}.png",
    "peaks": FIGURE_DIR / f"bdg2_2016_daily_peak_distribution_{RUN_ID}.png",
    "heatmap": FIGURE_DIR / f"bdg2_2016_month_hour_heatmap_{RUN_ID}.png",
}
STATS_PATH = TABLE_DIR / f"bdg2_data_overview_stats_{RUN_ID}.json"
WALKTHROUGH_PATH = ROOT / "reports" / f"bdg2_data_overview_{RUN_ID}.md"


def _metadata_value(
    metadata: pd.DataFrame, building_id: str, column: str
) -> str | float | None:
    if building_id not in metadata.index or column not in metadata.columns:
        return None
    value = metadata.at[building_id, column]
    return None if pd.isna(value) else value


def _building_summary(
    building_id: str,
    metadata: pd.DataFrame,
    summer_q99: pd.Series,
    peak_ratio: pd.Series,
    summer: pd.DataFrame,
) -> dict[str, object]:
    return {
        "building_id": building_id,
        "site_id": _metadata_value(metadata, building_id, "site_id"),
        "primary_use": _metadata_value(
            metadata, building_id, "primaryspaceusage"
        ),
        "summer_q99_kwh": round(float(summer_q99[building_id]), 3),
        "summer_peak_ratio": round(float(peak_ratio[building_id]), 3),
        "summer_max_timestamp": summer[building_id].idxmax().isoformat(),
    }


def _plot_summer_examples(
    load_2016: pd.DataFrame,
    buildings: list[str],
    center: pd.Timestamp,
) -> None:
    start = center.floor("D") - pd.Timedelta(days=7)
    end = center.floor("D") + pd.Timedelta(days=7, hours=23)
    view = load_2016.loc[start:end, buildings]

    fig, axes = plt.subplots(
        len(buildings),
        1,
        figsize=(13, 7),
        sharex=True,
        constrained_layout=True,
    )
    axes = np.atleast_1d(axes)
    for axis, building_id in zip(axes, buildings, strict=True):
        axis.plot(view.index, view[building_id], linewidth=1.1)
        axis.set_title(building_id)
        axis.set_ylabel("Hourly electricity (kWh)")
        axis.grid(alpha=0.25)
    axes[-1].set_xlabel("Local timestamp supplied by BDG2")
    fig.suptitle(
        "Representative high-demand summer stretch · 2016 development data",
        fontsize=14,
    )
    fig.savefig(FIGURES["summer"], dpi=160)
    plt.close(fig)


def _plot_daily_peak_distribution(daily_peaks: pd.DataFrame) -> pd.Series:
    per_building_q95 = daily_peaks.quantile(0.95).dropna()
    positive = per_building_q95[per_building_q95 > 0]
    bins = np.geomspace(positive.min(), positive.max(), 40)

    fig, axis = plt.subplots(figsize=(10, 5.5), constrained_layout=True)
    axis.hist(positive, bins=bins, color="#4472C4", alpha=0.85)
    axis.set_xscale("log")
    axis.set_xlabel("Per-building 95th percentile daily peak (kWh, log scale)")
    axis.set_ylabel("Number of buildings")
    axis.set_title("Distribution of 2016 daily peak electricity across buildings")
    axis.grid(axis="y", alpha=0.25)
    fig.savefig(FIGURES["peaks"], dpi=160)
    plt.close(fig)
    return per_building_q95


def _plot_month_hour_heatmap(load_2016: pd.DataFrame, eligible: pd.Index) -> None:
    building_means = load_2016[eligible].mean()
    normalized = load_2016[eligible].div(building_means)
    month_hour = (
        normalized.groupby([normalized.index.month, normalized.index.hour])
        .median()
        .median(axis=1)
        .unstack()
    )

    fig, axis = plt.subplots(figsize=(12, 6), constrained_layout=True)
    sns.heatmap(
        month_hour,
        cmap="viridis",
        ax=axis,
        cbar_kws={"label": "Median normalized load (building mean = 1)"},
    )
    axis.set_xlabel("Hour of day (local clock)")
    axis.set_ylabel("Month")
    axis.set_title("Typical month-by-hour electricity pattern · 2016")
    fig.savefig(FIGURES["heatmap"], dpi=160)
    plt.close(fig)


def _top_site_peak_ratios(
    peak_ratio: pd.Series, metadata: pd.DataFrame
) -> list[dict[str, object]]:
    mapping = metadata.reindex(peak_ratio.index)["site_id"]
    site_ratio = peak_ratio.groupby(mapping).median().sort_values(ascending=False)
    return [
        {"site_id": site, "median_building_peak_ratio": round(float(value), 3)}
        for site, value in site_ratio.head(5).items()
    ]


def _write_walkthrough(stats: dict[str, object]) -> None:
    absolute = stats["selected_buildings"]["highest_absolute_summer_peak"]
    relative = stats["selected_buildings"]["sharpest_relative_summer_peak"]
    top_sites = ", ".join(
        f"{item['site_id']} ({item['median_building_peak_ratio']:.2f}x)"
        for item in stats["top_sites_by_median_peak_ratio"][:3]
    )

    text = f"""# BDG2 data overview

The downloaded subset has three complementary files. `electricity_cleaned.csv`
is a wide hourly table: one timestamp column and one column per electricity
meter/building. `metadata.csv` maps those building identifiers to sites,
timezones, floor area, and primary-use categories. `weather.csv` is a long
hourly table keyed by timestamp and site, with air and dew temperature, cloud
cover, precipitation, pressure, wind direction, and wind speed. Electricity is
reported as hourly kWh. Source timestamps run from
{stats['timestamp_start']} through {stats['timestamp_end']}.

There are {stats['electricity_buildings']:,} electricity columns covering
{stats['electricity_sites']:,} metadata sites. Across the complete source table,
{stats['electricity_missing_percent']:.1f}% of electricity cells are missing;
the corresponding 2016 development-only rate is
{stats['electricity_2016_missing_percent']:.1f}%. Weather covers
{stats['weather_sites']:,} sites, with an overall numeric missing rate of
{stats['weather_missing_percent']:.1f}%. Missingness and local-clock/DST
handling therefore need explicit eligibility rules before modeling.

The representative summer plot uses {absolute['building_id']} at
{absolute['site_id']} because it has the largest 2016 summer 99th-percentile
load among buildings with at least 90% coverage, and
{relative['building_id']} at {relative['site_id']} because it has the sharpest
summer peak relative to its own annual median. Their summer 99th-percentile
loads are {absolute['summer_q99_kwh']:.1f} and
{relative['summer_q99_kwh']:.1f} kWh, respectively. By the median building-level
peak ratio, the strongest summer-peaking sites are {top_sites}. These are
descriptive screening results, not frozen eligibility or proxy-event choices.

The daily-peak histogram shows that building scale varies by orders of
magnitude, so raw pooled errors would let the largest meters dominate. The
month-by-hour heatmap therefore normalizes each sufficiently complete building
by its own 2016 mean before taking a fleet median. It reveals the typical
intraday and seasonal shape without inspecting 2017 model performance.
"""
    WALKTHROUGH_PATH.write_text(text)


def _create_overview() -> tuple[dict[str, object], str, str, int]:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)

    metadata = pd.read_csv(DATA_DIR / "metadata.csv").set_index("building_id")
    electricity = pd.read_csv(
        DATA_DIR / "electricity_cleaned.csv",
        parse_dates=["timestamp"],
        index_col="timestamp",
    )
    weather = pd.read_csv(DATA_DIR / "weather.csv", parse_dates=["timestamp"])

    load_2016 = electricity.loc[electricity.index.year == 2016]
    summer = load_2016.loc[load_2016.index.month.isin([6, 7, 8])]
    coverage = load_2016.notna().mean()
    annual_median = load_2016.median()
    summer_q99 = summer.quantile(0.99)
    peak_ratio = summer_q99.div(annual_median)
    eligible = coverage[(coverage >= 0.90) & (annual_median > 1)].index
    if eligible.empty:
        raise RuntimeError("No building met the descriptive coverage threshold.")

    absolute_building = summer_q99[eligible].idxmax()
    relative_order = peak_ratio[eligible].sort_values(ascending=False).index
    relative_building = next(
        building for building in relative_order if building != absolute_building
    )
    selected = [absolute_building, relative_building]
    center = summer[absolute_building].idxmax()

    _plot_summer_examples(load_2016, selected, center)
    daily_peaks = load_2016.resample("D").max()
    per_building_daily_peak_q95 = _plot_daily_peak_distribution(daily_peaks)
    _plot_month_hour_heatmap(load_2016, eligible)

    electricity_sites = metadata.reindex(electricity.columns)["site_id"].nunique()
    weather_numeric = weather.select_dtypes(include="number")
    stats: dict[str, object] = {
        "dataset": "Building Data Genome Project 2 v1.0",
        "load_unit": "hourly kWh",
        "timestamp_start": electricity.index.min().isoformat(),
        "timestamp_end": electricity.index.max().isoformat(),
        "electricity_timestamps": len(electricity),
        "electricity_buildings": int(electricity.shape[1]),
        "metadata_buildings": len(metadata),
        "electricity_sites": int(electricity_sites),
        "weather_sites": int(weather["site_id"].nunique()),
        "electricity_missing_percent": round(
            float(electricity.isna().to_numpy().mean() * 100), 3
        ),
        "electricity_2016_missing_percent": round(
            float(load_2016.isna().to_numpy().mean() * 100), 3
        ),
        "weather_missing_percent": round(
            float(weather_numeric.isna().to_numpy().mean() * 100), 3
        ),
        "buildings_with_any_2016_load": int(
            load_2016.notna().any(axis=0).sum()
        ),
        "buildings_with_90pct_2016_coverage": int((coverage >= 0.90).sum()),
        "selected_buildings": {
            "highest_absolute_summer_peak": _building_summary(
                absolute_building, metadata, summer_q99, peak_ratio, summer
            ),
            "sharpest_relative_summer_peak": _building_summary(
                relative_building, metadata, summer_q99, peak_ratio, summer
            ),
        },
        "daily_peak_q95_kwh": {
            "median_across_buildings": round(
                float(per_building_daily_peak_q95.median()), 3
            ),
            "p90_across_buildings": round(
                float(per_building_daily_peak_q95.quantile(0.90)), 3
            ),
        },
        "top_sites_by_median_peak_ratio": _top_site_peak_ratios(
            peak_ratio[eligible], metadata
        ),
        "sample_directory": {
            "intentional_fixture": True,
            "contents": [".gitkeep"],
        },
    }
    STATS_PATH.write_text(json.dumps(stats, indent=2))
    _write_walkthrough(stats)

    return stats, absolute_building, relative_building, len(eligible)


def main() -> None:
    params = {
        "dataset": "BDG2",
        "dataset_version": "v1.0",
        "dataset_md5": "44393dc4cf61e84dec105e955368c890",
        "analysis_year": 2016,
        "summer_months": "6,7,8",
        "descriptive_coverage_threshold": 0.90,
        "protocol_status": "draft",
        "code_commit": "d1eb634936df7032491066434475f3592e805c7f",
    }
    tags = {
        "run_id": RUN_ID,
        "paper_role": "exploratory",
        "data_split": "2016-development",
    }
    with tracked_run(run_name=RUN_ID, params=params, tags=tags) as run:
        stats, absolute_building, relative_building, eligible_count = (
            _create_overview()
        )
        mlflow.log_params(
            {
                "absolute_peak_building": absolute_building,
                "relative_peak_building": relative_building,
            }
        )
        mlflow.log_metrics(
            {
                "electricity_buildings": stats["electricity_buildings"],
                "electricity_sites": stats["electricity_sites"],
                "electricity_missing_percent": stats[
                    "electricity_missing_percent"
                ],
                "electricity_2016_missing_percent": stats[
                    "electricity_2016_missing_percent"
                ],
                "weather_missing_percent": stats["weather_missing_percent"],
                "eligible_buildings_descriptive": eligible_count,
            }
        )
        for path in [*FIGURES.values(), STATS_PATH, WALKTHROUGH_PATH, RUN_RECORD]:
            mlflow.log_artifact(str(path))
        mlflow_run_id = run.info.run_id

    print(json.dumps({"mlflow_run_id": mlflow_run_id, **stats}, indent=2))


if __name__ == "__main__":
    main()
