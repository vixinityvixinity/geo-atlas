// Does the map stay put when the atlas grows? Compares every existing concept's position before and after.
//   ATLAS_RELEASE_DIST=<dist> [ATLAS_LOCKED=0] node stress-growth.cjs [size ...]
// layout-check.cjs asks the same with IDs that sort after everything else. Real new concepts (G…) sort before
// the headings (NAV-…), and real growth also adds links between concepts that were already there.
'use strict';
const G = require('./src/atlas-graph.js'), Layout = require('./src/atlas-layout.js');
const { readRelease, grow } = require('./stress-fixtures.cjs');
const { core } = readRelease(process.env.ATLAS_RELEASE_DIST);
// ATLAS_LOCKED=0 lays the grown atlas from scratch (the old behaviour). Otherwise concepts keep the positions
// they had, as the release build does with layout-lock.json.
const locked = process.env.ATLAS_LOCKED !== '0';
let prior = {};
const place = (data, opts = {}) => { const g = G.fromCore(data, null), { x, y } = Layout.layout(g.nodes, g.edges, opts); return { g, x, y }; };
const before = place(core), old = new Set(before.g.nodes.map(n => n.id));
if (locked) before.g.nodes.forEach(n => { prior[n.id] = [before.x[n.i], before.y[n.i]]; });

function compare(label, data) {
  const after = place(data, locked ? { prior } : {}), moved = [];
  for (const n of before.g.nodes) {
    const j = after.g.index.get(n.id);
    moved.push([Math.hypot(before.x[n.i] - after.x[j], before.y[n.i] - after.y[j]), n]);
  }
  moved.sort((a, b) => b[0] - a[0]);
  const gone = moved.filter(m => m[0] > 1), pct = v => +(100 * v / moved.length).toFixed(1);
  console.log(JSON.stringify({ label, nodes: after.g.nodes.length, movedPercent: pct(gone.length), headingsMoved: gone.filter(m => m[1].id.startsWith('NAV-')).length,
    conceptsMoved: gone.filter(m => !m[1].id.startsWith('NAV-')).length, medianMove: Math.round(gone[gone.length >> 1]?.[0] || 0), furthest: Math.round(moved[0][0]) }));
}
compare('nothing added', core);
const sizes = process.argv.slice(2).map(Number);
for (const size of sizes.length ? sizes : [before.g.nodes.length + 1, 5000, 10000, 20000]) {
  const { data } = grow(core, { size });
  const fresh = data.relationships.slice(core.relationships.length), touchesNew = r => !old.has(r.from) || !old.has(r.to);
  compare('new concepts only', { ...data, relationships: core.relationships.concat(fresh.filter(touchesNew)) });
  compare('new concepts and links between existing ones', data);
}
// One new link and no new concept: the smallest edit an ordinary review makes. Try several, spread over the atlas.
for (let k = 0; k < 8; k++) {
  const [a, b] = [core.concepts[(k * 811 + 100) % core.concepts.length].id, core.concepts[(k * 1213 + 3000) % core.concepts.length].id];
  compare('one new link ' + a + ' ' + b, { ...core, relationships: core.relationships.concat({ from: a, to: b, strength: .6, visibility: 'provisional', type: 'associated_with' }) });
}
