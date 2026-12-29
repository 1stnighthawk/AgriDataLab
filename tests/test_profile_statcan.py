import csv
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from tools.profiling.profile_statcan import REQUIRED

SCRIPT = Path(__file__).resolve().parents[1] / "tools/profiling/profile_statcan.py"
HEADER = [
    "REF_DATE",
    "GEO",
    "DGUID",
    "Harvest disposition",
    "Type of crop",
    "UOM",
    "UOM_ID",
    "SCALAR_FACTOR",
    "SCALAR_ID",
    "VECTOR",
    "COORDINATE",
    "VALUE",
    "STATUS",
    "SYMBOL",
    "TERMINATED",
    "DECIMALS",
]


def archive(path, rows, metadata='"Cube Title","Product Id"\n"Synthetic","12345678"\n'):
    data = io.StringIO(newline="")
    writer = csv.writer(data)
    writer.writerow(HEADER)
    writer.writerows(rows)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as source:
        source.writestr("12345678.csv", data.getvalue().encode("utf-8-sig"))
        source.writestr("12345678_MetaData.csv", metadata.encode("utf-8-sig"))


def run(path):
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(path), "--format", "json"],
        capture_output=True,
        text=True,
        check=False,
    )


def row(value="0", period="2020", vector="v1", coordinate="1.1.1", status=""):
    return [
        period,
        "Canada",
        "",
        "Production",
        "Wheat",
        "Tonnes",
        "1",
        "units",
        "0",
        vector,
        coordinate,
        value,
        status,
        "",
        "",
        "1",
    ]


def test_complete_profile_is_deterministic_and_read_only(tmp_path):
    path = tmp_path / "source.zip"
    archive(path, [row(), row(), row("", "2021", status="x"), row("-1.25", "2022")])
    before = path.read_bytes()
    first = run(path)
    second = run(path)
    assert first.returncode == 0, first.stderr
    assert first.stdout == second.stdout
    assert path.read_bytes() == before
    result = json.loads(first.stdout)
    data = result["data"]
    assert set(data["header"]) == REQUIRED
    assert data["records"] == 4
    assert data["exact_duplicate_excess_rows"] == 1
    assert data["identity"]["vector_period"]["duplicate_keys"] == 1
    assert data["numeric_blank"] == data["numeric_zero"] - 1 == data["numeric_negative"] == 1
    assert data["decimal_parse_failures"] == 0
    assert data["numeric_by_measure_unit_scale"][0]["min"] == "-1.25"


def test_conflicting_and_inconsistent_keys(tmp_path):
    path = tmp_path / "source.zip"
    archive(path, [row("1"), row("2"), row("bad", "2021", coordinate="1.1.2")])
    result = run(path)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)["data"]
    assert data["identity"]["vector_period"]["conflicting_keys"] == 1
    assert data["identity"]["vectors_with_multiple_coordinates"] == 1
    assert data["decimal_parse_failures"] == 1


def test_unsafe_archive_rejected(tmp_path):
    path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(path, "w") as source:
        source.writestr("../12345678.csv", "data")
        source.writestr("12345678_MetaData.csv", "metadata")
    result = run(path)
    assert result.returncode != 0
    assert "Unsafe" in result.stderr


def test_metadata_quote_error_is_reported(tmp_path):
    path = tmp_path / "source.zip"
    archive(path, [row()], '"Note ID","Note"\n1,"An "unescaped" note"\n')
    result = run(path)
    assert result.returncode == 0, result.stderr
    metadata = json.loads(result.stdout)["metadata"]
    assert metadata["strict_csv_error"]
    assert metadata["metadata_parse_mode"] == "lenient"
