# ADR — One Core and one Sites release

Proposed 2026-12-12 against main `7f178c7`. No publication.

## Findings

The root PROJECT.md and website README previously pointed to `04_Website/build.py`. It embeds the compatibility mirror in `04_Website/src/data` into a tracked dist. The verifier checks mirror parity and rebuilds that legacy page. The owner's PC already differed from main in UI, data and HTML. Never sync those files back over Core.

Sites reports the active [Geography Concept Space](https://geography-concept-space.cladant8.chatgpt.site/) project recorded in MANIFEST.json and `04_Website/.openai/hosting.json`. Its configured source repository and static `dist/` are saved and deployed through Sites. GitHub verify previously tested previews without producing a release. The hosting identity alone cannot establish which GitHub commit is live.

## Decision

Only `python 08_Tools/build_site.py` creates a release candidate. Use Python 3.12, Node 22 and Git on clean main. PRs exercise the same command on the tested revision. The command archives HEAD, runs `tgeo.py all --gate` there, calls the existing regions builder with `--core-only` and verifies the complete embedded payload against `03_Atlas_Core/data/manifest.json`. No staging records, editorial queue or fixture files ship. No new database is maintained.

The immutable package at `.site-build/<full-commit>/` contains the existing hosting config and `dist/`. The build manifest records schema version, exact Core Git tree, commit, counts and file hashes excluding itself. Rebuilding compares every byte and fails on stale files. Test counts include headings separately from concepts.

Deprecated for release, retained for regression and review:

- `04_Website/build.py` and tracked `04_Website/dist/` for check-atlas and reference checks.
- `04_Website/build_world.py` for force-layout comparisons and ingestion previews.
- `05_Renderer/build.py` and its standalone HTML prototype.
- Direct `04_Website/build_regions.py` preview builds with staged data, including `--preview`. Regions remains the single release renderer.

## Reconcile and release

1. From a separate Git checkout run `python 08_Tools/build_site.py --check-drift "C:\Users\vijir\Documents\TGeo Atlas\04_Website"`. A website tree compares tracked source and hosting files plus the freshly built dist. Pass a dist directory alone for output only. Missing, extra and changed paths exit 1. Review unique PC code in a PR, archive local changes and use the approved build for static files. Never commit a release over the tracked legacy dist.
2. Review the PR's `atlas-dist-<sha>` artifact. Confirm regions behavior, references and GeoLab with the owner before cutover. Legacy browser tests alone do not prove feature parity. After merge, configure required owner reviewers and main-only deployment branches on GitHub environment `atlas-production`. Run verify manually on main with the exact approved main SHA. The protected job wraps that run's tested dist in `sites-handoff-<sha>`. No workflow has Sites credentials or publishes.
3. With separate owner authorization, use authenticated Sites access to open the existing project and its configured source default branch. Record the current live version for rollback. Verify project ID, URL and audience, compare the handoff against a fresh build of the approved SHA, and replace only the static output in the Sites checkout. Preserve its hosting identity. Save the matching source and deploy through Sites, then check the canonical URL and build manifest. If checks fail, restore the recorded prior version with owner approval. Never create another project or store a write credential in Git.
