// Keeps layout-lock.json in step with Core, so concepts stay where readers last saw them.
//   node lock-positions.cjs [--check]       (run from the repo root; reads 03_Atlas_Core/data)
// Default: places every concept the lock does not know yet (the layout leaves locked ones alone) and writes the
// file. Positions are never rewritten. Delete layout-lock.json by hand to re-lay the whole atlas.
// --check: exits 1 if a concept has no locked position, or the layout would move one that has.
'use strict';
const fs = require('fs'), path = require('path');
const G = require('./src/atlas-graph.js'), Layout = require('./src/atlas-layout.js');
const { LOCK, readLock } = require('./precompute.cjs');
const dir = path.join(__dirname, '../../03_Atlas_Core/data');
const J = f => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const manifest = J('manifest.json'), core = {};
for (const [k, f] of Object.entries(manifest.files)) core[k] = J(f);
const prior = readLock() || {}, check = process.argv.includes('--check');
const { nodes, edges } = G.fromCore(core, null);
const { x, y } = Layout.layout(nodes, edges, { prior });
const out = {}, missing = [], moved = [];
for (const n of nodes) {
  const p = prior[n.id];
  if (!p) missing.push(n.id);
  else if (Math.hypot(p[0] - x[n.i], p[1] - y[n.i]) > 0.01) moved.push(n.id);
  out[n.id] = p || [+x[n.i].toPrecision(9), +y[n.i].toPrecision(9)]  // 9 digits round-trip a float32 exactly;
}
if (check) {
  console.log(JSON.stringify({ nodes: nodes.length, locked: nodes.length - missing.length, missing: missing.length, moved: moved.length }));
  if (missing.length || moved.length) { console.error('Run: node 04_Website/regions/lock-positions.cjs'); process.exit(1); }
} else {
  // Concepts removed from Core keep no position. Sorted for stable diffs.
  const positions = Object.fromEntries(Object.keys(out).sort().map(k => [k, out[k]]));
  fs.writeFileSync(LOCK, JSON.stringify({ version: 1, note: 'Derived layout positions. Do not edit. See lock-positions.cjs.', positions }) + '\n');
  console.log(JSON.stringify({ nodes: nodes.length, added: missing.length, moved: moved.length }));
}
