# Requirements Traceability Matrix

**Reference:** SA-11 | **Status:** Planned verification; no tests executed.

IDs follow the earlier FR/NFR baseline. Abbreviated comma-separated IDs inherit their preceding prefix. A dash means no direct BPMN/use-case link, not an omitted requirement. All Must tests are planned; Should tests are conditional on implementation; Could tests are deferred.

## Functional requirements
| FR | BR | UC | BPMN | Component | Test ID | Acceptance check | Priority | Status |
|---|---|---|---|---|---|---|---|---|
| FR-001 | BR-007 | UC-01 | TB-09 | WebGIS | TC-FR-001 | Map loads and supports pan/zoom | Must | Planned |
| FR-002 | BR-007 | UC-01,04,06 | TB-09 | WebGIS | TC-FR-002 | Candidates, route and accessibility geometries render | Must | Planned |
| FR-003 | BR-007 | UC-01 | TB-09 | WebGIS | TC-FR-003 | Layer visibility toggles without recomputation | Should | Conditional |
| FR-004 | BR-001 | UC-02 | TB-02 | WebGIS | TC-FR-004 | Add candidate by map click with unique ID | Must | Planned |
| FR-005 | BR-001 | UC-02 | TB-02,15 | WebGIS | TC-FR-005 | Edit and remove candidates | Must | Planned |
| FR-006 | BR-006 | UC-03 | TB-03 | WebGIS / API | TC-FR-006 | Set cutoff and weights; new request uses changes | Must | Planned |
| FR-007 | BR-001,006 | UC-05,09 | TB-04,05,17 | API / Assessment | TC-FR-007 | Reject duplicate IDs, invalid weights, unavailable data | Must | Planned |
| FR-008 | BR-002 | UC-04,10 | TB-06 | Routing | TC-FR-008 | Snap valid point; reject beyond tolerance | Must | Planned |
| FR-009 | BR-002 | UC-04 | — | Routing | TC-FR-009 | Known graph distinguishes shortest and fastest path; no path handled | Must | Planned |
| FR-010 | BR-002 | UC-10 | TB-06 | Routing | TC-FR-010 | Directed graph cutoff includes exact boundary; inbound/outbound differ; partial edge policy | Must | Planned |
| FR-011 | BR-002 | UC-10 | TB-06 | Routing | TC-FR-011 | Valid approximate geometry; documented empty-edge fallback | Must | Planned |
| FR-012 | BR-010 | UC-04,10 | TB-06 | Routing | TC-FR-012 | Alternative profile selects distinct network/cost model | Could | Deferred |
| FR-013 | BR-003 | UC-11 | TB-07 | Analytics | TC-FR-013 | Sum unique reachable demand; missing data fails explicitly | Must | Planned |
| FR-014 | BR-004 | UC-13 | TB-07 | Analytics | TC-FR-014 | Count unique eligible reachable competitors | Should | Conditional |
| FR-015 | BR-005 | UC-12 | TB-08 | Scoring | TC-FR-015 | Benefit/cost normalisation and equal-valued criteria | Must | Planned |
| FR-016 | BR-005,006 | UC-12 | TB-08 | Scoring | TC-FR-016 | Known weighted score, normalised weights, zero weight excluded | Must | Planned |
| FR-017 | BR-005 | UC-06,12 | TB-08,09 | Scoring / WebGIS | TC-FR-017 | Descending scores, shared tied ranks, stable ordering | Must | Planned |
| FR-018 | BR-001,005 | UC-06 | TB-10 | WebGIS | TC-FR-018 | Show raw indicators and scores for all candidates | Must | Planned |
| FR-019 | BR-008 | UC-07 | — | WebGIS | TC-FR-019 | CSV/GeoJSON export matches displayed results | Should | Conditional |
| FR-020 | BR-002,003 | UC-08 | — | Pipeline / PostGIS | TC-FR-020 | Repeatable import creates valid versioned dataset | Must | Planned |
| FR-021 | BR-005,007 | UC-05,06 | TB-09,10 | API / WebGIS | TC-FR-021 | Metadata lists sources, version, assumptions and parameters | Must | Planned |
| FR-022 | BR-009 | — | — | Future persistence | TC-FR-022 | Save/retrieve identical previous assessment | Could | Deferred |
| FR-023 | BR-001,002,006 | UC-04,05,09 | TB-17 | API / WebGIS | TC-FR-023 | Known errors return correct status and readable message | Must | Planned |

## Non-functional requirements
| NFR | Area | Test ID | Verification | Type | Status |
|---|---|---|---|---|---|
| NFR-001 | Performance | TC-NFR-001 | Route <= 2 s after graph initialisation under documented conditions | Benchmark | Planned |
| NFR-002 | Performance | TC-NFR-002 | Five-candidate assessment <= 15 s under documented conditions | Benchmark | Planned |
| NFR-003 | Correctness | TC-NFR-003 | Repeat request on same snapshot gives equivalent results excluding correlation IDs | Integration | Planned |
| NFR-004 | Reliability | TC-NFR-004 | Malformed requests do not terminate app | API | Planned |
| NFR-005 | Data quality | TC-NFR-005 | Missing analytical data explicitly identified; no valid partial ranking | Integration | Planned |
| NFR-006 | Maintainability | TC-NFR-006 | Routing, analytics, scoring, UI have separated responsibilities | Review | Planned |
| NFR-007 | Maintainability | TC-NFR-007 | Source/methodology versioned and documented | Review | Planned |
| NFR-008 | Testability | TC-NFR-008 | Automated routing and scoring tests include edge cases | Unit | Planned |
| NFR-009 | Testability | TC-NFR-009 | Clean checkout can follow documented run/test instructions | Smoke | Planned |
| NFR-010 | Interoperability | TC-NFR-010 | HTTP endpoints conform to documented contract | Contract | Planned |
| NFR-011 | Interoperability | TC-NFR-011 | Coordinates use documented CRS and geometry schema | Contract | Planned |
| NFR-012 | Security | TC-NFR-012 | Reject malformed/out-of-range external inputs | API | Planned |
| NFR-013 | Security | TC-NFR-013 | No secrets in public source; environment variables documented | Review | Planned |
| NFR-014 | Usability | TC-NFR-014 | Complete comparison without editing configuration/code | Acceptance | Planned |
| NFR-015 | Usability | TC-NFR-015 | UI identifies units, criteria and assumptions | Acceptance | Planned |
| NFR-016 | Deployability | TC-NFR-016 | Reproducible installation/startup | Smoke | Planned |
| NFR-017 | Data quality | TC-NFR-017 | Dataset metadata includes acquisition date, source, CRS, licence | Review | Planned |
| NFR-018 | Data quality | TC-NFR-018 | Static time and population proxy clearly labelled | Acceptance | Planned |

## Business requirements coverage
| BR | Coverage | Status |
|---|---|---|
| BR-001 | FR-004–005,007,018 | MVP |
| BR-002 | FR-008–011 | MVP |
| BR-003 | FR-013,020 | MVP |
| BR-004 | FR-014, UC-13 | Should |
| BR-005 | FR-015–018,021 | MVP |
| BR-006 | FR-006,016 | MVP |
| BR-007 | FR-001–003,021 | MVP (layer toggle Should) |
| BR-008 | FR-019 | Should |
| BR-009 | FR-022 | Deferred |
| BR-010 | FR-012 | Deferred |
| BR-011 | Future named profiles; configurable direction/weights are groundwork | Deferred |
| BR-012 | Static costs only; NFR-018 | Excluded (Won’t) |

## Baseline reconciliation
UC-13 extends UC-11 only when competitor criterion is enabled. FR-012/022 are not promised for v1.0. Add Data Administrator to System Context. FR-009 is a standalone user goal not an explicit BPMN task. FR-020 is an offline maintenance activity. BR-011 is explicitly deferred, not silently mapped to a completed feature. Update FR-006 to mention direction, candidate and threshold limits; add route and analysis errors to acceptance criteria. No tests have passed yet.
