# Step 3: clean and map the incident data

## Re-run the preparation

From the project root:

```powershell
python scripts/prepare_dataset.py
```

Optional paths can be supplied with `--source` and `--output`. The script reads the original CSV and writes derived files under `data/processed/`; it does not modify the source. It uses Python's standard library only.

## Outputs

- `incidents_cleaned.csv`: all 17,312 source rows, normalized columns trimmed for surrounding whitespace, exact source text retained in `raw_*` columns, and added parsed fields, record IDs, duplicate-candidate flags, coordinate status, and quality flags.
- `duplicate_candidates.csv`: rows sharing a `Source` URL or an exact date/time/coordinate key. These are retained as candidates; no records are automatically removed.
- `coordinate_review.csv`: zero-coordinate and lower-accuracy records for review.
- `incidents_review.geojson`: valid nonzero coordinates inside the provisional Metro Manila bounding box, with incident attributes for GIS inspection.
- `coverage_summary.json`: date coverage, time/coordinate statuses, monthly counts, common cities/types, and limitations.

Open the GeoJSON in QGIS or another GIS and add a basemap for visual inspection. The GeoJSON itself is an inspection layer, not a road map or proof that points lie on roads.

## Cleaning and review rules

- Source headers are checked against the audited 13-column schema. Unexpected schemas fail fast.
- Text fields are trimmed but not transliterated or silently category-merged. The damaged Parañaque city spelling remains traceable and is flagged.
- Dates are parsed from the source month/day/year format and emitted as ISO dates. Invalid dates stop the run rather than being silently dropped.
- Times with AM/PM are normalized to 24-hour time. Bare clock strings from 01:00 through 12:59 are marked ambiguous because the source does not say AM or PM. Missing and unrecognized values remain blank in the normalized time field and receive statuses; the original `Time` text remains in the output.
- Numeric fields are parsed into added numeric columns. Missing or malformed values remain blank. Coordinate zeroes are flagged, not interpreted as valid Metro Manila positions.
- Coordinates are checked against a broad provisional WGS84 bbox (120.80-121.20 E, 14.30-14.85 N). Points outside it are flagged; points inside are still marked as needing visual review. No point is snapped to a road.
- `High_Accuracy = 0` is retained as a quality flag and included in the coordinate review output. No point is excluded based only on this flag.
- Duplicate checks use repeated source URL and exact source date/time/coordinate values. They are review indicators only; every source row remains in the cleaned table.
- All relevant incident types remain in the dataset whether or not `Involved` mentions a motorcycle.

## Snapshot from the current source

The pipeline retains all 17,312 rows. The source spans 2018-08-20 through 2020-12-27. Current quality categories include 55 zero-coordinate rows, 768 rows with `High_Accuracy = 0`, 122 missing times, 15 ambiguous bare 12-hour times, and 15 other nonblank times that could not be parsed. Duplicate candidate output contains 572 rows because a row may match either or both duplicate checks.

Monthly counts show a pronounced reporting gap: the source has 292 rows in March 2020, 11 in April, 75 in May, 69 in June, and no rows for July or August before reports resume in September. This gap should be treated as a data-coverage change, not evidence that incidents stopped occurring.

## Road-network status and remaining work

No road network is included in the workspace, so this implementation does not perform road-segment matching. Obtain and document a routable network source, its license, date, coordinate reference system, and coverage before matching. Then sample-match points to plausible roads, preserve unmatched/ambiguous cases, and review matches around intersections and parallel roads. The resulting incident counts describe MMDA reports, not a validated rider crash-risk score.
