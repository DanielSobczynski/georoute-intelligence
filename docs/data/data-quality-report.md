# Data Quality Report — Kraków MVP Snapshot

**Reference:** DE-09 | **Run:** December 2026 | **Recommended disposition:** Accepted with warnings for MVP development; not production-certified.

## Evidence and scope

This report transcribes the project owner's ETL and validation console output and QGIS visual review. The generated JSON report is `data/reports/data_quality_report.json`. The original JSON and complete datasets were not supplied to the documentation author. Database loading was subsequently reported as completed. Values below refer to the processed dataset before import unless indicated otherwise.

## 1. Spatial coverage and population

| Measure | Observed value |
|---|---:|
| Kraków administrative area | 326.43 km² |
| Analytical extent (10 km buffer) | 1,504.72 km² |
| First workbook rows / bounding-box rows | 999,999 / 41,013 |
| Second workbook rows / bounding-box rows | 882,434 / 0 |
| Total input population records | 1,882,433 |
| Selected grid cells / demand points | 33,657 / 33,657 |
| Population represented in analytical extent | 1,162,391 |
| Population represented in Kraków (centroid selection) | 800,873 |
| Matched / unmatched population | 1,117,747 / 44,644 |

An earlier aggregate comparison used a census reference of 800,653 residents, a difference of +220 (+0.0275%). The reference value appears in a [Statistics Poland-hosted research presentation](https://dsp2023.stat.gov.pl/slides/sesja_f/f3_miedzinski.pdf#page=15) drawing on NSP 2021 data. This is a preliminary cross-check, not an independently confirmed primary-table reconciliation; confirm against the official municipality census table and matching population definition. Boundary dates and centroid allocation may explain discrepancies. The zero selected records in the second workbook is not by itself an error: all source rows were read, and the reported spatial distribution and city total are plausible. Source ordering and absent-cell semantics still need confirmation.

## 2. Road network

| Indicator | Result |
|---|---:|
| Nodes | 21,467 |
| Directed edges | 47,886 |
| Invalid edge costs | 0 |
| Weakly connected components | 99 |
| Largest WCC | 21,197 nodes (98.74%) |
| Strongly connected components | 165 |
| Largest SCC | 21,114 nodes (98.36%) |
| Population in largest WCC / total | 95.33% |
| Population in largest SCC / total | 95.18% |

All components remain in the graph. The largest SCC is mutually reachable under the represented graph direction, without implying reachability within a given travel-time cutoff or accounting for unmodelled restrictions. The engine must handle unreachable destinations.

## 3. Integrity checks

All 18 checks returned PASS:

| Group | Checks | Result |
|---|---|---|
| Graph (4) | Directed, multigraph, non-empty, valid positive finite travel costs | PASS |
| Demand (6) | Unique IDs, valid point geometry, CRS, valid node references, valid snap distances, consistent status | PASS |
| POI (6) | Unique IDs, valid point geometry, CRS, valid node references, valid snap distances, consistent status | PASS |
| Population (2) | Non-negative/non-null values, unchanged population per demand ID after snapping | PASS |

The validator did not independently test all road geometries, speed realism, turn restrictions, full boundary coverage, source completeness or real-world duplicate facilities. No route correctness or performance claim follows from these checks.

## 4. Network association at 250 m

| Metric | Demand points | POI |
|---|---:|---:|
| Total | 33,657 | 11,073 |
| Matched | 29,007 | 10,664 |
| Unmatched | 4,650 | 409 |
| Match rate | 86.18% | 96.31% |
| Mean nearest-node distance | 138.43 m | 78.33 m |
| Median | 105.59 m | 55.67 m |
| P95 | 368.10 m | 216.25 m |
| Maximum | 956.10 m | 1,060.45 m |

Distances describe all input points, including unmatched points. Population-weighted coverage is 96.16% for the analytical extent and 99.28% within Kraków. Average population per matched cell is 38.53; per unmatched cell it is 9.60. All population remains in the dataset, but unmatched demand cannot participate in node-based accessibility sums.

## 5. POI quality and coverage

POI extraction reported 0 geometry errors and 0 duplicate OSM IDs removed. This does not establish unique real-world facilities or complete coverage.

| Category | Total | Matched | Coverage |
|---|---:|---:|---:|
| bus_stop | 4,428 | 4,171 | 94.20% |
| playground | 1,793 | 1,748 | 97.49% |
| convenience | 1,229 | 1,213 | 98.70% |
| kindergarten | 514 | 508 | 98.83% |
| school | 503 | 500 | 99.40% |
| tram_stop | 413 | 406 | 98.31% |
| pharmacy | 378 | 372 | 98.41% |
| supermarket | 353 | 348 | 98.58% |
| park | 339 | 325 | 95.87% |
| doctors | 319 | 315 | 98.75% |
| swimming_pool | 209 | 183 | 87.56% |
| clinic | 198 | 195 | 98.48% |
| sports_centre | 176 | 163 | 92.61% |
| fitness_centre | 131 | 129 | 98.47% |
| childcare | 43 | 43 | 100.00% |
| hospital | 31 | 30 | 96.77% |
| station | 16 | 15 | 93.75% |

## 6. Sensitivity analysis

| Tolerance (m) | Demand match | Population coverage | POI match |
|---:|---:|---:|---:|
| 100 | 47.28% | 70.99% | 76.43% |
| 150 | 66.78% | 86.99% | 89.15% |
| 200 | 78.91% | 93.26% | 94.06% |
| 250 | 86.18% | 96.16% | 96.31% |
| 300 | 90.93% | 97.66% | 97.61% |
| 400 | 96.23% | 99.10% | 98.99% |
| 500 | 98.46% | 99.65% | 99.58% |

Retain 250 m as the MVP baseline: increasing to 300 m would improve population coverage by 1.50 percentage points but allow larger association offsets. Higher coverage alone is not proof of greater accessibility accuracy. Sensitivity uses stored rounded distances, so exact-boundary differences are possible.

## 7. Acceptance matrix

| Criterion | Proposed target | Result | Disposition |
|---|---:|---:|---|
| Integrity checks | All pass | 18/18 | PASS |
| Population coverage | ≥95% | 96.16% | PASS |
| Demand point match | ≥90% | 86.18% | WARNING |
| POI match | ≥90% | 96.31% | PASS |
| Fitness match | ≥95% | 98.47% | PASS |

Actual validator flags: `integrity_checks_passed = true`, `coverage_targets_met = false`. Do not rewrite these values. Recommended exception DQ-W01: retain the 250 m threshold, accept the 86.18% demand-cell match rate for the MVP because population-weighted coverage meets target and city coverage is 99.28%. Project owner should explicitly approve the exception. Unmatched counts remain visible; no claim that all excluded population is inaccessible.

## 8. Visual inspection

![QGIS visual check of unmatched demand points](evidence/unmatched-demand-qgis.webp)

*Project owner's QGIS screenshot: yellow unmatched points, road network and hatched Kraków boundary. Sources: Statistics Poland (NSP 2021), © OpenStreetMap contributors ([ODbL](https://www.openstreetmap.org/copyright)); boundary source intended as PRG/GUGiK.*

Unmatched points are visibly concentrated outside the city and along stretches of road; this is consistent with sparse nodes on long simplified edges, but does not prove the cause of each mismatch.

## 9. Limitations and actions

| ID | Limitation | Required action |
|---|---|---|
| DQ-W01 | 4,650 unmatched cells and 44,644 residents | Disclose coverage and review local bias; consider edge-based snapping later |
| DQ-W02 | 10 km buffer may truncate routes or catchments | Implement boundary adequacy check before enabling valid assessments; expand if needed |
| DQ-W03 | OSM-derived speeds are static estimates; turn restrictions not fully modelled | Document imputation and test representative routes; label estimates |
| DQ-W04 | Distinct OSM IDs can represent one facility; two fitness records unmatched | Validate/deduplicate competitors or disable optional criterion until adequate |
| DQ-W05 | Missing-cell semantics, disclosure and source versions not fully verified | Confirm metadata and sample geometry against official GUS grid |
| DQ-W06 | QA report not bound to exact file content | Add source/output hashes and dependency versions; restrict warning acceptance |
| DQ-W07 | Nearest-node ties, edge orientation and round-trip graph reconstruction not tested | Add targeted routing tests in Sprint 4 |

The dataset is suitable as the development baseline for Sprint 4, subject to the stated exception. Production readiness, candidate-level coverage gates and analytical accuracy remain open.
