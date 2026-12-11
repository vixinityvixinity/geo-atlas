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

## Heading review by subtopic (2026-12-11, one phase, owner rule)

Owner rule: a heading with many real subtopics stays whole; only the individual laws of a law set (like Ravenstein's laws) are folded into the parent concept (IDs kept as aliases). Owner narrowed this after the first pass wrongly folded eccentricity, axial tilt, precession and the hazard characteristics, which are standalone concepts; all were restored. Tools: `fold_concepts.py` (`fold-concepts.json`, idempotent, `--check`) and the new `reparent`/`dissolve` lists in `split-headings.json`.

- Climatology 11: the three planetary winds, Coriolis force, pressure and monsoon are one subtopic, now heading Atmospheric circulation (7 children left).
- Physical geography 11: Frontal and Orographic rainfall moved to Clouds and precipitation; the 9 left are real subfields. Keep whole. Cultural geography 11: two culture areas and Buddhist sects moved to their siblings (8). Urban geography 11: location rent, Urban land-use model, Urban sprawl moved into the urban structure and change headings (8).
- PR 52 splits: kept Plate tectonics, Volcanism, Earthquakes, development indicators/theories/sustainability, agricultural systems and crops. Dissolved Global change and risk, Resources and sustainability, Human use of land (unrelated bundles; Climate change now under Climatology). Thin but kept: Poverty and inequality, Food security, Agricultural land use and location, History of geographic thought (2 members each). Food availability and Food insecurity are two halves of one idea: fold into a Food security concept at the next ingestion (no Core concept exists, no ID allocated).
- Folds: none. No Core concept is a law of a law set (only rank-size rule is rule-named, and it is a standalone model). `fold_concepts.py` stays ready with an empty spec; deferred candidate-delta cases are listed in `fold-concepts.json` for re-check at ingestion.
- Verification: run_tests OK, gate PASS, test_core, taxonomy tests, atlas_world, extraction, atlas ingest tests OK, world layout check passes. Not run locally: playwright browser checks (CI).

## Rebalance before table ingestion (2026-12-12, one phase, stacked on PR 54)

`taxonomy.py` now merges the PR 54 tables candidate (36 concepts; pending parents from the registry) into the audited dataset. Audit before moves: Geomorphology 14, Biogeography 12, Integrated geography 11, Economic geography 11 (the other crowded parents named in the PR 54 checkpoint were already under 10 through headings and overlay). 13 `reparent` entries in `split-headings.json`, each with a reason; no heading split, no keep-whole needed. Result: no parent over 10 (largest 10: Cartography, Meteorology, Tourism geography, Environmental management instruments). Migrant: Immigrant and Emigrant under Migrant, Migrant under Migration, rechecked in the merged tree. Open for ontology review: pending proposal `biome` overlaps Core Terrestrial biome. Claude review, Thai labels unverified, no IDs, no ingestion. Gates: run_tests (130), taxonomy tests (12), split/fold `--check`, `audit`, verification gate pass; Playwright checks run in CI.
