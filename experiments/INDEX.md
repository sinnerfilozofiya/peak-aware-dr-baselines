# Paper-oriented experiment index

Update this file after every experiment. Keep summaries short and link each
claim to an immutable run record.

MLflow is the metrics and artifact source of truth. This index is the
human-readable paper layer: it summarizes why a run happened, what it means, and
which decision it informed. Every indexed result must link both its Markdown run
record and its MLflow run ID; neither record is valid alone.

## Research question

Do peak-aware models reduce baseline underprediction on high-load
demand-response days without using information unavailable at prediction time?

## Intended contribution

A leakage-audited, reproducible comparison of conventional day matching and
peak-aware baselines, with building-level uncertainty and an untouched 2017
final evaluation period.

## Protocol status

**Draft; confirmatory evaluation is blocked.** The current open decisions are
maintained in `docs/protocol.md`. No 2017 result metric has been inspected.

## Methods tried

| Method | Purpose | Run IDs | Current assessment |
| --- | --- | --- | --- |
| Ten-prior-weekday day matching | Conventional reference baseline | [`20261128T201805Z-ten-day-smoke`](runs/20261128T201805Z-ten-day-smoke/run.md) | Leakage-safe core passes a one-building 2016 mechanics smoke test; peak protocol not yet run |
| Morning-adjusted day matching | Conventional adjusted baseline | — | Not run |
| Peak-aware model | Test the research hypothesis | — | Not specified or run |

## Result ledger

| Run ID | MLflow run ID | Date | Split | Method | Main result | Decision | Paper role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [`20261128T192200Z-data-overview`](runs/20261128T192200Z-data-overview/run.md) | `65971ef4ba734d4c99df44660f9f5aa4` | 2026-11-28 | 2016 development | Descriptive data audit | 1,578 electricity buildings across 19 sites; material load and weather missingness | Define eligibility rules before smoke-building selection | Exploratory |
| [`20261128T194056Z-bdg2-data-guide`](runs/20261128T194056Z-bdg2-data-guide/run.md) | `1fcbed06aa734921a3343bb7ca5ee194` | 2026-11-28 | 2016 development | Interactive data documentation | Self-contained guide covers all cleaned-input fields and a 72-hour 2016 example | Keep as the introductory BDG2 data reference | Exploratory |
| [`20261128T201805Z-ten-day-smoke`](runs/20261128T201805Z-ten-day-smoke/run.md) | `c13ee4c7027a4c6f8350481a8138031c` | 2026-11-28 | 2016 development | Ten-prior-weekday mean | Leakage tests passed; one outcome-independent full-day case had -13.079% NMBE | Keep the core implementation; do not treat the smoke metric as a peak result | Exploratory |

## Evidence map for the paper

### Introduction and gap

- Conventional day matching may underpredict load on peak days.
- The planned contribution is a fair comparison under a strict
  prediction-time information contract.

### Methods

- Dataset: BDG2 v1.0 cleaned electricity, metadata, and weather.
- Development and model selection: 2016 only.
- Final evaluation: untouched 2017, only after protocol freeze.
- Metrics: per-building NMBE, CV(RMSE), and MAE.
- Candidate baseline days must precede the event date.
- The interactive BDG2 guide documents file relationships, units, semantic
  types, and all cleaned-input columns without loading the raw CSVs in-browser.

### Results

No model-comparison result is available yet. The initial descriptive audit found
1,578 electricity buildings across 19 sites, with 6.190% missing electricity
cells in 2016 and 24.642% missing numeric weather cells overall. See
`20261128T192200Z-data-overview`.

The ten-prior-weekday core now has a tracked mechanics run. Its single
full-day result is intentionally not a proxy-peak or model-comparison claim.

### Limitations

- BDG2 has observed weather, not archived forecasts.
- Retrospective proxy events do not reproduce participant behavior during a
  dispatched event.
- Generalizability is limited by BDG2 sites and eligibility rules.

## Open questions

- Which published rule defines proxy peak days?
- What is the primary event window and prediction cutoff?
- Which morning-adjustment formula and clipping limits apply?
- Which holiday calendar and missing-data thresholds apply?
- Are learned models fitted per building or globally?
- How are ordinary non-peak comparison days selected?

## Decision timeline

| Date (UTC) | Decision | Evidence or run | Paper consequence |
| --- | --- | --- | --- |
| 2026-11-28 | Keep the protocol in draft until citation-backed choices are complete. | `docs/protocol.md` | No confirmatory or 2017 evaluation yet. |
| 2026-11-28 | Define missingness and operational-quality eligibility rules before selecting the smoke building. | `20261128T192200Z-data-overview` | Data section must report exclusions and weather missingness. |
| 2026-11-28 | Keep the self-contained BDG2 guide as the introductory data reference. | `20261128T194056Z-bdg2-data-guide` | Data fields and leakage guardrails have a searchable human-readable reference. |
| 2026-11-28 | Keep the leakage-safe ten-prior-weekday core, but defer peak interpretation. | `20261128T201805Z-ten-day-smoke` | The method is ready for citation-matched holiday, event-window, and adjustment choices. |
