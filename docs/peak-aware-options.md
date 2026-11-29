# Peak-aware modeling options

This document records viable modeling choices before the project freezes one
protocol. It is an option set, not permission to choose settings after seeing
2017. Every option must use only information available at the prediction
cutoff. Development, tuning, and blocked evaluation remain inside 2016.

The course project's primary proxy-day and 13:00–16:00 endpoint is frozen
separately as `peak-window-v1.0` in `docs/peak-window-protocol.md`.

## Feature options

### A. Calendar and lagged load

- Hour and day-of-week cycles.
- Day-of-year cycle.
- Same-hour load 24, 48, and 168 hours earlier.
- Rolling summaries shifted by at least 24 hours.

Advantages: available without a forecast, inexpensive, and easy to audit.
Limitations: cannot anticipate unusual weather-driven peaks not visible in
recent load.

### B. Forecast-available weather

- Temperature, humidity/dew point, and interactions available by the prediction
  cutoff.
- Lagged observed weather can be used in the leakage-strict track.
- Event-window weather requires a versioned forecast source. BDG2 observed
  event-window weather may appear only in a separately labeled perfect-forecast
  sensitivity analysis.

### C. Building and site metadata

- Primary use, floor area, site, and other metadata available before prediction.
- Most useful for a pooled/global model.
- Sparse metadata fields require explicit missing-value handling.

### D. Peak-risk indicators

- Legal indicators must be computable before the event, such as a forecast hot
  day, calendar flag, or model-predicted peak risk.
- An indicator derived from actual event-window load is leakage and cannot be a
  feature. Actual peak labels may be used retrospectively for training weights
  or evaluation strata only.

## Model-family options

1. **Ridge regression:** transparent, fast per building, and a useful linear
   check on the feature and validation pipeline.
2. **Histogram gradient boosting or LightGBM:** captures nonlinear
   temperature/load interactions and supports weighted or quantile objectives.
3. **Quantile boosting:** directly raises the conditional prediction quantile;
   the quantile level must be chosen only within 2016.
4. **Small multilayer perceptron:** tests whether architecture matters after
   giving all models the same legal features.
5. **TOWT and mean/weighted GBM reproductions:** literature comparators rather
   than new peak-aware contributions.

## Ways to encode peak awareness

### Peak-hour loss weighting

Increase training weight for high-load hours identified only within the
training fold. This is simple and directly related to the proposal's weighted
GBM comparator.

### Peak-day sampling or weighting

Oversample or weight training days whose peak exceeds a training-fold
threshold. This retains the day's full shape but needs a fixed threshold and
tie rule.

### Quantile loss

Fit an upper conditional quantile rather than the conditional mean. This can
reduce underprediction but may increase ordinary-day overprediction.

### Prediction-time peak-risk interaction

Interact legal pre-event peak-risk signals with calendar, lag, or weather
features. A realized event-day peak label is not legal as an input.

## Validation options

- Expanding blocked folds across 2016 for broad seasonal coverage.
- One train/validation/development-test split within 2016 for a cheap first
  candidate.
- Per-building models versus one pooled model.
- Selection objective: peak-day MAE or pinball loss, constrained so ordinary-day
  MAE does not materially worsen.

The final design should use multiple blocked folds. A single split is acceptable
only as an exploratory first pass.

## First implemented candidate

The first candidate is **per-building peak-weighted Ridge regression**:

- Features: calendar cycles; 24-, 48-, and 168-hour load lags; 24-hour and
  seven-day summaries shifted by 24 hours.
- Weather and metadata: excluded from this first candidate.
- Peak awareness: training hours above that building's training-fold 90th
  percentile receive a tunable sample weight.
- Grid: Ridge regularization and peak weights, all selected inside 2016.
- Validation: train January–June 2016; tune on July–August; refit through
  August; evaluate on September–December 2016.
- Constraint: choose the lowest peak-day validation MAE among configurations
  whose ordinary-day MAE is no more than 5% worse than the best unweighted
  Ridge candidate.
- Diagnostic peak labels: the highest 10% of complete weekday daily maxima
  within each validation or evaluation block, with deterministic date
  tie-breaking. These labels are outcomes used for evaluation or training
  weights, never model features.
- Comparator: the existing unadjusted ten-prior-complete-weekday mean on the
  exact same target days and hours.

Ridge is first because it cheaply tests the leakage contract, tuning logic, and
benchmark comparison across many buildings. It is not expected to be the final
model; nonlinear and quantile candidates remain planned.

## Second implemented candidate

The second candidate is fixed **per-building peak-weighted histogram gradient
boosting**:

- It uses the same leakage-safe calendar and shifted-load features as Ridge.
- Training hours at or above each building's pre-September 90th percentile
  receive weight 3.
- The predeclared configuration uses squared loss, learning rate 0.05, 60
  iterations, 15 leaves, 40 minimum samples per leaf, and L2 regularization 1.
- It refits through August 2016 and evaluates September–December under
  `peak-window-v1.0`.
- The existing Ridge alpha and weight selected in its earlier 2016 validation
  run are refitted and rescored on the same frozen windows.

This fixed configuration reduced median peak-window NMBE relative to day
matching but had higher NMBE than Ridge and higher median peak MAE than both
comparators. It is retained as a nonlinear pipeline check, not promoted as the
course project's selected model. Blocked tuning of mean, weighted, and quantile
boosting remains planned.
