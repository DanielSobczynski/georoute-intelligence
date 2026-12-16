# TD-04 — Data quality and edge-case review

## Scope

The audit is read-only and uses a repeatable-read transaction for one snapshot. It compares the original MVP snapshot `94852227-18a3-4a53-a532-125ce034d984` with the established counts, checks geometry validity/SRID, finite positive edge weights, referential integrity and consistency of network associations. Other snapshots are checked for integrity, not forced to match historical counts. The tolerance comparison allows 0.011 m for centimetre rounding of ETL distances; it does not independently recompute nearest-node distances. The competitor view check compares counts, not real-world business identities.

## Existing evidence (before TD-04 execution)

| Indicator | Baseline |
|---|---:|
| Road nodes | 21,467 |
| Directed edges | 47,886 |
| Demand points / matched | 33,657 / 29,007 |
| Population / matched | 1,162,391 / 1,117,747 |
| POI / matched | 11,073 / 10,664 |
| Fitness POI / matched | 131 / 129 |

The snapshot was previously reported as `validated_with_warnings`. The demand-point coverage target (90%) is not met; population (95%), POI (90%) and competitor (95%) targets were met. These are global coverage figures, not candidate-specific confidence intervals. The 44,644 unassociated residents and two unassociated fitness POI have unknown network travel costs and are excluded from accessibility counts, not interpreted as truly inaccessible. An accepted historical coverage warning does not establish accuracy of travel predictions. The new audit should not silently change its status or perform any repair.

## Cost diagnostics

Report the minimum, 5th percentile, median, 95th percentile and maximum directed-edge speed. Flag speeds greater than 140 km/h and absolute residuals greater than 1 second between stored cost and `length_m * 3.6 / speed_kph` for inspection, not automatic rejection. These are pragmatic review thresholds, not a road-specific speed limit test or an empirical accuracy criterion. Short edges, simplification and rounding can influence residuals. The audit does not establish that speeds are appropriate to road class, traffic conditions or junction delays. Follow the separate TD-03 reference-collection protocol before calibration.

## Reproduction

Run `python -m backend.examples.data_quality_audit` with the database running. An explicit `--snapshot-id UUID` can override the configured snapshot. The report is `data/processed/data_quality_audit.json`; a failed integrity check returns a nonzero exit code. The application database is never modified. The SQL has been prepared against the schema established in Sprint 3, not run against the author's actual database in this environment.

## Edge-case evidence

Earlier unit and live HTTP checks cover unreachable routes, same-node routes, directional reachability, partial edges, zero accessible population, unavailable competition, invalid coordinates, invalid weights and duplicate candidate IDs. The TD-05 local HTTP smoke script adds strict input checks (including unknown fields, booleans, blank names and candidate count), without requiring a new analytical request for every malformed case. Keep the actual local test reports with the deployment evidence. Visual isochrone generalisation, network-boundary effects, duplicate real-world OSM features and off-network access remain limitations. The user marked TD-01–03 complete in the project checklist; detailed E2E, performance and reference observations were not provided to the author of this document. Do not infer measured travel accuracy from this status.
