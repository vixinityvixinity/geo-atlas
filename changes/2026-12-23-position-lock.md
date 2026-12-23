## Map positions locked

- New `04_Website/regions/layout-lock.json` and `lock-positions.cjs`: each concept keeps the position it has, so adding links or concepts no longer moves existing ones (before, one link could move up to half the map, a batch nearly all). Today's layout is locked as is.
- After adding concepts run `node 04_Website/regions/lock-positions.cjs`; CI checks it.
