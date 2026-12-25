## Diagrams across branches: coverage audit, 41 more textbook figures, 3 human-geography drawings
- `08_Tools/diagrams/coverage.py` writes `visuals/audit/COVERAGE.md`: only 20 of 231 high-need concepts have a diagram (human geography 0 of 10).
- `pg_crop.py --figures` crops diagram figures the book index had marked as photos (41 new crops in `pg-figures/`, merged into the manifest). They are not labelled or linked yet; `annotate.py read` and `match` do that.
- Original drawings VIS-P009 concentric zone model, VIS-P010 demographic transition model, VIS-P011 population pyramid, with links (proposed, review pending).
- `annotate.py` reads its cap from `TGEO_CAP`; allowlist gains `diagrams-read` and `diagrams-match` (take effect only after merge to main).
