# Safe data previews

`electricity_cleaned_preview.csv` is the editor-safe view of the BDG2
electricity data. It contains the first seven days of 2016 and 12 deterministic
building columns.

Do not open `data/raw/bdg2/electricity_cleaned.csv` in Cursor's text editor.
That official source file is about 169 MiB and has roughly 1,579 columns, so
rendering its exceptionally wide rows can exhaust the editor's memory. The file
is not damaged.

Regenerate the preview from the repository root with:

```bash
uv run python scripts/make_data_preview.py
```

The preview is only for inspecting the schema and values. It must not be used
for research results, model training, validation, or final evaluation. Analysis
code should read only the required columns and date range from the raw file.
