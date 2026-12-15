# ADR-015 — Runtime OpenAPI contract and design baseline

**Status:** Implemented; live verification required at sprint closure.

**Context:** SA-10 design uses OpenAPI 3.0.3, while FastAPI generates 3.1 with JSON Schema 2020-12 and explicit nullable data.

**Decision:** Preserve the original YAML; publish generated runtime JSON as implementation contract. Verify operation IDs, paths, statuses, common shapes and exercised payloads through automated tests. Record nonidentical semantics and enforce business constraints in Pydantic and services. Return explicit null for unverified provenance and unavailable optional competition metrics; fail if an unavailable competition metric is enabled. Keep pre-release API version 0.1.0.

**Consequences:** Frontend follows current code and design traceability remains available. Generated schema is not a complete representation of semantic validators. Regenerate and review after modifications; do not silently assume byte-for-byte equivalence.
