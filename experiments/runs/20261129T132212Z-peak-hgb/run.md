---
run_id: 20261129T132212Z-peak-hgb
status: complete
started_utc: 2026-11-29T13:22:12Z
completed_utc: 2026-11-29T13:28:30Z
owner: Sina Bagherzadeh Khiavi
paper_role: exploratory
protocol_version: peak-window-v1.0
protocol_status: peak-window-frozen-broader-draft
code_commit: a7df6eb936f74d8e29ecde022461fec52d62eca1
working_tree: dirty
config_snapshot: experiments/runs/20261129T132212Z-peak-hgb/config.yaml
dataset_name: Building Data Genome Project 2
dataset_version: v1.0
dataset_checksum: "md5:44393dc4cf61e84dec105e955368c890"
data_split: 2016-development
mlflow_experiment: peak-aware-dr-baselines
mlflow_tracking_uri: sqlite:///mlflow.db
mlflow_run_id: 0cd710ec6efe4c9c888e49d70f41da59
random_seed: 20261128
---

# Run: Peak-weighted histogram gradient boosting under frozen peak-window v1.0

## Before the run

### Question and hypothesis

- Question: In this master's machine learning course project, does one
  nonlinear per-building peak-weighted histogram gradient-boosting model reduce
  2016 peak-window underprediction relative to both ten-day day matching and
  the existing peak-weighted Ridge candidate?
- Expected result: Nonlinear interactions may reduce median 13:00–16:00 proxy
  peak-day NMBE, but fixed upward peak weighting may increase peak MAE or
  ordinary-day overprediction.
- Why this run is needed: The course project has tested only a conventional
  baseline and a linear learned model. This run exercises one lightweight
  nonlinear family without adding a dependency.
- Decision this run will inform: Whether histogram gradient boosting merits
  blocked-fold tuning, not whether it is the final selected model.

### Protocol and leakage checkpoint

- Open protocol decisions relevant to this run: final scale/coverage
  eligibility, holidays, DST handling, morning adjustment, ordinary-day
  sampling, multi-fold tuning, and final model promotion remain open.
- Prediction cutoff: 00:00 at the start of each target source-local day.
- Event window: frozen `peak-window-v1.0`, 13:00 inclusive to 16:00 exclusive.
- Latest load timestamp allowed: the same hour on the prior day; every
  load-derived feature is shifted by at least 24 hours.
- Latest weather timestamp allowed: not applicable; weather is excluded.
- Weather assumption: leakage-strict track with no weather features.
- Candidate days precede event day: yes.
- Event-window load excluded from features: yes. It is used only to assign
  retrospective proxy peak labels and calculate errors.
- 2017 data accessed: **no**; the runner reads exactly the 8,784 rows of 2016.

### Inputs and data choices

- Data source, DOI, version, and checksum: BDG2 v1.0,
  DOI 10.5281/zenodo.3887306, MD5
  `44393dc4cf61e84dec105e955368c890`.
- Date range and split: refit through 2016-08-31; evaluate
  2016-09-01 through 2016-12-31. Existing Ridge settings were selected by its
  January-June training and July-August validation run.
- Meter/building population: the 1,289 buildings evaluable in the existing
  Ridge run form the candidate common comparison set.
- Eligibility thresholds: existing Ridge availability plus at least 500 finite
  pre-September training hours, ten complete evaluation days, and finite,
  non-zero-denominator common comparison windows. This remains exploratory,
  not the final course-project eligibility rule.
- Exclusions and reasons: every unavailable building will be written to a
  machine-readable exclusion table.
- Timezone/DST policy: BDG2 source timestamps are treated as supplied local
  clock values; final DST handling remains open.
- Features available at prediction time: hour, weekday, and annual cycles;
  24-, 48-, and 168-hour load lags; 24-hour and seven-day summaries shifted by
  at least 24 hours.
- Model/baseline and hyperparameters: fixed
  `HistGradientBoostingRegressor` with squared loss, learning rate 0.05,
  60 iterations, 15 leaves, 40 minimum samples per leaf, L2 regularization 1,
  and training-fold top-decile hours weighted 3. Comparators are ten-day day
  matching and the existing per-building Ridge alpha/weight settings.

### Planned execution

- Configuration snapshot:
  `experiments/runs/20261129T132212Z-peak-hgb/config.yaml`.
- Planned command: `uv run python
  scripts/run_peak_aware_hist_gradient_boosting.py --run-id
  20261129T132212Z-peak-hgb`.
- MLflow parameters/tags to log: course context, data identity, 2016 split,
  frozen endpoint, feature set, nonlinear hyperparameters, peak weighting,
  Ridge settings source, protocol status, and model family.
- MLflow metrics to log: evaluated/excluded buildings and per-building median
  NMBE, CV(RMSE), and MAE overall, on frozen peak windows, and on ordinary
  windows for histogram boosting, Ridge, and day matching.
- MLflow artifacts to log: per-building comparison, proxy-event manifest with
  exact day-matching candidates, exclusions, summary, figure, configuration,
  run record, protocol, and source snapshots.
- Expected outputs: one reproducible 2016-only common-set comparison under
  `peak-window-v1.0`.

## After the run

### Execution and validation

- MLflow run ID: `0cd710ec6efe4c9c888e49d70f41da59`
- MLflow run status: FINISHED
- Actual command: `UV_PROJECT_ENVIRONMENT=/tmp/peak-aware-venv
  UV_PYTHON_INSTALL_DIR=/tmp/peak-aware-uv-python
  UV_CACHE_DIR=/tmp/peak-aware-uv-cache /tmp/peak-aware-uv/bin/uv run python
  scripts/run_peak_aware_hist_gradient_boosting.py --run-id
  20261129T132212Z-peak-hgb`
- Tests/checks and outcomes: Before execution, 15 focused nonlinear, frozen
  window, Ridge, and day-matching tests passed. Ruff found one long line; it
  was corrected and the focused lint check then passed. After execution, the
  complete Ruff check passed and the full suite passed: 32 tests. The suite
  emitted one third-party SQLAlchemy deprecation warning from MLflow.
- Warnings, failures, or deviations: The original temporary `uv` executable
  and Python environment had disappeared after an earlier app restart. `uv`
  was restored, and the locked Python 3.11 environment was recreated under
  `/tmp`; the first attempted in-repository environment recreation failed
  because the stale ignored `.venv` was read-only. MLflow printed an
  informational tracing hint. The run itself completed successfully. The
  summary file's embedded self-checksum was calculated before its final
  checksum field was written and is therefore non-authoritative; the actual
  checksum is recorded in this run record, and the script was corrected after
  the run to omit impossible self-checksums.

### Results

- Per-building metrics artifact:
  `reports/tables/peak_weighted_hgb_buildings_20261129T132212Z-peak-hgb.csv`
- Aggregate NMBE: Across 1,286 common evaluable buildings, median frozen
  peak-window NMBE was +5.9787% for histogram boosting, +4.2390% for Ridge, and
  +7.7038% for day matching. Overall median NMBE was -3.6416%, -3.2134%, and
  -1.4021%, respectively.
- Aggregate CV(RMSE): Median frozen peak-window CV(RMSE) was 12.5388% for
  histogram boosting, 11.4891% for Ridge, and 12.6625% for day matching.
- Aggregate MAE: Median frozen peak-window MAE was 10.2626 kWh for histogram
  boosting, 9.0684 kWh for Ridge, and 9.7813 kWh for day matching.
- Uncertainty/comparison result: No bootstrap was run. The median per-building
  histogram-boosting NMBE reduction was +1.1895 percentage points versus day
  matching but -1.6046 points versus Ridge. Histogram boosting had lower
  peak-window NMBE than day matching for 754 buildings and lower NMBE than
  Ridge for 455 buildings.

### Artifact manifest

| Artifact | Purpose | Path or URI | Checksum |
| --- | --- | --- | --- |
| Comparison figure | Frozen-window bias comparison | `reports/figures/peak_weighted_hgb_comparison_20261129T132212Z-peak-hgb.png` | `sha256:76010b93ddb5ac0a7ef088cdfe1a62e16e192729cdecedde2aa7e51de1ff57fc` |
| Per-building comparison | Common-set model and comparator metrics | `reports/tables/peak_weighted_hgb_buildings_20261129T132212Z-peak-hgb.csv` | `sha256:09ca20de5ed76622b30cf23458d4a419a902882ccee9a19d35dcd6e8a96a368c` |
| Proxy-event manifest | Event dates, windows, candidate dates, and metrics | `reports/tables/peak_weighted_hgb_events_20261129T132212Z-peak-hgb.csv.gz` | `sha256:6956bf299efe32ff62b5552056b14c1ee39419ca8754485074315705dd6c113a` |
| Exclusions | Three common-set exclusion reasons | `reports/tables/peak_weighted_hgb_exclusions_20261129T132212Z-peak-hgb.csv` | `sha256:ce724f2e22ea27f656fc46d84bbfb3523f7ef2ac570c98e311815c357ed6e577` |
| Run summary | Configuration and aggregate comparison | `reports/tables/peak_weighted_hgb_summary_20261129T132212Z-peak-hgb.json` | `sha256:9b838a7f06d62acea875bd308601dd557beed561bb7ec3c0539d6fb71f7127af` |

### Interpretation

- Main finding: The fixed nonlinear model reduced median peak-window
  underprediction relative to day matching, but it was worse than Ridge on
  peak NMBE and worse than both comparators on median peak MAE. It also
  overpredicted more over the full evaluation block.
- Does the evidence support the hypothesis? Only relative to the conventional
  baseline's signed bias. It does not support promoting this fixed histogram
  gradient-boosting configuration because the gain did not survive comparison
  with Ridge and came with higher absolute error.
- Limitations: One blocked split; fixed, untuned nonlinear hyperparameters;
  provisional common eligibility; no morning adjustment or weather; Ridge
  settings inherited from a prior full-day tuning objective; proxy events
  rather than dispatched events; no bootstrap uncertainty; and the broader
  protocol remains draft.
- Unexpected observations: Only 1,286 of the 1,289 Ridge buildings remained in
  the common set. Two had zero actual peak-window denominators and one had fewer
  than 500 finite pre-September training hours. The nonlinear model beat day
  matching by signed NMBE for a majority of buildings but had higher fleet
  median peak MAE.

### Decision

- Outcome: revise
- Decision and rationale: Keep the leakage-safe nonlinear pipeline and frozen
  endpoint, but do not promote this fixed peak-weighted histogram model. A
  nonlinear family needs 2016-only blocked tuning or quantile loss before it
  can challenge Ridge.
- Next run or action: Freeze final scale/coverage eligibility, replace the
  single split with multiple blocked 2016 folds, and compare mean, weighted,
  and quantile histogram boosting under the same ordinary-day constraint.
- Paper sections affected: course-project methods, exploratory results, and
  limitations.
- Open questions remaining: final eligibility, holidays, DST, morning
  adjustment, ordinary-day sampling, nonlinear hyperparameter grid, quantile
  grid, and paired bootstrap design.

## Amendments

Append corrections here; never replace the original record.

| Date (UTC) | Change | Reason | Author |
| --- | --- | --- | --- |
