'use strict';
const growLinked = require('./grow-linked.cjs');
module.exports = function synthetic(core, base, size) {
  const g = growLinked(base, size, 13);
  const extra = g.nodes.slice(base.nodes.length);
  return { ...core,
    concepts: core.concepts.concat(extra.map(({ id, label, type }) => ({ id, label, type }))),
    navigation: core.navigation.concat(extra.map(n => ({ parent: g.nodes[n.parent].id, child: n.id }))),
    spatial_memberships: core.spatial_memberships.concat(extra.map(n => ({ concept_id: n.id, cluster_id: n.cluster, placement: 'primary' }))),
    relationships: g.edges.map(e => ({ from: g.nodes[e.a].id, to: g.nodes[e.b].id,
      strength: e.w, visibility: 'provisional', type: e.type || 'associated_with' }))
  };
};
