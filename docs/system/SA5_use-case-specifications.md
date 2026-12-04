# Use Case Specifications

**Project:** GeoRoute Intelligence  
**Version:** 0.1  
**Reference:** SA-05  
**Status:** Draft

## 1. Use Case Diagram

![Use Case Diagram](./diagrams/use-case.svg)

## 2. Use Case Register

| ID | Name | Primary actor |
|---|---|---|
| UC-01 | Explore interactive map | Expansion Manager |
| UC-02 | Manage candidate locations | Expansion Manager |
| UC-03 | Configure assessment | Expansion Manager |
| UC-04 | Calculate route | Expansion Manager |
| UC-05 | Run location assessment | Expansion Manager |
| UC-06 | Compare assessment results | Expansion Manager |
| UC-07 | Export assessment results | Expansion Manager |
| UC-08 | Prepare spatial datasets | Data Administrator |
| UC-09 | Validate assessment inputs | Included behaviour |
| UC-10 | Calculate network accessibility | Included behaviour |
| UC-11 | Evaluate market potential | Included behaviour |
| UC-12 | Calculate location ranking | Included behaviour |
| UC-13 | Assess competition | Conditional extension |

## 3. UC-04 — Calculate Route

**Primary actor:** Expansion Manager

**Objective:** Determine a route between two geographical locations.

**Trigger:** The user requests a route calculation.

### Preconditions

- Road network data is available.
- The user has selected an origin and destination.

### Main Success Scenario

1. The user selects an origin.
2. The user selects a destination.
3. The user selects the routing optimisation criterion: distance or estimated travel time.
4. The system validates the input parameters.
5. The system associates both locations with the road network.
6. The system calculates the optimal route according to the selected criterion.
7. The system calculates route distance and estimated travel time.
8. The system displays the route geometry and associated indicators.

### Exception Flows

- E01: Invalid coordinates — the system rejects the request and identifies the invalid input.
- E02: Location cannot be associated with the road network — the system requests another location.
- E03: No valid route exists — the system informs the user that the destination is unreachable.
- E04: Network data unavailable — the system reports that route calculation cannot be completed.

### Postconditions

A valid route and its estimated costs are displayed, or an explanatory error message is returned.

### Related Requirements

FR-002, FR-008, FR-009, FR-023.

## 4. UC-05 — Run Location Assessment

**Primary actor:** Expansion Manager

**Objective:** Evaluate candidate locations using network accessibility, potential demand and configurable scoring criteria.

**Trigger:** The user selects Run Assessment.

### Preconditions

- At least two candidate locations have been selected.
- Required spatial datasets are available.
- Assessment criteria and travel time threshold have been configured.

### Main Success Scenario

1. The user submits the assessment request.
2. The system validates candidate locations and assessment parameters (UC-09).
3. The system associates each candidate location with the road network.
4. The system calculates network accessibility for each candidate (UC-10).
5. The system generates accessibility geometries.
6. The system evaluates potential demand within the accessible market area (UC-11).
7. The system normalises the calculated indicators.
8. The system calculates weighted location scores and ranking (UC-12).
9. The system returns spatial results, indicators, scores and assessment metadata.
10. The assessment results become available for comparison.

### Alternative Flows

- A01: Competition assessment enabled — the system evaluates competitor indicators as an extension of UC-11.
- A02: Equal final scores — the system identifies tied locations according to the documented scoring methodology.

### Exception Flows

- E01: Invalid assessment parameters — the system identifies validation errors and requests correction.
- E02: Candidate cannot be associated with the road network — the system identifies the affected location.
- E03: Required analytical data unavailable — the system reports the missing data and prevents an incomplete ranking from being presented as valid.
- E04: Analysis execution failure — the system returns an explanatory error message.

### Business Rules

- RULE-001: Consistent data and assessment parameters.
- RULE-002: Non-negative and normalised weights.
- RULE-003: Higher scores represent more favourable locations.
- RULE-004: Missing data must not be interpreted as zero.
- RULE-005: Travel times represent static estimates.
- RULE-006: The assessment methodology must be transparent.

### Postconditions

The system produces comparable assessment results or identifies why the assessment could not be completed.

### Related Requirements

FR-007, FR-008, FR-010, FR-011, FR-013, FR-014, FR-015, FR-016, FR-017, FR-018, FR-021, FR-023.

### BPMN References

TB-04, TB-06, TB-07, TB-08, TB-09, TB-17.

## 5. UC-06 — Compare Assessment Results

**Primary actor:** Expansion Manager

**Objective:** Interpret spatial assessment results and identify preferred candidate locations.

**Trigger:** A completed assessment is available.

### Preconditions

- A valid location assessment has been completed.

### Main Success Scenario

1. The system displays candidate locations and accessibility areas on the map.
2. The system displays comparative demand and accessibility indicators.
3. The system displays individual criterion scores and final location scores.
4. The user reviews the ranking and geographical distribution of results.
5. The user reviews the assessment methodology, parameters and limitations.
6. The user identifies a preferred location or decides to revise the assessment.

### Alternative Flows

- A01: The user changes the assessment parameters and runs a new assessment.
- A02: The user exports assessment results using UC-07, if export functionality is available.

### Exception Flows

- E01: No valid assessment available — the system requests execution of a new assessment.

### Postconditions

The user can interpret and compare candidate locations. The final investment decision remains outside the system boundary.

### Related Requirements

FR-002, FR-017, FR-018, FR-021.

### BPMN Reference

TB-10.

## 6. Scope Notes

The initial release supports a static driving network and a single-user demonstration environment.

Competition assessment and result export are optional MVP enhancements. Additional transportation profiles and persistent assessment history are deferred.