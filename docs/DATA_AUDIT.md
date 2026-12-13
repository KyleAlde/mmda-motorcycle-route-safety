# MMDA traffic incident dataset: initial audit

## Source and method

- Workspace source file: `data/original/data_mmda_traffic_spatial.csv`
- The source file is kept unchanged. The audit script reads it and reports structural counts; it does not edit the dataset.
- Reproduce the audit from the repository root with `python scripts/audit_dataset.py`.
- Audit date: 2026-12-13.

## Snapshot findings

- **17,312 rows** and the expected 13 columns: `Date`, `Time`, `City`, `Location`, `Latitude`, `Longitude`, `High_Accuracy`, `Direction`, `Type`, `Lanes_Blocked`, `Involved`, `Tweet`, and `Source`.
- Dates parse from **2018-08-20 through 2020-12-27**. All dates parsed. Of the nonblank `Time` values, 61 do not match the expected `%I:%M %p` format (examples include `12:00` and `8:05PM`); these appear to need format normalization and review.
- Missing values are concentrated in fields needed for interpretation: `Time` 122; `City` 187; `Location` 23; `Direction` 857; `Type` 57; `Lanes_Blocked` 687; `Involved` 432. The other listed columns have no blank values.
- `High_Accuracy` has values 0 and 1: 768 rows are marked 0 and 16,544 are marked 1. Keep this as a quality flag while validating coordinates on a map.
- There are 16 duplicate `Source` groups (32 rows in those groups, 16 excess rows beyond one per source).
- There are 240 repeated date/time/latitude/longitude key groups (541 rows in those groups, 301 excess rows beyond one per key). This key is only a duplicate candidate: it does not prove that records describe the same event.
- After trimming surrounding whitespace, `Type` has 478 distinct nonblank values. `VEHICULAR ACCIDENT` is the most frequent value (11,781 rows); other labels include stalled vehicles, road works, and non-accident incidents. A reviewed incident taxonomy will be needed before modeling.
- City labels include a corrupted version of the Parañaque label (four rows, containing a Unicode replacement character), indicating an encoding/data corruption issue that needs review before category normalization.
- Coordinates are numeric in the source, but **55 rows have zero latitude or longitude**. Among coordinate pairs with neither value equal to zero, the range is latitude **14.499519-14.735495** and longitude **120.959766-121.119655**. These ranges do not confirm that each point is correct or on a road.

## Column inventory and initial handling notes

| Column | Initial audit / role | Notes for the next step |
|---|---|---|
| `Date` | Complete; 715 distinct dates | Parse as calendar date; derive weekday/month only when relevant. |
| `Time` | 122 missing; 1,428 distinct nonblank values; 61 nonblank values fail the initial format check | Normalize supported formats; retain missingness and unresolved values. Derive time-of-day features only from validated times. |
| `City` | 187 missing; 15 distinct nonblank strings after trimming | Review the corrupted Parañaque label and spelling/encoding before normalization; location may be more precise. |
| `Location` | 23 missing; 2,960 distinct nonblank values after trimming | Free text; useful for review, but standardize/map-match before use as a feature. |
| `Latitude`, `Longitude` | Complete numeric coordinates; 55 rows contain zero coordinates | Treat zero as a coordinate quality problem candidate; validate bounds, accuracy, outliers, and road alignment; consider map-matching. |
| `High_Accuracy` | Complete binary flag; 768 zeroes | Preserve as quality metadata; decide treatment after spatial inspection. |
| `Direction` | 857 missing; 9 distinct nonblank values after trimming | Normalize and validate relative to road direction; missing is meaningful. |
| `Type` | 57 missing; 478 distinct nonblank values after trimming | Inspect and group with a documented taxonomy; avoid high-cardinality raw labels initially. |
| `Lanes_Blocked` | 687 missing; five distinct nonblank values | Parse as numeric/categorical after checking observed values; do not invent missing counts. |
| `Involved` | 432 missing; 1,735 distinct nonblank values after trimming | Review text and matching rules before deriving motorcycle involvement. |
| `Tweet` | Complete, mostly record-specific text | Retain for provenance/manual audit; exclude from initial clustering features. |
| `Source` | Complete; 17,296 distinct values | Provenance key; inspect repeated values, but do not use as a model feature. |

## Interpretation and limitations

This is a historical record of reported incidents, not a complete census of road events. Incident frequency may reflect reporting practices, traffic volume, or coverage as well as underlying conditions. The file has no exposure denominator, injury severity, or routable road graph. Initial maps and clusters must therefore be described as patterns in **MMDA-reported incidents**, not as validated motorcycle safety scores.

The duplicate key checks are diagnostic only. Before deduplicating, inspect the candidate rows and source URLs to distinguish exact reposts, updates, and separate incidents. Likewise, review coordinate quality and text category normalization before excluding or consolidating records.
