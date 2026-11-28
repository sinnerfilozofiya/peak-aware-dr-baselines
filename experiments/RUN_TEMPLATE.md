---
run_id: YYYYMMDDTHHMMSSZ-short-name
status: planned # planned | running | complete | failed | interrupted
started_utc:
completed_utc:
owner:
paper_role: exploratory # exploratory | method | result | sensitivity | final
protocol_version:
protocol_status: draft # draft | frozen | amended
code_commit:
working_tree: clean # clean | dirty; attach code.diff when dirty
config_snapshot:
dataset_name: Building Data Genome Project 2
dataset_version: v1.0
dataset_checksum:
data_split: 2016-development
mlflow_experiment: peak-aware-dr-baselines
mlflow_tracking_uri: sqlite:///mlflow.db
mlflow_run_id: REQUIRED
random_seed: 20261128
---

# Run: short descriptive title

## Before the run

### Question and hypothesis

- Question:
- Expected result:
- Why this run is needed:
- Decision this run will inform:

### Protocol and leakage checkpoint

- Open protocol decisions relevant to this run:
- Prediction cutoff:
- Event window:
- Latest load timestamp allowed:
- Latest weather timestamp allowed:
- Weather assumption:
- Candidate days precede event day: yes/no
- Event-window load excluded from features: yes/no
- 2017 data accessed: **no**

### Inputs and data choices

- Data source, DOI, version, and checksum:
- Date range and split:
- Meter/building population:
- Eligibility thresholds:
- Exclusions and reasons:
- Timezone/DST policy:
- Features available at prediction time:
- Model/baseline and hyperparameters:

### Planned execution

- Configuration snapshot:
- Planned command:
- MLflow parameters/tags to log:
- MLflow metrics to log:
- MLflow artifacts to log:
- Expected outputs:

## After the run

### Execution and validation

- MLflow run ID:
- MLflow run status:
- Actual command:
- Tests/checks and outcomes:
- Warnings, failures, or deviations:

### Results

- Per-building metrics artifact:
- Aggregate NMBE:
- Aggregate CV(RMSE):
- Aggregate MAE:
- Uncertainty/comparison result:

### Artifact manifest

| Artifact | Purpose | Path or URI | Checksum |
| --- | --- | --- | --- |
| | | | |

### Interpretation

- Main finding:
- Does the evidence support the hypothesis?
- Limitations:
- Unexpected observations:

### Decision

- Outcome: keep / reject / revise / inconclusive
- Decision and rationale:
- Next run or action:
- Paper sections affected:
- Open questions remaining:

## Amendments

Append corrections here; never replace the original record.

| Date (UTC) | Change | Reason | Author |
| --- | --- | --- | --- |
