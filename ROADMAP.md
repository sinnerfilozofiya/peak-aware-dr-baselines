# Project roadmap

The research question is whether peak-aware models reduce baseline
underprediction on high-load demand-response days without using information
unavailable when the prediction is made. The comparison must preserve ordinary
day accuracy and keep 2017 untouched until every modeling choice is frozen.

This roadmap separates implementation work from research decisions. Items
marked **choose** list viable options; they are not silently resolved by code.

## Current state

- [x] Create and lock the Python 3.11 environment.
- [x] Download and checksum BDG2 v1.0.
- [x] Extract cleaned electricity, metadata, and weather.
- [x] Audit the 2016 data and create a human-readable data guide.
- [x] Implement and test NMBE, CV(RMSE), and MAE.
- [x] Implement the unadjusted ten-prior-weekday baseline.
- [ ] Freeze the evaluation protocol.
- [ ] Fit or compare peak-aware models.
- [ ] Touch 2017 result data.

## Stage 1 — Data contract and eligibility

- [ ] Audit timestamps, duplicate hours, site timezones, and daylight-saving
  transitions without deriving 2017 performance results.
- [ ] Produce a machine-readable building exclusion table with reason codes.
- [ ] Create a small deterministic 2016 fixture for tests.
- [ ] Confirm that every electricity column maps to exactly one metadata row and
  one site timezone.
- [ ] Record weather availability and missingness by site.

**Choose before modeling**

1. Minimum 2016 load coverage: 90%, 95%, or a paper-matched threshold.
2. Maximum consecutive missing gap and whether short gaps may be imputed.
3. DST policy: preserve source local clock, localize with explicit ambiguous-time
   handling, or evaluate only windows unaffected by transitions.
4. Scope: one model per building or a pooled model with building/site features.

## Stage 2 — Conventional baseline floor

- [x] Implement the mean of the ten prior complete weekdays with no future load.
- [x] Test strict temporal ordering, weekday filtering, missing candidates,
  duplicate timestamps, and event-day perturbation.
- [x] Run one deterministic, outcome-independent 2016 smoke case.
- [ ] Add the published morning adjustment only after its exact formula, hours,
  and clipping limits are cited.
- [ ] Reproduce weather matching and TOWT after the day-matching floor is stable.

**Choose before comparative evaluation**

1. Candidate pool: ten immediately prior eligible weekdays, high-X-of-Y, or the
   exact Granderson et al. rule.
2. Holiday handling: retain holidays, exclude from a versioned calendar, or
   reproduce the cited paper's rule.
3. Missing candidate policy: require complete days or use an explicitly defined
   per-hour minimum.
4. Morning adjustment: none, additive, multiplicative, or paper-exact bounded
   adjustment.

## Stage 3 — Proxy events and leakage contract

- [ ] Reproduce and cite the published proxy-peak selection rule.
- [ ] Write event manifests before calculating comparative errors.
- [ ] Record the prediction cutoff and latest allowable timestamp for every
  feature.
- [ ] Add a look-ahead test that changes event-window load and proves predictions
  do not change.
- [ ] Define ordinary non-peak comparison weekdays before seeing model results.

**Choose and pre-register**

1. Primary window: 10:00–18:00, 12:00–18:00, or 13:00–16:00 local time.
2. Sensitivity windows: the remaining proposal windows or none.
3. Prediction cutoff: immediately before the window or an earlier operational
   cutoff.
4. Peak-day rule: exact paper threshold/ranking and tie handling.

## Stage 4 — Peak-aware models

- [ ] Build one shared, prediction-time-safe feature table.
- [ ] Fit mean histogram gradient boosting as the learned reference.
- [ ] Fit quantile boosting with pinball loss.
- [ ] Fit a peak-weighted mean model comparable to GBMTe50.
- [ ] Add Ridge and a small MLP only if they answer the loss-versus-architecture
  question.
- [ ] Tune with blocked 2016 folds only.

**Choose using 2016 validation**

1. Quantile level from a predeclared grid.
2. Peak weighting function and threshold.
3. Calendar-only versus lag-load features.
4. Leakage-strict weather exclusion versus a separately labeled forecast or
   perfect-weather sensitivity track.

## Stage 5 — 2016 comparison and protocol freeze

- [ ] Report per-building peak-window NMBE, CV(RMSE), and MAE.
- [ ] Report the same metrics on ordinary non-peak weekdays.
- [ ] Compare models with paired building-level bootstrap intervals.
- [ ] Check results by building use type and weather sensitivity.
- [ ] Resolve every open protocol item with a citation and date.
- [ ] Freeze code, configuration, event manifests, exclusions, and model
  hyperparameters before accessing 2017 outcomes.

Promotion rule: a peak-aware model advances only if it reduces positive
peak-window NMBE without an unacceptable ordinary-day error increase under a
pre-registered constraint.

## Stage 6 — Untouched 2017 final evaluation

- [ ] Create one explicitly labeled final-evaluation run.
- [ ] Apply the frozen 2016-selected pipeline without retuning.
- [ ] Calculate 2017 metrics once.
- [ ] Record all failures and exclusions; do not replace the run.
- [ ] Treat a null result as a valid result.

## Stage 7 — Literature and paper

- [ ] Verify and summarize Granderson et al. (2021, 2023).
- [ ] Verify the TOWT and morning-adjustment specifications.
- [ ] Position the work against annual M&V, SVR, and recent masked-window deep
  baseline methods without claiming they use the same information setup.
- [ ] Maintain a citation-to-method table with exact equations and settings.
- [ ] Build manuscript tables from MLflow-linked artifacts, not copied values.
- [ ] State that BDG2 proxy peaks are not dispatched DR events.

## Sign conventions

- Baseline underprediction uses
  `NMBE = 100 × sum(actual - baseline) / sum(actual)`; positive is too low.
- Estimated demand-response shed is `baseline - actual`.
- The proposal's hypothetical `actual - guess` payment wording has the opposite
  sign and is not used for settlement calculations in this project.

## Immediate next actions

1. Resolve eligibility, proxy-event, prediction-cutoff, and morning-adjustment
   choices from the closest cited papers.
2. Only then run peak-window baseline comparisons inside 2016.
3. Add the morning-adjusted day-matching variant after reproducing its exact
   formula and clipping bounds.
