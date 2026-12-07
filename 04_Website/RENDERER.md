# Continuous atlas renderer

The integrated website opens a single Canvas 2D world. Browsing a branch changes the Explore list and fits its subject area in the camera. Concepts, neighbors, and cross-branch links stay in the same graph. Lightweight overview draws the six branch landmarks in that same world. Search, permanent concept links, the inspector and the Dune Wind Lab use the existing shell.

## Layout and detail

- World positions are keyed by permanent concept ID and computed once per installed dataset from stored layout seeds and bounded relationship-weighted relaxation. Pan, zoom, resize, cluster browsing, and the provisional-link toggle preserve those positions. Drag offsets settle back to their world positions with damped springs. Reduced-motion mode omits the settle animation.
- The embedded offline dataset feeds a live uniform grid for close detail and a set of world-space tile indexes for distant views. The viewport loads local drawing candidates from those indexes. Large views cap rendered nodes and progressively limit links and labels by available screen area. This build still embeds the full Core. A versioned coordinate catalog for successive datasets and separately fetched detail tiles would be follow-up work.
- Verified and provisional relationship visibility retain the Core contract. Assessed strength controls attraction, line weight, and opacity. Null and zero each supply no layout force. Editorial navigation and optional exam relevance retain their own meanings. When density is high, the renderer favors local links and gives selected relationships extra capacity.
- Labels are placed in CSS pixels from measured text. Selection and branch landmarks get first choice of position. The renderer tries alternate anchors and reserves space for visible map controls before suppressing a label. Search, the browse list and the inspector retain full names.

## Benchmarks

[Baseline JSON](renderer-baseline.json) measures the committed website at base commit `8b7c8e206f376a5578346dd8e6c807ac2b4cb8b1`. [Candidate JSON](renderer-candidate.json) uses the same test harness. Both run the real 71-concept graph with all eligible cross-links on, then add deterministic in-memory concepts spread across the six branches, with three weighted synthetic relationships per added concept. Counts in the reports are totals.

The harness runs 1440×900 desktop and 390×844 touch-emulated mobile on the same Windows desktop browser. Each count and viewport has three fresh-page trials, with 20 animation frames sampled during an overview gesture and 20 during a detail gesture. Installation time measures in-memory model work. Ready time measures fixture installation through the first subsequent animation frame. Draw time measures JavaScript inside the render callback. Frame interval also includes browser scheduling and rendering, and can vary with the host refresh rate and load. Mobile numbers describe viewport emulation. Physical-device Safari, battery life and a production dataset at 5,000 concepts remain unmeasured.

Run from the repository root after building `04_Website`.

```powershell
# Optional when Playwright and its default Chromium are already available.
$env:ATLAS_PLAYWRIGHT = 'C:/path/to/node_modules/playwright'
$env:ATLAS_CHROME = 'C:/path/to/chrome.exe'
$env:ATLAS_BENCH_JSON = '04_Website/renderer-candidate.json'
node 04_Website/benchmark-atlas.cjs
```

Pass the path to an earlier website HTML build as the first argument to reproduce a baseline. Set `ATLAS_BENCH_SCREENSHOTS` to an existing directory to capture overview and detail at 71 and 5,000 concepts for both viewports. Use `check-atlas.cjs` for real mouse and touch event coverage and `check-references.cjs` for the claim and finding inspector.
