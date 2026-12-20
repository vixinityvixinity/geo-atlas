'use strict';
// Run outside timed sweeps. Read back the actual instanced buffers on an
// unselected map so every endpoint and strength bin is checked after upload.
module.exports = () => {
  const w = __atlas.world, s = w.state, { nodes, edges } = s.model;
  const gl = s.gpu.layer.getContext('webgl2'), draw = gl.drawArraysInstanced;
  const previous = s.showLinks, home = { ...w.camera }, lines = {};
  if (!previous) throw Error('WebGL relationships must start enabled');
  const hierarchy = nodes.filter(n => n.parent >= 0).length;
  let compact = false, batches, dots, farCount;
  function read(stride, count) {
    const buffer = gl.getVertexAttrib(0, gl.VERTEX_ATTRIB_ARRAY_BUFFER_BINDING);
    gl.bindBuffer(gl.COPY_READ_BUFFER, buffer);
    const size = gl.getBufferParameter(gl.COPY_READ_BUFFER, gl.BUFFER_SIZE);
    if (size !== count * stride) throw Error('Unexpected instance buffer size');
    const bytes = new Uint8Array(size);
    gl.getBufferSubData(gl.COPY_READ_BUFFER, 0, bytes);
    return bytes;
  }
  try {
    gl.drawArraysInstanced = function (...args) {
      const p = gl.getParameter(gl.CURRENT_PROGRAM);
      const mode = gl.getUniform(p, gl.getUniformLocation(p, 'mode'));
      if (mode === 0 || mode === 3) {
        const key = mode === 3 ? 'dots' : batches.links ? 'tree' : 'links';
        if (batches[key] || !(gl.getUniform(p, gl.getUniformLocation(p, 'opacity')) > 0))
          throw Error('Invalid draw for ' + key);
        batches[key] = args[3];
        const low = !!gl.getParameter(gl.DRAW_FRAMEBUFFER_BINDING);
        if (low !== (mode === 0 && compact)) throw Error('Incorrect batch resolution');
        if (mode === 3) dots ||= read(12, args[3]);
        else lines[key] ||= read(16, args[3]);
      }
      return draw.apply(this, args);
    };
    for (const z of [s.fitZ, .1, .2, .26, .28, .35, 1.65]) {
      batches = {};
      compact = z < .26 && s.DPR > 1 && Math.max(nodes.length, edges.length) >= 20000;
      w.flyTo({ ...home, z }, { instant: true });
      w.metrics();
      if (batches.dots !== nodes.length || batches.tree !== hierarchy || batches.links !== edges.length)
        throw Error('Partial graph at zoom ' + z + ': ' + JSON.stringify(batches));
      if (z === .1) farCount = batches.tree;
    }
  } finally {
    gl.drawArraysInstanced = draw;
    gl.bindBuffer(gl.COPY_READ_BUFFER, null);
    w.setShowLinks(previous);
    w.flyTo(home, { instant: true });
  }
  const attrs = new Float32Array(dots.buffer);
  nodes.forEach((n, i) => {
    const k = i * 12 + 8;
    if (attrs[i*3] !== Math.fround(n.depth ? n.imp : -1) || attrs[i*3+1] !== +(n.status === 'proposed') ||
        dots[k+3] !== 255 || (dots[k]*65536 + dots[k+1]*256 + dots[k+2]) !== parseInt(s.tint[i].slice(1),16))
      throw Error('Incorrect node instance ' + i);
  });
  function check(bytes, i, a, b, fine, width, dash, alpha) {
    const ends = new Float32Array(bytes.buffer, i * 16, 2), k = i * 16 + 12;
    if (ends[0] !== a || ends[1] !== b || bytes[k] !== fine || bytes[k+1] !== width ||
        bytes[k+2] !== dash || bytes[k+3] !== alpha) throw Error('Incorrect line ' + i);
  }
  let count = 0;
  for (const fine of [false,true]) nodes.forEach(({ parent, depth }, i) => {
    if (parent >= 0 && (depth > 1) === fine) check(lines.tree, count++, i, parent, +fine, 0, 0, fine ? 80 : 120);
  });
  edges.forEach(({ a, b, w }, i) => {
    const [width, alpha] = w == null ? [7,16] : w < .4 ? [8,20] : w < .7 ? [11,28] : [15,40];
    check(lines.links, i, a, b, 0, width, 8, alpha);
  });
  if (lines.links.length !== edges.length * 16 || lines.tree.length !== count * 16 ||
      gl.getError() !== gl.NO_ERROR) throw Error('Invalid line buffers');
  return { tree: count, farCount, nodes: nodes.length, links: edges.length,
    nodeBytes: dots.length, bytes: lines.links.length + lines.tree.length };
};
