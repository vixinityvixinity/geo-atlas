/* Painted map theme: each subject gets its own texture inside its branch's territory.
 *
 * A texture is a small tile, drawn once and repeated in world units, so painting costs one fill per subject and
 * is part of the very first map: there is nothing to load and nothing laid over the canvas. The textures are
 * presets by name; SUBJECTS only says which one a subject starts with. */
(function (root) {
  'use strict';
  const TILE = 320, WORLD = 420; // tile pixels, and the world units one tile covers
  const TAU = Math.PI * 2, GRID = 256; // motifs are laid out on a 256 unit square
  const rand = seed => () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  // Draws one motif and its copies across the tile's edges, so the repeat has no seams.
  const wrap = (c, x, y, f) => { for (const dx of [-GRID, 0, GRID]) for (const dy of [-GRID, 0, GRID]) { c.save(); c.translate(x + dx, y + dy); f(); c.restore(); } };
  // Jittered grid of spots, so motifs spread evenly without lining up.
  const spots = (n, seed, f) => { const q = rand(seed), s = GRID / n; for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) f((i + .2 + .6 * q()) * s, (j + .2 + .6 * q()) * s, q); };
  const line = (c, pts) => { c.beginPath(); c.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) c.lineTo(pts[i][0], pts[i][1]); c.stroke(); };
  const dot = (c, x, y, r) => { c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); };

  const PRESETS = {
    mountains: (c, ink, lite) => spots(3, 11, (x, y, q) => { const w = 26 + q() * 18; wrap(c, x, y, () => {
      c.fillStyle = ink; c.beginPath(); c.moveTo(-w, w * .45); c.lineTo(0, -w * .6); c.lineTo(w, w * .45); c.fill();
      c.fillStyle = lite; c.beginPath(); c.moveTo(0, -w * .6); c.lineTo(-w * .28, -w * .3); c.lineTo(0, -w * .36); c.lineTo(w * .26, -w * .32); c.fill(); }); }),
    strata: (c, ink, lite) => { c.lineWidth = 7; for (let k = 0; k < 6; k++) { const y = k * GRID / 6 + 14; c.strokeStyle = k % 2 ? lite : ink;
      for (const dy of [-GRID, 0, GRID]) { c.beginPath(); for (let x = 0; x <= GRID; x += 8) c[x ? 'lineTo' : 'moveTo'](x, y + dy + Math.sin(x / GRID * TAU + k) * 10); c.stroke(); } } },
    water: (c, ink) => spots(4, 23, (x, y) => wrap(c, x, y, () => { c.strokeStyle = ink; c.lineWidth = 4; c.beginPath(); c.moveTo(-22, 0); c.bezierCurveTo(-11, -11, -2, -11, 0, 0); c.bezierCurveTo(9, 11, 17, 11, 24, 0); c.stroke(); })),
    swell: (c, ink, lite) => spots(3, 29, (x, y) => wrap(c, x, y, () => { c.lineWidth = 4; for (let k = 0; k < 3; k++) { c.strokeStyle = k === 1 ? lite : ink; c.beginPath(); c.arc(0, k * 11, 27, Math.PI * 1.15, Math.PI * 1.85); c.stroke(); } })),
    clouds: (c, ink, lite) => spots(3, 31, (x, y, q) => { const k = .8 + q() * .5; wrap(c, x, y, () => { c.fillStyle = q() < .6 ? lite : ink; c.beginPath(); c.arc(-15 * k, 4, 12 * k, 0, TAU); c.arc(0, -4 * k, 17 * k, 0, TAU); c.arc(17 * k, 4, 11 * k, 0, TAU); c.rect(-15 * k, 4, 32 * k, 11 * k); c.fill(); }); }),
    trees: (c, ink) => spots(4, 37, (x, y, q) => { const k = .75 + q() * .5; wrap(c, x, y, () => { c.fillStyle = ink; c.beginPath(); c.arc(0, -8 * k, 12 * k, 0, TAU); c.arc(-8 * k, 0, 9 * k, 0, TAU); c.arc(8 * k, 0, 9 * k, 0, TAU); c.fill(); c.fillRect(-2, 2, 4, 14 * k); }); }),
    soil: (c, ink, lite) => { const q = rand(41); for (let i = 0; i < 150; i++) { const x = q() * GRID, y = q() * GRID, r = 1.5 + q() * 4, col = q() < .3 ? lite : ink; wrap(c, x, y, () => { c.fillStyle = col; dot(c, 0, 0, r); }); } },
    orbits: (c, ink) => spots(3, 43, (x, y, q) => { const a = q() * 3; wrap(c, x, y, () => { c.strokeStyle = ink; c.lineWidth = 3; for (const r of [24, 44]) { c.beginPath(); c.ellipse(0, 0, r, r * .55, a, 0, TAU); c.stroke(); } c.fillStyle = ink; dot(c, 0, 0, 8); }); }),
    town: (c, ink, lite) => spots(3, 47, (x, y, q) => wrap(c, x, y, () => { for (let m = 0; m < 3; m++) { const w = 17, h = 13 + q() * 12, dx = (m - 1) * 21, dy = m === 1 ? 7 : 0; c.fillStyle = ink; c.fillRect(dx - w / 2, dy - h, w, h); c.beginPath(); c.moveTo(dx - w / 2 - 3, dy - h); c.lineTo(dx, dy - h - 11); c.lineTo(dx + w / 2 + 3, dy - h); c.fill(); c.fillStyle = lite; c.fillRect(dx - 3, dy - 9, 6, 9); } })),
    fields: (c, ink, lite) => spots(3, 53, (x, y, q) => { const a = q() < .5 ? 0 : Math.PI / 2, col = q() < .5 ? ink : lite; wrap(c, x, y, () => { c.rotate(a + .18); c.strokeStyle = col; c.lineWidth = 4; for (let k = -2; k <= 2; k++) line(c, [[-24, k * 10], [24, k * 10]]); }); }),
    crowd: (c, ink) => spots(4, 59, (x, y, q) => { const k = .8 + q() * .4; wrap(c, x, y, () => { c.fillStyle = ink; for (const [dx, s] of [[-9, 1], [9, .8]]) { dot(c, dx * k, -8 * k * s, 5 * k * s); c.beginPath(); c.arc(dx * k, 9 * k, 9 * k * s, Math.PI, 0); c.fill(); } }); }),
    arches: (c, ink, lite) => spots(3, 61, (x, y) => wrap(c, x, y, () => { c.fillStyle = ink; c.fillRect(-22, 14, 44, 6); for (const dx of [-16, 0, 16]) c.fillRect(dx - 3, -6, 6, 20); c.beginPath(); c.moveTo(-26, -6); c.lineTo(0, -24); c.lineTo(26, -6); c.fill(); c.fillStyle = lite; dot(c, 0, -12, 4); })),
    borders: (c, ink) => { c.strokeStyle = ink; c.lineWidth = 3.5; c.setLineDash([11, 8]); for (const dy of [-GRID, 0, GRID]) for (let k = 0; k < 2; k++) { c.beginPath(); for (let x = 0; x <= GRID; x += 8) c[x ? 'lineTo' : 'moveTo'](x, dy + 60 + k * 128 + Math.sin(x / GRID * TAU * 2 + k * 2) * 16); c.stroke(); }
      for (const dx of [-GRID, 0, GRID]) for (let k = 0; k < 2; k++) { c.beginPath(); for (let y = 0; y <= GRID; y += 8) c[y ? 'lineTo' : 'moveTo'](dx + 40 + k * 128 + Math.sin(y / GRID * TAU + k) * 22, y); c.stroke(); } c.setLineDash([]); },
    steps: (c, ink, lite) => spots(3, 67, (x, y) => wrap(c, x, y, () => { for (let k = 0; k < 3; k++) { c.fillStyle = k === 2 ? lite : ink; c.fillRect(-23 + k * 16, 12 - k * 12, 13, 8 + k * 12); } })),
    tents: (c, ink, lite) => spots(3, 71, (x, y, q) => wrap(c, x, y, () => { if (q() < .5) { c.fillStyle = lite; dot(c, 0, 0, 11); c.strokeStyle = lite; c.lineWidth = 3; for (let a = 0; a < 8; a++) line(c, [[Math.cos(a * .785) * 16, Math.sin(a * .785) * 16], [Math.cos(a * .785) * 23, Math.sin(a * .785) * 23]]); } else { c.fillStyle = ink; c.beginPath(); c.moveTo(-26, 17); c.lineTo(0, -18); c.lineTo(26, 17); c.lineTo(7, 17); c.lineTo(0, 0); c.lineTo(-7, 17); c.fill(); } })),
    graticule: (c, ink) => { c.strokeStyle = ink; c.lineWidth = 3; for (let k = 0; k < 4; k++) { const v = k * 64 + 32; line(c, [[v, 0], [v, GRID]]); line(c, [[0, v], [GRID, v]]); } },
    layers: (c, ink, lite) => spots(3, 73, (x, y) => wrap(c, x, y, () => { for (let k = 2; k >= 0; k--) { c.fillStyle = k === 1 ? lite : ink; const dy = k * 15 - 15; c.beginPath(); c.moveTo(-34, dy); c.lineTo(0, dy - 15); c.lineTo(34, dy); c.lineTo(0, dy + 15); c.fill(); } })),
    scan: (c, ink, lite) => spots(3, 79, (x, y, q) => { const a = q() < .5 ? .5 : -.5; wrap(c, x, y, () => { c.rotate(a); c.fillStyle = ink; c.fillRect(-9, -9, 18, 18); c.fillRect(-40, -7, 27, 14); c.fillRect(13, -7, 27, 14); c.strokeStyle = lite; c.lineWidth = 3; for (const r of [20, 31]) { c.beginPath(); c.arc(0, 12, r, .9, 2.25); c.stroke(); } }); }),
    scatter: (c, ink, lite) => spots(3, 83, (x, y, q) => wrap(c, x, y, () => { c.strokeStyle = ink; c.lineWidth = 3; line(c, [[-34, -30], [-34, 30], [34, 30]]); c.strokeStyle = lite; line(c, [[-30, 22], [30, -22]]); c.fillStyle = ink; for (let k = 0; k < 7; k++) dot(c, -26 + k * 9, 20 - k * 7 + q() * 18 - 9, 3.5); })),
    contours: (c, ink) => spots(3, 89, (x, y, q) => { const a = q() * 3; wrap(c, x, y, () => { c.strokeStyle = ink; c.lineWidth = 3; for (let k = 1; k < 5; k++) { c.beginPath(); c.ellipse(k * 2, -k, k * 13, k * 9, a, 0, TAU); c.stroke(); } }); }),
    leaves: (c, ink, lite) => spots(4, 97, (x, y, q) => { const a = q() * TAU; wrap(c, x, y, () => { c.rotate(a); c.fillStyle = q() < .3 ? lite : ink; c.beginPath(); c.moveTo(-15, 0); c.quadraticCurveTo(0, -13, 15, 0); c.quadraticCurveTo(0, 13, -15, 0); c.fill(); }); }),
    patches: (c, ink, lite) => spots(3, 101, (x, y, q) => { const col = q() < .5 ? ink : lite; wrap(c, x, y, () => { c.fillStyle = col; c.beginPath(); c.moveTo(-30, -14); c.lineTo(8, -28); c.lineTo(32, 6); c.lineTo(-6, 26); c.fill(); }); }),
    compass: (c, ink) => spots(3, 103, (x, y) => wrap(c, x, y, () => { c.fillStyle = ink; c.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, r = i % 2 ? 9 : 38; c.lineTo(Math.cos(a) * r, Math.sin(a) * r); } c.fill(); })),
  };
  const SUBJECTS = {
    G000001: 'mountains', G000034: 'strata', G000030: 'water', G000031: 'swell', 'NAV-review-atmospheric-sciences': 'clouds', G000032: 'trees', G000033: 'soil', 'NAV-review-earth-system-science': 'orbits',
    'NAV-review-settlement-geography': 'town', G000041: 'fields', 'NAV-review-social-geography': 'crowd', G000040: 'arches', G000043: 'borders', G000044: 'steps', G000046: 'tents',
    G000055: 'graticule', G000056: 'layers', G000057: 'scan', G000058: 'scan', G000059: 'scatter', G000060: 'contours', G001133: 'graticule', G001138: 'contours',
    'NAV-core-pollution': 'soil', 'NAV-fill-environmental-change-and-risk': 'swell', G001731: 'leaves', G000053: 'leaves',
  };
  const BRANCHES = { G000027: 'mountains', G000038: 'town', G000048: 'leaves', G000054: 'contours', G000062: 'patches', G000067: 'compass' };

  const tiles = new Map();
  function tile(name, ink, lite) {
    const key = name + ink + lite; let t = tiles.get(key); if (t) return t;
    t = typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(TILE, TILE) : Object.assign(document.createElement('canvas'), { width: TILE, height: TILE });
    const c = t.getContext('2d'); c.lineCap = c.lineJoin = 'round'; c.scale(TILE / 256, TILE / 256);
    // A fine grain under every motif, so that even a sliver of land narrower than the gaps between motifs is drawn.
    c.fillStyle = ink; c.beginPath(); spots(9, 107, (x, y) => { c.moveTo(x + 2.6, y); c.arc(x, y, 2.6, 0, TAU); }); c.fill();
    PRESETS[name](c, ink, lite); tiles.set(key, t); return t;
  }
  // A repeating fill for the context's world-unit transform. The preset named 'none' or unknown gives null.
  function pattern(ctx, name, ink, lite) {
    if (!PRESETS[name]) return null;
    const p = ctx.createPattern(tile(name, ink, lite), 'repeat');
    p.setTransform(new DOMMatrix([WORLD / TILE, 0, 0, WORLD / TILE, 0, 0]));
    return p;
  }
  // A subject without a texture of its own takes the one above it, and a new branch takes the patchwork, so a
  // heading added later is drawn without anyone choosing for it.
  const presetFor = (...headings) => headings.map(id => SUBJECTS[id] || BRANCHES[id]).find(Boolean) || 'patches';
  root.AtlasPaint = { pattern, presetFor, tile, PRESETS };
})(globalThis);
