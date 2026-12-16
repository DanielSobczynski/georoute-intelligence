# Requirements acceptance matrix

Derived from the original Sprint 2 traceability matrix. Original acceptance checks are retained; status refers only to the evidence available for this review. See [acceptance review](acceptance-review.md).

## Functional requirements

| Requirement | Test ID | Original acceptance check | Review status | Evidence / remaining check |
|---|---|---|---|---|
| FR-001 | TC-FR-001 | Map loads and supports pan/zoom | Observed | Study-area map screenshot; pan/zoom and final UI checklist owner-confirmed. |
| FR-002 | TC-FR-002 | Candidates, route and accessibility geometries render | Observed | Assessment and route screenshots. |
| FR-003 | TC-FR-003 | Layer visibility toggles without recomputation | Owner-confirmed | Frontend layer switcher and final UI checklist; inspect browser report. |
| FR-004 | TC-FR-004 | Add candidate by map click with unique ID | Owner-confirmed | FE-04–06 UI confirmation; inspect browser scenario. |
| FR-005 | TC-FR-005 | Edit and remove candidates | Owner-confirmed | Frontend final checklist and candidate coordinates changed. |
| FR-006 | TC-FR-006 | Set cutoff and weights; new request uses changes | Observed | Different-weight API rankings; UI settings visible. |
| FR-007 | TC-FR-007 | Reject duplicate IDs, invalid weights, unavailable data | Partial | Duplicate IDs, invalid weights and cutoff live HTTP 422; unavailable-data test in package, review final suite. |
| FR-008 | TC-FR-008 | Snap valid point; reject beyond tolerance | Observed | Matched points and Warsaw rejection logged; unmatched test supplied. |
| FR-009 | TC-FR-009 | Known graph distinguishes shortest and fastest path; no path handled | Observed | Two route modes and regression HTTP outputs; no-route unit check in package. |
| FR-010 | TC-FR-010 | Directed graph cutoff includes exact boundary; inbound/outbound differ; partial edge policy | Observed | Nested node sets and direction cost checks passed; partial-edge tests supplied. |
| FR-011 | TC-FR-011 | Valid approximate geometry; documented empty-edge fallback | Partial | Rendered polygons and valid geometries in engine benchmark; API same-node/empty-edge fallback tests supplied. |
| FR-012 | TC-FR-012 | Alternative profile selects distinct network/cost model | Deferred | Driving only. |
| FR-013 | TC-FR-013 | Sum unique reachable demand; missing data fails explicitly | Observed | Population aggregation and weighted travel time checks passed; missing-data unit check supplied. |
| FR-014 | TC-FR-014 | Count unique eligible reachable competitors | Observed | Competitor regression checks passed; unique records, not guaranteed unique businesses. |
| FR-015 | TC-FR-015 | Benefit/cost normalisation and equal-valued criteria | Partial | Both ranking scenarios observed; equal-value rule covered by scoring tests; final log required. |
| FR-016 | TC-FR-016 | Known weighted score, normalised weights, zero weight excluded | Observed | Two weight sets and live regression checks. |
| FR-017 | TC-FR-017 | Descending scores, shared tied ranks, stable ordering | Partial | Descending rank observed; tie rule covered by supplied unit tests. |
| FR-018 | TC-FR-018 | Show raw indicators and scores for all candidates | Observed | Actual ranking screenshot with raw indicators. |
| FR-019 | TC-FR-019 | CSV/GeoJSON export matches displayed results | Owner-confirmed | FE-10 and final UI checklist; inspect exported files and E2E report. |
| FR-020 | TC-FR-020 | Repeatable import creates valid versioned dataset | Partial | Imported snapshot demonstrated; clean import/recovery report not supplied. |
| FR-021 | TC-FR-021 | Metadata lists sources, version, assumptions and parameters | Observed | API/UI metadata and explicit warnings; incomplete provenance retained. |
| FR-022 | TC-FR-022 | Save/retrieve identical previous assessment | Deferred | No persistent history. |
| FR-023 | TC-FR-023 | Known errors return correct status and readable message | Observed | Five invalid live requests returned 422; UI error-path review local. |

## Non-functional requirements

| Requirement | Test ID | Original verification | Review status | Evidence / remaining check |
|---|---|---|---|---|
| NFR-001 | TC-NFR-001 | Route <= 2 s after graph initialisation under documented conditions | Observed | 40 engine routes max 100.910 ms; two live routes ~31 ms. Final HTTP batch report to review. |
| NFR-002 | TC-NFR-002 | Five-candidate assessment <= 15 s under documented conditions | Partial | Engine 11.431 s / 9.162 s for five; final five-candidate HTTP report owner-confirmed but not supplied. |
| NFR-003 | TC-NFR-003 | Repeat request on same snapshot gives equivalent results excluding correlation IDs | Observed | Live numerical regressions and repeated assessment data; final repeated-run benchmark report to review. |
| NFR-004 | TC-NFR-004 | Malformed requests do not terminate app | Observed | Invalid HTTP requests rejected; subsequent checks passed. |
| NFR-005 | TC-NFR-005 | Missing analytical data explicitly identified; no valid partial ranking | Partial | Coverage warnings visible; unavailable-data and atomicity tests supplied; final logs to review. |
| NFR-006 | TC-NFR-006 | Routing, analytics, scoring, UI have separated responsibilities | Observed | Modular package and service code reviewed; local changes not independently inspected. |
| NFR-007 | TC-NFR-007 | Source/methodology versioned and documented | Partial | Snapshot UUID and methodology recorded; incomplete source metadata. |
| NFR-008 | TC-NFR-008 | Automated routing and scoring tests include edge cases | Partial | 118 tests passed in earlier full suite; final regression log not supplied. |
| NFR-009 | TC-NFR-009 | Clean checkout can follow documented run/test instructions | Owner-confirmed | TD-09 marked complete; inspect restore report and instructions on clean checkout. |
| NFR-010 | TC-NFR-010 | HTTP endpoints conform to documented contract | Observed | 4 aligned operations and 12 live HTTP checks. |
| NFR-011 | TC-NFR-011 | Coordinates use documented CRS and geometry schema | Observed | Geometry contract validated in live checks; QGIS export inspection owner-confirmed. |
| NFR-012 | TC-NFR-012 | Reject malformed/out-of-range external inputs | Observed | Live invalid input cases return 422; broader security report to review. |
| NFR-013 | TC-NFR-013 | No secrets in public source; environment variables documented | Owner-confirmed | TD-05 marked complete; inspect git/dependency reports and history before publication. |
| NFR-014 | TC-NFR-014 | Complete comparison without editing configuration/code | Observed | Browser assessment and routing screenshots; owner confirmed UI acceptance. |
| NFR-015 | TC-NFR-015 | UI identifies units, criteria and assumptions | Observed | Units, static model, weights and warnings visible in browser. |
| NFR-016 | TC-NFR-016 | Reproducible installation/startup | Owner-confirmed | TD-06–09 marked complete; review image and isolated restore reports. |
| NFR-017 | TC-NFR-017 | Dataset metadata includes acquisition date, source, CRS, licence | Partial | Source and CRS documented, dates/licence/edition missing; explicit warnings. |
| NFR-018 | TC-NFR-018 | Static time and population proxy clearly labelled | Observed | Static model labelled in UI; methodology documents proxy and limitations. |

Business coverage retains BR-009 (history), BR-010 (multimode), BR-011 (named profiles) as deferred and BR-012 (real-time traffic) as excluded. BR-001–008 are implemented within the stated scenario and limitations; see the original business mapping.
