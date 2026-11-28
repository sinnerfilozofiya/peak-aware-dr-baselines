---
run_id: 20261128T205020Z-peak-ridge
status: complete
started_utc: 2026-11-28T20:50:20Z
completed_utc: 2026-11-28T20:52:43Z
owner: Sina Bagherzadeh Khiavi
paper_role: exploratory
protocol_version: draft-2026-11-28
protocol_status: draft
code_commit: 6125ad422a8768a248d31dcd27c54773af53a262
working_tree: dirty
config_snapshot: scripts/run_peak_aware_ridge.py
dataset_name: Building Data Genome Project 2
dataset_version: v1.0
dataset_checksum: "md5:44393dc4cf61e84dec105e955368c890"
data_split: 2016-development
mlflow_experiment: peak-aware-dr-baselines
mlflow_tracking_uri: sqlite:///mlflow.db
mlflow_run_id: 32191786ffc64415b14735d8169b2278
random_seed: 20261128
---

# Run: Peak-weighted Ridge 2016 candidate

## Before the run

### Question and hypothesis

- Question: Can a transparent peak-weighted Ridge model reduce retrospective
  peak-day underprediction relative to the ten-prior-weekday benchmark while
  preserving ordinary-day accuracy, using development data only?
- Expected result: Peak weighting will lower peak-day NMBE for some buildings,
  but may trade bias for higher MAE or ordinary-day overprediction.
- Why this run is needed: Exercise the complete 2016-only feature, tuning,
  blocked-evaluation, and benchmark-comparison path before nonlinear or quantile
  models.
- Decision this run will inform: Whether weighted linear modeling is a useful
  candidate or only a pipeline sanity check before gradient boosting.

### Protocol and leakage checkpoint

- Open protocol decisions relevant to this run: final proxy-peak rule, primary
  event window, prediction cutoff, holidays, DST, eligibility, morning
  adjustment, and global versus per-building learned models.
- Prediction cutoff: Start of each target day.
- Event window: Complete 24-hour weekday for this exploratory candidate.
- Latest load timestamp allowed: The same hour on the prior day; every load
  feature is shifted by at least 24 hours.
- Latest weather timestamp allowed: Not applicable; weather is excluded.
- Weather assumption: Leakage-strict, no weather features.
- Candidate days precede event day: yes.
- Event-window load excluded from features: yes. Retrospective peak labels use
  target outcomes only for weighting, tuning strata, and evaluation.
- 2017 data accessed: **no**; the script reads exactly the first 8,784 rows,
  corresponding to 2016.

### Inputs and data choices

- Data source, DOI, version, and checksum: BDG2 v1.0,
  DOI 10.5281/zenodo.3887306, MD5
  `44393dc4cf61e84dec105e955368c890`.
- Date range and split: Train January-June 2016; tune July-August; refit through
  August; evaluate September-December 2016.
- Meter/building population: Attempt every electricity building with sufficient
  baseline, feature, validation, and evaluation coverage.
- Eligibility thresholds: Exploratory operational requirements only; final
  paper eligibility remains open.
- Exclusions and reasons: Every unavailable building is recorded with a reason.
- Timezone/DST policy: Source timestamps are treated as supplied local clock;
  final DST handling remains open.
- Features available at prediction time: Calendar cycles; 24-, 48-, and
  168-hour lags; 24-hour and seven-day summaries shifted by 24 hours.
- Model/baseline and hyperparameters: Per-building Ridge; alpha in
  `{0.1, 1, 10}`; training top-decile hourly load weight in `{1, 3, 10}`;
  unadjusted ten-prior-complete-weekday comparator.

### Planned execution

- Configuration snapshot: constants in `scripts/run_peak_aware_ridge.py` and
  option rationale in `docs/peak-aware-options.md`.
- Planned command: `uv run python scripts/run_peak_aware_ridge.py --run-id
  20261128T205020Z-peak-ridge`
- MLflow parameters/tags to log: Data identity, split dates, model/features,
  alpha and weight grids, peak quantile/fraction, ordinary-day tolerance,
  protocol status, and model family.
- MLflow metrics to log: Evaluated/excluded buildings; model and benchmark
  building-level mean/median NMBE overall and on peak days; peak MAE; NMBE
  reduction; ordinary-day constraint outcomes.
- MLflow artifacts to log: Per-building comparison, compressed daily details
  with exact benchmark candidate dates, exclusions, summary, figure, option
  document, source snapshots, and this run record.
- Expected outputs: A reproducible 2016-only first peak-aware comparison.

## After the run

### Execution and validation

- MLflow run ID: `32191786ffc64415b14735d8169b2278`
- MLflow run status: FINISHED
- Actual command: `UV_LINK_MODE=copy
  UV_PYTHON_INSTALL_DIR=/tmp/peak-aware-uv-python
  UV_CACHE_DIR=/tmp/peak-aware-uv-cache /tmp/peak-aware-uv/bin/uv run python
  scripts/run_peak_aware_ridge.py --run-id
  20261128T205020Z-peak-ridge`
- Tests/checks and outcomes: Eleven focused model and day-matching tests passed
  before execution. After execution, Ruff passed and the full suite passed:
  28 tests. MLflow contains the expected parameters, metrics, code snapshots,
  and artifacts.
- Warnings, failures, or deviations: The full suite emitted one third-party
  SQLAlchemy deprecation warning from MLflow. The dirty working tree makes this
  exploratory. Only 1,289 of 1,578 buildings met the split-specific validation
  and evaluation requirements. Several linear models extrapolated badly across
  load-regime shifts.

### Results

- Per-building metrics artifact:
  `reports/tables/peak_weighted_ridge_buildings_20261128T205020Z-peak-ridge.csv`
- Aggregate NMBE: Overall building-level median was -3.2091% for Ridge versus
  -1.4005% for day matching. Retrospective peak-day median was +2.5183% versus
  +5.8962%.
- Aggregate CV(RMSE): Overall median was 17.1618% for Ridge versus 16.2089%;
  peak-day median was 13.1978% versus 13.9484%.
- Aggregate MAE: Overall median was 8.1841 kWh for Ridge versus 7.2308 kWh;
  peak-day median was 8.0383 versus 8.0032 kWh.
- Uncertainty/comparison result: No bootstrap was run. Median peak NMBE
  reduction was 2.4305 percentage points. Ridge reduced NMBE for 917 of the
  1,237 buildings with positive benchmark peak bias (74.1%).

### Artifact manifest

| Artifact | Purpose | Path or URI | Checksum |
| --- | --- | --- | --- |
| Comparison figure | Overall and peak-day bias comparison | `reports/figures/peak_weighted_ridge_comparison_20261128T205020Z-peak-ridge.png` | `sha256:8b59d3cdec2da1b089fb79555e39d9ef79158236a8a63806717f7b55650a8e3a` |
| Per-building results | Model, benchmark, tuning, and error metrics | `reports/tables/peak_weighted_ridge_buildings_20261128T205020Z-peak-ridge.csv` | `sha256:c7aaf5831f9e6271c59851246712b9a472430872c2dacd1ae433971aaebcadd8` |
| Daily details | Peak labels, errors, and exact benchmark candidate dates | `reports/tables/peak_weighted_ridge_daily_20261128T205020Z-peak-ridge.csv.gz` | `sha256:a130a419e46ccda1a59d70682f56f355823c764fdc0549133621a67ebdc122e7` |
| Exclusions | Split-specific unavailable buildings and reasons | `reports/tables/peak_weighted_ridge_exclusions_20261128T205020Z-peak-ridge.csv` | `sha256:7396787b218faf9304c8cb9aabe0929eac7df2f90ea5cf728e0bdc25f2c577ed` |
| Run summary | Aggregate comparison and selected-weight counts | `reports/tables/peak_weighted_ridge_summary_20261128T205020Z-peak-ridge.json` | `sha256:223eca4e98bd2f4dad323acd109428ac5ab06b5ea7be3a89a0d5906ad4ca2b87` |

### Interpretation

- Main finding: Ridge lowered median peak-day NMBE from +5.8962% to +2.5183%
  and lowered peak-day median CV(RMSE), but overall median NMBE became more
  negative (-3.2091% versus -1.4005%), overall MAE increased, and peak MAE was
  essentially unchanged (+0.75% median change).
- Does the evidence support the hypothesis? Partially. The candidate reduced
  underprediction bias on peak-labeled days, but did not satisfy the broader
  goal of preserving ordinary/full-period accuracy. It is a useful pipeline
  benchmark rather than a winning model.
- Limitations: One blocked split; provisional top-decile full-day peak labels;
  full-day rather than proposal peak windows; open eligibility/DST/holiday
  rules; no weather; per-building linear models; no uncertainty interval; and
  unstable extrapolation across regime changes.
- Unexpected observations: The tuner chose peak weight 1 for 891 buildings,
  weight 3 for 242, and weight 10 for 156. Thus most selected Ridge models were
  not peak-weighted. `Moose_education_Leland` worsened from +11.3570% benchmark
  peak NMBE to +25.0688%. `Moose_education_Florence` moved from +9.0512% to
  -1.9666%, but peak MAE rose from 41.44 to 70.10 kWh.

### Decision

- Outcome: revise
- Decision and rationale: Keep the leakage-safe feature, tuning, and comparison
  pipeline. Do not promote weighted Ridge as the final peak-aware model because
  its peak-bias reduction comes with worse overall bias/MAE and the selected
  configuration is unweighted for most buildings.
- Next run or action: Freeze a scale/coverage eligibility rule, add multiple
  blocked folds, then test nonlinear mean, weighted, and quantile gradient
  boosting with the same legal features and ordinary-day constraint.
- Paper sections affected: Exploratory learned-model methods only.
- Open questions remaining: All protocol choices listed above.

## Amendments

Append corrections here; never replace the original record.

| Date (UTC) | Change | Reason | Author |
| --- | --- | --- | --- |
