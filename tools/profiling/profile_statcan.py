#!/usr/bin/env python3
"""Profile a local Statistics Canada full-table ZIP without extraction or network access."""

import argparse
import codecs
import csv
import hashlib
import io
import json
import re
import sqlite3
import stat
import sys
import tempfile
import zipfile
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path, PurePosixPath

MAX_ARCHIVE = 512 * 1024 * 1024
MAX_MEMBER = 512 * 1024 * 1024
MAX_TOTAL = 768 * 1024 * 1024
MAX_RATIO = 1000
MAX_FIELD = 64 * 1024
MAX_ROW = 1024 * 1024
MAX_COLUMNS = 100
MAX_DISTINCT_OUTPUT = 500
REQUIRED = {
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
}


class ProfileError(Exception):
    """An unsafe archive or malformed source."""


def inspect_zip(archive):
    infos = archive.infolist()
    if len(infos) != 2:
        raise ProfileError("Expected exactly one data CSV and one metadata CSV")
    seen = set()
    for info in infos:
        name = info.filename
        path = PurePosixPath(name)
        mode = info.external_attr >> 16
        if (
            path.is_absolute()
            or len(path.parts) != 1
            or "\\" in name
            or name in {".", ".."}
            or stat.S_ISLNK(mode)
            or info.is_dir()
            or info.flag_bits & 1
        ):
            raise ProfileError(f"Unsafe or encrypted ZIP member: {name!r}")
        if name.casefold() in seen:
            raise ProfileError(f"Duplicate ZIP member: {name!r}")
        seen.add(name.casefold())
        if info.file_size > MAX_MEMBER or info.file_size > MAX_RATIO * max(info.compress_size, 1):
            raise ProfileError(f"ZIP member exceeds size or compression limits: {name!r}")
    if sum(i.file_size for i in infos) > MAX_TOTAL:
        raise ProfileError("ZIP uncompressed size exceeds limit")
    metadata = [i for i in infos if re.fullmatch(r"\d{8}_metadata\.csv", i.filename, re.I)]
    data = [i for i in infos if re.fullmatch(r"\d{8}\.csv", i.filename, re.I)]
    if len(data) != 1 or len(metadata) != 1 or data[0].filename[:8] != metadata[0].filename[:8]:
        raise ProfileError("Expected matching PID.csv and PID_MetaData.csv members")
    return data[0], metadata[0]


def records(archive, info, *, strict=True):
    with archive.open(info) as raw:
        with io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
            yield from csv.reader(text, delimiter=",", quotechar='"', strict=strict)


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def summarize_values(db, column):
    rows = db.execute(
        "SELECT value, n FROM counts WHERE col=? ORDER BY n DESC, value LIMIT ?",
        (column, MAX_DISTINCT_OUTPUT),
    ).fetchall()
    count = db.execute("SELECT COUNT(*) FROM counts WHERE col=?", (column,)).fetchone()[0]
    return {
        "distinct_including_blank": count,
        "blank": db.execute(
            "SELECT COALESCE((SELECT n FROM counts WHERE col=? AND value=''),0)", (column,)
        ).fetchone()[0],
        "top_values": dict(rows),
        "values_truncated": count > MAX_DISTINCT_OUTPUT,
    }


def profile(path):
    path = Path(path)
    if path.stat().st_size > MAX_ARCHIVE:
        raise ProfileError("Archive exceeds size limit")
    csv.field_size_limit(MAX_FIELD)
    with (
        tempfile.TemporaryDirectory(prefix="statcan-profile-") as temp,
        zipfile.ZipFile(path) as archive,
    ):
        data, metadata = inspect_zip(archive)
        members = []
        for info in (data, metadata):
            with archive.open(info) as stream:
                bom = stream.read(3) == codecs.BOM_UTF8
            members.append(
                {
                    "name": info.filename,
                    "bytes": info.file_size,
                    "compressed_bytes": info.compress_size,
                    "zip_timestamp": list(info.date_time),
                    "utf8_bom": bom,
                }
            )
        meta_rows = 0
        meta_widths = Counter()
        meta_sections = []
        metadata_strict_error = None
        try:
            for _ in records(archive, metadata):
                pass
        except csv.Error as exc:
            metadata_strict_error = str(exc)
        for row in records(archive, metadata, strict=False):
            if len(row) > MAX_COLUMNS:
                raise ProfileError("Too many metadata columns")
            if sum(len(field) for field in row) > MAX_ROW:
                raise ProfileError("Metadata record exceeds size limit")
            meta_rows += 1
            meta_widths[str(len(row))] += 1
            if row and row[0] in {
                "Cube Title",
                "Dimension ID",
                "Symbol",
                "Symbol Legend",
                "Survey Code",
                "Note ID",
            }:
                meta_sections.append({"row": meta_rows, "header": row})
                if len(meta_sections) > 1000:
                    raise ProfileError("Too many metadata sections")
        db = sqlite3.connect(str(Path(temp) / "profile.sqlite3"))
        db.executescript("""
            CREATE TABLE counts (col TEXT, value TEXT, n INTEGER,
                PRIMARY KEY(col,value)) WITHOUT ROWID;
            CREATE TABLE rows (row TEXT PRIMARY KEY, n INTEGER) WITHOUT ROWID;
            CREATE TABLE observations (vector TEXT, coordinate TEXT, period TEXT, dimensions TEXT,
                unit TEXT, scalar TEXT, decimals TEXT, value TEXT, status TEXT, symbol TEXT,
                terminated TEXT);
        """)
        reader = records(archive, data)
        header = next(reader, None)
        if not header or len(header) > MAX_COLUMNS or len(set(header)) != len(header):
            raise ProfileError("Invalid or duplicate data header")
        missing = REQUIRED.difference(header)
        if missing:
            raise ProfileError(f"Missing required columns: {sorted(missing)}")
        total = zero = negative = missing_numeric = decimal_failures = 0
        periods = Counter()
        numeric = {}
        samples = []
        for row in reader:
            total += 1
            if len(row) != len(header):
                raise ProfileError(
                    f"Data record {total}: expected {len(header)} fields, got {len(row)}"
                )
            if sum(len(field) for field in row) > MAX_ROW:
                raise ProfileError(f"Data record {total}: exceeds size limit")
            item = dict(zip(header, row, strict=True))
            if len(samples) < 3:
                samples.append(item)
            periods["annual_yyyy" if re.fullmatch(r"\d{4}", item["REF_DATE"]) else "other"] += 1
            db.execute(
                "INSERT INTO rows VALUES (?,1) ON CONFLICT(row) DO UPDATE SET n=n+1",
                (json.dumps(row, ensure_ascii=False, separators=(",", ":")),),
            )
            db.executemany(
                "INSERT INTO counts VALUES (?,?,1) ON CONFLICT(col,value) DO UPDATE SET n=n+1",
                ((key, value) for key, value in item.items()),
            )
            db.execute(
                "INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    item["VECTOR"],
                    item["COORDINATE"],
                    item["REF_DATE"],
                    json.dumps(
                        [
                            item["GEO"],
                            item["DGUID"],
                            item["Harvest disposition"],
                            item["Type of crop"],
                        ],
                        ensure_ascii=False,
                    ),
                    json.dumps([item["UOM"], item["UOM_ID"]]),
                    json.dumps([item["SCALAR_FACTOR"], item["SCALAR_ID"]]),
                    item["DECIMALS"],
                    item["VALUE"],
                    item["STATUS"],
                    item["SYMBOL"],
                    item["TERMINATED"],
                ),
            )
            value = item["VALUE"]
            if not value:
                missing_numeric += 1
                continue
            try:
                number = Decimal(value)
                if not number.is_finite():
                    raise InvalidOperation
            except InvalidOperation:
                decimal_failures += 1
                continue
            zero += number == 0
            negative += number < 0
            group = json.dumps(
                [
                    item["Harvest disposition"],
                    item["UOM"],
                    item["UOM_ID"],
                    item["SCALAR_FACTOR"],
                    item["SCALAR_ID"],
                ],
                ensure_ascii=False,
            )
            if len(group) > 4096:
                raise ProfileError("Measure/unit combination exceeds size limit")
            if group not in numeric:
                numeric[group] = {
                    "count": 0,
                    "min": number,
                    "max": number,
                    "max_decimal_places": 0,
                    "published_decimals": set(),
                }
            if len(numeric) > 10000:
                raise ProfileError("Too many measure/unit combinations")
            group_stats = numeric[group]
            group_stats["count"] += 1
            group_stats["min"] = min(group_stats["min"], number)
            group_stats["max"] = max(group_stats["max"], number)
            group_stats["max_decimal_places"] = max(
                group_stats["max_decimal_places"], max(0, -number.as_tuple().exponent)
            )
            group_stats["published_decimals"].add(item["DECIMALS"])
            if len(group_stats["published_decimals"]) > 100:
                raise ProfileError("Too many decimal precision variants")
        db.commit()
        db.execute("CREATE INDEX obs_vector ON observations(vector, period)")
        db.execute("CREATE INDEX obs_coordinate ON observations(coordinate, period)")

        def scalar(query):
            return db.execute(query).fetchone()[0]

        def duplicates(field):
            return {
                "duplicate_keys": scalar(
                    f"SELECT COUNT(*) FROM (SELECT {field},period FROM observations WHERE {field}<>'' GROUP BY {field},period HAVING COUNT(*)>1)"  # noqa: E501
                ),
                "excess_rows": scalar(
                    f"SELECT COALESCE(SUM(n-1),0) FROM (SELECT COUNT(*) n FROM observations WHERE {field}<>'' GROUP BY {field},period HAVING n>1)"  # noqa: E501
                ),
                "conflicting_keys": scalar(
                    f"SELECT COUNT(*) FROM (SELECT {field},period FROM observations WHERE {field}<>'' GROUP BY {field},period HAVING COUNT(DISTINCT json_array(value,status,symbol,terminated,unit,scalar,decimals,dimensions))>1)"  # noqa: E501
                ),
            }

        keys = {
            "vector_period": duplicates("vector"),
            "coordinate_period": duplicates("coordinate"),
            "vectors_with_multiple_coordinates": scalar(
                "SELECT COUNT(*) FROM (SELECT vector FROM observations WHERE vector<>'' GROUP BY vector HAVING COUNT(DISTINCT coordinate)>1)"  # noqa: E501
            ),
            "coordinates_with_multiple_vectors": scalar(
                "SELECT COUNT(*) FROM (SELECT coordinate FROM observations WHERE coordinate<>'' GROUP BY coordinate HAVING COUNT(DISTINCT vector)>1)"  # noqa: E501
            ),
            "vectors_with_multiple_dimensions": scalar(
                "SELECT COUNT(*) FROM (SELECT vector FROM observations WHERE vector<>'' GROUP BY vector HAVING COUNT(DISTINCT dimensions)>1)"  # noqa: E501
            ),
            "vectors_with_multiple_units": scalar(
                "SELECT COUNT(*) FROM (SELECT vector FROM observations WHERE vector<>'' GROUP BY vector HAVING COUNT(DISTINCT unit)>1)"  # noqa: E501
            ),
            "vectors_with_multiple_scalars": scalar(
                "SELECT COUNT(*) FROM (SELECT vector FROM observations WHERE vector<>'' GROUP BY vector HAVING COUNT(DISTINCT scalar)>1)"  # noqa: E501
            ),
            "vectors_with_multiple_decimals": scalar(
                "SELECT COUNT(*) FROM (SELECT vector FROM observations WHERE vector<>'' GROUP BY vector HAVING COUNT(DISTINCT decimals)>1)"  # noqa: E501
            ),
        }
        numeric_output = [
            {
                "measure_unit_scale": json.loads(key),
                "count": v["count"],
                "min": str(v["min"]),
                "max": str(v["max"]),
                "max_decimal_places": v["max_decimal_places"],
                "published_decimals": sorted(v["published_decimals"]),
            }
            for key, v in sorted(numeric.items())
        ]
        return {
            "archive": {
                "size_bytes": path.stat().st_size,
                "sha256": file_hash(path),
                "integrity": "passed (both members read to EOF)",
                "members": members,
                "encoding": "UTF-8 (strict)",
                "delimiter": ",",
                "quotechar": '"',
            },
            "metadata": {
                "records_including_blank": meta_rows,
                "strict_csv_error": metadata_strict_error,
                "metadata_parse_mode": "lenient" if metadata_strict_error else "strict",
                "row_width_counts": dict(sorted(meta_widths.items())),
                "detected_section_headers": meta_sections,
            },
            "data": {
                "header": header,
                "records": total,
                "exact_duplicate_excess_rows": scalar(
                    "SELECT COALESCE(SUM(n-1),0) FROM rows WHERE n>1"
                ),
                "columns": {col: summarize_values(db, col) for col in header},
                "period_formats": dict(periods),
                "period_min": scalar("SELECT MIN(period) FROM observations WHERE period<>''"),
                "period_max": scalar("SELECT MAX(period) FROM observations WHERE period<>''"),
                "status_symbol_value_counts": [
                    {"status": status, "symbol": symbol, "has_value": bool(has_value), "count": n}
                    for status, symbol, has_value, n in db.execute(
                        "SELECT status, symbol, value <> '', COUNT(*) FROM observations "
                        "GROUP BY status, symbol, value <> '' ORDER BY status, symbol, value <> ''"
                    )
                ],
                "numeric_blank": missing_numeric,
                "numeric_zero": zero,
                "numeric_negative": negative,
                "decimal_parse_failures": decimal_failures,
                "numeric_by_measure_unit_scale": numeric_output,
                "sample_records": samples,
                "identity": keys,
            },
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip_file", type=Path)
    parser.add_argument("--format", choices=("json", "human"), default="human")
    args = parser.parse_args()
    try:
        result = profile(args.zip_file)
    except (
        OSError,
        zipfile.BadZipFile,
        UnicodeError,
        csv.Error,
        ProfileError,
        sqlite3.Error,
    ) as exc:
        print(f"Profiling failed: {exc}", file=sys.stderr)
        return 1
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    else:
        print(f"Archive SHA-256: {result['archive']['sha256']}")
        print(f"Data records: {result['data']['records']:,}")
        print(f"Reference periods: {result['data']['period_min']}–{result['data']['period_max']}")
        print(f"Exact duplicate excess rows: {result['data']['exact_duplicate_excess_rows']}")
        print("Identity checks:", json.dumps(result["data"]["identity"], sort_keys=True))
        print("\nFull profile:")
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
