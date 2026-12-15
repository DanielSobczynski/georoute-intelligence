# BE-10 — OpenAPI alignment

The original `openapi.yaml` remains the SA-10 design baseline (3.0.3, server `/api/v1`). `openapi.runtime.json` is the actual generated 3.1 contract (full `/api/v1/...` paths). The initial runtime file is generated from the archived Sprint 5 implementation with test-only equivalents of missing startup modules; the live smoke script refreshes it from the real running server after all checks pass. The runtime contract is authoritative for frontend integration. Neither file should be hand-edited to conceal a code mismatch.

| Topic | Reconciliation |
|---|---|
| Operations | Same four paths after prefix expansion, operation IDs, request/response model references and documented status sets |
| Coordinates | Fixed two-position tuple with per-position bounds (`prefixItems`); same order and CRS |
| Geometry | Discriminated `oneOf`; named union and coordinate schemas in design may be inlined by generator |
| Sources | `acquired_on`, `licence`, `version` explicitly nullable, required keys retained; list may be empty for unregistered snapshot, with warning; source URL is a string in runtime schema rather than URI-format constrained |
| Population | Integer instead of number |
| Competitor count | Nullable and optional in schema; null when loaded competition data has zero matches, disabled in ranking; positive weight then returns 503 |
| Error details | Optional nullable `field`; details defaults to an empty list |
| Weights | Omitted weights default to 0; normalized weights are emitted with all three keys |
| Metadata | `travel_time_model` has default static and is always emitted, though not listed as required by generated schema |
| Criterion scores | Allowed keys constrained by propertyNames and numeric range; enabled criteria only is a service invariant |
| JSON Schema semantics | `const` instead of some one-value enums; null unions instead of nullable; OpenAPI 3.1 uses JSON Schema 2020-12 |

Runtime validations beyond the schema: candidate IDs unique, nonzero demand/time weight, weights numerically normalizable, strict finite numbers, closed polygon rings, spatial bounds, snapping and graph reachability, data quality gate, scoring and rank invariants. Test these at the application level. JSON Schema alone does not capture all Pydantic model validators.

`validate_contract` compares operation sets, operation IDs, status sets, direct request/response references and shared named object property/required sets (documented metadata exception). It checks generated component JSON Schemas and local `$ref` resolution. It does not claim exhaustive semantic equivalence or full OpenAPI meta-schema linting. `validate_json` checks actual exercised payloads against the generated component schema. The original OpenAPI 3.0.3 document is not interpreted as JSON Schema 2020-12. For optional full OpenAPI linting, use a 3.1-capable validator in the deployment workflow.

## Change control

When API changes, update models/handlers, rerun tests and the live smoke script, document intentional differences here, and regenerate `openapi.runtime.json`. Keep the design baseline for traceability. The API version remains 0.1.0; this is pre-release reconciliation, not a stable public API migration.
