# Final architecture review

## Architecture and responsibilities

![Runtime and data architecture](../portfolio/diagrams/architecture.svg)

The Sprint 2 modular monolith design remains appropriate for the single-user, single-city MVP. The actual implementation separates static browser files, FastAPI transport/validation, orchestration, graph routing, analytical indexes, scoring and repositories. An offline ETL process creates versioned spatial datasets. The selected validated snapshot is reconstructed once per server process. The read-only repository transactions and structural graph freeze are not a guarantee of immutable edge attributes; services treat them as read-only by convention.

| Boundary | Implementation | Review |
|---|---|---|
| UI/API | Same-origin `/app/`, `/api/v1/` | Avoids separate frontend server and CORS configuration |
| Lifecycle | `core/runtime.py`, `main.py` lifespan | One process; graph and market indexes loaded once |
| Routing | `routing/snapping.py`, `shortest_path.py`, `accessibility.py` | Directed MultiDiGraph, positive time/distance weights, bounded Dijkstra; reverse graph view for inbound |
| Visualisation | `routing/isochrones.py` | Metric EPSG:2180; partial edge interpolation, concave hull ratio 0.25, 50 m buffer; geographic output |
| Analytics | `analytics/population.py`, `competition.py`, `scoring.py` | Node-indexed aggregation and weighted min-max scoring |
| Coordination | `services/assessment.py`, `routing.py` | Atomic comparison; same-node reuse; per-process lock protects shared geometry cache |
| Storage | `dataset_snapshot`, `road_node`, `road_edge`, `demand_point`, `poi`, competitor view | Snapshot-qualified keys; nullable association; read-only app role intended and tested locally by owner |
| Deployment | `Dockerfile`, `compose.app.yml`, existing base Compose | One non-root app worker, loopback binding, existing persistent volume retained; role and Docker tests need report review |

## Assessment sequence

![Assessment sequence](../portfolio/diagrams/assessment-flow.svg)

Validation precedes expensive geometry generation. Inbound reachability uses reversed edge directions. Population and POI metrics are derived from reachable nodes, not spatial intersection with generalised polygons. The scoring stage uses the whole candidate set. Disabled criteria do not influence the rank; when reachable population is genuinely zero, raw mean time is null and the cutoff is used only as a documented scoring penalty if time is enabled. Missing required competition data fails explicitly when enabled. Ties use shared competition ranks and candidate IDs for stable order.

## Main design changes from baseline

- Physical competitor table replaced by general-purpose `poi` table and fitness-category view (ADR-009).
- Runtime OpenAPI 3.1 contract coexists with initial 3.0.3 design; unrecorded source dates/reuse metadata are explicit nulls (ADR-015).
- Local one-process service lifecycle and geometry cache, not a distributed routing platform (ADR-014).
- Static hosting in FastAPI, not a separate SPA service. Browser exports are generated client-side.
- No persistence of assessment history, alternative transport profiles, authentication or live traffic in v1 scope.

## Risks and recommendations

1. **Model validity:** static inferred speeds may overestimate accessible market size. Observed calibration, independent route comparisons and boundary sensitivity remain research work.
2. **Geometry:** hulls may include inaccessible terrain and are not guaranteed nested if generated independently. Optimise geometry/cache only after profiling on final host.
3. **Concurrency:** one worker and serialised assessments bound shared state but do not protect a public service from queue growth. Multi-user/public deployment needs authentication, rate limits, resource limits and a different operating review.
4. **Reproducibility:** pinned direct runtime packages do not establish binary reproducibility; preserve actual resolved versions, image digests and restore evidence.
5. **Data provenance:** OSM and census/administrative sources need verified reuse conditions. No production licence or complete empirical accuracy claim is made.

**Decision:** retain the modular monolith for the local MVP. Do not introduce microservices, a second frontend framework or an external routing engine without evidence of a concrete bottleneck or a new requirement.
