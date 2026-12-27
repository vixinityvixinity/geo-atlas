/* WebGL2 overlay. The original map owns input, contours, collision boxes and
 * typography. Link endpoints reference a position texture by model index. */
(function (root) {
  'use strict';
  const vertex = `#version 300 es
    layout(location=0) in vec4 box;
    layout(location=1) in vec4 color;
    layout(location=2) in vec4 extra;
    uniform vec2 screen, origin;
    uniform vec3 camera;
    uniform float aa;
    uniform highp sampler2D positions;
    uniform int mode;
    uniform float opacity;
    out vec4 tint;
    out vec2 local;
    flat out vec4 params;
    vec2 point(int i) {
      vec2 p = texelFetch(positions, ivec2(i % 1024, i / 1024), 0).xy;
      return (p - camera.xy) * camera.z + origin;
    }
    void main() {
      vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1);
      tint = vec4(color.rgb, color.a * opacity);
      params = extra;
      vec2 p;
      if (mode == 0) {
        vec2 a = point(int(box.x)), b = point(int(box.y)), d = b - a;
        if (any(lessThan(max(a,b),vec2(-3))) || any(greaterThan(min(a,b),screen+3.))) {
          gl_Position = vec4(2,2,0,1); return;
        }
        // Static lines carry style in bytes. Selected lines retain the
        // original floating-point strength with extra.w == 0.
        vec2 style = box.zw;
        if (extra.w > 0.) {
          style = vec2(extra.y * .1, extra.z);
          tint.a = extra.w * .01 * opacity;
        }
        float width = style.x == 0. ? clamp(camera.z,.5,1.1) : style.x;
        float len = max(.001,length(d));
        local = vec2(corner.x * len, (corner.y-.5)*(width+aa));
        p = mix(a,b,corner.x) + vec2(-d.y,d.x) * (local.y/len);
        params = vec4(width*.5,style.y,0,0);
      } else if (mode == 3) {
        // One immutable instance per model index. The position texture also
        // tracks displaced nodes. Keep subpixel dots above the sampling floor.
        float z = camera.z;
        float size = box.x < 0. ? 5.4 : 2.2 + box.x * (3. + min(2.,z));
        float r = max(.65 * aa, min(size * clamp(.46+.56*z,.5,1.25),11.8*z));
        local = (corner * 2. - 1.) * (r + .5 * aa);
        p = point(gl_InstanceID) + local;
        params = vec4(r,box.y > 0. && z > .42 ? clamp(1.3*z,.9,1.6) : 0.,0,0);
      } else if (mode == 1) {
        local = (corner * 2. - 1.) * (box.z + 1.);
        p = box.xy + local;
        params = vec4(box.zw,0,0);
      } else {
        p = box.xy + corner * box.zw;
        local = extra.xy + corner * extra.zw;
      }
      gl_Position = vec4((p / screen * 2. - 1.) * vec2(1,-1),0,1);
    }`;
  const fragment = `#version 300 es
    precision highp float;
    uniform highp int mode;
    uniform sampler2D atlas;
    uniform vec3 paper;
    uniform float aa;
    in vec4 tint;
    in vec2 local;
    flat in vec4 params;
    out vec4 pixel;
    void main() {
      float coverage;
      vec3 rgb = tint.rgb;
      if (mode == 0) {
        if (params.y > 0. && mod(local.x,params.y) >= params.y-4.) discard;
        coverage = clamp(.5 + (params.x-abs(local.y))/aa, 0., 1.);
      } else if (mode == 1 || mode == 3) {
        float dist = params.x - length(local);
        coverage = clamp(.5 + dist/aa,0.,1.);
        if (params.y > 0.) rgb = mix(rgb,paper,clamp(.5+(dist-params.y)/aa,0.,1.));
        if (params.y < 0.) coverage *= clamp(.5-(dist+params.y)/aa,0.,1.);
      } else {
        // Dilate the shaped alpha mask for a paper halo. Rasterizing the
        // outline of each glyph on the CPU stalls a first zoom into detail.
        // Every read is clamped inside this label's own tile, inset half a
        // texel so bilinear filtering never blends in a neighbouring tile.
        vec2 texel = 1. / vec2(textureSize(atlas, 0));
        vec2 lo = params.xy + .5 * texel, hi = params.xy + params.zw - .5 * texel;
        float glyph = texture(atlas, clamp(local, lo, hi)).a;
        vec2 stepUV = 1.5 * texel / aa;
        float outline = glyph;
        for (int i=0; i<8; i++) {
          float angle = float(i) * .78539816;
          vec2 offset = vec2(cos(angle),sin(angle)) * stepUV;
          outline = max(outline,texture(atlas,clamp(local+offset,lo,hi)).a);
          outline = max(outline,texture(atlas,clamp(local+offset*.5,lo,hi)).a);
        }
        float halo = outline * .86 * (1.-glyph);
        pixel = vec4(tint.rgb*glyph + paper*halo, glyph+halo) * tint.a;
        return;
      }
      float alpha = tint.a * coverage;
      pixel = vec4(rgb * alpha, alpha);
    }`;

  function create(canvas, s, fallback) {
    const layer = document.createElement('canvas');
    layer.setAttribute('aria-hidden', 'true');
    layer.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none';
    const gl = layer.getContext('webgl2', { antialias: false, depth: false, premultipliedAlpha: true });
    if (!gl) return null;
    // Software rasterizers (SwiftShader, llvmpipe) run on the CPU and lose flick inertia; use Canvas there unless ?gpu=1 forces WebGL.
    let forced = false;
    try { forced = new URLSearchParams(location.search).get('gpu') === '1'; } catch {}
    if (!forced) {
      const info = gl.getExtension('WEBGL_debug_renderer_info');
      const name = String(info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : '') + ' ' + String(gl.getParameter(gl.RENDERER));
      if (/swiftshader|llvmpipe|softpipe|software|basic render/i.test(name)) {
        gl.getExtension('WEBGL_lose_context')?.loseContext();
        return null;
      }
    }
    const program = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, src);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const loc = name => gl.getUniformLocation(program, name);
    const mode = loc('mode'), opacity = loc('opacity'), screen = loc('screen'), camera = loc('camera');
    const origin = loc('origin'), aa = loc('aa'), paper = loc('paper');
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const rgba = new Map();
    function rgb(hex) {
      if (!rgba.has(hex)) {
        const n = parseInt(hex.slice(1), 16);
        rgba.set(hex, [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]);
      }
      return rgba.get(hex);
    }
    function batch(type, fixed = false) {
      const vao = gl.createVertexArray(), buffer = gl.createBuffer();
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      function attribute(k, size, format, normalized, stride, offset) {
        gl.enableVertexAttribArray(k);
        gl.vertexAttribPointer(k, size, format, normalized, stride, offset);
        gl.vertexAttribDivisor(k, 1);
      }
      const stride = type === 3 ? 12 : fixed ? 16 : 48;
      if (type === 3) {
        attribute(0, 2, gl.FLOAT, false, stride, 0);
        attribute(1, 4, gl.UNSIGNED_BYTE, true, stride, 8);
      } else if (fixed) {
        // Preserve both full indices above 65,535. Color and the four style
        // values fit into the other eight bytes of the same instance.
        attribute(0, 2, gl.FLOAT, false, 16, 0);
        attribute(1, 4, gl.UNSIGNED_BYTE, true, 16, 8);
        attribute(2, 4, gl.UNSIGNED_BYTE, false, 16, 12);
      } else {
        for (let k = 0; k < 3; k++) attribute(k, 4, gl.FLOAT, false, 48, k * 16);
      }
      let data = fixed ? null : new Float32Array(12 * 256), bytes, used = 0, count = 0;
      function reserve(instances) {
        data = new Float32Array(instances * stride / 4);
        bytes = new Uint8Array(data.buffer);
      }
      function instance(a, b, color) {
        data[used] = a; data[used + 1] = b;
        const offset = used * 4 + 8;
        for (let k = 0; k < 3; k++) bytes[offset + k] = Math.round(color[k] * 255);
        bytes[offset + 3] = 255;
        used += 3;
      }
      function line(from, to, width, dash, color, alpha, fine = 0) {
        instance(from, to, color);
        const offset = used++ * 4;
        bytes[offset] = fine;
        bytes[offset + 1] = Math.round(width * 10);
        bytes[offset + 2] = dash;
        bytes[offset + 3] = Math.round(alpha * 100);
      }
      function add(x,y,w,h,c,a,u=0,v=0,r=0,b=0) {
        if (used === data.length) {
          const old = data;
          data = new Float32Array(used * 2);
          data.set(old);
        }
        data[used++] = x; data[used++] = y; data[used++] = w; data[used++] = h;
        data[used++] = c[0]; data[used++] = c[1]; data[used++] = c[2]; data[used++] = a;
        data[used++] = u; data[used++] = v; data[used++] = r; data[used++] = b;
      }
      function upload() {
        count = used * 4 / stride;
        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
        if (fixed) {
          if (count) gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW, 0, used * 4);
          else gl.bufferData(gl.ARRAY_BUFFER, 0, gl.STATIC_DRAW);
          data = bytes = null;
        } else if (count) gl.bufferData(gl.ARRAY_BUFFER, data, gl.STREAM_DRAW, 0, used);
        used = 0;
      }
      function draw(alpha = 1) {
        if (!count) return;
        gl.uniform1i(mode, type);
        gl.uniform1f(opacity, alpha);
        gl.bindVertexArray(vao);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
      }
      return fixed ? { reserve, line, instance, upload, draw } : { add, draw, flush() { upload(); draw(); } };
    }
    function texture(unit, name, filter) {
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.uniform1i(loc(name), unit);
      for (const p of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, p, filter);
    }
    texture(0, 'positions', gl.NEAREST);
    texture(1, 'atlas', gl.LINEAR);
    let edge = 1024;
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,edge,edge,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    const tree = batch(0, true), links = batch(0, true), selected = batch(0), nodes = batch(1), names = batch(2);
    const dots = batch(3, true);
    let palette, coords, linksReady, displaced = new Set();
    function install() {
      palette = s.tint;
      coords = new Float32Array(Math.ceil(s.N / 1024) * 2048);
      displaced.clear();
      tree.reserve(s.N);
      dots.reserve(s.N);
      s.model.nodes.forEach((n,i) => {
        coords[i*2] = s.hx[i]; coords[i*2+1] = s.hy[i];
        dots.instance(n.depth ? n.imp : -1, +(n.status === 'proposed'), rgb(s.tint[i]));
        if (n.parent >= 0 && n.depth <= 1) {
          tree.line(i,n.parent,0,0,rgb(s.colors[n.branch]),1.2);
        }
      });
      s.model.nodes.forEach((n,i) => {
        if (n.parent >= 0 && n.depth > 1) tree.line(i,n.parent,0,0,rgb(s.colors[n.branch]),.8,1);
      });
      gl.activeTexture(gl.TEXTURE0);
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RG32F,1024,coords.length/2048,0,gl.RG,gl.FLOAT,coords);
      tree.upload();
      dots.upload();
      linksReady = false;
    }
    function installLinks() {
      const color = rgb(s.dark ? '#b9cfc2' : '#3f5f4e');
      links.reserve(s.model.edges.length);
      for (const e of s.model.edges) {
        const bin = e.w == null ? 0 : e.w < .4 ? 1 : e.w < .7 ? 2 : 3;
        links.line(e.a,e.b,[.7,.8,1.1,1.5][bin],8,color,[.16,.2,.28,.4][bin]);
      }
      links.upload();
      linksReady = true;
    }
    function move() {
      if (!s.moving.size && !displaced.size) return;
      for (const i of s.moving) displaced.add(i);
      const rows = new Set();
      for (const i of displaced) {
        coords[2*i] = s.hx[i] + s.ox[i];
        coords[2*i+1] = s.hy[i] + s.oy[i];
        rows.add(i >> 10);
      }
      displaced = new Set(s.moving);
      gl.activeTexture(gl.TEXTURE0);
      for (const y of rows) gl.texSubImage2D(gl.TEXTURE_2D,0,0,y,1024,1,gl.RG,gl.FLOAT,coords,y*2048);
    }
    // Rasterize dense crossings at CSS resolution. Selection, nodes and text
    // stay at device scale, including the smallest overview dots.
    let surface, colorBuffer, width, height;
    function strokeLinks(z, dim) {
      // Cap the contribution of all overlapping links before drawing dots.
      gl.blendEquation(gl.MAX);
      if (s.showLinks) {
        if (!linksReady) installLinks();
        links.draw((dim ? .4 : 1) * Math.min(1,.4+.6*z));
      }
      tree.draw(Math.min(.3,.08+.2*z) * (dim ? .45 : 1));
      gl.blendEquation(gl.FUNC_ADD);
    }
    // A pan at a fixed zoom moves every line by the same amount. Draw the lines once
    // for the screen plus a margin, then copy the visible part, aligned to device
    // pixels so nothing softens. Zooming and dragged concepts take the direct path.
    const strip = { size: 1.5, key: '' };
    let lastZ = 0;
    function panLinks(midY, z, dim) {
      if (strip.failed || !s.inMotion || z !== lastZ || s.moving.size) return false;
      const { W, H, DPR: d, cam } = s, LW = layer.width, LH = layer.height;
      const w = Math.ceil(LW * strip.size), h = Math.ceil(LH * strip.size);
      const key = [z, w, h, d, dim, s.showLinks].join('|');
      // Offset of the screen inside the strip, in device pixels from its top left.
      const at = () => [Math.round(((cam.x - strip.x) * z - (W / 2 + s.left / 2)) * d + w / 2), Math.round(((cam.y - strip.y) * z - midY) * d + h / 2)];
      let [left, top] = strip.key === key ? at() : [-1, -1];
      if (left < 0 || top < 0 || left + LW > w || top + LH > h) {
        strip.target ||= gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER, strip.target);
        if (strip.w !== w || strip.h !== h) {
          strip.buffer ||= gl.createRenderbuffer();
          gl.bindRenderbuffer(gl.RENDERBUFFER, strip.buffer);
          gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, w, h);
          gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, strip.buffer);
          if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
            strip.failed = true;
            gl.bindFramebuffer(gl.FRAMEBUFFER, null);
            return false;
          }
          strip.w = w; strip.h = h;
        }
        // Keep most of the margin on the side the camera is heading for.
        const lead = (from, to, size) => { const v = (to - from) * z; return strip.key === key ? Math.sign(v) * Math.min(Math.abs(v), size * .15) / z : 0; };
        const centerY = cam.y + (H / 2 - midY) / z;
        const x = cam.x + lead(strip.camX, cam.x, W), y = centerY + lead(strip.camY, cam.y, H);
        Object.assign(strip, { key, x, y, camX: cam.x, camY: cam.y });
        gl.viewport(0, 0, w, h);
        gl.clear(gl.COLOR_BUFFER_BIT);
        gl.uniform2f(screen, w / d, h / d);
        gl.uniform2f(origin, w / 2 / d, h / 2 / d);
        gl.uniform3f(camera, x, y, z);
        strokeLinks(z, dim);
        gl.uniform2f(screen, W, H);
        gl.uniform2f(origin, W / 2 + s.left / 2, midY);
        gl.uniform3f(camera, cam.x, cam.y, z);
        gl.viewport(0, 0, LW, LH);
        [left, top] = at();
      }
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, strip.target);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null);
      const bottom = h - top - LH;
      gl.blitFramebuffer(left, bottom, left + LW, bottom + LH, 0, 0, LW, LH, gl.COLOR_BUFFER_BIT, gl.NEAREST);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
      return true;
    }
    function drawLinks(midY, z, dim) {
      const compact = z < .26 && s.DPR > 1 && (s.N >= 20000 || s.model.edges.length >= 20000);
      if (compact) {
        surface ||= gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER, surface);
        if (width !== Math.ceil(s.W) || height !== Math.ceil(s.H)) {
          width = Math.ceil(s.W); height = Math.ceil(s.H);
          colorBuffer ||= gl.createRenderbuffer();
          gl.bindRenderbuffer(gl.RENDERBUFFER, colorBuffer);
          gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, width, height);
          gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, colorBuffer);
          if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
            throw Error('Incomplete relationship surface');
          }
        }
        gl.viewport(0,0,width,height);
        gl.uniform1f(aa,1);
        gl.clear(gl.COLOR_BUFFER_BIT);
      }
      if (compact || !panLinks(midY, z, dim)) strokeLinks(z, dim);
      lastZ = z;
      if (compact) {
        gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,null);
        gl.blitFramebuffer(0,0,width,height,0,0,layer.width,layer.height,
          gl.COLOR_BUFFER_BIT,gl.LINEAR);
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER,null);
        gl.viewport(0,0,layer.width,layer.height);
        gl.uniform1f(aa,1/s.DPR);
      }
    }
    let uploads = 0;
    function draw(midY, bg, ink) {
      uploads = 0;
      if (layer.width !== canvas.width || layer.height !== canvas.height) {
        layer.width = canvas.width; layer.height = canvas.height;
        gl.viewport(0,0,layer.width,layer.height);
      }
      if (palette !== s.tint) { install(); strip.key = ''; }
      move();
      const { x,y,z } = s.cam, dim = s.sel >= 0;
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform2f(screen,s.W,s.H);
      gl.uniform2f(origin,s.W/2+s.left/2,midY);
      gl.uniform3f(camera,x,y,z);
      gl.uniform3fv(paper,rgb(bg));
      gl.uniform1f(aa,1/s.DPR);
      drawLinks(midY, z, dim);
      for (const e of s.nbrEdges) {
        const rel = e.kind === 'rel' && s.model.edges[e.k], w = rel?.w || 0;
        selected.add(e.a,e.b,rel ? 1+1.2*w : 1.5,rel && rel.kind !== 'verified' ? 9 : 0,
          rgb(rel ? ink : s.colors[s.model.nodes[s.sel].branch]),rel ? .5+.35*w : .8);
      }
      selected.flush();
      dots.draw((dim ? .38 : 1) * Math.min(1,.65+z*2));
      for (const i of s.nbr) {
        if (!s.lod.visible(i)) continue;
        const ring = s.model.nodes[i].status === 'proposed' ? Math.max(.9,Math.min(1.6,1.3*z)) : 0;
        const r = Math.max(2,s.rad[i]) + (i === s.sel ? 1.5 : .5);
        nodes.add(s.sx[i],s.sy[i],r,ring,rgb(s.tint[i]),1);
        if (i === s.sel) nodes.add(s.sx[i],s.sy[i],r+4.25,-1.5,rgb(ink),1);
      }
      nodes.flush();
      gl.activeTexture(gl.TEXTURE1);
    }

    // Cache whole shaped lines as blocks, including Thai marks.
    // Flush pending quads before reusing any texels on shelf overflow.
    const cache = new Map(), scratch = document.createElement('canvas');
    // CPU raster here avoids a GPU readback when transferring a new glyph block.
    const ctx = scratch.getContext('2d', { willReadFrequently: true });
    let x = 0, y = 0, row = 0;
    function label(l, rect, alpha, color, deadline) {
      const d = s.DPR, pad = 5;
      const key = [d,l.font,l.lh,l.al,...l.lines].join('\n');
      let tile = cache.get(key);
      if (!tile) {
        // A camera step can expose many new names together. Always advance
        // the queue, but keep cached labels drawing when the slice is spent.
        if (deadline && uploads >= 4 && performance.now() >= deadline) return false;
        uploads++;
        // A transparent gutter around every tile keeps neighbours apart.
        const g = 2, w = Math.ceil((l.w + 2*pad)*d) + 2*g, h = Math.ceil((l.h + 2*pad)*d) + 2*g;
        if (w > 2048 || h > 2048) throw Error('Label exceeds atlas size');
        if (x+w > edge) { x = 0; y += row; row = 0; }
        if (w > edge || y+h > edge) {
          names.flush();
          cache.clear();
          x = y = row = 0;
          if (edge < 2048) {
            edge = 2048;
            gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,edge,edge,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
          }
        }
        if (scratch.width < w) scratch.width = Math.max(w, 512);
        if (scratch.height < h) scratch.height = Math.max(h, 256);
        ctx.resetTransform();
        ctx.clearRect(0,0,w,h);
        ctx.setTransform(d,0,0,d,pad*d+g,pad*d+g);
        ctx.font = l.font; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
        ctx.textAlign = ['left','center','right'][l.al];
        const tx = [1,l.w/2,l.w-1][l.al];
        l.lines.forEach((line,k) => ctx.fillText(line,tx,(k+.5)*l.lh));
        // Upload straight from the raster canvas: no ImageData copy, and no
        // unpremultiply/premultiply round trip on the alpha edges.
        gl.texSubImage2D(gl.TEXTURE_2D,0,x,y,w,h,gl.RGBA,gl.UNSIGNED_BYTE,scratch);
        tile = { x,y,w,h };
        cache.set(key,tile);
        x += w; row = Math.max(row,h);
      }
      const g = 2, iw = tile.w - 2*g, ih = tile.h - 2*g;
      names.add(Math.round((rect.x0-pad)*d)/d,Math.round((rect.y0-pad)*d)/d,iw/d,ih/d,
        rgb(color),alpha,(tile.x+g)/edge,(tile.y+g)/edge,iw/edge,ih/edge);
      return true;
    }
    canvas.after(layer);
    layer.addEventListener('webglcontextlost', fallback);
    return { draw, label, finish: names.flush, remove: () => layer.remove(), layer };
  }
  root.AtlasGPU = { create };
})(window);
