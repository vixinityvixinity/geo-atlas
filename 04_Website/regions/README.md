# Atlas regions renderer

Use [the release command](../../00_Master/ADR-site-pipeline.md) for Core only.

## Growth checks

The [seeded layout](../../00_Master/ADR-regions-performance.md) still uses springs for editorial anchors. Each branch keeps its first 512 placements on the perimeter rule. This leaves the current largest branch (295 nodes) unchanged. From the next placement, an assessed strength of at least 0.65 to an already placed neighbor enables a search at the weighted centroid and eight points one base spacing away. If occupied, the existing perimeter search applies. Earlier nodes never move to make room.

Run `node layout-check.cjs` here. Seed 13 compares uniform 0.8 and 0.35 strengths on identical graphs. The ratio limit is 0.78 at 10k, 15k and 20k, with the existing 24-unit spacing check throughout. Each mixed growth case above 5k replays its own first 5k nodes and their internal edges. Absolute displacement by ID must stay within 0.01 world units. Reparenting, changed editorial anchors and reassessed links among existing nodes can change the layout.

For release tests set `ATLAS_RELEASE_DIST` to the built dist and run `node check-touch.cjs` and `node check-perf.cjs`. At 10k the median of five fresh navigations through the populated draw must stay within 400 ms desktop and 1,250 ms on the 4× CPU phone proxy. Findings, claims, finding sources, and every concept or relationship field the map does not read (descriptions, review trail, justifications: see `STARTUP_FIELDS` in `08_Tools/build_site.py`) ship as a hashed `evidence-*.js` file beside `index.html`. A new field the map, Browse or search needs before the inspector opens must be added to that list. A phone release (WebGL, no `#id` or `?data=`) draws its first map from `launch` in the packed geometry and parses Core two frames later or at the first input, so anything that map shows (region names, colour mix) must be in `launch`. The page loads the file once the map has been idle for a moment, or when a concept is opened, and parses it a few milliseconds at a time. Inflated payload text is decoded on first read, not written into the DOM. The shell decodes inline gzip Core and geometry with DecompressionStream. If blob workers are unavailable the same decoder runs on the main thread. Include the hashed contours script for deep territories and fine outlines.

## Historical preview and test datasets

The renderer the owner prefers: one continuous Canvas map in which each branch and subject is an organic shaded region
(`AtlasTerritory`), with a Browse panel, editorial seed positions and a bottom sheet on phones. Its source was lost when the
Dec 8 session ("Redesign Atlas renderer with extracted data") went offline, so it was **recovered on 2026-12-10 from the published
"Geography Atlas preview" artifact** (slug 0572f664-3bd5-4ad9-9fa2-67955f6f9a04) into clean source here. It is additive:
`04_Website/world` (the PR 34 force layout), the existing site, Core and hosting are unchanged. Nothing is merged or deployed.

```
python 04_Website/build_regions.py [--preview DIR] [--out DIR]   # -> regions/dist/index.html (not committed)
node 04_Website/regions/layout-check.cjs [out.json]              # layout gates on real data and synthetic 1,900 / 5,000
node 04_Website/regions/check-regions.cjs [out.json]             # browser comparison with the world renderer (needs both dist builds)
```

`--preview DIR` swaps in another staged layer (`staged.json`, `editorial_queue.json`, `stage_report.json`, optional `positions.json`),
for example the PR 37 provisional pilot preview build; the artifact's pilot content was patched into its HTML by hand and that patch
was never kept, so rebuild it with this flag from the committed pilot outputs, not by editing HTML.

## Files (`regions/src`)

| File | Role |
|---|---|
| `atlas-layout.js` | Hierarchy-first packing: every subtree is one neighbourhood, clear space grows with the common ancestor, Core `layout.json` seeds fix direction, branches are composed side-aware, then a short relaxation (strength springs plus guaranteed separation). Catalogued `prior` positions stay put when a dataset grows. |
| `atlas-territory.js` | Region outlines: zero contour of a distance field around the members, spanning-forest corridors, morphological closing, neighbours push the edge back (except concepts with a recorded relationship into the region). Built once per dataset, never on pan or zoom. |
| `atlas-graph.js` | Model from Core, the staged layer, the 664-record fixture or synthetic growth. |
| `atlas-world.js` | Canvas renderer: cached territory paths, spring camera, elastic drag, collision-aware wrapped Thai/English labels, hit testing, metrics and benchmark hooks. |
| `atlas-app.js`, `atlas-shell.html`, `atlas.css` | Browse, search, inspector, bottom sheet, settings. |

Changes from the recovered code: the relationship spring is the PR 34 strength rubric (rest 20 + 130 (1 - w), stiffness
0.001 + 0.06 w^2, `opts.relation`), more pull rounds (200; each link's pull capped at 50 and each concept's summed pull at 28 w^2 per round, w its strongest assessed relationship, so heavily linked concepts cannot crowd out separation) so strength can show through the separation rules, catalogued
nodes are held by a spring in growth mode, and the brand line is generic.

## Optional record fields

`preview_status: "proposed"` draws a record as provisional. `classification_note` (contested classification, see `03_Atlas_Core/README.md`) shows a footnote in the inspector and lists the concept under every parent it names; its map position stays under the primary parent.

## Results (2026-12-10, headless Chromium, this container)

`layout-check.cjs` (all gates pass): min node spacing 33.6 at 72 concepts and 29.5 at 5,000, 0 pairs under 12 or 20 units,
branch coherence 0.92 to 0.998, 0 orphans, deterministic, Core positions move a median 1.8 units (max 21.9) when the staged layer is added,
and every link at 0.8 sits 0.71 times as far apart as at 0.35 (PR 34 gate: at most 0.8).
Update 2026-12-11 (444-node Core): the ratio rose to 0.83 with the cap of 12 per link; with the per-concept pull budget it is 0.78, nearest pair at 5,000 is 17.4 (was 16.4), layout time unchanged, browser ready at 5,000 about 9 s before and after. Layout time 49 ms (72) to about 3.3 s (5,000, in a Worker in the browser).

Update 2026-12-11 (growth): with a flat budget of 14 the ratio drifted with size (0.78 at 434 concepts, 0.81 at 1,000, 0.86 at 2,000, 0.91 at 5,000, 0.94 at 10,000) because every long link saturated at the same pull. The budget now scales with the strongest relationship's w^2 (28 w^2): 0.75, 0.72, 0.75, 0.78, and 0.82 at 10,000, with 5,000-node spacing unchanged (nearest 17.9; budget 32+ drops it below 14). `layout-check.cjs` grows the Core + staged graph with the real Core's link pattern (57% same subject, 21% same branch, 22% across, 1.6 links per concept) and gates the ratio at 1,000, 2,000 and 5,000. Beyond about 8,000 concepts the ratio passes 0.8 again; going further needs relationship-aware placement in the packing stage, not more pull.

`check-regions.cjs` compares both renderers on the same data (desktop 1440x900 and 390x844 phone, 0 page errors, 0 label overlaps,
0 labels under controls). At 5,000 concepts the regions renderer's frame p95 is 33 ms desktop and 33 ms phone (display refresh) against 683 and 600 ms
for the world renderer, with 290 regions; draw p95 about 14 ms. The trade is startup: ready after 7.2 s at 5,000 (world: 1.3 s), 0.3 s at 72 (world: 0.1 s).
Limits: emulated viewport, no physical-device timings, `check-world.cjs`-style touch gesture coverage is not yet ported to this renderer
(the interaction code is the same lineage but unverified here beyond one wheel plus drag), and the 5,000-concept layout still runs on the main thread when Workers are unavailable.

## Open decisions for the owner

1. Adopt this renderer over `world` (replace) or keep both until gestures are ported and tested.
2. Startup at 5,000 concepts (7 s): precompute and ship coordinates (the catalogue `positions.json` path already supports `fixed`).
