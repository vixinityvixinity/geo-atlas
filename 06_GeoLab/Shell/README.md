# GeoLab shell 0.1

One layout for every lab. Direction chosen from the layout mockup: the **story** and the **simulation** share one screen, controls live in a **dock**, and the simulation itself is directly manipulable (river: drag the channel).

```
.gl                      full-height grid, sized by its own width (container query), not the viewport
  .gl-stage              simulation: canvases, figcaptions, <dl class="gl-read"> readouts
  aside.gl-story         brand, h1, intro (with .gl-scrub inline numbers), challenge, <details> methods
  .gl-dock               glass tray: button.gl-grip, .gl-bar (always visible), .gl-more (sliders etc.)
```

## Layouts (automatic)
- **Narrow, under 46rem wide** (phone, phone sheet, small window): stage on top (46%), story scrolls below, dock is a bottom tray. Drag the grip up/down or tap it.
- **Wide, 46rem or more**: stage left, story right, dock floats over the stage. Tap the grip to open, drag it to move the dock. Closed by default so it never hides the simulation.
- The shell measures the page's own width, so an iframe in a floating atlas window or in a phone sheet picks the right layout with no code.

## Plugging a lab in
1. Copy the body structure above. Keep your own element ids: simulation code needs no change.
2. Put `/*GL-CSS*/ /*END-GL-CSS*/` inside `<style>` and `/*GL-JS*/ /*END-GL-JS*/` inside its own `<script>`, then run `python3 06_GeoLab/Shell/inline.py` (inlines shell css/js; labs stay single files and work in an iframe or from file://). Add the lab file to `labs` in `inline.py`.
3. Readouts: `<dl class="gl-read"><div><dt>..</dt><dd id=..></dd></div>…</dl>` (4 per row, shrinks in small windows).
4. Inline scrubber in story text: `<span class="gl-scrub" data-for="rangeId" data-unit=" W"></span>`. It follows and drives that range input (drag horizontally, arrow keys), so story and controls never disagree.
5. Direct manipulation on the canvas is the lab's job (see river: spring-dragged channel). Keep `touch-action` so scrolling still works on touch, with a toggle if needed.
6. Touch targets 44px, canvases scale to width, no fixed pixel sizes. Check at 390x800, 1280x760 and 420x420.

## Not in the shell yet
Embedding in the map's windows/sheets (owned by the "Open GeoLab inside the atlas" thread) and window resize (another thread). Neither needs changes here: the page reacts to its iframe size.
