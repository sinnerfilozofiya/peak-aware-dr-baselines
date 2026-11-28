import importlib.util
import zipfile
from pathlib import Path

SCRIPT_PATH = Path(__file__).parents[1] / "scripts" / "download_data.py"
SPEC = importlib.util.spec_from_file_location("download_data", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
download_data = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(download_data)


def test_extract_required_is_idempotent(tmp_path: Path, monkeypatch) -> None:
    archive = tmp_path / "bdg2.zip"
    extract_dir = tmp_path / "extracted"
    monkeypatch.setattr(download_data, "EXTRACT_DIR", extract_dir)

    with zipfile.ZipFile(archive, "w") as bundle:
        for suffix, output_name in download_data.REQUIRED_MEMBERS.items():
            bundle.writestr(f"release-root/{suffix}", f"content for {output_name}")

    download_data._extract_required(archive)
    metadata = extract_dir / "metadata.csv"
    metadata.write_text("preserve existing file")
    download_data._extract_required(archive)

    assert metadata.read_text() == "preserve existing file"
    assert (extract_dir / "electricity_cleaned.csv").exists()
    assert (extract_dir / "weather.csv").exists()


def test_validate_direct_file_rejects_git_lfs_pointer(
    tmp_path: Path, monkeypatch
) -> None:
    path = tmp_path / "metadata.csv"
    path.write_text(
        "version https://git-lfs.github.com/spec/v1\n"
        "oid sha256:00000000000000000000000000000000\n"
    )
    monkeypatch.setitem(download_data.MINIMUM_FILE_SIZES, "metadata.csv", 1)

    assert not download_data._validate_direct_file(path)
