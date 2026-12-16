# Release checklist — v1.0.0 (local MVP)

## FR-03 repository review

- [ ] Review `git status --short`, `git diff --stat` and `git diff --cached --stat`; retain existing project files and history.
- [ ] Check `.env`, `.venv/`, raw data, backups, processed data, credentials and generated local artefacts are excluded. Review tracked files and history; adding ignore rules does not untrack files or remove secrets already committed.
- [ ] Review dependency audit findings; resolve relevant known vulnerabilities or document explicitly accepted local risk. No public deployment implied.
- [ ] Verify rights and attribution for OSM, census, boundary and other data and screenshots. Choose a code licence only when you have authority to do so; do not assume it applies to data. Publish no dumps or restricted data. If uncertain, keep repository/release private.
- [ ] Preserve design documents and ADRs; update broken documentation links where needed. Keep both design and runtime OpenAPI.

Read-only Git checks (PowerShell):

```powershell
git status --short
git ls-files -- .env '.env.*' data/raw data/backups data/processed .venv
git check-ignore .env data/backups/georoute-pre-td06.dump
git diff --check
```

`.env.example` can be tracked if it contains placeholders only. Do not run broad deletion/clean commands. Inspect actual tracked paths and history separately for secrets. A backup may contain confidential data even when ignored.

## FR-02 final acceptance

- [ ] Full Python and JS suite passes (expected 145 Python and 31 JS from planned inventory; record actual counts and warnings).
- [ ] Live API regression and browser E2E pass on final commit.
- [ ] Five-candidate HTTP performance meets 15 s target; route target <=2 s. Report actual environment/cache/latency conditions.
- [ ] Data quality and security reviews examined, known coverage warning explicitly accepted; restore report passes including cleanup and unchanged source.
- [ ] Observed travel-time validation reported with provenance, or clearly marked deferred research with no accuracy claim.
- [ ] Verify documentation links and final screenshot/video from current build; no passwords or identifiers beyond intentionally published data shown.

```powershell
python -m deployment.release_evidence
python -m pytest backend/tests deployment/tests -q
node --experimental-default-type=module --test frontend/tests/*.test.mjs
```

See Sprint 7 installation guide for exact Docker/restore commands. Run live tests with app healthy. If a criterion fails, record remediation or explicit scope decision before tagging.

## FR-09 release procedure

Project release version `v1.0.0` is distinct from API/methodology `0.1.0`; no code/schema version bump is performed by this package. If not ready for final release, use `v1.0.0-rc.1` instead (adjust all commands consistently). Review changes before committing; the package replaces root README only if owner chooses.

```powershell
git add README.md docs/release/ docs/portfolio/ deployment/release_evidence.py SPRINT-8-README.md
git diff --cached --stat
git diff --cached --check
git commit -m "Complete Sprint 8 - Final review and portfolio"
git status --short
git tag --list v1.0.0
```

If the final checks are accepted and the tag does not exist:

```powershell
git tag -a v1.0.0 -m "GeoRoute Intelligence local MVP v1.0.0"
git push
git push origin v1.0.0
```

Review remote visibility before pushing. In GitHub Releases, select the existing tag, title `GeoRoute Intelligence v1.0.0 — local MVP`, and use `release-notes-v1.0.0.md` after updating actual verification status. Publish only approved assets. Do not upload `.env`, database backups or raw data. Never force-move an existing release tag. The author did not execute any Git operations on the user's repository.
