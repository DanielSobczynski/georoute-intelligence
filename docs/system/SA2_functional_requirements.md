# Functional Requirements Specification

**Project:** GeoRoute Intelligence  
**Version:** 0.1  
**Status:** Draft  
**Reference:** SA-02

## 1. WebGIS — M01

| ID | Functional requirement | Priority |
|---|---|---|
| FR-001 | The system shall display an interactive map of the study area. | Must |
| FR-002 | The system shall display candidate locations, routes and accessibility areas as spatial layers. | Must |
| FR-003 | The system shall allow users to control the visibility of analytical map layers. | Should |

## 2. Candidate Management — M02

| ID | Functional requirement | Priority |
|---|---|---|
| FR-004 | The system shall allow users to add candidate locations by selecting coordinates on the map. | Must |
| FR-005 | The system shall allow users to edit and remove candidate locations. | Must |
| FR-006 | The system shall allow users to configure travel time thresholds and assessment criteria weights. | Must |
| FR-007 | The system shall validate candidate locations, assessment parameters and required data availability before executing an analysis. | Must |

## 3. Routing and Accessibility — M03

| ID | Functional requirement | Priority |
|---|---|---|
| FR-008 | The system shall associate candidate locations and routing destinations with valid road network elements. | Must |
| FR-009 | The system shall calculate shortest-distance and estimated fastest-travel-time routes between selected locations. | Must |
| FR-010 | The system shall identify road network elements reachable within a specified travel time threshold and direction. | Must |
| FR-011 | The system shall generate a geographical representation of network accessibility. | Must |
| FR-012 | The system could support multiple transportation profiles. | Could |

## 4. Market Analytics — M04

| ID | Functional requirement | Priority |
|---|---|---|
| FR-013 | The system shall estimate potential demand accessible from or to each candidate location according to the selected analysis direction. | Must |
| FR-014 | The system should calculate competitor indicators within the accessible market area. | Should |

## 5. Location Scoring — M05

| ID | Functional requirement | Priority |
|---|---|---|
| FR-015 | The system shall normalise assessment indicators according to a documented scoring methodology. | Must |
| FR-016 | The system shall calculate weighted scores using user-defined assessment criteria weights. | Must |
| FR-017 | The system shall rank candidate locations and present their individual criterion scores. | Must |
| FR-018 | The system shall present comparative assessment indicators for all candidate locations. | Must |

## 6. Data and Reporting — M06

| ID | Functional requirement | Priority |
|---|---|---|
| FR-019 | The system should allow users to export assessment results in CSV or GeoJSON format. | Should |
| FR-020 | The system shall support preparation and loading of spatial datasets required for analysis. | Must |
| FR-021 | The system shall expose the data sources, assumptions and parameters associated with assessment results. | Must |
| FR-022 | The system could support persistence and retrieval of previous assessments. | Could |
| FR-023 | The system shall provide meaningful error messages when an assessment cannot be completed. | Must |

## 7. MVP constraints

- Static road network and travel time model.
- Initial transportation profile: driving.
- Minimum of two candidate locations per comparative assessment.
- No real-time traffic information.
- No user authentication.
- No automated investment decisions.