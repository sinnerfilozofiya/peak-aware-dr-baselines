#!/usr/bin/env python3
"""Download the BDG2 inputs required by this project.

Usage:
    uv run python scripts/download_data.py

The script downloads the official Zenodo v1.0 archive into ``data/raw/``,
verifies its published MD5 checksum, and extracts only cleaned electricity,
metadata, and weather. Existing files are never overwritten.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPOSITORY_ROOT / "data" / "raw"
EXTRACT_DIR = RAW_DIR / "bdg2"
ARCHIVE_PATH = RAW_DIR / "bdg2-v1.0.zip"

RECORD_URL = "https://zenodo.org/records/3887306"
ARCHIVE_NAME = "buds-lab/building-data-genome-project-2-v1.0.zip"
ARCHIVE_MD5 = "44393dc4cf61e84dec105e955368c890"

ZENODO_URLS = (
    (
        "https://zenodo.org/api/records/3887306/files/"
        "buds-lab/building-data-genome-project-2-v1.0.zip/content"
    ),
    (
        "https://zenodo.org/records/3887306/files/"
        f"{urllib.parse.quote(ARCHIVE_NAME, safe='')}?download=1"
    ),
    (
        "https://zenodo.org/record/3887306/files/"
        f"{urllib.parse.quote(ARCHIVE_NAME, safe='')}?download=1"
    ),
)

REQUIRED_MEMBERS = {
    "data/metadata/metadata.csv": "metadata.csv",
    "data/meters/cleaned/electricity_cleaned.csv": "electricity_cleaned.csv",
    "data/weather/weather.csv": "weather.csv",
}

GITHUB_RAW_ROOT = (
    "https://raw.githubusercontent.com/buds-lab/"
    "building-data-genome-project-2/master"
)
GITHUB_FALLBACKS = {
    output_name: f"{GITHUB_RAW_ROOT}/{member_suffix}"
    for member_suffix, output_name in REQUIRED_MEMBERS.items()
}

MINIMUM_FILE_SIZES = {
    "metadata.csv": 1_000,
    "electricity_cleaned.csv": 10_000_000,
    "weather.csv": 1_000_000,
}


class DownloadError(RuntimeError):
    """A recoverable error from one download endpoint."""


def _format_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.1f} {unit}"
        value /= 1024
    raise AssertionError("unreachable")


def _download(url: str, destination: Path) -> None:
    if destination.exists():
        print(f"Skip existing: {destination}")
        return

    partial = destination.with_name(f"{destination.name}.part")
    partial.unlink(missing_ok=True)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "peak-aware-dr-baselines/0.1"},
    )

    print(f"Trying: {url}")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            total = int(response.headers.get("Content-Length", 0))
            downloaded = 0
            last_report = 0.0
            with partial.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    output.write(chunk)
                    downloaded += len(chunk)
                    now = time.monotonic()
                    if now - last_report >= 1:
                        if total:
                            percent = 100 * downloaded / total
                            progress = (
                                f"{_format_bytes(downloaded)} / "
                                f"{_format_bytes(total)} ({percent:.1f}%)"
                            )
                        else:
                            progress = _format_bytes(downloaded)
                        print(f"\r  Downloaded {progress}", end="", flush=True)
                        last_report = now
            print(f"\r  Downloaded {_format_bytes(downloaded)}")
        partial.replace(destination)
    except urllib.error.HTTPError as error:
        partial.unlink(missing_ok=True)
        raise DownloadError(f"HTTP {error.code} from {url}") from error
    except (OSError, urllib.error.URLError) as error:
        partial.unlink(missing_ok=True)
        raise DownloadError(f"{url}: {error}") from error


def _md5(path: Path) -> str:
    # MD5 is the checksum published by Zenodo for this archive, not a security use.
    digest = hashlib.md5()
    with path.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_archive(path: Path) -> bool:
    print(f"Verifying MD5: {path}")
    actual = _md5(path)
    if actual != ARCHIVE_MD5:
        print(f"  Checksum mismatch: expected {ARCHIVE_MD5}, got {actual}")
        return False
    print("  Checksum verified.")
    return True


def _extract_required(archive: Path) -> None:
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        members = bundle.namelist()
        for suffix, output_name in REQUIRED_MEMBERS.items():
            destination = EXTRACT_DIR / output_name
            if destination.exists():
                print(f"Skip existing: {destination}")
                continue

            matches = [name for name in members if name.endswith(suffix)]
            if len(matches) != 1:
                raise DownloadError(
                    f"Expected one archive member ending in {suffix!r}; "
                    f"found {len(matches)}."
                )

            print(f"Extracting: {output_name}")
            with bundle.open(matches[0]) as source, destination.open("wb") as target:
                shutil.copyfileobj(source, target, length=1024 * 1024)


def _validate_direct_file(path: Path) -> bool:
    minimum_size = MINIMUM_FILE_SIZES[path.name]
    if path.stat().st_size < minimum_size:
        return False
    with path.open("rb") as source:
        first_line = source.readline(1024)
    return (
        not first_line.startswith(b"version https://git-lfs.github.com")
        and b"," in first_line
    )


def _required_outputs_exist() -> bool:
    return all((EXTRACT_DIR / name).exists() for name in REQUIRED_MEMBERS.values())


def _download_zenodo_archive() -> tuple[bool, list[str]]:
    failures: list[str] = []
    for url in ZENODO_URLS:
        try:
            _download(url, ARCHIVE_PATH)
        except DownloadError as error:
            failures.append(str(error))
            print(f"  Failed: {error}")
            continue

        if _verify_archive(ARCHIVE_PATH):
            return True, failures

        ARCHIVE_PATH.unlink(missing_ok=True)
        failures.append(f"Checksum mismatch from {url}")
    return False, failures


def _download_github_files() -> tuple[bool, list[str]]:
    failures: list[str] = []
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    print("Zenodo unavailable; trying the official BDG2 GitHub repository.")

    for output_name, url in GITHUB_FALLBACKS.items():
        destination = EXTRACT_DIR / output_name
        if destination.exists():
            print(f"Skip existing: {destination}")
            continue
        try:
            _download(url, destination)
        except DownloadError as error:
            failures.append(str(error))
            print(f"  Failed: {error}")
            continue

        if not _validate_direct_file(destination):
            destination.unlink(missing_ok=True)
            message = f"Downloaded content was not a complete CSV: {url}"
            failures.append(message)
            print(f"  Failed: {message}")

    return _required_outputs_exist(), failures


def _print_summary(source: str) -> None:
    print("\nBDG2 download complete.")
    print(f"Source: {source}")
    print(f"Raw directory: {RAW_DIR}")
    print("Required files:")
    for output_name in REQUIRED_MEMBERS.values():
        path = EXTRACT_DIR / output_name
        print(f"  - {path} ({_format_bytes(path.stat().st_size)})")
    print("Coverage: hourly 2016-2017 electricity, weather, and metadata.")
    print("Reminder: 2017 metrics remain untouched until protocol freeze.")


def _print_manual_step(failures: list[str]) -> None:
    print("\nAutomatic download was blocked by the available endpoints.")
    for failure in failures:
        print(f"  - {failure}")
    print("\nOne manual step is required:")
    print(
        f"  Open {RECORD_URL}, click Download for {ARCHIVE_NAME}, and save it as\n"
        f"  {ARCHIVE_PATH}"
    )
    print("\nThen rerun:")
    print("  uv run python scripts/download_data.py")
    print("The script will verify the checksum and extract the three required files.")


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if _required_outputs_exist():
        _print_summary("existing local files")
        return 0

    if ARCHIVE_PATH.exists():
        if not _verify_archive(ARCHIVE_PATH):
            print(
                "\nThe existing archive is invalid. Remove or replace it with the "
                f"official file from {RECORD_URL}, then rerun."
            )
            return 1
        _extract_required(ARCHIVE_PATH)
        _print_summary(str(ARCHIVE_PATH))
        return 0

    zenodo_ok, failures = _download_zenodo_archive()
    if zenodo_ok:
        _extract_required(ARCHIVE_PATH)
        _print_summary(ZENODO_URLS[0])
        return 0

    github_ok, github_failures = _download_github_files()
    failures.extend(github_failures)
    if github_ok:
        _print_summary(GITHUB_RAW_ROOT)
        return 0

    _print_manual_step(failures)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (DownloadError, zipfile.BadZipFile) as error:
        print(f"\nData preparation failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
