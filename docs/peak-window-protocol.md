# Peak-window protocol

## Status and scope

**Frozen as `peak-window-v1.0` on 2026-11-29 for this master's machine
learning course project.** Every future exploratory or confirmatory run must
reference this version unless a dated protocol amendment supersedes it.

This document freezes the peak-day and peak-window endpoint only. The broader
experimental protocol remains draft until the open eligibility, holiday,
daylight-saving, morning-adjustment, model-selection, and ordinary-day
comparison choices in `docs/protocol.md` are resolved.

## Authoritative definition

For each building and evaluation block:

1. An **eligible day** is a Monday-through-Friday source-calendar day with all
   24 finite hourly electricity observations and all required prediction
   features available. Holidays remain eligible until the course project
   adopts a versioned holiday calendar.
2. The **daily peak score** is the maximum observed hourly electricity load
   over that eligible 24-hour day. It is an outcome used only to label
   retrospective proxy peak days; it is never a model feature.
3. Rank eligible days by daily peak score from highest to lowest. Select
   `ceil(0.10 × eligible-day count)` proxy peak days. Break equal-score ties by
   earlier date first. The threshold is recomputed independently inside each
   validation or evaluation block, never across 2016 and 2017.
4. The single primary **peak window is 13:00 inclusive to 16:00 exclusive in
   the BDG2 source local clock**: the observations timestamped 13:00, 14:00,
   and 15:00. A proxy peak day is usable only when all three actual and
   predicted values are finite.
5. The prediction cutoff is **00:00 at the start of the target local day**.
   Load-derived features must therefore be shifted by at least 24 hours.
   Candidate day-matching dates must be strictly earlier than the target day.
   Observed target-window load and weather are prohibited as model inputs in
   the leakage-strict track.
6. Compute NMBE, CV(RMSE), and MAE from the concatenated three-hour windows for
   each building first. Positive NMBE means underprediction:
   `100 × sum(actual - prediction) / sum(actual)`. Fleet summaries report the
   distribution of those building-level metrics, not one hour-weighted pooled
   value.

The remaining eligible weekdays are the provisional ordinary-day comparison
set. Their final sampling or matching rule remains open in
`docs/protocol.md`.

## Rationale and literature link

The proposal lists 10:00–18:00, 12:00–18:00, and 13:00–16:00 peak windows
following Granderson et al. (2021). This course project selects 13:00–16:00 as
one primary endpoint so model selection cannot switch windows after observing
results. The top-decile proxy-day rule preserves the deterministic exploratory
label already tested in 2016; it is a course-project operationalization, not a
claim that Granderson et al. used this exact percentile rule.

Reference: J. Granderson et al., “Assessment of model-based peak electric
consumption prediction for commercial buildings,” *Energy and Buildings*,
vol. 245, article 111031, 2021.

## Change control

Any change to the hours, percentile, eligible-day definition, tie rule,
prediction cutoff, or metric aggregation requires a dated amendment here.
The amendment must state whether any 2017 performance outcome had already been
inspected. Runs must log the exact protocol version.
