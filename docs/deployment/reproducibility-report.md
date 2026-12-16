# TD-09 — Reproducibility and restore verification

## Baseline and acceptance protocol

The original MVP dataset is `94852227-18a3-4a53-a532-125ce034d984` (`validated_with_warnings`). Known totals: 21,467 nodes; 47,886 directed edges; 33,657 demand points, 29,007 matched; 1,162,391 residents, 1,117,747 matched; 11,073 POI, 10,664 matched; 131 fitness POI, 129 matched. These are historical observed totals, not new restore-test results.

The verification script `deployment/restore_check.py` selects the local image of the existing DB and either the current app image or an explicitly supplied rebuild tag. A randomly named independent Compose project initializes a separate volume. It creates an empty database from template0 and restores the trusted custom-format archive in one transaction without original ownership or ACLs. The role and access configuration are recreated intentionally. The program does not write to the original database. It records source image IDs, test image IDs, available repository digests, the backup SHA-256, restore/startup durations, installed versions, selected database permissions, API and static-hosting checks, and cleanup result. Source container identities and mount metadata are compared at the end of a successful restore.

The test checks numerical regressions against the original snapshot (route distance within 1 m and rounded time within 0.011 min; exact population and competitor counts; score tolerance 0.00001). It checks valid geometry types and topological validity; it does not demand bit-identical coordinate sequences. The eight HTTP checks are two system responses, two routing modes, same-node routing, two assessments and an invalid-location response. Browser E2E and the 40-route / five-candidate benchmark are separate tests against the live container on port 8000. See `TD-09-10-README.md`.

## Reproducibility levels

| Level | Evidence required | Status at preparation |
|---|---|---|
| Existing container deployment | Healthy services and app role verification | User marked TD-06–08 complete; raw logs not received |
| Clean source build | `docker build --no-cache` under a separate tag | Local execution pending |
| Logical data recovery | Restore report with ten matching totals | Local execution pending |
| Functional recovery | Runtime API and numeric checks, static assets | Local execution pending |
| Dependency equivalence | Both Linux `pip freeze --all` lists match | Local execution pending |
| Browser and performance | Separate browser and HTTP benchmark reports | Detailed reports not received |
| Bit-for-bit reproducible image | Base digest, transitive hash-locked wheels, deterministic build and pinned build tooling | Outside this verification scope |

Direct runtime pins are not a full transitive lock. The captured freeze files are useful inventories, not proof of package integrity. Image IDs identify the actual tested images; a local build may have no repository digest. The base image digest is not independently reconstructed from image IDs. Platform, Python and GEOS version are recorded for the tested runtime. Future strict reproducibility should pin base and dependency artifacts, capture ETL inputs and checksums, and validate on a second machine.

## Local evidence fields

Complete with the actual outputs, not estimates:

- Git commit: pending
- Backup checksum: see `restore_report.json`
- Image IDs / resolved dependencies: see report and two inventories
- Restore and startup duration: see report
- Original environment unchanged and temporary cleanup: see report
- Source-build output: retain local result
- Final decision: pending local review

A failure must be reported honestly. A successful recovery with an existing image does not establish a successful independent rebuild, and a successful recovery from a dump does not establish reproducibility of the entire upstream ETL pipeline. Independent travel-time measurements are a separate validation objective.
