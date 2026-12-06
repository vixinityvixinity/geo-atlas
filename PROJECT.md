# TGeo Atlas

This is the canonical Windows workspace for all future TGeo Atlas development. Work from this folder and use the paths listed in MANIFEST.json. Original source locations are retained separately.

The atlas is mobile-first and cluster-based. Keep source claims and corrected knowledge separate, retain permanent concept identifiers, and attach visual assets and simulations to their related concepts.

## Website

The canonical production address is https://geography-concept-space.cladant8.chatgpt.site/. Use the existing hosting project recorded in 04_Website/.openai/hosting.json. The local website source includes the current integrated Atlas Core, renderer and Dune Wind Lab. From 04_Website, run python build.py and open dist/index.html. See that folder's README for tests and deployment. Centralization did not publish a new version.

## Data and tools

- 01_Textbooks holds the original OCR source PDFs. A working copy also remains in the OCR pipeline's expected sources directory.
- 02_OCR contains the batch, review, source scans and local runtime. Run commands in its OCR README from 02_OCR. Historical utility scripts are kept under 08_Tools.
- 03_Atlas_Core is the working Core package. From that directory, run python -X utf8 -m unittest test_core to read the Thai-language JSON correctly on Windows. 05_Renderer is the standalone renderer package. Treat their copies embedded in 04_Website as integration inputs and review changes before updating the integrated site.
- 06_GeoLab contains the standalone lab and source archive. 07_Visual_Assets holds recovered previews.
- 00_Master/Skills/apple-design holds the upstream project-local design skill. 09_Archives holds previous exports and packages.

## Extraction coordination

The six-page Python controller receives expiring, locally authorized requests through the GitHub inbox. Its scheduled worker records claims and results locally and sends terminal metadata through the dedicated GitHub App. The existing Ingestion Receiver records correlated receipts for editorial review. The one-shot batch-0002 recovery preserves the original checkpoints and usage budget. See [the extraction coordination runbook](08_Tools/extraction/COORDINATION.md).
