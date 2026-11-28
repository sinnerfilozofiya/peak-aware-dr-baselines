---
run_id: 20261128T201805Z-ten-day-smoke
status: complete
started_utc: 2026-11-28T20:18:05Z
completed_utc: 2026-11-28T20:18:55Z
owner: Sina Bagherzadeh Khiavi
paper_role: exploratory
protocol_version: draft-2026-11-28
protocol_status: draft
code_commit: d1eb634936df7032491066434475f3592e805c7f
working_tree: dirty
config_snapshot: scripts/run_ten_day_baseline.py
dataset_name: Building Data Genome Project 2
dataset_version: v1.0
dataset_checksum: "md5:44393dc4cf61e84dec105e955368c890"
data_split: 2016-development
mlflow_experiment: peak-aware-dr-baselines
mlflow_tracking_uri: sqlite:///mlflow.db
mlflow_run_id: c13ee4c7027a4c6f8350481a8138031c
random_seed: 20261128
---

# Run: Ten-prior-weekday mechanics smoke test

## Before the run

### Question and hypothesis

- Question: Does the first conventional baseline implementation produce a
  reproducible 24-hour prediction using only ten complete prior weekdays?
- Expected result: The prediction is finite, uses exactly ten dates before the
  target, and produces interpretable smoke-test errors.
- Why this run is needed: Establish the conventional baseline floor and prove
  its temporal behavior before choosing proxy events or peak-aware models.
- Decision this run will inform: Whether the implementation is ready for the
  citation-matched event protocol and morning adjustment.

### Protocol and leakage checkpoint

- Open protocol decisions relevant to this run: final eligibility thresholds,
  holidays, proxy-peak rule, primary event window, prediction cutoff, and
  morning-adjustment formula.
- Prediction cutoff: Start of the target local day for this mechanics run.
- Event window: None; full 24-hour target day.
- Latest load timestamp allowed: 23:00 on the last selected prior weekday.
- Latest weather timestamp allowed: Not applicable; weather is not used.
- Weather assumption: No weather features.
- Candidate days precede event day: yes.
- Event-window load excluded from features: yes.
- 2017 data accessed: **no**; the script reads exactly the first 8,784 rows,
  corresponding to 2016.

### Inputs and data choices

- Data source, DOI, version, and checksum: BDG2 v1.0,
  DOI 10.5281/zenodo.3887306, MD5
  `44393dc4cf61e84dec105e955368c890`.
- Date range and split: 2016 only.
- Meter/building population: At most the first 100 lexicographically sorted
  electricity columns are considered for deterministic smoke selection.
- Eligibility thresholds: Smoke-only rule: select the first building and first
  weekday with a complete non-zero target day and ten complete prior weekdays.
  This is not the paper's final eligibility rule.
- Exclusions and reasons: Incomplete days cannot serve as candidates or target.
- Timezone/DST policy: Source timestamps are treated as supplied local clock;
  this early-January mechanics case does not settle the DST protocol.
- Features available at prediction time: Same clock hours from ten complete
  prior weekdays.
- Model/baseline and hyperparameters: Unadjusted arithmetic mean of ten prior
  complete weekdays; holidays retained.

### Planned execution

- Configuration snapshot: constants and CLI arguments in
  `scripts/run_ten_day_baseline.py`.
- Planned command: `uv run python scripts/run_ten_day_baseline.py --run-id
  20261128T201805Z-ten-day-smoke`
- MLflow parameters/tags to log: dataset/checksum, split, building, target date,
  candidate rule/count, holiday rule, adjustment, event selection, weather use,
  protocol status, and paper role.
- MLflow metrics to log: Full-day NMBE, CV(RMSE), and MAE.
- MLflow artifacts to log: Actual-versus-baseline figure, hourly prediction
  table, and JSON run summary.
- Expected outputs: One deterministic, leakage-safe 2016 smoke prediction.

## After the run

### Execution and validation

- MLflow run ID: `c13ee4c7027a4c6f8350481a8138031c`
- MLflow run status: FINISHED
- Actual command: `UV_PYTHON_INSTALL_DIR=/tmp/peak-aware-uv-python
  UV_CACHE_DIR=/tmp/peak-aware-uv-cache /tmp/peak-aware-uv/bin/uv run python
  scripts/run_ten_day_baseline.py --run-id
  20261128T201805Z-ten-day-smoke`
- Tests/checks and outcomes: The five focused day-matching tests passed before
  execution. After execution, Ruff passed and the full suite passed: 22 tests.
  Tests cover strict prior-day ordering, future/event-day perturbation,
  weekends, missing candidates, insufficient history, and duplicate timestamps.
- Warnings, failures, or deviations: The full suite emitted one third-party
  SQLAlchemy deprecation warning from MLflow. The candidate set includes
  2016-01-01 because holiday exclusion remains an explicit open protocol choice.

### Results

- Per-building metrics artifact:
  `reports/tables/ten_day_smoke_predictions_20261128T201805Z-ten-day-smoke.csv`
- Aggregate NMBE: -13.0793%
- Aggregate CV(RMSE): 17.9946%
- Aggregate MAE: 66.2926 kWh
- Uncertainty/comparison result: Not applicable to one mechanics case.

### Artifact manifest

| Artifact | Purpose | Path or URI | Checksum |
| --- | --- | --- | --- |
| Actual versus baseline figure | Visual mechanics check | `reports/figures/ten_day_smoke_20261128T201805Z-ten-day-smoke.png` | `sha256:518b8ce3fa6819d4bed6b37c9ab9bf646327906c04473f341a7e052d48e13b2e` |
| Hourly predictions | Detailed 24-hour values | `reports/tables/ten_day_smoke_predictions_20261128T201805Z-ten-day-smoke.csv` | `sha256:26c27581a146c0eef62ccbac59b6bc83de0c2792d0c225705d2cc111987f9095` |
| Run summary | Selection, candidates, and metrics | `reports/tables/ten_day_smoke_summary_20261128T201805Z-ten-day-smoke.json` | `sha256:88f65fb41d18e5e368b7dd5e623060722f2ee343b7a2128bca3105a63924da44` |

### Interpretation

- Main finding: For `Bear_assembly_Angel` on 2016-01-15, the ten-day mean
  predicted 522.3722 kWh per hour versus 461.9521 kWh actual. NMBE was
  -13.0793%, meaning overprediction under the project's sign convention.
- Does the evidence support the hypothesis? The mechanics hypothesis is
  supported: the implementation produced a finite, reproducible prediction
  from exactly ten strictly prior weekdays. This run does not test the
  peak-aware research hypothesis.
- Limitations: One building, one outcome-independent full day, no proxy event,
  no holiday exclusion, no morning adjustment, and no uncertainty estimate.
- Unexpected observations: The deterministic first case overpredicted rather
  than underpredicted; this is not interpreted because the day was not selected
  as a peak event.

### Decision

- Outcome: keep
- Decision and rationale: Keep the leakage-safe core implementation. Do not use
  this smoke metric as comparative or paper evidence.
- Next run or action: Resolve and cite the holiday, proxy-event, primary-window,
  cutoff, eligibility, and morning-adjustment choices before running a 2016
  peak-window comparison.
- Paper sections affected: Methods only; this smoke result is not paper
  evidence about peak performance.
- Open questions remaining: All protocol choices listed above.

## Amendments

Append corrections here; never replace the original record.

| Date (UTC) | Change | Reason | Author |
| --- | --- | --- | --- |
