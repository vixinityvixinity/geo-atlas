'use strict';
// Run outside timed sweeps. Read back the actual instanced buffers on an
// unselected map so every endpoint and strength bin is checked after upload.
module.exports = () => {
  const w = __atlas.world, s = w.state, { nodes, edges } = s.model;
  const gl = s.gpu.layer.getContext('webgl2'), draw = gl.drawArraysInstanced;
  const previous = s.showLinks, home = { ...w.camera }, lines = {};
  const headings = nodes.filter(n => n.depth <= 1 && n.parent >= 0).length;
  let overview = true, farCount = 0, compact = false;
  try {
    gl.drawArraysInstanced = function (...args) {
      const p = gl.getParameter(gl.CURRENT_PROGRAM);
      if (gl.getUniform(p, gl.getUniformLocation(p, 'mode')) === 0) {
        const key = gl.getParameter(gl.BLEND_EQUATION_RGB) === gl.MAX ? 'links' : 'tree';
        if (overview) {
          if (key === 'tree') farCount = args[3];
          else {
            if (args[3] !== edges.length) throw Error('Missing overview relationships');
            compact = !!gl.getParameter(gl.DRAW_FRAMEBUFFER_BINDING);
          }
          return draw.apply(this, args);
        }
        if (gl.getParameter(gl.DRAW_FRAMEBUFFER_BINDING)) throw Error('Detail resolution changed');
        const buffer = gl.getVertexAttrib(0, gl.VERTEX_ATTRIB_ARRAY_BUFFER_BINDING);
        gl.bindBuffer(gl.COPY_READ_BUFFER, buffer);
        const size = gl.getBufferParameter(gl.COPY_READ_BUFFER, gl.BUFFER_SIZE);
        if (size !== args[3] * 16) throw Error('Unexpected line stride');
        lines[key] = new Uint8Array(size);
        gl.getBufferSubData(gl.COPY_READ_BUFFER, 0, lines[key]);
      }
      return draw.apply(this, args);
    };
    w.setShowLinks(true);
    w.flyTo({ ...home, z: .1 }, { instant: true });
    w.metrics(); // force the draw before restoring the hook
    if (farCount !== headings || compact !== (edges.length >= 20000 && s.DPR > 1)) {
      throw Error('Incorrect overview line pass');
    }
    overview = false;
    w.flyTo({ ...home, z: .35 }, { instant: true });
    w.metrics();
  } finally {
    gl.drawArraysInstanced = draw;
    gl.bindBuffer(gl.COPY_READ_BUFFER, null);
    w.setShowLinks(previous);
    w.flyTo(home, { instant: true });
  }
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
  return { tree: count, farCount, compact, links: edges.length, bytes: lines.links.length + lines.tree.length };
};
