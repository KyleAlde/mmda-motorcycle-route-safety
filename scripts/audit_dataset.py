#!/usr/bin/env python3
"""Print a read-only structural audit of the MMDA incident CSV as JSON."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path


EXPECTED_COLUMNS = [
    "Date", "Time", "City", "Location", "Latitude", "Longitude",
    "High_Accuracy", "Direction", "Type", "Lanes_Blocked", "Involved",
    "Tweet", "Source",
]


def blank(value: str | None) -> bool:
    return value is None or not value.strip()


def parse_number(value: str, field: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {field} value: {value!r}") from exc


def audit(path: Path) -> dict:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = reader.fieldnames or []
        rows = list(reader)

    missing_by_column = {}
    unique_nonblank_by_column = {}
    for column in columns:
        values = [row.get(column) for row in rows]
        missing_by_column[column] = sum(blank(value) for value in values)
        unique_nonblank_by_column[column] = len(
            {value.strip() for value in values if not blank(value)}
        )

    dates = []
    invalid_dates = 0
    invalid_times = 0
    invalid_time_examples = Counter()
    for row in rows:
        try:
            dates.append(datetime.strptime(row["Date"].strip(), "%m/%d/%Y").date())
        except (KeyError, AttributeError, ValueError):
            invalid_dates += 1
        if not blank(row.get("Time")):
            try:
                datetime.strptime(row["Time"].strip(), "%I:%M %p")
            except ValueError:
                invalid_times += 1
                invalid_time_examples[row["Time"].strip()] += 1

    source_counts = Counter(
        row["Source"].strip() for row in rows if not blank(row.get("Source"))
    )
    event_key_counts = Counter(
        "|".join((row.get("Date", "").strip(), row.get("Time", "").strip(),
                  row.get("Latitude", "").strip(), row.get("Longitude", "").strip()))
        for row in rows
    )

    numeric = {}
    for field in ("Latitude", "Longitude", "Lanes_Blocked", "High_Accuracy"):
        valid = []
        invalid = 0
        for row in rows:
            value = row.get(field)
            if blank(value):
                continue
            try:
                valid.append(parse_number(value, field))
            except ValueError:
                invalid += 1
        numeric[field] = {
            "valid_count": len(valid),
            "invalid_count": invalid,
            "min": min(valid) if valid else None,
            "max": max(valid) if valid else None,
        }

    duplicate_sources = {key: count for key, count in source_counts.items() if count > 1}
    duplicate_event_keys = {key: count for key, count in event_key_counts.items() if count > 1}
    zero_coordinate_rows = sum(
        row.get("Latitude", "").strip() == "0" or row.get("Longitude", "").strip() == "0"
        for row in rows
    )
    nonzero_coordinate_pairs = [
        (float(row["Latitude"]), float(row["Longitude"]))
        for row in rows
        if row.get("Latitude", "").strip() not in ("", "0")
        and row.get("Longitude", "").strip() not in ("", "0")
    ]

    return {
        "file": str(path),
        "row_count": len(rows),
        "columns": columns,
        "expected_columns_match": columns == EXPECTED_COLUMNS,
        "missing_by_column": missing_by_column,
        "unique_nonblank_by_column": unique_nonblank_by_column,
        "date_min": min(dates).isoformat() if dates else None,
        "date_max": max(dates).isoformat() if dates else None,
        "invalid_dates": invalid_dates,
        "invalid_nonblank_times": invalid_times,
        "invalid_time_examples": dict(invalid_time_examples.most_common(10)),
        "numeric_fields": numeric,
        "rows_with_zero_latitude_or_longitude": zero_coordinate_rows,
        "nonzero_coordinate_pair_ranges": {
            "latitude_min": min((pair[0] for pair in nonzero_coordinate_pairs), default=None),
            "latitude_max": max((pair[0] for pair in nonzero_coordinate_pairs), default=None),
            "longitude_min": min((pair[1] for pair in nonzero_coordinate_pairs), default=None),
            "longitude_max": max((pair[1] for pair in nonzero_coordinate_pairs), default=None),
        },
        "duplicate_source_groups": len(duplicate_sources),
        "rows_in_duplicate_source_groups": sum(duplicate_sources.values()),
        "excess_rows_for_duplicate_sources": sum(count - 1 for count in duplicate_sources.values()),
        "duplicate_date_time_coordinate_groups": len(duplicate_event_keys),
        "rows_in_duplicate_date_time_coordinate_groups": sum(duplicate_event_keys.values()),
        "excess_rows_for_duplicate_date_time_coordinate_keys": sum(count - 1 for count in duplicate_event_keys.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv_path", nargs="?", type=Path,
        default=Path("data/original/data_mmda_traffic_spatial.csv"),
        help="Path to the source CSV (default: %(default)s)",
    )
    args = parser.parse_args()
    print(json.dumps(audit(args.csv_path), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
