# Acceptance review

## Status definitions

- **Observed** — logs/screenshots supplied in the conversation support the stated check; scope is limited to that observation.
- **Partial** — implementation or earlier evidence exists, but some aspects of the original acceptance check have not been independently demonstrated.
- **Owner-confirmed** — the owner marked the relevant task complete; inspect the underlying report before making an external claim.
- **Deferred** — explicitly outside local MVP or requiring a later research/production activity.

See the [requirements acceptance matrix](requirements-acceptance.md), preserving the Sprint 2 requirement and test identifiers. It supplements, rather than overwrites, the original traceability baseline.

## Established evidence

- Actual snapshot reconstruction: 21,467 nodes, 47,886 edges, versioned data with accepted coverage warning.
- Directional analysis logs: Western Krakow 15-minute inbound 10,899 nodes; outbound 9,512, common 9,411. Nested node sets and representative direction costs passed.
- Nine market analyses passed independent aggregation, weighted-time, competitor and monotonicity checks.
- Engine benchmark: 40 successful routes; 100.910 ms max; five-candidate assessment 11.431 s first batch, 9.162 s repeated batch.
- Live API: 4 aligned operations, all 12 HTTP and numerical regression checks passed; three-candidate assessment 7.923 s and 5.677 s. Earlier full pytest log: 118 passed, one missing OpenAPI baseline failure, 17 warnings. Baseline subsequently supplied and live alignment passed; exact final full-suite log not supplied.
- Actual browser screenshots show boundary/metadata, assessment ranking/isochrones, and routing. Owner marked frontend final acceptance and all Sprint 7 tasks complete.

## Release decision

The functional local MVP is demonstrated. Before an external v1.0.0 release, review the final regression log, five-candidate HTTP performance, actual browser report, restored database report, data and security audits, dependency findings, and data/code licensing. The earlier engine benchmark cannot replace the HTTP benchmark. Empirical travel-time validation is not established by code tests; if absent, explicitly defer model calibration with the limitation prominently disclosed. If an acceptance criterion fails, record a fix or an explicit approved scope change, never change the test merely to report success.

Known coverage warning: 86.18% demand point association vs 90% target; population association 96.16%. Coverage is global, not an uncertainty bound for individual catchments. 44,644 people and two fitness records lack a network association. No observed transport accuracy, production availability or public security guarantee.
