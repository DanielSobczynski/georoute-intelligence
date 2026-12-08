# Geospatial Data Engineering — GeoRoute Intelligence

**Sprint:** 3 | **Baseline:** December 2026 | **Status:** Implemented; data quality accepted with a documented warning for the MVP (recommended disposition, subject to project owner confirmation).

## Objective

Prepare a reusable, versioned spatial dataset for the driving-accessibility and service-location assessment engine. The initial scenario is fitness-centre location comparison in Kraków. Additional POI categories support future use cases but do not constitute an implemented residential assessment feature.

## Deliverables

| ID | Deliverable | Evidence / implementation | Status |
|---|---|---|---|
| DE-01 | Developer environment | Python virtual environment, requirements, VS Code | Completed (reported) |
| DE-02 | Spatial database | Docker Compose, PostgreSQL/PostGIS, DBeaver | Completed (reported) |
| DE-03 | Database schema | `database/schema/001_initial_schema.sql`, `002_complete_schema.sql` | Completed (reported) |
| DE-04 | Study area | `01_prepare_study_area.py`; 326.43 km² city, 1,504.72 km² analytical extent | Completed |
| DE-05 | Road network | `02_download_road_network.py`; local PBF, directed graph | Completed |
| DE-06 | Population | `03_prepare_population.py`; 125 m census grid | Completed |
| DE-07 | POI | `04_download_poi.py`; local PBF | Completed |
| DE-08 | Network association | `05_network_association.py`; KD-tree | Completed |
| DE-09 | Data quality | `06_validate_data.py`; 18 integrity checks passed; one coverage warning | Completed with warning |
| DE-10 | PostGIS loading | `07_load_to_postgis.py`; transactional import | Completed (reported by project owner) |
| DE-11 | Documentation | This directory and associated ADRs/model updates | Delivered for repository review |

## Documentation index

| Document | Purpose |
|---|---|
| [Data sources](data-sources.md) | Provenance, formats, attribution and outstanding metadata |
| [ETL pipeline](etl-pipeline.md) | Reproduction instructions, transformation and loading sequence |
| [Data dictionary](data-dictionary.md) | Implemented schema, field definitions, relationships and files |
| [Data quality report](data-quality-report.md) | Observed metrics, acceptance recommendation and limitations |
| [Design alignment](design-alignment.md) | Changes to Sprint 2 and handover to Sprint 4 |
| [Local OSM extraction ADR](../system/adr/007-local-osm-data-extraction.md) | Move from public API to local PBF |
| [Population resolution ADR](../system/adr/008-population-grid-125m.md) | Reconstruct 125 m grid from census codes |
| [POI and snapping ADR](../system/adr/009-poi-model-and-network-association.md) | Generalised POI model and association policy |

## Dataset at a glance

| Metric | Observed value |
|---|---:|
| Study area / buffered extent | 326.43 / 1,504.72 km² |
| Road nodes / directed edges | 21,467 / 47,886 |
| Population demand points | 33,657 |
| Population represented | 1,162,391 |
| Population with matched node | 1,117,747 (96.16%) |
| Population coverage within Kraków | 99.28% |
| POI / fitness-centre records | 11,073 / 131 |
| Largest strongly connected component | 98.36% of nodes |

## Architecture

```mermaid
flowchart TD
    A[PRG city boundary] --> B[Study area and analytical extent]
    C[Geofabrik OSM PBF] --> D[Directed road network]
    C --> E[POI extraction]
    F[GUS census Excel tables] --> H[125 m grid and demand points]
    B --> D
    B --> E
    B --> H
    D --> I[Nearest-node association]
    E --> I
    H --> I
    I --> J[Quality checks and sensitivity analysis]
    J --> K{Integrity checks pass?}
    K -->|No| L[Reject import]
    K -->|Yes| M[Review coverage warnings]
    M --> N[(PostGIS versioned snapshot)]
    N --> O[Routing Engine - Sprint 4]
```

Data preparation and import have been run by the project owner. Reported counts and QA results are reproduced in these documents; no independent database connection, complete source files, exact snapshot UUID or import log were available to the documentation author. The current report does not certify route accuracy, API behaviour, deployment or business outcomes.

## Handover

Sprint 4 will reconstruct the graph from a selected PostGIS snapshot, implement shortest/fastest routes and directed accessibility, test reachability and handle coverage limitations explicitly. Preserve raw files and metadata; do not silently substitute zero for missing or unmatched demand.
