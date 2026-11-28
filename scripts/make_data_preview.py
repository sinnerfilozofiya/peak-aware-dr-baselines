#!/usr/bin/env python3
"""Create a small CSV preview that is safe to open in Cursor.

Usage:
    uv run python scripts/make_data_preview.py

The official 169 MiB electricity CSV is left unchanged. This script copies the
first seven days of 2016 for a deterministic subset of 12 building columns.
The preview is for inspection only, never for model evaluation.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "raw" / "bdg2" / "electricity_cleaned.csv"
OUTPUT = ROOT / "data" / "sample" / "electricity_cleaned_preview.csv"
HOURS = 7 * 24
BUILDING_COUNT = 12


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(
            f"Missing {SOURCE}. Run scripts/download_data.py first."
        )

    header = pd.read_csv(SOURCE, nrows=0).columns.tolist()
    building_columns = sorted(header[1:])[:BUILDING_COUNT]
    columns = ["timestamp", *building_columns]
    preview = pd.read_csv(SOURCE, usecols=columns, nrows=HOURS)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    preview.to_csv(OUTPUT, index=False)

    size_kib = OUTPUT.stat().st_size / 1024
    print(f"Created safe preview: {OUTPUT}")
    print(
        f"Shape: {preview.shape[0]} hourly rows x "
        f"{len(building_columns)} buildings"
    )
    print(f"Size: {size_kib:.1f} KiB")
    print("Open this preview in Cursor; do not open the full raw CSV as text.")


if __name__ == "__main__":
    main()
