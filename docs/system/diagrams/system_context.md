# System Context

**System:** GeoRoute Intelligence  
**Version:** 0.1  
**Reference:** SA-01

## 1. System overview

GeoRoute Intelligence is a web-based geospatial decision support system designed to assess and compare candidate locations using road network analysis, spatial accessibility indicators and configurable scoring criteria.

## 2. Context diagram

![System Context Diagram](./diagrams/system-context.svg)

## 3. Primary actors

### Expansion Manager

The primary system user responsible for defining candidate locations, configuring assessment parameters, executing analyses and interpreting results.

### Business Owner

The business decision-maker responsible for reviewing assessment results and selecting a preferred location. Direct system access is not required in the MVP.

## 4. External dependencies

| ID | Source | Data or service |
|---|---|---|
| EXT-001 | OpenStreetMap | Road network and points of interest |
| EXT-002 | Population data provider | Spatial distribution of potential demand |
| EXT-003 | Basemap provider | Geographical background map |

The population dataset and basemap provider will be selected during technical design.

## 5. System responsibilities

- Spatial data preparation.
- Road network modelling.
- Route calculation.
- Network accessibility assessment.
- Potential demand analysis.
- Multi-criteria location scoring.
- Spatial visualisation and comparison.
- Export of assessment results.

## 6. System boundary

The system does not provide real-time navigation, traffic forecasting, fleet optimisation or financial profitability predictions.

Final investment decisions remain outside the system boundary.

## 7. Assumptions

- The initial study area is Kraków and its relevant surrounding road network.
- The MVP supports a single-user environment.
- Transport costs are estimated using static network attributes.
- External datasets are processed in accordance with their respective licences.
- The system supports a service facility assessment scenario, with future extensibility towards residential property assessment.