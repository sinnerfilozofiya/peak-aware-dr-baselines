# Peak-Aware Demand-Response Baselines — Project Startup Guide

## Repository

- **GitHub repository name:** `peak-aware-dr-baselines`
- **Python package name:** `peak_aware_dr_baselines`
- **Working title:** *Do Peak-Aware Models Cut the Under-Guess in Demand-Response Baselines?*

This guide initializes the research repository and delivers the first verified
experimental slice. Run all commands from a terminal. Do not copy the course
repository's complete dependency list; this project should have its own minimal
environment and lock file.

## 1. Initialize the repository

Create the repository beside the course-material repository:

```bash
cd /home/sina/Desktop
mkdir peak-aware-dr-baselines
cd peak-aware-dr-baselines

git init -b main
uv init --package --python 3.11

uv add numpy pandas pyarrow scipy scikit-learn lightgbm \
  mlflow matplotlib seaborn jupyterlab ipykernel pyyaml

uv add --dev pytest pytest-cov ruff
uv lock
```

Create the project directories:

```bash
mkdir -p \
  configs \
  data/{raw,interim,processed,sample} \
  docs \
  notebooks \
  paper \
  reports/{figures,tables} \
  scripts \
  tests \
  src/peak_aware_dr_baselines/{baselines,models}

touch \
  configs/.gitkeep \
  data/sample/.gitkeep \
  notebooks/.gitkeep \
  paper/.gitkeep \
  reports/figures/.gitkeep \
  reports/tables/.gitkeep \
  scripts/.gitkeep \
  tests/.gitkeep
```

Add these project-specific entries to `.gitignore`:

```gitignore
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.ipynb_checkpoints/

data/raw/
data/interim/
data/processed/

mlruns/
mlartifacts/
mlflow.db

paper/*.aux
paper/*.bbl
paper/*.blg
paper/*.log
paper/*.out
paper/*.synctex.gz
```

Preserve `data/sample/` so a small deterministic test fixture can be committed.

## 2. Freeze the experimental protocol

Create `docs/protocol.md` before implementing models. It must answer:

1. What exact published rule identifies a proxy peak day?
2. Which event window is the single primary endpoint?
3. Which windows are secondary sensitivity analyses?
4. At what local time is each prediction made?
5. What hours constitute the morning-adjustment period?
6. Are observed event-window weather values treated as a perfect-forecast
   assumption, or are weather features excluded from the leakage-strict track?
7. Are holidays excluded, and how are they identified?
8. What missing-data and building-eligibility thresholds are used?
9. Are models fitted separately per building or globally?
10. How are ordinary non-peak comparison days selected?

Use the exact definitions from the closest papers where possible. Any deliberate
departure must be documented.

Use this metric convention unless the reproduced paper requires another:

```text
NMBE (%) = 100 × sum(actual - prediction) / sum(actual)
```

Positive NMBE therefore means that the baseline prediction is too low. Compute
metrics per building first; use buildings—not individual hours—as the unit for
paired bootstrap comparisons.

### Important protocol constraints

- Use 2016 for development, tuning, and blocked temporal validation.
- Do not calculate 2017 result metrics until the protocol and model choices are
  frozen.
- Selecting 2017 proxy events retrospectively from their outcomes is acceptable
  for a peak-day evaluation, but those outcomes must never become model features.
- BDG2 provides observed weather, not archived forecasts. Event-window observed
  weather cannot silently be called information known at prediction time.
- For a real demand-response event, estimated shed is normally
  `baseline - event-day actual`; it is not `actual - baseline`.
- Choose one target venue and use a compatible template rather than listing
  alternative venues.

## 3. Download BDG2

Download and verify the official Zenodo v1.0 archive:

```bash
curl -L \
  "https://zenodo.org/api/records/3887306/files/buds-lab/building-data-genome-project-2-v1.0.zip/content" \
  -o data/raw/bdg2-v1.0.zip

echo "44393dc4cf61e84dec105e955368c890  data/raw/bdg2-v1.0.zip" \
  | md5sum -c -
```

Extract only the files needed initially:

```bash
mkdir -p data/raw/bdg2

unzip -j data/raw/bdg2-v1.0.zip \
  "*/data/metadata/metadata.csv" \
  "*/data/meters/cleaned/electricity_cleaned.csv" \
  "*/data/weather/weather.csv" \
  -d data/raw/bdg2
```

Dataset facts to record in the project README:

- DOI: <https://doi.org/10.5281/zenodo.3887306>
- Version: v1.0
- License: CC BY 4.0
- Archive MD5: `44393dc4cf61e84dec105e955368c890`
- Full dataset: 3,053 meters, 1,636 buildings, 19 sites, hourly 2016–2017
- This study uses cleaned electricity, metadata, and weather files only

Never commit the downloaded archive or full extracted data.

## 4. Implement the first verified slice

Do not begin with LightGBM, an MLP, SHAP, or a full TOWT implementation. First
produce a correct day-matching result for one deterministic building using 2016.

### Step 4.1 — Data audit

Create:

- `scripts/audit_data.py`
- `src/peak_aware_dr_baselines/data.py`
- `tests/test_data.py`

The audit must report:

- Shapes and timestamp ranges
- Duplicate timestamps
- Missing-value rates
- Number of electricity buildings and sites
- Metadata and weather join coverage
- Time-zone/DST assumptions
- Buildings with sufficient 2016 coverage
- Every exclusion and its reason

Select the smoke-test building deterministically, such as the first eligible
building after sorting its identifier. Do not select one because it produces a
favorable result.

### Step 4.2 — Metrics

Create:

- `src/peak_aware_dr_baselines/metrics.py`
- `tests/test_metrics.py`

Implement peak-window NMBE, CV(RMSE), and MAE. Tests must use small hand-calculated
examples and verify that underprediction produces positive NMBE.

### Step 4.3 — Proxy events

Create:

- `src/peak_aware_dr_baselines/events.py`
- `tests/test_events.py`

Implement the frozen published proxy-event rule. Event selection may use actual
load to label retrospective evaluation days, but event-window load must never be
included in model inputs.

### Step 4.4 — Day matching

Create:

- `src/peak_aware_dr_baselines/baselines/day_matching.py`
- `tests/test_day_matching.py`

Implement the ten-prior-weekday baseline from the literature. Tests must prove:

- Every candidate day precedes the event day
- Event-day values are not candidate inputs
- Weekend/holiday rules follow the protocol
- Missing candidates are handled deterministically

### Step 4.5 — Morning adjustment

Create:

- `src/peak_aware_dr_baselines/baselines/morning_adjustment.py`
- `tests/test_morning_adjustment.py`

Follow the published adjustment window, formula, and clipping rules. Add a
look-ahead test that perturbs event-window load and confirms that the prediction
does not change.

### Step 4.6 — Evaluation and MLflow

Create:

- `configs/smoke.yaml`
- `scripts/run_baseline.py`
- `src/peak_aware_dr_baselines/evaluation.py`

The first run should contain:

- One deterministic building
- One event window
- 2016 blocked validation only
- Day matching with morning adjustment off and on
- Actual-versus-predicted plot
- NMBE, CV(RMSE), and MAE
- A saved per-building/per-event result artifact
- MLflow run IDs

Use the MLflow experiment name `peak-aware-dr-baselines`. Record:

- Git commit
- Dataset DOI, version, and checksum
- Model and adjustment
- Event-selection version
- Prediction cutoff and event window
- Weather-availability assumption
- Train and validation dates
- Building count and exclusions
- Random seed and hyperparameters
- Aggregate metrics and detailed result artifacts

Start the UI with:

```bash
uv run mlflow ui --backend-store-uri sqlite:///mlflow.db
```

## 5. Required quality checks

Run these before committing:

```bash
uv run ruff check .
uv run pytest
```

The first milestone is complete only when:

- A clean `uv sync` succeeds
- `uv.lock` is committed
- Tests confirm that no future load enters a prediction
- The smoke experiment is reproducible from one command
- The result has an MLflow run ID
- The plot and metrics are generated from saved run artifacts
- No 2017 test metric has been inspected

## 6. Repository README requirements

The new repository's `README.md` must contain:

1. Research question and one-sentence contribution
2. Closest prior work and the empirical gap
3. Dataset citation, license, checksum, and download instructions
4. Experimental protocol summary
5. Exact environment and execution commands
6. Test and lint commands
7. MLflow UI command
8. How paper table rows map to MLflow run IDs
9. Reproducibility limitations
10. AI-use statement

The minimum quick start should eventually be:

```bash
uv sync
uv run python scripts/audit_data.py
uv run python scripts/run_baseline.py --config configs/smoke.yaml
uv run pytest
uv run mlflow ui --backend-store-uri sqlite:///mlflow.db
```

## 7. Immediate schedule

- **28 November:** repository, environment, protocol, and data download
- **29 November:** data audit and deterministic eligibility rules
- **30 November:** metrics and day-matching baseline
- **1 December:** morning adjustment and leakage tests
- **2 December:** blocked-2016 MLflow results, figure, and report draft
- **3 December:** reproduce in a clean environment and submit the progress report

The progress report should include the draft introduction, related work, method,
leakage-free preliminary baseline results, MLflow run IDs, and repository link.
Use 2016 validation results and preserve 2017 for final evaluation.

## 8. First commit

After initialization and before model implementation:

```bash
git add .
git commit -m "chore: initialize reproducible research project"
```

