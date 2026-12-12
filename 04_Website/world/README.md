# Atlas World renderer (deprecated for release, comparison only)

A successor to the Renderer v0.3 candidate in `../src`. It is a separate, additive
build (uild_world.py is deliberately not named uild.py, so the workspace rebuild gate, which copies a build folder in isolation, does not treat it as a self-contained build): the existing site, `04_Website/dist` and the hosting configuration are not
touched. Nothing here is merged to a deploy path until the owner approves it.

```
python ../build_world.py   # -> dist/index.html (reads ../src/data Core copy, data/staged, ../src/geolab)
node layout-check.cjs      # layout quality gates on real data and synthetic fixtures; exits 1 on regression
node check-world.cjs       # interaction regression: mouse, real touch events (drag, flick, pinch, tap, cancel), reduced motion, determinism
python -m unittest discover -s ../../08_Tools/atlas_world -p "test_*.py"
```

## What the map shows

| Layer | Status in the map | Where it comes from |
|---|---|---|
| Core concepts (`G…`) | production nodes, solid dots | `03_Atlas_Core/data`, unchanged |
| Proposed concepts (`TGP-…`) | hollow dots, labelled "pending editorial approval" | `data/staged/staged.json` |
| Attached knowledge (definitions, examples, figures, classifications, terms, formula) | shown in the concept's *Textbook records* section, never as nodes | same file |
| Index-only items with no concept, held items, ontology questions, withdrawn records | not on the map; listed in the *Editorial queue* panel | `data/staged/editorial_queue.json` |

Obsolete racial categories are index-only historical source records. A guard in the
staging script refuses them as concepts, and a test checks the output.

## Data integration (`08_Tools/atlas_world/stage_dataset.py`)

Deterministic and read-only on its inputs (the private controller-run decisions and
Core). It never writes to `03_Atlas_Core`. Re-running it against the same inputs gives
byte-identical output (`test_stage.py`).

Of 594 editorially approved items: 381 attach to a concept, 4 attach to the parent Core
concept their ontology decision names, 189 stay index-only with no concept, 19 wait on an
open ontology question and 1 is under an editorial hold. 190 proposed concepts are staged
(each cited by at least one approved item); 79 approved relationships between nodes are
carried as `provisional`. One proposal (Von Thünen) merges into Core by label (see `stage_report.json`).

Von Thünen is Core concept `G000073` on main. The staged copy is therefore dropped and its
items and relationship re-point to `G000073`. One of its items has an editorial hold
(forestry placement needs a scientific check) and stays in the queue, not on the concept.

## Layout (`src/atlas-layout.js`)

One continuous space. No containers, islands or circular groups.

- Nodes are inserted outward by a spiral search on a spatial-hash occupancy grid, so every
  node lands in the nearest free spot to where its parent and its relationships want it.
- Branches get wedge-weighted axes. Siblings fan around the parent, ordered by affinity.
- Relationship springs respond to the strength of a link, not only to its existence: a link stops pulling inside a rest length of 20 + 130 x (1 - strength) units and its stiffness grows as 0.001 + 0.06 x strength squared (`opts.relation` overrides these). With every link at 0.35 versus every link at 0.8 on Core plus staged, linked pairs sit 107 versus 68 units apart (ratio 0.64; the previous constants gave 0.85) and `layout-check.cjs` fails above 0.8. Null strength is still a weak 0.15.
- Relationship attraction and short-range repulsion relax the result with capped movement,
  then a positional separation pass guarantees minimum spacing.
- Textbook co-occurrence (records on the same page) adds weak layout-only affinity. These
  pairs are never drawn and are not relationship claims.
- Stability: Core positions are the seed when staged nodes are added. Everything is
  deterministic (hash-seeded), so the same data always produces the same map.
- Above 900 nodes layout runs in a Worker.

## Rendering and interaction (`src/atlas-world.js`)

Canvas 2D. Every node is always drawn at every zoom. Detail is progressive: far out the
map shows dots plus a few region labels, and labels fade in with a collision grid as zoom
increases. Labels are simplified (shortened) rather than hiding nodes. Camera is a
critically damped spring in log-zoom, with velocity-aware inertia, rubber-banding at the
edges, an elastic tug on neighbours while dragging, and tap-to-zoom when a tap lands on
overlapping dots. All motion is interruptible. On phones the inspector is a bottom sheet;
on desktop it is a side panel. Search covers English, Thai, ids, aliases and record text
(diacritic-insensitive). GeoLab opens from G000015 as before. Source references remain in
each concept's *Textbook records* and *References*.

## Measurements

Real data: Core (72), Core plus staged proposals (262), and every approved record drawn as
a node (666, a *reference fixture*, not production). Synthetic fixtures (1,900 and 5,000)
are deterministic growth from the real graph and exist only to test scale. The preview's
Preview data panel labels each one.

Layout (node, `layout-check.cjs`, world units, 12 units is the dot-overlap threshold):

| Dataset | Nodes | Layout ms | Nearest pair | Pairs under 12 | Same-branch neighbours | Orphans |
|---|---|---|---|---|---|---|
| Core | 72 | 39 | 26.5 | 0 | 0.82 | 0 |
| Core + staged | 262 | 112 | 24.2 | 0 | 0.94 | 0 |
| Records (real fixture) | 666 | 127 | 18.6 | 0 | 0.97 | 0 |
| Synthetic | 1,900 | 353 | 15.0 | 0 | 0.97 | 0 |
| Synthetic | 5,000 | 1,305 | 22.7 | 0 | 0.96 | 0 |

Rendering, fit-all view, Chromium pane with desktop CPU. "Mobile" is a 375x812 emulation
on the same desktop CPU, so its timings are not phone timings.

| Dataset | Nodes | Desktop labels / draw ms avg (p95) | Mobile labels / draw ms avg (p95) | Overlapping dots desktop / mobile |
|---|---|---|---|---|
| Core | 72 | 61 / 0.74 (1.7) | 20 / 0.92 (1.7) | 0 / 0 |
| Core + staged | 262 | 91 / 1.47 (3.9) | 7 / 1.55 (2.9) | 0 / 0 |
| Records (real fixture) | 666 | 114 / 2.94 (8.0) | 22 / 3.14 (7.1) | 0 / 86 |
| Synthetic | 1,900 | 53 / 5.52 (11) | 14 / 4.73 (11.5) | 8 / 1,854 |
| Synthetic | 5,000 | 34 / 7.50 (12.8) | 7 / 5.19 (9.6) | 1,401 / 11,957 |

Label collisions were 0 in every run. Against the Renderer v0.3 baseline on the same 664
records (same pane): 219 of 664 nodes painted, 6 labels and 45 close pairs, versus all 666
painted, 114 labels and 0 close pairs now. Average draw time rose from 1.6 to 2.9 ms, which
leaves about 13 ms of a 60 Hz frame free.

Limits, stated plainly:
- Frame-interval timings in the pane are unreliable (the pane throttles animation frames),
  so only draw time is reported. No physical-phone or Safari measurements exist yet.
- At full zoom-out a 5,000-node map is dense on any screen and a 666-node map is dense on a
  375 px-wide phone (86 overlapping dots, tap targets overlap). Zooming resolves this, and a
  tap on overlapping dots zooms in to disambiguate. Nodes are never hidden to avoid it.
- The record fixture labels are raw record ids for items that have no concept label. That
  is a fixture artefact, not a production label.
