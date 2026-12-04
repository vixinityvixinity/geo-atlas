# Changelog

- Added a proposal and offline router for role-addressed agent messages (08_Tools/verification/ROUTING.md, `tgeo.py route`, role directory in tgeo_tools/roles.json) with tests. No watcher or trigger was changed (#7).
- Mirrored workspace code, Core data and docs to the shared GitHub repository (vixinityvixinity/geo-atlas) as the ChatGPT-Claude coordination channel. Added 00_Master/COORDINATION.md (labels, handoff format, rules), a .gitignore that keeps PDFs, OCR runtime, visual assets and archives local, issue and PR templates, and a GitHub Actions workflow that runs the verification gate on every push.
- Added deterministic verification tools in 08_Tools/verification for Core schema, duplicates, broken references, source traceability and coverage, Core copy drift, build reproducibility and atlas_ingest.py idempotence, with unit tests and a workspace gate (run_tests.py). The first run found no errors and recorded 9 known warnings in its baseline.
- Made Full atlas the opening view. Distant views use cached map cells, and close zoom draws nearby concepts while keeping their positions stable. Explore retains the compact overview.
- Added weighted semantic layout to the existing Atlas. Preserved Core IDs and assessed weights, added separate optional exam relevance, simplified branch contours, and verified synthetic datasets of 1,000, 5,000, and 10,000 concepts in desktop Chrome and phone-size touch emulation.
- Centralized the recovered textbook PDFs, OCR batch and review, Atlas Core v0.2, integrated website, Renderer v0.3, Dune Wind Lab, previews, tools and archives in Windows Documents.
- Added the upstream Apple Design skill and recorded the existing hosting project and canonical website URL.
- Added resumable Tesseract and Paddle ingestion, separate scan and scientific review inputs, and validated local Core snapshots.
- Added claim-specific scan verification and staged proposed Core mappings for the supported factual-audit claims.
- Linked Fact Audit inputs and page coverage, added reviewed ontology placement and separate corrected findings, and added validated local version selection and rollback.
