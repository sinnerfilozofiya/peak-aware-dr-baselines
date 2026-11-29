# Paper-oriented experiment index

Update this file after every experiment. Keep summaries short and link each
claim to an immutable run record.

MLflow is the metrics and artifact source of truth. This index is the
human-readable paper layer: it summarizes why a run happened, what it means, and
which decision it informed. Every indexed result must link both its Markdown run
record and its MLflow run ID; neither record is valid alone.

Latest work summary: [`SESSION_2026-11-28.md`](SESSION_2026-11-28.md).

## Research question

Do peak-aware models reduce baseline underprediction on high-load
demand-response days without using information unavailable at prediction time?

## Intended contribution

A leakage-audited, reproducible comparison of conventional day matching and
peak-aware baselines, with building-level uncertainty and an untouched 2017
final evaluation period.

## Protocol status

**Peak window frozen; broader protocol draft; confirmatory evaluation is
blocked.** The course project's primary endpoint is frozen as
`peak-window-v1.0`; remaining open decisions are maintained in
`docs/protocol.md`. No 2017 result metric has been inspected. The initial
descriptive audit read 2017 timestamps and aggregate data-quality counts, but
no 2017 model, baseline-error, or comparative performance metric.

## Methods tried

| Method | Purpose | Run IDs | Current assessment |
| --- | --- | --- | --- |
| Ten-prior-weekday day matching | Conventional reference baseline | [`20261128T201805Z-ten-day-smoke`](runs/20261128T201805Z-ten-day-smoke/run.md), [`20261128T203830Z-ten-day-fleet`](runs/20261128T203830Z-ten-day-fleet/run.md) | Leakage-safe core and all-building full-day 2016 diagnostic complete; peak protocol not yet run |
| Morning-adjusted day matching | Conventional adjusted baseline | — | Not run |
| Peak-weighted Ridge | First transparent peak-aware candidate | [`20261128T205020Z-peak-ridge`](runs/20261128T205020Z-peak-ridge/run.md) | Reduced median retrospective peak-day NMBE, but worsened overall bias/MAE; keep as a pipeline benchmark, not the final model |
| Peak-weighted histogram gradient boosting | First nonlinear course-project candidate | [`20261129T132212Z-peak-hgb`](runs/20261129T132212Z-peak-hgb/run.md) | Under frozen 13:00–16:00 windows, improved signed bias versus day matching but was worse than Ridge on peak NMBE and worse than both comparators on peak MAE; do not promote the fixed configuration |
| Tuned mean / quantile gradient boosting | Main nonlinear peak-aware candidates | — | Options documented; not run |

## Result ledger

| Run ID | MLflow run ID | Date | Split | Method | Main result | Decision | Paper role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [`20261128T192200Z-data-overview`](runs/20261128T192200Z-data-overview/run.md) | `65971ef4ba734d4c99df44660f9f5aa4` | 2026-11-28 | 2016 development | Descriptive data audit | 1,578 electricity buildings across 19 sites; material load and weather missingness | Define eligibility rules before smoke-building selection | Exploratory |
| [`20261128T194056Z-bdg2-data-guide`](runs/20261128T194056Z-bdg2-data-guide/run.md) | `1fcbed06aa734921a3343bb7ca5ee194` | 2026-11-28 | 2016 development | Interactive data documentation | Self-contained guide covers all cleaned-input fields and a 72-hour 2016 example | Keep as the introductory BDG2 data reference | Exploratory |
| [`20261128T201805Z-ten-day-smoke`](runs/20261128T201805Z-ten-day-smoke/run.md) | `c13ee4c7027a4c6f8350481a8138031c` | 2026-11-28 | 2016 development | Ten-prior-weekday mean | Leakage tests passed; one outcome-independent full-day case had -13.079% NMBE | Keep the core implementation; do not treat the smoke metric as a peak result | Exploratory |
| [`20261128T203830Z-ten-day-fleet`](runs/20261128T203830Z-ten-day-fleet/run.md) | `72436cdefcaf4ce9a1c32f30af8fcc5f` | 2026-11-28 | 2016 development | Fleet ten-prior-weekday mean | 1,530/1,578 buildings evaluated; mean/median NMBE -0.259%/-0.289%, with summer median +0.980% | Freeze scale/coverage eligibility and audit spring regime shifts before peak comparisons | Exploratory |
| [`20261128T205020Z-peak-ridge`](runs/20261128T205020Z-peak-ridge/run.md) | `32191786ffc64415b14735d8169b2278` | 2026-11-28 | 2016 development | Peak-weighted Ridge | Peak-day median NMBE fell from +5.896% to +2.518%, but overall median NMBE worsened from -1.400% to -3.209% and overall MAE increased | Keep the leakage-safe model pipeline; move to blocked nonlinear/quantile candidates | Exploratory |
| [`20261129T132212Z-peak-hgb`](runs/20261129T132212Z-peak-hgb/run.md) | `0cd710ec6efe4c9c888e49d70f41da59` | 2026-11-29 | 2016 development | Fixed peak-weighted histogram gradient boosting | On 1,286 buildings under `peak-window-v1.0`, median peak NMBE was +5.979% versus +7.704% day matching and +4.239% Ridge; peak MAE was 10.263 versus 9.781 and 9.068 kWh | Keep the nonlinear pipeline but do not promote this fixed configuration; next tune mean, weighted, and quantile objectives across blocked folds | Exploratory |

## Evidence map for the paper

### Introduction and gap

- Conventional day matching may underpredict load on peak days.
- The planned contribution is a fair comparison under a strict
  prediction-time information contract.

### Methods

- Dataset: BDG2 v1.0 cleaned electricity, metadata, and weather.
- Development and model selection: 2016 only.
- Final performance evaluation: held-out 2017, only after protocol freeze.
- Metrics: per-building NMBE, CV(RMSE), and MAE.
- Candidate baseline days must precede the event date.
- The interactive BDG2 guide documents file relationships, units, semantic
  types, and all cleaned-input columns without loading the raw CSVs in-browser.

### Results

No protocol-frozen peak-window model comparison is available yet. The initial
descriptive audit found 1,578 electricity buildings across 19 sites, with
6.190% missing electricity cells in 2016 and 24.642% missing numeric weather
cells overall. See `20261128T192200Z-data-overview`.

The ten-prior-weekday core now has a tracked mechanics run. Its single
full-day result is intentionally not a proxy-peak or model-comparison claim.

The fleet-wide full-day diagnostic evaluated 1,530 buildings. Overall
building-level mean and median NMBE were -0.259% and -0.289%, while summer
median NMBE was +0.980%. Retail in spring had the highest type-season median
NMBE (+6.467%). Near-zero loads inflated several raw worst-case percentages;
these rankings are diagnostics, not final eligibility or peak-window results.

The first learned candidate evaluated 1,289 buildings on a September-December
2016 block after tuning in July-August. Peak-weighted Ridge reduced median
retrospective peak-day NMBE by 2.430 percentage points versus day matching, but
increased overall overprediction and MAE. The tuner selected no peak weighting
for 891 buildings, so this is pipeline evidence rather than support for Ridge as
the final peak-aware model.

The first nonlinear course-project candidate evaluated a common set of 1,286
buildings under the frozen top-decile 13:00–16:00 endpoint. Fixed
peak-weighted histogram gradient boosting reduced median peak-window NMBE by
1.190 percentage points relative to day matching, but trailed Ridge by 1.605
points. Its median peak MAE was also higher than both comparators. This is a
useful negative configuration result and evidence that nonlinearity alone does
not solve the peak-bias/absolute-error trade-off.

### Limitations

- BDG2 has observed weather, not archived forecasts.
- Retrospective proxy events do not reproduce participant behavior during a
  dispatched event.
- Generalizability is limited by BDG2 sites and eligibility rules.
- Full-day NMBE is unstable for near-zero loads and does not substitute for the
  pre-registered peak-window endpoint.
- The Ridge comparison uses one exploratory blocked split and provisional
  top-decile full-day peak labels; it is not the final proposal endpoint.
- The histogram-boosting run uses the frozen peak endpoint but one blocked
  split and one untuned configuration; it is not a model-family verdict.

## Open questions

- Which published rule defines proxy peak days?
- What is the primary event window and prediction cutoff?
- Which morning-adjustment formula and clipping limits apply?
- Which holiday calendar and missing-data thresholds apply?
- Are learned models fitted per building or globally?
- How are ordinary non-peak comparison days selected?
- Which blocked-fold grid should tune mean, weighted, and quantile boosting?

## Decision timeline

| Date (UTC) | Decision | Evidence or run | Paper consequence |
| --- | --- | --- | --- |
| 2026-11-28 | Keep the protocol in draft until citation-backed choices are complete. | `docs/protocol.md` | No confirmatory or 2017 evaluation yet. |
| 2026-11-28 | Define missingness and operational-quality eligibility rules before selecting the smoke building. | `20261128T192200Z-data-overview` | Data section must report exclusions and weather missingness. |
| 2026-11-28 | Keep the self-contained BDG2 guide as the introductory data reference. | `20261128T194056Z-bdg2-data-guide` | Data fields and leakage guardrails have a searchable human-readable reference. |
| 2026-11-28 | Keep the leakage-safe ten-prior-weekday core, but defer peak interpretation. | `20261128T201805Z-ten-day-smoke` | The method is ready for citation-matched holiday, event-window, and adjustment choices. |
| 2026-11-28 | Keep the fleet baseline artifacts but resolve scale/coverage eligibility and audit spring regime shifts. | `20261128T203830Z-ten-day-fleet` | Later peak-aware comparisons must not be driven by unstable near-zero percentage errors. |
| 2026-11-28 | Keep the Ridge feature/tuning pipeline but do not promote Ridge as the final model. | `20261128T205020Z-peak-ridge` | Next compare mean, weighted, and quantile boosting across multiple blocked 2016 folds. |
| 2026-11-29 | Freeze the course-project primary endpoint as top-decile eligible weekday daily maxima evaluated from 13:00–16:00 with a 00:00 prediction cutoff. | `docs/peak-window-protocol.md` | Future model comparisons must use `peak-window-v1.0` unless a dated amendment supersedes it. |
| 2026-11-29 | Keep the histogram-boosting pipeline but reject the fixed configuration for promotion. | `20261129T132212Z-peak-hgb` | Nonlinear follow-up must tune mean, weighted, and quantile losses across multiple 2016 folds and retain MAE constraints. |
