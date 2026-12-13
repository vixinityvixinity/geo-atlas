# TGeo Atlas

Run `python 08_Tools/build_site.py` from the repository root. See the [release runbook](../00_Master/ADR-site-pipeline.md).

## Legacy integration (deprecated for release)

This is the source for the existing Geography Concept Space site. The original
site export and supplied component archives remain in the central Atlas files.

Run `python build_legacy.py` with Python 3 to build `dist/`. Open `dist/index.html`
with the rest of `dist/` alongside it, or serve that directory as a static site.
The atlas graph and the bundled Dune Wind Lab work without network access.

- `../03_Atlas_Core/data/manifest.json` is the Atlas Core v0.2 entry point. Permanent IDs,
  taxonomy, spatial memberships, editorial navigation and evidence relationships
  retain their separate contracts. The browser build embeds these files as JSON.
- `src/atlas-renderer.js` adapts Renderer v0.3 to the recovered atlas shell,
  theme, drawer and controls. It retains Canvas 2D, local springs, screen-space
  label collision and grid culling across a single world. Cluster browsing fits
  the camera while the Explore list stays paginated.
- `src/geolab/` contains the supplied standalone lab and its original manifest.
  The atlas launches that page from Core asset V000006 on G000015. The legacy
  atlas fragment `#dunes` opens that same concept. The modal returns to the
  concept without leaving the atlas.
- Provisional cross-links are off on load. The Explore control enables them
  and the details view marks them as provisional. Editorial navigation is
  available independently.

Run `python src/validate-core.py ../03_Atlas_Core/data` for the Core structural checks.
Run `node check-atlas.cjs` with Playwright and Chrome or Chromium installed to
check desktop, phone-size touch emulation, the bundled lab, and a separate
in-memory fixture with 10,000 synthetic concepts. Optional `ATLAS_PLAYWRIGHT`
and `ATLAS_CHROME` environment variables point to local installations.

The existing project identity and static output directory live in
`.openai/hosting.json`. The tracked dist here is a test fixture. Never publish it.

The atlas opens in Full atlas view. Turn on Lightweight overview in Explore
for the compact six-branch map. Reset position restores the opening full map. Fit map
fits the current scene. The map keeps concept coordinates fixed while zooming.
Large maps use indexed representatives at distant zoom and switch to individual
concepts near the viewport as you zoom in. Core data is bundled locally.

## Weighted semantic layout

The renderer reads Core relationship strength on its existing 0–1 scale. The
editorial convention is 1.0 fundamental, 0.8 direct, 0.5 significant and 0.2
indirect. Intermediate values are preserved. Missing or null means unassessed
and contributes no equilibrium force. An explicit zero is an assessment.
Line weight and opacity use assessed strength, while the provisional toggle
still controls whether unresolved links are drawn.

Importance is a provisional display estimate. Taxonomic role is the largest
input. Bounded contributions account for the strongest connections, likely
prerequisite relationships and ties to distinct subject categories. Focused
views blend global importance with the local cluster range. Optional
`concepts[].exam_relevance` stores a separate 0–1 editorial score; omitted or
null means unassessed. No actual exam scores have been entered.

Desktop and portrait share a single world. Concepts retain the same positions
across views, zoom levels and resize. Cross-
discipline attraction uses existing Core relationships. The agriculture
example draws toward physical geography through the recorded Delta, Monsoon
and Soil geography relationships while keeping its human-geography color.
Drag uses a fixed return spring with small weight-dependent neighbor tugs.
Contours show a single blended footprint of nearby dots and ties. Very large
branches skip the contour pass, and dense views progressively display at most
520 candidates per frame. The browse hierarchy remains available in Explore.


See [the renderer specification and benchmark protocol](RENDERER.md).
