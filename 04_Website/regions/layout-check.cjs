// Headless layout checks for the regions renderer (organic layout + territories) on real data and synthetic fixtures. node layout-check.cjs [out.json]
'use strict';
const fs = require('fs'), path = require('path');
const G = require('./src/atlas-graph.js'), Lay = require('./src/atlas-layout.js');
const dir = path.join(__dirname, '../../03_Atlas_Core/data');
const J = f => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const manifest = J('manifest.json'), core = {};
for (const [k, f] of Object.entries(manifest.files)) core[k] = J(f);
const staged = JSON.parse(fs.readFileSync(path.join(__dirname, '../world/data/staged/staged.json'), 'utf8'));
global.window = { ATLAS_FIXTURES: {} };
const fxText = fs.readFileSync(path.join(__dirname, '../world/src/fixtures/records-664.js'), 'utf8');
new Function('window', fxText)(global.window);
const fixture = global.window.ATLAS_FIXTURES['records-664'];

function run(label, g, opts) {
  const nodes = g.nodes.map(n => ({ id: n.id, parent: n.parent, branch: n.branch, level: n.level, seed: n.seed, pin: n.pin }));
  const edges = g.edges.concat(g.soft || []).map(e => ({ a: e.a, b: e.b, w: e.w, soft: e.soft }));
  const t = process.hrtime.bigint();
  const r = Lay.layout(nodes, edges, opts);
  const ms = Number(process.hrtime.bigint() - t) / 1e6;
  const n = nodes.length, X = r.x, Y = r.y;
  if (![...X, ...Y].every(Number.isFinite)) throw Error(label + ': non-finite position');
  // nearest neighbour distances via grid
  const cell = 40, grid = new Map();
  for (let i = 0; i < n; i++) { const k = Math.floor(X[i] / cell) + ',' + Math.floor(Y[i] / cell); (grid.get(k) || grid.set(k, []).get(k)).push(i); }
  const nn = new Float64Array(n); let close12 = 0, close20 = 0;
  for (let i = 0; i < n; i++) {
    let best = Infinity; const cx = Math.floor(X[i] / cell), cy = Math.floor(Y[i] / cell);
    for (let dx = -2; dx <= 2; dx++) for (let dy = -2; dy <= 2; dy++) for (const j of grid.get((cx + dx) + ',' + (cy + dy)) || []) {
      if (j === i) continue; const d = Math.hypot(X[i] - X[j], Y[i] - Y[j]); if (d < best) best = d;
      if (j > i) { if (d < 12) close12++; if (d < 20) close20++; }
    }
    nn[i] = best;
  }
  const sorted = Array.from(nn).sort((a, b) => a - b);
  let maxR = 0; for (let i = 0; i < n; i++) maxR = Math.max(maxR, Math.hypot(X[i], Y[i]));
  // branch coherence: share of each node's 5 nearest neighbours in the same branch
  let same = 0, tot = 0; const sample = Math.min(n, 800);
  for (let s = 0; s < sample; s++) {
    const i = Math.floor(s * n / sample), ds = [];
    const cx = Math.floor(X[i] / cell), cy = Math.floor(Y[i] / cell);
    for (let dx = -3; dx <= 3; dx++) for (let dy = -3; dy <= 3; dy++) for (const j of grid.get((cx + dx) + ',' + (cy + dy)) || []) if (j !== i) ds.push([Math.hypot(X[i] - X[j], Y[i] - Y[j]), j]);
    ds.sort((a, b) => a[0] - b[0]);
    for (const [, j] of ds.slice(0, 5)) { tot++; if (g.nodes[j].branch === g.nodes[i].branch) same++; }
  }
  // connectivity: every node reaches a root through tree parents
  let orphans = 0; for (let i = 0; i < n; i++) { let p = i, h = 0; while (nodes[p].parent >= 0 && h++ < 100) p = nodes[p].parent; if (nodes[p].parent >= 0) orphans++; }
  // tree-edge length
  let tl = 0, tc = 0; for (let i = 0; i < n; i++) if (nodes[i].parent >= 0) { tl += Math.hypot(X[i] - X[nodes[i].parent], Y[i] - Y[nodes[i].parent]); tc++; }
  return { label, nodes: n, edges: edges.length, layoutMs: +ms.toFixed(1), worldRadius: +maxR.toFixed(0),
    nearestMin: +sorted[0].toFixed(1), nearestP05: +sorted[Math.floor(n * .05)].toFixed(1), nearestMedian: +sorted[Math.floor(n / 2)].toFixed(1),
    pairsUnder12: close12, pairsUnder20: close20, density: +(n / (Math.PI * maxR * maxR) * 1000).toFixed(3),
    branchCoherence: +(same / tot).toFixed(3), orphans, meanTreeEdge: +(tl / tc).toFixed(1), result: r };
}

const growLinked = require('./grow-linked.cjs');
const coreOnly = G.fromCore(core, null), withStaged = G.fromCore(core, staged), records = G.withRecords(withStaged, fixture);
const runs = [
  ['Core concepts (production)', coreOnly],
  ['Core + staged proposed (real)', withStaged],
  ['Extracted records (real reference fixture)', records],
  ['1,900 synthetic', G.grow(records, 1900, 11)],
  ['5,000 synthetic', G.grow(records, 5000, 13)],
];
const out = [];
for (const [label, g] of runs) { const r = run(label, g); out.push(r); }
// Stability: Core positions with and without the staged layer (seeded).
const base = run('core', coreOnly), core71 = base.result;
// Growth keeps the catalogue: Core positions from the Core-only layout are passed as `prior`; adding the staged layer must not move them.
const prior = {}; coreOnly.nodes.forEach(n => { prior[n.id] = [core71.x[n.i], core71.y[n.i]]; });
const s2 = run('catalogued', withStaged, { prior });
// compare in a common frame: layout() recentres, so remove the mean offset of the 71 core nodes
let ox = 0, oy = 0, c = 0; const disp = [];
coreOnly.nodes.forEach(n => { const j = withStaged.index.get(n.id); ox += s2.result.x[j] - core71.x[n.i]; oy += s2.result.y[j] - core71.y[n.i]; c++; });
ox /= c; oy /= c;
coreOnly.nodes.forEach(n => { const j = withStaged.index.get(n.id); disp.push(Math.hypot(s2.result.x[j] - core71.x[n.i] - ox, s2.result.y[j] - core71.y[n.i] - oy)); });
disp.sort((a, b) => a - b);
const unseeded = run('unseeded', withStaged); let uo = 0, up = 0, cc = 0; const d2 = [];
coreOnly.nodes.forEach(n => { const j = withStaged.index.get(n.id); uo += unseeded.result.x[j] - core71.x[n.i]; up += unseeded.result.y[j] - core71.y[n.i]; cc++; });
uo /= cc; up /= cc;
coreOnly.nodes.forEach(n => { const j = withStaged.index.get(n.id); d2.push(Math.hypot(unseeded.result.x[j] - core71.x[n.i] - uo, unseeded.result.y[j] - core71.y[n.i] - up)); });
d2.sort((a, b) => a - b);
const stability = { coreNodes: c, cataloguedMedianShift: +disp[Math.floor(c / 2)].toFixed(1), cataloguedMaxShift: +disp[c - 1].toFixed(1), uncataloguedMedianShift: +d2[Math.floor(c / 2)].toFixed(1), uncataloguedMaxShift: +d2[c - 1].toFixed(1) };
// determinism
const again = run('again', coreOnly); let same = true; for (let i = 0; i < core71.x.length; i++) if (again.result.x[i] !== core71.x[i] || again.result.y[i] !== core71.y[i]) same = false;
// Freeze the old links as well as the old nodes. Regrowing separately rewires the prefix.
const growth = [1000, 2000, 5000, 10000, 15000, 20000].map(size => growLinked(withStaged, size, 13));

const split = Math.max(5000, withStaged.nodes.length);
stability.append = [];
for (const g of growth) {
  const r = run('linked mixed ' + g.nodes.length, g);
  if (g.nodes.length > split) {
    const prefix = { nodes: g.nodes.slice(0, split), edges: g.edges.filter(e => e.a < split && e.b < split),
      soft: (g.soft || []).filter(e => e.a < split && e.b < split) };
    const previous = run('prefix', prefix).result;
    const shifts = prefix.nodes.map(({ id }, i) => {
      const j = g.index.get(id);
      return Math.hypot(previous.x[i] - r.result.x[j], previous.y[i] - r.result.y[j]);
    }).sort((a, b) => a - b);
    stability.append.push({ from: split, to: g.nodes.length, p95: shifts[Math.floor(split * .95)], max: shifts.at(-1) });
  }
  out.push(r);
}
stability.appendMaxShift = Math.max(...stability.append.map(s => s.max));
for (const r of out) delete r.result;
console.table(out.map(r => ({ label: r.label, nodes: r.nodes, ms: r.layoutMs, R: r.worldRadius, nnMin: r.nearestMin, nnP05: r.nearestP05, nnMed: r.nearestMedian, '<12': r.pairsUnder12, '<20': r.pairsUnder20, coherence: r.branchCoherence, orphans: r.orphans, treeEdge: r.meanTreeEdge })));
console.log('stability', stability, 'deterministic', same);
// Strength response: the layout must react to the strength of a relationship, not only to its existence.
// Every relationship gets the same weak strength (0.35), then the same strong one (0.8); linked pairs must sit clearly closer in the second layout.
const doseOn = (base, w) => {
  const g = { ...base, edges: base.edges.map(e => ({ ...e, w })) };
  const r = run('linked ' + g.nodes.length + ' strength ' + w, g), { x, y } = r.result;
  delete r.result;
  out.push(r);
  return g.edges.reduce((sum, { a, b }) => sum + Math.hypot(x[a] - x[b], y[a] - y[b]), 0) / g.edges.length;
};
const weakMean = doseOn(withStaged, 0.35), strongMean = doseOn(withStaged, 0.8), pullRatio = strongMean / weakMean;
// Strength response under growth: the Core is expected to reach thousands of concepts, and the ratio drifted with size
// before (0.78 at 434, 0.91 at 5,000). Grow the real Core + staged graph with the link pattern the real Core has
// (57% same subject, 21% same branch, 22% across branches; about 1.6 links per concept, mild hub preference) and repeat the dose test.
const scaling = [[withStaged.nodes.length, pullRatio]];
for (const g of growth) scaling.push([g.nodes.length, doseOn(g, 0.8) / doseOn(g, 0.35)]);
console.log('strength response by size: ' + scaling.map(([s, r]) => s + ' ' + r).join(', '));
if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify({ runs: out, stability, deterministic: same, strengthResponse: { weakMean, strongMean, pullRatio }, strengthBySize: scaling }, null, 1));
// Thresholds: fail the check (exit 1) when layout quality regresses.
const fails = [];
for (const r of out) {
  if (r.orphans) fails.push(r.label + ': orphans');
  if (!(r.nearestMin >= 24) || r.pairsUnder20) fails.push(r.label + ': nearest pair ' + r.nearestMin + ' < 24');
  if (r.layoutMs > 3000) fails.push(r.label + ': position solve took ' + r.layoutMs + ' ms');
  if (r.pairsUnder12) fails.push(r.label + ': pairs under 12 units');
  if (!(r.branchCoherence >= 0.8)) fails.push(r.label + ': coherence ' + r.branchCoherence);
}
for (const { from, to, max } of stability.append) {
  if (!(max <= 0.01)) fails.push('Append ' + from + ' to ' + to + ' moved existing IDs by ' + max);
}
if (!same) fails.push('layout not deterministic');
if (!(pullRatio <= 0.8)) fails.push('strong relationships are not pulled closer than weak ones (ratio ' + pullRatio + ' > 0.8)');
for (const [size, r] of scaling.slice(1)) {
  const limit = size >= 10000 ? 0.78 : 0.8;
  if (!(r <= limit)) fails.push('Strength ratio ' + r + ' at ' + size + ' concepts > ' + limit);
}
if (stability.cataloguedMedianShift > 15) fails.push('catalogued Core positions moved ' + stability.cataloguedMedianShift);
if (fails.length) { console.error('FAIL\n' + fails.join('\n')); process.exit(1); }
console.log('layout checks passed');
