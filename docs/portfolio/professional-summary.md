# Professional presentation

## LinkedIn project entry

**Name:** GeoRoute Intelligence — Geospatial Decision Support System

Independent end-to-end geospatial engineering project for network-based service location assessment in Kraków. Designed the business and system requirements, versioned PostGIS data model and REST API; implemented a Python routing and analytics engine using a directed graph (21k nodes, 48k edges), inbound/outbound accessibility, population and POI indicators, and configurable multi-criteria scoring. Integrated FastAPI and an interactive Leaflet WebGIS with route planning, isochrones and CSV/GeoJSON exports. Prepared automated validation and local Docker deployment workflows. Static travel times are estimates; the project does not claim observed travel-time calibration or production readiness.

Suggested skills: Python, Geospatial Data Engineering, Network Analysis, PostgreSQL/PostGIS, Systems Analysis, FastAPI, JavaScript, Docker.

## LinkedIn post draft

I've developed GeoRoute Intelligence, an independent geospatial decision-support project that connects business and system analysis with spatial data engineering, transport network modelling and web application development.

The application compares candidate locations in Kraków using directed road-network accessibility, population-based demand and configurable scoring. It also supports shortest and fastest route calculation, interactive map visualisation and GIS-compatible exports.

The underlying snapshot contains over 21,000 network nodes, 47,000 directed edges and 33,000 census demand points. In local development tests, all 12 live HTTP regression checks passed, and a five-candidate engine assessment took 11.4 seconds on the first measured batch.

The project demonstrates the full workflow from requirements and spatial data modelling to implementation, testing and local deployment. One important lesson: algorithm correctness is not the same as transport-model accuracy. The static travel-time estimates and approximate catchments need to be interpreted with their documented limitations.

## CV — selected project

**GeoRoute Intelligence | Independent geospatial engineering project | 2026**

- Designed and implemented a network-based spatial decision-support MVP using Python, NetworkX, PostGIS, FastAPI and Leaflet, from requirements and data modelling through WebGIS integration.
- Built a versioned ETL and directed driving graph (21,467 nodes, 47,886 edges) with network association of census demand and POI; implemented inbound/outbound accessibility, weighted travel-time indicators and configurable MCDA.
- Developed REST/GeoJSON interfaces, automated regression tests and local Docker deployment workflows; achieved 12/12 live HTTP checks and a measured 11.431 s five-candidate engine assessment.

## Interview framing

- Why directed graphs? Inbound reachability differs from outbound; a reverse graph permits one bounded Dijkstra search for incoming trips.
- Why node-based demand? Generalised isochrone boundaries may contain inaccessible space; aggregate population and competitors by graph association instead.
- Why separate shortest and fastest? Distance and travel time are distinct objective functions; these are two single-objective optimisations, not simultaneous multi-objective routing.
- What is the decision model? Relative min-max weighted aggregation, not MILP or an optimised facility-location allocation. If asked about facility location optimisation, discuss it as a future extension, not existing experience in this project.
- What would you improve? Independently validate speed assumptions, snapping error, finite coverage and geometry performance; consider public deployment controls only when scope requires.

Use the text after checking that it accurately reflects your own work and the final repo. No affiliation, client delivery, professional certification or empirical accuracy claim is implied. Add the actual repository/demo link after publication.
