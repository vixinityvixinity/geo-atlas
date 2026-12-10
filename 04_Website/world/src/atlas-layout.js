/* Atlas world layout. Deterministic, dependency free, runs in a browser or Node.
 *
 * Input graph (indexes into nodes):
 *   nodes: [{id, parent, branch, level, r?, seed?:{x,y}, pin?:0..1}]
 *   edges: [{a, b, w}]   semantic relationships, w in [0,1] or null (weak)
 *
 * The world grows outward because repulsion is local and has a fixed spacing:
 * more nodes means a larger world, not a denser one. Tree springs keep every
 * node connected to its branch. Relationship springs pull related concepts
 * together across branches. A soft sector prior keeps each branch recognisable.
 * Nodes with a seed keep their earlier position (pin), so adding knowledge
 * does not rearrange what was already placed.
 */
(function (root) {
  'use strict';
  function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; }
  function unit(s) { return (hash(s) % 100003) / 100003; }

  // Order the branches around the ring so that branches with many cross links are neighbours.
  function ringOrder(count, cross) {
    const ids = [...Array(count).keys()];
    if (count < 3) return ids;
    if (count > 8) return ids;
    let best = null, bestCost = Infinity;
    const perm = (arr, k) => {
      if (k === arr.length) {
        let cost = 0;
        for (let i = 0; i < arr.length; i++) for (let j = i + 1; j < arr.length; j++) {
          const w = cross[arr[i] * count + arr[j]] || 0;
          if (!w) continue;
          const d = Math.min(j - i, arr.length - (j - i));
          cost += w * d * d;
        }
        if (cost < bestCost - 1e-9) { bestCost = cost; best = arr.slice(); }
        return;
      }
      for (let i = k; i < arr.length; i++) {
        [arr[k], arr[i]] = [arr[i], arr[k]];
        if (k > 0 || arr[0] === 0) perm(arr, k + 1);
        [arr[k], arr[i]] = [arr[i], arr[k]];
      }
    };
    perm(ids, 0);
    return best || ids;
  }

  function layout(nodes, edges, opts) {
    opts = opts || {};
    const n = nodes.length;
    const X = new Float32Array(n), Y = new Float32Array(n), VX = new Float32Array(n), VY = new Float32Array(n);
    const R = new Float32Array(n), PIN = new Float32Array(n), SX = new Float32Array(n), SY = new Float32Array(n);
    const spacing = opts.spacing || 30;
    // Relationship springs (units: world units). restBase + restSpan*(1-w) is the length below which a link stops pulling; stiffness is k0 + k1*w^power.
    const REL = Object.assign({ restBase: 20, restSpan: 130, k0: 0.001, k1: 0.06, power: 2 }, opts.relation);
    const branches = Math.max(1, 1 + nodes.reduce((m, x) => Math.max(m, x.branch), 0));
    const childCount = new Int32Array(n), subtree = new Int32Array(n).fill(1);
    const children = Array.from({ length: n }, () => []);
    nodes.forEach((nd, i) => { if (nd.parent >= 0 && nd.parent !== i) { children[nd.parent].push(i); childCount[nd.parent]++; } });

    // Subtree sizes (iterative, cycle safe).
    const order = [], state = new Uint8Array(n);
    for (let s = 0; s < n; s++) {
      if (state[s]) continue;
      const stack = [s]; state[s] = 1;
      while (stack.length) {
        const v = stack.pop(); order.push(v);
        for (const c of children[v]) if (!state[c]) { state[c] = 1; stack.push(c); }
      }
    }
    for (let k = order.length - 1; k >= 0; k--) { const v = order[k], p = nodes[v].parent; if (p >= 0 && p !== v) subtree[p] += subtree[v]; }

    // Branch ring order by cross-branch relationship weight.
    const cross = new Float64Array(branches * branches);
    for (const e of edges) {
      const a = nodes[e.a].branch, b = nodes[e.b].branch;
      if (a !== b) { const w = 0.3 + (e.w || 0); cross[a * branches + b] += w; cross[b * branches + a] += w; }
    }
    const ring = ringOrder(branches, cross), slot = new Int32Array(branches);
    ring.forEach((b, i) => { slot[b] = i; });
    const scale = spacing * Math.sqrt(n) * 0.5 + 120;
    // Angular share per branch grows with sqrt(size), so a large branch gets room without crowding the rest.
    const bsz = new Float64Array(branches);
    for (const nd of nodes) bsz[nd.branch]++;
    const wsum = ring.reduce((s, b) => s + Math.sqrt(bsz[b]) + 3, 0);
    const axis = new Array(branches);
    let cursor = -Math.PI / 2;
    for (const b of ring) {
      const w = (Math.sqrt(bsz[b]) + 3) / wsum * 2 * Math.PI, ang = cursor + w / 2; cursor += w;
      axis[b] = { x: Math.cos(ang), y: Math.sin(ang), a: ang, w };
    }
    const treeRest = i => 26 + 5.5 * Math.sqrt(Math.max(1, childCount[i])) + 1.6 * Math.log2(subtree[i]);
    // Initial placement: breadth first from each root, outward along its branch axis.
    const placed = new Uint8Array(n);
    const place = (i, x, y) => { X[i] = x; Y[i] = y; placed[i] = 1; };
    for (let i = 0; i < n; i++) {
      const nd = nodes[i];
      R[i] = nd.r || (nd.level <= 0 ? 9 : nd.level === 1 ? 6.5 : 4.5);
      PIN[i] = nd.pin || 0;
      if (nd.seed) { place(i, nd.seed.x, nd.seed.y); SX[i] = nd.seed.x; SY[i] = nd.seed.y; }
    }
    // Greedy outward insertion. Nodes are placed breadth first, round robin across
    // branches, each on the nearest free spot (fixed spacing) around its parent,
    // preferring the outward direction. Free space is searched ring by ring, so the
    // world's area grows with the number of nodes instead of crowding the centre.
    const md = spacing * 0.86, cellS = md, ig = 1 / cellS, occ = new Map();
    const ckey = (cx, cy) => cx * 73856093 ^ cy * 19349663;
    const addOcc = i => { const k = ckey(Math.floor(X[i] * ig), Math.floor(Y[i] * ig)); (occ.get(k) || occ.set(k, []).get(k)).push(i); };
    const isFree = (x, y) => {
      const cx = Math.floor(x * ig), cy = Math.floor(y * ig);
      for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
        const l = occ.get(ckey(cx + dx, cy + dy)); if (!l) continue;
        for (const j of l) { const ex = X[j] - x, ey = Y[j] - y; if (ex * ex + ey * ey < md * md) return false; }
      }
      return true;
    };
    for (let i = 0; i < n; i++) if (placed[i]) addOcc(i);
    const depthOf = new Int32Array(n);
    const bfs = [];
    for (let i = 0; i < n; i++) if (nodes[i].parent < 0) bfs.push(i);
    bfs.sort((p, q) => hash(nodes[p].id) - hash(nodes[q].id));
    // Branch roots: slot angle at a radius that scales with the number of nodes.
    const ringR = md * 2.2 + md * 0.26 * Math.sqrt(n);
    for (const r of bfs) {
      if (placed[r]) continue;
      const ax = axis[nodes[r].branch];
      let x = ax.x * ringR, y = ax.y * ringR, t = 0;
      while (!isFree(x, y) && t++ < 400) { x += ax.x * md * 0.5 + (unit(nodes[r].id + t) - 0.5) * md; y += ax.y * md * 0.5 + (unit(nodes[r].id + 'y' + t) - 0.5) * md; }
      place(r, x, y); addOcc(r); SX[r] = x; SY[r] = y; PIN[r] = Math.max(PIN[r], 0.22);
    }
    // Siblings that are related (relationship or textbook co-occurrence) are ordered next to each other
    // and fanned across the wedge, so related ideas start close together.
    const affOf = new Map();
    for (const e of edges) { for (const [p, q] of [[e.a, e.b], [e.b, e.a]]) { let m = affOf.get(p); if (!m) affOf.set(p, m = new Map()); m.set(q, Math.max(m.get(q) || 0, 0.2 + (e.w || 0))); } }
    const chainOrder = kids => {
      if (kids.length < 3 || !affOf.size) return kids;
      const set = new Set(kids), left = new Set(kids), out = [];
      const deg = k => { const m = affOf.get(k); let s = 0; if (m) for (const [j, w] of m) if (set.has(j)) s += w; return s; };
      let cur = kids.slice().sort((a, b) => deg(b) - deg(a) || hash(nodes[a].id) - hash(nodes[b].id))[0];
      while (cur !== undefined) {
        out.push(cur); left.delete(cur);
        const m = affOf.get(cur); let best = -1, bw = 0;
        if (m) for (const [j, w] of m) if (left.has(j) && (w > bw || (w === bw && hash(nodes[j].id) < hash(nodes[best].id)))) { best = j; bw = w; }
        if (best < 0) { let rest = null; for (const k of kids) if (left.has(k)) { rest = k; break; } cur = rest === null ? undefined : rest; } else cur = best;
      }
      return out;
    };    const startT = new Float32Array(n).fill(md);
    const lastBase = new Float32Array(n);
    // Round robin over branches so no branch is favoured when space is contested.
    const lanes = Array.from({ length: branches }, () => []);
    for (const r of bfs) lanes[nodes[r].branch].push(r);
    const nextLevel = lanes.map(l => l.slice());
    const done = new Uint8Array(n); for (const r of bfs) done[r] = 1;
    let active = true;
    while (active) {
      active = false;
      for (let b = 0; b < branches; b++) {
        const level = nextLevel[b], upcoming = [];
        level.sort((p, q) => hash(nodes[p].id) - hash(nodes[q].id));
        for (const v of level) {
          const kids = chainOrder(children[v].slice().sort((p, q) => (subtree[q] - subtree[p]) || (hash(nodes[p].id) - hash(nodes[q].id))));
          const fan = Math.min(2.6, Math.max(0.3, kids.length * 0.1));
          let outward = Math.atan2(Y[v], X[v]);
          if (Math.hypot(X[v], Y[v]) < 1) outward = axis[nodes[v].branch].a;
          for (let kk = 0; kk < kids.length; kk++) {
            const c = kids[kk];
            if (done[c]) continue; done[c] = 1; upcoming.push(c);
            if (placed[c]) continue;
            const base = outward + (kids.length > 1 ? (kk / (kids.length - 1) - 0.5) * fan : 0) + (unit(nodes[c].id + 'a') - 0.5) * 0.12;
            let t = Math.max(md, startT[v] - md * 0.6), found = false, guard = 0;
            while (!found && guard++ < 220) {
              const steps = Math.max(10, Math.ceil(2 * Math.PI * t / (md * 0.55)));
              const dth = 2 * Math.PI / steps;
              for (let k = 0; k < steps; k++) {
                const delta = ((k + 1) >> 1) * dth * (k & 1 ? 1 : -1);
                if (Math.abs(delta) > Math.PI) break;
                const x = X[v] + Math.cos(base + delta) * t, y = Y[v] + Math.sin(base + delta) * t;
                if (isFree(x, y)) { place(c, x, y); addOcc(c); startT[v] = t; found = true; break; }
              }
              t += md * 0.45;
            }
            if (!found) { place(c, X[v] + md * guard, Y[v]); addOcc(c); }
          }
        }
        nextLevel[b] = upcoming; if (upcoming.length) active = true;
      }
    }
    for (let i = 0; i < n; i++) if (!placed[i]) { const ax = axis[nodes[i].branch]; place(i, ax.x * ringR + unit(nodes[i].id) * 20, ax.y * ringR + unit(nodes[i].id + 'y') * 20); addOcc(i); }
    // Organic offset: breaks the ring-lattice look; the separation pass restores minimum spacing.
    for (let i = 0; i < n; i++) if (!nodes[i].seed && PIN[i] === 0) { X[i] += (unit(nodes[i].id + 'jx') - 0.5) * md * 0.42; Y[i] += (unit(nodes[i].id + 'jy') - 0.5) * md * 0.42; }
    // Simulation.
    const iterations = opts.iterations || (n > 3000 ? 40 : n > 900 ? 60 : 110);
    const cell = spacing * 1.7, inv = 1 / cell;
    const edgeA = new Int32Array(edges.length), edgeB = new Int32Array(edges.length), edgeW = new Float32Array(edges.length);
    edges.forEach((e, i) => { edgeA[i] = e.a; edgeB[i] = e.b; edgeW[i] = e.w == null ? 0.15 : e.w; });
    const head = new Int32Array(1), nextArr = new Int32Array(n);
    for (let it = 0; it < iterations; it++) {
      const alpha = Math.max(0.03, Math.pow(1 - it / iterations, 1.6));
      // spatial hash
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (let i = 0; i < n; i++) { if (X[i] < minX) minX = X[i]; if (X[i] > maxX) maxX = X[i]; if (Y[i] < minY) minY = Y[i]; if (Y[i] > maxY) maxY = Y[i]; }
      const gw = Math.max(1, Math.ceil((maxX - minX) * inv) + 1), gh = Math.max(1, Math.ceil((maxY - minY) * inv) + 1);
      const cells = new Int32Array(gw * gh).fill(-1);
      for (let i = 0; i < n; i++) {
        const c = ((Y[i] - minY) * inv | 0) * gw + ((X[i] - minX) * inv | 0);
        nextArr[i] = cells[c]; cells[c] = i;
      }
      // repulsion with fixed spacing -> outward growth
      for (let i = 0; i < n; i++) {
        const cx = (X[i] - minX) * inv | 0, cy = (Y[i] - minY) * inv | 0;
        for (let gy = Math.max(0, cy - 1); gy <= Math.min(gh - 1, cy + 1); gy++) {
          for (let gx = Math.max(0, cx - 1); gx <= Math.min(gw - 1, cx + 1); gx++) {
            for (let j = cells[gy * gw + gx]; j >= 0; j = nextArr[j]) {
              if (j <= i) continue;
              let dx = X[j] - X[i], dy = Y[j] - Y[i], d2 = dx * dx + dy * dy;
              const want = (R[i] + R[j]) + spacing * 0.62;
              if (d2 >= want * want * 2.2) continue;
              if (d2 < 0.01) { dx = unit(nodes[i].id + j) - 0.5; dy = unit(nodes[j].id + i) - 0.5; d2 = dx * dx + dy * dy + 0.01; }
              const d = Math.sqrt(d2), reach = want * 1.48;
              const f = d < reach ? (reach - d) / reach : 0;
              const push = f * f * 2.6 * (0.45 + alpha) + (d < want ? (want - d) * 0.55 : 0);
              const fx = dx / d * push, fy = dy / d * push;
              VX[i] -= fx; VY[i] -= fy; VX[j] += fx; VY[j] += fy;
            }
          }
        }
      }
      // tree springs
      for (let i = 0; i < n; i++) {
        const p = nodes[i].parent; if (p < 0 || p === i) continue;
        const dx = X[p] - X[i], dy = Y[p] - Y[i], d = Math.hypot(dx, dy) || 1;
        const rest = spacing * 1.7 + treeRest(p) * 0.5; if (d < rest) continue; const s = (d - rest) * 0.035;
        VX[i] += dx / d * s; VY[i] += dy / d * s; VX[p] -= dx / d * s * 0.30; VY[p] -= dy / d * s * 0.30;
      }
      // relationship springs: weight controls attraction, null is weak
      for (let e = 0; e < edgeA.length; e++) {
        const a = edgeA[e], b = edgeB[e], w = edgeW[e];
        const dx = X[b] - X[a], dy = Y[b] - Y[a], d = Math.hypot(dx, dy) || 1;
        const rest = REL.restBase + REL.restSpan * (1 - w), s = (d - rest) * (REL.k0 + REL.k1 * Math.pow(w, REL.power));
        if (d < rest) continue; // attraction only: spacing is handled by repulsion
        VX[a] += dx / d * s; VY[a] += dy / d * s; VX[b] -= dx / d * s; VY[b] -= dy / d * s;
      }
      // sector prior keeps branches recognisable, gravity keeps one world
      for (let i = 0; i < n; i++) {
        const ax = axis[nodes[i].branch];
        const along = X[i] * ax.x + Y[i] * ax.y, px = X[i] - ax.x * along, py = Y[i] - ax.y * along;
        const k = nodes[i].level <= 0 ? 0.02 : 0.004;
        VX[i] -= px * k; VY[i] -= py * k;
        if (along < 0) { VX[i] += ax.x * -along * 0.004; VY[i] += ax.y * -along * 0.004; }
      }
      // integrate
      const cap = 1.2 + 3.5 * alpha;
      for (let i = 0; i < n; i++) {
        let vx = VX[i] * 0.62, vy = VY[i] * 0.62;
        const m = Math.hypot(vx, vy); if (m > cap) { vx *= cap / m; vy *= cap / m; }
        VX[i] = vx; VY[i] = vy;
        X[i] += vx; Y[i] += vy;
        if (PIN[i] > 0) { X[i] += (SX[i] - X[i]) * PIN[i]; Y[i] += (SY[i] - Y[i]) * PIN[i]; }
      }
    }
    // Separation pass: positional, guarantees a minimum spacing between all nodes.
    const minSep = md * 0.94;
    for (let pass = 0; pass < (opts.separation || 110); pass++) {
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (let i = 0; i < n; i++) { if (X[i] < minX) minX = X[i]; if (X[i] > maxX) maxX = X[i]; if (Y[i] < minY) minY = Y[i]; if (Y[i] > maxY) maxY = Y[i]; }
      const c2 = minSep, iv = 1 / c2, gw = Math.ceil((maxX - minX) * iv) + 2, gh = Math.ceil((maxY - minY) * iv) + 2;
      const cells = new Int32Array(gw * gh).fill(-1);
      for (let i = 0; i < n; i++) { const c = ((Y[i] - minY) * iv | 0) * gw + ((X[i] - minX) * iv | 0); nextArr[i] = cells[c]; cells[c] = i; }
      let moved = 0;
      for (let i = 0; i < n; i++) {
        const cx = (X[i] - minX) * iv | 0, cy = (Y[i] - minY) * iv | 0;
        for (let gy = Math.max(0, cy - 1); gy <= Math.min(gh - 1, cy + 1); gy++) for (let gx = Math.max(0, cx - 1); gx <= Math.min(gw - 1, cx + 1); gx++) {
          for (let j = cells[gy * gw + gx]; j >= 0; j = nextArr[j]) {
            if (j <= i) continue;
            let dx = X[j] - X[i], dy = Y[j] - Y[i], d = Math.hypot(dx, dy);
            if (d >= minSep) continue;
            if (d < 0.01) { dx = unit(nodes[i].id + 's') - 0.5; dy = unit(nodes[j].id + 's') - 0.5; d = Math.hypot(dx, dy) || 1; }
            const push = (minSep - d) * 0.5 / d, wi = PIN[i] > 0 ? 0.35 : 1, wj = PIN[j] > 0 ? 0.35 : 1, s = wi + wj;
            X[i] -= dx * push * 2 * wi / s; Y[i] -= dy * push * 2 * wi / s; X[j] += dx * push * 2 * wj / s; Y[j] += dy * push * 2 * wj / s; moved++;
          }
        }
      }
      if (!moved) break;
    }    // Centre on the weighted centroid for a stable camera origin.
    let cx = 0, cy = 0; for (let i = 0; i < n; i++) { cx += X[i]; cy += Y[i]; }
    cx /= n || 1; cy /= n || 1;
    if (!opts.keepOrigin) for (let i = 0; i < n; i++) { X[i] -= cx; Y[i] -= cy; }
    return { x: X, y: Y, radius: R, axis, ring: ring, subtree, childCount };
  }

  const api = { layout, hash, unit };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AtlasLayout = api;
})(typeof window !== 'undefined' ? window : globalThis);
