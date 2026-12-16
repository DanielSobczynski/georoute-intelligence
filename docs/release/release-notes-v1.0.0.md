# GeoRoute Intelligence v1.0.0 — local MVP

Release notes draft; confirm acceptance and licensing before publication.

## Included

- Scenario-based business and system analysis with requirement traceability, UML/BPMN and ADRs.
- Versioned Kraków geospatial data pipeline and PostGIS schema.
- Directed road-network routing, inbound/outbound accessibility, approximate isochrones and node-based market analytics.
- Configurable multi-criteria assessment and rank comparison for 2–5 candidate locations.
- FastAPI REST API with four operations, OpenAPI and structured errors.
- Leaflet WebGIS with interactive candidate/route planning, map overlays, indicator comparison and CSV/GeoJSON exports.
- Local Docker Compose deployment configuration with a read-only app role and isolated backup-restore verification tooling.

## Demonstrated evidence

21,467 network nodes, 47,886 directed edges, 33,657 population records, 11,073 POI. Fixed example and live regression: 12/12 HTTP checks; 31.382 ms fastest-route request; 7.923 s first three-candidate assessment, 5.677 s repeated. Five-candidate engine benchmark 11.431 s first batch and 9.162 s repeated. These are development measurements, not a public-service SLA. Final Docker and E2E reports are to be checked by the owner before publication.

## Known limitations

Static driving only; no empirical travel-time accuracy claim. Historical census and incomplete associations; approximate isochrones; relative scores, not revenue forecasts. Local single-user deployment only. No public authentication, rate limiting, TLS or persistent assessment history. Installation requires a validated dataset; source data and backups are not included. Code and data reuse rights must be confirmed separately.

## Next steps

Independent travel-time calibration, better off-network association, geometry profiling, dataset refresh and a separate public deployment/security review. Multimodal transport and facility-location optimisation are potential future extensions, not implemented release features.
