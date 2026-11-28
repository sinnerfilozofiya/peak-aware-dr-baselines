# Project working agreement

Before any data audit, model run, result-producing notebook, or research test:

1. Read `docs/protocol.md` and `docs/experiment-tracking.md`.
2. Create an immutable run record from `experiments/RUN_TEMPLATE.md` **before**
   execution.
3. Start an MLflow run in the `peak-aware-dr-baselines` experiment. Log all
   parameters, metrics, configurations, figures, tables, and detailed results.
4. Put the MLflow run ID in the Markdown run record. Record the exact data
   version, Git state, command, tests, outputs, and decision. Never overwrite or
   delete a past run.
5. Update `experiments/INDEX.md` after the run, including failed or null results.
6. Keep all development and model selection in 2016 until the protocol is
   frozen. Do not inspect 2017 metrics early.
7. Never use event-window load or other future information as model input.
   Observed event-window weather is excluded from the leakage-strict track.

**Hard rule: An experiment is not logged and must not be used for a decision or
paper claim unless it has both an MLflow run containing its parameters, metrics,
and artifacts and an immutable Markdown run record that references the MLflow
run ID.**

Open protocol choices are resolved in `docs/protocol.md` with a citation and
date, not silently inside code or a notebook.
