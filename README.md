<div align="center">

# Peak-Aware Demand-Response Baselines

**Leakage-audited demand-response baseline research on public building data**

![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Tests passing](https://img.shields.io/badge/tests-passing-2E7D32)
![MLflow required](https://img.shields.io/badge/MLflow-required-0194E2?logo=mlflow&logoColor=white)
![Protocol draft](https://img.shields.io/badge/protocol-draft-D97706)
![Data split](https://img.shields.io/badge/data-2016%20development%20%7C%202017%20holdout-4C566A)

</div>

<p align="center">
  <a href="#roadmap">Roadmap</a> ·
  <a href="#dataset">Dataset</a> ·
  <a href="#protocol-summary">Protocol</a> ·
  <a href="#environment-and-checks">Environment</a> ·
  <a href="#results-and-provenance">Provenance</a>
</p>

## Research focus

**Research question:** Do peak-aware models reduce baseline underprediction on
high-load demand-response days without using information unavailable at the
prediction cutoff?

The intended contribution is a leakage-audited comparison of conventional
day-matching and peak-aware baselines, with building-level uncertainty and an
untouched 2017 evaluation period. The closest prior-work family is operational
high-X-of-Y day matching with same-day adjustment. Its peak-day bias is widely
recognized, but a reproducible comparison against peak-aware models under one
strict information-availability contract remains the empirical gap addressed
here.

> [!IMPORTANT]
> **Project status: early implementation.** The protocol is explicitly **not
> frozen**; no confirmatory result should be produced yet.

## Roadmap

### Completed

- [x] Repository, environment, verified BDG2 acquisition, 2016 data
  overview, and interactive data guide.
- [x] Tested NMBE, CV(RMSE), and MAE metrics plus the leakage-safe
  ten-prior-weekday baseline core.
- [x] First deterministic 2016 mechanics run, recorded in both MLflow and
  an immutable Markdown run record.

### In progress

- [ ] Resolve eligibility, event-window, prediction-cutoff,
  holiday, DST, and morning-adjustment choices; then compare conventional and
  peak-aware methods inside 2016.

### Planned

- [ ] Freeze the protocol, run the untouched 2017 final evaluation
  once, and assemble the literature-backed paper.

> See the [full roadmap](ROADMAP.md) for detailed tasks, decision options, and
> completion criteria.

## Repository layout

```text
configs/                         Versioned experiment configurations
data/sample/                     Small deterministic fixtures only
docs/protocol.md                 Protocol decisions and freeze gate
experiments/                     Immutable run records and paper index
notebooks/                       Exploration, never the canonical pipeline
paper/                           Manuscript sources
reports/{figures,tables}/        Generated publication outputs
scripts/                         Reproducible command-line entry points
src/peak_aware_dr_baselines/
  baselines/                     Operational baseline estimators
  models/                        Learned comparison models
tests/                           Leakage and numerical correctness tests
```

Raw, interim, and processed datasets and local MLflow state are ignored by Git.

## Dataset

### Building Data Genome Project 2

The planned source is Building Data Genome Project 2 (BDG2):

- DOI: <https://doi.org/10.5281/zenodo.3887306>
- Version: v1.0
- License: CC BY 4.0
- Archive MD5: `44393dc4cf61e84dec105e955368c890`
- Full release: 3,053 meters, 1,636 buildings, 19 sites, hourly 2016–2017
- Intended inputs: cleaned electricity, metadata, and weather only

Download and verify the official archive without committing it:

```bash
mkdir -p data/raw
curl -L \
  "https://zenodo.org/api/records/3887306/files/buds-lab/building-data-genome-project-2-v1.0.zip/content" \
  -o data/raw/bdg2-v1.0.zip
echo "44393dc4cf61e84dec105e955368c890  data/raw/bdg2-v1.0.zip" \
  | md5sum -c -
```

## Protocol summary

Development, tuning, and blocked validation are restricted to 2016. The 2017
period remains untouched until the protocol and model choices are frozen.
Metrics are calculated per building, and buildings are the paired-bootstrap
unit. Positive normalized mean bias error (NMBE) means underprediction:

```text
NMBE (%) = 100 × sum(actual - prediction) / sum(actual)
```

> [!CAUTION]
> Observed event-window weather is excluded from the leakage-strict primary
> track. Any perfect-forecast sensitivity track must be labeled explicitly.

See [the protocol](docs/protocol.md) for the open decisions that currently
block model evaluation.

## Environment and checks

### Install and verify

Install [uv](https://docs.astral.sh/uv/), then run:

```bash
uv sync
uv run ruff check .
uv run pytest
```

### Planned canonical entry points

The eventual reproducible experiment entry points will be:

```bash
uv run python scripts/audit_data.py
uv run python scripts/run_baseline.py --config configs/smoke.yaml
uv run mlflow ui --backend-store-uri sqlite:///mlflow.db
```

The two scripts and smoke configuration are intentionally deferred until the
protocol's event, timing, adjustment, and eligibility decisions are frozen.

## Results and provenance

> [!NOTE]
> MLflow is the machine-readable source of truth. Immutable Markdown records
> provide the human-readable decision trail.

Follow the [experiment-tracking guide](docs/experiment-tracking.md) for every
data audit, model run, or result-producing notebook. Create an immutable record
from `experiments/RUN_TEMPLATE.md` before execution, then summarize its evidence
in `experiments/INDEX.md`.

Every experiment and reported paper row must include both its immutable
Markdown run ID and mandatory MLflow run ID. MLflow is the metrics and artifact
source of truth. The canonical machine-readable mapping will live in
`reports/tables/run_manifest.csv`; generated paper tables must join against that
manifest rather than copy metrics by hand. Runs record the Git commit, dataset
identity, protocol version, cutoff, event window, assumptions, dates,
exclusions, seed, hyperparameters, validation results, metrics, and artifacts.

## Reproducibility limitations

BDG2 contains observed weather rather than archived weather forecasts, so it
cannot establish forecast-time weather performance without an additional data
source. Retrospective proxy events support baseline-error evaluation but do not
reproduce participant behavior during dispatched events. Building-level results
may not generalize beyond the BDG2 sites and eligibility rules.

## AI use

AI assistance may be used for repository scaffolding, implementation, tests, and
editing. Research decisions, source verification, protocol freezing, data
interpretation, and reported claims remain the authors' responsibility. All
generated code and prose must pass the same review and reproducibility checks as
human-authored work.