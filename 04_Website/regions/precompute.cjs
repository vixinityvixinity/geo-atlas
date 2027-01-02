// Geometry is derived only. The embedded Core stays byte-for-byte independent of this cache.
'use strict';
const G = require('./src/atlas-graph.js');
const Layout = require('./src/atlas-layout.js');
const Territory = require('./src/atlas-territory.js');

// layout-lock.json holds the position every released concept has. The layout only places
// concepts it does not know, so an added link or concept never moves one that readers have seen.
// Update it with `node lock-positions.cjs` after Core changes.
const fs = require('node:fs'), path = require('node:path');
const LOCK = path.join(__dirname, 'layout-lock.json');
const readLock = () => fs.existsSync(LOCK) ? JSON.parse(fs.readFileSync(LOCK, 'utf8')).positions : null;

function precompute(data, prior = readLock()) {
  const { nodes, edges } = G.fromCore(data, null);
  const { x, y } = Layout.layout(nodes, edges, prior ? { prior } : {});
  const regions = Territory.build(nodes, edges, x, y);
  // Contours are Float32Arrays. Quantize only paths (0.05 world unit maximum error).
  for (const r of regions) {
    delete r.members;
    delete r.outliers;
    for (const zone of r.zones || []) zone.loops = zone.loops.map(line => Array.from(line, v => Math.round(v)));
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
  const anchored = new Set(regions.map(r => r.v)); // every region name can show before Core is parsed
  overview.launch = {
    count: data.concepts.length,
    names: Object.fromEntries(graph.nodes.filter(n => n.depth <= 1 || anchored.has(n.i)).map(n => [n.id, n.label])),
    mix: graph.nodes.map(n => n.mix ? [...n.mix] : null),
    colors: G.BRANCH_COLORS
  };
  return { overview, detail };
}
module.exports = precompute;
module.exports.readLock = readLock;
module.exports.LOCK = LOCK;

if (require.main === module) {
  process.stdout.write(JSON.stringify(precompute(JSON.parse(fs.readFileSync(0, 'utf8')))));
}
