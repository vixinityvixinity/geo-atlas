# 08_Tools/verification changelog

## Unreleased (2026-12-04)

- `route`: offline router for role-addressed agent messages (`TGEO-MSG`), with a role directory (`tgeo_tools/roles.json`) and 9 tests covering wrong destination, wrong sender, duplicate delivery, progress messages and receipts. Design in `ROUTING.md` (#7). Not wired to any watcher.

## 0.2.0 (2026-12-04)

- Added `tgeo.py handoff generate | preflight | ingest-dry-run | record` (issue #5): versioned audit handoff manifests with file digests and `atlas_ingest.py`-compatible claim hashes, stage-specific requirements, a fail-closed preflight, and an optional replay ledger. 33 tests, including the incident (the review file supplied instead of the scan-checked file: 25 mismatches) and the 25-claim supported batch (23 mapped, 2 unresolved).

## 0.1.0 (2026-12-04)

Added deterministic verification tools and tests, standard library only.

- `check`: Core schema, duplicate, reference, traceability and coverage checks with stable finding codes, following the current contract (optional or null `strength`, optional `exam_relevance`).
- `ingest-idempotence`: runs `08_Tools/atlas_ingest.py` twice on throwaway state and compares the report, database rows and snapshot.
- `rebuild`: reproducibility of every `build.py` and the GeoLab `integrate.cjs`, in temporary copies.
- `copies`: drift between the Core data copies, the two Core validators and the Dune Wind Lab bundles.
- `hashes`, `simulations`, `viewer`: recorded SHA-256 values, simulation manifests, and legacy viewer data against Core aliases.
- `all --gate` and `baseline`: one gate for other agents, with accepted warnings in `tests/workspace-baseline.json`.
- 65 unit tests on a small fixture, plus the workspace gate.

First run on the canonical files: 0 errors, 9 accepted warnings. All six builds and the GeoLab integration are byte-identical on rebuild. Warnings recorded in the baseline:

- `04_Website/src/data/assets.json` marks V000006 integrated with its lab file, while `03_Atlas_Core/data/assets.json` still marks it `external_pending`.
- `04_Website/src/validate-core.py` reads JSON as UTF-8; `03_Atlas_Core/validate.py` relies on `-X utf8`.
- The three `simulation-assets.json` copies use namespace `tgeo.viewer`, which Core does not define (Core uses `viewer-v01`).
- G000017, G000025 and G000026 have no navigation, relationship or category link.
