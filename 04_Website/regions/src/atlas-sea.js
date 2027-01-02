/* The sea: what the map shows where there is no land.
 *
 * A graticule that covers the whole stage and re-spaces itself with zoom, and coastline rings around every branch.
 * The grid is one CSS layer moved by the compositor, so a pan repaints nothing. The rings are part of the territory
 * painting and are sized in world units, so a cached picture of the map and a live frame agree. */
(function (root) {
  'use strict';
  const RINGS = [[170, 0.12], [100, 0.2], [45, 0.32]]; // distance from the coast in world units, then strength
  const REACH = 180; // how far past the map's bounds a cached picture must reach to keep its rings
  const INK = { light: '#3f7383', dark: '#7fb2d6' };

  // Draws the rings around `paths`, then lays plain paper under each of them so land never shows sea or grid.
  function coast(ctx, paths, z, dark, paper, zoom = z) {
    if (!paths.length) return;
    const t = Math.min(1, Math.max(0, (zoom - 0.25) / 0.45)), show = 1 - t * t * (3 - 2 * t), width = Math.max(1 / z, Math.min(7, 1.6 / z));
    ctx.save();
    ctx.lineJoin = ctx.lineCap = 'round';
    if (show > 0.02) {
      const all = new Path2D(); for (const p of paths) all.addPath(p);
      // Outermost first: a wide stroke, then all but its outer edge erased again.
      for (const [d, a] of RINGS) {
        ctx.globalCompositeOperation = 'source-over'; ctx.strokeStyle = dark ? INK.dark : INK.light; ctx.globalAlpha = a * show * (dark ? 0.75 : 1); ctx.lineWidth = 2 * d + width; ctx.stroke(all);
        ctx.globalCompositeOperation = 'destination-out'; ctx.globalAlpha = 1; ctx.lineWidth = 2 * d - width; ctx.stroke(all);
      }
    }
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; ctx.fillStyle = paper;
    for (const p of paths) ctx.fill(p, 'evenodd');
    ctx.restore();
  }

  // The graticule behind the map canvas. Lines sit on fixed world positions; a finer set fades in while zooming
  // and becomes the main set when the spacing has doubled.
  function grid(canvas) {
    if (typeof document === 'undefined' || !canvas.parentNode) return () => {};
    const el = document.createElement('div');
    el.className = 'map-sea'; el.setAttribute('aria-hidden', 'true');
    canvas.parentNode.prepend(el);
    let fine = -1, move = '';
    return (ox, oy, z) => { // screen position of the world's origin, and the zoom
      const gap = z * 2 ** Math.ceil(Math.log2(80 / z)); // 80 to 160 px
      // The drawing of the grid stays 100 px apart and is scaled, so panning and zooming repaint nothing.
      const next = Math.round(Math.min(1, (gap - 80) / 80) * 4) / 4;
      if (next !== fine) el.style.setProperty('--fine', fine = next);
      const at = v => (((v + 160) % gap) + gap) % gap;
      const to = 'translate3d(' + at(ox).toFixed(2) + 'px,' + at(oy).toFixed(2) + 'px,0) scale(' + (gap / 100).toFixed(4) + ')';
      if (to !== move) el.style.transform = move = to;
    };
  }
  root.AtlasSea = { coast, grid, REACH };
})(globalThis);
