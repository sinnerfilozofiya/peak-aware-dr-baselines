# Peak-Aware Demand-Response Baselines

## AIE683 Master's Machine Learning Course Project — Progress Report

**Course:** AIE683<br>
**Student:** Sina Bagherzadeh Khiavi<br>
**Student number:** N26120261<br>
**Status date:** 1 December 2026<br>
**Project status:** Exploratory development in 2016; final 2017 performance
evaluation remains blocked.

## Summary

This course project asks whether a machine learning baseline can estimate a
building's normal electricity demand more accurately during peak periods than
conventional day matching. The main concern is underprediction: if a baseline
is too low during a high-load afternoon, it understates the counterfactual
electricity use against which a demand-response reduction would be measured.

The project now has a verified public dataset, a leakage-safe conventional
baseline, a tested linear candidate, a tested nonlinear candidate, a frozen
peak-window endpoint, and an MLflow-linked reproducibility trail. All model
development and error evaluation completed so far uses 2016 only. The 2017
period has not been used to train, tune, select, or evaluate a model. An early
descriptive audit read 2017 timestamps and aggregate quality counts, but no
2017 baseline error or model-performance result has been calculated.

The main findings so far are mixed. Peak-weighted Ridge reduced signed
peak-day underprediction, but did not improve peak MAE and worsened overall
bias. A fixed peak-weighted histogram gradient-boosting model improved signed
bias relative to day matching under the frozen window, but trailed Ridge and
had the highest peak MAE. Neither model is currently a winner. These are useful
course-project results because they show why peak bias, absolute error, and
ordinary-day performance must be considered together.

Companion evidence:

- [Long-form project presentation](../presentation.html)
- [Nonlinear experiment record](../experiments/runs/20261129T132212Z-peak-hgb/run.md)
- [Nonlinear comparison figure](../reports/figures/peak_weighted_hgb_comparison_20261129T132212Z-peak-hgb.png)
- [Paper-oriented experiment index](../experiments/INDEX.md)

## 1. Background and research question

Demand response asks a building to reduce electricity use during a period of
system stress. The reduction cannot be measured directly because the building
cannot simultaneously participate and reveal what it would have consumed
without participating. A baseline estimates this missing counterfactual.

The course-project question is:

> Can a model trained to care about high-load conditions reduce baseline
> underprediction on peak days without using future information or causing an
> unacceptable increase in ordinary-day error?

The intended contribution is not another annual forecasting leaderboard. It is
a leakage-audited comparison in which all models receive only information
available at prediction time, are assessed per building, and are evaluated on
the hours that matter to the peak-period question.

## 2. Related work

Operational baselines commonly select or average recent comparable days and
optionally apply same-day or weather adjustments. Coughlin et al. analyzed
statistical baseline models for non-residential buildings, while Mathieu et al.
developed methods for quantifying changes in building electricity use for
demand response. Wijaya et al. subsequently showed that signed baseline bias
can matter more than aggregate accuracy for the economic outcomes of a
residential demand-response program. Together, these studies motivate reporting
signed NMBE alongside absolute error rather than declaring success from one
metric.

For commercial buildings, Granderson et al. documented systematic peak-window
underprediction and identified machine learning and quantile regression as
promising extensions. Their later demand-flexibility study compared hourly-mean
and high-load-weighted gradient boosting. Touzani et al. also demonstrated
strong annual measurement-and-verification accuracy from gradient boosting.
These results support learned models, but year-round accuracy alone does not
show that a model corrects peak-window bias without degrading ordinary periods.

Malhotra et al.'s recent review places day matching, statistical regression,
and modern machine learning within the wider load-shed quantification
literature. It emphasizes that information availability and evaluation design
are central to credible results. The gap addressed here is therefore a
building-level, peak-window comparison on public data under one strict
prediction-time contract, retaining both bias and absolute error.

## 3. Dataset and development split

The project uses Building Data Genome Project 2 (BDG2) version 1.0. The full
dataset contains hourly 2016–2017 meter data and metadata for 1,636
non-residential buildings at 19 sites. This project uses:

- 1,578 cleaned electricity series;
- building and site metadata, including primary use;
- site weather for documentation and possible later work, but not as a feature
  in the current leakage-strict models.

The source contains 17,544 hourly timestamps. The initial data audit found
6.190% missing electricity cells in 2016 and 24.642% missing numeric weather
cells. Building scales vary by orders of magnitude, and some meters contain
near-zero periods or apparent regime shifts. These observations make fixed
eligibility and data-quality rules important before final comparison.

The split is temporal:

- **2016:** data understanding, implementation, tuning, and blocked validation;
- **2017:** one final evaluation after the broader protocol and selected model
  are frozen.

The model scripts explicitly read the first 8,784 hourly rows, assert that they
span exactly 2016-01-01 00:00 through 2016-12-31 23:00, and do not read 2017.

## 4. Frozen peak-window protocol

The primary endpoint is frozen as
[`peak-window-v1.0`](../docs/peak-window-protocol.md). This freezes the
peak-day and peak-window definition for future course-project runs even though
other parts of the broader protocol remain open.

For each building and evaluation block:

1. Eligible days are complete Monday-to-Friday source-calendar days.
2. Each day's score is its maximum observed hourly load.
3. The top `ceil(10%)` of eligible weekdays are retrospective proxy peak days.
4. Equal daily maxima are resolved by choosing the earlier date first.
5. The primary window is **13:00 inclusive to 16:00 exclusive in the BDG2
   source local clock**: the hours timestamped 13:00, 14:00, and 15:00.
6. The prediction is treated as being made at **00:00 at the start of the
   target day**.
7. Load-derived features must therefore be shifted by at least 24 hours.
8. NMBE, CV(RMSE), and MAE are computed per building from the concatenated
   three-hour peak windows.

Actual target-day load may identify a retrospective proxy peak day and serve as
the evaluation target. It may never be a model feature.

The NMBE convention is:

`NMBE (%) = 100 × sum(actual - prediction) / sum(actual)`

Positive NMBE means that the baseline is too low. Negative NMBE means
overprediction.

## 5. Methods completed

### 5.1 Ten-prior-weekday day matching

For each target weekday and hour, the conventional baseline averages the same
hour from the ten most recent complete prior weekdays. Weekends are excluded,
incomplete candidate days are skipped deterministically, and every candidate
date is saved. Holidays are currently retained because the course project has
not yet adopted a versioned holiday calendar. Morning adjustment is not yet
implemented.

This method has no learned feature vector, training loss, or sample-weight
formula. It is the transparent conventional comparator.

### 5.2 Peak-weighted Ridge

The first learned candidate fits one Ridge model per building. It uses 11
features:

- sine and cosine representations of hour of day;
- sine and cosine representations of weekday;
- sine and cosine representations of day of year;
- load lags of 24, 48, and 168 hours;
- prior-24-hour and prior-seven-day means, shifted by at least 24 hours.

Within the training fold, hours at or above the building's 90th-percentile load
receive a candidate sample weight. Ridge regularization
`{0.1, 1, 10}` and peak weight `{1, 3, 10}` were selected per building using
July–August 2016 validation after training on January–June. The selected model
was refitted through August and evaluated in September–December.

### 5.3 Peak-weighted histogram gradient boosting

The nonlinear candidate uses the same 11 features, the same 2016 refit and
evaluation periods, and the same top-decile training-hour sample-weight
formula as Ridge. It does **not** use fewer features, future load, weather, or a
different evaluation set.

The fixed predeclared configuration was:

- squared-error loss;
- learning rate 0.05;
- 60 boosting iterations;
- maximum 15 leaves per tree;
- minimum 40 samples per leaf;
- L2 regularization 1;
- weight 3 for training hours at or above the building's 90th percentile;
- no early stopping.

This was intentionally a first nonlinear pipeline check, not a fully tuned
model-family comparison.

## 6. Results completed

### 6.1 Conventional fleet baseline

The fleet run attempted all 1,578 electricity buildings and evaluated 1,530.
Forty-eight were excluded: 35 lacked sufficient complete weekday history and
13 had a zero actual-load denominator.

Across buildings:

- mean NMBE: **-0.259%**;
- median NMBE: **-0.289%**;
- median CV(RMSE): **17.409%**;
- median MAE: **6.817 kWh**;
- summer median NMBE: **+0.980%**.

The near-zero fleet bias hides important building and seasonal variation.
Several raw worst percentages came from very small loads and are not credible
model-selection targets without scale and coverage rules.

### 6.2 Ridge headline

The original Ridge experiment evaluated 1,289 buildings using provisional
top-decile full-day peak labels. Its main headline was:

- day-matching median peak-day NMBE: **+5.896%**;
- Ridge median peak-day NMBE: **+2.518%**;
- median per-building NMBE reduction: **2.430 percentage points**;
- day-matching median peak MAE: **8.003 kWh**;
- Ridge median peak MAE: **8.038 kWh**;
- day-matching overall median NMBE: **-1.400%**;
- Ridge overall median NMBE: **-3.209%**.

In plain language, Ridge reduced the signed peak-day underprediction from about
5.9% to 2.5%, but it did not improve peak MAE and made overall overprediction
worse. Ridge is therefore retained as a useful benchmark and pipeline check,
not promoted as the winning course-project model.

These values come from the earlier provisional full-day peak-label experiment.
They should not be confused with the later 13:00–16:00 frozen-window values.

### 6.3 Nonlinear model under the frozen endpoint

The tracked nonlinear run is
[`20261129T132212Z-peak-hgb`](../experiments/runs/20261129T132212Z-peak-hgb/run.md),
linked to MLflow run `0cd710ec6efe4c9c888e49d70f41da59`.

The common comparison retained 1,286 of the 1,289 Ridge buildings. Three were
excluded: two had zero actual peak-window denominators, and one had fewer than
500 finite pre-September training hours.

Median frozen 13:00–16:00 results were:

| Metric | Day matching | Ridge | Histogram boosting |
| --- | ---: | ---: | ---: |
| Peak-window NMBE | +7.704% | +4.239% | +5.979% |
| Peak-window CV(RMSE) | 12.663% | 11.489% | 12.539% |
| Peak-window MAE | 9.781 kWh | 9.068 kWh | 10.263 kWh |
| Overall NMBE | -1.402% | -3.213% | -3.642% |
| Overall MAE | 7.269 kWh | 8.192 kWh | 8.909 kWh |

Histogram boosting reduced median peak-window NMBE by 1.190 percentage points
relative to day matching, but trailed Ridge by 1.605 points. It had lower raw
peak NMBE than day matching for 754 buildings and lower raw peak NMBE than
Ridge for 455. Its median peak MAE was higher than both comparators.

This fixed nonlinear configuration is not promoted.

## 7. Why boosting trailed Ridge

The deep-dive investigation found no feature-set or leakage explanation:

- both models used the same 11 calendar-and-lag features;
- both used the same finite pre-September 2016 training rows;
- both used the same 90th-percentile threshold and weighted squared-error
  mechanism;
- both were evaluated on the same buildings, days, and three-hour windows;
- neither used observed target-window weather or target-window load as a
  feature.

The difference lies in model behavior and experimental configuration.

Ridge had per-building validation-selected regularization and peak weights.
Histogram boosting used one fixed configuration for every building. Among the
1,286 common buildings, Ridge validation had selected no peak weighting
(weight 1) for 888 buildings, weight 3 for 242, and weight 10 for 156. The
nonlinear model forced weight 3 for all buildings.

The boosting configuration was also conservative: 60 low-learning-rate trees,
15 leaves, minimum leaf size 40, and L2 regularization 1. It had no temporal
validation or early stopping. The run did not save training-versus-validation
loss, so classic overfitting cannot be diagnosed directly. The observed error
pattern is more consistent with prediction compression or underfitting:
boosting overpredicted ordinary periods more than Ridge while still
underpredicting peak windows more.

Read-only analysis of the saved artifacts found:

- boosting had lower peak MAE than Ridge for 478 of 1,286 buildings;
- it had NMBE closer to zero for 451;
- it improved both absolute NMBE and MAE for 355;
- across 9,695 proxy events, it beat Ridge on MAE in 40.5% of cases;
- its median event-level MAE penalty versus Ridge was 0.606 kWh.

The weakness was broad across load scales and major building types. Its
absolute MAE disadvantage grew for the highest-load quartile. Some severe
regime-shift cases also exposed a model-class limitation: histogram trees do
not naturally extrapolate linearly beyond feature ranges represented in their
leaves, whereas Ridge can continue responding to large lag values.

This does not prove that gradient boosting is intrinsically inferior. It shows
that this fixed configuration was inferior to the validated Ridge benchmark.
A fair model-family conclusion requires 2016-only blocked tuning.

## 8. Reproducibility and course-project outputs

The repository currently has six complete MLflow-linked runs:

1. BDG2 descriptive data overview;
2. interactive BDG2 data guide;
3. one-building ten-day smoke test;
4. fleet-wide ten-day baseline;
5. peak-weighted Ridge;
6. peak-weighted histogram gradient boosting.

Every experiment has both an immutable Markdown record and an MLflow run.
Parameters, metrics, exclusions, figures, detailed result tables, source
snapshots, and decisions are retained. The complete test suite currently has
**32 passing tests**. Tests cover metric signs, invalid inputs, strict temporal
ordering, target/future perturbation, candidate-day selection, deterministic
peak labels, nonlinear determinism, MLflow logging, and data extraction.

The long-form [HTML presentation](../presentation.html) explains the course
project from the research question through the current results, lessons, risks,
and next steps. It is a companion teaching and progress artifact rather than a
replacement for this report.

## 9. What has been done

- Downloaded and checksum-verified BDG2 v1.0.
- Documented the cleaned electricity, metadata, and weather inputs.
- Audited 2016 coverage, missingness, scales, and representative load shapes.
- Implemented NMBE, CV(RMSE), and MAE with tested sign conventions.
- Implemented and fleet-tested leakage-safe ten-prior-weekday day matching.
- Documented feature, model-family, validation, and peak-awareness options.
- Implemented and compared peak-weighted Ridge entirely within 2016.
- Frozen the primary peak-day and 13:00–16:00 endpoint as
  `peak-window-v1.0`.
- Implemented and compared one nonlinear histogram gradient-boosting
  candidate entirely within 2016.
- Investigated why the fixed nonlinear model trailed Ridge.
- Maintained MLflow, immutable run records, an experiment index, a roadmap, and
  a long-form presentation.

## 10. What is still missing

The course project is not ready for a final scientific claim. The following
work remains:

- freeze final scale, coverage, missing-gap, timezone, and DST eligibility
  rules;
- adopt a versioned holiday calendar;
- reproduce the published morning-adjustment formula and clipping limits;
- implement weather matching and TOWT literature comparators;
- tune mean, weighted, and quantile histogram boosting across multiple blocked
  2016 folds;
- align nonlinear model selection directly with frozen 13:00–16:00 peak-window
  MAE and the ordinary-day constraint;
- define the final ordinary non-peak comparison-day rule;
- calculate paired building-level bootstrap intervals;
- freeze code, exclusions, model settings, and event manifests;
- run the first and only frozen 2017 performance evaluation without retuning.

The immediate next modeling step is a small temporal 2016 grid for histogram
boosting. It should include peak weights `{1, 3, 10}`, longer boosting fits,
and more than one leaf configuration. Selection should minimize frozen
peak-window MAE while keeping ordinary-window MAE within a predeclared
tolerance of the best unweighted model.

## 11. Current conclusion

The project has progressed from setup to a reproducible comparative modeling
pipeline. The conventional baseline exposes real seasonal and building-level
underprediction even when fleet-average bias is near zero. Ridge shows that
peak bias can be reduced, but also shows that reducing signed NMBE alone can
hide worse absolute or ordinary-day performance. The first nonlinear model
confirms that simply changing to a more flexible model class does not
automatically improve the peak-window endpoint.

The work is sufficient for a master's course progress report because it
contains implemented methods, tracked experiments, mixed results, critical
analysis, and a defensible next plan. It is not yet sufficient for the final
paper claim or the 2017 holdout evaluation.

## AI-use statement

Cursor's AI coding assistant was used to help scaffold implementation and
tests, identify candidate literature, and draft and edit report prose. The
author selected the research question, protocol, models, and reported
interpretation; checked numerical claims against source code, MLflow artifacts,
and immutable run records; and verified citation metadata. The author accepts
responsibility for the correctness of the submitted work.

## References

1. K. Coughlin, M. A. Piette, C. Goldman, and S. Kiliccote, “Statistical
   analysis of baseline load models for non-residential buildings,” *Energy
   and Buildings*, vol. 41, no. 4, pp. 374–381, 2009.
2. J. L. Mathieu, P. N. Price, S. Kiliccote, and M. A. Piette, “Quantifying
   changes in building electricity use, with application to demand response,”
   *IEEE Transactions on Smart Grid*, vol. 2, no. 3, pp. 507–518, 2011.
3. T. K. Wijaya, M. Vasirani, and K. Aberer, “When bias matters: An economic
   assessment of demand response baselines for residential customers,” *IEEE
   Transactions on Smart Grid*, vol. 5, no. 4, pp. 1755–1763, 2014.
4. J. Granderson et al., “Assessment of model-based peak electric consumption
   prediction for commercial buildings,” *Energy and Buildings*, vol. 245,
   article 111031, 2021.
5. J. Granderson et al., “Accuracy of hourly energy predictions for demand
   flexibility applications,” *Energy and Buildings*, vol. 295, article
   113297, 2023.
6. S. Touzani, J. Granderson, and S. Fernandes, “Gradient boosting machine for
   modeling the energy consumption of commercial buildings,” *Energy and
   Buildings*, vol. 158, pp. 1533–1543, 2018.
7. Y. Malhotra, B. Polly, J. MacDonald, and J. D. Clark, “Review of data-driven
   models for quantifying load shed by non-residential buildings in the United
   States,” *Renewable and Sustainable Energy Reviews*, vol. 206, article
   114870, 2024.
8. C. Miller et al., “The Building Data Genome Project 2, energy meter data
   from the ASHRAE Great Energy Predictor III competition,” *Scientific Data*,
   vol. 7, article 368, 2020.
