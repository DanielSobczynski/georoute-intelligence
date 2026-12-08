# Sprint 2 → Sprint 3 Design Alignment

The following implementation changes supersede the corresponding assumptions in the Sprint 2 baseline. Preserve the earlier business requirements and scoring/API contract unless a separately reviewed change is necessary.

| Area | Original design | Sprint 3 implementation |
|---|---|---|
| Source acquisition | Overpass API / OSM | Shared local Geofabrik PBF, after server errors |
| Population resolution | Initially 250 m proposed | 125 m national tabular grid reconstructed in EPSG:3035 |
| Competition | Separate `competitor` table | General `poi` table plus filtered `competitor` view |
| Demand ID/type | Text ID, double population | BIGINT ID, integer population, unique source grid ID, source year |
| Road attributes | Optional highway field | Core length, speed, time and geometry only in database; additional tags in GraphML |
| Snap tolerance | Provisional 250 m | Retain 250 m after sensitivity analysis, with one coverage warning |
| Quality gate | To be defined | Integrity failures block import; coverage warnings require review |

## Files to reconcile

This package includes updated `docs/system/data-model.md`, `data-model.dbml`, and `diagrams/data-model.puml`, based on the earlier design package and the Sprint 3 SQL discussed in the conversation. Review against your current repository before replacing locally edited files. Re-render `diagrams/data-model.svg` from the updated PlantUML. Update the System README ADR index with ADR-007 through ADR-009 and add a link to `../data/README.md`. If architecture/context diagrams show Overpass as a mandatory service, change the acquisition source to Geofabrik/local PBF. No existing SVGs or architecture diagrams were overwritten.

## Traceability evidence

| Requirement | Evidence from Sprint 3 | Remaining verification |
|---|---|---|
| FR-020 | Seven-stage ETL, UUID snapshots, successful import reported | Clean checkout and repeated import, exact report binding |
| FR-008 | Offline demand and POI snapping at 250 m | Candidate snap/rejection and tie cases at runtime |
| FR-013 | Population grid, per-cell counts preserved | Reachable-node aggregation and zero/missing distinction |
| FR-014 | 131 fitness records in POI subset | Real-world deduplication and reachable count |
| FR-021 / NFR-015 / NFR-018 | Source/QA documentation and snapshot metadata | API/UI exposure and labelling |
| NFR-003 / NFR-007 | Snapshot strategy, repeatable scripts | Fixed versions, hashes, deterministic replay |
| NFR-005 | Unmatched nodes retained as NULL; QA warning recorded | Candidate-level failure/coverage policies |
| NFR-009 / NFR-016 | Runbook and local Docker setup | Clean environment and deployment smoke tests |
| NFR-011 | Storage and analytical CRS documented | API geometry/coordinate contract verification |
| NFR-013 | `.env` excluded by design | Repository secrets review |
| NFR-017 | Data source register | Actual acquisition dates, hashes and source terms |

Do not mark end-to-end FR/NFR acceptance tests as passed solely on the basis of ETL console output. The original RTM test cases remain planned until verified.

## Sprint 4 handover

1. Select one validated snapshot and reconstruct the directed MultiDiGraph from PostGIS.
2. Test graph equivalence against GraphML, including edge direction and parallel keys.
3. Implement candidate snapping, shortest/fastest path, inbound/outbound cutoff search and explicit no-path handling.
4. Determine partial-edge and service-area display geometry policies; count population by reachable nodes rather than polygon membership.
5. Implement boundary/coverage safeguards and disclose unmatched demand; keep competitor scoring optional until its data quality is reviewed.
6. Add routing tests before making performance or accuracy claims.
