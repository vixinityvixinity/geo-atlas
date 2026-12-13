// Node spacing of the original and revised previews, using the renderer's own layout.
// node layout_metrics.cjs <preview out dir> [out.json]
'use strict';
const fs = require('fs'), path = require('path');
const base = path.resolve(process.argv[2]);
const out = {};
for (const variant of ['original', 'revised']) {
  const site = path.join(base, variant, 'site');
  const G = require(path.join(site, 'regions/src/atlas-graph.js')), L = require(path.join(site, 'regions/src/atlas-layout.js'));
  const J = f => JSON.parse(fs.readFileSync(path.join(site, '../03_Atlas_Core/data', f), 'utf8'));
  const core = {};
  for (const [k, f] of Object.entries(J('manifest.json').files)) core[k] = J(f);
  const g = G.fromCore(core, null);
  const nodes = g.nodes.map(n => ({ id: n.id, parent: n.parent, branch: n.branch, level: n.level, seed: n.seed, pin: n.pin }));
  const t = process.hrtime.bigint();
  const r = L.layout(nodes, g.edges.map(e => ({ a: e.a, b: e.b, w: e.w })));
  const ms = Number(process.hrtime.bigint() - t) / 1e6;
  const d = (a, b) => Math.hypot(r.x[a] - r.x[b], r.y[a] - r.y[b]);
  const nearest = nodes.map((_, i) => Math.min(...nodes.map((_, j) => i === j ? Infinity : d(i, j)))).sort((a, b) => a - b);
  const mean = a => a.reduce((s, v) => s + v, 0) / a.length;
  const area = ids => { const xs = ids.map(i => r.x[i]), ys = ids.map(i => r.y[i]); return Math.round((Math.max(...xs) - Math.min(...xs)) * (Math.max(...ys) - Math.min(...ys))); };
  const under = root => nodes.map((_, i) => i).filter(i => { let p = i; while (p >= 0) { if (g.nodes[p].id === root) return true; p = g.nodes[p].parent; } return false; });
  out[variant] = {
    nodes: nodes.length, layout_ms: Math.round(ms), nearest_min: +nearest[0].toFixed(1), nearest_median: +nearest[nearest.length >> 1].toFixed(1),
    pairs_under_20: nodes.reduce((s, _, i) => s + nodes.filter((_, j) => j > i && d(i, j) < 20).length, 0),
    mean_parent_distance: +mean(nodes.map((n, i) => n.parent >= 0 ? d(i, n.parent) : null).filter(v => v !== null)).toFixed(1),
    mean_linked_distance: +mean(g.edges.map(e => d(e.a, e.b))).toFixed(1),
    tourism_box_area: area(under('G000046')), world_box_area: area(nodes.map((_, i) => i))
  };
}
console.log(JSON.stringify(out, null, 1));
if (process.argv[3]) fs.writeFileSync(process.argv[3], JSON.stringify(out, null, 1) + '\n');
