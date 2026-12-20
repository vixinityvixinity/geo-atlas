/* Builds the renderer's graph model from Atlas Core, the staged extraction layer,
 * a record-level fixture, or a deterministic synthetic fixture. Pure functions,
 * usable in a browser or Node. Recovered from the published preview (regions renderer).
 *
 * Node status: core (production), proposed (staged, pending editorial),
 * record (extracted record used only in the 664 fixture), synthetic (performance only).
 */
(function (root) {
  'use strict';
  const L = (typeof module !== 'undefined' && module.exports) ? require('./atlas-layout.js') : root.AtlasLayout;
  // Established branch hues (04_Website/src/atlas-renderer.js palette), deepened for dots and text on paper.
  const BRANCH_COLORS = ['#4f9477', '#b9823f', '#b8646a', '#4c88b8', '#8671c0', '#7f9650'];

  // Importance model carried over from the existing renderer (atlas-semantic.js). Provisional.
  const TYPE_BASE = { discipline: .72, system: .68, concept: .52, process: .49, technique: .43, phenomenon: .42, environment: .40, region: .37, variable: .36 };
  const PREREQ = new Set(['drives', 'modulates', 'contributes_to', 'foundational_to']);
  const assessed = w => typeof w === 'number' && Number.isFinite(w) && w > 0 && w <= 1 ? w : null;
  function importance({ links, childCount }, concept, anchors, topAnchors, primary) {
    const facets = new Map(), strong = []; let pre = 0;
    for (const r of links.get(concept.id) || []) {
      const w = assessed(r.strength); if (w === null) continue;
      const other = r.from === concept.id ? r.to : r.from; strong.push(w);
      const f = primary.get(other); if (f && f !== primary.get(concept.id)) facets.set(f, Math.max(facets.get(f) || 0, w));
      if (r.from === concept.id && PREREQ.has(r.type)) pre += w;
    }
    const kids = childCount.get(concept.id) || 0;
    const top = (l, k) => l.sort((a, b) => b - a).slice(0, k).reduce((s, w) => s + w * w, 0);
    const foundation = Math.min(1, (TYPE_BASE[concept.type] ?? .32) + (anchors.has(concept.id) ? .12 : 0) + (topAnchors.has(concept.id) ? .12 : 0));
    return .64 * foundation + .15 * Math.min(1, top(strong, 4) / 2) + .14 * Math.min(1, (pre + .18 * Math.log2(1 + kids)) / 1.6) + .07 * Math.min(1, top([...facets.values()], 3) / 1.4);
  }

  function mulberry(seed) {
    let a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }

  // Headings (editorial containers) become tree nodes between a parent and its members; Core concepts are untouched.
  function withHeadings(data) {
    const heads = data.headings || [];
    if (!heads.length) return data;
    const byId = new Map(heads.map(h => [h.id, h])), under = new Map();
    for (const h of heads) for (const m of h.members) under.set(m, h.id);
    const home = id => { while (byId.has(id)) id = byId.get(id).parent; return id; };
    const cluster = new Map(data.spatial_memberships.map(m => [m.concept_id, m.cluster_id]));
    return Object.assign({}, data, {
      concepts: data.concepts.concat(heads.map(h => ({ id: h.id, label: h.label, type: 'navigation category', evidence: [], scope_note: h.scope_note }))),
      navigation: data.navigation.filter(e => !(under.has(e.child) && e.parent === home(under.get(e.child))))
        .concat([...under].map(([child, parent]) => ({ parent, child })), heads.map(h => ({ parent: h.parent, child: h.id }))),
      spatial_memberships: data.spatial_memberships.concat(heads.map(h => ({ concept_id: h.id, cluster_id: cluster.get(home(h.id)), placement: 'primary' })))
    });
  }

  // Resolve labels and references from Core. Only numeric navigation and layout
  // metadata are cached. Use the same visibility filter and colour mixing on both paths.
  function fromGeometry(data, { ids, ranks }) {
    const concepts = new Map(data.concepts.map(c => [c.id, c]));
    for (const { id, label, scope_note } of data.headings || []) {
      concepts.set(id, { id, label, type: 'navigation category', evidence: [], scope_note });
    }
    const index = new Map(ids.map((id, i) => [id, i]));
    if (concepts.size !== ids.length || index.size !== ids.length) throw Error('Invalid map index');
    const nodes = ids.map((id, i) => {
      const concept = concepts.get(id);
      if (!concept) throw Error('Map geometry differs from Core');
      const [parent, branch, level, cluster, depth, sub, imp] = ranks[i];
      return { id, i, parent, branch, level, cluster, depth, sub, imp, concept,
        label: concept.label, type: concept.type, status: 'core' };
    });
    const edges = coreEdges(data, index);
    const degree = new Int32Array(nodes.length);
    for (const { a, b } of edges) { degree[a]++; degree[b]++; }
    return tint({ nodes, edges, index, degree, soft: [], roots: rootsOf(data), synthetic: false });
  }

  function rootsOf(data) {
    return data.clusters.filter(c => !c.parent_cluster).map((c, i) => ({
      id: c.id, label: c.label, anchor: c.anchor, color: BRANCH_COLORS[i % BRANCH_COLORS.length]
    }));
  }

  function coreEdges(data, index) {
    const edges = [];
    for (const r of data.relationships) {
      if (r.visibility !== 'provisional' && !(r.visibility === 'verified' && r.scientific_status === 'verified')) continue;
      const a = index.get(r.from), b = index.get(r.to);
      if (a !== undefined && b !== undefined && a !== b) {
        edges.push({ a, b, w: typeof r.strength === 'number' ? r.strength : null, kind: r.visibility, type: r.type });
      }
    }
    return edges;
  }

  function fromCore(data, staged) {
    data = withHeadings(data);
    const clusters = new Map(data.clusters.map(c => [c.id, c]));
    const roots = data.clusters.filter(c => !c.parent_cluster);
    const rootOf = id => { let c = clusters.get(id), n = 0; while (c && c.parent_cluster && n++ < 20) c = clusters.get(c.parent_cluster); return c; };
    const rootIndex = new Map(roots.map((c, i) => [c.id, i]));
    const clusterOfConcept = new Map();
    for (const m of data.spatial_memberships) if (!clusterOfConcept.has(m.concept_id) || m.placement === 'primary') clusterOfConcept.set(m.concept_id, m.cluster_id);
    const anchorOfCluster = new Map(data.clusters.map(c => [c.id, c.anchor]));
    const anchorLevel = new Map();
    for (const c of data.clusters) anchorLevel.set(c.anchor, c.parent_cluster ? 1 : 0);

    const seeds = new Map((data.layout || []).map(s => [s.concept_id, { x: s.x, y: s.y }]));
    const anchorSet = new Set(data.categories.map(c => c.anchor)), topSet = new Set(roots.map(c => c.anchor));
    const primaryCat = new Map(data.memberships.filter(m => m.role === 'primary').map(m => [m.concept_id, m.category_id]));
    const nodes = [], index = new Map();
    const add = (o) => { o.i = nodes.length; index.set(o.id, o.i); nodes.push(o); return o; };
    const links = new Map(), childCount = new Map();
    for (const r of data.relationships) {
      for (const id of r.from === r.to ? [r.from] : [r.from, r.to]) {
        if (!links.has(id)) links.set(id, []);
        links.get(id).push(r);
      }
    }
    for (const { parent } of data.navigation) childCount.set(parent, (childCount.get(parent) || 0) + 1);
    const sorted = data.concepts.slice().sort((a, b) => a.id < b.id ? -1 : 1);
    for (const c of sorted) {
      const cl = clusterOfConcept.get(c.id), r = cl ? rootOf(cl) : null;
      add({ id: c.id, label: c.label, type: c.type, status: c.preview_status || 'core', cluster: cl || null,
            branch: r ? rootIndex.get(r.id) : 0, level: anchorLevel.has(c.id) ? anchorLevel.get(c.id) : 2, parent: -1, concept: c, seed: seeds.get(c.id) || null, score: importance({ links, childCount }, c, anchorSet, topSet, primaryCat) });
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
    const edges = coreEdges(data, index);
    const addEdge = (a, b, w, kind, type) => { if (a !== undefined && b !== undefined && a !== b) edges.push({ a, b, w: w == null ? null : w, kind, type }); };

    if (staged) {
      const stagedRels = staged.relationships;
      const hier = new Set(['is_type_of', 'part_of']);
      const wanted = new Map();
      for (const c of staged.concepts.slice().sort((a, b) => a.id < b.id ? -1 : 1)) {
        const cl = clusterOfConcept.get(c.parent) || null, r = cl ? rootOf(cl) : null;
        const pn = nodes[index.get(c.parent)];
        add({ id: c.id, label: c.label, type: c.type, status: 'proposed', cluster: cl, branch: r ? rootIndex.get(r.id) : (pn ? pn.branch : 0),
              level: 3, parent: index.has(c.parent) ? index.get(c.parent) : -1, concept: c, category: c.category, score: .55 * (TYPE_BASE[c.type] ?? .32) });
      }
      // Reviewed enrichment navigation wins: resolve its parent now that every staged node exists (breaking cycles).
      for (const c of staged.concepts) {
        if (c.status !== 'enrichment_provisional' || !index.has(c.parent)) continue;
        const nd = nodes[index.get(c.id)], target = index.get(c.parent);
        let p = target, ok = target !== nd.i, hops = 0;
        while (p >= 0 && ok && hops++ < 60) { if (p === nd.i) ok = false; p = nodes[p].parent; }
        if (ok) { nd.parent = target; nd.level = Math.min(4, nodes[target].level + 1); wanted.set(nd.i, target); }
      }
      // Prefer a proposed concept's own taxonomic parent when the staged relationships name one.
      for (const r of stagedRels) {
        if (!hier.has(r.type) || !index.has(r.from) || !index.has(r.to)) continue;
        const child = nodes[index.get(r.from)], target = index.get(r.to);
        if (child.status !== 'proposed' || wanted.has(child.i)) continue;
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
    }
    return finish({ nodes, edges, soft, index, roots: rootsOf(data), synthetic: false });
  }

  function finish(g) {
    const n = g.nodes.length, sub = new Int32Array(n).fill(1);
    const order = L.structure(g.nodes).order.reverse();
    for (const i of order) { const p = g.nodes[i].parent; if (p >= 0) sub[p] += sub[i]; }
    const degree = new Int32Array(n);
    for (const e of g.edges) { degree[e.a]++; degree[e.b]++; }
    for (const nd of g.nodes) {
      nd.depth = Math.min(9, depth(g, nd.i));
      const score = nd.score != null ? nd.score : 0.16;
      // Label rank: hierarchy first, then the importance score and how much sits below a concept.
      const tier = nd.depth === 0 ? 0.62 : nd.depth === 1 && sub[nd.i] >= 4 ? 0.42 : sub[nd.i] >= 4 ? 0.16 : nd.status === 'core' ? 0.1 : 0;
      nd.imp = Math.min(1, score * 0.55 + tier + 0.02 * Math.log2(sub[nd.i]) + 0.008 * Math.min(8, degree[nd.i]));
      nd.sub = sub[nd.i];
      if (!nd.status) nd.status = 'core';
    }
    g.degree = degree; if (!g.soft) g.soft = [];
    return tint(g);
  }
  function tint(g) {
    // Interdisciplinary hue, as in the existing renderer: assessed cross-branch links tint a concept's dot.
    for (const nd of g.nodes) nd.mix = null;
    function mix(a, b, w) {
      if (a.branch === b.branch || a.depth === 0) return;
      const weights = a.mix ||= new Map();
      weights.set(b.branch, Math.max(weights.get(b.branch) || 0, w));
    }
    for (const e of g.edges) {
      const w = assessed(e.w);
      if (w === null) continue;
      const a = g.nodes[e.a], b = g.nodes[e.b];
      mix(a, b, w);
      mix(b, a, w);
    }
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
      const o = { id: r.id, label: typeof r.label === 'string' ? { en: r.label } : r.label, type: r.kind, status: 'record', cluster: pn.cluster, branch: pn.branch, level: Math.min(4, pn.level + 1), parent: p, i: g.nodes.length };
      g.index.set(o.id, o.i); g.nodes.push(o);
    }
    return finish(g);
  }

  // Deterministic synthetic growth for performance testing only.
  // only: restrict growth to one branch, the heavily unbalanced case.
  function grow(base, target, seed, only) {
    const rnd = mulberry(seed || 7);
    const g = { nodes: base.nodes.map(n => Object.assign({}, n)), edges: base.edges.map(e => Object.assign({}, e)), index: new Map(), roots: base.roots, synthetic: true };
    g.nodes.forEach(n => g.index.set(n.id, n.i));
    const pool = g.nodes.filter(n => only === undefined || n.branch === only).map(n => n.i);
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

  // Compressed adjacency in the same order as the original traversal. Negative
  // entries encode the other endpoint of a tree link. Nonnegative entries
  // index the original relationship, preserving strength, status and identity.
  function adjacency({ nodes, edges }) {
    const offsets = new Uint32Array(nodes.length + 1);
    for (let i = 0; i < nodes.length; i++) {
      const p = nodes[i].parent;
      if (p >= 0) { offsets[i + 1]++; offsets[p + 1]++; }
    }
    for (const { a, b } of edges) { offsets[a + 1]++; offsets[b + 1]++; }
    for (let i = 1; i < offsets.length; i++) offsets[i] += offsets[i - 1];
    const refs = new Int32Array(offsets[nodes.length]), cursor = offsets.slice();
    for (let i = 0; i < nodes.length; i++) {
      const p = nodes[i].parent;
      if (p >= 0) { refs[cursor[i]++] = ~p; refs[cursor[p]++] = ~i; }
    }
    for (let k = 0; k < edges.length; k++) {
      const { a, b } = edges[k];
      refs[cursor[a]++] = k;
      refs[cursor[b]++] = k;
    }
    function neighbors(i, limit = Infinity) {
      const out = [], end = Math.min(offsets[i + 1], offsets[i] + limit);
      for (let j = offsets[i]; j < end; j++) {
        const k = refs[j];
        if (k < 0) out.push({ to: ~k, kind: 'tree' });
        else {
          const { a, b } = edges[k];
          out.push({ to: a === i ? b : a, kind: 'rel', k });
        }
      }
      return out;
    }
    function relationships(i) {
      const out = [];
      for (let j = offsets[i]; j < offsets[i + 1]; j++) {
        if (refs[j] >= 0) out.push(edges[refs[j]]);
      }
      return out;
    }
    return { neighbors, relationships };
  }

  const api = { fromGeometry, fromCore, withRecords, grow, finish, adjacency, BRANCH_COLORS, mulberry };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AtlasGraph = api;
})(typeof window !== 'undefined' ? window : globalThis);
