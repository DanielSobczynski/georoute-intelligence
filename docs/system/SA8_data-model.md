# Logical Data Model and Analytical Methodology

**Reference:** SA-09 | **Status:** Proposed design v0.2

## 1. Logical ERD

[Editable PlantUML ERD](diagrams/data-model.puml) · [DBML model](data-model.dbml)

| Entity | Purpose | Key |
|---|---|---|
| dataset_snapshot | Immutable version and provenance of related spatial datasets | snapshot_id |
| road_node | Network vertices | snapshot_id, node_id |
| road_edge | Directed multigraph edges; parallel edges retained | snapshot_id, u, v, edge_key |
| demand_point | Representative point of a population source cell | snapshot_id, demand_id |
| competitor | Deduplicated competitor point (optional) | snapshot_id, competitor_id |

Both endpoints of a road_edge and all matched analytical points reference a node in the same snapshot. A null node_id means unmatched, not zero demand. Non-negative population; strictly positive length, speed and travel time for imported edges. Enforce valid geometry types and SRID; index geometries with GiST and node references with B-tree. Foreign keys and database constraints must be implemented and integration-tested in the next sprint. Snapshot metadata includes source URLs, dates, licenses, dataset versions, network parameters and quality report.

## 2. Spatial reference and routing cost

Persist and exchange coordinates in EPSG:4326; API coordinates are longitude, latitude. Use EPSG:2180 for local metric geometry and snap-distance calculations. The graph is directed and retains parallel edges. OSM-derived road direction is respected where represented; full turn restrictions, real traffic and vehicle-specific restrictions are not claimed. A documented default speed table fills missing speeds; travel time in seconds = length_m / (speed_kph / 3.6). No live traffic.

Routing uses Dijkstra on positive weights. For route geometry, resolve the exact minimum-cost parallel edge for each consecutive node pair with deterministic tie-breaking. Use a valid continuous line; same-node route returns a Point. A* is an optional enhancement and must use an admissible heuristic (e.g. straight-line distance / valid global maximum speed for fastest route).

## 3. Accessibility

For each candidate, snap to nearest node using a provisional maximum snap distance of 250 m. Reject points beyond tolerance. For inbound, traverse the reversed graph; for outbound, traverse the original directed graph. Use a cost cutoff in seconds to obtain shortest costs to reachable nodes. Use remaining budget for partial edges where represented; preserve direction and edge keys. Render approximate service-area geometry from reachable network (document the chosen buffering/hull method during implementation). It is a visual aid, not the basis for counting demand.

Demand and competitor records are pre-associated with nodes during the pipeline. Their access costs are approximated by node-to-node costs: off-network walking/driving access is not modelled. Population is a proxy, not predicted customers. Demand records are counted once per candidate if their matched node is reachable. A representative point is not a precise residential address. Competitor count uses the same rule and an explicitly documented business category filter (fitness facilities for the initial scenario). A population grid and competitor filter have yet to be verified against available sources.

The coverage area must include sufficient network beyond Kraków; check the analysis against the available dataset extent and flag/reject insufficient coverage rather than counting missing areas as zero. Unmatched records and missing cells are data-quality issues, not automatically inaccessible demand. Distinguish genuine zero demand from missing data. Establish a coverage/quality gate in the data sprint before enabling ranking. Store the quality report and expose limitations in metadata.

## 4. Scoring contract (v0.1)

| Criterion ID | Raw measure | Unit | Preference | Default weight |
|---|---|---|---|---:|
| accessible_population | Sum of reachable population weights | persons (estimate) | Higher | 60 |
| mean_travel_time | Population-weighted mean network time for reachable demand | seconds | Lower | 40 |
| competitor_count | Number of reachable competitors | count | Lower | 0 (optional) |

These weights and directions are proposed assumptions for the hypothetical fitness scenario, not validated stakeholder preferences. Competitor count may also signal demand; lower-is-better is only a simplified initial business rule. Mean time measures only reachable demand and can favour a small catchment; use coverage and time together and expose the raw values. If reachable population is genuinely zero, use the configured time cutoff as a disclosed penalty for scoring and report raw mean time as null. Do not apply this rule to missing data.

For each enabled criterion across all candidates, use min-max normalisation: benefit = 100*(x-min)/(max-min); cost = 100*(max-x)/(max-min). When all values are equal, assign 50 to all candidates. Weights must be finite, non-negative and sum to a positive number; normalise to sum 1. Omitted criteria have zero weight. Require accessible_population and/or mean_travel_time to have positive combined weight; competitor_count is accepted only when enabled and data available. Final score = sum(normalised_weight * criterion_score). Round scores to 6 decimal places for tie detection; display 2 decimals. Tied scores share competition rank (1,1,3), with candidate ID as stable secondary display order. Scores are relative to the compared alternatives and are not probabilities of success. Recompute all scores when candidate set or criteria change.

## 5. Transient domain objects

CandidateLocation (id, name, coordinates), AssessmentParameters (direction, threshold, weights), CandidateResult (raw indicators, scores, accessibility geometry, snap distance), AssessmentResult (ranked results, metadata) and RouteResult are API/domain models, not persistent tables. They may become persisted entities in a later release. The API contract is normative for their serialised shapes.

## 6. Open design items

Select and verify licensed population and basemap sources, document default road speed values, verify buffered study extent, define measurable data-quality gates and validate actual graph size and performance. No dataset has been downloaded or tested as part of this design package.
