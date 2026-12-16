# GeoRoute Intelligence — portfolio case study

## Problem

A hypothetical fitness operator in Kraków needs to compare candidate locations. Straight-line buffers ignore road-network directionality and travel costs. The objective is to create an explainable decision-support tool, not an automated investment decision.

## Approach

I defined a business scenario, AS-IS/TO-BE processes, functional/non-functional requirements, architectural decisions and a REST contract before implementing the data pipeline. I prepared an OSM driving graph, a GUS 125 m census grid and category-based POI, validated the datasets, and stored them in PostGIS with snapshot-qualified keys. The system uses SciPy KD-tree nearest-node association, NetworkX Dijkstra search over a directed multigraph and a reverse view for inbound analysis. Population and competition are aggregated by reachable node. Partial edge interpolation and concave-hull visualisation provide an approximate catchment geometry without using that polygon to count residents. Weighted min-max scoring combines population, mean travel time and optional competition.

![Architecture](diagrams/architecture.svg)

The same-origin FastAPI/Leaflet application supports candidate creation, parameter changes, comparative visualisation, routing and interoperable exports. A local container deployment and backup recovery workflow separate runtime from development and ETL.

## Scale and results

| Dataset | Count |
|---|---:|
| Directed graph nodes / edges | 21,467 / 47,886 |
| Demand points / represented people | 33,657 / 1,162,391 |
| POI / fitness POI | 11,073 / 131 |
| Population associated with network | 96.16% |

Fixed example, inbound, 15 minutes:

| Location | Population | Mean time | Competitors | Score 60/40/0 | Equal weights |
|---|---:|---:|---:|---:|---:|
| Western Krakow | 804,354 | 9.28 min | 115 | 0.00 | 33.33 |
| Southern Krakow | 893,806 | 9.16 min | 122 | 75.20 | 46.00 |
| Nowa Huta | 825,838 | 8.97 min | 117 | 54.41 | 65.15 |

Southern Krakow maximises accessible population among these alternatives; Nowa Huta ranks first with equal criterion weights. Results are relative and sensitive to the candidate set, weights and travel-time threshold. The high estimated catchment sizes reflect the static model and require independent validation before business use.

![Actual assessment UI](screenshots/assessment.webp)

*Actual interactive analysis with different coordinates from the fixed example. Map © OpenStreetMap contributors.*

## Engineering outcomes

The engine produced 40 successful route attempts (median 22.060 ms; P95 45.636 ms). A five-candidate engine assessment took 11.431 s on the first batch and 9.162 s on a repeat. The live API passed 12 HTTP regression checks and returned the three-candidate assessment in 7.923 s on the first measured request. Geometry generation dominated engine assessment time; graph search was not the main bottleneck. These observations informed the decision to retain a modular monolith and avoid premature distributed architecture.

## Contribution and limitations

Independent portfolio project, built and locally verified by the project owner using AI-assisted implementation and documentation. No external client or JRC affiliation is claimed. Demonstrated algorithm correctness and software regression evidence are distinct from transport model accuracy. Static speeds, nearest-node association, finite network extent, historical census, incomplete OSM POI and simplified scoring limit interpretation. Production deployment and observed travel-time calibration are separate future tasks. The final Sprint 7 reports are retained locally and should be reviewed before claiming their exact results.
