/* Atlas world layout (regions renderer). Deterministic, dependency free, runs in a browser, a Worker or Node.
 *
 * The editorial skeleton uses the original hierarchy packer and spring rubric.
 * Unseeded nodes fill gaps near strong links or grow along the branch perimeter, in graph order (Core
 * sorts permanent IDs). New links can influence a new node, never its predecessors.
 * See 00_Master/ADR-regions-performance.md for the stability contract.
 * nodes: [{id, parent, branch, seed?:{x,y}}]   seed = editorial position from Core layout.json
 * edges: [{a, b, w, soft?}]                     w = assessed strength 0..1, or null
 *
 */
(function (root) {
  'use strict';
  const BASE = 34, GAP_TOPIC = 44, GAP_SUBJECT = 64, GAP_BRANCH = 104, SEED = 0.74, SPREAD = { x: 0.6, y: 1.35 }, CELL = 48;
  const CLEAR = [{ hw: 92, hh: 40 }, { hw: 64, hh: 30 }, { hw: 46, hh: 30 }];
  const ASPECT = 0.62; // preferred world width / height: phone first, still usable on desktop
  const RELATION = { rest0: 20, rest1: 130, k0: 0.001, k1: 0.06, rounds: 200, cap: 50, budget: 28 }; // strength rubric, PR 34. cap: pull per link; budget: summed pull per concept per round at strength 1, scaled by the square of the concept's strongest assessed relationship, so well-linked concepts cannot crowd out separation
  function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; }
  const unit = s => (hash(s) % 100003) / 100003;
  const wrap = a => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };

  function structure(nodes) {
    const n = nodes.length, kids = Array.from({ length: n }, () => []), depth = new Int16Array(n), sub = new Int32Array(n).fill(1);
    nodes.forEach((d, i) => { if (d.parent >= 0) kids[d.parent].push(i); });
    const order = []; const stack = []; nodes.forEach((d, i) => { if (d.parent < 0) stack.push(i); });
    while (stack.length) { const v = stack.pop(); order.push(v); for (const c of kids[v]) { depth[c] = depth[v] + 1; stack.push(c); } }
    for (let k = order.length - 1; k >= 0; k--) { const v = order[k], p = nodes[v].parent; if (p >= 0) sub[p] += sub[v]; }
    // anc1 / anc2: the subject (depth 1) and topic (depth 2) a node belongs to, -1 when above it
    const top = new Int32Array(n), anc1 = new Int32Array(n).fill(-1), anc2 = new Int32Array(n).fill(-1);
    for (const v of order) {
      const p = nodes[v].parent;
      if (p < 0) { top[v] = v; continue; }
      top[v] = top[p]; anc1[v] = depth[v] === 1 ? v : anc1[p]; anc2[v] = depth[v] === 2 ? v : depth[v] > 2 ? anc2[p] : -1;
    }
    const hub = new Array(n).fill(null);
    for (let i = 0; i < n; i++) {
      if (depth[i] === 0) hub[i] = CLEAR[0];
      else if (depth[i] === 1 && sub[i] >= 4) hub[i] = CLEAR[1];
      else if (sub[i] >= 6) hub[i] = CLEAR[2];
    }
    return { n, kids, depth, sub, top, anc1, anc2, hub, order };
  }
  // Clear space two concepts need, from their lowest common ancestor.
  function required(T, i, j) {
    if (T.top[i] !== T.top[j]) return GAP_BRANCH;
    if (T.anc1[i] !== T.anc1[j]) {
      // a loose concept directly under the branch, or the branch anchor itself, is not a subject boundary
      const li = T.anc1[i] < 0 || T.sub[T.anc1[i]] < 2, lj = T.anc1[j] < 0 || T.sub[T.anc1[j]] < 2;
      return li && lj ? BASE + 4 : li || lj ? GAP_TOPIC + 8 : GAP_SUBJECT;
    }
    if (T.anc2[i] !== T.anc2[j] && T.anc2[i] >= 0 && T.anc2[j] >= 0 && (T.sub[T.anc2[i]] > 2 || T.sub[T.anc2[j]] > 2)) return GAP_TOPIC;
    return BASE;
  }
  const inClear = (h, dx, dy) => { const u = dx / h.hw, v = dy / h.hh; return u * u + v * v < 1; };

  class Field { // points already placed in one local frame
    constructor() { this.cells = new Map(); this.ids = []; this.x = []; this.y = []; }
    key(a, b) { return (a + 30000) * 60000 + (b + 30000); }
    add(id, x, y) { const k = this.key(Math.floor(x / CELL), Math.floor(y / CELL)); let c = this.cells.get(k); if (!c) this.cells.set(k, c = []); c.push(this.ids.length); this.ids.push(id); this.x.push(x); this.y.push(y); }
    blocked(T, id, x, y) {
      const h = T.hub[id], reach = 2, cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
      const far = this.reach || reach;
      for (let a = cx - far; a <= cx + far; a++) for (let b = cy - far; b <= cy + far; b++) {
        const c = this.cells.get(this.key(a, b)); if (!c) continue;
        for (const k of c) {
          const dx = this.x[k] - x, dy = this.y[k] - y, o = this.ids[k], r = required(T, id, o);
          if (dx * dx + dy * dy < r * r) return true;
          const ho = T.hub[o]; if (ho && inClear(ho, dx, dy)) return true; if (h && inClear(h, dx, dy)) return true;
        }
      }
      return false;
    }
  }

  function pack(nodes, T, aff) {
    const seedVec = (v, p) => nodes[v].seed && nodes[p].seed ? { x: (nodes[v].seed.x - nodes[p].seed.x) * SEED, y: (nodes[v].seed.y - nodes[p].seed.y) * SEED } : null;
    // Post-order: children's blobs exist before their parent needs them. out = outward direction, resolved top down first.
    const out = new Float64Array(T.n).fill(NaN);
    for (const v of T.order) {
      const ks = T.kids[v]; if (!ks.length) continue;
      const rootish = T.depth[v] === 0;
      const free = [];
      const taken = [];
      for (const c of ks) { const s = seedVec(c, v); if (s) { out[c] = Math.atan2(s.y, s.x); taken.push(out[c]); } else free.push(c); }
      free.sort((a, b) => T.sub[b] - T.sub[a] || (nodes[a].id < nodes[b].id ? -1 : 1));
      const composite = free.filter(c => T.sub[c] > 1);
      const base = rootish ? -Math.PI / 2 : out[v], fan = rootish ? Math.PI * 2 : Math.PI * 1.15;
      for (const c of composite) { // widest open direction inside the outward fan
        let best = base, bd = -1;
        for (let k = 0; k < 24; k++) { const a = base + (k / 23 - 0.5) * fan; let d = Math.PI; for (const t of taken) d = Math.min(d, Math.abs(wrap(a - t))); d -= 0.12 * Math.abs(wrap(a - base)); if (d > bd + 1e-9) { bd = d; best = a; } }
        out[c] = best; taken.push(best);
      }
      for (const c of free) if (T.sub[c] === 1) out[c] = NaN;
    }
    const blobs = new Array(T.n);
    for (let q = T.order.length - 1; q >= 0; q--) {
      const v = T.order[q], F = new Field(); F.add(v, 0, 0);
      const at = new Map(); at.set(v, { x: 0, y: 0 });
      const ks = T.kids[v].slice();
      const seeded = new Map(); for (const c of ks) { const s = seedVec(c, v); if (s) seeded.set(c, s); }
      // seeded subjects first (nearest first), then composite topics, then single concepts in similarity order
      const sd = c => { const s = seeded.get(c); return s ? Math.hypot(s.x, s.y) : Infinity; };
      const comp = ks.filter(c => T.sub[c] > 1 || seeded.has(c)).sort((a, b) => sd(a) - sd(b) || T.sub[b] - T.sub[a] || (nodes[a].id < nodes[b].id ? -1 : 1));
      const single = chain(ks.filter(c => T.sub[c] === 1 && !seeded.has(c)), nodes, aff);
      const outv = T.depth[v] === 0 ? NaN : out[v];
      for (const c of comp) {
        const B = blobs[c], s = seeded.get(c), dir = out[c], pref = s ? Math.hypot(s.x, s.y) : 0;
        F.reach = Math.max(2, Math.ceil((T.depth[v] === 0 ? 92 : 64) / CELL));
        let best = null;
        const step = B.ids.length > 40 ? 16 : 10;
        for (let d = Math.max(BASE, Math.min(pref || Infinity, 70)); d < 6000; d += step) {
          if (best && d - Math.max(pref, 0) > best.cost) break;
          const da = Math.min(0.2, 14 / d), m = Math.ceil((s ? 0.62 : 0.95) / da);
          for (let k = 0; k <= 2 * m; k++) {
            const o = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * da, a = dir + o, ox = Math.cos(a) * d, oy = Math.sin(a) * d;
            const cost = Math.max(0, d - pref) + Math.max(0, pref - d) * 0.8 + Math.abs(o) * (s ? 120 : 60);
            if (best && cost >= best.cost) continue;
            let hit = false; for (let p = 0; p < B.ids.length && !hit; p++) hit = F.blocked(T, B.ids[p], ox + B.x[p], oy + B.y[p]);
            if (!hit) best = { cost, ox, oy };
          }
        }
        for (let p = 0; p < B.ids.length; p++) F.add(B.ids[p], B.x[p] + best.ox, B.y[p] + best.oy);
        at.set(c, { x: best.ox, y: best.oy });
      }
      F.reach = 2;
      let ring = BASE;
      for (const c of single) {
        const like = (aff.get(c) || []).filter(e => at.has(e.to));
        let best = null;
        for (let d = Math.max(BASE, ring - 60); d < 6000; d += 7) {
          if (best && d > best.cost + 40) break;
          const da = Math.min(0.35, 11 / d), off = unit(nodes[c].id + d) * da;
          for (let a = -Math.PI + off; a < Math.PI; a += da) {
            const x = Math.cos(a) * d, y = Math.sin(a) * d;
            let cost = d + (Number.isNaN(outv) ? 0 : Math.abs(wrap(a - outv)) * (14 + d * 0.34));
            cost += unit(nodes[c].id + '|' + Math.round(x) + ',' + Math.round(y)) * 9;
            for (const e of like) { const p = at.get(e.to); cost += Math.hypot(p.x - x, p.y - y) * e.w * 0.55; }
            if (best && cost >= best.cost) continue;
            if (!F.blocked(T, c, x, y)) best = { cost, x, y, d };
          }
        }
        F.add(c, best.x, best.y); at.set(c, best); if (single.length > 60) ring = Math.max(ring, best.d * 0.5);
      }
      blobs[v] = { ids: F.ids, x: F.x, y: F.y };
      for (const c of T.kids[v]) blobs[c] = null;
    }
    return blobs;
  }
  // Greedy similarity chain: each next sibling is the one most alike those already placed.
  function chain(list, nodes, aff) {
    const left = new Set(list), score = new Map(list.map(i => [i, 0])), out = [];
    const deg = i => (aff.get(i) || []).reduce((s, e) => s + (left.has(e.to) ? e.w : 0), 0);
    const first = list.slice().sort((a, b) => deg(b) - deg(a) || (nodes[a].id < nodes[b].id ? -1 : 1));
    for (const start of first) {
      if (!left.has(start)) continue;
      let cur = start;
      while (cur !== null) {
        left.delete(cur); out.push(cur);
        for (const e of aff.get(cur) || []) if (left.has(e.to)) score.set(e.to, score.get(e.to) + e.w);
        let b = null, bs = 0; for (const e of aff.get(cur) || []) if (left.has(e.to) && (score.get(e.to) > bs || (score.get(e.to) === bs && b !== null && nodes[e.to].id < nodes[b].id))) { b = e.to; bs = score.get(e.to); }
        cur = b;
      }
    }
    return out;
  }

  // Branches keep the editorial arrangement: every branch starts at its Core seed, spread until
  // nothing touches, then closes up toward the middle without changing sides with any other branch.
  function compose(nodes, T, blobs) {
    const X = new Float64Array(T.n), Y = new Float64Array(T.n);
    const R = T.order.filter(v => nodes[v].parent < 0).sort((a, b) => T.sub[b] - T.sub[a] || (nodes[a].id < nodes[b].id ? -1 : 1)).map((v, k) => {
      const B = blobs[v], F = new Field(); F.reach = Math.ceil(GAP_BRANCH / CELL);
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (let p = 0; p < B.ids.length; p++) { x0 = Math.min(x0, B.x[p]); x1 = Math.max(x1, B.x[p]); y0 = Math.min(y0, B.y[p]); y1 = Math.max(y1, B.y[p]); }
      const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
      for (let p = 0; p < B.ids.length; p++) { B.x[p] -= mx; B.y[p] -= my; F.add(B.ids[p], B.x[p], B.y[p]); }
      const sd = nodes[v].seed || { x: 600 + Math.cos(k * 2.4) * 420, y: 400 + Math.sin(k * 2.4) * 320 };
      return { B, F, w: x1 - x0, h: y1 - y0, sx: sd.x * SPREAD.x, sy: sd.y * SPREAD.y, n: B.ids.length, x: 0, y: 0 };
    });
    const touch = (a, b) => { // the smaller branch's points against the larger one's grid
      if (Math.abs(a.x - b.x) > (a.w + b.w) / 2 + GAP_BRANCH + 20 || Math.abs(a.y - b.y) > (a.h + b.h) / 2 + GAP_BRANCH + 20) return false;
      const [p, q] = a.B.ids.length <= b.B.ids.length ? [a, b] : [b, a], dx = p.x - q.x, dy = p.y - q.y;
      for (let k = 0; k < p.B.ids.length; k++) if (q.F.blocked(T, p.B.ids[k], p.B.x[k] + dx, p.B.y[k] + dy)) return true;
      return false;
    };
    const sided = (a, b, wide = 0.95) => { // same side of each other as in the editorial seeds
      const ex = b.sx - a.sx, ey = b.sy - a.sy, dx = b.x - a.x, dy = b.y - a.y, l = Math.hypot(ex, ey);
      return Math.abs(wrap(Math.atan2(ey, ex) - Math.atan2(dy, dx))) < wide;
    };
    let live = R; const bounds = () => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const r of live) { a = Math.min(a, r.x - r.w / 2); c = Math.max(c, r.x + r.w / 2); b = Math.min(b, r.y - r.h / 2); d = Math.max(d, r.y + r.h / 2); } return [c - a, d - b]; };
    const score = () => { const [w, h] = bounds(); let s = Math.max(w / ASPECT, h) * 2.4 + Math.sqrt(w * h) * 0.6; for (const r of live) s += Math.hypot(r.x - R[0].x, r.y - R[0].y) * 0.06; return s; };
    const cx = R.reduce((s, r) => s + r.sx, 0) / R.length, cy = R.reduce((s, r) => s + r.sy, 0) / R.length;
    let best = null;
    // Two kinds of start: the seeds spread apart, and the branches laid down one by one in the tightest
    // spot that respects their sides. The more compact result wins.
    for (const skew of T.n > 1500 ? [null] : [null, 0, 0.6, 1.2]) {
      if (skew === null) {
        live = [R[0]]; R[0].x = R[0].y = 0;
        for (const r of R.slice(1)) {
          const prev = live; live = prev.concat([r]); let a = 1e9, b = 1e9, c = -1e9, d = -1e9, top = null;
          for (const o of prev) { a = Math.min(a, o.x - o.w / 2); c = Math.max(c, o.x + o.w / 2); b = Math.min(b, o.y - o.h / 2); d = Math.max(d, o.y + o.h / 2); }
          const mx = r.w / 2 + GAP_BRANCH + 30, my = r.h / 2 + GAP_BRANCH + 30;
          for (let wide = 0.9; !top; wide += 0.3) for (let u = 0; u <= 48; u++) for (let v = 0; v <= 48; v++) {
            r.x = a - mx + (c - a + 2 * mx) * u / 48; r.y = b - my + (d - b + 2 * my) * v / 48;
            const s = score(); if (top && s >= top.s) continue;
            if (prev.every(o => sided(r, o, wide) && !touch(r, o))) top = { s, x: r.x, y: r.y };
          }
          r.x = top.x; r.y = top.y;
        }
        live = R;
      } else for (let ok = false, scale = 0.5; !ok; scale *= 1.12) { for (const r of R) { r.x = (r.sx - cx) * scale; r.y = (r.sy - cy + (r.sx - cx) * skew) * scale; } ok = R.every((a, i) => R.every((b, j) => j <= i || !touch(a, b))); }
      for (let step = Math.max(...R.map(r => Math.max(r.w, r.h))) / 6 + 40; step > 7; step *= 0.62) for (let round = 0, moved = true; moved && round < 24; round++) {
        moved = false;
        for (const r of R.slice(1).concat(R[0])) {
          let base = score(), keep = null; const ox = r.x, oy = r.y;
          for (let k = 0; k < 8; k++) {
            r.x = ox + Math.cos(k * Math.PI / 4) * step; r.y = oy + Math.sin(k * Math.PI / 4) * step;
            const s = score(); if (s < base - 1e-6 && R.every(o => o === r || (sided(r, o, 0.95) && !touch(r, o)))) { base = s; keep = [r.x, r.y]; }
          }
          if (keep) { [r.x, r.y] = keep; moved = true; } else { r.x = ox; r.y = oy; }
        }
      }
      const s = score(); if (!best || s < best.s - 1e-6) best = { s, at: R.map(r => [r.x, r.y]) };
    }
    R.forEach((r, i) => { [r.x, r.y] = best.at[i]; });
    for (const r of R) for (let p = 0; p < r.B.ids.length; p++) { X[r.B.ids[p]] = r.B.x[p] + r.x; Y[r.B.ids[p]] = r.B.y[p] + r.y; }
    return { X, Y };
  }
  // Short relaxation: assessed relationships and similarity nudge, separation always wins.
  function relax(nodes, T, X, Y, edges, aff, { rounds = 46, home = 0.05, relation = RELATION, cap = 4, budget = 0 } = {}) {
    const n = T.n, hx = Float64Array.from(X), hy = Float64Array.from(Y), dx = new Float64Array(n), dy = new Float64Array(n), px = new Float64Array(n), py = new Float64Array(n);
    const R = GAP_BRANCH, C = R, key = (a, b) => (a + 30000) * 60000 + (b + 30000);
    const rel = edges.filter(e => !e.soft && typeof e.w === 'number' && e.w > 0);
    // The pull budget follows each concept's strongest relationship, the way stiffness does (k ~ w^2). With one fixed
    // budget every long link saturated at the same pull, so strong and weak stopped differing as the world grew
    // (dose ratio 0.78 at 434 concepts, 0.91 at 5,000; now 0.75 and 0.78). Budget 28 keeps 5,000-node spacing (32+ crowds it).
    const wmax = new Float64Array(n); for (const e of rel) { wmax[e.a] = Math.max(wmax[e.a], e.w); wmax[e.b] = Math.max(wmax[e.b], e.w); }
    const total = rounds + 60;
    for (let it = 0; it < total; it++) {
      dx.fill(0); dy.fill(0);
      if (it < rounds) {
        px.fill(0); py.fill(0);
        for (const e of rel) {
          const ex = X[e.b] - X[e.a], ey = Y[e.b] - Y[e.a], l = Math.hypot(ex, ey) || 1, far = l - (relation.rest0 + relation.rest1 * (1 - e.w));
          const m = Math.max(-cap, Math.min(cap, far * (relation.k0 + relation.k1 * e.w * e.w))) / l;
          const ma = m / (1 + Math.log2(T.sub[e.a])), mb = m / (1 + Math.log2(T.sub[e.b])); // a subject's anchor stays with its subject
          px[e.a] += ex * ma; py[e.a] += ey * ma; px[e.b] -= ex * mb; py[e.b] -= ey * mb;
        }
        if (budget) for (let i = 0; i < n; i++) { const b = budget * wmax[i] * wmax[i], m = Math.hypot(px[i], py[i]); if (m > b) { px[i] *= b / m; py[i] *= b / m; } }
        for (let i = 0; i < n; i++) { dx[i] += px[i]; dy[i] += py[i]; }
        for (const [a, list] of aff) for (const s of list) if (s.to > a && nodes[a].parent === nodes[s.to].parent) {
          const ex = X[s.to] - X[a], ey = Y[s.to] - Y[a], l = Math.hypot(ex, ey) || 1, m = Math.max(0, Math.min(2.5, (l - BASE * 1.4) * 0.03 * s.w)) / l;
          dx[a] += ex * m; dy[a] += ey * m; dx[s.to] -= ex * m; dy[s.to] -= ey * m;
        }
        for (let i = 0; i < n; i++) { dx[i] += (hx[i] - X[i]) * home; dy[i] += (hy[i] - Y[i]) * home; }
      }
      const grid = new Map();
      for (let i = 0; i < n; i++) { const k = key(Math.floor(X[i] / C), Math.floor(Y[i] / C)); let c = grid.get(k); if (!c) grid.set(k, c = []); c.push(i); }
      let worst = 0;
      const pair = (i, j) => {
        let ex = X[j] - X[i], ey = Y[j] - Y[i]; const d2 = ex * ex + ey * ey;
        if (d2 > R * R) return;
        let l = Math.sqrt(d2);
        if (l < 1e-6) { const a = unit(nodes[j].id) * 6.283; ex = Math.cos(a); ey = Math.sin(a); l = 1e-3; }
        let need = required(T, i, j) - l;
        for (const h of [T.hub[i], T.hub[j]]) if (h) { const u = Math.hypot(ex / h.hw, ey / h.hh); if (u < 1) need = Math.max(need, l * (1 / Math.max(u, 0.05) - 1)); }
        if (need <= 0) return;
        need = Math.min(need, 30); worst = Math.max(worst, need);
        // heavier subtrees yield less, so growth pushes loose concepts outward before whole subjects
        const wi = 1 / (1 + Math.log2(T.sub[i])), wj = 1 / (1 + Math.log2(T.sub[j])), m = need * 0.42 / Math.max(l, 1e-3) / (wi + wj);
        dx[i] -= ex * m * wi; dy[i] -= ey * m * wi; dx[j] += ex * m * wj; dy[j] += ey * m * wj;
      };
      for (const [k, list] of grid) {
        for (let a = 0; a < list.length; a++) for (let b = a + 1; b < list.length; b++) pair(list[a], list[b]);
        for (const o of [60000, 1, 60001, 59999]) { const other = grid.get(k + o); if (other) for (const i of list) for (const j of other) pair(i, j); }
      }
      for (let i = 0; i < n; i++) { const m = Math.hypot(dx[i], dy[i]), s = m > 16 ? 16 / m : 1; X[i] += dx[i] * s; Y[i] += dy[i] * s; }
      if (it >= rounds && worst < 0.4) break;
    }
  }

  function initial(nodes, edges, opts = {}) {
    const T = structure(nodes), aff = new Map();
    const link = (a, b, w) => { if (!aff.has(a)) aff.set(a, []); aff.get(a).push({ to: b, w }); };
    for (const e of edges) if (e.soft) { link(e.a, e.b, e.w); link(e.b, e.a, e.w); }
    const relation = Object.assign({}, RELATION, opts.relation || {});
    const blobs = pack(nodes, T, aff);
    const { X, Y } = compose(nodes, T, blobs);
    relax(nodes, T, X, Y, edges, aff, { relation, rounds: opts.rounds || RELATION.rounds,
      cap: opts.cap || RELATION.cap, budget: opts.budget || RELATION.budget });
    let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
    for (let i = 0; i < T.n; i++) { a = Math.min(a, X[i]); c = Math.max(c, X[i]); b = Math.min(b, Y[i]); d = Math.max(d, Y[i]); }
    for (let i = 0; i < T.n; i++) { X[i] -= (a + c) / 2; Y[i] -= (b + d) / 2; }
    return { x: Float32Array.from(X), y: Float32Array.from(Y) };
  }
  // Replay placements in permanent ID order. Resolve a parent before its first child.
  // Only the editorial skeleton is packed as a whole, so later IDs cannot recenter old ones.
  function layout(nodes, edges, opts = {}) {
    const T = structure(nodes), n = nodes.length;
    if (!n) return { x: new Float32Array(), y: new Float32Array() };
    if (T.order.length !== n) throw Error('Navigation cycle');
    const x = new Float32Array(n), y = new Float32Array(n), done = new Uint8Array(n);
    const adj = Array.from({ length: n }, () => []);
    for (const { a, b, w, soft } of edges) if (w > 0) {
      adj[a].push({ to: b, w, soft }); adj[b].push({ to: a, w, soft });
    }
    const grid = new Map(), step = 60, key = (a, b) => a * 100000 + b;
    const population = new Uint32Array(n), frontier = new Map(), radius = new Float32Array(n).fill(20);
    // A 3 x 3 neighbourhood covers every possible collision (largest clearance 48).
    function blocked(i, xx, yy) {
      const cx = Math.floor(xx / step), cy = Math.floor(yy / step);
      for (let l = cx - 1; l <= cx + 1; l++) for (let m = cy - 1; m <= cy + 1; m++) {
        const cell = grid.get(key(l, m));
        if (!cell) continue;
        for (const j of cell) {
          const d = T.top[j] !== T.top[i] ? 48 : radius[i] + radius[j];
          if ((x[j] - xx) ** 2 + (y[j] - yy) ** 2 < d * d) return true;
        }
      }
      return false;
    }
    const add = (i, u, v) => {
      const branch = T.top[i];
      population[branch]++;
      if (!frontier.has(branch)) frontier.set(branch, []);
      const phase = unit(nodes[i].id) * 2 * Math.PI;
      for (let k = 0; k < 8; k++) {
        const a = phase + k * Math.PI / 4;
        frontier.get(branch).push({ x: u + Math.cos(a) * (radius[i] + 19), y: v + Math.sin(a) * (radius[i] + 19) });
      }
      x[i] = u; y[i] = v; done[i] = 1;
      const k = key(Math.floor(u / step), Math.floor(v / step));
      if (!grid.has(k)) grid.set(k, []);
      grid.get(k).push(i);
    };
    const order = nodes.map((_, i) => i);
    if (opts.prior) for (const i of order) {
      const p = opts.prior[nodes[i].id]; if (p) add(i, ...p);
    }
    const skeleton = new Set();
    for (const i of order) if (nodes[i].seed || nodes[i].parent < 0) {
      for (let p = i; p >= 0 && !skeleton.has(p); p = nodes[p].parent) skeleton.add(p);
    }
    const anchors = [...skeleton], map = new Map(anchors.map((i, k) => [i, k]));
    const seed = initial(anchors.map(i => ({ ...nodes[i], parent: map.get(nodes[i].parent) ?? -1 })),
      edges.filter(e => map.has(e.a) && map.has(e.b)).map(e => ({ ...e, a: map.get(e.a), b: map.get(e.b) })), opts);
    // Leave room between editorial anchors without scaling by the final population.
    for (const [k, i] of anchors.entries()) if (!done[i]) {
      const u = seed.x[k] * 4.2, v = seed.y[k] * 4.2;
      let xx = u, yy = v;
      for (let j = 1; blocked(i, xx, yy); j++) {
        const a = j * 2.4, distance = step * Math.sqrt(j);
        xx = u + Math.cos(a) * distance; yy = v + Math.sin(a) * distance;
      }
      add(i, xx, yy);
    }

    function place(i) {
      if (done[i]) return;
      const p = nodes[i].parent;
      place(p);
      // The weighted centroid minimizes squared displacement from the parent
      // and assessed neighbours. A weak link should rarely pull across a subject.
      let u = x[p], v = y[p], sum = 1, strength = 0;
      for (const { to, w, soft } of adj[i]) if (done[to]) {
        if (!soft) strength = Math.max(strength, w);
        const weight = soft ? 0.15 * w : 10 * w ** 6;
        u += weight * x[to]; v += weight * y[to]; sum += weight;
      }
      u /= sum; v /= sum;
      radius[i] = Math.max(12, 19 - 11.9 * strength ** 2);
      // Keep the first 512 placements per branch on the established perimeter
      // rule (the largest existing branch has 295). Count only earlier placements
      // so crossing the threshold never changes the prefix on replay.
      // A strong link can point into a gap behind the active perimeter.
      // Try the optimum and a single ring before searching the whole frontier.
      if (strength >= 0.65 && population[T.top[i]] >= 512) {
        if (!blocked(i, u, v)) { add(i, u, v); return; }
        const phase = unit(nodes[i].id) * 2 * Math.PI;
        for (let k = 0; k < 8; k++) {
          const a = phase + k * Math.PI / 4;
          const xx = u + Math.cos(a) * BASE, yy = v + Math.sin(a) * BASE;
          if (!blocked(i, xx, yy)) { add(i, xx, yy); return; }
        }
      }
      const list = frontier.get(T.top[i]);
      let best = null, distance = Infinity;
      for (let k = list.length - 1; k >= 0; k--) {
        const spot = list[k], cost = (u - spot.x) ** 2 + (v - spot.y) ** 2;
        if (cost >= distance) continue;
        if (blocked(i, spot.x, spot.y)) {
          list[k] = list[list.length - 1]; list.pop();
          continue;
        }
        best = spot; distance = cost;
      }
      // A completely enclosed branch needs another island. No fixed world boundary.
      for (let ring = 2; !best; ring++) {
        const phase = unit(nodes[i].id) * 2 * Math.PI;
        for (let k = 23; k >= 0; k--) {
          const a = phase + k * Math.PI / 12;
          const xx = x[p] + Math.cos(a) * step * ring, yy = y[p] + Math.sin(a) * step * ring;
          const cost = (u - xx) ** 2 + (v - yy) ** 2;
          if (cost < distance && !blocked(i, xx, yy)) { best = { x: xx, y: yy }; distance = cost; }
        }
      }
      add(i, best.x, best.y);
    }
    for (const i of order) place(i);
    return { x, y };
  }
  const api = { layout, structure, required, hash, unit, BASE, GAP_TOPIC, GAP_SUBJECT, GAP_BRANCH, RELATION };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AtlasLayout = api;
})(typeof self !== 'undefined' ? self : globalThis);
