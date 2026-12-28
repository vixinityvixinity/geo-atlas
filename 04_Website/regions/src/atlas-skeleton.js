/* Outline view and study marks.
 *
 * A second drawing of the same map for keeping track of study: region outlines and every concept name
 * typeset where the concept sits, with no dots or links. Each name gets its own box in world units, so names
 * never overlap at any zoom; while a name is too small to read it is drawn as a short bar. Tapping a readable
 * name marks that concept as studied; tapping an area title marks everything in the area. Marks are stored by
 * concept ID on this device.
 */
(function (root) {
  'use strict';
  const KEY = 'tgeo.studied', SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif', SERIF = '"Iowan Old Style", "Palatino Linotype", Georgia, serif';
  const READ = 5.5, MARK = { light: 'rgba(52,168,92,.34)', dark: 'rgba(76,200,120,.42)' }, MARGIN = 0.2;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  // Half width and half height of each concept's own box. Every close pair is split either side by side or
  // one above the other, and both boxes stop at the midline, so no two can overlap.
  function boxes(x, y, n) {
    const W = 30, H = 15, hw = new Float32Array(n).fill(W), hh = new Float32Array(n).fill(H), grid = new Map();
    for (let i = 0; i < n; i++) {
      const a = Math.floor(x[i] / (2 * W)), b = Math.floor(y[i] / (2 * H));
      for (let p = a - 1; p <= a + 1; p++) for (let q = b - 1; q <= b + 1; q++) for (const j of grid.get(p + ',' + q) || []) {
        const dx = Math.abs(x[i] - x[j]), dy = Math.abs(y[i] - y[j]);
        if (dx >= 2 * W || dy >= 2 * H) continue;
        if (dx >= 1.6 * dy) { const h = Math.max(1, dx / 2 - 0.6); hw[i] = Math.min(hw[i], h); hw[j] = Math.min(hw[j], h); }
        else { const h = Math.max(1, dy / 2 - 0.3); hh[i] = Math.min(hh[i], h); hh[j] = Math.min(hh[j], h); }
      }
      const k = a + ',' + b; let cell = grid.get(k); if (!cell) grid.set(k, cell = []); cell.push(i);
    }
    return { hw, hh };
  }

  function create({ world, canvas, nameOf, button: tool }) {
    const S = world.state, stage = canvas.parentElement;
    const layer = document.createElement('canvas'); layer.className = 'skeleton'; layer.setAttribute('aria-hidden', 'true');
    canvas.after(layer);
    const pen = layer.getContext('2d');
    const chip = document.createElement('div'); chip.className = 'study-chip glass'; chip.setAttribute('role', 'status');
    chip.innerHTML = '<span></span><button type="button" hidden>Undo</button>';
    stage.append(chip);
    const [text, undoButton] = chip.children;
    let marks = new Set(), saved = true, on = false, model = null, regions = null, box, fits, kids, done, total, titles = [], drawn = null, lang = '', rest = 0, quietTimer = 0, offTimer = 0, undo = null, noteTimer = 0;
    try { marks = new Set(JSON.parse(localStorage.getItem(KEY)) || []); } catch {}

    function prepare() {
      if (model !== S.model) {
        model = S.model; box = boxes(S.hx, S.hy, S.N); fits = []; drawn = null;
        kids = Array.from({ length: S.N }, () => []);
        model.nodes.forEach((n, i) => { if (n.parent >= 0) kids[n.parent].push(i); });
        total = subtreeSums(() => 1); count();
      }
      if (lang !== S.lang) { lang = S.lang; fits = []; drawn = null; }
    }
    function subtreeSums(value) {
      const out = new Int32Array(S.N), nodes = model.nodes;
      for (let i = 0; i < S.N; i++) { const v = value(i); if (v) for (let p = i, g = 0; p >= 0 && g++ < 80; p = nodes[p].parent) out[p] += v; }
      return out;
    }
    function count() { done = subtreeSums(i => marks.has(model.nodes[i].id) ? 1 : 0); }

    // Lines and size (world units) that make a name fill its box, measured once per name.
    function fit(i) {
      let f = fits[i]; if (f) return f;
      pen.font = '500 100px ' + SANS;
      const words = nameOf(i).split(/(?<=[\s/-])/), widths = words.map(w => pen.measureText(w).width), sum = widths.reduce((a, b) => a + b, 0);
      for (let lines = 1; lines <= Math.min(4, words.length); lines++) {
        const out = [], len = []; let line = '', w = 0;
        words.forEach((word, k) => {
          if (line && out.length < lines - 1 && w + widths[k] / 2 > sum / lines) { out.push(line.trim()); len.push(w); line = ''; w = 0; }
          line += word; w += widths[k];
        });
        out.push(line.trim()); len.push(w);
        const size = Math.min(9, 200 * box.hw[i] / Math.max(...len), 2 * box.hh[i] / (out.length * 1.12));
        if (!f || size > f.size * 1.04) f = { lines: out, len: len.map(v => v / 100), size };
      }
      return fits[i] = f;
    }

    function paint() {
      const o = world.origin(), W = S.W, H = S.H, dpr = Math.min(window.devicePixelRatio || 1, 2), dark = S.dark;
      const ink = dark ? '#dbe6df' : '#26352b', paper = dark ? 'rgba(17,27,27,.9)' : 'rgba(245,244,238,.9)', mark = dark ? MARK.dark : MARK.light;
      const pad = [Math.round(W * MARGIN), Math.round(H * MARGIN)], w = W + 2 * pad[0], h = H + 2 * pad[1];
      // A bitmap with a margin, so a pan or pinch only has to move it.
      if (layer.width !== Math.round(w * dpr) || layer.height !== Math.round(h * dpr)) { layer.width = Math.round(w * dpr); layer.height = Math.round(h * dpr); layer.style.width = w + 'px'; layer.style.height = h + 'px'; }
      pen.setTransform(1, 0, 0, 1, 0, 0); pen.clearRect(0, 0, layer.width, layer.height);
      const z = o.z, ox = o.x + pad[0], oy = o.y + pad[1], phone = W < 600;
      drawn = { x: o.x, y: o.y, z, W, H, dark, pad, sel: S.sel };
      // outlines
      const vx0 = -ox / z, vy0 = -oy / z, vx1 = (w - ox) / z, vy1 = (h - oy) / z;
      pen.setTransform(dpr * z, 0, 0, dpr * z, dpr * ox, dpr * oy); pen.lineJoin = 'round';
      for (const r of S.regions) {
        const b = r.box; if (b[2] < vx0 || b[0] > vx1 || b[3] < vy0 || b[1] > vy1 || (r.depth > 1 && r.size * z < 60)) continue;
        if (!r.outline) { r.outline = new Path2D(); for (const l of r.coarse) { r.outline.moveTo(l[0], l[1]); for (let k = 2; k < l.length; k += 2) r.outline.lineTo(l[k], l[k + 1]); r.outline.closePath(); } }
        const color = S.colors[model.nodes[r.v].branch] || ink;
        if (done[r.v] === total[r.v]) { pen.globalAlpha = 0.6; pen.fillStyle = mark; pen.fill(r.outline, 'evenodd'); }
        pen.globalAlpha = [0.9, 0.65, 0.4][r.depth]; pen.strokeStyle = color; pen.lineWidth = [1.8, 1.2, 0.8][r.depth] / z; pen.stroke(r.outline);
      }
      pen.setTransform(dpr, 0, 0, dpr, 0, 0); pen.textAlign = 'center'; pen.textBaseline = 'middle'; pen.globalAlpha = 1;
      // area titles: a fixed reading size while the heading's own name is still smaller than that
      titles = []; const titled = new Set();
      for (const r of [...S.regions].sort((a, b) => a.depth - b.depth || b.size - a.size)) {
        const i = r.v, size = phone ? [13, 11, 10][r.depth] : [18, 13.5, 11.5][r.depth];
        const x = ox + S.hx[i] * z, y = oy + S.hy[i] * z;
        if ((r.depth && r.size * z < [0, 80, 150][r.depth]) || x < -100 || x > w + 100 || y < -20 || y > h + 20 || fit(i).size * z >= size) continue;
        const label = nameOf(i) + (done[i] ? '  ' + done[i] + '/' + total[i] : '');
        const font = '600 ' + size + 'px ' + SERIF; pen.font = font;
        const tw = pen.measureText(label).width + 10, th = size + 8, rect = { x0: x - tw / 2, y0: y - th / 2, x1: x + tw / 2, y1: y + th / 2, i };
        if (titles.some(t => rect.x0 < t.x1 && rect.x1 > t.x0 && rect.y0 < t.y1 && rect.y1 > t.y0)) continue;
        titles.push(Object.assign(rect, { label, font, x, y })); titled.add(i);
      }
      // every concept name, or its bar
      for (let i = 0; i < S.N; i++) {
        const x = ox + S.hx[i] * z, y = oy + S.hy[i] * z, rx = box.hw[i] * z, ry = box.hh[i] * z;
        if (x + rx < 0 || x - rx > w || y + ry < 0 || y - ry > h || titled.has(i)) continue;
        const f = fit(i), px = f.size * z, lh = px * 1.12, top = y - (f.lines.length - 1) * lh / 2, marked = marks.has(model.nodes[i].id);
        const wide = Math.max(...f.len) * px;
        if (marked) { pen.fillStyle = mark; const mw = Math.max(3, wide + px * 0.6), mh = Math.max(3, f.lines.length * lh + px * 0.2); pen.fillRect(x - mw / 2, y - mh / 2, mw, mh); }
        pen.fillStyle = ink;
        if (px < READ) {
          pen.globalAlpha = 0.3; const bar = Math.max(0.8, px * 0.45);
          f.len.forEach((l, k) => pen.fillRect(x - l * px / 2, top + k * lh - bar / 2, l * px, bar));
        } else {
          pen.font = (model.nodes[i].depth < 2 ? '700 ' : '500 ') + Math.round(px * 4) / 4 + 'px ' + SANS;
          f.lines.forEach((line, k) => pen.fillText(line, x, top + k * lh));
        }
        pen.globalAlpha = 1;
      }
      if (S.sel >= 0) { // the concept opened from Browse or search
        const f = fit(S.sel), px = f.size * z, sw = Math.max(14, Math.max(...f.len) * px + 10), sh = Math.max(14, f.lines.length * px * 1.12 + 8);
        pen.lineWidth = 2; pen.strokeStyle = ink; pen.strokeRect(ox + S.hx[S.sel] * z - sw / 2, oy + S.hy[S.sel] * z - sh / 2, sw, sh);
      }
      for (const t of titles) {
        pen.font = t.font; pen.lineWidth = 5; pen.strokeStyle = paper; pen.strokeText(t.label, t.x, t.y);
        pen.fillStyle = ink; pen.fillText(t.label, t.x, t.y);
      }
    }

    // Move the finished bitmap with the camera; draw again when it would blur, run out, or the view rests.
    function follow() {
      if (!on || !S.model) return;
      prepare();
      const o = world.origin();
      let k = drawn ? o.z / drawn.z : 0;
      const tx = () => o.x - drawn.x * k - drawn.pad[0] * k, ty = () => o.y - drawn.y * k - drawn.pad[1] * k;
      const stale = !drawn || regions !== S.regions || drawn.dark !== S.dark || drawn.sel !== S.sel || drawn.W !== S.W || drawn.H !== S.H || k > 1.35 || k < 0.75 ||
        tx() > 0 || ty() > 0 || tx() + (S.W + 2 * drawn.pad[0]) * k < S.W || ty() + (S.H + 2 * drawn.pad[1]) * k < S.H;
      clearTimeout(rest);
      if (stale) { regions = S.regions; paint(); k = 1; }
      else if (o.x !== drawn.x || o.y !== drawn.y || o.z !== drawn.z) rest = setTimeout(() => { if (on) { paint(); layer.style.transform = place(1); } }, 90);
      const place = s => 'translate3d(' + tx() + 'px,' + ty() + 'px,0) scale(' + s + ')';
      layer.style.transform = place(k);
    }
    function redraw() { drawn = null; follow(); say(); }

    function say(note) {
      if (note === undefined && noteTimer) return;
      text.textContent = note || (done ? done.reduce((s, v, i) => s + (model.nodes[i].parent < 0 ? v : 0), 0).toLocaleString() + ' of ' + S.N.toLocaleString() + ' studied' : '');
      if (!note) undoButton.hidden = true;
      if (!saved) text.textContent += ' · not saved on this device';
    }
    // Returns a function that takes the change back.
    function toggle(list, value) {
      const changed = list.map(i => model.nodes[i].id).filter(id => marks.has(id) !== value);
      const apply = v => {
        for (const id of changed) v ? marks.add(id) : marks.delete(id);
        try { localStorage.setItem(KEY, JSON.stringify([...marks])); saved = true; } catch { saved = false; }
        count(); redraw();
      };
      apply(value);
      return () => apply(!value);
    }
    function subtree(v) { const out = [v]; for (let k = 0; k < out.length; k++) out.push(...kids[out[k]]); return out; }
    function clearNote() { clearTimeout(noteTimer); noteTimer = 0; say(); }
    // A tap in this view. What can be read can be tapped; anything still too small zooms in.
    function tap(p, type) {
      prepare(); clearNote(); undo = null;
      if (!drawn) return;
      const o = world.origin(), slop = type === 'mouse' ? 2 : 9;
      const k = o.z / drawn.z, bx = (p.x - (o.x - (drawn.x + drawn.pad[0]) * k)) / k, by = (p.y - (o.y - (drawn.y + drawn.pad[1]) * k)) / k;
      const title = titles.find(t => bx >= t.x0 - slop && bx <= t.x1 + slop && by >= t.y0 - slop && by <= t.y1 + slop);
      if (title) {
        const list = subtree(title.i), value = done[title.i] < total[title.i];
        undo = toggle(list, value);
        say((value ? 'Marked ' : 'Cleared ') + nameOf(title.i) + ' (' + list.length.toLocaleString() + ')');
        undoButton.hidden = false;
        noteTimer = setTimeout(clearNote, 6000);
        return;
      }
      const titled = new Set(titles.map(t => t.i)), wx = (p.x - o.x) / o.z, wy = (p.y - o.y) / o.z;
      let best = -1, score = 1;
      for (let i = 0; i < S.N; i++) {
        if (titled.has(i)) continue;
        const f = fit(i); if (f.size * o.z < READ) continue;
        const rx = Math.max(...f.len) * f.size / 2 + slop / o.z, ry = f.lines.length * f.size * 0.56 + slop / o.z;
        const s = Math.max(Math.abs(wx - S.hx[i]) / rx, Math.abs(wy - S.hy[i]) / ry);
        if (s <= score) { score = s; best = i; }
      }
      if (best >= 0) undo = toggle([best], !marks.has(model.nodes[best].id));
      else if (o.z < 2) world.zoomAt(2, p.x, p.y);
    }
    undoButton.addEventListener('click', () => { undo?.(); undo = null; clearNote(); });

    function set(value) {
      if (on === value) return;
      on = value; tool.setAttribute('aria-pressed', String(on));
      clearTimeout(quietTimer); clearTimeout(offTimer); clearTimeout(rest);
      stage.classList.add('turning'); offTimer = setTimeout(() => stage.classList.remove('turning'), 320);
      S.outline = on ? api : null; S.hover = -1; document.getElementById('tip').hidden = true;
      if (on) {
        redraw();
        stage.classList.add('outlined');
        quietTimer = setTimeout(() => { S.quiet = true; }, 320); // the covered map stops drawing once it has faded
      } else {
        stage.classList.remove('outlined'); clearNote();
        S.quiet = false; S.inked = ''; S.labelKey = '';
      }
      world.invalidate();
    }
    const api = {
      follow, tap, set, get on() { return on; }, get marked() { return marks; },
      // A second quick tap zooms: take back what the first one marked.
      takeBack() { undo?.(); undo = null; clearNote(); },
    };
    tool.addEventListener('click', () => set(!on));
    return api;
  }
  root.AtlasSkeleton = { create, boxes };
})(globalThis);
