# GeoLab shell 0.2

One layout for every lab. Direction chosen from the layout mockup: the **story** and the **simulation** share one screen, controls live in a **dock**, and the simulation itself is directly manipulable (river: drag the channel).

```
.gl                      full-height grid, sized by its own width (container query), not the viewport
  .gl-stage              simulation: canvases, figcaptions, <dl class="gl-read"> readouts
  aside.gl-story         brand, h1, intro (with .gl-scrub inline numbers), challenge, <details> methods
  .gl-dock               glass tray: button.gl-grip, .gl-bar (always visible), .gl-more (sliders etc.)
```

## Layouts (automatic, one scroll)
- **Narrow, under 46rem wide** (phone, phone sheet, small window): title and intro, then the simulation, then challenge and methods; the control tray is sticky at the bottom (tap or swipe the grip to open sliders). Add `fill` to `.gl-stage` for labs whose canvas fills its stage (flood, longshore, wind).
- **Wide, 46rem or more**: story on the left and scrolls with the page, the simulation stays in view on the right, the tray sits under the story.
- The shell measures the page's own width, so an iframe in a floating atlas window or in a phone sheet picks the layout with no code.

## Theme
The page follows the atlas theme (`data-theme` on the parent page, live), else the device setting. CSS uses `--paper --ink --muted --teal --line --stage --warn`. Canvas code uses `GL.v('--stage')` or `GL.p(light, dark)` at draw time and redraws on `window` event `gltheme`. A lab's own colours go in its CSS as variables with a `:root[data-theme=dark]` override.

## Plugging a lab in
1. Copy the body structure above. Keep your own element ids: simulation code needs no change.
2. Put `/*GL-CSS*/ /*END-GL-CSS*/` inside `<style>` and `/*GL-JS*/ /*END-GL-JS*/` inside its own `<script>` placed before the lab's own scripts, then run `python3 06_GeoLab/Shell/inline.py` (inlines shell css/js into every lab; labs stay single files and work in an iframe or from file://).
3. Readouts: `<dl class="gl-read"><div><dt>..</dt><dd id=..></dd></div>…</dl>` (4 per row, shrinks in small windows).
4. Inline scrubber in story text: `<span class="gl-scrub" data-for="rangeId" data-unit=" W"></span>`. It follows and drives that range input (drag horizontally, arrow keys), so story and controls never disagree.
5. Direct manipulation on the canvas is the lab's job (see river: spring-dragged channel). Keep `touch-action` so scrolling still works on touch, with a toggle if needed.
6. Touch targets 44px, canvases scale to width, no fixed pixel sizes. Check at 390x800, 1280x760 and 460x420, in light and dark.

## Not in the shell yet
Embedding in the map's windows/sheets (owned by the "Open GeoLab inside the atlas" thread) and window resize (another thread). Neither needs changes here: the page reacts to its iframe size.
