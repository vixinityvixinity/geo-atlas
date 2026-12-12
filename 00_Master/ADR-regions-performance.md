# Regions geometry and startup budgets

Proposed 12 December 2026 against main `91bbcb7`. This extends the [site pipeline](ADR-site-pipeline.md) and keeps one Canvas renderer and the exact embedded Core.

## Measurements

Local Chromium 143 headless, Node 24, seed 13. Times in milliseconds. Desktop used 1440 × 900. The phone proxy used 390 × 844, DPR 2, touch and Chromium 4× CPU throttling. Each navigation used a fresh context and a local file. Readiness spans navigation through the frame after the first populated draw. Baseline values are individual runs. New startup values are medians of three. These exclude network transfer and cannot certify real phone performance.

| Graph nodes | Desktop before | Desktop after | Phone proxy before | Phone proxy after | Node positions before | Node positions after | Node contours before | Node contours after |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 1,225 | 181 | 2,514 | 556 | 551 | 53 | 270 | 278 |
| 5,000 | 6,307 | 196 | 14,725 | 721 | 2,560 | 42 | 1,000 | 1,872 |
| 10,000 | 20,944 | 278 | 48,433 | 1,262 | 8,790 | 80 | 1,980 | 5,949 |

The browser test grows the Core graph with `growLinked`, projects extra nodes back to concepts, navigation, memberships and relationships, and substitutes the test payload in a temporary release shell. The baseline used the original shell with the same generated graph and no cached geometry. Synthetic nodes carry short labels and no extra claims. Counts include navigation headings. The separate Node profile grows Core plus staged data, as in the original strength test. Position time excludes graph construction and outline generation.

At 10k the old uniform strong/weak mean linked-distance ratio was 0.8011. The mixed graph had minimum spacing 27.6, so this seed did not reproduce a mixed-strength overlap. The new ratios are 0.731, 0.715, 0.737, 0.760, 0.772 and 0.797 at 1k, 2k, 5k, 10k, 15k and 20k. The 10k mixed minimum is 24.0 world units and the all-strong minimum is 24.0. No tested pair fell below 20. The 10k mixed branch coherence was 0.982.

## Decision

The old launch path built the graph twice, repeatedly scanned all relationships and navigation for each concept, and awaited worker layout and contour tracing. The clean release build now passes the checked embedded data to `04_Website/regions/precompute.cjs` in the archived revision. It runs the same graph, layout and territory modules used by previews. IDs, graph ranks, positions and coarse loops live in a separate inline JSON slot. Full outlines load after the first draw from a content-addressed script included in the release hashes. All geometry is disposable. Rebuilding from the same checkout requires no external position catalogue. Search indexing waits for search.

Pack and relax just the seeded editorial anchors, roots and their parent chains. Leave a fixed amount of room around these anchors independent of the final population. Place remaining concepts in stable graph order, placing a missing parent first. Each placement contributes eight candidate spots to its branch with a phase derived from the permanent ID. Minimize squared distance to a weighted centroid of parent and already placed neighbours. An assessed link contributes 10 times the sixth power of its strength so weak links rarely override the parent. The strongest prior assessed link reduces clearance radius from 19 toward a hard floor of 12. A 17-unit maximum passed through 10k but exceeded the strength limit at 15k. Reserving two more units around weakly connected nodes kept the ratio below 0.8 for seeds 13, 17 and 23 through 20k in local checks. A grid rejects occupied candidates, including a 48-unit cross-branch clearance. Enclosed branches can grow a new island. The old global pull budget affected every node and could overwhelm separation. It now applies only to the small seed skeleton.

The append test keeps links between old IDs unchanged, adds 15,000 nodes and compares absolute positions without recentering or a prior file. Maximum shift was zero. Seed changes, taxonomy edits, inserting earlier IDs or reassessing existing links can move nodes. Growth preserves prior positions at the cost of longer tree edges. At 10k the mean increased from 192 to 731 units and tracing contours cost more at build time. Long edges are available on selection, with local hierarchy lines added at detail zoom. Monitor these tradeoffs on larger real graphs.

## Interaction and checks

The renderer transforms a bounded bitmap of the overview during camera motion and paints labels at screen resolution. It restores live vectors, semantic detail and collision placement at rest. Selected links and elastic displacement use live geometry. Only held nodes and neighbours relax in the browser. A preview without baked geometry retains the worker path.

At 10k the two-second camera sweep measured 95th percentile draw times of 2.1 ms desktop and 1.8 ms phone proxy. Frame intervals at the 95th percentile were 16.8 and 16.7 ms. The mean intervals were 18.27 and 19.53 ms, respectively. Occasional long frames remain. A 60 Hz draw budget does not guarantee 60 displayed frames every second.

Run `node 04_Website/regions/layout-check.cjs` and then `python 08_Tools/build_site.py` on a clean commit. Set `ATLAS_RELEASE_DIST` to the built dist and run `node 04_Website/regions/check-touch.cjs` and `node 04_Website/regions/check-perf.cjs` with Playwright Chromium installed. CI rejects a median at or above 800 ms desktop or 1,500 ms phone proxy, p95 drawing above 16.7 ms, a position solve above 3 seconds, spacing below 24 units, coherence below 0.8, append movement above 0.01, or a uniform 0.8 versus 0.35 distance ratio above 0.8. Frame intervals are reported separately because compositor scheduling depends on the runner. The gate retains the original seeded link generator and tests both uniform doses and mixed weights. Revert the performance commits together to restore the previous release path. No data migration is necessary.
