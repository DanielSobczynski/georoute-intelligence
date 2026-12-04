# System Architecture and Interaction Design

**Project:** GeoRoute Intelligence | **References:** SA-07, SA-08 | **Status:** Proposed design v0.2

## Sequence models

- [UC-05 — Run location assessment](diagrams/sequence.puml): synchronous assessment, input validation, candidate loop, market indicators, ranking and error handling.
- [UC-04 — Calculate route](diagrams/sequence-routing.puml): standalone point-to-point routing.
- [Component diagram](diagrams/component.puml): logical module dependencies.

## Component responsibilities

| Component | Responsibility | Main interface |
|---|---|---|
| WebGIS Frontend | Map interaction, candidates, parameters, result display, optional client-side export | HTTP JSON / GeoJSON |
| REST API | Request/response contracts, validation and error mapping | `/api/v1` |
| Assessment Service | Orchestrate candidates, stop on failure, assemble response | `run_assessment(request)` |
| Routing Engine | Load/cache graph, snap, shortest path, threshold reachability, approximate map geometry | `calculate_route`, `calculate_accessibility` |
| Market Analytics | Aggregate population proxies and optional competitors linked to reachable nodes | `calculate_indicators` |
| Scoring Engine | Normalisation, weighted scoring and deterministic ranking | `normalise_and_rank` |
| Spatial Repository | Read graph, snapshot metadata and analytical records | Repository methods |
| Data Pipeline | Offline acquisition, transformation, validation, versioned import | CLI / SQL |
| PostGIS | Persistent spatial source datasets and provenance | SQL |

## Runtime and data lifecycle

One browser frontend and one modular Python backend communicate through a documented API. PostgreSQL/PostGIS is a separate database service. Docker Compose is the intended local deployment; public hosting remains a separate implementation task. Serve the static frontend through the same HTTP origin in the MVP to simplify deployment. The browser requests basemap tiles directly from a provider; a provider and compliant terms must be chosen before publication.

The offline pipeline imports a buffered study network, population data and optional competitors into an immutable snapshot. The application loads the active snapshot's directed graph into memory at startup. Readiness is false until required datasets and graph are loaded. Keep the active snapshot fixed for the process lifetime; activation of a new snapshot requires a restart. No live OSM download occurs in the request path.

Candidates, assessment configuration and results are transient. A request returns a complete result; previous assessment history is deferred (FR-022). Browser state supports comparison and optional CSV/GeoJSON export without database writes. POST is used for calculation requests with complex bodies; successful computation returns 200, not 201.

## Errors

- 422: request or candidate validation failure, unsupported criterion, snap outside tolerance, no route.
- 503: graph or required analytical data unavailable; coverage insufficient for a valid result.
- 500: unexpected internal error (generic client message, detailed server log).

A failed assessment never returns a partial ranking as a successful response. Same-node routes return zero network distance/time and a Point geometry. A separate snap distance is reported; off-network travel cost is not included.

## Reconciliation with earlier documents

Add Data Administrator to System Context; it interacts with the offline pipeline. Business Owner receives results outside the MVP interface. Data providers supply offline data, except the basemap service. UC-13 is an optional extension; FR-014 and FR-019 remain Should, FR-012 and FR-022 remain Could. In FR-010 direction includes inbound and outbound, but only driving is implemented initially; a dedicated residential profile is deferred. These models are proposed, not implementation evidence.
