#!/usr/bin/env python3
"""Create cleaned, traceable MMDA incident data and spatial review artifacts."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

SOURCE_COLUMNS = [
    "Date", "Time", "City", "Location", "Latitude", "Longitude",
    "High_Accuracy", "Direction", "Type", "Lanes_Blocked", "Involved",
    "Tweet", "Source",
]
METRO_MANILA_BBOX = {"west": 120.80, "south": 14.30, "east": 121.20, "north": 14.85}


def clean_text(value: str | None) -> str:
    return (value or "").strip()


def parse_date(value: str) -> str:
    return datetime.strptime(value, "%m/%d/%Y").date().isoformat()


def parse_time(value: str) -> tuple[str, str]:
    """Return ISO time and parse status; preserve ambiguous bare 12:00."""
    value = clean_text(value)
    if not value:
        return "", "missing"
    formats = ("%I:%M %p", "%I:%M%p", "%H:%M", "%I:%M %p")
    for fmt in formats:
        try:
            parsed = datetime.strptime(value.upper(), fmt)
            if fmt == "%H:%M" and 1 <= parsed.hour <= 12:
                return "", "ambiguous_bare_12_hour_time"
            return parsed.strftime("%H:%M:%S"), "parsed"
        except ValueError:
            continue
    return "", "unparsed"


def parse_float(value: str) -> float | None:
    try:
        return float(value) if clean_text(value) else None
    except ValueError:
        return None


def run(source: Path, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != SOURCE_COLUMNS:
            raise ValueError(f"Unexpected columns: {reader.fieldnames!r}")
        raw_rows = list(reader)

    source_counts = Counter(clean_text(row.get("Source")) for row in raw_rows)
    spatial_counts = Counter(
        (clean_text(row.get("Date")), clean_text(row.get("Time")),
         clean_text(row.get("Latitude")), clean_text(row.get("Longitude")))
        for row in raw_rows
    )

    cleaned = []
    geo_features = []
    review_candidates = []
    time_counts = Counter()
    coordinate_counts = Counter()
    city_counts = Counter()
    type_counts = Counter()
    date_counts = Counter()

    for index, raw in enumerate(raw_rows, start=2):
        row = {key: clean_text(raw.get(key)) for key in SOURCE_COLUMNS}
        raw_values = {f"raw_{key}": raw.get(key, "") for key in SOURCE_COLUMNS}
        date_iso = parse_date(row["Date"])
        time_iso, time_status = parse_time(row["Time"])
        lat, lon = parse_float(row["Latitude"]), parse_float(row["Longitude"])
        accuracy = parse_float(row["High_Accuracy"])
        lanes = parse_float(row["Lanes_Blocked"])

        flags = []
        if time_status != "parsed":
            flags.append(f"time_{time_status}")
        if lat is None or lon is None:
            coordinate_status = "invalid_or_missing"
            flags.append("coordinate_invalid_or_missing")
        elif lat == 0 or lon == 0:
            coordinate_status = "zero_coordinate"
            flags.append("coordinate_zero")
        elif not (METRO_MANILA_BBOX["south"] <= lat <= METRO_MANILA_BBOX["north"]
                  and METRO_MANILA_BBOX["west"] <= lon <= METRO_MANILA_BBOX["east"]):
            coordinate_status = "outside_provisional_bbox"
            flags.append("coordinate_outside_provisional_bbox")
        else:
            coordinate_status = "inside_provisional_bbox_needs_visual_review"
        if accuracy == 0:
            flags.append("low_accuracy_flag")
        if row["City"].count("\ufffd"):
            flags.append("city_contains_replacement_character")

        source_key = row["Source"]
        spatial_key = (row["Date"], row["Time"], row["Latitude"], row["Longitude"])
        source_dup = source_counts[source_key] > 1
        spatial_dup = spatial_counts[spatial_key] > 1
        if source_dup:
            flags.append("duplicate_source_candidate")
        if spatial_dup:
            flags.append("duplicate_time_coordinate_candidate")

        record = {
            "record_id": f"csv_row_{index}",
            **row,
            **raw_values,
            "date_iso": date_iso,
            "time_24h": time_iso,
            "time_parse_status": time_status,
            "latitude_numeric": "" if lat is None else lat,
            "longitude_numeric": "" if lon is None else lon,
            "lanes_blocked_numeric": "" if lanes is None else lanes,
            "high_accuracy_numeric": "" if accuracy is None else accuracy,
            "coordinate_status": coordinate_status,
            "duplicate_source_candidate": str(source_dup).lower(),
            "duplicate_time_coordinate_candidate": str(spatial_dup).lower(),
            "quality_flags": ";".join(flags),
        }
        cleaned.append(record)
        time_counts[time_status] += 1
        coordinate_counts[coordinate_status] += 1
        if row["City"]:
            city_counts[row["City"]] += 1
        if row["Type"]:
            type_counts[row["Type"]] += 1
        date_counts[date_iso[:7]] += 1

        if source_dup or spatial_dup:
            review_candidates.append({
                "record_id": record["record_id"], "Date": row["Date"], "Time": row["Time"],
                "Latitude": row["Latitude"], "Longitude": row["Longitude"],
                "Source": row["Source"], "duplicate_source_candidate": str(source_dup).lower(),
                "duplicate_time_coordinate_candidate": str(spatial_dup).lower(),
                "Tweet": row["Tweet"],
            })

        if coordinate_status in ("zero_coordinate", "outside_provisional_bbox"):
            # Invalid points are retained in the review CSV, not emitted as GeoJSON geometry.
            continue
        if lat is not None and lon is not None:
            geo_features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "record_id": record["record_id"], "date": date_iso,
                    "time": time_iso, "type": row["Type"], "city": row["City"],
                    "location": row["Location"], "high_accuracy": accuracy,
                    "coordinate_status": coordinate_status,
                },
            })

    cleaned_fields = list(cleaned[0]) if cleaned else []
    write_csv(output / "incidents_cleaned.csv", cleaned, cleaned_fields)
    write_csv(output / "duplicate_candidates.csv", review_candidates,
              list(review_candidates[0]) if review_candidates else ["record_id"])
    write_csv(output / "coordinate_review.csv", [
        r for r in cleaned
        if r["coordinate_status"] != "inside_provisional_bbox_needs_visual_review"
        or r["high_accuracy_numeric"] == 0
    ], cleaned_fields)
    (output / "incidents_review.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": geo_features}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    summary = {
        "source_file": str(source), "records": len(cleaned),
        "date_range": [min(r["date_iso"] for r in cleaned), max(r["date_iso"] for r in cleaned)],
        "time_parse_status": dict(time_counts),
        "coordinate_status": dict(coordinate_counts),
        "duplicate_candidate_rows": len(review_candidates),
        "monthly_record_counts": dict(sorted(date_counts.items())),
        "top_cities": city_counts.most_common(20),
        "top_incident_types": type_counts.most_common(20),
        "provisional_bbox_wgs84": METRO_MANILA_BBOX,
        "limitations": [
            "The provisional bounding box is a broad screen, not proof of coordinate correctness.",
            "No road network was supplied; no road-segment matching was performed.",
            "Duplicate flags identify candidates only and do not remove records.",
            "All incident types are retained regardless of motorcycle involvement.",
        ],
    }
    (output / "coverage_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("data/original/data_mmda_traffic_spatial.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/processed"))
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
