## Release site shows diagrams again; phone buttons follow the sheet
- `build_regions.py --core-only` (the release build) had excluded `diagrams.json`, so concept Overviews such as Meander (G001002, VIS-P002) lost their diagrams on the live site. Diagram links are now embedded in every build (in the release they travel in the lazy evidence file, so startup time is unchanged).
- Phone: Reset position and zoom buttons ride the bottom sheet's spring (`--sheet-follow`, set each frame) instead of a separate 0.3 s `bottom` transition.
