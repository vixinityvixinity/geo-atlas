/* Static world index. The camera, selection and temporary drag offsets never
 * change the layout or the representative chosen for a tile. */
(function (root) {
  'use strict';
  function create(s) {
    const { hx, hy, bounds, model: { nodes } } = s;
    const stamp = new Uint32Array(nodes.length);
    let frame = 0;
    const rank = new Float64Array(nodes.length), anchors = [], all = [];
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      all.push(i);
      if (n.depth <= 1) anchors.push(i);
      rank[i] = (n.depth === 0 ? 4 : n.depth === 1 ? 2 : 0) + n.imp;
    }
    function tile(ids, x, y, size) {
      let best = ids[0];
      for (const i of ids) {
        const delta = rank[i] - rank[best];
        if (delta > 0 || (!delta && nodes[i].id < nodes[best].id)) best = i;
      }
      if (ids.length <= 12 || size < 1) return { x, y, size, best, ids };
      const half = size / 2, groups = [[], [], [], []];
      for (const i of ids) groups[+(hx[i] >= x + half) + 2 * (hy[i] >= y + half)].push(i);
      const children = [];
      groups.forEach((group, k) => {
        if (group.length) children.push(tile(group, x + (k & 1) * half, y + (k >> 1) * half, half));
      });
      return { x, y, size, best, children };
    }
    const { minX, maxX, minY, maxY } = bounds;
    const tree = tile(all, minX, minY, Math.max(maxX - minX, maxY - minY));
    // Distant views retain landmarks plus a sparse sample of the distribution.
    function project(midY, radius) {
      const { W, H, cam: { x, y, z }, sx, sy, rad, visible } = s;
      const left = x - (W / 2 + 24) / z, top = y - (midY + 24) / z;
      const right = x + (W / 2 + 24) / z, bottom = y + (H - midY + 24) / z;
      visible.length = 0;
      frame++;
      function add(i) {
        if (stamp[i] === frame) return;
        const u = hx[i] + s.ox[i], v = hy[i] + s.oy[i];
        if (u < left || v < top || u > right || v > bottom) return;
        stamp[i] = frame;
        sx[i] = (u - x) * z + W / 2;
        sy[i] = (v - y) * z + midY;
        rad[i] = radius(nodes[i], z);
        visible.push(i);
      }
      function visit(t) {
        if (t.x > right || t.y > bottom || t.x + t.size < left || t.y + t.size < top) return;
        if (z < 0.28 && t.size * z < (W < 600 ? 32 : 25)) add(t.best);
        else if (t.ids) for (const i of t.ids) add(i);
        else for (const child of t.children) visit(child);
      }
      visit(tree);
      if (z < 0.28) for (const i of anchors) if (z >= 0.12 || nodes[i].depth === 0) add(i);
      for (const i of s.moving) add(i);
      for (const i of s.nbr) add(i);
      // Offscreen region anchors can still have their names placed inside the viewport.
      for (const r of s.regions) if (r.depth <= 1 && stamp[r.v] !== frame) {
        const i = r.v;
        sx[i] = (hx[i] + s.ox[i] - x) * z + W / 2;
        sy[i] = (hy[i] + s.oy[i] - y) * z + midY;
        rad[i] = radius(nodes[i], z);
      }
    }
    return { project, visible: i => stamp[i] === frame };
  }
  root.AtlasLOD = { create };
})(window);
