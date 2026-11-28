---
run_id: 20261128T192200Z-data-overview
status: complete
started_utc: 2026-11-28T19:22:00Z
completed_utc: 2026-11-28T19:23:20Z
owner: Sina Bagherzadeh Khiavi
paper_role: exploratory
protocol_version: draft
protocol_status: draft
code_commit: d1eb634936df7032491066434475f3592e805c7f
working_tree: dirty
config_snapshot: scripts/explore_data.py
dataset_name: Building Data Genome Project 2
dataset_version: v1.0
dataset_checksum: 44393dc4cf61e84dec105e955368c890
data_split: 2016-development
mlflow_experiment: peak-aware-dr-baselines
mlflow_tracking_uri: sqlite:///mlflow.db
mlflow_run_id: 65971ef4ba734d4c99df44660f9f5aa4
random_seed: 20261128
---

# Run: BDG2 data overview

## Before the run

### Question and hypothesis

- Question: What does the acquired BDG2 electricity subset contain, and which
  2016 buildings show the clearest summer peak behavior?
- Expected result: Hourly commercial loads will show heterogeneous scales,
  missingness, and distinct seasonal and intraday patterns.
- Why this run is needed: Establish a visual, data-quality-grounded overview
  before baseline modeling.
- Decision this run will inform: Which deterministic 2016 building is suitable
  for the first day-matching smoke experiment.

### Protocol and leakage checkpoint

- Open protocol decisions relevant to this run: eligibility thresholds,
  proxy-peak rule, primary event window, and timezone/DST policy.
- Prediction cutoff: not applicable; descriptive audit only.
- Event window: not selected.
- Latest load timestamp allowed: 2016-12-31 23:00:00 for derived load summaries.
- Latest weather timestamp allowed: 2016-12-31 23:00:00.
- Weather assumption: observed context only; not used as a model feature.
- Candidate days precede event day: not applicable.
- Event-window load excluded from features: yes; no model is fitted.
- 2017 data accessed: timestamps and data-quality counts only; no result metrics.

### Inputs and data choices

- Data source, DOI, version, and checksum: BDG2 v1.0,
  DOI 10.5281/zenodo.3887306, MD5
  44393dc4cf61e84dec105e955368c890.
- Date range and split: source coverage 2016-2017; visual analysis restricted to
  2016 development data.
- Meter/building population: cleaned electricity columns joined to metadata.
- Eligibility thresholds: no model eligibility decision is made in this run.
- Exclusions and reasons: buildings without 2016 observations are omitted from
  2016-derived plots.
- Timezone/DST policy: source timestamps are treated as supplied local clock
  values; DST behavior remains an audit item.
- Features available at prediction time: not applicable.
- Model/baseline and hyperparameters: none.

### Planned execution

- Configuration snapshot: constants in `scripts/explore_data.py`.
- Planned command: `uv run python scripts/explore_data.py`.
- MLflow parameters/tags to log: dataset version/checksum, split, chosen
  buildings, summer period, protocol status, and code commit.
- MLflow metrics to log: building/site counts, timestamp counts, missingness,
  and descriptive 2016 peak summaries.
- MLflow artifacts to log: figures, stats JSON, walkthrough, and run record.
- Expected outputs: representative load plot, daily-peak distribution,
  month-by-hour heatmap, stats JSON, and plain-language walkthrough.

## After the run

### Execution and validation

- MLflow run ID: `65971ef4ba734d4c99df44660f9f5aa4`
- MLflow run status: finished
- Actual command: `uv run python scripts/explore_data.py`
- Tests/checks and outcomes: script lint and syntax checks passed; analysis
  completed successfully.
- Warnings, failures, or deviations: no model or 2017 result metric was
  computed. Full-table missingness includes both source years as a data-quality
  audit only.

### Results

- The source contains 1,578 electricity columns across 19 sites and 17,544
  hourly timestamps from 2016-01-01 through 2017-12-31.
- Electricity missingness is 5.433% overall and 6.190% in 2016.
- Weather numeric missingness is 24.642%.
- 1,339 buildings have at least 90% observed 2016 hours.
- `Hog_education_Janell` has the highest absolute summer 99th-percentile load
  among the descriptive-coverage subset: 6,957.160 kWh.
- `Hog_office_Lavon` has the largest relative summer peak ratio, 73.057 times
  its annual median. Its near-zero periods make it a data-quality/operational
  review candidate rather than an automatic smoke-test choice.

### Artifact manifest

| Artifact | Purpose | Path or URI | Checksum |
| --- | --- | --- | --- |
| Summer load examples | Representative hourly traces | `reports/figures/bdg2_2016_summer_load_examples_20261128T192200Z-data-overview.png` | MLflow artifact |
| Daily peak distribution | Cross-building scale overview | `reports/figures/bdg2_2016_daily_peak_distribution_20261128T192200Z-data-overview.png` | MLflow artifact |
| Month-hour heatmap | Fleet-normalized temporal pattern | `reports/figures/bdg2_2016_month_hour_heatmap_20261128T192200Z-data-overview.png` | MLflow artifact |
| Statistics | Machine-readable audit summary | `reports/tables/bdg2_data_overview_stats_20261128T192200Z-data-overview.json` | MLflow artifact |
| Walkthrough | Plain-language interpretation | `reports/bdg2_data_overview_20261128T192200Z-data-overview.md` | MLflow artifact |

### Interpretation

- Main finding: BDG2 has the expected two-year hourly structure and broad site
  coverage, but building scale spans orders of magnitude and missingness is
  material, especially in weather.
- Does the evidence support the hypothesis? Yes; the 2016 fleet shows
  heterogeneous seasonal and intraday patterns.
- Limitations: descriptive 90% coverage is not a frozen eligibility rule, and
  source timestamps still require site-specific DST auditing.
- Unexpected observations: the strongest relative peak building contains
  extended near-zero periods, demonstrating why peak ratios require coverage
  and operational-quality checks.

### Decision

- Outcome: revise
- Decision and rationale: use this audit to define eligibility thresholds
  before choosing the deterministic smoke building; do not select
  `Hog_office_Lavon` solely because of its peak ratio.
- Next run or action: freeze missing-data, DST, and building-eligibility rules,
  then create the 2016-only committed sample fixture.
- Paper sections affected: data and limitations.
- Open questions remaining: all protocol event-window and eligibility choices.

## Amendments

| Date (UTC) | Change | Reason | Author |
| --- | --- | --- | --- |
