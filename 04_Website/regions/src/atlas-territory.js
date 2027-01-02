/* Adaptive cluster boundaries ("territories"). Recovered verbatim from the published preview.
 *
 * Built once per dataset in world units and never rebuilt by pan, zoom or drag.
 * Each region is the zero contour of a distance field around its own concepts:
 *   - every member contributes a disc of the same world radius at every dataset size;
 *   - a spanning forest (near neighbours first, then hierarchy links) adds corridors, so a
 *     region stays one piece however many concepts it has;
 *   - the sampling step is a fixed fraction of that radius, so detail cannot fall below
 *     the size of a disc as the region grows;
 *   - concepts of other regions push the edge back, except those with a recorded
 *     relationship into this region, around which territories may overlap.
 */
(function (root) {
  'use strict';
  const L = (typeof module !== 'undefined' && module.exports) ? require('./atlas-layout.js') : root.AtlasLayout;
  const SPEC = [{ r: 46, close: 64, min: 2 }, { r: 27, close: 34, min: 4 }, { r: 20, close: 20, min: 6 }];
  const MAXCELLS = 360000;

  function build(nodes, edges, x, y, opts = {}) {
    const T = L.structure(nodes), n = nodes.length, regions = [];
    const C = 64, key = (a, b) => (a + 30000) * 60000 + (b + 30000), grid = new Map();
    for (let i = 0; i < n; i++) { const k = key(Math.floor(x[i] / C), Math.floor(y[i] / C)); let c = grid.get(k); if (!c) grid.set(k, c = []); c.push(i); }
    const adj = Array.from({ length: n }, () => []);
    for (const e of edges) if (!e.soft) { adj[e.a].push(e.b); adj[e.b].push(e.a); }
    const mark = new Int32Array(n).fill(-1);
    for (const v of T.order) {
      const depth = T.depth[v]; if (depth > 2) continue;
      const spec = SPEC[depth]; if (T.sub[v] < spec.min) continue;
      const members = []; const st = [v]; while (st.length) { const q = st.pop(); members.push(q); mark[q] = v; for (const c of T.kids[q]) st.push(c); }
      const friends = new Set(); for (const m of members) for (const o of adj[m]) if (mark[o] !== v) friends.add(o);
      const built = region(v, depth, members, spec, friends);
      if (depth === 0) built.zones = zones(members);
      regions.push(built);
    }
    // Where each subject of a branch mostly sits, as smooth areas. Subjects interleave too much for their own
    // outlines to be painted, so every spot goes to the subject with the most concepts around it.
    function zones(members) {
      const groups = new Map();
      for (const m of members) { let s = m; while (s >= 0 && T.depth[s] > 1) s = nodes[s].parent; if (s < 0 || T.depth[s] !== 1) continue; let g = groups.get(s); if (!g) groups.set(s, g = []); g.push(m); }
      if (!groups.size) return [];
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const m of members) { x0 = Math.min(x0, x[m]); x1 = Math.max(x1, x[m]); y0 = Math.min(y0, y[m]); y1 = Math.max(y1, y[m]); }
      const sigma = 110, far = 260; x0 -= far; y0 -= far; x1 += far; y1 += far;
      const step = Math.max(32, Math.sqrt((x1 - x0) * (y1 - y0) / 40000)), cols = Math.ceil((x1 - x0) / step) + 2, rows = Math.ceil((y1 - y0) / step) + 2;
      const ids = [...groups.keys()].sort((a, b) => a - b), best = new Float32Array(cols * rows), owner = new Int16Array(cols * rows).fill(-1), field = new Float32Array(cols * rows);
      ids.forEach((s, k) => {
        field.fill(0);
        for (const m of groups.get(s)) {
          const gx0 = Math.max(0, Math.ceil((x[m] - far - x0) / step)), gx1 = Math.min(cols - 1, Math.floor((x[m] + far - x0) / step)), gy0 = Math.max(0, Math.ceil((y[m] - far - y0) / step)), gy1 = Math.min(rows - 1, Math.floor((y[m] + far - y0) / step));
          for (let gy = gy0; gy <= gy1; gy++) for (let gx = gx0; gx <= gx1; gx++) field[gy * cols + gx] += Math.exp(-((x0 + gx * step - x[m]) ** 2 + (y0 + gy * step - y[m]) ** 2) / (2 * sigma * sigma));
        }
        for (let c = 0; c < field.length; c++) if (field[c] > best[c] && field[c] > 0.05) { best[c] = field[c]; owner[c] = k; }
      });
      // No spot is left without a subject: corridors and far corners take the nearest one.
      let edge = []; for (let c = 0; c < owner.length; c++) if (owner[c] >= 0) edge.push(c);
      while (edge.length) {
        const next = [];
        for (const c of edge) for (const o of [c % cols ? c - 1 : -1, c % cols < cols - 1 ? c + 1 : -1, c - cols, c + cols]) if (o >= 0 && o < owner.length && owner[o] < 0) { owner[o] = owner[c]; next.push(o); }
        edge = next;
      }
      return ids.map((v, k) => {
        const f = new Float32Array(cols * rows).fill(0.5);
        for (let gy = 1; gy < rows - 1; gy++) for (let gx = 1; gx < cols - 1; gx++) if (owner[gy * cols + gx] === k) f[gy * cols + gx] = -0.5;
        blur(f, cols, rows); blur(f, cols, rows);
        // Traced a little outside the halfway line, so neighbouring areas overlap instead of leaving seams.
        const loops = trace({ f, cols, rows, x0, y0, step }, 0.4).map(l => flat(simplify(l, step * 0.3)));
        return { v, loops };
      }).filter(z => z.loops.length);
    }
    function region(v, depth, members, spec, friends) {
      const outliers = [], R = spec.r, shut = spec.close, own = i => mark[i] === v;
      // spanning forest
      const idx = new Map(members.map((m, k) => [m, k])), up = members.map((_, k) => k);
      const find = a => { while (up[a] !== a) { up[a] = up[up[a]]; a = up[a]; } return a; };
      const cand = [];
      for (const m of members) {
        const cx = Math.floor(x[m] / C), cy = Math.floor(y[m] / C);
        for (let a = cx - 2; a <= cx + 2; a++) for (let b = cy - 2; b <= cy + 2; b++) for (const o of grid.get(key(a, b)) || []) if (o > m && own(o)) { const d = Math.hypot(x[m] - x[o], y[m] - y[o]); if (d < 128) cand.push([d, m, o]); }
      }
      cand.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
      const segs = [], take = list => { for (const [, a, b] of list) { const p = find(idx.get(a)), q = find(idx.get(b)); if (p !== q) { up[p] = q; segs.push([a, b]); } } };
      take(cand);
      const parts = new Map(); for (const m of members) { const p = find(idx.get(m)); if (!parts.has(p)) parts.set(p, []); parts.get(p).push(m); }
      if (depth > 0 && parts.size > 1) { // a lone concept placed far off by another subject's pull stays out of this outline
        const main = [...parts.values()].sort((a, b) => b.length - a.length)[0];
        for (const l of parts.values()) if (l !== main && l.length * 4 < main.length) for (const m of l) { mark[m] = -2; outliers.push(m); }
        members = members.filter(m => mark[m] === v);
      }
      const links = []; for (const m of members) { const p = nodes[m].parent; if (p >= 0 && own(p)) links.push([Math.hypot(x[m] - x[p], y[m] - y[p]), m, p]); }
      links.sort((a, b) => a[0] - b[0] || a[1] - b[1]); take(links);
      // field
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const m of members) { x0 = Math.min(x0, x[m]); x1 = Math.max(x1, x[m]); y0 = Math.min(y0, y[m]); y1 = Math.max(y1, y[m]); }
      const pad = R + shut + R * 0.6; x0 -= pad; y0 -= pad; x1 += pad; y1 += pad;
      const step = Math.max(R / 4.5, Math.sqrt((x1 - x0) * (y1 - y0) / MAXCELLS));
      const cols = Math.ceil((x1 - x0) / step) + 2, rows = Math.ceil((y1 - y0) / step) + 2;
      // distance to the region's skeleton, then a morphological closing: grow by R + shut, shrink by shut.
      // Bays and gaps narrower than 2 x shut fill in; convex edges stay R from the concepts.
      const core = new Float32Array(cols * rows).fill(1e6), far = R + shut + 2 * step;
      const stamp = (ax, ay, bx, by, bias) => {
        const gx0 = Math.max(0, Math.floor((Math.min(ax, bx) - far - x0) / step)), gx1 = Math.min(cols - 1, Math.ceil((Math.max(ax, bx) + far - x0) / step));
        const gy0 = Math.max(0, Math.floor((Math.min(ay, by) - far - y0) / step)), gy1 = Math.min(rows - 1, Math.ceil((Math.max(ay, by) + far - y0) / step));
        const dx = bx - ax, dy = by - ay, ll = dx * dx + dy * dy || 1;
        for (let gy = gy0; gy <= gy1; gy++) for (let gx = gx0; gx <= gx1; gx++) {
          const px = x0 + gx * step, py = y0 + gy * step, t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / ll));
          const d = Math.hypot(px - ax - t * dx, py - ay - t * dy) + bias, k = gy * cols + gx; if (d < core[k]) core[k] = d;
        }
      };
      for (const m of members) stamp(x[m], y[m], x[m], y[m], 0);
      for (const [a, b] of segs) stamp(x[a], y[a], x[b], y[b], R * 0.25);
      const f = edt(core, cols, rows, R + shut); // cells to the outside of the grown shape
      for (let k = 0; k < f.length; k++) f[k] = Math.max(-R * 1.2, shut - f[k] * step);
      blur(f, cols, rows); blur(f, cols, rows);
      const blend = R;
      // neighbours push back
      const reach = R + 8;
      for (let cgx = Math.floor((x0 - reach) / C); cgx <= Math.floor((x1 + reach) / C); cgx++) for (let cgy = Math.floor((y0 - reach) / C); cgy <= Math.floor((y1 + reach) / C); cgy++) {
        for (const o of grid.get(key(cgx, cgy)) || []) {
          if (own(o) || friends.has(o)) continue;
          const gx0 = Math.max(0, Math.floor((x[o] - reach - x0) / step)), gx1 = Math.min(cols - 1, Math.ceil((x[o] + reach - x0) / step)), gy0 = Math.max(0, Math.floor((y[o] - reach - y0) / step)), gy1 = Math.min(rows - 1, Math.ceil((y[o] + reach - y0) / step));
          for (let gy = gy0; gy <= gy1; gy++) for (let gx = gx0; gx <= gx1; gx++) {
            const k = gy * cols + gx; if (f[k] > blend || core[k] < R * 0.24) continue;
            const d = Math.hypot(x0 + gx * step - x[o], y0 + gy * step - y[o]); if (d > reach) continue;
            const comp = (core[k] - d) * 0.5 + 1.5; if (comp > f[k]) { const h = Math.max(0, R * 0.3 - Math.abs(comp - f[k])); f[k] = comp + h * h / (R * 1.2); }
          }
        }
      }
      for (let k = 0; k < f.length; k++) if (core[k] < R * 0.24 && f[k] > -1) f[k] = -1;
      const g = { f, cols, rows, x0, y0, step };
      const outer = solid(trace(g, 0), R * R * 1.4, R * R * 14).map(l => simplify(l, step * 0.16));
      const inner = solid(trace(g, -R * 0.42), R * R, R * R * 14).map(l => simplify(l, step * 0.25));
      const coarse = outer.map(l => simplify(l, step * 1.1));
      for (const m of outliers) mark[m] = v;
      return { v, depth, members, outliers, branch: nodes[v].branch, count: members.length, box: [x0, y0, x1, y1], outer: outer.map(flat), inner: inner.map(flat), coarse: coarse.map(flat) };
    }
    return regions;
  }
  // Exact Euclidean distance (in cells) from each cell to the nearest cell with core > limit.
  function edt(core, cols, rows, limit) {
    const INF = 1e9, g = new Float32Array(cols * rows), m = Math.max(cols, rows), f = new Float64Array(m), v = new Int32Array(m), z = new Float64Array(m + 1), d = new Float64Array(m);
    for (let k = 0; k < g.length; k++) g[k] = core[k] > limit ? 0 : INF;
    const run = (len, get, set) => {
      for (let q = 0; q < len; q++) f[q] = get(q);
      let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
      for (let q = 1; q < len; q++) { let s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); while (s <= z[k] && k > 0) { k--; s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); } if (s <= z[k]) { v[k] = q; } else { k++; v[k] = q; z[k] = s; } z[k + 1] = INF; }
      k = 0; for (let q = 0; q < len; q++) { while (z[k + 1] < q) k++; d[q] = (q - v[k]) * (q - v[k]) + f[v[k]]; }
      for (let q = 0; q < len; q++) set(q, d[q]);
    };
    for (let c = 0; c < cols; c++) run(rows, q => g[q * cols + c], (q, w) => { g[q * cols + c] = w; });
    for (let r = 0; r < rows; r++) run(cols, q => g[r * cols + q], (q, w) => { g[r * cols + q] = w; });
    for (let k = 0; k < g.length; k++) g[k] = Math.sqrt(g[k]);
    return g;
  }
  function blur(f, cols, rows) {
    const t = Float32Array.from(f);
    for (let r = 1; r < rows - 1; r++) for (let c = 1; c < cols - 1; c++) { const k = r * cols + c; f[k] = (t[k] * 4 + (t[k - 1] + t[k + 1] + t[k - cols] + t[k + cols]) * 2 + t[k - cols - 1] + t[k - cols + 1] + t[k + cols - 1] + t[k + cols + 1]) / 16; }
  }
  const flat = l => { const a = new Float32Array(l.length * 2); l.forEach((p, i) => { a[2 * i] = p[0]; a[2 * i + 1] = p[1]; }); return a; };
  function area(l) { let s = 0; for (let i = 0, j = l.length - 1; i < l.length; j = i++) s += l[j][0] * l[i][1] - l[i][0] * l[j][1]; return s / 2; }
  // Keeps the outline's pieces, drops pinholes: a gap around one or two foreign concepts is not a lake.
  function solid(loops, min, hole) {
    const big = loops.reduce((m, l) => Math.abs(area(l)) > Math.abs(m ? area(m) : 0) ? l : m, null), F = loops.map(flat);
    return loops.filter((l, i) => { const a = Math.abs(area(l)); if (l === big) return true; let depth = 0; F.forEach((o, j) => { if (j !== i && inside([o], l[0][0], l[0][1])) depth++; }); return depth % 2 ? a > hole : a > min; });
  }
  // Marching squares. Shared grid edges join the crossings, so every outline closes.
  function trace({ f, cols, rows, x0, y0, step }, level) {
    const off = cols * rows, arcs = new Map(), link = (a, b) => { let l = arcs.get(a); if (!l) arcs.set(a, l = []); l.push(b); l = arcs.get(b); if (!l) arcs.set(b, l = []); l.push(a); };
    for (let gy = 0; gy < rows - 1; gy++) for (let gx = 0, i = gy * cols; gx < cols - 1; gx++, i++) {
      const a = f[i] < level, b = f[i + 1] < level, c = f[i + cols + 1] < level, d = f[i + cols] < level;
      if (a === b && b === c && c === d) continue;
      const t = a !== b ? i : -1, r = b !== c ? off + i + 1 : -1, m = d !== c ? i + cols : -1, l = a !== d ? off + i : -1;
      if (t >= 0 && r >= 0 && m >= 0 && l >= 0) { if (((f[i] + f[i + 1] + f[i + cols + 1] + f[i + cols]) / 4 < level) === a) { link(t, r); link(m, l); } else { link(t, l); link(r, m); } }
      else { const p = [t, r, m, l].filter(k => k >= 0); link(p[0], p[1]); }
    }
    const at = k => { const vert = k >= off, i = vert ? k - off : k, j = i + (vert ? cols : 1), t = (level - f[i]) / (f[j] - f[i]); return [x0 + (i % cols + (vert ? 0 : t)) * step, y0 + (Math.floor(i / cols) + (vert ? t : 0)) * step]; };
    const seen = new Set(), loops = [];
    for (const s of arcs.keys()) {
      if (seen.has(s)) continue;
      const pts = []; let prev = -1, cur = s;
      while (cur !== undefined && !seen.has(cur)) { seen.add(cur); pts.push(at(cur)); const l = arcs.get(cur), nx = l[0] !== prev ? l[0] : l[1]; prev = cur; cur = nx; }
      if (cur === s && pts.length > 5) loops.push(pts);
    }
    return loops;
  }
  function simplify(l, eps) {
    if (l.length < 12) return l;
    const half = l.length >> 1, run = pts => {
      const keep = new Uint8Array(pts.length); keep[0] = keep[pts.length - 1] = 1; const st = [[0, pts.length - 1]];
      while (st.length) { const [a, b] = st.pop(); let m = -1, md = eps; const ax = pts[a][0], ay = pts[a][1], dx = pts[b][0] - ax, dy = pts[b][1] - ay, ll = Math.hypot(dx, dy) || 1; for (let i = a + 1; i < b; i++) { const d = Math.abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / ll; if (d > md) { md = d; m = i; } } if (m > 0) { keep[m] = 1; st.push([a, m], [m, b]); } }
      return pts.filter((_, i) => keep[i]);
    };
    return run(l.slice(0, half + 1)).slice(0, -1).concat(run(l.slice(half).concat([l[0]])).slice(0, -1));
  }
  function inside(loops, px, py) { let c = false; for (const l of loops) for (let i = 0, j = l.length - 2; i < l.length; j = i, i += 2) if ((l[i + 1] > py) !== (l[j + 1] > py) && px < (l[j] - l[i]) * (py - l[i + 1]) / (l[j + 1] - l[i + 1]) + l[i]) c = !c; return c; }
  const api = { build, inside, SPEC };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AtlasTerritory = api;
})(typeof self !== 'undefined' ? self : globalThis);
