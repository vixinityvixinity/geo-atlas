### No point dragging; smaller soil diagrams; stuck touches recover

- Dragging a map dot no longer moves it: a drag anywhere pans, a tap still opens the concept.
- Three diagrams were shown at full size (Soil Salinization colour and grayscale, about 19.5 million pixels each, and the corestones figure). The atlas now shows copies no larger than 2048 px from `03_Atlas_Core/visuals/display/` (`08_Tools/diagrams/display_copies.py`); the source files are unchanged and the build stops if an oversized image has no copy.
- A touch whose lift never reaches the page no longer blocks the map until a reload.
- The freeze reported on an iPad was not reproduced in Chromium, so these two changes are likely causes, not a confirmed fix.
