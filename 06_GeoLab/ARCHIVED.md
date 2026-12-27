# GeoLab V1 (archived 2026-12-27)

The owner set GeoLab aside: it does not fit the atlas yet. Nothing was deleted. Lab sources stay in this folder, the packaged pages in `04_Website/src/geolab` and `03_Atlas_Core/geolab`, and the hosting code in `04_Website/regions/src/atlas-labs.js`. The IDs V000006 to V000011 stay allocated to these labs.

The switch is `"status": "archived"` on those six records in `03_Atlas_Core/data/assets.json`. An archived asset is not shown in the atlas, and the site build ships no lab pages or stills.

## Bring it back

1. In `03_Atlas_Core/data/assets.json` set V000006 to `"external_pending"` and V000007 to V000011 to `"integrated"`.
2. Copy the file to `05_Renderer/data/assets.json` (the two must match), then run `python build.py` in `05_Renderer`.
3. Run `python -B -X utf8 08_Tools/verification/tgeo.py all --gate`, then `python -B -X utf8 08_Tools/build_site.py`.

`08_Tools/sync/check-release.cjs` follows the status: it tests the Dune Wind Lab in the atlas again once a lab is no longer archived.

`04_Website/check-atlas.cjs` still tests the Dune Wind Lab through the legacy viewer, using the frozen Core in `08_Tools/fixtures/core-pre-fill`.
