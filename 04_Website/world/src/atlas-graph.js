/* Builds the renderer's graph model from Atlas Core, the staged extraction layer,
 * a record-level fixture, or a deterministic synthetic fixture. Pure functions,
 * usable in a browser or Node.
 *
 * Node status: core (production), proposed (staged, pending editorial),
 * record (extracted record used only in the 664 fixture), synthetic (performance only).
 */
(function (root) {
  'use strict';
  const L = (typeof module !== 'undefined' && module.exports) ? require('./atlas-layout.js') : root.AtlasLayout;
  const BRANCH_COLORS = ['#b8743a', '#2f7f86', '#6f8f3f', '#5b6fb0', '#9a5c8c', '#8a7f5c'];

  function mulberry(seed) {
    let a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }

  function fromCore(data, staged) {
    const clusters = new Map(data.clusters.map(c => [c.id, c]));
    const roots = data.clusters.filter(c => !c.parent_cluster);
    const rootOf = id => { let c = clusters.get(id), n = 0; while (c && c.parent_cluster && n++ < 20) c = clusters.get(c.parent_cluster); return c; };
    const rootIndex = new Map(roots.map((c, i) => [c.id, i]));
    const clusterOfConcept = new Map();
    for (const m of data.spatial_memberships) if (!clusterOfConcept.has(m.concept_id) || m.placement === 'primary') clusterOfConcept.set(m.concept_id, m.cluster_id);
    const anchorOfCluster = new Map(data.clusters.map(c => [c.id, c.anchor]));
    const anchorLevel = new Map();
    for (const c of data.clusters) anchorLevel.set(c.anchor, c.parent_cluster ? 1 : 0);

    const nodes = [], index = new Map();
    const add = (o) => { o.i = nodes.length; index.set(o.id, o.i); nodes.push(o); return o; };
    const sorted = data.concepts.slice().sort((a, b) => a.id < b.id ? -1 : 1);
    for (const c of sorted) {
      const cl = clusterOfConcept.get(c.id), r = cl ? rootOf(cl) : null;
      add({ id: c.id, label: c.label, type: c.type, status: 'core', cluster: cl || null,
            branch: r ? rootIndex.get(r.id) : 0, level: anchorLevel.has(c.id) ? anchorLevel.get(c.id) : 2, parent: -1, concept: c });
    }
    // Tree parents: navigation first, then cluster anchors, then branch anchor.
    const navParent = new Map();
    for (const e of data.navigation.slice().sort((a, b) => (a.parent + a.child) < (b.parent + b.child) ? -1 : 1)) if (!navParent.has(e.child)) navParent.set(e.child, e.parent);
    const rootAnchors = new Set(roots.map(c => c.anchor));
    for (const nd of nodes) {
      if (rootAnchors.has(nd.id)) continue;
      let p = navParent.get(nd.id);
      if (!p || !index.has(p)) {
        const own = clusters.get(nd.cluster);
        p = own && own.anchor !== nd.id ? own.anchor : own && own.parent_cluster ? anchorOfCluster.get(own.parent_cluster) : null;
        if (!p || p === nd.id) { const r = nd.cluster ? rootOf(nd.cluster) : null; p = r ? r.anchor : null; }
      }
      nd.parent = p && p !== nd.id && index.has(p) ? index.get(p) : -1;
    }
    // Break accidental cycles deterministically.
    for (const nd of nodes) { let p = nd.parent, hops = 0; while (p >= 0 && hops++ < 60) { if (p === nd.i) { nd.parent = -1; break; } p = nodes[p].parent; } }
    const edges = [];
    const addEdge = (a, b, w, kind, type) => { if (a !== undefined && b !== undefined && a !== b) edges.push({ a, b, w: w == null ? null : w, kind, type }); };
    for (const r of data.relationships) {
      if (r.visibility !== 'provisional' && !(r.visibility === 'verified' && r.scientific_status === 'verified')) continue;
      addEdge(index.get(r.from), index.get(r.to), typeof r.strength === 'number' ? r.strength : null, r.visibility, r.type);
    }

    if (staged) {
      const stagedRels = staged.relationships;
      const hier = new Set(['is_type_of', 'part_of']);
      const wanted = new Map();
      for (const c of staged.concepts.slice().sort((a, b) => a.id < b.id ? -1 : 1)) {
        const cl = clusterOfConcept.get(c.parent) || null, r = cl ? rootOf(cl) : null;
        const pn = nodes[index.get(c.parent)];
        add({ id: c.id, label: c.label, type: c.type, status: 'proposed', cluster: cl, branch: r ? rootIndex.get(r.id) : (pn ? pn.branch : 0),
              level: 3, parent: index.has(c.parent) ? index.get(c.parent) : -1, concept: c, category: c.category });
      }
      // Staged parents may themselves be staged nodes added later in id order: resolve them once all exist.
      for (const nd of nodes) if (nd.status === 'proposed' && nd.parent < 0 && index.has(nd.concept.parent)) { const p = index.get(nd.concept.parent), pn = nodes[p]; if (p !== nd.i) { nd.parent = p; if (nd.cluster == null) { nd.cluster = pn.cluster; nd.branch = pn.branch; } } }
      for (const nd of nodes) { let p = nd.parent, hops = 0; while (p >= 0 && hops++ < 60) { if (p === nd.i) { nd.parent = -1; break; } p = nodes[p].parent; } }
      // Prefer a proposed concept's own taxonomic parent when the staged relationships name one.
      for (const r of stagedRels) {
        if (!hier.has(r.type) || !index.has(r.from) || !index.has(r.to)) continue;
        const child = nodes[index.get(r.from)], target = index.get(r.to);
        if (child.status !== 'proposed' || wanted.has(child.i)) continue;
        if (child.concept && child.concept.status === 'enrichment_provisional' && index.has(child.concept.parent)) continue;  // reviewed navigation (class membership, placement) wins
        let p = target, ok = target !== child.i, hops = 0;
        while (p >= 0 && ok && hops++ < 60) { if (p === child.i) ok = false; p = nodes[p].parent; }
        if (ok) { wanted.set(child.i, target); child.parent = target; child.level = Math.min(4, nodes[target].level + 1); }
      }
      for (const r of stagedRels) {
        const a = index.get(r.from), b = index.get(r.to);
        if (a === undefined || b === undefined) continue;
        if (hier.has(r.type) && wanted.get(a) === b) continue;
        addEdge(a, b, typeof r.strength === 'number' ? r.strength : null, 'provisional', r.type);
      }
    }
    // Layout-only affinity: concepts whose records appear on the same textbook page sit nearer each other.
    // These pairs are never drawn and are not relationship claims.
    const soft = [];
    if (staged) {
      const pages = new Map();
      for (const k of staged.knowledge) { const i = index.get(k.concept); if (i === undefined) continue; if (!pages.has(k.page_id)) pages.set(k.page_id, new Set()); pages.get(k.page_id).add(i); }
      const pair = new Map();
      for (const set of pages.values()) { if (set.size < 2 || set.size > 9) continue; const a = [...set].sort((x, y) => x - y); for (let x = 0; x < a.length; x++) for (let y = x + 1; y < a.length; y++) { const key = a[x] * 100000 + a[y]; pair.set(key, (pair.get(key) || 0) + 1); } }
      const per = new Map();
      for (const [key, c] of [...pair.entries()].sort((p, q) => q[1] - p[1] || p[0] - q[0])) {
        const a = Math.floor(key / 100000), b = key % 100000;
        if ((per.get(a) || 0) >= 5 || (per.get(b) || 0) >= 5) continue;
        per.set(a, (per.get(a) || 0) + 1); per.set(b, (per.get(b) || 0) + 1);
        soft.push({ a, b, w: Math.min(0.5, 0.15 + 0.08 * c), soft: true });
      }
    }    return finish({ nodes, edges, soft, index, roots: roots.map((c, i) => ({ id: c.id, label: c.label, anchor: c.anchor, color: BRANCH_COLORS[i % BRANCH_COLORS.length] })), synthetic: false });
  }

  function finish(g) {
    const n = g.nodes.length, sub = new Int32Array(n).fill(1);
    const order = g.nodes.map((_, i) => i).sort((a, b) => depth(g, b) - depth(g, a));
    for (const i of order) { const p = g.nodes[i].parent; if (p >= 0) sub[p] += sub[i]; }
    const degree = new Int32Array(n);
    for (const e of g.edges) { degree[e.a]++; degree[e.b]++; }
    for (const nd of g.nodes) {
      const base = nd.level <= 0 ? 1 : nd.level === 1 ? 0.78 : nd.level === 2 ? 0.52 : nd.level === 3 ? 0.34 : 0.22;
      nd.imp = Math.min(1, base + 0.045 * Math.log2(sub[nd.i]) + 0.012 * degree[nd.i]);
      nd.sub = sub[nd.i];
      if (!nd.status) nd.status = 'core';
    }
    g.degree = degree; if (!g.soft) g.soft = [];
    return g;
  }
  function depth(g, i) { let d = 0, p = g.nodes[i].parent; while (p >= 0 && d < 80) { d++; p = g.nodes[p].parent; } return d; }

  // Record fixture: every approved extracted record as a node under its Core parent.
  function withRecords(base, fixture) {
    const g = { nodes: base.nodes.filter(n => n.status === 'core').map(n => Object.assign({}, n)), edges: [], index: new Map(), roots: base.roots, synthetic: false };
    g.nodes.forEach((n, i) => { n.i = i; g.index.set(n.id, i); });
    const coreCount = g.nodes.length;
    base.edges.forEach(e => { if (e.a < coreCount && e.b < coreCount) g.edges.push(Object.assign({}, e)); });
    for (const r of fixture.nodes) {
      const p = g.index.get(r.parent) !== undefined ? g.index.get(r.parent) : 0, pn = g.nodes[p];
      const o = { id: r.id, label: r.label, type: r.kind, status: 'record', cluster: pn.cluster, branch: pn.branch, level: Math.min(4, pn.level + 1), parent: p, i: g.nodes.length };
      g.index.set(o.id, o.i); g.nodes.push(o);
    }
    return finish(g);
  }

  // Deterministic synthetic growth for performance testing only.
  function grow(base, target, seed) {
    const rnd = mulberry(seed || 7);
    const g = { nodes: base.nodes.map(n => Object.assign({}, n)), edges: base.edges.map(e => Object.assign({}, e)), index: new Map(), roots: base.roots, synthetic: true };
    g.nodes.forEach(n => g.index.set(n.id, n.i));
    const pool = g.nodes.map(n => n.i);
    while (g.nodes.length < target) {
      const parent = g.nodes[pool[(rnd() * pool.length) | 0]];
      const i = g.nodes.length, level = Math.min(5, parent.level + 1);
      const o = { id: 'SYN-' + String(i).padStart(5, '0'), label: { en: 'Synthetic ' + i, th: '' }, type: 'synthetic', status: 'synthetic', cluster: parent.cluster, branch: parent.branch, level, parent: parent.i, i };
      g.nodes.push(o); g.index.set(o.id, i);
      for (let k = 0; k < (parent.level >= 3 ? 2 : 3); k++) pool.push(parent.i); // preferential attachment, mild
      pool.push(i);
      if (rnd() < 0.9) {
        const near = rnd() < 0.82;
        const other = near ? pool[(rnd() * pool.length) | 0] : (rnd() * g.nodes.length) | 0;
        if (other !== i && other !== parent.i) g.edges.push({ a: i, b: other, w: 0.2 + 0.7 * rnd(), kind: 'provisional', type: 'associated_with' });
      }
    }
    return finish(g);
  }

  const api = { fromCore, withRecords, grow, finish, BRANCH_COLORS, mulberry };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AtlasGraph = api;
})(typeof window !== 'undefined' ? window : globalThis);
