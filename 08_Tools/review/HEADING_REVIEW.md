# Navigation review of the PR 84 fill preview

All decisions are provisional. The reviewed preview applies the original Sonnet verdicts followed by an offline editorial pass. No further API calls were made.

## Original model review

The 748 navigation headings include 701 new fill headings and 47 retained headings. Sonnet recommended 662 keeps, 39 renames, 3 moves and 44 removals. Removed headings promote their children to the nearest surviving parent. This leaves 704 headings, including 670 fill headings. Of 953 parents, 615 have four to eight children.

The three borderline merges yielded two merges and one separate concept. The nine held proposals yielded two merges, six separate concepts and one drop. The table records the original recommendations.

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

## Editorial review

The [decision file](heading-decisions.json) preserves the model output in `decisions`. The `editorial` section overrides identity decisions before claim and link resolution, then applies placements after heading removals. The 21 new navigation headings carry no claims or permanent IDs. All have four to eight direct children. Of 990 parents, 676 have four to eight children. The 19 existing parents with nine or ten children did not grow.

The regrouping follows subject scope. For example, plate margins and forces now sit under Plate tectonics, while eruption types and deposits sit under Volcanic eruption. Mineral identification and silicate groups move from Integrated geography to Mineral. Earth system science groups Earth spheres, energy, cycles and the critical zone. Settlement geography covers urban and rural settlement, settlement history and land use. The economic geography and globalization proposal sits under Trade and integration within Economic geography.

### Coastal identity

Keep **Marine coastal ecosystem** (`TGN-f85cae2975`) under **Coastal ecosystems** (`TGN-717a2be479`). Both proposals use the same marine definition and cite the same nutrient study, but the broader record also covers [seabird effects on colony soils](https://doi.org/10.1038/s41467-017-02446-8). The [Massachusetts coastal habitat guide, page 47](https://tethys.pnnl.gov/sites/default/files/publications/MA_Coastal_Zone_Management_Policy_Guide.pdf#page=47) distinguishes terrestrial coastal habitats such as dunes above high tide from aquatic habitats. The subtype retains its four claims and the broader record retains five. The twelve identity cases now yield three merges, eight separate proposals and one drop.

### Previously oversized parents

| Parent | After Sonnet | After editorial review |
|---|---:|---:|
| Geology | 45 | 8 |
| Geomorphology | 27 | 7 |
| Climatology | 20 | 7 |
| Biogeography | 20 | 7 |
| Integrated geography | 20 | 5 |
| Hydrology | 19 | 8 |
| Development | 17 | 5 |
| Physical geography | 16 | 8 |
| Meteorology | 15 | 7 |
| Oceanography | 15 | 6 |
| Human geography | 15 | 8 |
| Cultural geography | 15 | 7 |
| Rocks and the rock cycle | 15 | 7 |
| Remote sensing | 14 | 6 |
| Economic geography | 13 | 8 |
| Tourism geography | 13 | 7 |
| Coast | 13 | 7 |
| Soil geography | 12 | 5 |
| Agricultural geography | 12 | 6 |
| Pollution and environmental degradation | 11 | 7 |

## Reproduce offline

Run from the repository root with Python and Node.js. The preview runs the regions layout check on the projected graph in a temporary directory.

```sh
python -B -X utf8 08_Tools/extraction/fill_preview.py --review 08_Tools/review/heading-decisions.json
python -B -X utf8 08_Tools/review/test_heading_review.py
```

The reviewed preview and regions layout check both exit 0.

- 3360 new concepts after excluding unresolved proposals.
- Core would grow from 571 to 3931 concepts.
- 12017 of 12020 source claims pass (6192 Wikipedia-only, 184 on existing concepts). Projected claim count 12698.
- 2324 of 2349 proposed directed links survive endpoint, evidence and duplicate checks. Strength remains unassessed.
- 0 parents exceed ten direct children. No automatic splits.
- Regions layout-check.cjs overall PASS. Projection with 4656 nodes including 725 headings has mean linked distance at 0.80 divided by that at 0.35 of 0.65396336 (limit 0.80). No unrelated staged layer.
- Additional growth checks (nodes / ratio, limit 0.80) — 4656 / 0.70166269, 4656 / 0.70166269, 5000 / 0.69224457, 10000 / 0.70491058, 15000 / 0.70233789, 20000 / 0.69864777.

## Paid run and checkpoint

Running `python -B -X utf8 08_Tools/review/heading_review.py` only inspects the input. Adding `--paid` uses ANTHROPIC_API_KEY and starts or resumes a serial review. A fresh checkout has no local ledger and would incur new charges. Seed 84 fixes batch order. Model output can vary.

The run used claude-sonnet-5-5 and cost $0.391104 across 24 requests including one empty response. The reviewer rechecked identity cases with claims, checked moves against named parents and ancestor paths, and resolved an explicit subtype contradiction for Frozen fog. Later verdicts supersede earlier ones. The ignored .heading-run directory holds the locked run's ledger. Retain it to resume. Each dispatch reserves a conservative input allowance and maximum output against $1.50 at $2/$10 per million input/output tokens. An interrupted request retains its entire reservation on resume.

The [decisions](heading-decisions.json) are keyed by the original preview IDs. A rename stores a new label in `value`. A move or separate concept stores a parent ID. Merges retain the original directed pair. The preview validates coverage and the source tree fingerprint before applying decisions in memory.
