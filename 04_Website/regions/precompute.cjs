// Geometry is derived only. The embedded Core stays byte-for-byte independent of this cache.
'use strict';
const G = require('./src/atlas-graph.js');
const Layout = require('./src/atlas-layout.js');
const Territory = require('./src/atlas-territory.js');

function precompute(data) {
  const { nodes, edges } = G.fromCore(data, null);
  const { x, y } = Layout.layout(nodes, edges);
  const regions = Territory.build(nodes, edges, x, y);
  // Contours are Float32Arrays. Quantize only paths (0.05 world unit maximum error).
  for (const r of regions) {
    delete r.members;
    delete r.outliers;
    for (const key of ['inner', 'outer', 'coarse']) {
      r[key] = r[key].map(line => Array.from(line, v => Math.round(v * 10) / 10));
    }
  }
  const ranks = nodes.map(({ parent, branch, level, cluster, depth, sub, imp }) =>
    [parent, branch, level, cluster, depth, sub, imp]);
  const detail = regions.map(({ outer, inner }) => [outer, inner]);
  for (const r of regions) { delete r.outer; delete r.inner; }
  const overview = { ranks, ids: nodes.map(n => n.id), x: Array.from(x), y: Array.from(y), regions };
  return { overview, detail };
}
module.exports = precompute;

if (require.main === module) {
  const fs = require('node:fs');
  process.stdout.write(JSON.stringify(precompute(JSON.parse(fs.readFileSync(0, 'utf8')))));
}
