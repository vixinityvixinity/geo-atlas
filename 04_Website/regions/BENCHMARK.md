# Regions map benchmark

## Default phone startup

Run `node 04_Website/regions/check-perf.cjs` after setting ATLAS_RELEASE_DIST as below. Leave ATLAS_GPU unset. The existing gate includes first map drawing and labels, with five fresh navigations per size and profile. Its 10k phone budget remains 1,200 ms.

On Windows with Playwright 1.62.1, Chromium 151.0.7922.34 and the i5-12400, the default 10k phone 4× median on c55e3f1 was 1,401 ms (1,413, 1,406, 1,399, 1,401, 1,397). The original benchmark-only change a91672b used the same renderer. On 6e74922 the median was **777 ms** (718, 783, 732, 783, 777). Desktop 10k took 316 ms on 6e74922. These local results are separate from hosted CI timings.

The plain phone release can paint the exact light-theme fitted Canvas base in a worker while Core inflates. The main thread still positions labels. Below 0.15 zoom only branch names are visible. Complete records, relationship indexes and the closed Browse sheet can wait until after paint. An earlier input or API read synchronously completes hydration. The first-map timing excludes that deferred work. A mismatched camera discards the bitmap. Dark theme, deep links, unsupported workers, the GPU opt-in and local previews use the ordinary loading path.

## Reproduce the linked sweeps

Use the release builder and Playwright version from verify.yml (1.62.1). Run in a clean checkout from the repository root.

```powershell
python -B -X utf8 08_Tools/build_site.py
$env:ATLAS_RELEASE_DIST = ".site-build/$(git rev-parse HEAD)/dist"
node 04_Website/regions/bench-fixtures.cjs .site-build/bench
node 04_Website/regions/bench-map.cjs .site-build/bench
```

For a candidate build set ATLAS_RELEASE_DIST to its dist and reuse the same fixture directory. Pass `--gpu` to bench-map.cjs for the opt-in renderer. Preparation requires a new directory and takes place outside measurement. It grows the release Core using the existing linked generator (seed 13) and precomputes real layouts and contours. Only disposable files under .site-build change. The runner checks Core payload equality, node count, loaded labels, links and backend.

Each JSON line after the environment describes one fresh page. Desktop is 1440 × 900 at DPR 1. Phone is 390 × 844 with touch, DPR 2 and 4× CPU slowdown. Both use the host GPU. Headless browser frame cadence does not establish physical phone performance.

- Startup measures navigation through two animation callbacks after atlas-loaded, including first map drawing. Detailed contours load lazily.
- Once detail is ready, enable relationships and drive the live camera for four seconds from overview to an occupied detail location and back. FPS counts animation frame intervals with redraws. Frame p95 includes scheduling and compositing delays. Draw p95 measures CPU time spent in the map frame callback. Both are in milliseconds.
- Heap and backing storage are CDP Runtime.getHeapUsage after garbage collection, in MiB. They exclude GPU memory, process overhead and peak transients.
- Results are single runs for comparison. Repeat runs on the target hardware before deciding on rollout.

[Canvas baseline](bench-canvas.jsonl) uses main at c55e3f1. This harness changes no production code. The release and drawing path are identical before and after adding it.

At 100k, each Canvas run exhausted the four-second window in the first overview frame with relationships enabled. These two rows measure that stall alone. They do not characterize detail motion or the default links-off experience.

## WebGL2 experiment

[First WebGL run](bench-webgl.jsonl) uses 9dd0221. Add `?gpu=1` to the regions URL. The original canvas owns pointer events, territory contours, camera springs, layout and label placement. A transparent WebGL2 canvas above it draws instanced segments, dots and shaped text blocks. The quadtree collapses distant cells to representatives while retaining landmarks, selected and displaced nodes. The position texture lets relationship lines follow dragged nodes. Context loss returns to Canvas.

Set ATLAS_GPU=1 when running the regions browser checks to require the WebGL backend. Run check-gpu.cjs against the preview build for context loss, unavailable WebGL2 and semantic zoom. The separate world build is unchanged. Keep Canvas as default pending the full performance and interaction gates.
