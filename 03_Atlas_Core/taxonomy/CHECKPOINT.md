# Taxonomy checkpoint (2026-12-10)

Branch `claude/taxonomy-overhaul`, stacked on PR 37. Nothing merged, ingested or deployed. No permanent ID allocated. Classifications are Claude self-review (provisional).

| Phase | State |
|---|---|
| 1 Audit tool and baseline | done (`audit.json`, `REPORT.md`) |
| 2 Tourism geography families and preview | done |
| 3 Other branches | done where fan-out or placement needed it: Urban, Settlement, Cultural, Economic, Geomorphology, Population. Branches with little content were left alone |
| 4 Renderer check and principles | done: desktop and phone-sized Edge, `00_Master/TAXONOMY.md` |

Preview inputs: this branch plus `04_Website` from PR 38 (`claude/project-thread-mt3ny1`, which now carries the `preview_status` and `classification_note` support). Results: `layout-metrics.json`, `browser-check.json`.

Limits: no physical phone test; navigation categories are drawn like other provisional nodes (a distinct style belongs to PR 38); no 5,000-concept run (this change adds 18 nodes and no renderer code); outside references were retrieved only for ecotourism, NEAT, MICE and agritourism; the other knowledge-based moves are Claude knowledge. The owner's principle (classification follows knowledge) is applied.

Next: independent check of the decided items in `REVIEW_QUEUE.md` (Q07 and Q09 stay open for ingestion); then move accepted families into the ingestion plan with controller-allocated IDs only if the owner authorizes it.

## Split oversized headings (2026-12-11, PR stacked on PR 51)

`08_Tools/taxonomy/split_headings.py` applies `split-headings.json` (idempotent, `--check`). Endogenic hazards: 3 Core sub-headings in `headings.json`. Development, Agricultural, Integrated geography: 9 overlay categories (the three parents still contain uningested candidate concepts, so Core alone shows them under 10). Every heading had natural subdivisions, so no keep-whole exception was written. Still 11 children: Climatology, Cultural geography, Physical geography, Urban geography (outside this task). Claude review, Thai labels unverified. Gates: Core tests, taxonomy tests, verification gate, regions checks pass.
