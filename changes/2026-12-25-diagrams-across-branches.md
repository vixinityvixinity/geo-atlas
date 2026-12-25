## Diagrams across branches: coverage audit, 41 more textbook figures, 3 human-geography drawings
- `08_Tools/diagrams/coverage.py` writes `visuals/audit/COVERAGE.md`: only 20 of 231 high-need concepts have a diagram (human geography 0 of 10).
- `pg_crop.py --figures` crops diagram figures the book index had marked as photos (41 new crops in `pg-figures/`, merged into the manifest). They are not labelled or linked yet; `annotate.py read` and `match` do that.
- Original drawings VIS-P009 concentric zone model, VIS-P010 demographic transition model, VIS-P011 population pyramid, with links (proposed, review pending).
- `annotate.py` reads its cap from `TGEO_CAP`; allowlist gains `diagrams-read` and `diagrams-match` (take effect only after merge to main).
- Recovered the 26 Wikimedia Commons diagrams (VIS-A039..A064) whose review decisions were accepted on the PC on 19 December but never reached the repo: link files and the untouched images, with credits. Roles set under the subject/mention rule: parts the Atlas does not connect to the diagram's other subjects are `mention` (22 parts), the rest `subject`; all provisional.
