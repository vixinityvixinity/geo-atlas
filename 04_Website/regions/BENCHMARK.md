# Regions map benchmark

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
