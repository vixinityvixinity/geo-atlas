// Shared by the headless gate and the release startup benchmark. Test data only.
'use strict';
const G = require('./src/atlas-graph.js'), Lay = require('./src/atlas-layout.js');
module.exports = function growLinked(base, target, seed, meanDeg = 1.6) {
  const g = G.grow(base, target, seed), rnd = G.mulberry(seed * 7 + 1);
  g.edges = g.edges.filter(e => e.kind !== 'provisional');
  const n = g.nodes.length, T = Lay.structure(g.nodes.map(x => ({ id: x.id, parent: x.parent }))), deg = new Array(n).fill(0);
  for (const e of g.edges) { deg[e.a]++; deg[e.b]++; }
  const group = key => { const M = new Map(); for (let i = 0; i < n; i++) { const k = key(i); if (k >= 0) (M.get(k) || M.set(k, []).get(k)).push(i); } return M; };
  const bySubject = group(i => T.anc1[i]), byBranch = group(i => T.top[i]), all = [...Array(n).keys()];
  const pick = L => { let b = L[(rnd() * L.length) | 0]; for (let t = 0; t < 2; t++) { const c = L[(rnd() * L.length) | 0]; if (deg[c] > deg[b]) b = c; } return b; };
  for (let k = Math.round(meanDeg * n / 2) - g.edges.length; k > 0; k--) {
    const a = (rnd() * n) | 0, u = rnd(), b = pick(u < 0.55 && T.anc1[a] >= 0 ? bySubject.get(T.anc1[a]) : u < 0.78 ? byBranch.get(T.top[a]) : all);
    if (a === b || (T.depth[a] === 0 && T.depth[b] === 0)) continue;
    g.edges.push({ a, b, w: 0.2 + 0.7 * rnd(), kind: 'synthetic' }); deg[a]++; deg[b]++;
  }
  return G.finish(g);
};
