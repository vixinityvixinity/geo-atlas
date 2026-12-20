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
  // Deep territories are invisible below 0.45 zoom. Ship them with the fine
  // paths, retaining branch and subject overviews in the standalone shell.
  const shallow = regions.filter(r => r.depth < 2);
  const detail = {
    paths: shallow.map(({ outer, inner }) => [outer, inner]),
    deep: regions.filter(r => r.depth >= 2)
  };
  for (const r of shallow) { delete r.outer; delete r.inner; }
  const overview = { ranks, ids: nodes.map(n => n.id), x: Array.from(x), y: Array.from(y), regions: shallow };
  // Enough to paint the branch view while Core is decoding. Keep the full
  // labels, records, relationships and indexes in the original payload.
  const graph = G.fromGeometry(data, overview);
  overview.launch = {
    count: data.concepts.length,
    names: Object.fromEntries(graph.nodes.filter(n => n.depth <= 1).map(n => [n.id, n.label])),
    mix: graph.nodes.map(n => n.mix ? [...n.mix] : null),
    colors: G.BRANCH_COLORS
  };
  return { overview, detail };
}
module.exports = precompute;

if (require.main === module) {
  const fs = require('node:fs');
  process.stdout.write(JSON.stringify(precompute(JSON.parse(fs.readFileSync(0, 'utf8')))));
}
