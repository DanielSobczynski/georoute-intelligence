# ADR-014 — Process-local application runtime

**Status:** Implemented for MVP; local startup reported successful.

**Context:** Network and market loading costs approximately 21 seconds; rebuilding for each HTTP request would exceed latency targets.

**Decision:** FastAPI lifespan initializes one versioned runtime per Uvicorn process. Inject dependencies from application state; use synchronous handlers and a shared AssessmentService lock for geometry cache safety. Freeze graph structure and treat attributes as read-only. Fail startup if required resources are missing. No per-request database reads or live snapshot switching.

**Consequences:** Low warm-request overhead, predictable data version, testable factory. One worker duplicates no other graph; additional workers would each allocate their own memory. Serialized assessment requests may queue. Readiness is runtime readiness, not a live database health check. Revisit multi-user scaling after measuring actual demand.
