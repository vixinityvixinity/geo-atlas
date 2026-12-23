## Map returns to fast drawing after graphics memory loss
- When the phone takes WebGL memory away, the map still falls back to Canvas at once, then builds a fresh WebGL layer (retries at 0.3, 0.9, 2.7 and 8.1 s, waiting while the page is hidden). Camera, selection and labels are kept. `check-backends.cjs` "lost" mode now asserts the return to WebGL in the same place.
