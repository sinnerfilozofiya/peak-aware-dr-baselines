---
run_id: 20261128T194056Z-bdg2-data-guide
status: complete
started_utc: 2026-11-28T19:40:56Z
completed_utc: 2026-11-28T19:43:47Z
owner: project team
paper_role: exploratory
protocol_version: draft-2026-11-28
protocol_status: draft
code_commit: d1eb634
working_tree: dirty
config_snapshot: not applicable
dataset_name: Building Data Genome Project 2
dataset_version: v1.0
dataset_checksum: "md5:44393dc4cf61e84dec105e955368c890"
data_split: 2016-development
mlflow_experiment: peak-aware-dr-baselines
mlflow_tracking_uri: sqlite:///mlflow.db
mlflow_run_id: 1fcbed06aa734921a3343bb7ca5ee194
random_seed: 20261128
---

# Run: Build the interactive BDG2 data guide

## Before the run

### Question and hypothesis

- Question: Can the three cleaned BDG2 inputs be documented in one offline,
  searchable guide without inspecting 2017 outcomes?
- Expected result: One self-contained HTML file covering every input column,
  file relationship, unit, data type, and protocol guardrail.
- Why this run is needed: New project users need a safe alternative to opening
  the 169 MiB wide electricity CSV directly in Cursor.
- Decision this run will inform: Whether the guide is suitable as the project's
  introductory data reference.

### Protocol and leakage checkpoint

- Open protocol decisions relevant to this run: None; this is descriptive
  documentation and does not select events, buildings, or models.
- Prediction cutoff: Not applicable.
- Event window: Not applicable.
- Latest load timestamp allowed: 2016-01-03T23:00:00 for the illustrative
  72-hour chart.
- Latest weather timestamp allowed: Header only; no weather values read.
- Weather assumption: Observed weather is documented but not treated as a
  prediction-time forecast.
- Candidate days precede event day: not applicable.
- Event-window load excluded from features: yes; no model is fit.
- 2017 data accessed: **no**; only CSV headers and the first 72 hours of 2016
  electricity are read.

### Inputs and data choices

- Data source, DOI, version, and checksum: BDG2 v1.0,
  DOI 10.5281/zenodo.3887306, archive MD5
  `44393dc4cf61e84dec105e955368c890`.
- Date range and split: Header documentation plus a 72-hour 2016 example.
- Meter/building population: All 1,578 electricity column names and all 1,636
  metadata buildings are documented; no building outcome is compared.
- Eligibility thresholds: None.
- Exclusions and reasons: None.
- Timezone/DST policy: The guide warns that site-local timezone and DST must be
  handled explicitly; it does not transform timestamps.
- Features available at prediction time: Not applicable.
- Model/baseline and hyperparameters: None.

### Planned execution

- Configuration snapshot: Not applicable.
- Planned command: `uv run python scripts/build_bdg2_data_guide.py --run-id
  20261128T194056Z-bdg2-data-guide`
- MLflow parameters/tags to log: dataset, split, sample hours, output format,
  offline dependency status, protocol status, and artifact type.
- MLflow metrics to log: Number of electricity, metadata, and weather fields
  documented.
- MLflow artifacts to log: `reports/bdg2_data_guide.html`.
- Expected outputs: A single self-contained interactive HTML data guide.

## After the run

### Execution and validation

- MLflow run ID: `1fcbed06aa734921a3343bb7ca5ee194`
- MLflow run status: FINISHED
- Actual command: `UV_PYTHON_INSTALL_DIR=/tmp/peak-aware-uv-python
  UV_CACHE_DIR=/tmp/peak-aware-uv-cache /tmp/peak-aware-uv/bin/uv run python
  scripts/build_bdg2_data_guide.py --run-id
  20261128T194056Z-bdg2-data-guide`
- Tests/checks and outcomes: Ruff passed; IDE diagnostics reported no errors;
  browser load, responsive layout, tab switching, live field search, and canvas
  rendering passed; no external URL, CDN script, or stylesheet reference was
  found.
- Warnings, failures, or deviations: Direct `file://` browser navigation was
  blocked by the test browser, so the file was tested through a temporary local
  HTTP server. The delivered HTML itself remains fully self-contained.

### Results

- Per-building metrics artifact: Not applicable.
- Aggregate NMBE: Not computed.
- Aggregate CV(RMSE): Not computed.
- Aggregate MAE: Not computed.
- Uncertainty/comparison result: Not applicable.

### Artifact manifest

| Artifact | Purpose | Path or URI | Checksum |
| --- | --- | --- | --- |
| Interactive BDG2 data guide | Human-readable data reference | `reports/bdg2_data_guide.html` | `sha256:bb27976dcb2652ec98e7cfd3e7658b07712f2c56f7bacefab977bd5efae2f37d` |

### Interpretation

- Main finding: The self-contained guide documents all 1,579 electricity CSV
  fields, all 32 metadata fields, and all 10 weather fields, while embedding
  only a 72-hour 2016 load example.
- Does the evidence support the hypothesis? Yes. The guide works offline and
  provides a searchable alternative to opening the wide raw electricity CSV.
- Limitations: Data types are recommended semantic types for analysis rather
  than a machine-enforced schema. Some metadata units are contributor-reported
  and must be confirmed before quantitative use.
- Unexpected observations: None.

### Decision

- Outcome: keep
- Decision and rationale: Keep the guide as the introductory BDG2 data
  reference; it is complete, offline, searchable, and protocol-aware.
- Next run or action: Update the guide if the input schema, protocol, or
  eligibility rules change.
- Paper sections affected: Data and reproducibility.
- Open questions remaining: Protocol decisions remain unchanged.

## Amendments

Append corrections here; never replace the original record.

| Date (UTC) | Change | Reason | Author |
| --- | --- | --- | --- |
