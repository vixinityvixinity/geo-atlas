# Regions map benchmark

## Default WebGL2 and Canvas fallback

The plain Regions URL now prefers WebGL2. Use `?gpu=0` to skip WebGL entirely. If creation fails or the context is lost, Canvas draws the same model using the existing camera. Older opt-in instructions below describe earlier releases.

[Release sweeps](bench-default.jsonl) compare the same 941c884 build and layouts with Canvas forced and with no query string. Each row below uses the first full sweep. Startup runs through the second animation frame after atlas-loaded. Chromium 151 ran on Windows with an RTX 3060. Phone 4× uses a 390 × 844 viewport at DPR 2 and CPU throttling on that same GPU.

| Layout | Profile | Canvas startup ms | WebGL startup ms | Canvas fps | WebGL fps |
|---|---|---:|---:|---:|---:|
| Core (4,837) | Desktop | 515 | 601 | 26.8 | 60 |
| Core (4,837) | Phone 4× | 680 | 1,022 | 8.05 | 60 |
| 100,000 | Desktop | 1,425 | 1,429 | 0.10 | 60 |
| 100,000 | Phone 4× | 12,622 | 5,578 | 0.10 | 60 |

Canvas recorded just one interval at 100k (9.90 s desktop and 9.58 s phone), so 0.10 fps describes a stall. Core starts more slowly with WebGL. The 100k layout has 99,994 hierarchy segments and 79,934 relationships. The sweep turns relationships on for both backends. Both additional WebGL runs per layout and profile also reached 60 fps. Repeat with `--repeat-core` and `--repeat-100k`.

Run `node 04_Website/regions/check-backends.cjs` with ATLAS_RELEASE_DIST set. It compares a map click or tap, ordered search results, the selected concept, inspector content and related edges across the plain URL, Canvas override, unavailable WebGL2 and forced context loss. Set ATLAS_GPU to 1 or 0 to require the respective backend in the regular Regions checks.

## Label uploads during zoom

On a moving WebGL map, new label textures can now span multiple animation frames. Once six milliseconds have elapsed since the start of a frame, uncached names wait for the next frame, with at least one upload allowed to prevent starvation. The renderer retries while work remains. Cached labels, nodes and links continue drawing. Initial and settled views have no upload limit.

Reproduce with the normal GPU sweep followed by `--gpu --repeat-core` and `--gpu --repeat-100k` on bench-map.cjs. Each repeat option runs two extra fresh pages per profile. [Raw timings](bench-labels.jsonl) compare the full graph in 26f5f68 and 8b54fb0 using the same fixtures, Windows, Chromium 151 and RTX 3060 with 4× CPU slowdown. Desktop reached 60 fps in all Core and 100k runs. These runs use a desktop GPU and cannot establish handset performance.

| Phone 4× | FPS before | FPS after | Median startup ms before / after |
|---|---|---|---:|
| Core (4,837) | 59.50 / 59.01 / 59.50 | 60 / 60 / 60 | 1,137 / 1,188 |
| 100k | 60 / 60 / 60 | 60 / 60 / 59.75 | 5,411 / 5,765 |

The 100k center pan had one interval over 25 ms at 0.35 zoom, down from two across the previous run. The 100k pinch replay reached 60 fps in all three trials on both releases. The upload limit targets motion. Startup and individual frame intervals still vary.

## Full graph at every WebGL zoom

As of 015d25c the GPU draws every model node in index order. Each 12-byte instance stores importance or a branch marker, provisional styling and color. Positions come from the same texture as the lines, including drag offsets. The quadtree supplies label candidates and pointer hits. Zoom changes radius, opacity and label tiers. Only offscreen geometry is clipped. The existing relationship toggle starts on with WebGL. Canvas keeps its previous behavior.

The GPU submits every hierarchy edge, including long segments. At high density the link layer uses CSS resolution below zoom 0.26 on high-DPI screens. Crossings use maximum blending. Selection, dots and text retain device resolution. This supersedes the earlier representative-node and heading-only experiments below.

Run the linked sweep, center pan and pinch commands below. Then run `node 04_Website/regions/check-gpu.cjs .site-build/bench/100000.html` after building the preview. Readback checks instance data, counts and nonzero opacity at fit and zoom 0.10, 0.20, 0.26, 0.28, 0.35 and 1.65. The 100k fixture has 99,994 hierarchy links at every level, up from 128 at overview, plus 79,934 relationships. The Core test also picks an unlabeled concept.

[Same-fixture results](bench-all-nodes.jsonl) compare ccfbac8 and 015d25c on Chromium 151, Windows, RTX 3060. Each sweep uses one fresh page. Phone 4× uses the same desktop GPU. The physical phone target remains unverified.

| Scene | FPS before / after | Startup ms before / after | CPU draw p95 ms before / after |
|---|---:|---:|---:|
| Core 4,837 desktop | 60 / 60 | 593 / 609 | 2.0 / 1.2 |
| Core 4,837 phone 4× | 59.75 / 59.50 | 1,079 / 1,137 | 8.5 / 7.2 |
| 100k desktop | 60 / 60 | 1,841 / 1,417 | 3.6 / 1.7 |
| 100k phone 4× | 60 / 60 | 5,786 / 5,276 | 9.7 / 4.2 |

The 100k pinch reached 60 fps on all three pages in each version. Both center runs had two intervals over 25 ms. Median GPU batch time at 0.09 rose from 5.68 to 8.11 ms. The new center run measured 59.75 fps at 0.20 and 0.35 and 60 fps at the other three levels. The 10k opt-in phone startup rose from 1,226 to 1,314 ms. The separate default Canvas gate retains its existing budget.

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
node 04_Website/regions/bench-map.cjs .site-build/bench --canvas
node 04_Website/regions/bench-map.cjs .site-build/bench
```

For a candidate build set ATLAS_RELEASE_DIST to its dist and reuse the same fixture directory. The plain URL requires WebGL2 in this benchmark. Use `--canvas` for `?gpu=0` or `--gpu` for the legacy `?gpu=1` URL. Preparation requires a new directory and takes place outside measurement. It grows the release Core using the existing linked generator (seed 13) and precomputes real layouts and contours. Only disposable files under .site-build change. The runner checks Core payload equality, node count, loaded labels, links and backend.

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

## Motion optimization

[Motion run](bench-motion.jsonl) uses edeb77f. The moving background uses a bounded world bitmap of coarse territory contours. It can look softer than the vector contours that return when motion settles. Nodes, relationship and hierarchy links, selected neighborhoods and label quads stay live. The world index filters fine contour loops on large maps. Links upload on demand, and the label texture starts at 4 MiB and grows to 16 MiB on overflow.

| Nodes | Links | Desktop fps | Phone 4× fps | Phone startup ms | Phone heap MiB |
|---:|---:|---:|---:|---:|---:|
| 4,656 | 2,870 | 60.00 | 57.76 | 1,018 | 12.7 |
| 10,000 | 7,978 | 60.00 | 58.76 | 1,119 | 17.5 |
| 50,000 | 39,961 | 57.76 | 57.76 | 2,624 | 69.9 |
| 100,000 | 79,948 | 56.52 | 56.52 | 4,999 | 125.8 |

At 100k the 4× profile used another 92.6 MiB of backing storage. The 8.6 ms p95 draw and 16.8 ms p95 frame interval coexist with dropped frames. The run did not sustain 60 fps. Core startup and heap usage regressed relative to Canvas. These numbers exclude offline layout, the first activation of links, and settling after the sweep.

## Relationship contrast

[Contrast run](bench-contrast.jsonl) uses 05aed48. Rendering all 79,948 relationship segments with accumulating opacity obscured the underlying map at overview zoom. The relationship batch now uses maximum blending over transparent pixels, then restores normal blending for the hierarchy, selection, nodes and text. At 100k, desktop cadence changed from 56.52 to 56.27 fps and phone 4× from 56.52 to 56.76 fps. Small differences between single runs do not establish a speedup.

## First zoom

[Overview run](bench-overview.jsonl) uses 22cbda4. Reuse the coarse territory background at branch scale even when the map is still. Loading detailed contours preserves the overview when its source loops are unchanged. Measure headings during idle time and generate the paper halo from cached text alpha in the shader.

| Nodes | Desktop fps | Desktop startup ms | Phone 4× fps | Phone startup ms | Phone p95 frame / draw ms | Phone heap / backing MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 4,656 | 60.00 | 581 | 59.75 | 948 | 16.7 / 7.0 | 12.7 / 13.1 |
| 10,000 | 59.50 | 364 | 59.75 | 1,069 | 16.8 / 9.0 | 17.5 / 15.5 |
| 50,000 | 60.00 | 753 | 60.00 | 2,748 | 16.8 / 6.8 | 69.9 / 50.0 |
| 100,000 | 60.00 | 1,362 | 60.00 | 5,072 | 16.7 / 7.2 | 125.8 / 92.7 |

The 100k sweep reached 60 fps on both profiles. [Two additional fresh pages per profile](bench-repeat.jsonl) also reached 60 fps. Reproduce them by passing `--gpu --repeat-100k` to bench-map.cjs. Across the three runs phone-profile startup ranged from 5,068 to 5,242 ms. The shared desktop GPU, cold startup, memory overhead, and absence of a physical-device run still limit the conclusion. Keep the WebGL path opt-in.

## First touch at 100k

For Canvas parity, run `node 04_Website/regions/check-canvas.cjs <before-dist> <after-dist>` on two release directories with the same Core. This uses plain URLs, checks for WebGL requests and compares all node IDs, selected links, label rectangles and inspector sections. With the same 4,656-node payload, 28256d4 and 976f31d produced byte-identical desktop and phone screenshots for overview, Browse, urban geography and search, with zero GL requests. This covers settled frames with reduced motion. Use check-touch.cjs for live gestures.

Run `node 04_Website/regions/bench-input.cjs .site-build/bench` with ATLAS_RELEASE_DIST set as above. Each gesture uses a fresh phone 4× page with WebGL and relationships enabled. Center G000057 at zoom 2, then dispatch a touch through CDP. The drag starts on that concept, must pan the map and settle. The tap must select the right concept, retain all incident links in order and expose a tappable connection after scrolling.

[Gesture results](bench-input.jsonl) measure synchronous processing of the first pointer move past the drag threshold or the tap's pointer up. They exclude subsequent paint and spring animation. Heap and backing storage are sampled after interaction. Each cell below represents one run.

| Release | Drag ms | Tap ms | Heap after tap MiB | Backing after tap MiB |
|---|---:|---:|---:|---:|
| 22cbda4 | 146.3 | 360.1 | 157.9 | 92.4 |
| 9d84f39 | 2.4 | 61.2 | 141.1 | 94.2 |

The WebGL path now constructs compact adjacency arrays at load. The tap still exceeds a frame budget. The [camera sweeps](bench-index.jsonl) use the same release as the second row. On the first 100k phone sweep, startup moved from 5,072 to 5,082 ms and pre-interaction backing storage rose from 92.7 to 94.4 MiB.

On the updated 4,837-node Core, 5504597 and 6b998f3 matched in both test orders across all eight views, including search text and result bounds. Both had zero WebGL requests. With Chromium's default compositor, reversing the order swapped two desktop search image hashes between builds (up to 3/255 in the glass panel). The screenshot test uses software compositing with partial raster disabled for exact PNG comparisons. Performance tests keep their original browser settings.

### Phone sheet after a map tap

On the 4,837-node Core expanded to 100k nodes and 79,934 relationships, a tap at the map center could send a second, synthetic click to the newly exposed sheet toggle. With evidence preloaded this left the sheet closed. A later evidence refresh could mask the problem by reopening it. The GPU phone path now cancels the map touch's default click while the sheet is open and measures its fixed height before populating the lists.

Use the same bench-input.cjs command as above. It also checks the preloaded case, including a separate intentional tap to close the sheet. The [single-run measurements](bench-input.jsonl) on the same Windows 4× profile compare 45febd0 to 0246395. Cold tap dispatch changed from 72.3 to 52.6 ms, drag from 2.8 to 3.2 ms. The preloaded tap took 65.7 ms on 0246395. These measurements exclude layout after dispatch and presentation. Tap time still exceeds one frame.

### Cold pinch on a linked map

Run `node 04_Website/regions/bench-input.cjs .site-build/bench --pinch` with the release and fixtures above. Each run uses three fresh pages on the phone 4× profile. CDP starts and ends a two-finger touch. In between, the page replays pointer moves on each animation frame for four seconds, zooming in and out twice through the normal gesture handler. The links are already enabled. The camera benchmark flag stays off. This measures frame intervals during replay and excludes CDP touch start, release and settling. It cannot measure a handset's input latency or GPU speed.

The first pointerdown previously started inflating inspector evidence during the pinch. WebGL now requests that data when opening a concept. After each replay the test opens Loess and checks the text of claim C000634. The Canvas preload policy is unchanged.

| Release | FPS in three runs | Longest interval per run (ms) | Intervals over 25 ms | Evidence loaded during pinch |
|---|---|---|---|---|
| 0246395 | 52.78 / 52.78 / 53.03 | 283.3 / 283.4 / 283.4 | 3 / 3 / 2 | Yes |
| ccfbac8 | 60 / 60 / 60 | 16.8 / 16.8 / 16.8 | 0 / 0 / 0 | No |

[Input measurements](bench-input.jsonl) use the same 100k fixture and 79,934 relationships. Single cold and preloaded tap dispatch times rose from 52.6 and 65.7 ms to 61.7 and 108.3 ms respectively. Drag dispatch changed from 3.2 to 3.6 ms. The drag test explicitly hydrates evidence after settling to keep memory comparisons consistent.

## Compact line buffers

The [linked sweeps for ffdbbdd](bench-packed.jsonl) include two extra 100k trials per profile after the first eight rows. The comparison with [9d84f39](bench-index.jsonl) uses the same fixtures and desktop GPU. All six 100k pages in each build measured 60 fps. Median startup on the 4× phone profile rose from 4,976 to 5,303 ms. Its p95 draw times ranged from 7.5 to 10.4 ms after packing. Heap remained 125.8 MiB.

| 100k static line buffers | Instances | Original bytes | Packed bytes |
|---|---:|---:|---:|
| Hierarchy | 99,994 | 4,799,712 | 1,599,904 |
| Relationships | 79,948 | 3,837,504 | 1,279,168 |
| Total | 179,942 | 8,637,216 | 2,879,072 |

These sizes come from WebGL buffer queries and exclude textures, dynamic selection, and driver overhead. Each static instance now has two float32 node indices, four color bytes and four style bytes. Selected lines retain full precision. After building the preview and running the GPU benchmark, run `node 04_Website/regions/check-gpu.cjs .site-build/bench/100000.html` to read back and check every endpoint, visibility flag, width, dash period and opacity on both Core and 100k. The readback runs separately from timing.

## Center pans and GPU timing

The four-second sweep moves toward the final node near the boundary of the 100k layout. To stress dense crossings, run `node 04_Website/regions/bench-center.cjs .site-build/bench/100000.html` after bench-map.cjs. The phone 4× profile pans around the map center for four seconds per level, without stopping between levels. Links stay enabled. The zoom steps are instantaneous and include the first rendered frame at each level.

The [center runs](bench-center.jsonl) record FPS, frame p95 and intervals longer than 25 ms. When the driver supports EXT_disjoint_timer_query_webgl2, batch50 and batch95 give elapsed milliseconds for the WebGL clear, relationships, hierarchy, selection and node batches. Text, the Canvas background and browser composition are outside these queries. The runner reads the results after motion ends. Unsupported, disjoint or timed-out GPU timers produce null values. A hidden page, lost backend or missed draw invalidates the run.

At overview zoom below 0.26, the renderer submits the 121 heading links in the 100k fixture and skips the 99,873 hierarchy lines that previously collapsed in the vertex shader. All 79,948 relationships still draw. High-DPI maps with at least 20,000 relationships render that layer at CSS resolution in this zoom range. The same frame uses full resolution for hierarchy, selection, nodes and labels. The temporary color buffer costs about 1.26 MiB for 390 × 844 CSS pixels. Relationships can look slightly softer at overview. Detail renders at device resolution.

| Zoom | Batch median ms before / after | Batch p95 ms before / after | FPS before / after | After frames over 25 ms |
|---:|---:|---:|---:|---:|
| 0.0259 | 14.04 / 4.70 | 15.05 / 11.17 | 60.00 / 60.00 | 0 |
| 0.09 | 15.78 / 5.36 | 17.29 / 7.43 | 60.00 / 60.00 | 0 |
| 0.20 | 6.61 / 4.90 | 7.18 / 5.43 | 59.50 / 59.75 | 1 |
| 0.35 | 5.91 / 5.87 | 6.34 / 9.36 | 60.00 / 60.00 | 0 |
| 1.65 | 3.40 / 3.25 | 3.95 / 3.90 | 59.75 / 59.75 | 1 |

Single center trials on the same RTX 3060 with 4× CPU slowdown compare ffdbbdd to 193441b. At 0.09 the median batch time fell by 66%. At 0.35 p95 increased. The later run still had two intervals longer than 25 ms. The [original sweep repeated on 193441b](bench-fill.jsonl) uses the same hardware. Neither test models a mobile GPU.

## Physical device check

With the release and fixtures above, generate a disposable 100k benchmark. This folder contains synthetic data and must stay separate from the release.

```powershell
node 04_Website/regions/bench-device.cjs .site-build/bench .site-build/device
python -m http.server 8765 --bind 127.0.0.1 --directory .site-build/device
```

On an authorized Android USB test device, forward the loopback port with `adb reverse tcp:8765 tcp:8765`. Open `http://127.0.0.1:8765/` in the phone browser and leave the tab foregrounded. Use `?gpu=0` for Canvas. Save the displayed JSON with model, OS, refresh rate and thermal conditions. Repeat cold and warm. Remove the forwarding with `adb reverse --remove tcp:8765` and stop the server after testing.

The standalone page runs the identical camera sweep without artificial CPU throttling. Its startup includes local transfer. It omits CDP memory measurements. The page displays the result over the map only after the sweep. No device data is sent anywhere.

For the additional 20-second center test, open `http://127.0.0.1:8765/?center=1` in a fresh tab while forwarding is active. Leave that tab in the foreground without interacting. Record the five entries in the center array, including over25ms and the GPU timings when available.
