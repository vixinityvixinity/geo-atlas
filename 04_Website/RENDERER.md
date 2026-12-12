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

## 664-node local preview

The original weighted baseline is the active local preview. Open [its built entry](../07_Visual_Assets/Previews/atlas-weighted-test-664/dist/index.html) or work from [its source folder](../07_Visual_Assets/Previews/atlas-weighted-test-664/). This copy lives in the canonical workspace under the gitignored visual assets directory and includes the renderer and test fixture. Codex chats opened in this local workspace can use the same copy.

### Archived neighborhood comparison criteria

The neighborhood and Spread candidate was a separate local experiment. The criteria and results below record that comparison.

Compare against the existing weighted preview. Both builds must use identical fixture files, including the 72 Atlas IDs, 592 test records, saved topic assignments, provenance, links and weights. Keep the fixture, builds, screenshots and measurements local. The source records retain their test status.

- Show distinct, named neighborhoods for agriculture, settlement, development and tourism at overview. Allow their anchors to move. Allocate area by membership, keep context-only assignments loose, retain weighted attraction for reviewed links, and separate close pairs locally.
- Provide a preview-only **Spread** control. Increasing spacing must preserve selected focus and relationship data. Returning to 1× must restore the coordinates.
- Draw useful reviewed connections at overview. Give nearby ordinary nodes a chance as the camera pans and zooms. Budget labels separately, protect selected nodes and eligible connections, and support following reviewed links in the inspector. Keep full English and available Thai names readable on a narrow screen.
- Build outlines from subtopic groups or representative member geometry, including branches above 350 nodes. Check path stability under camera gestures and test whether any outline encloses a foreign node center.
- Use the same fixture, viewport, camera zoom and focus for both detail measurements. Report close pairs, nearby ordinary records drawn and independently tappable, label count and frame timing. Treat anchor distance alone as insufficient. Record browser, device emulation, sampling and remaining tradeoffs.

### Archived local comparison on 7 December 2026

Open `atlas-spacing-comparison.html` in the local preview directory alongside `atlas-weighted-test-664` and `atlas-spread-test-664`. The topic picker opens the same concept in both panes. Either pane heading opens its build at full width. In the candidate, rings mark endpoints of the eight reviewed cross-topic links. The inspector lists the other endpoint and its evidence record.

The candidate groups the 603 Human Geography nodes by nine topic anchors. Membership determines each group's area. Direct assignments get the inner sites, and loose placements get the outer sites before weighted relaxation and local collision separation. The remaining Atlas nodes keep their coordinates. Geometry is cached in world space. Separate node and label budgets favor the visible area, and ordinary labels avoid covering dot centers.

**Phone route.** Use Chrome at 390 × 844 CSS pixels, touch enabled and device scale 2. In the comparison select **Tourism**, open the candidate pane heading, tap **Center on map**, then **+** once. Tap **Domestic tourist** just below the center and use **Center on map** to see its English and Thai names together. Use **Search** for `G000046`, tap the result and **Center on map**. Tap the ringed **Tourism as space and time concept**, then **Space** under **Reviewed cross-topic links**. The cited test record is `HUM-03-p0055-x004` and the destination is `G000068`. Return to Tourism and tap **Spread 1×** to expand to **1.5×**. Tap it again to restore the layout.

| Phone measurement | Weighted baseline | Candidate |
| --- | ---: | ---: |
| Pairs of painted centers within 12 CSS px, fitted overview | 268 | 2 |
| Same pairs, Tourism at 0.45× / 0.85× | 37 / 45 | 0 / 0 |
| Nearby ordinary Tourism records drawn at 0.45× | 39 of 166 | 91 of 91 |
| Nearby ordinary records distinctly tappable at 0.45× | 25 of 166 | 76 of 91 |
| Nearby ordinary records distinctly tappable at 0.85× | 47 of 90 | 30 of 31 |
| All labels drawn at 0.45× / 0.85× | 2 / 6 | 12 / 13 |
| JavaScript draw time, median / p95 | 1.1 / 1.4 ms | 1.4 / 2.0 ms |
| Animation-frame interval, median / p95 | 6.9 / 7.1 ms | 6.9 / 7.1 ms |

Nearby means within 110 CSS pixels of the Tourism anchor, with a global score at or below the dataset median. Spacing changes how many records fit in this radius. A distinct tap requires another painted center to be at least 12 CSS pixels away and a center hit to resolve to that record. Overview fits each whole world individually. Timing used the same 371.375 × 696 CSS-pixel canvas at 0.85×, three fresh trials and 60 measured pan frames per trial after warm-up, alternating build order. Chrome 146 ran on Windows with phone emulation. Hardware phone timing remains unmeasured.

A touch pan revealed 24 additional ordinary nodes. All 29 outline paths survived zoom and pan without recomputation. No outline enclosed an unrelated center. The selected Tourism anchor stayed at the same screen point during Spread, and every world position returned on reset. The local candidate directory contains `verify.cjs`, `verification.json` and the comparison screenshot. Run `node verify.cjs` there to repeat the checks on this workstation.
