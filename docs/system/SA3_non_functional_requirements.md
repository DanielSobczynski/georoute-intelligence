# Non-Functional Requirements Specification

**Project:** GeoRoute Intelligence  
**Version:** 0.1  
**Status:** Draft  
**Reference:** SA-03

## 1. Performance

| ID | Requirement |
|---|---|
| NFR-001 | Point-to-point route calculation should complete within 2 seconds after network initialisation under the reference test conditions. |
| NFR-002 | A comparative accessibility assessment for up to five candidate locations should complete within 15 seconds under the reference test conditions. |

## 2. Reliability and correctness

| ID | Requirement |
|---|---|
| NFR-003 | Identical input parameters and dataset versions shall produce equivalent analytical results. |
| NFR-004 | The system shall validate input parameters and handle invalid requests without terminating the application. |
| NFR-005 | Missing or unavailable analytical data shall be explicitly identified in the results. |

## 3. Maintainability

| ID | Requirement |
|---|---|
| NFR-006 | Routing, spatial analytics, scoring and presentation logic shall have clearly separated responsibilities. |
| NFR-007 | The source code and analytical methodology shall be version-controlled and documented. |

## 4. Testability

| ID | Requirement |
|---|---|
| NFR-008 | Core routing and scoring logic shall be covered by automated tests, including edge cases. |
| NFR-009 | The system shall provide documented procedures for running and verifying the application. |

## 5. Interoperability

| ID | Requirement |
|---|---|
| NFR-010 | Communication between the frontend and backend shall use a documented HTTP API. |
| NFR-011 | Spatial API responses shall use documented coordinate reference systems and standard spatial data formats. |

## 6. Security

| ID | Requirement |
|---|---|
| NFR-012 | External input shall be validated before processing. |
| NFR-013 | Database credentials and other secrets shall not be stored in the public source code repository. |

## 7. Usability

| ID | Requirement |
|---|---|
| NFR-014 | Users shall be able to complete a basic location comparison without directly editing code or configuration files. |
| NFR-015 | Analytical results shall clearly identify the units, criteria and assumptions used. |

## 8. Deployability

| ID | Requirement |
|---|---|
| NFR-016 | The application shall have a reproducible installation and startup procedure with documented software dependencies. |

## 9. Data quality

| ID | Requirement |
|---|---|
| NFR-017 | Spatial datasets shall have documented sources, acquisition dates, coordinate reference systems and licensing conditions. |
| NFR-018 | Estimated travel times and proxy demand indicators shall be clearly distinguished from observed traffic and customer behaviour. |

## 10. Reference test conditions

Performance targets are preliminary design objectives rather than measured results.

Before acceptance testing, the reference environment shall be documented, including:

- Processor and available memory.
- Road network size.
- Dataset versions.
- Number of candidate locations.
- Travel time threshold.
- Network initialisation and cache state.

Initial performance testing assumes a single concurrent user and a preloaded Kraków road network.