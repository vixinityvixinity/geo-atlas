# Map stress test

How the map behaves above its current size, and with awkward shapes. All extra items are generated from the real release and are test data. Nothing here writes to Core.

```
export ATLAS_RELEASE_DIST=<built dist>
node 04_Website/regions/stress-fixtures.cjs <folder> [scenario ...]   # makes the test maps (5k to 100k take about 3 minutes)
node 04_Website/regions/stress-map.cjs <folder> [scenario ...] [--phone|--desktop] [--canvas] [--out results.jsonl]
node 04_Website/regions/stress-growth.cjs [size ...]                  # do existing concepts stay where they are?
node 04_Website/regions/stress-phone.cjs <folder> <new folder>        # a page to publish privately and open on a phone
```

Each generated item copies a real concept's fields, description and findings, uses the next free `G` ID and gets connections at the real rate. Scenarios bend one thing at a time at 20,000 items: all growth in one branch, 5,000 subtopics under one concept, 3,000 connections on one concept, five times the connections, a chain 300 levels deep, and long, Thai, unbroken or emoji names.

## Results, 23 December 2026

Main at e58005c (PRs 131, 132 and 133), one run per row, headless Chromium in a container with software graphics. "Phone" is a 390 × 844 view with the processor slowed four times. These show how costs grow. They are not iPhone timings, and frame rates are left out because there is no graphics chip.

| Items on the map | Phone: map appears | Longest freeze at start | First letter in search | Concept text file | Memory after it loads | Topics whose parent is over a screen away |
|---:|---:|---:|---:|---:|---:|---:|
| 5,000 (today 4,837) | 1.0 s | 0.4 s | 85 ms | 4.8 MB | 39 MB | 12% |
| 10,000 | 1.4 s | 0.6 s | 171 ms | 10 MB | 79 MB | 35% |
| 20,000 | 2.0 s | 0.8 s | 313 ms | 20 MB | 158 MB | 56% |
| 35,000 | 4.0 s | 2.0 s | 880 ms | 36 MB | 277 MB | 70% |
| 50,000 | 4.2 s | 2.0 s | 1,407 ms | 52 MB | 394 MB | 76% |
| 100,000 | 8.3 s | 3.9 s | 2,866 ms | 104 MB | 783 MB | 85% |

Memory is JavaScript heap and buffers only. Parent distance is measured at zoom 1 on the phone view.

## What breaks first

1. **Links move the map. Fixed in the lock below.** Adding concepts moves nothing. Adding one link between two existing concepts moved between 0% and 50% of the atlas in eight tries (median about 6%), typically by 90 to 180 units. A batch of links between existing concepts moved nearly everything. `layout-check.cjs` misses this because it holds old links fixed. `layout()` already accepts `opts.prior`, so storing positions would fix it.
2. **The concept text is one file.** Every visit fetches all of it about 1.5 seconds after the map appears. It is the largest download and most of the memory.
3. **Losing the graphics context is permanent.** The map falls back to Canvas and never returns to WebGL, even after the browser restores the context. With links on, a 20,000 item map then drew 0.4 frames a second here, against 53 with links off. At 5,000 it stayed smooth.
4. **Startup.** It grows with links as well as items: 20,000 items with 139,000 links took 3.9 s against 2.0 s with 28,000.
5. **Search** filters and sorts every match on each key press. One letter matches most of the atlas.
6. **The start view thins out.** At 20,000 items a desktop opens below the zoom where subject names show, so 6 names are left out of 32.

## What held

- Script work per frame stayed under 20 ms at the 95th percentile on the slowed phone view up to 100,000 items.
- No overlapping names or dots, page errors or crashes in any size or shape.
- The awkward shapes cost little beyond ordinary growth. Opening the concept with 5,000 subtopics took 0.7 s and the one with 3,000 connections 0.9 s on the slowed phone view. The end of the 300 level chain took 1.8 s, in one run. With long names one frame took 76 ms.

## Position lock

`layout-lock.json` stores where each released concept sits. `precompute.cjs` passes it to `layout()` as `prior`, so only concepts without a stored position are placed, next to their parent. Result with `stress-growth.cjs`: 0% of concepts move for new concepts, for links between existing concepts and for single new links (before: up to 100%). `ATLAS_LOCKED=0` reproduces the old behaviour.

After Core gains concepts: `node 04_Website/regions/lock-positions.cjs` adds the new ones and never rewrites old ones. CI runs it with `--check`. To re-lay the whole atlas on purpose, delete the file and run it again.
