## Two publish checks no longer fail by chance on Windows

`check-map-notes.cjs` measured the Done button while it was still pressed (scale .97) on Windows and reported it had moved. It now waits for the press to end; the position comparison is unchanged and still exact. No change to the atlas itself.

The motion check could also fail on Windows ("a 1% zoom drew 55 of 51 names again"): the full name atlas was emptied on the very step being measured. The check now measures the next 1% step when that happens.
