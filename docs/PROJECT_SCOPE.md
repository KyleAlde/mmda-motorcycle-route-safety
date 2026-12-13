# Project scope: initial definition

## Working title

**Motorcycle Rider Safety in Metro Manila: Accident-Aware Route Recommendation Based on MMDA Traffic Incident Data Using Machine Learning**

## Initial research question

Can recurring spatial and temporal patterns in MMDA traffic incident reports be identified and used to compare routes by reported incident activity for an app designed for motorcycle riders?

## Initial unit of analysis

For the first analysis, one CSV row is an **incident report record**, not necessarily a unique real-world incident. After data quality review, records may be summarized by mapped road segment and time interval. A segment/time interval is the intended unit for later route-risk summaries, subject to obtaining and validating a routable road network.

## Intended model and app

The model will use the full set of relevant road incident reports, including incidents that do not involve a motorcycle. Collisions, stalled vehicles, and other reported road events can affect a rider's route through disruption or nearby traffic conditions. The app is intended for motorcycle riders; its route guidance will use incident patterns as one route-comparison signal, not as a complete measure of rider safety.

## What this dataset can support

- Describing the spatial and temporal distribution of incidents reported in the supplied MMDA dataset.
- Exploring unsupervised groupings or hotspots using incident location, time, and selected incident attributes.
- Testing whether general road incident reports can provide a transparent route penalty for a motorcycle-oriented app once reports are associated with road segments.

## What it cannot establish by itself

- Motorcycle crash probability, rider injury severity, or comparative safety: the file contains no exposure denominator (such as motorcycle trips or traffic volume), injury outcome, or verified crash-severity label. Using all incident types supports general incident-aware routing, but does not by itself establish motorcycle-specific risk.
- That a road or route with fewer reports is safer. Reporting coverage, traffic volume, road access, and other confounders are not represented adequately by incident counts alone.
- A usable route recommendation graph. The incident CSV does not provide a routable road network, turn restrictions, travel times, or complete road-segment identifiers.

## Initial scope decisions

1. Use all relevant incident types for the general road incident model, regardless of whether a motorcycle is listed as involved. Treat outputs as **reported incident activity** that can inform motorcycle-oriented route guidance, not absolute safety or crash risk.
2. Preserve the source CSV unchanged. Cleaning, deduplication, feature construction, and row exclusions must be recorded in derived data or code.
3. Treat repeated rows as candidates for review. Do not remove them solely because date, time, and coordinates match: repeated reports may refer to updates or separate events.
4. Treat motorcycle involvement as an optional secondary analysis: derive it from `Involved` only after inspecting the text and documenting a reproducible matching rule. Do not require motorcycle involvement for an incident to contribute to the route model.
5. Select features for a defined analysis question. Do not treat tweet text or source URLs as model features; retain them only for provenance and manual review.

## Initial milestones

1. Audit and document the supplied CSV.
2. Agree on rules for duplicate candidates, missing values, category normalization, and coordinate quality.
3. Clean and map the data, then review its spatial and temporal coverage.
4. Choose and document features for a baseline unsupervised analysis.
5. Assess what additional road-network and validation data are needed before route recommendations.
