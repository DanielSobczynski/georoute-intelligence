# Backend architecture and lifecycle

## Modular monolith

```mermaid
flowchart TD
  U[WebGIS browser - next sprint] --> API[FastAPI v1 routers]
  API --> D[Dependency injection]
  D --> R[Process-local runtime]
  D --> A[Shared AssessmentService]
  API --> RS[RoutingService]
  A --> S[Scoring engine]
  A --> R
  RS --> R
  R --> G[Read-only network graph and KD-tree]
  R --> M[Population and competition indexes]
  R --> I[Isochrone service and cache]
  DB[(PostGIS snapshot)] -->|Startup only| R
```

| Package | Responsibility |
|---|---|
| core | Settings, runtime creation and initialization |
| api | HTTP contracts, dependency resolution and exception handlers |
| schemas | Pydantic request/response contracts |
| services | Routing and assessment orchestration; response metadata |
| analytics | Population, competition and scoring calculations |
| routing | Network snapping, Dijkstra, accessibility, geometry |
| repositories | Snapshot data access |

`create_app(settings, runtime_factory)` supports injected test resources. The lifespan constructs the graph and market services once per process, then creates one shared AssessmentService. Startup failure prevents readiness. `nx.freeze` protects graph structure, not attribute dictionaries; production consumers must treat attributes as read-only. Shutdown clears application state. Readiness reports initialized resources, not current PostGIS connectivity: the process can continue serving a previously loaded snapshot after the database disconnects.

Synchronous route handlers use the framework thread pool. The shared AssessmentService lock serializes assessment operations, preventing concurrent access to its mutable projected-edge cache. This is not a parallel-computation design. Run one Uvicorn worker. More workers duplicate the dataset and caches. There is no authentication, rate limiting, persistence, real-time traffic or remote exposure in the supported local MVP. Same-origin frontend integration is planned. Public deployment requires a separate security review.

Snapshot selection is fixed at startup (explicit UUID or latest eligible snapshot). Switching datasets requires a restart. No live OSM downloads or per-request graph loading. Provenance for the recorded MVP is explicitly registered in `services/metadata.py`; future snapshots need verified source metadata. A missing competitor table or completely empty competitor dataset still prevents startup under the Sprint 4 repository policy; a loaded dataset with zero matched competitors is treated as unavailable in the assessment service.
