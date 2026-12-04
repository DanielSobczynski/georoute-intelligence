# System Analysis & Design — GeoRoute Intelligence

**Project:** GeoRoute Intelligence  
**Scope:** MVP — service facility location assessment  
**Sprint:** 2 — System Analysis & Design  
**Status:** Design documentation — implementation and acceptance testing pending

## 1. Overview

GeoRoute Intelligence is a web-based geospatial decision support system designed to compare candidate locations using road network analysis, transport accessibility, potential demand and configurable multi-criteria scoring.

This directory documents the translation of business requirements into system requirements, behavioural models, software architecture, a spatial data model and a REST API contract. It provides the technical baseline for implementation and verification.

The initial business scenario is the selection of a service facility location in Kraków. The analytical model is designed to support future scenarios, including residential property comparison. The project is based on a hypothetical business case rather than a commissioned client engagement.

## 2. Documentation index

| ID | Deliverable | Description | Documentation and source files |
|---|---|---|---|
| SA-01 | System Context Diagram | Defines the system boundary, actors, external data sources and dependencies. | [Specification](system-context.md) · [PlantUML](diagrams/system-context.puml) |
| SA-02 | Functional Requirements | Defines the 23 functional requirements, functional areas and MVP priorities. | [Functional Requirements](functional-requirements.md) |
| SA-03 | Non-Functional Requirements | Defines the 18 quality requirements, including performance, reliability, security and maintainability. | [Non-Functional Requirements](non-functional-requirements.md) |
| SA-04 | UML Use Case Diagram | Models actor interactions, system use cases and include/extend relationships. | [PlantUML](diagrams/use-case.puml) |
| SA-05 | Use Case Specifications | Describes the use case register, main scenarios, alternative flows, exceptions and related requirements. | [Use Case Specifications](use-case-specifications.md) |
| SA-06 | UML Activity Diagram | Models the execution flow of the location assessment, including validation, candidate processing and ranking. | [PlantUML](diagrams/activity.puml) |
| SA-07 | UML Sequence Diagrams | Models component interactions for location assessment and point-to-point routing. | [Assessment](diagrams/sequence.puml) · [Routing](diagrams/sequence-routing.puml) |
| SA-08 | UML Component Diagram | Defines the modular architecture, component responsibilities and dependencies. | [Architecture](architecture.md) · [PlantUML](diagrams/component.puml) |
| SA-09 | Logical Data Model / ERD | Defines spatial entities, relationships, network representation and analytical methodology. | [Data Model](data-model.md) · [ERD](diagrams/data-model.puml) · [DBML](data-model.dbml) |
| SA-10 | REST API Specification | Defines endpoint contracts, request and response schemas, validation and error handling. | [API Guide](api/README.md) · [OpenAPI](api/openapi.yaml) |
| SA-11 | Requirements Traceability Matrix | Maps functional and non-functional requirements to implementation responsibilities and planned verification. | [Traceability Matrix](requirements-traceability.md) |
| SA-12 | Architecture Decision Records | Documents technical decisions, alternatives, rationale and consequences. | [ADR Directory](adr/) |

## 3. UML and data model diagrams

The editable diagram sources are maintained in PlantUML to support version control and reproducible rendering. The ERD also has a DBML representation for database modelling.

| Diagram | Model source | Rendered diagram* |
|---|---|---|
| System Context | [PUML](diagrams/system-context.puml) | [SVG](diagrams/system-context.svg) |
| Use Case | [PUML](diagrams/use-case.puml) | [SVG](diagrams/use-case.svg) |
| Activity — UC-05 | [PUML](diagrams/activity.puml) | [SVG](diagrams/activity.svg) |
| Sequence — UC-05 Location Assessment | [PUML](diagrams/sequence.puml) | [SVG](diagrams/sequence.svg) |
| Sequence — UC-04 Calculate Route | [PUML](diagrams/sequence-routing.puml) | [SVG](diagrams/sequence-routing.svg) |
| Component | [PUML](diagrams/component.puml) | [SVG](diagrams/component.svg) |
| Logical Data Model / ERD | [PUML](diagrams/data-model.puml) · [DBML](data-model.dbml) | [SVG](diagrams/data-model.svg) |

\* SVG links assume that the corresponding diagrams have been rendered and committed to the repository under these filenames.

## 4. System architecture

The proposed architecture follows a modular monolith approach. A browser-based WebGIS frontend communicates with a Python backend through a documented HTTP API. The backend separates application orchestration, network routing, spatial analytics, scoring and data access. PostgreSQL/PostGIS stores versioned spatial datasets, while the directed road network is loaded into memory for routing. An offline data pipeline prepares and validates source data.

![Component Diagram](diagrams/component.svg)

### Technology stack

| Layer | Technology |
|---|---|
| WebGIS frontend | HTML, CSS, JavaScript, Leaflet |
| REST API | Python, FastAPI, Pydantic |
| Routing and network analysis | NetworkX, OSMnx |
| Geospatial data processing | GeoPandas, Shapely |
| Spatial database | PostgreSQL, PostGIS |
| Deployment and testing | Docker Compose, Pytest |
| System modelling | UML, PlantUML, DBML |
| API specification | OpenAPI 3.0.3 |

See the [architecture specification](architecture.md) and [architecture decision records](adr/) for design details.

## 5. REST API

The proposed synchronous API exposes the following MVP endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Check application readiness. |
| GET | `/api/v1/datasets` | Retrieve dataset metadata and availability. |
| POST | `/api/v1/routes` | Calculate a point-to-point route. |
| POST | `/api/v1/assessments` | Assess and rank candidate locations. |

The [OpenAPI contract](api/openapi.yaml) is the authoritative proposed interface specification. See the [API guide](api/README.md) for additional details. These endpoints describe the intended interface, not a claim that the service is already operational.

## 6. Requirements traceability and verification

The design maintains stable identifiers across business requirements (BR), BPMN activities (TB), functional requirements (FR), non-functional requirements (NFR), use cases (UC), components and test cases (TC).

An example traceability chain:

`BO-03 → BR-002 → TB-06 → UC-10 → FR-010 → Routing Engine → TC-FR-010`

The [Requirements Traceability Matrix](requirements-traceability.md) contains verification entries for all 23 functional and 18 non-functional requirements. Verification is planned, conditional or deferred according to scope and priority; the presence of a test case does not indicate a successful test execution.

## 7. Architecture Decision Records

| ID | Decision |
|---|---|
| ADR-001 | [Technology Stack](adr/001-technology-stack.md) |
| ADR-002 | [Modular Monolith](adr/002-modular-monolith.md) |
| ADR-003 | [Network Routing](adr/003-network-routing.md) |
| ADR-004 | [Versioned Spatial Data](adr/004-versioned-data.md) |
| ADR-005 | [Scoring Methodology](adr/005-scoring-methodology.md) |
| ADR-006 | [API and MVP Boundaries](adr/006-api-and-mvp-boundaries.md) |

## 8. MVP assumptions and limitations

- Initial study area: Kraków and the surrounding road network required for coverage.
- Static driving network with estimated travel costs; no live traffic or full turn-restriction modelling is claimed.
- Inbound accessibility for service facilities, with outbound analysis supported by the proposed design.
- Population-based potential demand is a proxy rather than observed customer behaviour.
- Accessibility geometry is an approximate visual representation; demand is assessed using reachable network nodes.
- Configurable, relative location scoring supports decisions but does not predict profitability.
- Single-user demonstration environment; authentication and persistent assessment history are outside the initial scope.
- Competition analysis and result export are optional enhancements.
- Dataset selection, coverage and quality gates, licensing and performance targets require verification during implementation.

## 9. Related business analysis

The system design builds upon the following documents:

- [Project Brief](../business/project-brief.md)
- [Business Case](../business/business-case.md)
- [Stakeholder Analysis](../business/stakeholder-analysis.md)
- [Business Requirements](../business/business-requirements.md)
- [Requirements Elicitation](../business/elicitation-notes.md)
- [Business Process Models — AS-IS and TO-BE](../business/processes/README.md)
- [Gap Analysis](../business/gap-analysis.md)

## 10. Next phase — Implementation

The next phase translates the design into a working prototype through spatial data acquisition and validation, PostGIS schema implementation, development of the routing and scoring engines, FastAPI integration, WebGIS development, automated testing and deployment.

Design review, diagram rendering and API contract validation should be completed before treating this documentation as the implementation baseline. The documentation will be maintained alongside the source code as implementation decisions and test results become available.
