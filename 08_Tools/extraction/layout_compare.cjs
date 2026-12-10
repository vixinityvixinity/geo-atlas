// Compare the layout of the reviewed enrichment graph with and without assessed strengths.
//
//   node layout_compare.cjs --world <04_Website/world dir of PR 34> --core <Core data dir with manifest.json>
//        --dry-run integration-dry-run.json [--out layout-comparison.json]
//
// Variants (all use PR 34's own layout code, seeded from the Core-only layout as production would be):
//   base        Core + staged proposals (PR 34 as it stands) + the pilot's new nodes, no pilot edges
//   unweighted  base + the pilot's edges with no strength (the renderer gives null a weak default of 0.15)
//   uniform     base + the pilot's edges, all with the same strength (the mean assessed value): isolates the gradation
//   allWeak / allStrong  dose response: every pilot edge at 0.35, then at 0.80
//   weighted    base + the pilot's edges with their assessed strength
//   shuffled    control: the assessed values shuffled among the same edges (12 seeded runs)
// Nothing is written to Core or the website.
'use strict';
const fs = require('fs'), path = require('path');
const arg = n => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : null; };
const world = arg('world'), coreDir = arg('core'), dryFile = arg('dry-run'), outFile = arg('out');
const RELATION = arg('relation') ? JSON.parse(arg('relation')) : null;   // overrides the layout's relationship-spring constants (opts.relation)
if (!world || !coreDir || !dryFile) { console.error('usage: --world DIR --core DIR --dry-run FILE [--out FILE]'); process.exit(2); }
const G = require(path.resolve(world, 'src/atlas-graph.js')), Lay = require(path.resolve(world, 'src/atlas-layout.js'));
const J = f => JSON.parse(fs.readFileSync(f, 'utf8'));
const manifest = J(path.join(coreDir, 'manifest.json')), core = {};
for (const [k, f] of Object.entries(manifest.files)) core[k] = J(path.join(coreDir, f));
const staged = J(path.join(world, 'data/staged/staged.json'));
const dry = J(dryFile).live;
const MIN_SPACING = 12;      // dot-overlap threshold used by layout-check.cjs
const CLEAR = 20;            // a node closer than this to a foreign node is reported

function buildGraph(weights, override) {
  const g = G.fromCore(core, staged);
  const have = new Set(g.nodes.map(n => n.id));
  const add = [];
  // A context node (staged under another scope) has no navigation parent here: it hangs from its branch anchor.
  const anchorOf = id => { const c = core.clusters.find(x => x.id === id); return c ? c.anchor : null; };
  for (const n of dry.nodes) if (!have.has(n.id)) add.push(n.nav_parent ? n : Object.assign({}, n, { nav_parent: anchorOf(n.cluster || n.branch) }));
  // Parents first so a child can find its parent; classes and the anchor chain through nav_parent.
  const placed = new Set(have); let guard = 0;
  while (add.length && guard++ < 20) {
    for (let k = add.length - 1; k >= 0; k--) {
      const n = add[k], pid = g.index.has(n.nav_parent) ? n.nav_parent : (g.index.has('anchor:' + n.nav_parent) ? 'anchor:' + n.nav_parent : null);
      if (pid === null) continue;
      const p = g.nodes[g.index.get(pid)];
      const nd = { id: n.id, label: n.label, type: n.type, status: 'proposed', cluster: p.cluster, branch: p.branch, level: Math.min(4, p.level + 1),
                   parent: p.i, i: g.nodes.length, category: n.category, pilot: true };
      g.index.set(n.id, nd.i); g.nodes.push(nd); add.splice(k, 1);
    }
  }
  if (add.length) throw new Error('unplaced pilot nodes: ' + add.map(n => n.id).join(','));
  g.nodes.forEach(n => { if (dry.nodes.some(d => d.id === n.id)) n.pilot = true; });
  const seen = new Map(g.edges.map(e => [Math.min(e.a, e.b) + '|' + Math.max(e.a, e.b), e]));
  let added = 0;
  if (weights !== 'none') for (const e of dry.edges) {
    const a = g.index.get(e.from), b = g.index.get(e.to);
    if (a === undefined || b === undefined || a === b) continue;
    const w = weights === 'assessed' ? (override ? override.get(e.id) : e.strength) : weights === 'uniform' ? MEAN_STRENGTH : weights === 'low' ? 0.35 : weights === 'high' ? 0.8 : null, key = Math.min(a, b) + '|' + Math.max(a, b);
    if (seen.has(key)) { seen.get(key).w = w; seen.get(key).pilot = true; continue; }
    const ed = { a, b, w, kind: 'provisional', type: e.type, pilot: true }; g.edges.push(ed); seen.set(key, ed); added++;
  }
  g.pilotEdges = g.edges.filter(e => e.pilot);
  return g;
}

const MEAN_STRENGTH = +(J(dryFile).live.edges.reduce((s, e) => s + e.strength, 0) / J(dryFile).live.edges.length).toFixed(3);
function layoutOf(g, seed) {
  const nodes = g.nodes.map(n => ({ id: n.id, parent: n.parent, branch: n.branch, level: n.level, seed: seed ? seed(n) : n.seed, pin: seed && seed(n) ? 0.12 : n.pin }));
  const edges = g.edges.concat(g.soft || []).map(e => ({ a: e.a, b: e.b, w: e.w }));
  return Lay.layout(nodes, edges, Object.assign(seed ? { keepOrigin: true } : {}, RELATION ? { relation: RELATION } : {}));
}

// Core-only layout supplies the seeds, exactly as layout-check.cjs does for the production stability test.
const coreOnly = G.fromCore(core, null), base0 = layoutOf(coreOnly, null);
const seedOf = n => { const j = coreOnly.index.get(n.id); return n.status === 'core' && j !== undefined ? { x: base0.x[j], y: base0.y[j] } : null; };

function measure(label, g, r) {
  const n = g.nodes.length, X = r.x, Y = r.y, pilot = g.nodes.map(x => !!x.pilot);
  const d = (i, j) => Math.hypot(X[i] - X[j], Y[i] - Y[j]);
  let nnMin = Infinity, under12 = 0, under20 = 0, pnnMin = Infinity, pUnder12 = 0, pUnder20 = 0; const worst = [];
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const dd = d(i, j); if (dd > 60) continue;
    nnMin = Math.min(nnMin, dd); if (dd < MIN_SPACING) under12++; if (dd < CLEAR) under20++;
    if (pilot[i] || pilot[j]) { pnnMin = Math.min(pnnMin, dd); if (dd < MIN_SPACING) pUnder12++; if (dd < CLEAR) { pUnder20++; worst.push([+dd.toFixed(1), g.nodes[i].id, g.nodes[j].id]); } }
  }
  worst.sort((a, b) => a[0] - b[0]);
  // The same pilot pairs are measured in every variant, with their assessed strength, so the variants are comparable.
  const dist = dry.edges.filter(e => g.index.has(e.from) && g.index.has(e.to)).map(e => ({ d: d(g.index.get(e.from), g.index.get(e.to)), w: e.strength, type: e.type })).sort((a, b) => a.d - b.d);
  const med = a => a.length ? a.slice().sort((x, y) => x - y)[Math.floor(a.length / 2)] : null;
  const mean = a => a.length ? a.reduce((s, v) => s + v, 0) / a.length : null;
  // Rank correlation between assessed strength and distance (negative means stronger links sit closer).
  const rank = a => { const idx = a.map((v, i) => [v, i]).sort((p, q) => p[0] - q[0]); const rk = new Array(a.length); let i = 0; while (i < idx.length) { let j = i; while (j + 1 < idx.length && idx[j + 1][0] === idx[i][0]) j++; for (let k = i; k <= j; k++) rk[idx[k][1]] = (i + j) / 2; i = j + 1; } return rk; };
  const withW = dist.filter(x => typeof x.w === 'number');
  let rho = null;
  if (withW.length > 3) { const a = rank(withW.map(x => x.w)), b = rank(withW.map(x => x.d)), ma = mean(a), mb = mean(b); let sab = 0, saa = 0, sbb = 0; for (let k = 0; k < a.length; k++) { sab += (a[k] - ma) * (b[k] - mb); saa += (a[k] - ma) ** 2; sbb += (b[k] - mb) ** 2; } rho = saa && sbb ? +(sab / Math.sqrt(saa * sbb)).toFixed(3) : null; }
  // Family clearance for expanding clusters: a parent with its children must keep room around it.
  const kids = new Map(); g.nodes.forEach(x => { if (x.parent >= 0) (kids.get(x.parent) || kids.set(x.parent, []).get(x.parent)).push(x.i); });
  const families = [];
  for (const [p, ks] of kids) {
    if (!pilot[p] && !ks.some(k => pilot[k])) continue; if (ks.length < 3) continue;
    const fam = new Set([p, ...ks]); let radius = 0, clear = Infinity, innerMin = Infinity;
    for (const k of ks) radius = Math.max(radius, d(p, k));
    for (const a of fam) { for (const b of fam) if (a < b) innerMin = Math.min(innerMin, d(a, b)); for (let o = 0; o < n; o++) if (!fam.has(o)) clear = Math.min(clear, d(a, o)); }
    families.push({ parent: g.nodes[p].id, label: g.nodes[p].label && (g.nodes[p].label.en || g.nodes[p].label), children: ks.length, radius: +radius.toFixed(1), innerMinSpacing: +innerMin.toFixed(1), foreignClearance: +clear.toFixed(1) });
  }
  families.sort((a, b) => a.foreignClearance - b.foreignClearance);
  // Interdisciplinary links: edges between different top-level branches (Core and pilot), by distance.
  const xb = g.edges.filter(e => typeof e.w === 'number' && g.nodes[e.a].branch !== g.nodes[e.b].branch).map(e => d(e.a, e.b));
  let maxR = 0; for (let i = 0; i < n; i++) maxR = Math.max(maxR, Math.hypot(X[i], Y[i]));
  return { label, nodes: n, pilotNodes: pilot.filter(Boolean).length, pilotEdges: dist.length, worldRadius: +maxR.toFixed(0),
    nearestPairAll: +nnMin.toFixed(1), pairsUnder12All: under12, pairsUnder20All: under20,
    nearestPairWithPilotNode: +pnnMin.toFixed(1), pilotPairsUnder12: pUnder12, pilotPairsUnder20: pUnder20, closestPilotPairs: worst.slice(0, 6),
    pilotEdgeDistanceMean: +mean(dist.map(x => x.d)).toFixed(1), pilotEdgeDistanceMedian: +med(dist.map(x => x.d)).toFixed(1),
    crossBranchEdges: xb.length, crossBranchMeanDistance: xb.length ? +mean(xb).toFixed(1) : null,
    strengthDistanceRho: rho, familyClearance: families.slice(0, 8) };
}

// Pair of identical runs must be identical: the comparison itself has to be reproducible.
const out = { world: path.basename(path.resolve(world, '..')), relation: RELATION, uniformStrength: MEAN_STRENGTH, variants: [] };
const runs = { base: 'none', unweighted: 'null', uniform: 'uniform', allWeak: 'low', allStrong: 'high', weighted: 'assessed' };
const results = {};
for (const [name, mode] of Object.entries(runs)) {
  const g = buildGraph(mode), t0 = process.hrtime.bigint(), r = layoutOf(g, seedOf), ms = Number(process.hrtime.bigint() - t0) / 1e6;
  const again = layoutOf(buildGraph(mode), seedOf);
  let same = true; for (let i = 0; i < r.x.length; i++) if (r.x[i] !== again.x[i] || r.y[i] !== again.y[i]) same = false;
  const m = measure(name, g, r); m.deterministic = same; m.layoutMs = +ms.toFixed(1); out.variants.push(m); results[name] = { g, r };
}
// Core stability: how far Core nodes moved from the Core-only layout, in a common frame.
function shift(g, r) {
  let ox = 0, oy = 0, c = 0; const ds = [];
  coreOnly.nodes.forEach(n => { const j = g.index.get(n.id); ox += r.x[j] - base0.x[n.i]; oy += r.y[j] - base0.y[n.i]; c++; });
  ox /= c; oy /= c;
  coreOnly.nodes.forEach(n => { const j = g.index.get(n.id); ds.push(Math.hypot(r.x[j] - base0.x[n.i] - ox, r.y[j] - base0.y[n.i] - oy)); });
  ds.sort((a, b) => a - b); return { median: +ds[Math.floor(c / 2)].toFixed(1), max: +ds[c - 1].toFixed(1) };
}
out.variants.forEach(v => { v.coreShift = shift(results[v.label].g, results[v.label].r); });
// Position change of pilot nodes caused by weighting alone.
{ const a = results.unweighted, b = results.weighted; const ds = [];
  a.g.nodes.forEach(n => { if (!n.pilot) return; const j = b.g.index.get(n.id); ds.push(Math.hypot(a.r.x[n.i] - b.r.x[j], a.r.y[n.i] - b.r.y[j])); });
  ds.sort((x, y) => x - y); out.weightingMovesPilotNodes = { count: ds.length, median: +ds[Math.floor(ds.length / 2)].toFixed(1), max: +ds[ds.length - 1].toFixed(1) }; }
// Control: shuffle the assessed strengths among the same edges (same multiset, seeded). If the real assignment does not beat
// the shuffles, the layout is reacting to noise rather than to the assessed relevance.
{ const mul = a => () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const ids = dry.edges.map(e => e.id), vals = dry.edges.map(e => e.strength), rows = [];
  for (let k = 0; k < 12; k++) {
    const rnd = mul(1000 + k), perm = vals.slice(); for (let i = perm.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [perm[i], perm[j]] = [perm[j], perm[i]]; }
    const ov = new Map(ids.map((id, i) => [id, perm[i]])), g = buildGraph('assessed', ov), r = layoutOf(g, seedOf);
    const drySaved = dry.edges.map(e => e.strength); dry.edges.forEach(e => { e.strength = ov.get(e.id); });
    const m = measure('shuffle', g, r); dry.edges.forEach((e, i) => { e.strength = drySaved[i]; }); rows.push(m);
  }
  const avg = f => +(rows.reduce((s2, v) => s2 + f(v), 0) / rows.length).toFixed(3), sd = f => { const m = avg(f); return +Math.sqrt(rows.reduce((s2, v) => s2 + (f(v) - m) ** 2, 0) / rows.length).toFixed(3); };
  out.shuffleControl = { runs: rows.length, meanEdgeDistance: { mean: avg(v => v.pilotEdgeDistanceMean), sd: sd(v => v.pilotEdgeDistanceMean) },
    strengthDistanceRho: { mean: avg(v => v.strengthDistanceRho), sd: sd(v => v.strengthDistanceRho) }, nearestPairMin: Math.min(...rows.map(v => v.nearestPairAll)), crossBranchMeanDistance: avg(v => v.crossBranchMeanDistance) };
  const wv = out.variants.find(v => v.label === 'weighted'); out.shuffleControl.rhoZ = +((wv.strengthDistanceRho - out.shuffleControl.strengthDistanceRho.mean) / (out.shuffleControl.strengthDistanceRho.sd || 1)).toFixed(2); }
// Distance by relevance level in the weighted layout.
{ const lv = {}; const w = results.weighted; dry.edges.forEach(e => { const a = w.g.index.get(e.from), b = w.g.index.get(e.to); if (a === undefined || b === undefined) return;
    (lv[e.strength.toFixed(2)] = lv[e.strength.toFixed(2)] || []).push(Math.hypot(w.r.x[a] - w.r.x[b], w.r.y[a] - w.r.y[b])); });
  out.weightedDistanceByStrength = Object.fromEntries(Object.entries(lv).sort().map(([k, a]) => [k, { edges: a.length, meanDistance: +(a.reduce((x, y) => x + y, 0) / a.length).toFixed(1) }])); }
out.thresholds = { dotOverlapUnits: MIN_SPACING, clearanceReportUnits: CLEAR };
console.log(JSON.stringify(out, null, 1));
if (outFile) fs.writeFileSync(outFile, JSON.stringify(out, null, 1) + '\n');
