# Experimental protocol

## Status

**Draft — not frozen.** The repository foundation may be developed, but model
selection and confirmatory evaluation must not begin until every item marked
`OPEN` below has a citation-backed decision. In particular, no 2017 result
metric may be calculated while this document is a draft.

This explicit gate prevents convenient choices from being made after inspecting
results. A protocol change after freezing requires a dated amendment that states
whether any held-out outcome had already been inspected.

## Fixed conventions

- Development, tuning, and blocked temporal validation use 2016 only.
- 2017 is the untouched final evaluation period.
- The primary proxy peak-day and peak-window endpoint is frozen as
  `peak-window-v1.0` in `docs/peak-window-protocol.md`: top-decile eligible
  weekday daily maxima and the 13:00–16:00 source-local window. This freezes
  the endpoint only; it does not freeze this broader protocol.
- Metrics are computed for each building first. Buildings, rather than hours,
  are the resampling unit in paired bootstrap comparisons.
- Retrospective event labels may use event-day outcomes. No event-window outcome
  may be used as a model feature.
- Estimated demand-response shed is `baseline - event-day actual`.
- Observed BDG2 weather is not described as a forecast available at prediction
  time.
- Randomized procedures use seed `20261128` unless a frozen model specification
  states otherwise.

## Decisions required before freezing

| Question | Current decision | State |
| --- | --- | --- |
| Published proxy-peak rule | Course-project rule frozen on 2026-11-29: select the top `ceil(10%)` eligible weekday daily maxima independently within each validation/evaluation block, with earlier-date tie-breaking. See `docs/peak-window-protocol.md`; this is an explicit operationalization rather than a claim of exact paper reproduction. | FIXED |
| Primary event window | Frozen on 2026-11-29 as 13:00 inclusive to 16:00 exclusive in the BDG2 source local clock, with a 00:00 target-day prediction cutoff. See `docs/peak-window-protocol.md` and Granderson et al. (2021), *Energy and Buildings* 245:111031. | FIXED |
| Sensitivity windows | Pre-register any alternative start times and durations; otherwise report none. | OPEN |
| Prediction time | Define one local-clock cutoff before the primary event window. Features must be available by this cutoff. | OPEN |
| Morning-adjustment period | Reproduce the cited method's hours, formula, and clipping bounds exactly. | OPEN |
| Weather availability | Primary track: leakage-strict and excludes event-window observed weather. Any perfect-forecast weather track is secondary and labeled as such. | FIXED |
| Holidays | Exclude holidays only after choosing and versioning a calendar source for each site's country/region. No hand-maintained outcome-based exclusions. | OPEN |
| Missing data and eligibility | Set coverage, consecutive-gap, candidate-day, and event-window completeness thresholds before auditing outcome metrics. | OPEN |
| Model fitting scope | Fit conventional day-matching per building. Decide whether learned comparison models are per-building or global before implementation. | PARTIAL |
| Ordinary comparison days | Sample or match only eligible non-event days using a rule fixed before inspecting comparative performance. | OPEN |

## Metric definitions

For observed loads \(y_i\), predictions \(\hat y_i\), and \(n\) hours in the
registered event window:

\[
\operatorname{NMBE}(\%) =
100 \frac{\sum_i (y_i-\hat y_i)}{\sum_i y_i}
\]

Positive NMBE means the baseline underpredicts load.

\[
\operatorname{CV(RMSE)}(\%) =
100 \frac{\sqrt{\frac{1}{n}\sum_i(y_i-\hat y_i)^2}}
{\frac{1}{n}\sum_i y_i}
\]

\[
\operatorname{MAE} =
\frac{1}{n}\sum_i |y_i-\hat y_i|
\]

Metrics are undefined when the event window is empty, contains non-finite
values, or has a zero observed-load denominator where one is required.

## Temporal and leakage contract

Each prediction artifact must record:

1. site-local event date and event-window timestamps;
2. prediction cutoff;
3. latest load and weather timestamp used by every feature;
4. candidate baseline days;
5. protocol version and event-selection version.

Candidate baseline days must precede the event date. Event-window load may be
used only as the evaluation target and, when pre-registered, to assign a
retrospective event label. A look-ahead test must perturb event-window load and
show that predictions do not change.

BDG2 timestamps and daylight-saving behavior must be audited per site before
local-clock windows are constructed. Ambiguous or nonexistent local times must
be handled by one documented deterministic policy rather than silently shifted.

## Data exclusions

The audit must produce a machine-readable exclusion record with building ID,
rule version, and one or more reason codes. Eligibility is determined from
input coverage and metadata only, never from favorable model errors. The smoke
building is the lexicographically first eligible electricity building.

## Freeze checklist

- [ ] Every `OPEN` or `PARTIAL` row has one exact decision.
- [ ] Published procedures have complete citations and departures are labeled.
- [ ] Event, cutoff, adjustment, holiday, and eligibility rules have tests.
- [ ] The leakage contract is enforced in code.
- [ ] The protocol has a version and freeze date.
- [ ] No 2017 result metric has been inspected.
