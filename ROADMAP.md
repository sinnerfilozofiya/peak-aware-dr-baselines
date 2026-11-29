# Project roadmap

The research question is whether peak-aware models reduce baseline
underprediction on high-load demand-response days without using information
unavailable when the prediction is made. The comparison must preserve ordinary
day accuracy and keep 2017 performance outcomes unevaluated until every
modeling choice is frozen.

This roadmap separates implementation work from research decisions. Items
marked **choose** list viable options; they are not silently resolved by code.

## Current state

- [x] Create and lock the Python 3.11 environment.
- [x] Download and checksum BDG2 v1.0.
- [x] Extract cleaned electricity, metadata, and weather.
- [x] Audit the 2016 data and create a human-readable data guide.
- [x] Implement and test NMBE, CV(RMSE), and MAE.
- [x] Implement the unadjusted ten-prior-weekday baseline.
- [x] Run the ten-prior-weekday baseline across all 2016 electricity buildings.
- [x] Fit and compare the first 2016-only peak-aware candidate: weighted Ridge.
- [x] Freeze the course project's primary peak-day and 13:00–16:00 peak-window
  endpoint as `peak-window-v1.0`.
- [x] Run one fixed peak-weighted histogram gradient-boosting candidate under
  the frozen endpoint; retain it as a pipeline check, not the selected model.
- [ ] Freeze the evaluation protocol.
- [ ] Fit and compare nonlinear and quantile peak-aware models.
- [ ] Run the first and only frozen 2017 performance evaluation.

**2017 holdout status:** No 2017 model, baseline-error, or comparative
performance metric has been computed. The initial descriptive data audit did
read 2017 timestamps and aggregate data-quality counts; this access is recorded
in its immutable run record.

## Stage 1 — Data contract and eligibility

- [ ] Audit timestamps, duplicate hours, site timezones, and daylight-saving
  transitions without deriving 2017 performance results.
- [x] Produce exploratory machine-readable exclusion tables with reason codes
  for the fleet baseline and Ridge runs.
- [ ] Freeze final eligibility thresholds and produce the canonical exclusion
  table.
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
- [x] Run the unadjusted baseline fleet-wide in 2016, with exact candidate-date
  manifests and building/season/type diagnostics.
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

- [x] Freeze and cite one course-project proxy-peak selection rule and primary
  window in `docs/peak-window-protocol.md`.
- [ ] Write event manifests before calculating comparative errors.
- [ ] Record the prediction cutoff and latest allowable timestamp for every
  feature.
- [ ] Add a look-ahead test that changes event-window load and proves predictions
  do not change.
- [ ] Define ordinary non-peak comparison weekdays before seeing model results.

**Choose and pre-register**

1. **Fixed:** primary window is 13:00–16:00 in the BDG2 source local clock.
2. **Fixed:** prediction cutoff is 00:00 at the start of the target day.
3. **Fixed:** proxy peaks are the top `ceil(10%)` eligible weekday daily
   maxima within each block, with earlier-date tie-breaking.
4. Sensitivity windows: the remaining proposal windows or none.

## Stage 4 — Peak-aware models

- [x] Build a tested prediction-time-safe calendar and lag-load feature table.
- [x] Fit per-building weighted Ridge as a transparent first candidate.
- [x] Complete one train/validation/evaluation split entirely within 2016.
- [x] Fit one fixed peak-weighted histogram gradient-boosting candidate as the
  first nonlinear course-project run.
- [ ] Tune mean histogram gradient boosting as the learned reference across
  multiple blocked folds.
- [ ] Fit quantile boosting with pinball loss.
- [ ] Fit a peak-weighted mean model comparable to GBMTe50.
- [ ] Add a small MLP only if it answers the loss-versus-architecture question.
- [ ] Replace the exploratory single split with multiple blocked 2016 folds.

See `docs/peak-aware-options.md` for the feature, model-family, peak-awareness,
and validation choices that remain available.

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

## Stage 6 — Held-out 2017 final evaluation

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

1. Freeze scale/coverage eligibility and audit load-regime shifts exposed by
   the Ridge run.
2. Resolve proxy-event, prediction-cutoff, holiday, and morning-adjustment
   choices from the closest cited papers.
3. Fit mean, weighted, and quantile gradient boosting with multiple blocked
   2016 folds and the same leakage-safe features.
4. Add the morning-adjusted day-matching variant after reproducing its exact
   formula and clipping bounds.
