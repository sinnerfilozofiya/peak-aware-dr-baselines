---
run_id: 20261128T203830Z-ten-day-fleet
status: complete
started_utc: 2026-11-28T20:38:30Z
completed_utc: 2026-11-28T20:39:38Z
owner: Sina Bagherzadeh Khiavi
paper_role: exploratory
protocol_version: draft-2026-11-28
protocol_status: draft
code_commit: 6125ad422a8768a248d31dcd27c54773af53a262
working_tree: dirty
config_snapshot: scripts/run_ten_day_baseline.py
dataset_name: Building Data Genome Project 2
dataset_version: v1.0
dataset_checksum: "md5:44393dc4cf61e84dec105e955368c890"
data_split: 2016-development
mlflow_experiment: peak-aware-dr-baselines
mlflow_tracking_uri: sqlite:///mlflow.db
mlflow_run_id: 72436cdefcaf4ce9a1c32f30af8fcc5f
random_seed: 20261128
---

# Run: Fleet-wide ten-prior-weekday diagnostic

## Before the run

### Question and hypothesis

- Question: Across all evaluable BDG2 electricity buildings in 2016, where does
  the unadjusted ten-prior-weekday mean systematically underpredict full-day
  load, and how does that error vary by building type and season?
- Expected result: Fleet errors will be heterogeneous, with larger positive
  NMBE for some building-season combinations.
- Why this run is needed: Establish the all-building conventional floor and
  identify diagnostic strata where later peak-aware methods may have room to
  improve.
- Decision this run will inform: Which strata require closer analysis, not
  which buildings are eligible or excluded from the final comparison.

### Protocol and leakage checkpoint

- Open protocol decisions relevant to this run: eligibility thresholds,
  holidays, DST, proxy-peak rule, primary event window, prediction cutoff, and
  morning adjustment.
- Prediction cutoff: Start of each complete target day.
- Event window: None; complete 24-hour weekdays only.
- Latest load timestamp allowed: 23:00 on the latest of ten strictly prior
  complete weekdays.
- Latest weather timestamp allowed: Not applicable; weather is not used.
- Weather assumption: No weather features.
- Candidate days precede event day: yes.
- Event-window load excluded from features: yes; target-day values are used
  only after prediction for error calculation.
- 2017 data accessed: **no**; the runner reads exactly the first 8,784 hourly
  rows, from 2016-01-01 00:00 through 2016-12-31 23:00.

### Inputs and data choices

- Data source, DOI, version, and checksum: BDG2 v1.0,
  DOI 10.5281/zenodo.3887306, MD5
  `44393dc4cf61e84dec105e955368c890`.
- Date range and split: 2016 development data only.
- Meter/building population: All 1,578 electricity columns are attempted;
  building type and site come from `metadata.csv`.
- Eligibility thresholds: Exploratory operational minimum only: a building
  needs at least eleven complete 24-hour weekdays and a non-zero total actual
  denominator. This is not the frozen paper eligibility rule.
- Exclusions and reasons: Insufficient complete weekdays or zero actual
  denominator are recorded in a machine-readable table.
- Timezone/DST policy: Source timestamps are treated as supplied local clock.
  DST remains an open protocol issue.
- Features available at prediction time: Same clock hours from the ten most
  recent complete prior weekdays.
- Model/baseline and hyperparameters: Unadjusted arithmetic mean; ten candidate
  weekdays; holidays retained.

### Planned execution

- Configuration snapshot: constants and CLI arguments in
  `scripts/run_ten_day_baseline.py`.
- Planned command: `uv run python scripts/run_ten_day_baseline.py --run-id
  20261128T203830Z-ten-day-fleet --all-buildings`
- MLflow parameters/tags to log: dataset/checksum, split, source building count,
  candidate rule/count, holiday rule, adjustment, event selection, weather use,
  season definition, protocol status, and fleet scope.
- MLflow metrics to log: Evaluated/excluded building counts; building-level
  mean/median NMBE; median CV(RMSE) and MAE; seasonal mean/median NMBE.
- MLflow artifacts to log: Per-building, building-season, building-type,
  type-season, worst-case, exclusion, exact candidate-date, summary, and
  diagnostic-figure artifacts plus code and this run record.
- Expected outputs: Reproducible 2016 fleet metrics and rankings with every
  candidate date recorded.

## After the run

### Execution and validation

- MLflow run ID: `72436cdefcaf4ce9a1c32f30af8fcc5f`
- MLflow run status: FINISHED
- Actual command: `UV_LINK_MODE=copy
  UV_PYTHON_INSTALL_DIR=/tmp/peak-aware-uv-python
  UV_CACHE_DIR=/tmp/peak-aware-uv-cache /tmp/peak-aware-uv/bin/uv run python
  scripts/run_ten_day_baseline.py --run-id
  20261128T203830Z-ten-day-fleet --all-buildings`
- Tests/checks and outcomes: Eight focused day-matching tests passed before
  execution. After execution, Ruff passed and the full suite passed: 25 tests.
  The MLflow run contains the expected metrics, source snapshots, and all
  generated artifacts.
- Warnings, failures, or deviations: The full suite emitted one third-party
  SQLAlchemy deprecation warning from MLflow. The working tree was dirty, so
  this is exploratory evidence. Holidays were retained. Raw percentage rankings
  include some near-zero-load buildings whose NMBE is numerically unstable.

### Results

- Per-building metrics artifact:
  `reports/tables/ten_day_fleet_buildings_20261128T203830Z-ten-day-fleet.csv`
- Aggregate NMBE: Building-level mean -0.2590%; median -0.2892%.
- Aggregate CV(RMSE): Building-level median 17.4087%.
- Aggregate MAE: Building-level median 6.8173 kWh.
- Uncertainty/comparison result: Not applicable; this is descriptive and does
  not compare models.

### Artifact manifest

| Artifact | Purpose | Path or URI | Checksum |
| --- | --- | --- | --- |
| Diagnostic figure | Seasonal bias and worst building-seasons | `reports/figures/ten_day_fleet_diagnostics_20261128T203830Z-ten-day-fleet.png` | `sha256:f2cecfabb263e3cdc6dc15e35dd532e96b3b856b51f7efe3673aa368e61e090b` |
| Per-building metrics | Fleet-level results | `reports/tables/ten_day_fleet_buildings_20261128T203830Z-ten-day-fleet.csv` | `sha256:85f5a47b6bd6fd9a18ad0fd7d8419ece9e0df9bd608a15022ab5603fec9553c1` |
| Building-season metrics | Seasonal results by building | `reports/tables/ten_day_fleet_seasons_20261128T203830Z-ten-day-fleet.csv` | `sha256:7694cdcf8e2aae224744e98ebee2143e00996bc8c8469693c4a665d638e4d6a3` |
| Building-type metrics | Overall type summaries | `reports/tables/ten_day_fleet_types_20261128T203830Z-ten-day-fleet.csv` | `sha256:c21434edbce97c9ebb4edd6fff3b9a6ea7294e2204208e76a62734c7fc049f9c` |
| Type-season metrics | Type summaries by season | `reports/tables/ten_day_fleet_type_seasons_20261128T203830Z-ten-day-fleet.csv` | `sha256:e8da2ca52f10522cb7d1ab0890baecda6c3065815faf2521265a473b5ec69cf5` |
| Worst type-season cases | Maximum NMBE within each stratum | `reports/tables/ten_day_fleet_worst_by_type_season_20261128T203830Z-ten-day-fleet.csv` | `sha256:bbacc9a8489cb2a102475dbb7d7efa535295282e8bff913732c1f56259c2d13f` |
| Exclusions | Machine-readable reasons for 48 buildings | `reports/tables/ten_day_fleet_exclusions_20261128T203830Z-ten-day-fleet.csv` | `sha256:6e1c5105582cb4c03ea4c99ac5d69c55d405571002a52edcb59baece19693fb7` |
| Candidate manifest | Exact prior dates for every target | `reports/tables/ten_day_fleet_candidates_20261128T203830Z-ten-day-fleet.csv.gz` | `sha256:8475d6c38d68269c82bfbb23709d8d63162fe50c0c48c10d3880eab3f8290fa6` |
| Run summary | Counts, aggregates, and rankings | `reports/tables/ten_day_fleet_summary_20261128T203830Z-ten-day-fleet.json` | `sha256:21f3902397a3aeb8a622838e1e21fc342177d65f5fc2cb723871befcfb539306` |

### Interpretation

- Main finding: Of 1,578 electricity buildings, 1,530 were evaluated and 48
  were excluded: 35 lacked sufficient complete weekdays and 13 had a zero
  actual denominator. Fleet mean and median NMBE were close to zero, but summer
  shifted toward underprediction: median +0.9795% versus -0.7959% in winter.
  Retail in spring had the largest type-season median NMBE (+6.4672%), followed
  by food sales/service in summer (+5.1861%), warehouse/storage in summer
  (+3.2792%), and lodging/residential in summer (+2.3005%).
- Does the evidence support the hypothesis? It supports the diagnostic
  hypothesis that error is heterogeneous by season and building. It does not
  test whether a peak-aware model improves those errors.
- Limitations: Full-day rather than peak-window errors; open holiday, DST, and
  eligibility rules; no morning adjustment; and percentage instability for
  very small actual loads. Rankings are diagnostic and cannot define final
  eligibility.
- Unexpected observations: Raw seasonal maxima were dominated by tiny loads,
  such as `Lamb_assembly_Zita` in autumn (+89.5238% NMBE with mean actual
  0.0072 kWh). A cluster of Panther buildings had roughly 68-87% spring
  underprediction, suggesting a regime shift or data-quality issue that must be
  checked before calling it peak-aware opportunity.

### Decision

- Outcome: revise
- Decision and rationale: Keep the baseline implementation and fleet artifacts,
  but add frozen scale/coverage eligibility and inspect the Panther spring
  regime before comparative modeling. Higher-scale candidates include
  `Moose_education_Leland` overall (+9.1061% NMBE across 249 target days,
  639.1 kWh mean load) and `Moose_education_Florence` in summer (+71.6733%
  across 66 days, 42.5 kWh mean load).
- Next run or action: Resolve eligibility and event-window rules, audit the
  identified regime shifts, then run citation-matched 2016 peak-window and
  morning-adjusted comparisons across the frozen eligible fleet.
- Paper sections affected: Exploratory methods and data diagnostics only.
- Open questions remaining: All protocol choices listed above.

## Amendments

Append corrections here; never replace the original record.

| Date (UTC) | Change | Reason | Author |
| --- | --- | --- | --- |
