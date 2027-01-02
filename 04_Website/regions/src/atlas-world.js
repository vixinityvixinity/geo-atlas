/* Atlas world renderer (regions): one continuous camera shared by Canvas and WebGL.
 *
 * Positions and territories are computed once per dataset, in world units. Pan, zoom,
 * resize and selection only move the camera. WebGL projects tile representatives at
 * overview. Zoom determines label detail. Names wrap and the rectangles
 * that are painted are the rectangles that are hit tested. */
(function (root) {
  'use strict';
  const TAU = Math.PI * 2;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const PAPER = { light: '#f5f4ee', dark: '#111b1b' }, INK = { light: '#202d24', dark: '#e4ece4' };
  const SERIF = 'Georgia, "Iowan Old Style", "Noto Serif Thai", "Thonburi", serif';
  const SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, "Noto Sans Thai", "Thonburi", sans-serif';
  const rgb = h => [1, 3, 5].map(k => parseInt(h.slice(k, k + 2), 16));
  const hex = c => '#' + c.map(v => Math.round(clamp(v, 0, 255)).toString(16).padStart(2, '0')).join('');
  const blend = (a, b, t) => { const p = rgb(a), q = rgb(b); return hex(p.map((v, k) => v + (q[k] - v) * t)); };

  // Subtopic shades: each second-level heading keeps its field's hue family, shifted in hue and lightness.
  const toHsl = h => { const [r, g, b] = rgb(h).map(v => v / 255), mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn; let hh = 0, ss = 0;
    if (d) { ss = d / (1 - Math.abs(2 * l - 1)); hh = mx === r ? ((g - b) / d + 6) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; } return [hh * 60, ss, l]; };
  const fromHsl = (h, s, l) => { const a = s * Math.min(l, 1 - l), f = n => { const k = (n + h / 30) % 12; return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)); }; return hex([f(0), f(8), f(4)].map(v => v * 255)); };
  const shade = (base, k, m) => { if (m < 2) return base; const [h, s, l] = toHsl(base), t = k / (m - 1) - 0.5; return fromHsl((h + t * 30 + 360) % 360, clamp(s * 1.08, 0, 1), clamp(l + ([0.08, -0.06, 0.03, -0.1][k % 4]) , 0.3, 0.8)); };

  function create(canvas, background) {
    const ctx = canvas.getContext('2d');
    const sea = root.AtlasSea?.grid(canvas);
    const reducedQuery = !background && matchMedia('(prefers-reduced-motion: reduce)');
    const S = {
      model: null, N: 0, hx: null, hy: null,
      W: 1, H: 1, left: 0, DPR: 1, cam: { x: 0, y: 0, z: 1 }, vel: { x: 0, y: 0, z: 0 }, anim: null, inset: 0, top: 60,
      dark: false, theme: 'painted', lang: 'en', showLinks: false, sel: -1, hover: -1, nbr: new Set(), nbrEdges: [], chains: null,
      pointers: new Map(), gesture: null, drag: null, raf: 0, last: 0,
      fitZ: 1, bounds: null, grid: new Map(), adj: null, sx: null, sy: null, buckets: [], rad: null,
      regions: [], regionOf: new Map(), labels: new Map(), labelAt: 0, heldTimer: 0, heldKey: null, labelKey: '', labelRects: [], reserved: [], reservedAt: -1e9, place: '',
      visible: [], frameMs: [], drawMs: [], frames: 0, listeners: {}, colors: [], inertia: null,
    };
    const CELL = 36;
    const on = (n, f) => { S.listeners[n] = f; };
    const emit = (n, a, b) => { if (S.listeners[n]) S.listeners[n](a, b); };
    const reduced = () => reducedQuery.matches;
    // A phone can take graphics memory away at any time. Draw with Canvas at
    // once, then build a fresh WebGL layer; camera, selection and labels live
    // in S, so the user keeps their place.
    let regain = 0, regainTries = 0, gpuSince = performance.now();
    S.regainHold = 30000; // a layer that lived this long was a real recovery: forgive earlier losses
    function lost() {
      if (performance.now() - gpuSince >= S.regainHold) regainTries = 0;
      fallback(); scheduleRegain();
    }
    function scheduleRegain() {
      if (background || !root.AtlasGPU || regain || regainTries >= 4) return;
      regain = setTimeout(function again() {
        regain = 0;
        if (S.gpu) return;
        if (document.hidden) { regain = setTimeout(again, 1000); return; }
        regainTries++;
        let g = null;
        try { g = root.AtlasGPU.create(canvas, S, lost); } catch (error) { console.warn('WebGL recovery failed', error); }
        if (!g) { scheduleRegain(); return; }
        S.gpu = g; gpuSince = performance.now();
        S.inked = '';
        document.documentElement.setAttribute('data-atlas-gpu', '');
        if (S.model) { S.adj = root.AtlasGraph.adjacency(S.model); S.lod = root.AtlasLOD.create(S); }
        S.labelKey = '';
        invalidate();
      }, 300 * Math.pow(3, regainTries));
    }
    function fallback() {
      if (!S.gpu) return;
      S.gpu.remove();
      S.ground?.layer.remove();
      S.ground = null;
      dropNearby();
      conceal(false);
      S.gpu = S.lod = null;
      document.documentElement.removeAttribute('data-atlas-gpu');
      paint();
      S.labelKey = '';
      invalidate();
    }
    if (!background && root.AtlasGPU) {
      try { S.gpu = root.AtlasGPU.create(canvas, S, lost); }
      catch (error) { console.warn('WebGL initialization failed', error); }
      if (S.gpu) document.documentElement.setAttribute('data-atlas-gpu', '');
    }

    // ---------- model ----------
    // 'painted', or the plain dot map. The choice changes only what is drawn under the names.
    function setLook(theme) {
      if (theme === S.theme) return;
      S.theme = theme; S.inked &&= 'stale'; S.labelKey = '';
      if (S.model) paint();
      invalidate();
    }
    function setModel(model, hx, hy, colors, regions) {
      S.model = model; S.N = model.nodes.length; S.hx = hx; S.hy = hy; S.colors = colors;
      S.sx = new Float32Array(S.N); S.sy = new Float32Array(S.N); S.rad = new Float32Array(S.N);
      S.labelView = null;
      S.sel = -1; S.hover = -1; S.nbr = new Set(); S.nbrEdges = []; S.labels.clear(); S.labelKey = ''; S.place = '';
      // Keep the first gesture independent of graph size on the WebGL path.
      S.adj = S.gpu ? root.AtlasGraph.adjacency(model) : null;
      S.initialLabels = true;
      setRegions(regions);
      let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
      const grow = (x, y) => { a = Math.min(a, x); c = Math.max(c, x); b = Math.min(b, y); d = Math.max(d, y); };
      for (let i = 0; i < S.N; i++) grow(hx[i], hy[i]);
      for (const r of S.regions) if (r.depth === 0) for (const l of r.coarse) for (let k = 0; k < l.length; k += 2) grow(l[k], l[k + 1]);
      S.bounds = { minX: a - 8, maxX: c + 8, minY: b - 8, maxY: d + 8 };
      if (S.gpu) S.lod = root.AtlasLOD.create(S);
      if (S.firstBase) {
        // The bitmap already contains every dot. Branch labels only need
        // branch ink until the complete interactive palette is prepared.
        S.nodeInk = [];
        S.ink = S.colors.map(c => blend(c, INK.light, .58));
      } else paint();
      S.grid.clear(); fit({ instant: true }); invalidate();
    }
    function setRegions(regions) {
      S.regions = (regions || []).map(r => ({ ...r, size: Math.sqrt(Math.max(1, areaOf(r.coarse))) }))
        .sort((a, b) => a.depth - b.depth);
      S.regionOf = new Map(S.regions.map(r => [r.v, r]));
    }
    function trail(loops) {
      const p = new Path2D();
      for (const l of loops) {
        const n = l.length / 2; if (n < 3) continue;
        const mx = k => (l[2 * (k % n)] + l[2 * ((k + 1) % n)]) / 2, my = k => (l[2 * (k % n) + 1] + l[2 * ((k + 1) % n) + 1]) / 2;
        p.moveTo(mx(0), my(0)); for (let k = 1; k <= n; k++) p.quadraticCurveTo(l[2 * (k % n)], l[2 * (k % n) + 1], mx(k), my(k)); p.closePath();
      }
      return p;
    }
    // Large territories have thousands of disconnected loops. Keep even-odd
    // holes together, but build paths only for loops intersecting a padded view.
    const loopBounds = new WeakMap();
    function detailPath(region, key, loops, left, top, right, bottom) {
      if (!S.gpu || S.N < 10000) return region[key] ||= trail(loops);
      key += 'Viewport';
      const old = region[key];
      if (old && old.left <= left && old.top <= top && old.right >= right && old.bottom >= bottom) return old.path;
      const pad = 128 / S.cam.z;
      left -= pad; top -= pad; right += pad; bottom += pad;
      const nearby = [];
      for (const loop of loops) {
        let b = loopBounds.get(loop);
        if (!b) {
          let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
          for (let k = 0; k < loop.length; k += 2) {
            x0 = Math.min(x0, loop[k]); x1 = Math.max(x1, loop[k]);
            y0 = Math.min(y0, loop[k+1]); y1 = Math.max(y1, loop[k+1]);
          }
          loopBounds.set(loop, b = { x0, x1, y0, y1 });
        }
        if (b.x0 <= right && b.x1 >= left && b.y0 <= bottom && b.y1 >= top) nearby.push(loop);
      }
      const path = trail(nearby);
      region[key] = { path, left, top, right, bottom };
      return path;
    }
    function areaOf(loops) { let t = 0; for (const l of loops) { let s = 0; for (let i = 0, j = l.length - 2; i < l.length; j = i, i += 2) s += l[j] * l[i + 1] - l[i] * l[j + 1]; t = Math.max(t, Math.abs(s / 2)); } return t; }
    function inLoops(loops, x, y) { let c = false; for (const l of loops) for (let i = 0, j = l.length - 2; i < l.length; j = i, i += 2) if ((l[i + 1] > y) !== (l[j + 1] > y) && x < (l[j] - l[i]) * (y - l[i + 1]) / (l[j + 1] - l[i + 1]) + l[i]) c = !c; return c; }
    // Static paint: interdisciplinary concepts lean toward the branches they have assessed links with.
    function paint() {
      if (!S.model) return;
      dropNearby();
      S.ground?.layer.remove();
      S.ground = null;
      S.overview?.layer.remove();
      S.overview = null;
      const map = new Map(); S.tint = [];
      const nodes = S.model.nodes, top = new Int32Array(S.N).fill(-1), kids = new Map();
      for (let i = 0; i < S.N; i++) { let v = i, g = 0; while (v >= 0 && nodes[v].depth > 1 && g++ < 80) v = nodes[v].parent; top[i] = v >= 0 && nodes[v].depth === 1 ? v : -1; }
      for (let i = 0; i < S.N; i++) if (nodes[i].depth === 1) { const b = nodes[i].branch; if (!kids.has(b)) kids.set(b, []); kids.get(b).push(i); }
      S.subCol = new Map();
      for (const [b, ids] of kids) ids.forEach((v, k) => S.subCol.set(v, shade(S.colors[b] || '#888888', k, ids.length)));
      S.nodeInk = []; const inks = new Map();
      for (let i = 0; i < S.N; i++) {
        const n = S.model.nodes[i]; let col = S.subCol.get(top[i]) || S.colors[n.branch] || '#888888';
        let ik = inks.get(col); if (!ik) inks.set(col, ik = blend(col, S.dark ? INK.dark : INK.light, S.dark ? 0.35 : 0.58)); S.nodeInk[i] = ik;
        if (n.status === 'synthetic') col = blend(col, S.dark ? '#7f9199' : '#8b979c', 0.55);
        else if (n.mix) for (const [b, w] of n.mix) col = blend(col, S.colors[b], 0.34 * w);
        S.tint[i] = col;
        if (S.gpu) continue;
        const key = col + '|' + (n.status === 'proposed' ? 1 : 0); let m = map.get(key);
        if (!m) map.set(key, m = { col, hollow: n.status === 'proposed', ids: [] }); m.ids.push(i);
      }
      // City lights: in the dark, ordinary dots step back so the ranked ones carry the light.
      if (S.theme !== 'dots') ranked(); // the level of detail keeps these on screen from far out
      if (S.dark && S.theme !== 'dots') {
        S.tint = S.tint.map((col, i) => S.marked.has(i) ? blend(col, '#ffffff', 0.45) : blend(col, PAPER.dark, 0.42));
        for (const b of map.values()) b.col = blend(b.col, PAPER.dark, 0.42);
      }
      S.buckets = [...map.values()];
      S.ink = S.colors.map(c => blend(c, S.dark ? INK.dark : INK.light, S.dark ? 0.35 : 0.58));
    }
    const subOf = v => { const nodes = S.model.nodes; let g = 0; while (v >= 0 && nodes[v].depth > 1 && g++ < 80) v = nodes[v].parent; return v; };
    const px = i => S.hx[i], py = i => S.hy[i];
    function regrid() {
      S.grid.clear();
      for (let i = 0; i < S.N; i++) {
        const k = Math.floor(S.hx[i] / CELL) + ',' + Math.floor(S.hy[i] / CELL);
        let c = S.grid.get(k); if (!c) S.grid.set(k, c = []); c.push(i);
      }
    }
    // Screen radius. Anchors 5, other concepts 2.5 plus importance, eased down when the view is far out
    // and never wider than the space the layout leaves around a concept.
    function radius(n, z) {
      const r = (n.depth === 0 ? 5.4 : 2.2 + n.imp * (3 + Math.min(2, z))) * clamp(0.46 + 0.56 * z, 0.5, 1.25);
      return Math.min(r, 11.8 * z);
    }

    // The painted theme shows places, not points, from far out: dots come in as the view comes closer.
    // Canvas switches them on in one step, so its cached pictures of the map never hold half-faded dots.
    const dotAlpha = () => S.theme === 'dots' ? 1 : S.gpu ? smooth(1.35, 2.4, S.cam.z / S.fitZ) : +(S.cam.z >= S.fitZ * 1.8);
    S.dotAlpha = dotAlpha;
    // Relationship lines come in with the zoom, at the same point as the painted map's dots and parent lines, in every
    // theme: over the whole atlas they are too dense to read. A selected concept's own lines are drawn apart from this.
    const linkAlpha = () => smooth(1.35, 2.4, S.cam.z / S.fitZ);
    S.linkAlpha = linkAlpha;
    // A small map (a phone, a split screen, a side pane) has room for fewer names and large dots from far out.
    const snug = () => (S.W - S.left) * (S.H - S.inset) < 8e5;
    const farSnug = () => snug() && S.cam.z < S.fitZ * 1.35;

    // ---------- camera ----------
    const midY = () => (S.top + S.H - S.inset) / 2;
    // The canvas fills the stage; a docked panel covers its left `left` px. The camera centres on the uncovered part: cx() is its middle.
    const cx = () => S.W / 2 + S.left / 2;
    const toScreenX = x => (x - S.cam.x) * S.cam.z + cx();
    const toScreenY = y => (y - S.cam.y) * S.cam.z + midY();
    const toWorld = (x, y) => ({ x: (x - cx()) / S.cam.z + S.cam.x, y: (y - midY()) / S.cam.z + S.cam.y });
    function boundsOf(list) {
      let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
      for (const i of list) { a = Math.min(a, S.hx[i]); c = Math.max(c, S.hx[i]); b = Math.min(b, S.hy[i]); d = Math.max(d, S.hy[i]); }
      return { minX: a - 50, maxX: c + 50, minY: b - 50, maxY: d + 50 };
    }
    function viewFor(b, pad = 8) {
      const bw = Math.max(40, b.maxX - b.minX), bh = Math.max(40, b.maxY - b.minY);
      const z = Math.min((S.W - S.left - pad * 2) / bw, (S.H - S.top - S.inset - pad * 2) / bh);
      return { x: (b.minX + b.maxX) / 2, y: (b.minY + b.maxY) / 2, z };
    }
    // The outline view sets names into the space around each concept, so it may zoom in further to read them.
    const zMin = () => S.fitZ * 0.7, zMax = () => S.outline ? 5 : 3.4;
    function fit(opts = {}) {
      if (!S.bounds) return;
      const v = viewFor(S.bounds);
      S.fitZ = clamp(v.z, 0.02, 2);
      flyTo({ x: v.x, y: v.y, z: S.fitZ }, opts);
    }
    function fitNodes(list, opts = {}) {
      if (!list.length) return fit(opts);
      const v = viewFor(boundsOf(list));
      flyTo({ x: v.x, y: v.y, z: clamp(v.z, zMin(), 2.2) }, opts);
    }
    // Critically damped spring on x, y and log z. Starts from the live camera value and velocity.
    function flyTo(t, { instant = false } = {}) {
      S.inertia = null;
      if (instant || reduced()) { S.cam.x = t.x; S.cam.y = t.y; S.cam.z = t.z; S.anim = null; invalidate(); emit('camera'); return; }
      S.anim = { x: t.x, y: t.y, lz: Math.log(t.z) };
      invalidate();
    }
    function stepSpring(v, vel, target, dt, omega) {
      const e = v - target, b = vel + omega * e, d = Math.exp(-omega * dt);
      return [target + (e + b * dt) * d, (vel - omega * b * dt) * d];
    }
    function zoomAt(f, sx = cx(), sy = midY(), soft = true) {
      const before = toWorld(sx, sy);
      let z = S.cam.z * f;
      if (soft) { // rubber band beyond the limits
        const lo = zMin(), hi = zMax();
        if (z < lo) z = lo * Math.pow(z / lo, 0.4); if (z > hi) z = hi * Math.pow(z / hi, 0.4);
      }
      S.cam.z = clamp(z, 0.012, 8);
      const after = toWorld(sx, sy); S.cam.x += before.x - after.x; S.cam.y += before.y - after.y;
      S.anim = null; invalidate(); emit('camera');
    }
    function settleLimits() {
      const lo = zMin(), hi = zMax(), z = clamp(S.cam.z, lo, hi);
      const b = S.bounds, vw = (S.W - S.left) / z, vh = (S.H - S.top - S.inset) / z;
      const x = clamp(S.cam.x, b.minX + vw * 0.15, b.maxX - vw * 0.15), y = clamp(S.cam.y, b.minY + vh * 0.15, b.maxY - vh * 0.15);
      const cx = (b.minX + b.maxX) / 2, cy = (b.minY + b.maxY) / 2;
      let nx = (b.maxX - b.minX) < vw * 0.7 ? cx : x, ny = (b.maxY - b.minY) < vh * 0.7 ? cy : y;
      // The bounds are a box and the land is not: a view resting in an empty corner is drawn back to the nearest concept.
      let dx = 0, dy = 0, far = Infinity;
      for (let i = 0; i < S.N; i++) {
        const ex = S.hx[i] - nx, ey = S.hy[i] - ny, ox = Math.sign(ex) * Math.max(0, Math.abs(ex) - vw * 0.2), oy = Math.sign(ey) * Math.max(0, Math.abs(ey) - vh * 0.2), d = ox * ox + oy * oy;
        if (d < far) { far = d; dx = ox; dy = oy; if (!d) break; }
      }
      nx += dx; ny += dy;
      if (Math.abs(nx - S.cam.x) > 0.5 || Math.abs(ny - S.cam.y) > 0.5 || Math.abs(z - S.cam.z) > 1e-3) flyTo({ x: nx, y: ny, z });
    }

    // ---------- sizing ----------
    function resize() {
      const r = canvas.getBoundingClientRect(), W = Math.max(1, r.width), H = Math.max(1, r.height), DPR = Math.min(window.devicePixelRatio || 1, S.gpu ? 3 : 2);
      if (W === S.W && H === S.H && DPR === S.DPR && canvas.width === Math.round(W * DPR)) return;
      const atFit = S.W === 1 || Math.abs(S.cam.z / S.fitZ - 1) < 0.02;
      S.W = W; S.H = H; S.DPR = DPR; canvas.width = Math.round(W * DPR); canvas.height = Math.round(H * DPR); S.inked = ''; S.reservedAt = -1e9;
      if (S.model) { if (atFit) fit({ instant: true }); else S.fitZ = clamp(viewFor(S.bounds).z, 0.02, 2); }
      invalidate();
    }
    function setInset(v) {
      if (v === S.inset) return;
      const before = toWorld(cx(), midY());
      S.inset = v; S.reservedAt = -1e9;
      // Keep the world point that was at the centre under the new centre.
      if (!S.anim) { const after = toWorld(cx(), midY()); S.cam.y += before.y - after.y; }
      invalidate();
    }

    // Cover the map's left `v` px (a docked panel): nothing on screen moves, only the camera's centre and fit area change.
    function setLeft(v) {
      v = Math.max(0, Math.round(v)); if (v === S.left) return;
      const tz = S.anim ? Math.exp(S.anim.lz) : S.cam.z, atFit = S.model && S.W > 1 && Math.abs(tz / S.fitZ - 1) < 0.02, d = (v - S.left) / 2;
      S.left = v; S.reservedAt = -1e9;
      if (S.model) { if (atFit) fit({ instant: !S.anim }); else { S.cam.x += d / S.cam.z; if (S.anim) S.anim.x += d / Math.exp(S.anim.lz); S.fitZ = clamp(viewFor(S.bounds).z, 0.02, 2); } }
      invalidate(); emit('camera');
    }

    // ---------- selection ----------
    const adjacency = () => S.adj ||= root.AtlasGraph.adjacency(S.model);
    function select(i, { fly = false, zoom = 0, silent = false } = {}) {
      S.sel = i; S.nbr = new Set(); S.nbrEdges = []; S.labelKey = '';
      if (i >= 0) {
        S.nbr.add(i);
        // A concept with a drawn chain lights up that chain alone; its other lines would bury the arrows.
        const chain = S.chains?.get(i);
        if (chain) for (const j of chain) S.nbr.add(j);
        else for (const a of adjacency().neighbors(i)) { S.nbr.add(a.to); S.nbrEdges.push({ a: i, b: a.to, kind: a.kind, k: a.k }); }
        if (fly) flyTo({ x: px(i), y: py(i), z: Math.min(Math.max(S.cam.z, zoom || 1.35), zMax()) });
      }
      invalidate(); if (!silent) emit('select', i);
    }

    // ---------- hit testing ----------
    function candidatesNear(sx, sy, reach) {
      if (S.gpu) {
        const out = [], w = toWorld(sx, sy), r = reach / S.cam.z;
        S.lod.query(w.x-r, w.y-r, w.x+r, w.y+r, i => {
          const d = Math.hypot(toScreenX(px(i)) - sx, toScreenY(py(i)) - sy);
          if (d <= reach) out.push({ i, d });
        });
        return out.sort((a, b) => a.d - b.d);
      }
      if (!S.grid.size) regrid();
      const w = toWorld(sx, sy), rw = reach / S.cam.z, out = [], seen = new Set();
      const test = i => { if (seen.has(i)) return; seen.add(i); const d = Math.hypot(toScreenX(px(i)) - sx, toScreenY(py(i)) - sy); if (d <= reach) out.push({ i, d }); };
      const x0 = Math.floor((w.x - rw) / CELL), x1 = Math.floor((w.x + rw) / CELL), y0 = Math.floor((w.y - rw) / CELL), y1 = Math.floor((w.y + rw) / CELL);
      for (let gx = x0; gx <= x1; gx++) for (let gy = y0; gy <= y1; gy++) { const c = S.grid.get(gx + ',' + gy); if (c) for (const i of c) test(i); }
      return out.sort((a, b) => a.d - b.d);
    }
    // A dot under the pointer, then a painted name, then the nearest dot in reach.
    function hitTest(sx, sy, reach) {
      const near = candidatesNear(sx, sy, reach);
      if (near.length && near[0].d <= Math.max(7, radius(S.model.nodes[near[0].i], S.cam.z) + 3)) return { i: near[0].i, dot: near[0].d, many: near.length, label: false };
      for (const l of S.labels.values()) { if (l.alpha < 0.4 || !l.on) continue; const r = rectOf(l); if (sx > r.x0 - 3 && sx < r.x1 + 3 && sy > r.y0 - 4 && sy < r.y1 + 4) return { i: l.i, dot: Infinity, many: 1, label: true }; }
      return near.length ? { i: near[0].i, dot: near[0].d, many: near.length, label: false } : { i: -1, dot: Infinity, many: 0, label: false };
    }

    // ---------- frame ----------
    function invalidate() { if (!background && !S.raf) S.raf = requestAnimationFrame(frame); }
    function physics(dt) {
      const sdt = dt / 1000;
      if (S.anim) {
        [S.cam.x, S.vel.x] = stepSpring(S.cam.x, S.vel.x, S.anim.x, sdt, 12);
        [S.cam.y, S.vel.y] = stepSpring(S.cam.y, S.vel.y, S.anim.y, sdt, 12);
        let lz = Math.log(S.cam.z); [lz, S.vel.z] = stepSpring(lz, S.vel.z, S.anim.lz, sdt, 12); S.cam.z = Math.exp(lz);
        if (Math.hypot(S.cam.x - S.anim.x, S.cam.y - S.anim.y) * S.cam.z < 0.3 && Math.abs(lz - S.anim.lz) < 0.001 && Math.abs(S.vel.x) * S.cam.z < 1) {
          S.cam.x = S.anim.x; S.cam.y = S.anim.y; S.cam.z = Math.exp(S.anim.lz); S.anim = null; S.vel.x = S.vel.y = S.vel.z = 0;
        }
        emit('camera');
      } else if (S.inertia) {
        const f = Math.pow(0.9975, dt); S.inertia.x *= f; S.inertia.y *= f;
        S.cam.x -= S.inertia.x * dt / 1000 / S.cam.z; S.cam.y -= S.inertia.y * dt / 1000 / S.cam.z;
        // A throw that leaves the map is not left to coast over empty sea.
        const { x, y } = S.cam, b = S.bounds;
        if (Math.hypot(S.inertia.x, S.inertia.y) < 12 || x < b.minX || x > b.maxX || y < b.minY || y > b.maxY) { S.inertia = null; settleLimits(); }
        emit('camera');
      }
    }
    function frame(t) {
      S.raf = 0;
      const t0 = performance.now(), dt = S.last ? Math.min(40, t - S.last) : 16.7;
      if (S.last && !S.bench) { S.frameMs.push(t - S.last); if (S.frameMs.length > 240) S.frameMs.shift(); }
      S.last = t;
      physics(dt);
      const fading = draw(dt, t0);
      S.frames++;
      S.drawMs.push(performance.now() - t0); if (S.drawMs.length > 1200) S.drawMs.shift();
      if (S.anim || S.inertia || fading) invalidate(); else S.last = 0;
      S.outline?.follow();
      emit('frame'); // layers drawn over the map (notes) follow the camera in the same frame
      emit('follow'); // and the diagrams laid out on it
      emit('chain'); // and the cause and effect arrows
    }

    // ---------- text ----------
    let segTh;
    const textCache = new Map();
    let measured = 0;
    const subjectFont = () => (S.theme !== 'dots' ? '600 ' : '400 ') + (S.W < 600 ? 11 : snug() ? 13 : 15) + 'px ' + SERIF;
    // Prepare the next zoom tier in idle slices. First-use font matching and
    // word measurement are expensive on a cold map, especially on mobile.
    function prepareSubjects() {
      if (!S.gpu || S.cam.z >= .15 || !window.requestIdleCallback) return;
      const model = S.model, lang = S.lang, font = subjectFont();
      const subjects = S.regions.filter(r => r.depth === 1);
      let i = 0;
      function measure(deadline) {
        if (!S.gpu || S.model !== model || S.lang !== lang || S.cam.z >= .15) return;
        const end = performance.now() + 3;
        while (i < subjects.length && deadline.timeRemaining() > 2 && performance.now() < end) {
          const name = nameOf(subjects[i++].v);
          wrapText(name, font, 84);
          wrapText(name, font, 170);
        }
        if (i < subjects.length) window.requestIdleCallback(measure);
      }
      if (subjects.length) window.requestIdleCallback(measure);
    }
    const nameOf = i => { const l = S.model.nodes[i].label || {}; return ((S.lang === 'th' && l.th) || l.en || l.th || S.model.nodes[i].id).trim(); };
    // Wraps a full name to lines no wider than max. Thai breaks at word boundaries found by the
    // browser's segmenter; nothing is ever shortened.
    function wrapText(text, font, max) {
      const key = font + '|' + max + '|' + text, hit = textCache.get(key); if (hit) return hit; measured++;
      ctx.font = font;
      const width = s => ctx.measureText(s).width, out = [];
      const parts = [];
      for (const word of text.split(/(?<=[\s/])|(?<=-)/)) {
        if (/[฀-๿]/.test(word) && Intl.Segmenter && width(word) > max) {
          segTh ||= new Intl.Segmenter('th', { granularity: 'word' });
          for (const s of segTh.segment(word)) parts.push(s.segment);
        } else parts.push(word);
      }
      let line = '';
      for (const p of parts) { if (line && width((line + p).trimEnd()) > max) { out.push(line.trim()); line = p.trimStart(); } else line += p; }
      if (line.trim()) out.push(line.trim());
      const r = { lines: out, w: Math.max(...out.map(width)) };
      if (textCache.size > 8000) textCache.clear(); textCache.set(key, r); return r;
    }

    // ---------- labels ----------
    // A label is a block of lines fixed to its concept by a screen offset. Placement runs when the
    // view changes, with bounded refreshes during motion. Between runs labels ride their concepts.
    const rectOf = l => { const x = toScreenX(px(l.i)) + l.dx, y = toScreenY(py(l.i)) + l.dy; return { x0: x, y0: y, x1: x + l.w, y1: y + l.h, i: l.i, kind: l.kind }; };
    function reservedRects(now) {
      if (now - S.reservedAt < 600) return S.reserved;
      S.reservedAt = now; S.reserved = []; const c = canvas.getBoundingClientRect();
      for (const q of ['.map-tools', '.brand', '.search-pill', '.banner']) { const el = document.querySelector(q); if (!el || el.hidden) continue; const b = el.getBoundingClientRect(); if (b.width) S.reserved.push({ x0: b.left - c.left - 4, y0: b.top - c.top - 4, x1: b.right - c.left + 4, y1: b.bottom - c.top + 4 }); }
      return S.reserved;
    }
    // "Painted with dots": a few large dots in every subject, more as the view comes closer. They are the concepts
    // with the atlas's highest score (links, subtopics, place in the hierarchy), kept apart so they never pile up.
    // The score describes this atlas, not how important an idea is in geography.
    const TIERS = [{ per: 3, gap: 330, r: 6.5, from: 0 }, { per: 9, gap: 200, r: 5.2, from: 1.2 }, { per: 20, gap: 130, r: 4.2, from: 2 }];
    function ranked() {
      const model = S.model;
      if (S.rankedFor === model) return S.rankedList;
      S.rankedFor = model; S.rankedList = []; S.marked = new Set();
      const nodes = model.nodes, subject = i => { let v = i, g = 0; while (v >= 0 && nodes[v].depth > 1 && g++ < 80) v = nodes[v].parent; return v; };
      const order = nodes.map((n, i) => i).filter(i => nodes[i].depth > 1).sort((a, b) => nodes[b].imp - nodes[a].imp || a - b), count = new Map();
      TIERS.forEach((t, tier) => {
        for (const i of order) {
          const s = subject(i);
          if (S.marked.has(i) || (count.get(s) || 0) >= t.per || S.rankedList.some(([j]) => (S.hx[i] - S.hx[j]) ** 2 + (S.hy[i] - S.hy[j]) ** 2 < t.gap * t.gap)) continue;
          count.set(s, (count.get(s) || 0) + 1); S.marked.add(i); S.rankedList.push([i, tier]);
        }
      });
      return S.rankedList;
    }
    // The ranked dots that show at this zoom, as [node, radius on screen, ring width, colour, opacity].
    // "With dots" draws them as town symbols: a ring in the subject's colour around paper, and a centre.
    // Painted in the dark draws them as small city lights.
    function marks() {
      const town = S.theme === 'towns';
      if (!S.model || !(town || (S.dark && S.theme === 'painted'))) return [];
      const t = S.cam.z / S.fitZ, phone = S.W < 600, dim = S.sel >= 0 ? 0.38 : 1, out = [];
      const fade = 1 - 0.5 * smooth(1.35, 2.4, t), paper = S.dark ? PAPER.dark : PAPER.light;
      for (const [i, tier] of ranked()) {
        if (S.lod && !S.lod.visible(i)) continue;
        if (town) {
          const { r, from } = TIERS[tier], alpha = (from ? smooth(from, from + 0.6, t) : 1) * dim, size = r * (phone ? 0.82 : 1);
          if (alpha > 0.02) out.push([i, size + 1.6, 0, paper, alpha * 0.9], [i, size, Math.max(1.5, size * 0.3), S.nodeInk[i], alpha], [i, size * 0.38, 0, S.nodeInk[i], alpha]);
        } else {
          // On a small map only each subject's few brightest show from far out; the rest light up on the way in.
          const alpha = tier && snug() ? smooth(1.15, 1.8, t) : 1;
          const size = tier ? 1.5 : 2.6, col = blend(S.colors[S.model.nodes[i].branch], '#ffffff', 0.6);
          if (alpha > 0.02) out.push([i, size * (snug() ? 3 : 3.6), 0, col, fade * 0.13 * dim * alpha], [i, size, 0, col, fade * 0.95 * dim * alpha]);
        }
      }
      return out;
    }
    S.marks = marks;
    // Returns false when a time budget (ms) ran out before the names were measured.
    function placeLabels(now, moving = false, budget = 0) {
      const { W, H, sx, sy, rad } = S, z = S.cam.z, nodes = S.model.nodes, phone = W < 600, bottom = H - S.inset, dim = S.sel >= 0;
      const cell = 64, taken = new Map(), dots = new Map(), DC = 32;
      const key = (a, b) => a * 4099 + b;
      const eachCell = (g, x0, y0, x1, y1, f) => { for (let a = Math.floor(x0 / g); a <= Math.floor(x1 / g); a++) for (let b = Math.floor(y0 / g); b <= Math.floor(y1 / g); b++) if (f(key(a, b))) return true; return false; };
      const occupy = (x0, y0, x1, y1) => { const r = { x0, y0, x1, y1 }; eachCell(cell, x0, y0, x1, y1, k => { let l = taken.get(k); if (!l) taken.set(k, l = []); l.push(r); }); };
      const blocked = (x0, y0, x1, y1, gap, up = 1) => eachCell(cell, x0 - gap, y0 - gap, x1 + gap, y1 + gap, k => { const l = taken.get(k); if (l) for (const r of l) if (x0 < r.x1 + gap && x1 > r.x0 - gap && y0 < r.y1 + up && y1 > r.y0 - up) return true; return false; });
      if (dotAlpha() > 0) for (const i of S.visible) { const k = key(Math.floor(sx[i] / DC), Math.floor(sy[i] / DC)); let l = dots.get(k); if (!l) dots.set(k, l = []); l.push(i); }
      const covered = (x0, y0, x1, y1, self, cap) => { let c = 0; eachCell(DC, x0 - 8, y0 - 8, x1 + 8, y1 + 8, k => { const l = dots.get(k); if (l) for (const j of l) { if (j === self) continue; const r = rad[j] + 1; if (sx[j] > x0 - r && sx[j] < x1 + r && sy[j] > y0 - r && sy[j] < y1 + r && ++c > cap) return true; } return false; }); return c; };
      for (const r of reservedRects(now)) occupy(r.x0, r.y0, r.x1, r.y1);

      // Half-pixel steps. A size that follows the zoom continuously makes every
      // zoom a new font, so each name is measured, drawn and uploaded again.
      const conceptSize = n => Math.round(2 * clamp(11.5 + 1.2 * Math.log2(Math.max(0.5, z)) + (n.imp > 0.3 ? 0.5 : 0), 11.5, 14) * (phone ? 0.92 : 1)) / 2;
      const conceptFont = i => (i === S.sel || nodes[i].imp > 0.34 ? '600 ' : '500 ') + conceptSize(nodes[i]) + 'px ' + SANS;
      // Concepts: hierarchy and importance first, then nearness to the middle of the view.
      const limit = Math.round(W * (bottom - S.top) / (phone ? 4200 : 5600)), cx = W / 2 + S.left / 2, cy = midY(), far = Math.hypot(W, H) / 2, list = [];
      // Below every eligible zoom threshold only region names can appear.
      if (z >= 0.28) for (const i of S.visible) {
        const n = nodes[i];
        const need = n.depth === 1 && n.status === 'core' ? 0.36 : n.status === 'core' ? 0.5 : 0.78 - 0.5 * n.imp;
        if (z < need || (z < need + 0.04 && !S.labels.get(i)?.on)) continue;
        const o = S.labels.get(i);
        list.push([n.imp + 0.14 * (1 - Math.hypot(sx[i] - cx, sy[i] - cy) / far) + (o && o.on ? 0.1 : 0), i]);
      }
      list.sort((a, b) => b[0] - a[0] || a[1] - b[1]);
      // Measuring many new names at once drops frames. Spread it over frames and
      // place them together once the likely ones are known.
      if (budget && !moving) {
        const from = performance.now(), known = measured;
        for (let k = 0; k < list.length && k < limit * 3 && (measured === known || performance.now() < from + budget); k++) {
          for (const max of [104, 150]) wrapText(nameOf(list[k][1]), conceptFont(list[k][1]), max);
        }
        // Wait only after real progress, so a slow device always reaches placement.
        if (measured !== known && performance.now() > from + budget / 2) return false;
      }

      const next = new Map();
      // On a long pan, keep valid names fixed to their nodes and fill only
      // the newly exposed gaps. Save polygon scoring for a stationary camera.
      if (moving) {
        for (const [i, label] of S.labels) {
          if (!label.on || (S.gpu && label.kind && (!S.lod.visible(i) || z < (label.kind === 1 ? .15 : .28)))) continue;
          const { x0, y0, x1, y1 } = rectOf(label);
          if (x0 < 5 || y0 < 5 || x1 > W - 5 || y1 > bottom - 4 || blocked(x0, y0, x1, y1, 4)) continue;
          occupy(x0, y0, x1, y1);
          next.set(i, label);
        }
      }
      // kind 0 branch name, 1 subject name, 2 concept name
      const tryPlace = (i, kind, must) => {
        if (next.has(i)) return true;
        const x = sx[i], y = sy[i], n = nodes[i], old = S.labels.get(i), r = rad[i];
        const size = kind === 0 ? (phone ? 13.5 : snug() ? 17 : 20) : kind === 1 ? (phone ? 11 : snug() ? 13 : 15) : conceptSize(n);
        const font = kind === 0 ? '600 ' + size + 'px ' + SERIF : kind === 1 ? subjectFont() : conceptFont(i);
        const lh = size * (S.lang === 'th' ? 1.42 : 1.16), gap = Math.max(r, kind === 2 && S.theme === 'towns' && S.marked?.has(i) ? 6 : 0) + (kind === 0 ? 6 : 4), name = nameOf(i);
        let best = null, options = 0;
        const region = !moving && kind < 2 ? S.regionOf.get(i) : null, widths = kind === 0 ? [phone ? 94 : 190, 400] : kind === 1 ? [84, 170] : [104, 150];
        const seen = new Set(), here = onScreen(i);
        for (const max of widths) {
          const t = wrapText(name, font, max), sig = t.lines.length + '|' + t.w; if (seen.has(sig)) continue; seen.add(sig);
          const w = t.w + 2, h = t.lines.length * lh;
          const spots = [[gap, -h / 2, 0], [-w / 2, gap, 1], [-w / 2, -gap - h, 1], [-w - gap, -h / 2, 2], [gap * 0.7, gap * 0.6, 0], [gap * 0.7, -gap * 0.6 - h, 0], [-w - gap * 0.7, gap * 0.6, 2], [-w - gap * 0.7, -gap * 0.6 - h, 2]];
          if (region) { // anywhere inside the part of its territory that is in view
            const bx0 = Math.max(6, toScreenX(region.box[0])), bx1 = Math.min(W - 6, toScreenX(region.box[2])), by0 = Math.max(S.top, toScreenY(region.box[1])), by1 = Math.min(bottom - 4, toScreenY(region.box[3]));
            for (const u of [0.25, 0.5, 0.75]) for (const v of [0.18, 0.34, 0.5, 0.66, 0.82]) spots.push([bx0 + (bx1 - bx0) * u - w / 2 - x, by0 + (by1 - by0) * v - h / 2 - y, 1]);
          }
          spots.forEach(([dx, dy, al], k) => {
            if (moving && best) return;
            const x0 = x + dx, y0 = y + dy, id = max + ':' + k;
            if (x0 < 5 || x0 + w > W - 5 || y0 < 5 || y0 + h > bottom - 4) return;
            const airy = kind === 1 && farSnug(); if (blocked(x0, y0, x0 + w, y0 + h, kind === 2 ? 4 : airy ? 14 : 5, airy ? 10 : 1)) return;
            if (region) { const q = toWorld(x0 + w / 2, y0 + h / 2); if ((k >= 8 || !here) && !inLoops(region.coarse, q.x, q.y)) return; }
            // Coverage cost saturates at 15 dots for region names. Dense branch
            // labels remain mandatory even at the smallest phone overview.
            const cap = kind === 0 ? 15 : kind === 1 ? 30 : must ? 2 : 0;
            const c = covered(x0, y0, x0 + w, y0 + h, i, cap);
            if (kind !== 0 && c > cap) return;
            let cost = Math.min(60, c * (kind < 2 ? 4 : 8)) + (kind < 2 && x > x0 - r && x < x0 + w + r && y > y0 - r && y < y0 + h + r ? 16 : 0) + Math.min(k, 8) * 0.7 + Math.hypot(dx + w / 2, dy + h / 2) * (kind < 2 ? 0.1 : 0.05) + (t.lines.length - 1) * (kind === 2 ? 1.6 : 0.8);
            if (region && (!best || cost < best.cost + 9)) { // the whole name should sit in its own ground
              const a = toWorld(x0, y0 + h / 2), b = toWorld(x0 + w, y0 + h / 2), c0 = toWorld(x0 + w / 2, y0), c1 = toWorld(x0 + w / 2, y0 + h);
              for (const q of [a, b, c0, c1]) if (!inLoops(region.coarse, q.x, q.y)) cost += kind === 1 ? 22 : 14;
            }
            if (old && old.on && old.spot === id) cost -= 9;
            options++;
            if (!best || cost < best.cost) best = { cost, dx, dy, w, h, lines: t.lines, al, spot: id };
          });
          if (moving && best) break;
        }
        if (!best) return false;
        occupy(x + best.dx, y + best.dy, x + best.dx + best.w, y + best.dy + best.h);
        next.set(i, { i, kind, font, size, lh, dx: best.dx, dy: best.dy, w: best.w, h: best.h, lines: best.lines, al: best.al, spot: best.spot });
        return true;
      };
      if (dim) { tryPlace(S.sel, 2, true); const l = [...S.nbr].filter(i => i !== S.sel).sort((a, b) => nodes[b].imp - nodes[a].imp); if (z > 0.5) for (const i of l) if (onScreen(i)) tryPlace(i, 2, true); }
      for (const r of S.regions) if (r.depth === 0 && inSight(r)) tryPlace(r.v, 0, true);
      // The painted theme also names the large subjects from far out, so its textures can be read at once.
      const subjects = z < 0.15 ? (S.theme !== 'dots' ? S.regions.filter(r => r.depth === 1 && r.count >= (phone ? 260 : 130) && inSight(r)) : []) : S.regions.filter(r => r.depth > 0 && (r.depth === 1 ? inSight(r) && r.size * z > 34 : onScreen(r.v) && r.size * z > 80)).sort((a, b) => a.depth - b.depth || b.count - a.count || a.v - b.v);
      // Far out on a small map, branch names come first and only the biggest subjects join them, with room around each.
      const few = farSnug(), room = few ? Math.round((W - S.left) * (H - S.inset) / 75000) : phone ? 16 : 40;
      let subjectCount = 0;
      for (const r of few ? subjects.slice().sort((a, b) => a.depth - b.depth || b.count - a.count || a.v - b.v) : subjects) {
        if (subjectCount >= room) break;
        if (tryPlace(r.v, r.depth === 1 ? 1 : 2, false)) subjectCount++;
        else if (!few) subjectCount++;
      }
      // Large dots are named like towns, as far as there is room.
      let named = 0;
      for (const [i] of S.theme === 'towns' ? ranked() : []) { if (named >= Math.round(W * H / (farSnug() ? 60000 : 22000))) break; if (onScreen(i) && !next.has(i) && tryPlace(i, 2, false)) named++; }
      const deadline = moving ? performance.now() + 2 : Infinity;
      const startCount = next.size;
      for (let k = 0; k < list.length && next.size < limit; k++) {
        if (moving && (performance.now() >= deadline || (S.gpu && next.size >= startCount + 4))) break;
        tryPlace(list[k][1], 2, false);
      }

      for (const [i, l] of S.labels) if (!next.has(i)) l.on = false;
      for (const [i, l] of next) { const o = S.labels.get(i); l.on = true; l.alpha = o ? (o.spot === l.spot && o.kind === l.kind ? o.alpha : Math.min(o.alpha, 0.35)) : 0; S.labels.set(i, l); }
      S.labelAt = now;
      S.labelView = { x: S.cam.x, y: S.cam.y, z };
    }
    // A region is named while its anchor is in view, or while a good part of it is and it does not yet fill the screen.
    const inSight = r => {
      if (onScreen(r.v)) return true; if (r.size * S.cam.z > Math.min(S.W, S.H) * 2) return false;
      const x0 = toScreenX(r.box[0]), x1 = toScreenX(r.box[2]), y0 = toScreenY(r.box[1]), y1 = toScreenY(r.box[3]), w = Math.min(S.W, x1) - Math.max(0, x0), h = Math.min(S.H - S.inset, y1) - Math.max(S.top, y0);
      return w > 90 && h > 60;
    };
    const onScreen = i => (!S.lod || S.lod.visible(i)) && S.sx[i] > -20 && S.sx[i] < S.W + 20 && S.sy[i] > -20 && S.sy[i] < S.H - S.inset + 20;

    // ---------- drawing ----------
    // Render the same base layer once in world coordinates for moving cameras. No
    // labels, selection or displaced nodes are baked in. Cap memory at 16 MiB.
    // The texture resolution may be much lower than its display zoom. Bake
    // detail through the whole cached range so motion never drops a layer.
    const cacheZoom = 0.65;
    // The coast rings are drawn once the map is up, so the first view does not wait for them.
    function seaRings() {
      const have = S.rings;
      if (have && have.dark === S.dark && have.of === S.regions) return have;
      if (!S.ringsDue && typeof document !== 'undefined' && root.AtlasSea) S.ringsDue = setTimeout(function draw() {
        if (S.pointers.size || S.anim || S.inertia || S.wheeling || S.bench) { S.ringsDue = setTimeout(draw, 200); return; }
        S.ringsDue = 0;
        const paths = S.regions.filter(r => r.depth === 0).map(r => r.rough ||= trail(r.coarse));
        S.rings = { ...root.AtlasSea.rings(paths, S.bounds, S.dark), of: S.regions };
        dropNearby(); S.ground?.layer.remove(); S.ground = null; S.overview?.layer.remove(); S.overview = null;
        S.inked = ''; invalidate();
      }, 120);
      return null;
    }
    function overview(ground = false) {
      const key = ground ? 'ground' : 'overview';
      if (S[key]) return S[key];
      const m = root.AtlasSea?.REACH || 0, s = S.bounds, b = { minX: s.minX - m, minY: s.minY - m }, w = s.maxX - s.minX + 2 * m, h = s.maxY - s.minY + 2 * m;
      const z = Math.min(cacheZoom, (S.W < 600 ? 1280 : 2048) / Math.max(w, h));
      const layer = document.createElement('canvas');
      layer.width = Math.ceil(w * z); layer.height = Math.ceil(h * z);
      const args = [layer.getContext('2d'), layer.width, layer.height, 1, b.minX + layer.width / (2*z),
        b.minY + layer.height / (2*z), z, layer.height / 2, ground ? .34 : cacheZoom];
      if (ground) territories(...args, undefined, layer.width / 2); else baseLayer(...args);
      layer.className = 'map-overview';
      layer.hidden = true;
      layer.setAttribute('aria-hidden', 'true');
      canvas.before(layer);
      return S[key] = { layer, z, x: b.minX, y: b.minY };
    }

    // Deep in the map, filling the territory outlines again on every frame is the
    // largest cost of a pan or pinch. Fill them once for the screen plus a margin,
    // let the compositor move that bitmap, and refill only when the view leaves it
    // or the zoom has changed enough to show. A resting view still draws the
    // outlines straight to the map at full device resolution.
    function moveNearby(cx, cy, z, hh) {
      const { W, H } = S;
      let t = S.nearby;
      const left = cx - (W / 2 + S.left / 2) / z, top = cy - hh / z, right = left + W / z, bottom = top + H / z;
      if (!t || t.W !== W || t.H !== H || z > t.z * 1.6 || z < t.z / 1.6 ||
          left < t.left || top < t.top || right > t.right || bottom > t.bottom) {
        const res = Math.min(S.DPR, 2), w = W * 1.6, h = H * 1.6;
        if (!t) {
          const layer = document.createElement('canvas');
          layer.className = 'map-overview';
          layer.setAttribute('aria-hidden', 'true');
          canvas.before(layer);
          t = S.nearby = { layer, ctx: layer.getContext('2d'), x: cx, y: cy };
        }
        const pw = Math.ceil(w * res), ph = Math.ceil(h * res);
        if (t.layer.width !== pw || t.layer.height !== ph) { t.layer.width = pw; t.layer.height = ph; }
        else { t.ctx.resetTransform(); t.ctx.clearRect(0, 0, pw, ph); }
        t.ctx.globalAlpha = 1;
        // Keep most of the margin on the side the camera is heading for.
        const lead = (d, size) => Math.sign(d) * Math.min(Math.abs(d) * z, size * 0.2) / z;
        const mx = left + (W / 2 + S.left / 2) / z + lead(cx - t.x, W), my = top + H / 2 / z + lead(cy - t.y, H);
        Object.assign(t, { W, H, z, left: mx - w / 2 / z, right: mx + w / 2 / z, top: my - h / 2 / z, bottom: my + h / 2 / z, x: cx, y: cy });
        t.layer.style.width = w + 'px'; t.layer.style.height = h + 'px';
        territories(t.ctx, w, h, res, mx, my, z, h / 2, z, Math.min(W, H), w / 2);
      }
      if (t.layer.hidden) t.layer.hidden = false;
      t.layer.style.transform = 'translate3d(' + (t.left - left) * z + 'px,' + (t.top - top) * z + 'px,0) scale(' + z / t.z + ')';
    }
    function conceal(v) { const o = v ? '0' : ''; if (canvas.style.opacity !== o) canvas.style.opacity = o; }
    function dropNearby() { S.nearby?.layer.remove(); S.nearby = null; S.inked &&= 'stale'; }

    function draw(dt = 1000, now = performance.now()) {
      if (!S.gpu) return render(dt, now);
      try { return render(dt, now); }
      catch (error) {
        console.warn('Switching map to Canvas', error);
        fallback();
        return render(dt, now);
      }
    }
    function render(dt, now) {
      const { W, H, DPR, cam, N } = S, model = S.model, dark = S.dark, ink = dark ? INK.dark : INK.light;
      ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
      // Under WebGL this canvas holds only the territories. Leave it alone while the
      // camera rests (names fading in) and while it is empty under
      // a moving bitmap: touching it makes the browser present a full-screen layer.
      const view = [cam.x, cam.y, cam.z, W, H, DPR, S.inset, S.top].join('|');
      const still = !!S.gpu && S.inked === view;
      if (!still) {
        if (!S.gpu || S.inked) ctx.clearRect(0, 0, W, H);
        S.inked = '';
      }
      // An empty canvas still costs a full-screen blend. Zero opacity skips it and keeps its input.
      const bare = !!S.gpu && !still && !canvas.matches(':focus-visible');
      if (!model) return false;
      const z = cam.z, cx = cam.x, cy = cam.y, hw = W / 2 + S.left / 2, hh = midY();
      sea?.(hw - cx * z, hh - cy * z, z);
      const busy = S.bench || S.anim || S.inertia || S.pointers.size || S.wheeling;
      const dim = S.sel >= 0, tp0 = performance.now();
      const stamp = [cam.x.toFixed(2), cam.y.toFixed(2), z.toFixed(4), W, H, S.inset, S.sel, S.lang].join('|');
      let tp1;
      const dots = dotAlpha();
      const cached = !S.gpu && busy && dt < 1000 && z < cacheZoom && N >= 1000 &&
        !dim && !S.showLinks;
      if (S.firstBase) {
        const tile = S.firstBase;
        S.firstBase = null;
        if (tile.W === W && tile.H === H && tile.DPR === DPR && tile.z === z &&
            tile.x === cx && tile.y === cy && tile.midY === hh && !dim && !S.showLinks && !dark) {
          project(S, W, H, cx, cy, z, hh);
          ctx.save(); ctx.resetTransform(); ctx.drawImage(tile.bitmap, 0, 0); ctx.restore();
          tp1 = performance.now();
        } else paint();
        tile.bitmap.close();
      }
      // Cache only the territory background across moving frames. All GL layers
      // still track the live positions, including during a pinch.
      // At branch scale use the same ground at rest and in motion. A first
      // gesture should not rasterize a second copy of the entire world.
      const dragging = S.drag?.moved && (S.heldTimer || (stamp !== S.labelKey && stamp !== S.heldKey));
      const inMotion = S.inMotion = !!(S.bench || S.anim || S.inertia || S.wheeling || S.gesture || dragging) && !still;
      // The cached ground is a low-resolution bitmap; past a 2.5x upscale its outlines turn to blur,
      // so deeper moving views use a sharp bitmap of the area around the screen instead.
      const sharp = S.bounds && z / Math.min(cacheZoom, (S.W < 600 ? 1280 : 2048) / Math.max(S.bounds.maxX - S.bounds.minX, S.bounds.maxY - S.bounds.minY)) <= 2.5;
      const useGround = S.gpu && N >= 1000 && (z < .15 || (inMotion && dt < 1000 && sharp));
      const useNearby = S.gpu && !useGround && !still && N >= 1000 && inMotion && dt < 1000;
      if (S.nearby && !useNearby && !S.nearby.layer.hidden) S.nearby.layer.hidden = true;
      if (still) {
        tp1 = performance.now();
        S.lod.project(hh, radius);
        S.gpu.draw(hh, dark ? PAPER.dark : PAPER.light, ink);
      } else if (tp1 === undefined && useNearby) {
        if (S.ground && !S.ground.layer.hidden) S.ground.layer.hidden = true;
        moveNearby(cx, cy, z, hh);
        tp1 = performance.now();
        S.lod.project(hh, radius);
        S.gpu.draw(hh, dark ? PAPER.dark : PAPER.light, ink);
        conceal(bare);
      } else if (tp1 === undefined && (cached || useGround)) {
        // Without dots the ground alone is the whole picture under the names.
        const ground = !!useGround || dots === 0, { layer, z: scale, x: ox, y: oy } = overview(ground);
        const stale = ground ? S.overview : S.ground; if (stale && !stale.layer.hidden) stale.layer.hidden = true;
        // Let the compositor pan the cached bitmap. Keep names at screen resolution.
        if (layer.hidden) layer.hidden = false;
        const left = hw + (ox - cx) * z, top = hh + (oy - cy) * z;
        layer.style.transform = 'translate3d(' + left + 'px,' + top + 'px,0) scale(' + z / scale + ')';
        tp1 = performance.now();
        if (useGround) {
          S.lod.project(hh, radius);
          S.gpu.draw(hh, dark ? PAPER.dark : PAPER.light, ink);
          conceal(bare);
        }
      } else if (tp1 === undefined) {
        if (S.ground && !S.ground.layer.hidden) S.ground.layer.hidden = true;
        if (S.overview && !S.overview.layer.hidden) S.overview.layer.hidden = true;
        conceal(false);
        tp1 = baseLayer(ctx, W, H, DPR, cx, cy, z, hh);
        if (S.gpu) S.inked = view;
      }
      const tp2 = performance.now();
      let waiting = false;
      // Names
      // Keep labels attached through motion. A short pause with a finger still
      // down deserves the same full placement as releasing the pointer.
      const held = S.pointers.size && stamp !== S.labelKey ? stamp : null;
      if (S.heldKey !== held) {
        clearTimeout(S.heldTimer);
        S.heldKey = held;
        S.heldTimer = held ? setTimeout(() => {
          S.heldTimer = 0;
          invalidate();
        }, 100) : 0;
      }
      if (stamp !== S.labelKey) {
        const full = !busy || dt >= 1000 || (held && !S.heldTimer);
        const prev = S.labelView;
        if (full) {
          if (cached) project(S, W, H, cx, cy, z, hh);
          waiting = placeLabels(now, false, S.gpu && !S.initialLabels && dt < 1000 ? 6 : 0) === false;
          if (!waiting) {
            S.labelKey = stamp;
            locateView();
          }
        } else if (!cached && prev && (S.gpu || z >= cacheZoom) && now - S.labelAt >= 110 &&
          (Math.hypot(cx - prev.x, cy - prev.y) * z > Math.min(W, H) / 3 || z > prev.z * 1.5 || (S.gpu && z < prev.z * 0.75))) {
          placeLabels(now, true);
        }
      }
      // First paint should show legible names immediately, without redrawing
      // the entire map for an initial fade. Later transitions still animate.
      const ease = S.initialLabels || dt >= 1000 ? 1 : 1 - Math.exp(-dt / 70); let fading = waiting;
      const uploadDeadline = S.gpu && !S.initialLabels && dt < 1000 ? now + (busy ? 14 : 10) : 0;
      if (S.initialLabels) prepareSubjects();
      S.initialLabels = false;
      S.labelRects.length = 0; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
      const halo = dark ? 'rgba(17,27,27,.86)' : 'rgba(245,244,238,.86)';
      for (const kind of [2, 1, 0]) for (const [i, l] of S.labels) {
        if (l.kind !== kind) continue;
        l.alpha += ((l.on ? 1 : 0) - l.alpha) * ease;
        if (Math.abs((l.on ? 1 : 0) - l.alpha) > 0.02) fading = true; else l.alpha = l.on ? 1 : 0;
        if (!l.on && l.alpha <= 0) { S.labels.delete(i); continue; }
        const r = rectOf(l); if (r.x1 < 0 || r.x0 > W || r.y1 < 0 || r.y0 > H) continue;
        const alpha = l.alpha * (dim && !S.nbr.has(i) ? (kind === 2 ? 0.4 : 0.6) : 1);
        if (S.gpu) {
          if (!S.gpu.label(l, r, alpha, kind < 2 ? S.nodeInk[i] : ink, uploadDeadline)) {
            l.alpha = 0;
            fading = true;
          } else if (l.on) S.labelRects.push(r);
          continue;
        }
        if (l.on) S.labelRects.push(r);
        ctx.font = l.font; ctx.textAlign = l.al === 0 ? 'left' : l.al === 1 ? 'center' : 'right'; ctx.globalAlpha = alpha;
        ctx.lineWidth = kind === 2 ? 3 : 3.4; ctx.strokeStyle = halo; ctx.fillStyle = kind < 2 ? (S.nodeInk[i] || S.ink[model.nodes[i].branch]) : ink;
        const tx = l.al === 0 ? r.x0 + 1 : l.al === 1 ? (r.x0 + r.x1) / 2 : r.x1 - 1;
        l.lines.forEach((s, k) => ctx.strokeText(s, tx, r.y0 + (k + 0.5) * l.lh)); l.lines.forEach((s, k) => ctx.fillText(s, tx, r.y0 + (k + 0.5) * l.lh));
      }
      ctx.globalAlpha = 1;
      S.gpu?.finish();
      const tp3 = performance.now(), pr = S.prof || (S.prof = { under: 0, nodes: 0, labels: 0 });
      pr.under = pr.under * 0.9 + (tp1 - tp0) * 0.1; pr.nodes = pr.nodes * 0.9 + (tp2 - tp1) * 0.1; pr.labels = pr.labels * 0.9 + (tp3 - tp2) * 0.1;
      return fading;
    }
    function project({ sx, sy, rad, visible }, W, H, cx, cy, z, hh) {
      const { N, model } = S, hw = W / 2 + S.left / 2, m = 24;
      visible.length = 0;
      for (let i = 0; i < N; i++) {
        const x = (S.hx[i] - cx) * z + hw, y = (S.hy[i] - cy) * z + hh; sx[i] = x; sy[i] = y;
        if (x > -m && x < W + m && y > -m && y < H + m) { visible.push(i); rad[i] = radius(model.nodes[i], z); }
      }
    }
    // hw is the screen x of the camera centre. Offscreen bitmaps (ground, nearby) centre on their own
    // canvas, so they pass W / 2; only the live view shifts by the docked panel (S.left).
    function territories(ctx, W, H, DPR, cx, cy, z, hh, detailZoom, span = Math.min(W, H), hw = W / 2 + S.left / 2) {
      const { dark } = S;
      // Territories: cached world-space outlines, only the transform changes. A region fades in once it is
      // big enough on screen to read, and thins out when the view is deep inside it.
      ctx.setTransform(DPR * z, 0, 0, DPR * z, DPR * (hw - cx * z), DPR * (hh - cy * z));
      const vx0 = cx - hw / z, vx1 = cx + (W - hw) / z, vy0 = cy - hh / z, vy1 = cy + (H - hh) / z;
      const painted = S.theme !== 'dots' && root.AtlasPaint;
      const outline = (r, px) => !r.outer || detailZoom < 0.35 || px < 150
        ? (r.rough ||= trail(r.coarse)) : detailPath(r, 'fine', r.outer, vx0, vy0, vx1, vy1);
      // The sea goes down first, for all branches at once, so that no branch's rings cross another's land.
      // Rings reach past a branch's box, so a branch just off screen still gets its own.
      const reach = root.AtlasSea?.REACH || 0;
      root.AtlasSea?.coast(ctx, seaRings(), S.regions.filter(r => r.depth === 0 && r.box[2] >= vx0 - reach && r.box[0] <= vx1 + reach && r.box[3] >= vy0 - reach && r.box[1] <= vy1 + reach)
        .map(r => outline(r, r.size * detailZoom)), detailZoom, dark ? PAPER.dark : PAPER.light);
      for (const r of S.regions) {
        const b = r.box; if (b[2] < vx0 || b[0] > vx1 || b[3] < vy0 || b[1] > vy1) continue;
        // Subjects are told apart by their texture here; their own outlines would only tangle over it.
        if (painted && r.depth > 0) continue;
        if (r.depth > 1 && detailZoom < 0.45) continue;
        const px = r.size * detailZoom, show = r.depth === 0 ? smooth(4, 16, px) : r.depth === 1 ? 1 : smooth(54, 120, px); if (show < 0.02) continue;
        const a = show * (1 - 0.4 * smooth(span * 0.9, span * 2.6, px)) * (dark ? 0.8 : 1), path = outline(r, px);
        if (painted) { paintBranch(ctx, r, path, a, z, detailZoom); continue; }
        const rc = r.depth ? S.subCol.get(r.depth === 1 ? r.v : subOf(r.v)) || S.colors[r.branch] : S.colors[r.branch]; ctx.fillStyle = rc; ctx.globalAlpha = a * [0.13, 0.1, 0.1][r.depth]; ctx.fill(path, 'evenodd');
        if (r.inner && detailZoom >= 0.35 && (r.depth === 0 || px > 120)) { ctx.globalAlpha = a * [0.06, 0.04, 0.04][r.depth]; ctx.fill(detailPath(r, 'soft', r.inner, vx0, vy0, vx1, vy1), 'evenodd'); }
        ctx.strokeStyle = rc; ctx.lineWidth = (r.depth === 0 ? 1.1 : 0.8) / z; ctx.globalAlpha = a * [0.34, 0.24, 0.2][r.depth]; ctx.stroke(path);
      }
    }
    // One branch in the painted theme: a wash, then each subject's colour and texture inside the branch's outline.
    // The textures fade as the view comes closer, so names stay easy to read.
    // Dark is its own design rather than the light colours dimmed: fills sink towards a near-black paper and
    // textures are thin marks in the subject's own colour.
    function paintBranch(ctx, r, path, a, z, detailZoom) {
      const { dark } = S, rc = S.colors[r.branch], name = S.model.nodes[r.v].id;
      ctx.save();
      if (dark) a /= 0.8; // territories dim in dark; these colours are already deep
      ctx.globalAlpha = Math.min(1, a * (dark ? 0.28 : 0.3)); ctx.fillStyle = dark ? blend(rc, '#000000', 0.53) : rc;
      ctx.fill(path, 'evenodd');
      ctx.clip(path, 'evenodd');
      const art = 1 - 0.65 * smooth(0.22, 0.9, detailZoom);
      for (const zone of r.zones?.length ? r.zones : [{ v: r.v, loops: null }]) {
        const area = zone.loops ? (zone.path ||= trail(zone.loops)) : path;
        const col = S.subCol?.get(zone.v) || rc, deep = blend(col, '#1d3327', 0.3), lite = blend(col, '#fffaf0', 0.65);
        if (zone.loops) { ctx.globalAlpha = a * 0.3; ctx.fillStyle = dark ? blend(col, '#000000', 0.68) : col; ctx.fill(area, 'evenodd'); }
        const texture = root.AtlasPaint.pattern(ctx, root.AtlasPaint.presetFor(S.model.nodes[zone.v].id, name), dark ? col : deep, dark ? blend(col, '#000000', 0.35) : lite);
        if (texture) { ctx.globalAlpha = a * art * (dark ? 0.11 : 0.62) * (S.theme === 'towns' ? 0.4 : 1); ctx.fillStyle = texture; ctx.fill(area, 'evenodd'); } // quieter under the large dots
      }
      ctx.restore();
      if (!dark) { ctx.strokeStyle = blend(rc, '#1d3327', 0.3); ctx.lineWidth = 1.8 / z; ctx.globalAlpha = a * 0.8; ctx.stroke(path); return; }
      // In the dark the borders stay faint; the light is kept for the important ideas (marks, above).
      ctx.strokeStyle = rc; ctx.lineWidth = 1.2 / z; ctx.globalAlpha = Math.min(1, a * 0.4); ctx.stroke(path);
    }
    function baseLayer(ctx, W, H, DPR, cx, cy, z, hh, detailZoom = z) {
      const { N, model, dark } = S, m = 24;
      const view = ctx.canvas === canvas ? S : {
        sx: new Float32Array(N), sy: new Float32Array(N), rad: new Float32Array(N), visible: []
      };
      const paper = dark ? PAPER.dark : PAPER.light, ink = dark ? INK.dark : INK.light;
      if (S.gpu) S.lod.project(hh, radius);
      else project(view, W, H, view === S ? cx : cx + S.left / (2 * z), cy, z, hh);
      const { sx, sy, rad } = view;
      const dim = S.sel >= 0;
      territories(ctx, W, H, DPR, cx, cy, z, hh, detailZoom, undefined, ctx.canvas === canvas ? undefined : W / 2);
      ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.lineCap = 'round';
      if (S.gpu) {
        ctx.globalAlpha = 1;
        const start = performance.now();
        S.gpu.draw(hh, paper, ink);
        return start;
      }
      // Hierarchy lines, in the branch hue, quiet enough to sit under the territories' reading.
      const off = (a, b) => (sx[a] < -m && sx[b] < -m) || (sx[a] > W + m && sx[b] > W + m) || (sy[a] < -m && sy[b] < -m) || (sy[a] > H + m && sy[b] > H + m);
      // A cached picture of the whole map is only used while its dots are fully in.
      const shown = ctx.canvas === canvas ? dotAlpha() : 1;
      const treeA = clamp(0.1 + 0.16 * z, 0.1, 0.3) * (dim ? 0.45 : 1) * shown;
      for (const deep of shown ? [false, true] : []) {
        if (deep && detailZoom < 0.26) continue;
        const paths = new Map();
        for (let i = 0; i < N; i++) { const n = model.nodes[i], p = n.parent; if (p < 0 || (n.depth > 1) !== deep || off(i, p)) continue;
          // Leave long hierarchy links to the selection overlay at detail zoom.
          if (deep && Math.abs(sx[i] - sx[p]) + Math.abs(sy[i] - sy[p]) > 230 * z / detailZoom) continue;
          let g = paths.get(n.branch); if (!g) paths.set(n.branch, g = []); g.push(i); }
        for (const [b, ids] of paths) { ctx.beginPath(); ctx.strokeStyle = S.colors[b]; ctx.lineWidth = clamp(z, 0.5, 1.1); ctx.globalAlpha = treeA * (deep ? 0.8 : 1.2); for (const i of ids) { const p = model.nodes[i].parent; ctx.moveTo(sx[i], sy[i]); ctx.lineTo(sx[p], sy[p]); } ctx.stroke(); }
      }
      // Relationships: off until asked for. Strength sets width and opacity; unreviewed ones are dashed.
      const linkShown = S.showLinks ? linkAlpha() : 0;
      if (linkShown > 0) {
        const bins = [[], [], [], []];
        for (const e of model.edges) if (!off(e.a, e.b)) bins[e.w == null ? 0 : e.w < 0.4 ? 1 : e.w < 0.7 ? 2 : 3].push(e);
        ctx.strokeStyle = dark ? '#b9cfc2' : '#3f5f4e'; ctx.setLineDash([4, 4]);
        const alphas = [0.16, 0.2, 0.28, 0.4], widths = [0.7, 0.8, 1.1, 1.5];
        bins.forEach((l, b) => { if (!l.length) return; ctx.beginPath(); ctx.lineWidth = widths[b]; ctx.globalAlpha = alphas[b] * linkShown * (dim ? 0.4 : 1) * clamp(0.5 + z * 0.5, 0.5, 1); for (const e of l) { ctx.moveTo(sx[e.a], sy[e.a]); ctx.lineTo(sx[e.b], sy[e.b]); } ctx.stroke(); });
        ctx.setLineDash([]);
      }
      if (dim) {
        for (const e of S.nbrEdges) {
          const rel = e.kind === 'rel' ? model.edges[e.k] : null;
          ctx.beginPath(); ctx.strokeStyle = rel ? ink : S.colors[model.nodes[S.sel].branch]; ctx.lineWidth = rel ? 1 + 1.2 * (rel.w || 0) : 1.5; ctx.globalAlpha = rel ? 0.5 + 0.35 * (rel.w || 0) : 0.8;
          ctx.setLineDash(rel && rel.kind !== 'verified' ? [5, 4] : []); ctx.moveTo(sx[e.a], sy[e.a]); ctx.lineTo(sx[e.b], sy[e.b]); ctx.stroke();
        }
        ctx.setLineDash([]);
      }
      const tp1 = performance.now();
      // Concepts. All of them, batched by colour; proposed ones hollow.
      const dot = (x, y, r) => { if (r < 0.8) ctx.rect(x - r, y - r, 2 * r, 2 * r); else { ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, TAU); } };
      for (const b of shown ? S.buckets : []) {
        ctx.beginPath(); let any = false;
        for (const i of b.ids) { const x = sx[i], y = sy[i]; if (x < -m || x > W + m || y < -m || y > H + m || (dim && S.nbr.has(i))) continue; any = true; dot(x, y, b.hollow ? Math.max(0.7, rad[i] - 0.4) : rad[i]); }
        if (!any) continue;
        ctx.globalAlpha = (dim ? 0.38 : 1) * shown;
        if (b.hollow && z > 0.42) { ctx.fillStyle = paper; ctx.fill(); ctx.strokeStyle = b.col; ctx.lineWidth = clamp(1.3 * z, 0.9, 1.6); ctx.stroke(); } else { ctx.fillStyle = b.col; if (b.hollow) ctx.globalAlpha *= 0.75; ctx.fill(); }
      }
      if (ctx.canvas === canvas) for (const [i, r, ring, col, alpha] of marks()) {
        ctx.globalAlpha = alpha; ctx.beginPath(); ctx.arc(sx[i], sy[i], ring ? r - ring / 2 : r, 0, TAU);
        if (ring) { ctx.fillStyle = paper; ctx.fill(); ctx.strokeStyle = col; ctx.lineWidth = ring; ctx.stroke(); } else { ctx.fillStyle = col; ctx.fill(); }
      }
      ctx.globalAlpha = 1;
      if (dim) for (const i of S.nbr) {
        const r = Math.max(2, rad[i] || radius(model.nodes[i], z)) + (i === S.sel ? 1.5 : 0.5); ctx.beginPath(); ctx.arc(sx[i], sy[i], r, 0, TAU);
        if (model.nodes[i].status === 'proposed') { ctx.fillStyle = paper; ctx.fill(); ctx.strokeStyle = S.tint[i]; ctx.lineWidth = 1.6; ctx.stroke(); } else { ctx.fillStyle = S.tint[i]; ctx.fill(); }
        if (i === S.sel) { ctx.beginPath(); ctx.arc(sx[i], sy[i], r + 3.5, 0, TAU); ctx.strokeStyle = ink; ctx.lineWidth = 1.5; ctx.stroke(); }
      }
      return tp1;
    }
    // Where am I: the regions around the middle of the view, once they fill it.
    function locateView() {
      const chain = [], span = Math.min(S.W, S.H - S.top - S.inset);
      if (S.cam.z > S.fitZ * 1.3) for (const r of S.regions) { if (r.size * S.cam.z < span * 0.75) continue; const b = r.box; if (S.cam.x < b[0] || S.cam.x > b[2] || S.cam.y < b[1] || S.cam.y > b[3]) continue; if (r.depth < 2 && inLoops(r.outer || r.coarse, S.cam.x, S.cam.y)) chain[r.depth] = r.v; }
      const key = chain.join('>'); if (key !== S.place) { S.place = key; emit('place', chain.filter(v => v !== undefined)); }
    }

    // A release can rasterize the exact same Canvas base on a worker. Only
    // the matching fit camera can consume it, once, before the first input.
    if (background) {
      const { cache, W, H, DPR } = background;
      Object.assign(S, { W, H, DPR, top: 64, inset: 124 });
      setModel(launchModel(cache), Float32Array.from(cache.x), Float32Array.from(cache.y),
        cache.launch.colors, cache.regions);
      const { x, y, z } = S.cam;
      if (z >= .15) return null;
      baseLayer(ctx, W, H, DPR, x, y, z, midY());
      return { W, H, DPR, x, y, z, midY: midY(), count: cache.launch.count, bitmap: canvas.transferToImageBitmap() };
    }
    // ---------- pointer interaction ----------
    function pos(e) { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
    const samples = (list, x, y, t) => { list.push({ x, y, t }); if (list.length > 8) list.shift(); };
    function velocityOf(list, t) {
      const last = list[list.length - 1], first = last && list.find(p => last.t - p.t <= 90);
      if (!last || !first) return { x: 0, y: 0 }; const d = last.t - first.t;
      return d >= 6 && t - last.t < 80 ? { x: (last.x - first.x) * 1000 / d, y: (last.y - first.y) * 1000 / d } : { x: 0, y: 0 };
    }
    // A lift can go missing (iPad Safari under load, a system gesture). A primary pointer means no other contact
    // of its kind is down, so anything still held from that kind is stale; without this, two of them would block
    // the map until a reload.
    function release(type) {
      let dropped = false;
      for (const [id, q] of S.pointers) if (!type || q.type === type) { S.pointers.delete(id); dropped = true; }
      if (!dropped) return;
      S.gesture = null; S.drag = null; clearTimeout(S.hold); S.labelKey = ''; settleLimits(); invalidate();
    }
    // For a layer that takes the pen over the map: stop any motion and drop contacts already down (a resting palm),
    // or take over a contact that layer had been using, so a second finger can still pinch.
    function grab() { release(); S.anim = null; S.inertia = null; S.vel.x = S.vel.y = S.vel.z = 0; }
    function hush() { clearTimeout(S.hold); if (S.drag) S.drag.held = true; }
    // A click that layer received but did not mean as ink: open the concept under it, if there is one.
    function pick(e) {
      const p = pos(e), i = hitTest(p.x, p.y, e.pointerType === 'touch' ? 22 : 12).i;
      if (S.outline) { S.outline.tap(p, e.pointerType); return true; }
      if (i >= 0) select(i);
      return i >= 0;
    }
    function adopt(e) { const p = { ...pos(e), type: e.pointerType }; S.pointers.set(e.pointerId, p); S.drag = { id: e.pointerId, hit: -1, start: p, last: p, moved: true, samples: [] }; }
    if (!background) {
      addEventListener('blur', () => release());
      addEventListener('pagehide', () => release());
      document.addEventListener('visibilitychange', () => { if (document.hidden) release(); });
    }
    canvas.addEventListener('pointerdown', e => {
      if (e.button !== 0) return;
      if (e.isPrimary) release(e.pointerType);
      if (S.pointers.size >= 2) return;
      const p = { ...pos(e), type: e.pointerType }; canvas.setPointerCapture(e.pointerId); S.pointers.set(e.pointerId, p);
      S.anim = null; S.inertia = null; S.vel.x = S.vel.y = S.vel.z = 0; // grab: interrupt any motion
      if (S.pointers.size === 2) {
        const [a, b] = [...S.pointers.values()]; S.gesture = { d: Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
        S.drag = null; return;
      }
      const touch = e.pointerType === 'touch', hit = hitTest(p.x, p.y, touch ? 22 : 12);
      S.drag = { id: e.pointerId, hit: hit.i, many: hit.many, label: hit.label, start: p, last: p, moved: false, samples: [] };
      samples(S.drag.samples, p.x, p.y, e.timeStamp);
      // Pen or finger held still on empty map: ask the app for quick find at that spot (nothing is selected or deselected).
      clearTimeout(S.hold);
      if (S.outline || (hit.i < 0 && !hit.label)) { const d0 = S.drag; S.hold = setTimeout(() => { if (S.drag === d0 && !d0.moved && S.pointers.size === 1) { d0.held = true; emit('longpress', d0.start); } }, 480); }
      invalidate();
    });
    canvas.addEventListener('pointermove', e => {
      const p = pos(e);
      if (!S.pointers.has(e.pointerId)) { // hover (mouse)
        if (e.pointerType === 'mouse' && !S.outline) { const h = hitTest(p.x, p.y, 10).i; if (h !== S.hover) { S.hover = h; canvas.style.cursor = h >= 0 ? 'pointer' : ''; emit('hover', h >= 0 && !(S.labels.get(h) && S.labels.get(h).on) ? h : -1, p); } }
        return;
      }
      S.pointers.set(e.pointerId, Object.assign(p, { type: e.pointerType }));
      if (S.pointers.size === 2 && S.gesture) {
        const [a, b] = [...S.pointers.values()], d = Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)), x = (a.x + b.x) / 2, y = (a.y + b.y) / 2;
        S.cam.x -= (x - S.gesture.x) / S.cam.z; S.cam.y -= (y - S.gesture.y) / S.cam.z; zoomAt(d / S.gesture.d, x, y); S.gesture = { d, x, y }; return;
      }
      const d = S.drag; if (!d || d.id !== e.pointerId) return;
      const dx = p.x - d.last.x, dy = p.y - d.last.y;
      if (!d.moved && Math.hypot(p.x - d.start.x, p.y - d.start.y) > (e.pointerType === 'touch' ? 12 : e.pointerType === 'pen' ? 10 : 6)) { d.moved = true; }
      if (d.moved) clearTimeout(S.hold);
      samples(d.samples, p.x, p.y, e.timeStamp);
      if (d.moved) {
        const b = S.bounds, over = (v, lo, hi) => v < lo ? lo - (lo - v) * 0.35 : v > hi ? hi + (v - hi) * 0.35 : v;
        S.cam.x = over(S.cam.x - dx / S.cam.z, b.minX, b.maxX); S.cam.y = over(S.cam.y - dy / S.cam.z, b.minY, b.maxY);
        emit('camera');
        invalidate();
      }
      d.last = p;
    });
    function endPointer(e, cancel) {
      S.pointers.delete(e.pointerId);
      if (S.gesture) { if (S.pointers.size < 2) { S.gesture = null; const rem = [...S.pointers]; if (rem.length) S.drag = { id: rem[0][0], hit: -1, start: rem[0][1], last: rem[0][1], moved: true, samples: [] }; else settleLimits(); } S.labelKey = ''; invalidate(); return; }
      const d = S.drag; if (!d || d.id !== e.pointerId) return; S.drag = null; clearTimeout(S.hold); S.labelKey = '';
      if (d.moved && !cancel && !reduced()) {
        const v = velocityOf(d.samples, e.timeStamp);
        if (Math.hypot(v.x, v.y) > 80) S.inertia = { x: clamp(v.x, -4000, 4000), y: clamp(v.y, -4000, 4000) }; else settleLimits();
      } else if (d.moved) settleLimits();
      if (!cancel && !d.moved && !d.held) {
        const now = performance.now();
        if (S.lastTap && now - S.lastTap.t < 320 && Math.hypot(S.lastTap.x - d.start.x, S.lastTap.y - d.start.y) < 24) { // double tap: zoom in at point
          S.lastTap = null; S.outline?.takeBack(); const w = toWorld(d.start.x, d.start.y); flyTo({ x: w.x, y: w.y, z: Math.min(zMax(), S.cam.z * 2.2) });
        } else {
          S.lastTap = { t: now, x: d.start.x, y: d.start.y };
          if (S.outline) S.outline.tap(d.start, e.pointerType);
          // Several dots under one finger in a far view: move closer instead of guessing.
          else if (d.hit >= 0 && !d.label && d.many > 1 && S.cam.z < 0.75 && e.pointerType === 'touch') { const w = toWorld(d.start.x, d.start.y); flyTo({ x: w.x, y: w.y, z: Math.min(zMax(), S.cam.z * 2.4) }); }
          else if (d.hit >= 0) select(d.hit);
          else if (S.sel >= 0) select(-1);
        }
      }
      invalidate();
    }
    canvas.addEventListener('pointerup', e => endPointer(e, false));
    canvas.addEventListener('pointercancel', e => endPointer(e, true));
    canvas.addEventListener('lostpointercapture', e => { if (S.pointers.has(e.pointerId)) endPointer(e, true); });
    canvas.addEventListener('wheel', e => { e.preventDefault(); const p = pos(e); zoomAt(Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0016)), p.x, p.y); clearTimeout(S.wheelT); S.wheeling = true; S.wheelT = setTimeout(() => { S.wheeling = false; settleLimits(); invalidate(); }, 100); }, { passive: false });
    canvas.addEventListener('dblclick', e => e.preventDefault());
    canvas.addEventListener('contextmenu', e => e.preventDefault()); // a held pen or finger opens quick find, not the callout menu

    // ---------- metrics for tests ----------
    function metrics() {
      S.labelKey = ''; draw(1000);
      const vis = S.visible, cell = 24, g = new Map();
      // Dot-spacing diagnostics use label candidates. Count the rendered
      // centers separately without a per-frame CPU projection of the graph.
      let visibleNodes = vis.length;
      if (S.gpu) {
        visibleNodes = 0;
        for (let i = 0; i < S.N; i++) {
          const x = toScreenX(px(i)), y = toScreenY(py(i));
          if (x >= 0 && x <= S.W && y >= 0 && y <= S.H) visibleNodes++;
        }
      }
      for (const i of vis) { const k = Math.floor(S.sx[i] / cell) + ',' + Math.floor(S.sy[i] / cell); (g.get(k) || g.set(k, []).get(k)).push(i); }
      let close12 = 0, indistinct = 0, overlapDots = 0;
      for (const i of vis) {
        const cx = Math.floor(S.sx[i] / cell), cy = Math.floor(S.sy[i] / cell); let near = Infinity;
        for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (const j of g.get((cx + dx) + ',' + (cy + dy)) || []) { if (j === i) continue; const d = Math.hypot(S.sx[i] - S.sx[j], S.sy[i] - S.sy[j]); if (d < near) near = d; if (j > i && d < 12) close12++; if (j > i && d < S.rad[i] + S.rad[j]) overlapDots++; }
        if (near < 16) indistinct++;
      }
      const L = S.labelRects.slice(), hits = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0; let overlaps = 0, under = 0, covers = 0, cut = 0;
      for (let a = 0; a < L.length; a++) { for (let b = a + 1; b < L.length; b++) if (hits(L[a], L[b])) overlaps++; if (S.reserved.some(r => hits(L[a], r))) under++; if (L[a].x0 < 0 || L[a].x1 > S.W) cut++; }
      for (const r of L) if (r.kind === 2) for (const i of vis) if (i !== r.i && S.sx[i] > r.x0 && S.sx[i] < r.x1 && S.sy[i] > r.y0 && S.sy[i] < r.y1) { covers++; break; }
      const avg = a => a.length ? a.reduce((s, v) => s + v, 0) / a.length : 0, pct = (a, p) => { const s = a.slice().sort((x, y) => x - y); return s.length ? s[Math.min(s.length - 1, Math.floor(s.length * p))] : 0; }, f = v => +v.toFixed(2);
      return { nodes: S.N, visibleNodes, labelCandidates: vis.length, labels: L.length, branchNames: L.filter(r => r.kind === 0).length, subjectNames: L.filter(r => r.kind === 1).length, labelOverlaps: overlaps, labelsUnderControls: under, labelsOffEdge: cut, conceptLabelsCoveringDots: covers, closePairs12px: close12, overlappingDots: overlapDots, indistinctTapTargets: indistinct, regions: S.regions.length,
        zoom: +S.cam.z.toFixed(3), W: S.W, H: S.H, drawMsAvg: f(avg(S.drawMs)), drawMsP95: f(pct(S.drawMs, 0.95)), frameMsAvg: f(avg(S.frameMs)), frameMsP95: f(pct(S.frameMs, 0.95)), profileMs: S.prof ? { territoriesAndLines: f(S.prof.under), concepts: f(S.prof.nodes), names: f(S.prof.labels) } : null };
    }
    // Scripted camera sweep: pan across the world and zoom in and out, measuring real frames.
    function benchmark(seconds = 4) {
      return new Promise(resolve => {
        S.frameMs.length = 0; S.drawMs.length = 0; S.bench = true; const start = performance.now(), home = { x: S.cam.x, y: S.cam.y, z: S.cam.z };
        const bounds = S.bounds, w = bounds.maxX - bounds.minX, h = bounds.maxY - bounds.minY;
        let prev = 0;
        (function tick(now) {
          if (prev) S.frameMs.push(now - prev); prev = now;
          const t = (now - start) / (seconds * 1000);
          if (t >= 1) { const keep = { f: S.frameMs.slice(), d: S.drawMs.slice() }; S.bench = false; S.cam.x = home.x; S.cam.y = home.y; S.cam.z = home.z; invalidate(); setTimeout(() => { S.frameMs = keep.f; S.drawMs = keep.d; resolve(metrics()); }, 80); return; }
          S.cam.z = home.z * Math.pow(6, 0.5 - 0.5 * Math.cos(t * TAU * 2)); S.cam.x = home.x + Math.sin(t * TAU * 1.5) * w * 0.2; S.cam.y = home.y + Math.cos(t * TAU) * h * 0.2;
          S.anim = null; invalidate(); requestAnimationFrame(tick);
        })(start);
      });
    }

    return {
      grab, adopt, hush, pick, origin: () => ({ x: toScreenX(0), y: toScreenY(0), z: S.cam.z }),
      relationships: i => adjacency().relationships(i),
      setChains(m) { S.chains = m; if (S.sel >= 0) select(S.sel, { silent: true }); else invalidate(); },
      refine(regions) {
        // Release refinement adds detail paths and deeper regions. The GPU
        // overview depends only on the original branch and subject loops.
        const sameGround = S.ground && regions.filter(r => r.depth < 2).length ===
          S.regions.filter(r => r.depth < 2).length &&
          regions.every(r => r.depth >= 2 || S.regionOf.get(r.v)?.coarse === r.coarse);
        setRegions(regions);
        dropNearby();
        S.labelKey = '';
        // An early gesture may have populated the cache before contours arrived.
        S.overview?.layer.remove();
        S.overview = null;
        if (!sameGround) {
          S.ground?.layer.remove();
          S.ground = null;
        }
        invalidate();
        // Avoid constructing a large offscreen canvas on the first pointer move.
        if (!S.gpu && S.N >= 1000) window.requestIdleCallback?.(() => {
          if (!S.pointers.size && !S.showLinks && S.sel < 0) overview();
        });
      },
      on, setModel, setLook, resize, fit, fitNodes, homeView: () => { if (!S.bounds) return null; const v = viewFor(S.bounds); return { x: v.x, y: v.y, z: clamp(v.z, 0.02, 2) }; }, flyTo, zoomAt: (f, x, y) => { const v = toWorld(x ?? S.W / 2, y ?? midY()); flyTo({ x: v.x, y: v.y, z: clamp((S.anim ? Math.exp(S.anim.lz) : S.cam.z) * f, zMin(), zMax()) }); }, select, setInset, setLeft, metrics, benchmark, invalidate,
      setTheme: d => { S.dark = d; paint(); invalidate(); }, setColors: c => { S.colors = c; paint(); invalidate(); }, 
      // The launch model gained its records in place: rebuild what was derived from the bare one.
      hydrate: c => { S.colors = c; if (S.gpu) { S.adj = root.AtlasGraph.adjacency(S.model); S.lod = root.AtlasLOD.create(S); } else S.adj = null; paint(); S.labelKey = ''; invalidate(); },
      setLang: l => { S.lang = l; S.labels.clear(); S.labelKey = ''; invalidate(); }, setShowLinks: v => { S.showLinks = v; invalidate(); }, setTop: v => { S.top = v; },
      get camera() { return S.cam; }, get selected() { return S.sel; }, get state() { return S; }, position: i => ({ x: toScreenX(px(i)), y: toScreenY(py(i)) }), worldPosition: i => ({ x: px(i), y: py(i) }),
    };
  }
  function launchModel({ ids, ranks, launch }) {
    const nodes = new Array(ids.length);
    for (let i = 0; i < ids.length; i++) {
      const row = ranks[i];
      nodes[i] = { id: ids[i], i, parent: row[0], branch: row[1], depth: row[4], imp: row[6],
        mix: launch.mix[i], label: launch.names[ids[i]] || null, status: 'core' };
    }
    return { nodes, edges: [] };
  }
  root.AtlasWorld = { create, launchModel };
})(globalThis);
