## Map stress test beyond 20,000 items

- Added `04_Website/regions/stress-*.cjs` and `STRESS.md`: generated maps from 5,000 to 100,000 items plus six awkward shapes, a cost report, a check of whether existing concepts stay in place, and a phone page that times the map on a real device. Test data only. No renderer, Core or release change.
- Found: one new link between existing concepts can move up to half the map, the concept text loads as one growing file, and a lost graphics context never recovers.
