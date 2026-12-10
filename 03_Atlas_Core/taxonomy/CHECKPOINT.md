# Taxonomy checkpoint (2026-12-10)

Branch `claude/taxonomy-overhaul`, stacked on PR 37. Nothing merged, ingested or deployed. No permanent ID allocated. Classifications are Claude self-review (provisional).

| Phase | State |
|---|---|
| 1 Audit tool and baseline | done (`audit.json`, `REPORT.md`) |
| 2 Tourism geography families and preview | done |
| 3 Other branches | done where fan-out or placement needed it: Urban, Settlement, Cultural, Economic, Geomorphology, Population. Branches with little content were left alone |
| 4 Renderer check and principles | done: desktop and phone-sized Edge, `00_Master/TAXONOMY.md` |

Preview inputs: this branch plus `04_Website` from PR 38 (`claude/project-thread-mt3ny1`). Results: `layout-metrics.json`, `browser-check.json`.

Limits: no physical phone test; navigation categories are drawn like other provisional nodes (a distinct style belongs to PR 38, with the one-line `preview_status` hook the preview builder patches in); no 5,000-concept run (this change adds 18 nodes and no renderer code); only the ecotourism memberships were checked against outside references, the rest rest on textbook items or editorial judgement.

Next: owner or independent answers to `REVIEW_QUEUE.md`; then move accepted families into the ingestion plan with controller-allocated IDs only if the owner authorizes it.
