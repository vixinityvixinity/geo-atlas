/* Atlas world renderer: one continuous Canvas 2D space.
 * Every node is always drawn. Zoom reveals labels, not nodes: label tiers are
 * placed by importance with collision avoidance, shortened before dropped.
 * Motion is spring based, velocity aware and interruptible. */
(function (root) {
  'use strict';
  const TAU = Math.PI * 2;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const PAPER = { light: '#f4f1ea', dark: '#101518' };
  const INK = { light: '#1f2a2e', dark: '#e6ecee' };

  function create(canvas) {
    const ctx = canvas.getContext('2d');
    const reducedQuery = matchMedia('(prefers-reduced-motion: reduce)');
    const S = {
      model: null, N: 0, hx: null, hy: null, ox: null, oy: null, ovx: null, ovy: null,
      W: 1, H: 1, DPR: 1, cam: { x: 0, y: 0, z: 1 }, vel: { x: 0, y: 0, z: 0 }, anim: null, inset: 0,
      dark: false, lang: 'en', showLinks: true, sel: -1, hover: -1, nbr: new Set(), nbrEdges: [],
      moving: new Set(), pointers: new Map(), gesture: null, drag: null, raf: 0, last: 0,
      fitZ: 1, bounds: null, grid: new Map(), order: null, adj: null, sx: null, sy: null, buckets: [],
      visible: [], labelRects: [], frameMs: [], drawMs: [], frames: 0, listeners: {}, colors: [], inertia: null,
    };
    const CELL = 36;
    const on = (n, f) => { S.listeners[n] = f; };
    const emit = (n, a, b) => { if (S.listeners[n]) S.listeners[n](a, b); };
    const reduced = () => reducedQuery.matches;

    // ---------- model ----------
    function setModel(model, hx, hy, colors) {
      S.model = model; S.N = model.nodes.length; S.hx = hx; S.hy = hy; S.colors = colors;
      S.ox = new Float32Array(S.N); S.oy = new Float32Array(S.N); S.ovx = new Float32Array(S.N); S.ovy = new Float32Array(S.N);
      S.sx = new Float32Array(S.N); S.sy = new Float32Array(S.N);
      S.moving.clear(); S.sel = -1; S.hover = -1; S.nbr = new Set(); S.nbrEdges = [];
      S.adj = Array.from({ length: S.N }, () => []);
      model.nodes.forEach((n, i) => { if (n.parent >= 0) { S.adj[i].push({ to: n.parent, kind: 'tree' }); S.adj[n.parent].push({ to: i, kind: 'tree' }); } });
      model.edges.forEach((e, k) => { S.adj[e.a].push({ to: e.b, kind: 'rel', k }); S.adj[e.b].push({ to: e.a, kind: 'rel', k }); });
      S.order = Int32Array.from({ length: S.N }, (_, i) => i).sort((a, b) => model.nodes[b].imp - model.nodes[a].imp || (model.nodes[a].id < model.nodes[b].id ? -1 : 1));
      // static style buckets: branch x status x size tier
      const map = new Map();
      model.nodes.forEach((n, i) => {
        const tier = n.imp >= 0.75 ? 0 : n.imp >= 0.45 ? 1 : n.imp >= 0.3 ? 2 : 3;
        const k = n.branch + '|' + n.status + '|' + tier;
        if (!map.has(k)) map.set(k, { branch: n.branch, status: n.status, tier, ids: [] });
        map.get(k).ids.push(i);
      });
      S.buckets = [...map.values()];
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (let i = 0; i < S.N; i++) { minX = Math.min(minX, hx[i]); maxX = Math.max(maxX, hx[i]); minY = Math.min(minY, hy[i]); maxY = Math.max(maxY, hy[i]); }
      S.bounds = { minX: minX - 34, maxX: maxX + 34, minY: minY - 34, maxY: maxY + 34 };
      S.regions = [];
      const acc = new Map();
      model.nodes.forEach((n, i) => { let a = acc.get(n.branch); if (!a) acc.set(n.branch, a = { x: 0, y: 0, c: 0, root: -1 }); a.x += hx[i]; a.y += hy[i]; a.c++; if (n.level === 0 && a.root < 0) a.root = i; });
      for (const [b, a] of acc) if (a.root >= 0) S.regions.push({ branch: b, root: a.root, x: a.x / a.c, y: a.y / a.c, count: a.c });
      regrid(); fit({ instant: true }); invalidate();
    }
    const px = i => S.hx[i] + S.ox[i], py = i => S.hy[i] + S.oy[i];
    function regrid() {
      S.grid.clear();
      for (let i = 0; i < S.N; i++) {
        const k = Math.floor(S.hx[i] / CELL) + ',' + Math.floor(S.hy[i] / CELL);
        let c = S.grid.get(k); if (!c) S.grid.set(k, c = []); c.push(i);
      }
    }

    // ---------- camera ----------
    const midY = () => (S.H - S.inset) / 2;
    const toScreenX = x => (x - S.cam.x) * S.cam.z + S.W / 2;
    const toScreenY = y => (y - S.cam.y) * S.cam.z + midY();
    const toWorld = (x, y) => ({ x: (x - S.W / 2) / S.cam.z + S.cam.x, y: (y - midY()) / S.cam.z + S.cam.y });
    function boundsOf(list) {
      let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
      for (const i of list) { a = Math.min(a, S.hx[i]); c = Math.max(c, S.hx[i]); b = Math.min(b, S.hy[i]); d = Math.max(d, S.hy[i]); }
      return { minX: a - 40, maxX: c + 40, minY: b - 40, maxY: d + 40 };
    }
    function viewFor(b, pad = 16) {
      const bw = Math.max(40, b.maxX - b.minX), bh = Math.max(40, b.maxY - b.minY);
      const z = Math.min((S.W - pad * 2) / bw, (S.H - S.inset - pad * 2 - 48) / bh);
      return { x: (b.minX + b.maxX) / 2, y: (b.minY + b.maxY) / 2, z };
    }
    const zMin = () => S.fitZ * 0.7, zMax = () => 3.4;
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
    function zoomAt(f, sx = S.W / 2, sy = midY(), soft = true) {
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
      const b = S.bounds, vw = S.W / z, vh = (S.H - S.inset) / z;
      const x = clamp(S.cam.x, b.minX + vw * 0.15 - 0, b.maxX - vw * 0.15), y = clamp(S.cam.y, b.minY + vh * 0.15, b.maxY - vh * 0.15);
      const cx = (b.minX + b.maxX) / 2, cy = (b.minY + b.maxY) / 2;
      const nx = (b.maxX - b.minX) < vw * 0.7 ? cx : x, ny = (b.maxY - b.minY) < vh * 0.7 ? cy : y;
      if (Math.abs(nx - S.cam.x) > 0.5 || Math.abs(ny - S.cam.y) > 0.5 || Math.abs(z - S.cam.z) > 1e-3) flyTo({ x: nx, y: ny, z });
    }

    // ---------- sizing ----------
    function resize() {
      const r = canvas.getBoundingClientRect(), W = Math.max(1, r.width), H = Math.max(1, r.height), DPR = Math.min(window.devicePixelRatio || 1, 2);
      if (W === S.W && H === S.H && DPR === S.DPR && canvas.width === Math.round(W * DPR)) return;
      const first = S.W === 1 && S.H === 1;
      S.W = W; S.H = H; S.DPR = DPR; canvas.width = Math.round(W * DPR); canvas.height = Math.round(H * DPR);
      if (S.model) { if (first) fit({ instant: true }); else { const lo = viewFor(S.bounds).z; S.fitZ = clamp(lo, 0.02, 2); } }
      invalidate();
    }
    function setInset(px, animate = true) {
      const before = toWorld(S.W / 2, midY());
      S.inset = px;
      // Keep the world point that was at the centre under the new centre.
      if (!S.anim) { const after = toWorld(S.W / 2, midY()); S.cam.y += before.y - after.y; }
      invalidate();
    }

    // ---------- selection ----------
    function select(i, { fly = false, zoom = 0, silent = false } = {}) {
      S.sel = i; S.nbr = new Set(); S.nbrEdges = [];
      if (i >= 0) {
        S.nbr.add(i);
        for (const a of S.adj[i]) { S.nbr.add(a.to); S.nbrEdges.push({ a: i, b: a.to, kind: a.kind, k: a.k }); }
        if (fly) {
          const z = Math.max(S.cam.z, zoom || 1.35);
          flyTo({ x: px(i), y: py(i), z: Math.min(z, zMax()) });
        }
      }
      invalidate(); if (!silent) emit('select', i);
    }

    // ---------- hit testing ----------
    function candidatesNear(sx, sy, radius) {
      const w = toWorld(sx, sy), rw = radius / S.cam.z, out = [];
      const x0 = Math.floor((w.x - rw) / CELL), x1 = Math.floor((w.x + rw) / CELL), y0 = Math.floor((w.y - rw) / CELL), y1 = Math.floor((w.y + rw) / CELL);
      const seen = new Set();
      const test = i => { if (seen.has(i)) return; seen.add(i); const d = Math.hypot(toScreenX(px(i)) - sx, toScreenY(py(i)) - sy); if (d <= radius) out.push({ i, d }); };
      for (let gx = x0; gx <= x1; gx++) for (let gy = y0; gy <= y1; gy++) { const c = S.grid.get(gx + ',' + gy); if (c) for (const i of c) test(i); }
      for (const i of S.moving) test(i);
      return out.sort((a, b) => a.d - b.d);
    }

    // ---------- drawing ----------
    function invalidate() { if (!S.raf) S.raf = requestAnimationFrame(frame); }
    function physics(dt) {
      const sdt = dt / 1000;
      if (S.anim) {
        let a;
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
        if (Math.hypot(S.inertia.x, S.inertia.y) < 12) { S.inertia = null; settleLimits(); }
        emit('camera');
      }
      if (S.moving.size) { // elastic return of dragged nodes and their neighbours
        for (const i of S.moving) {
          if (S.drag && S.drag.n === i) continue;
          const k = 170, c = 15;
          S.ovx[i] += (-k * S.ox[i] - c * S.ovx[i]) * sdt; S.ovy[i] += (-k * S.oy[i] - c * S.ovy[i]) * sdt;
          S.ox[i] += S.ovx[i] * sdt; S.oy[i] += S.ovy[i] * sdt;
          if (Math.hypot(S.ox[i], S.oy[i]) < 0.15 && Math.hypot(S.ovx[i], S.ovy[i]) < 1.2) { S.ox[i] = S.oy[i] = S.ovx[i] = S.ovy[i] = 0; S.moving.delete(i); }
        }
      }
    }
    function palette() {
      const d = S.dark; return {
        paper: d ? PAPER.dark : PAPER.light, ink: d ? INK.dark : INK.light, tree: d ? '#8fa3ab' : '#6b7b82', link: d ? '#86d3d6' : '#23707a',
        halo: d ? 'rgba(16,21,24,.88)' : 'rgba(244,241,234,.9)', grid: d ? 'rgba(160,190,200,.055)' : 'rgba(40,60,70,.06)',
      };
    }
    const widthCache = new Map();
    function textWidth(font, text) { const k = font + '|' + text; let w = widthCache.get(k); if (w === undefined) { ctx.font = font; w = ctx.measureText(text).width; if (widthCache.size > 6000) widthCache.clear(); widthCache.set(k, w); } return w; }
    function labelText(i, max) {
      const l = S.model.nodes[i].label || {}, s = (S.lang === 'th' && l.th) ? l.th : (l.en || S.model.nodes[i].id);
      const t = s.replace(/\s*\([^)]*\)/g, '');
      if (t.length <= max) return t;
      const cut = t.slice(0, max - 1), sp = cut.lastIndexOf(' ');
      return (sp > max * 0.55 ? cut.slice(0, sp) : cut) + '…';
    }
    function frame(t) {
      S.raf = 0;
      const t0 = performance.now();
      const dt = S.last ? Math.min(40, t - S.last) : 16.7;
      if (S.last) S.frameMs.push(t - S.last); if (S.frameMs.length > 240) S.frameMs.shift();
      S.last = t;
      physics(dt);
      draw();
      S.frames++;
      const ms = performance.now() - t0; S.drawMs.push(ms); if (S.drawMs.length > 240) S.drawMs.shift();
      if (S.anim || S.inertia || S.moving.size || S.drag) invalidate(); else S.last = 0;
    }
    function draw() {
      const { W, H, DPR, cam, N } = S, model = S.model, P = palette();
      ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
      ctx.clearRect(0, 0, W, H);
      if (!model) return;
      const z = cam.z, cx = cam.x, cy = cam.y, hw = W / 2, hh = midY();
      const sx = S.sx, sy = S.sy;
      for (let i = 0; i < N; i++) { sx[i] = (S.hx[i] + S.ox[i] - cx) * z + hw; sy[i] = (S.hy[i] + S.oy[i] - cy) * z + hh; }
      const m = 30, inView = (x, y) => x > -m && x < W + m && y > -m && y < H + m;
      // graticule: faint world-space lines, doubling spacing as the view zooms out
      let step = 240; while (step * z < 70) step *= 2; while (step * z > 160) step /= 2;
      ctx.beginPath(); ctx.strokeStyle = P.grid; ctx.lineWidth = 1;
      for (let gx = Math.floor((cx - hw / z) / step) * step; gx < cx + hw / z; gx += step) { const x = (gx - cx) * z + hw; ctx.moveTo(x, 0); ctx.lineTo(x, H); }
      for (let gy = Math.floor((cy - hh / z) / step) * step; gy < cy + (H - hh) / z; gy += step) { const y = (gy - cy) * z + hh; ctx.moveTo(0, y); ctx.lineTo(W, y); }
      ctx.stroke();
      const dim = S.sel >= 0, tp0 = performance.now();
      // tree edges (containment)
      ctx.lineCap = 'round';
      for (const deep of [false, true]) { // containment lines: deeper levels are fainter so hubs do not read as spiders
        ctx.beginPath(); ctx.strokeStyle = P.tree; ctx.lineWidth = clamp(z * 0.9, 0.5, 1.3);
        ctx.globalAlpha = (dim ? 0.12 : clamp(0.2 + z * 0.12, 0.2, 0.42)) * (deep ? 0.55 : 1);
        for (let i = 0; i < N; i++) {
          const nd = model.nodes[i], p = nd.parent; if (p < 0 || (nd.level >= 3) !== deep) continue;
          const ax = sx[i], ay = sy[i], bx = sx[p], by = sy[p];
          if ((ax < -m && bx < -m) || (ax > W + m && bx > W + m) || (ay < -m && by < -m) || (ay > H + m && by > H + m)) continue;
          ctx.moveTo(ax, ay); ctx.lineTo(bx, by);
        }
        ctx.stroke();
      }      // relationships: weight sets opacity and width
      if (S.showLinks && model.edges.length) {
        const bins = [[], [], [], []];
        for (let k = 0; k < model.edges.length; k++) {
          const e = model.edges[k], w = e.w == null ? -1 : e.w;
          const ax = sx[e.a], ay = sy[e.a], bx = sx[e.b], by = sy[e.b];
          if ((ax < -m && bx < -m) || (ax > W + m && bx > W + m) || (ay < -m && by < -m) || (ay > H + m && by > H + m)) continue;
          bins[w < 0 ? 0 : w < 0.4 ? 1 : w < 0.7 ? 2 : 3].push(k);
        }
        const alphas = [0.13, 0.2, 0.3, 0.46], widths = [0.6, 0.8, 1.1, 1.5];
        ctx.strokeStyle = P.link;
        // While the map is moving, draw the strongest links first up to a budget (600): thousands of long strokes
        // stall a software-rendered canvas and starve touch input. Everything returns when the map settles.
        let budget = (S.drag || S.gesture || S.inertia || S.anim) ? 600 : Infinity;
        for (let b = 3; b >= 0; b--) if (bins[b].length > budget) bins[b].length = Math.max(budget, 0), budget = 0; else budget -= bins[b].length;
        for (let b = 0; b < 4; b++) {
          if (!bins[b].length) continue;
          ctx.beginPath(); ctx.lineWidth = widths[b]; ctx.globalAlpha = (dim ? 0.4 : 1) * alphas[b];
          for (const k of bins[b]) { const e = model.edges[k]; ctx.moveTo(sx[e.a], sy[e.a]); ctx.lineTo(sx[e.b], sy[e.b]); }
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
      // highlighted edges of the selection
      if (dim) {
        for (const e of S.nbrEdges) {
          const col = S.colors[model.nodes[S.sel].branch] || P.link;
          ctx.beginPath(); ctx.strokeStyle = col; ctx.lineWidth = e.kind === 'tree' ? 1.6 : 1.9; ctx.globalAlpha = 0.9;
          ctx.setLineDash(e.kind === 'rel' ? [5, 4] : []); ctx.moveTo(sx[e.a], sy[e.a]); ctx.lineTo(sx[e.b], sy[e.b]); ctx.stroke();
        }
        ctx.setLineDash([]); ctx.globalAlpha = 1;
      }
      const tp1 = performance.now();
      // nodes: batched by style, always all drawn
      const zf = clamp(0.5 + 0.5 * Math.pow(z, 0.55), 0.5, 1.7), baseR = [6.4, 4.5, 3.1, 2.3]; S.zf = zf;
      const visible = S.visible; visible.length = 0;
      for (let i = 0; i < N; i++) if (inView(sx[i], sy[i])) visible.push(i);
      for (const b of S.buckets) {
        const r = Math.max(1.05, baseR[b.tier] * zf), col = S.colors[b.branch] || '#888';
        ctx.beginPath();
        for (const i of b.ids) { const x = sx[i], y = sy[i]; if (x < -m || x > W + m || y < -m || y > H + m) continue; if (dim && S.nbr.has(i)) continue; ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, TAU); }
        const dimA = dim ? 0.3 : 1;
        if (b.status === 'proposed') { ctx.globalAlpha = dimA; ctx.fillStyle = P.paper; ctx.fill(); ctx.strokeStyle = col; ctx.lineWidth = clamp(1.4 * zf, 1, 2); ctx.stroke(); }
        else { ctx.globalAlpha = dimA * (b.status === 'record' ? 0.8 : b.status === 'synthetic' ? 0.7 : 1); ctx.fillStyle = b.status === 'synthetic' ? (S.dark ? '#7f9199' : '#8b979c') : col; ctx.fill(); }
      }
      ctx.globalAlpha = 1;
      const drawDot = (i, ring) => {
        const n = model.nodes[i], tier = n.imp >= 0.75 ? 0 : n.imp >= 0.45 ? 1 : n.imp >= 0.3 ? 2 : 3, r = Math.max(1.4, baseR[tier] * zf) + (ring ? 1.5 : 0), col = S.colors[n.branch] || '#888';
        ctx.beginPath(); ctx.arc(sx[i], sy[i], r, 0, TAU);
        if (n.status === 'proposed') { ctx.fillStyle = P.paper; ctx.fill(); ctx.strokeStyle = col; ctx.lineWidth = 1.6; ctx.stroke(); } else { ctx.fillStyle = col; ctx.fill(); }
        if (ring) { ctx.beginPath(); ctx.arc(sx[i], sy[i], r + 3.5, 0, TAU); ctx.strokeStyle = P.ink; ctx.lineWidth = 1.5; ctx.stroke(); }
      };
      if (dim) { for (const i of S.nbr) if (i !== S.sel) drawDot(i, false); drawDot(S.sel, true); }
      const tp2 = performance.now();
      // labels
      S.labelRects.length = 0;
      const placed = new Map(), cell = 56;
      const free = (x0, y0, x1, y1) => {
        for (let gx = Math.floor(x0 / cell); gx <= Math.floor(x1 / cell); gx++) for (let gy = Math.floor(y0 / cell); gy <= Math.floor(y1 / cell); gy++) {
          const l = placed.get(gx * 4099 + gy); if (!l) continue;
          for (const r of l) if (x0 < r.x1 + 3 && x1 > r.x0 - 3 && y0 < r.y1 + 1 && y1 > r.y0 - 1) return false;
        }
        return true;
      };
      const dotCell = 40, dots = new Map();
      for (const i of visible) { const k = Math.floor(sx[i] / dotCell) * 8191 + Math.floor(sy[i] / dotCell); let l = dots.get(k); if (!l) dots.set(k, l = []); l.push(i); }
      const dotFree = (x0, y0, x1, y1, self) => {
        for (let gx = Math.floor((x0 - 3) / dotCell); gx <= Math.floor((x1 + 3) / dotCell); gx++) for (let gy = Math.floor((y0 - 3) / dotCell); gy <= Math.floor((y1 + 3) / dotCell); gy++) { const l = dots.get(gx * 8191 + gy); if (!l) continue; for (const j of l) if (j !== self && sx[j] > x0 - 3 && sx[j] < x1 + 3 && sy[j] > y0 - 3 && sy[j] < y1 + 3) return false; }
        return true;
      };
      const mark = (x0, y0, x1, y1, i) => {
        const r = { x0, y0, x1, y1, i }; S.labelRects.push(r);
        for (let gx = Math.floor(x0 / cell); gx <= Math.floor(x1 / cell); gx++) for (let gy = Math.floor(y0 / cell); gy <= Math.floor(y1 / cell); gy++) { const k = gx * 4099 + gy; let l = placed.get(k); if (!l) placed.set(k, l = []); l.push(r); }
      };
      // reserve controls so labels never sit under the map tools
      for (const sel of ['.map-tools', '.brand', '.search-pill']) { const el = document.querySelector(sel); if (el) { const b = el.getBoundingClientRect(), c = canvas.getBoundingClientRect(); mark(b.left - c.left - 4, b.top - c.top - 4, b.right - c.left + 4, b.bottom - c.top + 4, -1); } }
      const s = Math.log2(z), cut = clamp(0.44 - 0.2 * s, 0, 1.1);
      const budget = W < 600 ? 70 : 130, forced = dim ? S.nbr : null;
      const fs = clamp(11.5 + 1.6 * s, 11, 14.5);
      const fontBase = (w, size) => w + ' ' + size + 'px system-ui, -apple-system, "Segoe UI", "Noto Sans Thai", sans-serif';
      ctx.textBaseline = 'middle'; ctx.lineJoin = 'round'; ctx.textAlign = 'left';
      let count = 0, scanned = 0;
      const tryLabel = (i, big) => {
        const n = model.nodes[i]; if (sx[i] < -m || sx[i] > W + m || sy[i] < -m || sy[i] > H + m) return false;
        const tier = n.imp >= 0.75 ? 0 : n.imp >= 0.45 ? 1 : n.imp >= 0.3 ? 2 : 3, r = Math.max(1.05, baseR[tier] * zf);
        const size = big ? clamp(12.5 + 3 * Math.min(1, 1 / Math.max(z, 0.3)), 13, 16.5) : fs, weight = big ? 650 : n.imp > 0.6 ? 600 : 500;
        const font = fontBase(weight, size);
        for (const max of big ? [28] : [26, 14]) {
          const text = labelText(i, max), w = textWidth(font, text), h = size + 3;
          const anchors = big ? [[-w / 2, -r - h - 3], [-w / 2, r + 4], [r + 6, -h / 2], [-w - r - 6, -h / 2], [-w / 2, -r - 2 * h - 4], [-w / 2, r + h + 6]] : [[r + 5, -h / 2], [-w - r - 5, -h / 2], [-w / 2, r + 3], [-w / 2, -r - h - 2]];
          for (const [ax, ay] of anchors) {
            const x0 = sx[i] + ax, y0 = sy[i] + ay;
            if (x0 < 4 || x0 + w > W - 4 || y0 < 4 || y0 + h > H - 4) continue;
            if (!free(x0, y0, x0 + w, y0 + h) || (n.imp < 0.7 && i !== S.sel && !dotFree(x0, y0, x0 + w, y0 + h, i))) continue;
            mark(x0, y0, x0 + w, y0 + h, i);
            ctx.font = font; if ('letterSpacing' in ctx) ctx.letterSpacing = big ? '-0.2px' : '0px'; ctx.lineWidth = 3.4; ctx.strokeStyle = P.halo; ctx.strokeText(text, x0, y0 + h / 2);
            ctx.fillStyle = big ? (S.colors[n.branch] || P.ink) : P.ink; ctx.globalAlpha = dim && !S.nbr.has(i) ? 0.5 : 1;
            if (big) { ctx.fillStyle = P.ink; }
            ctx.fillText(text, x0, y0 + h / 2); ctx.globalAlpha = 1; return true;
          }
        }
        return false;
      };
      // Region labels: the branch names sit over the centre of their territory and fade as detail takes over.
      const ra = clamp(1.75 - 0.55 * z, 0, 0.92);
      if (ra > 0.04) for (const rg of S.regions) {
        const x = (rg.x - cx) * z + hw, y = (rg.y - cy) * z + hh; if (x < -60 || x > W + 60 || y < -20 || y > H + 20) continue;
        const size = clamp(12 + 1.5 * Math.log2(rg.count), 13, 19), font = fontBase(700, size), text = labelText(rg.root, 28), tw = textWidth(font, text), h = size + 4;
        const x0 = clamp(x - tw / 2, 6, W - tw - 6), y0 = clamp(y - h / 2, 56, H - h - 6);
        if (!free(x0, y0, x0 + tw, y0 + h)) continue;
        mark(x0, y0, x0 + tw, y0 + h, -2);
        ctx.font = font; if ('letterSpacing' in ctx) ctx.letterSpacing = '-0.2px'; ctx.lineWidth = 4; ctx.strokeStyle = P.halo; ctx.globalAlpha = ra; ctx.strokeText(text, x0, y0 + h / 2);
        ctx.fillStyle = P.ink; ctx.fillText(text, x0, y0 + h / 2); ctx.globalAlpha = 1;
      }      if (dim) { tryLabel(S.sel, false); for (const i of S.nbr) if (i !== S.sel) tryLabel(i, false); }
      for (let k = 0; k < N && count < budget && scanned < 2600; k++) {
        const i = S.order[k], n = model.nodes[i];
        if (n.imp < cut && !(forced && forced.has(i))) break;
        if (sx[i] < -m || sx[i] > W + m || sy[i] < -m || sy[i] > H + m) continue;
        scanned++;
        if (dim && S.nbr.has(i)) continue;
        const big = false;
        if (n.level === 0 && ra > 0.04) continue;
        if (tryLabel(i, big)) count++;
      }
      const tp3 = performance.now(), pr = S.prof || (S.prof = { edges: 0, nodes: 0, labels: 0 });
      pr.edges = pr.edges * 0.9 + (tp1 - tp0) * 0.1; pr.nodes = pr.nodes * 0.9 + (tp2 - tp1) * 0.1; pr.labels = pr.labels * 0.9 + (tp3 - tp2) * 0.1;
      S.stats = { labels: S.labelRects.filter(r => r.i >= 0).length, visibleNodes: visible.length };
    }

    // ---------- pointer interaction ----------
    function pos(e) { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
    const samples = (list, x, y, t) => { list.push({ x, y, t }); if (list.length > 8) list.shift(); };
    function velocityOf(list, t) {
      const last = list[list.length - 1], first = list.find(p => last.t - p.t <= 90);
      if (!last || !first) return { x: 0, y: 0 }; const d = last.t - first.t;
      return d >= 6 && t - last.t < 80 ? { x: (last.x - first.x) * 1000 / d, y: (last.y - first.y) * 1000 / d } : { x: 0, y: 0 };
    }
    function tug(n, dx, dy) {
      let count = 0;
      for (const a of S.adj[n]) {
        if (count++ > 24) break;
        const w = a.kind === 'tree' ? 0.34 : 0.14 + 0.2 * (S.model.edges[a.k].w || 0.2);
        S.ox[a.to] = clamp(S.ox[a.to] + dx * w * 0.5, -60, 60); S.oy[a.to] = clamp(S.oy[a.to] + dy * w * 0.5, -60, 60); S.moving.add(a.to);
      }
    }
    canvas.addEventListener('pointerdown', e => {
      if (e.button !== 0 || S.pointers.size >= 2) return;
      const p = pos(e); canvas.setPointerCapture(e.pointerId); S.pointers.set(e.pointerId, p);
      S.anim = null; S.inertia = null; S.vel.x = S.vel.y = S.vel.z = 0; // grab: interrupt any motion
      if (S.pointers.size === 2) {
        const [a, b] = [...S.pointers.values()]; S.gesture = { d: Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
        if (S.drag && S.drag.n >= 0) S.moving.add(S.drag.n); S.drag = null; return;
      }
      const near = candidatesNear(p.x, p.y, e.pointerType === 'touch' ? 24 : 14);
      S.drag = { id: e.pointerId, n: near.length ? near[0].i : -1, many: near.length, start: p, last: p, moved: false, t: e.timeStamp, samples: [] };
      samples(S.drag.samples, p.x, p.y, e.timeStamp);
      if (S.drag.n >= 0) { const n = S.drag.n; S.ovx[n] = S.ovy[n] = 0; S.moving.add(n); }
      invalidate();
    });
    canvas.addEventListener('pointermove', e => {
      const p = pos(e);
      if (!S.pointers.has(e.pointerId)) { // hover (mouse)
        if (e.pointerType === 'mouse') { const near = candidatesNear(p.x, p.y, 12); const h = near.length ? near[0].i : -1; if (h !== S.hover) { S.hover = h; canvas.style.cursor = h >= 0 ? 'pointer' : ''; emit('hover', h, p); } }
        return;
      }
      S.pointers.set(e.pointerId, p);
      if (S.pointers.size === 2 && S.gesture) {
        const [a, b] = [...S.pointers.values()], d = Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)), x = (a.x + b.x) / 2, y = (a.y + b.y) / 2;
        S.cam.x -= (x - S.gesture.x) / S.cam.z; S.cam.y -= (y - S.gesture.y) / S.cam.z; zoomAt(d / S.gesture.d, x, y); S.gesture = { d, x, y }; return;
      }
      const d = S.drag; if (!d || d.id !== e.pointerId) return;
      const dx = p.x - d.last.x, dy = p.y - d.last.y;
      if (!d.moved && Math.hypot(p.x - d.start.x, p.y - d.start.y) > 6) d.moved = true;
      samples(d.samples, p.x, p.y, e.timeStamp);
      if (d.moved) {
        if (d.n >= 0) { S.ox[d.n] += dx / S.cam.z; S.oy[d.n] += dy / S.cam.z; tug(d.n, dx / S.cam.z, dy / S.cam.z); }
        else {
          // rubber band beyond the world bounds
          const b = S.bounds; let nx = S.cam.x - dx / S.cam.z, ny = S.cam.y - dy / S.cam.z;
          const over = (v, lo, hi) => v < lo ? lo - (lo - v) * 0.35 : v > hi ? hi + (v - hi) * 0.35 : v;
          S.cam.x = over(nx, b.minX, b.maxX); S.cam.y = over(ny, b.minY, b.maxY);
          emit('camera');
        }
        invalidate();
      }
      d.last = p;
    });
    function endPointer(e, cancel) {
      S.pointers.delete(e.pointerId);
      if (S.gesture) { if (S.pointers.size < 2) { S.gesture = null; const rem = [...S.pointers]; if (rem.length) S.drag = { id: rem[0][0], n: -1, start: rem[0][1], last: rem[0][1], moved: true, samples: [] }; else settleLimits(); } invalidate(); return; }
      const d = S.drag; if (!d || d.id !== e.pointerId) return; S.drag = null;
      if (d.n >= 0) {
        if (d.moved && !cancel && !reduced()) { const v = velocityOf(d.samples, e.timeStamp); S.ovx[d.n] = clamp(v.x / S.cam.z, -900, 900); S.ovy[d.n] = clamp(v.y / S.cam.z, -900, 900); }
        S.moving.add(d.n);
      } else if (d.moved && !cancel && !reduced()) {
        const v = velocityOf(d.samples, e.timeStamp);
        if (Math.hypot(v.x, v.y) > 80) S.inertia = { x: clamp(v.x, -4000, 4000), y: clamp(v.y, -4000, 4000) }; else settleLimits();
      } else if (d.moved) settleLimits();
      if (!cancel && !d.moved) {
        const now = performance.now();
        if (S.lastTap && now - S.lastTap.t < 320 && Math.hypot(S.lastTap.x - d.start.x, S.lastTap.y - d.start.y) < 24) { // double tap: zoom in at point
          S.lastTap = null; const w = toWorld(d.start.x, d.start.y); flyTo({ x: w.x, y: w.y, z: Math.min(zMax(), S.cam.z * 2.2) });
        } else {
          S.lastTap = { t: now, x: d.start.x, y: d.start.y };
          if (d.n >= 0) {
            // Dense area: several nodes under the finger and the view is far out, so zoom in instead of guessing.
            if (d.many > 1 && S.cam.z < 0.9 && e.pointerType === 'touch') { const w = toWorld(d.start.x, d.start.y); flyTo({ x: w.x, y: w.y, z: Math.min(zMax(), S.cam.z * 2.4) }); }
            else select(d.n, { fly: false });
          } else if (S.sel >= 0) select(-1);
        }
      }
      invalidate();
    }
    canvas.addEventListener('pointerup', e => endPointer(e, false));
    canvas.addEventListener('pointercancel', e => endPointer(e, true));
    canvas.addEventListener('lostpointercapture', e => { if (S.pointers.has(e.pointerId)) endPointer(e, true); });
    canvas.addEventListener('wheel', e => { e.preventDefault(); const p = pos(e); zoomAt(Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0016)), p.x, p.y); clearTimeout(S.wheelT); S.wheelT = setTimeout(settleLimits, 140); }, { passive: false });
    canvas.addEventListener('dblclick', e => e.preventDefault());

    // ---------- metrics for tests ----------
    function metrics() {
      draw();
      const vis = S.visible, N = vis.length, cell = 24, g = new Map();
      for (const i of vis) { const k = Math.floor(S.sx[i] / cell) + ',' + Math.floor(S.sy[i] / cell); (g.get(k) || g.set(k, []).get(k)).push(i); }
      let close12 = 0, indistinct = 0, overlapDots = 0;
      const rad = i => { const imp = S.model.nodes[i].imp; return Math.max(1.05, [6.4, 4.5, 3.1, 2.3][imp >= 0.75 ? 0 : imp >= 0.45 ? 1 : imp >= 0.3 ? 2 : 3] * S.zf); };
      for (const i of vis) {
        const cx = Math.floor(S.sx[i] / cell), cy = Math.floor(S.sy[i] / cell); let near = Infinity;
        for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (const j of g.get((cx + dx) + ',' + (cy + dy)) || []) { if (j === i) continue; const d = Math.hypot(S.sx[i] - S.sx[j], S.sy[i] - S.sy[j]); if (d < near) near = d; if (j > i && d < 12) close12++; if (j > i && d < rad(i) + rad(j)) overlapDots++; }
        if (near < 16) indistinct++;
      }
      const L = S.labelRects.filter(r => r.i >= 0); let overlaps = 0;
      for (let a = 0; a < L.length; a++) for (let b = a + 1; b < L.length; b++) if (L[a].x0 < L[b].x1 && L[a].x1 > L[b].x0 && L[a].y0 < L[b].y1 && L[a].y1 > L[b].y0) overlaps++;
      // labels that cover another node's dot
      let covers = 0; for (const r of L) for (const i of vis) { if (i === r.i) continue; if (S.sx[i] > r.x0 && S.sx[i] < r.x1 && S.sy[i] > r.y0 && S.sy[i] < r.y1) { covers++; break; } }
      const avg = a => a.length ? a.reduce((s, v) => s + v, 0) / a.length : 0, pct = (a, p) => { const s = a.slice().sort((x, y) => x - y); return s.length ? s[Math.min(s.length - 1, Math.floor(s.length * p))] : 0; };
      return { nodes: S.N, visibleNodes: N, labels: L.length, labelOverlaps: overlaps, labelsCoveringDots: covers, closePairs12px: close12, overlappingDots: overlapDots, indistinctTapTargets: indistinct,
        zoom: +S.cam.z.toFixed(3), W: S.W, H: S.H, drawMsAvg: +avg(S.drawMs).toFixed(2), drawMsP95: +pct(S.drawMs, 0.95).toFixed(2), frameMsAvg: +avg(S.frameMs).toFixed(2), frameMsP95: +pct(S.frameMs, 0.95).toFixed(2), profileMs: S.prof ? { edges: +S.prof.edges.toFixed(2), nodes: +S.prof.nodes.toFixed(2), labels: +S.prof.labels.toFixed(2) } : null };
    }
    // Scripted camera sweep: pan across the world and zoom in and out, measuring real frames.
    function benchmark(seconds = 4) {
      return new Promise(resolve => {
        S.frameMs.length = 0; S.drawMs.length = 0; const start = performance.now(), home = { x: S.cam.x, y: S.cam.y, z: S.cam.z };
        const bounds = S.bounds, w = bounds.maxX - bounds.minX, h = bounds.maxY - bounds.minY;
        let prev = 0;
        (function tick(now) {
          if (prev) S.frameMs.push(now - prev); prev = now;
          const t = (now - start) / (seconds * 1000);
          if (t >= 1) { S.cam.x = home.x; S.cam.y = home.y; S.cam.z = home.z; invalidate(); setTimeout(() => resolve(metrics()), 50); return; }
          S.cam.z = home.z * Math.pow(6, 0.5 - 0.5 * Math.cos(t * TAU * 2)); S.cam.x = home.x + Math.sin(t * TAU * 1.5) * w * 0.2; S.cam.y = home.y + Math.cos(t * TAU) * h * 0.2;
          S.anim = null; invalidate(); requestAnimationFrame(tick);
        })(start);
      });
    }

    const api = {
      on, setModel, resize, fit, fitNodes, flyTo, zoomAt: (f, x, y) => { zoomAt(f, x, y, false); settleLimits(); }, select, setInset, metrics, benchmark, invalidate,
      setTheme: d => { S.dark = d; invalidate(); }, setColors: c => { S.colors = c; invalidate(); }, setLang: l => { S.lang = l; invalidate(); }, setShowLinks: v => { S.showLinks = v; invalidate(); },
      get camera() { return S.cam; }, get selected() { return S.sel; }, get state() { return S; }, position: i => ({ x: toScreenX(px(i)), y: toScreenY(py(i)) }),
      worldPosition: i => ({ x: S.hx[i], y: S.hy[i] }), screenToWorld: toWorld,
    };
    return api;
  }
  root.AtlasWorld = { create };
})(window);
