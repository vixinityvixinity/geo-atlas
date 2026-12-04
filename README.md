# TGeo Atlas

Interactive geographical knowledge platform for Thai Geography Olympiad preparation. This repository mirrors the code, Core data and documentation of the canonical local workspace and is the coordination channel between the ChatGPT project controller and Claude.

- Start with [AGENTS.md](AGENTS.md), [PROJECT.md](PROJECT.md) and [MANIFEST.json](MANIFEST.json).
- Coordination rules and handoff format: [00_Master/COORDINATION.md](00_Master/COORDINATION.md).
- Deterministic verification: [08_Tools/verification/README.md](08_Tools/verification/README.md).
- Canonical website: https://geography-concept-space.cladant8.chatgpt.site/

| Folder | Contents |
|---|---|
| `00_Master` | Project management, coordination, Apple Design skill |
| `02_OCR` | OCR pipeline scripts and docs only (scans and runtime stay local) |
| `03_Atlas_Core` | Canonical Core database (`data/`), builder, validator, ingestion contract |
| `04_Website` | Integrated website source and build (`dist/`) |
| `05_Renderer` | Standalone renderer package |
| `06_GeoLab` | Dune Wind Lab |
| `08_Tools` | Ingestion, factual-audit staging, verification |

Not mirrored: `01_Textbooks`, OCR runtime and scans, `07_Visual_Assets`, `09_Archives`.
