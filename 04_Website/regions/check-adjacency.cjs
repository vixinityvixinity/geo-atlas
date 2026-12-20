'use strict';
const assert = require('node:assert/strict');
const { adjacency } = require('./src/atlas-graph.js');

// Child before its parent, index zero, an isolated root, a hub and parallel
// relationships with opposite directions, distinct strengths and statuses.
const nodes = [2, -1, 1, -1, ...Array(64).fill(2)].map(parent => ({ parent }));
const edges = [
  { a: 0, b: 2, w: 0, kind: 'verified' },
  { a: 2, b: 0, w: null, kind: 'provisional' },
  { a: 1, b: 4, w: .75, kind: 'provisional' },
];
const index = adjacency({ nodes, edges });
for (let i = 0; i < nodes.length; i++) {
  const expected = [];
  nodes.forEach(({ parent }, child) => {
    if (parent < 0) return;
    if (child === i) expected.push({ to: parent, kind: 'tree' });
    if (parent === i) expected.push({ to: child, kind: 'tree' });
  });
  edges.forEach(({ a, b }, k) => {
    if (a === i || b === i) expected.push({ to: a === i ? b : a, kind: 'rel', k });
  });
  assert.deepEqual(index.neighbors(i), expected);
  assert.deepEqual(index.neighbors(i, 40), expected.slice(0, 40));
  const incident = edges.filter(({ a, b }) => a === i || b === i);
  assert.deepEqual(index.relationships(i), incident);
  incident.forEach((edge, j) => assert.equal(index.relationships(i)[j], edge));
}
console.log('Adjacency order, drag limit and relationship identity passed');
