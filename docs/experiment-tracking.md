# Experiment tracking and reproducibility

This repository uses small, immutable Markdown run records. They are readable
without special software, reviewable in Git, and can be cited while drafting the
paper. MLflow is the mandatory machine-readable record for parameters, metrics,
and artifacts; Markdown is the mandatory human-readable record of intent,
interpretation, and decisions.

**Hard rule: An experiment is not logged and must not be used for a decision or
paper claim unless it has both (1) an MLflow run containing its parameters,
metrics, and artifacts and (2) an immutable Markdown run record that references
the MLflow run ID.**

## Layout

```text
experiments/
  RUN_TEMPLATE.md
  INDEX.md
  runs/
    YYYYMMDDTHHMMSSZ-short-name/
      run.md
      config.yaml       # exact snapshot used, when applicable
      code.diff         # required if the working tree was dirty
```

Large outputs stay in `reports/figures/` and `reports/tables/`; raw data stays
outside Git. A run record links to those outputs and records their checksums
when they are paper evidence. The small `tracked_run` helper in
`peak_aware_dr_baselines.tracking` sets the required experiment and tracking
store, logs parameters, and provides the active run for logging metrics and
artifacts.

## Run lifecycle

1. **Log before running.** Create a UTC run ID, copy `RUN_TEMPLATE.md` to
   `experiments/runs/<run-id>/run.md`, and complete every pre-run field. State
   the question, why the run is needed, planned command, data split, prediction
   cutoff, protocol status, and expected decision.
2. **Snapshot inputs.** Record the Git commit and clean/dirty state, dataset DOI
   and checksum, date range, building and exclusion rules, random seed, and the
   exact configuration. Copy the configuration into the run directory. If the
   tree is dirty, save `git diff` as `code.diff`; a dirty run is exploratory and
   cannot support a paper claim until reproduced from committed code.
3. **Run once under that ID.** Start an MLflow run in the
   `peak-aware-dr-baselines` experiment, use the Markdown run ID as the MLflow
   run name, and tag it with the Git commit, protocol version, and data split.
   Log all parameters and metrics plus every generated figure, table, detailed
   result file, and configuration snapshot as artifacts. Copy the resulting
   MLflow run ID into `run.md`. Record the exact command and every test or
   validation command with its result. Failed and interrupted runs remain
   valuable records and are never deleted.
4. **Close the record.** Add metrics, links to figures and tables, exclusions,
   deviations, failures, and the conclusion. State the decision the evidence
   supports: keep, reject, revise, or inconclusive.
5. **Update the paper index.** Add one concise row to `experiments/INDEX.md` and
   update its methods, decisions, results, limitations, or open questions.

## Rules

- Never overwrite, rename, reuse, or delete a run ID. Correct a record by
  appending a dated amendment that preserves the original statement.
- MLflow is required for every experiment, including failed, exploratory, and
  notebook-driven runs. Log parameters, metrics, and available artifacts before
  ending the MLflow run.
- A Markdown record without an MLflow run ID, or an MLflow run without its
  immutable Markdown record, is incomplete and is not eligible to inform a
  research decision or paper claim.
- Never silently replace an output file. Use the run ID in generated filenames,
  or put the replacement in a new run.
- Record unsuccessful runs, null findings, warnings, and excluded buildings.
  They explain later choices and reduce selective reporting.
- Record every data choice: source version and checksum, date range, meter type,
  timezone handling, eligibility thresholds, exclusions, and weather
  availability assumption.
- Record open protocol decisions before a run. Resolve them in
  `docs/protocol.md` with a citation and date, then reference that resolution in
  the run record and paper index.
- Use 2016 only for development, model selection, tuning, and blocked
  validation. Do not compute or inspect a 2017 result metric until the protocol
  and model choices are frozen. The first permitted 2017 access must be logged
  explicitly as final evaluation.
- Enforce prediction-time availability. Candidate days must precede the event,
  event-window load is never a feature, and observed event-window weather is
  excluded from the leakage-strict track.
- A notebook that influences a reported claim must have a run record. The
  notebook is exploration; the run record and reproducible command are the
  evidence.
- A paper result must trace to a complete run record, committed code, an exact
  configuration, a mandatory MLflow run ID, and saved table or figure artifacts
  logged to MLflow.

Routine code-quality checks do not need their own run directory, but their exact
commands and outcomes must be recorded in the active experiment record or the
change's review/commit history. Any test that informs a research decision belongs
in a run record.
