## Done button position check no longer reads mid-press

`check-map-notes.cjs` measured the Done button while it was still pressed (scale .97) on Windows and reported it had moved. It now waits for the press to end; the position comparison is unchanged and still exact. No change to the atlas itself.
