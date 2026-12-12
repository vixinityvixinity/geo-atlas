# Website reconciliation on 12 December 2026

The PC is an ordinary folder. Against 7f178c7 the normalized comparison found exactly 13 changes under `04_Website/`, with no missing or extra paths. The columns show the first 12 hex characters of the SHA-256 digests. Full machine reports remain local because they enumerate private paths. “Stale” recommends the Git version after review. No PC files were replaced.

| Relative path | PC | 7f178c7 | Classification and evidence |
|---|---|---|---|
| RENDERER.md | 6435ab1ee70a | 530759e993f7 | PC improvement. Preserve the 664-node preview section and archived comparison. Keep the repository's working relative links and root commands. |
| check-references.cjs | 895186a180ee | 93ca34a6b20e | Stale. PC blob 708397019 predates cb63a33, which handles findings without original quotations. |
| dist/index.html | f4647e40d906 | 4e1db55f3c2d | Stale. Rebuilding PC sources in isolation reproduced all 1,101,746 bytes. Contains 516 concepts and 470 claims. Keep the legacy target separate from the release. |
| src/atlas-ui.js | 9320ca21645f | f0883201d0df | Stale mixed version. Calls missing isFullView(), retains obsolete band logic and omits updateGrid(n). Main has the matching browseNodes and lightweightView APIs. |
| src/data/claims.json | 7d71ce01413b | 7a785191897f | Stale, exact match at 402b9ea |
| src/data/concepts.json | a6b9f35c4f49 | f051f01e11f6 | Stale, exact match at 402b9ea |
| src/data/coverage.json | 38479d656317 | bb50a3d8a802 | Stale, exact match at 402b9ea |
| src/data/finding_sources.json | 391a46f62d12 | f062c6560a27 | Stale, exact match at 402b9ea |
| src/data/headings.json | 80f98c06869d | 31a31429c1d6 | Stale, exact match at 402b9ea |
| src/data/memberships.json | 96209d0638b9 | 299aa5509ead | Stale, exact match at 402b9ea |
| src/data/navigation.json | 8c1df6619cb7 | 36a3051d4960 | Stale, exact match at 402b9ea |
| src/data/scientific_findings.json | a8ce08cbcf3d | b1914470298d | Stale, exact match at 402b9ea |
| src/data/spatial_memberships.json | 70ba8d5c1082 | c53ec580dac8 | Stale, exact match at 402b9ea |

Reproduce the data check with `git ls-tree -r 402b9ea 04_Website/src/data` and `git hash-object --no-filters <PC-file>`. Compare Git blobs at the same path. No scientific decisions follow from the hashes. Owner confirmation on #57 is pending for data reconciliation and any removals.

## Current main and package

At 5ffd8da, the website comparison grew to 29 changed and three absent PC files. Across the workspace 3,294 were PC-only (3,154 under extraction/local-runs), 117 changed and 86 absent. Do not blanket-export these differences. The ADR's --check-drift additionally compares a newly generated release dist against legacy dist, so its totals differ.

The release built from this base includes all PC identifiers for claims (470), findings (144), finding sources (144) and sources (9). These are ID containment checks. Current reviewed text and audit eligibility come from Core. The three packaged GeoLab files match the PC src/geolab bytes.

The previous release copied the lab files but hid the button because V000006 is external_pending in Core. The new build validates the existing website integration against Core ID and nodes, the simulation manifest and the actual package file. A separate launch map restores the website action without modifying atlas-data or resolving the pending Core status. The release browser test opens both kinds of References and launches the lab at G000015 on desktop and phone.

Follow the [release ADR](../../00_Master/ADR-site-pipeline.md). The owner must review the artifact, require reviewers and main-only access for atlas-production, approve an exact main SHA and separately authorize authenticated Sites publication.
