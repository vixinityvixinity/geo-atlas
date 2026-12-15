# Sonnet review of the PR 84 fill preview

All decisions are provisional. The 748 navigation headings include 701 new fill headings and 47 retained headings. Sonnet recommended 662 keeps, 39 renames, 3 moves and 44 removals. Removed headings promote their children to the nearest surviving parent. This leaves 704 headings, including 670 fill headings. Of 953 parents, 615 have four to eight children.

The three borderline merges yielded two merges and one separate concept. The nine held proposals yielded two merges, six separate concepts and one drop. Check the proposed marine coastal ecosystem merge before ingestion because the target may include nonmarine habitats.

| Proposal | Verdict | Target or suggested parent |
|---|---|---|
| Sustainable development | keep separate | Sustainability |
| Landform | keep separate | Geomorphology |
| Endangered language | keep separate | Language endangerment |
| International waters | drop | — |
| economic geography and globalization | keep separate | Economic geography |
| Frozen fog | keep separate | Fog |
| Food loss and waste | keep separate | Food systems |
| Stage (hydrology) | merge | Water level |
| cultural geography and regional identities | merge | Cultural geography |
| tourism and tourism management | keep separate | Tourism development |
| Marine coastal ecosystem | merge | Coastal ecosystems |
| Watershed management | merge | Catchment management |

The proposed parent Food systems was itself removed. Food loss and waste therefore appears under the renamed parent Food systems and alternatives.

## Reproduce offline

Run from the repository root with Python and Node.js. The preview runs the regions layout check on the projected graph in a temporary directory.

```sh
python -B -X utf8 08_Tools/extraction/fill_preview.py --review 08_Tools/review/heading-decisions.json
python -B -X utf8 08_Tools/review/test_heading_review.py
```

The reviewed preview exits 1 because 20 parents have more than ten children. No automatic splits were applied. The unmodified preview exits 0. Its counts match PR 84 and its local layout ratio is 0.59653727 compared with 0.65825439 in the archived report.

- 3359 new concepts after excluding unresolved proposals.
- Core would grow from 571 to 3930 concepts.
- 12017 of 12020 source claims pass (6192 Wikipedia-only, 184 on existing concepts). Projected claim count 12698.
- 2324 of 2349 proposed directed links survive endpoint, evidence and duplicate checks. Strength remains unassessed.
- 20 parents exceed ten direct children. No automatic splits.
- Regions layout-check.cjs overall PASS. Projection with 4634 nodes including 704 headings has mean linked distance at 0.80 divided by that at 0.35 of 0.60815526 (limit 0.80). No unrelated staged layer.

### Parents above ten children

- Geology (45)
- Geomorphology (27)
- Climatology (20)
- Biogeography (20)
- Integrated geography (20)
- Hydrology (19)
- Development (17)
- Physical geography (16)
- Meteorology (15)
- Oceanography (15)
- Human geography (15)
- Cultural geography (15)
- Rocks and the rock cycle (15)
- Remote sensing (14)
- Economic geography (13)
- Tourism geography (13)
- Coast (13)
- Soil geography (12)
- Agricultural geography (12)
- Pollution and environmental degradation (11)

## Paid run and checkpoint

Running `python -B -X utf8 08_Tools/review/heading_review.py` only inspects the input. Adding `--paid` uses ANTHROPIC_API_KEY and starts or resumes a serial review. A fresh checkout has no local ledger and would incur new charges. Seed 84 fixes batch order. Model output can vary.

The run used claude-sonnet-5-5 and cost $0.391104 across 24 requests including one empty response. The reviewer rechecked identity cases with claims, checked moves against named parents and ancestor paths, and resolved an explicit subtype contradiction for Frozen fog. Later verdicts supersede earlier ones. The ignored .heading-run directory holds the locked run's ledger. Retain it to resume. Each dispatch reserves a conservative input allowance and maximum output against $1.50 at $2/$10 per million input/output tokens. An interrupted request retains its entire reservation on resume.

The [decisions](heading-decisions.json) are keyed by the original preview IDs. A rename stores a new label in `value`. A move or separate concept stores a parent ID. Merges retain the original directed pair. The preview validates coverage and the source tree fingerprint before applying decisions in memory.
