/* Outline view and study marks.
 *
 * The same map in another style: region outlines and every concept name, with no dots or links. Names the
 * normal map is showing keep exactly its placement, so switching views does not move them. The normal map
 * only names what fits comfortably; the rest are added here beside their own points, sized to the room
 * around them, and drawn as a short bar while too small to read.
 *
 * Marking: pick a state, then tap a name, tap an area name, or circle a group (the Pencil circles at once;
 * fingers and mouse after pressing Circle). Label mode puts the reader's own words on the map.
 */
(function (root) {
  'use strict';
  const SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
  const READ = 5.5, MARGIN = 0.2, NAMES = ['', 'Studied', 'Partly done', 'Planned'];
  const COLORS = { light: ['', 'rgba(52,168,92,.36)', 'rgba(233,160,32,.5)', '#2f6fd6'], dark: ['', 'rgba(76,200,120,.45)', 'rgba(240,176,60,.55)', '#8cc0ff'] };
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  // Room around each concept, in world units: every close pair is split side by side or one above the other.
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
  const inside = (poly, x, y) => { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [ax, ay] = poly[i], [bx, by] = poly[j]; if ((ay > y) !== (by > y) && x < (bx - ax) * (y - ay) / (by - ay) + ax) c = !c; } return c; };

  function create({ world, canvas, nameOf, button: tool, ink }) {
    const S = world.state, stage = canvas.parentElement, study = root.AtlasStudy.open(root.localStorage);
    const layer = document.createElement('canvas'); layer.className = 'skeleton'; layer.setAttribute('aria-hidden', 'true');
    canvas.after(layer);
    const pen = layer.getContext('2d');
    const loop = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); loop.setAttribute('class', 'lasso'); loop.setAttribute('aria-hidden', 'true');
    loop.append(document.createElementNS(loop.namespaceURI, 'path'));
    const bar = document.createElement('div'); bar.className = 'study-bar';
    bar.innerHTML = '<div class="study-note glass" role="status"><span></span><button type="button" data-do="undo" hidden>Undo</button></div>'
      + '<div class="study-menu glass" hidden><button type="button" data-do="backup">Save a backup</button><button type="button" data-do="restore">Load a backup…</button><button type="button" data-do="clear">Clear all marks</button><p>Marks, labels and pen notes are kept on this device only.</p><input type="file" accept=".json,application/json" hidden></div>'
      + '<div class="study-tools glass" role="toolbar" aria-label="Study marking">'
      + [1, 2, 3].map(s => `<button type="button" data-state="${s}" aria-pressed="${s === 1}"><i class="swatch s${s}" aria-hidden="true"></i>${NAMES[s].replace(' done', '')}</button>`).join('')
      + '<span class="rule" aria-hidden="true"></span><button type="button" data-do="circle" aria-pressed="false">Circle</button><button type="button" data-do="label" aria-pressed="false">Label</button><button type="button" data-do="more" aria-label="More" aria-expanded="false">•••</button></div>';
    stage.append(loop, bar);
    const [note, menu, tools] = bar.children, text = note.firstChild, undoButton = note.lastChild, file = menu.querySelector('input');

    let on = false, model = null, size, fits, order, kids, total, sums, drawn = null, lang = '', rest = 0, offTimer = 0, undo = null, noteTimer = 0,
      brush = 1, mode = '', hits = [], editor = null, draw = null;

    function prepare() {
      if (model !== S.model) {
        model = S.model; size = boxes(S.hx, S.hy, S.N); fits = []; drawn = null;
        kids = Array.from({ length: S.N }, () => []);
        model.nodes.forEach((n, i) => { if (n.parent >= 0) kids[n.parent].push(i); });
        order = [...Array(S.N).keys()].sort((a, b) => model.nodes[b].imp - model.nodes[a].imp || a - b);
        total = subtreeSums(() => 1); count();
      }
      if (lang !== S.lang) { lang = S.lang; fits = []; drawn = null; }
    }
    function subtreeSums(value) {
      const out = new Int32Array(S.N), nodes = model.nodes;
      for (let i = 0; i < S.N; i++) { const v = value(i); if (v) for (let p = i, g = 0; p >= 0 && g++ < 80; p = nodes[p].parent) out[p] += v; }
      return out;
    }
    const stateOf = i => study.state(model.nodes[i].id);
    function count() { sums = [null, 1, 2, 3].map(s => s && subtreeSums(i => stateOf(i) === s ? 1 : 0)); }
    const overall = s => sums[s].reduce((n, v, i) => n + (model.nodes[i].parent < 0 ? v : 0), 0);

    // Lines and size (world units) that make a name fill its room, measured once per name.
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
        const s = Math.min(9, 200 * size.hw[i] / Math.max(...len), 2 * size.hh[i] / (out.length * 1.12));
        if (!f || s > f.size * 1.04) f = { lines: out, len: len.map(v => v / 100), size: s };
      }
      return fits[i] = f;
    }

    function fill(state, x, y, w, h) {
      const color = (S.dark ? COLORS.dark : COLORS.light)[state];
      if (state === 3) { pen.strokeStyle = color; pen.lineWidth = 1.4; pen.setLineDash([4, 3]); pen.strokeRect(x, y, w, h); pen.setLineDash([]); return; }
      pen.fillStyle = color;
      if (state === 2) { pen.fillRect(x, y + h * 0.55, w, h * 0.45); pen.globalAlpha = 0.45; pen.fillRect(x, y, w, h * 0.55); pen.globalAlpha = 1; } else pen.fillRect(x, y, w, h);
    }

    function paint() {
      const o = world.origin(), W = S.W, H = S.H, dpr = Math.min(window.devicePixelRatio || 1, 2), dark = S.dark;
      const inkColor = dark ? '#dbe6df' : '#26352b', paper = dark ? 'rgba(17,27,27,.9)' : 'rgba(245,244,238,.9)';
      const pad = [Math.round(W * MARGIN), Math.round(H * MARGIN)], w = W + 2 * pad[0], h = H + 2 * pad[1];
      // A bitmap with a margin, so a pan or pinch only has to move it.
      if (layer.width !== Math.round(w * dpr) || layer.height !== Math.round(h * dpr)) { layer.width = Math.round(w * dpr); layer.height = Math.round(h * dpr); layer.style.width = w + 'px'; layer.style.height = h + 'px'; }
      pen.setTransform(1, 0, 0, 1, 0, 0); pen.clearRect(0, 0, layer.width, layer.height);
      const z = o.z, ox = o.x + pad[0], oy = o.y + pad[1];
      drawn = { x: o.x, y: o.y, z, W, H, dark, pad, sel: S.sel, placed: S.labelAt, regions: S.regions };
      // outlines
      const vx0 = -ox / z, vy0 = -oy / z, vx1 = (w - ox) / z, vy1 = (h - oy) / z;
      pen.setTransform(dpr * z, 0, 0, dpr * z, dpr * ox, dpr * oy); pen.lineJoin = 'round';
      for (const r of S.regions) {
        const b = r.box; if (b[2] < vx0 || b[0] > vx1 || b[3] < vy0 || b[1] > vy1 || (r.depth > 1 && r.size * z < 60)) continue;
        if (!r.outline) { r.outline = new Path2D(); for (const l of r.coarse) { r.outline.moveTo(l[0], l[1]); for (let k = 2; k < l.length; k += 2) r.outline.lineTo(l[k], l[k + 1]); r.outline.closePath(); } }
        if (sums[1][r.v] === total[r.v]) { pen.globalAlpha = 0.6; pen.fillStyle = (dark ? COLORS.dark : COLORS.light)[1]; pen.fill(r.outline, 'evenodd'); }
        pen.globalAlpha = [0.9, 0.65, 0.4][r.depth]; pen.strokeStyle = S.colors[model.nodes[r.v].branch] || inkColor; pen.lineWidth = [1.8, 1.2, 0.8][r.depth] / z; pen.stroke(r.outline);
      }
      pen.setTransform(dpr, 0, 0, dpr, 0, 0); pen.textAlign = 'left'; pen.textBaseline = 'middle'; pen.globalAlpha = 1;

      // What is already on the screen, so added names never sit on it.
      const cell = 48, taken = new Map();
      const cells = (r, f) => { for (let a = Math.floor(r.x0 / cell); a <= Math.floor(r.x1 / cell); a++) for (let b = Math.floor(r.y0 / cell); b <= Math.floor(r.y1 / cell); b++) if (f(a * 4099 + b)) return true; return false; };
      const clear = r => !cells(r, k => taken.get(k)?.some(t => r.x0 < t.x1 && r.x1 > t.x0 && r.y0 < t.y1 && r.y1 > t.y0));
      const take = r => { cells(r, k => { let l = taken.get(k); if (!l) taken.set(k, l = []); l.push(r); }); };
      hits = [];
      const names = [], named = new Set();
      // 1. the normal map's own names, where it put them
      for (const [i, l] of S.labels) {
        if (!l.on) continue;
        const x = ox + S.hx[i] * z + l.dx, y = oy + S.hy[i] * z + l.dy, r = { i, x0: x, y0: y, x1: x + l.w, y1: y + l.h, area: l.kind < 2 && S.regionOf.has(i) };
        take(r); hits.push(r); named.add(i);
        if (r.area && sums[1][i] + sums[2][i] + sums[3][i]) take({ x0: (x + r.x1) / 2 - 70, y0: r.y1, x1: (x + r.x1) / 2 + 70, y1: r.y1 + 16 }); // its progress line
        names.push({ r, font: l.font, lines: l.lines, lh: l.lh, al: l.al, halo: true });
      }
      // 2. every other name, beside its point; a short bar while too small to read
      const bars = [];
      for (const i of order) {
        if (named.has(i)) continue;
        const x = ox + S.hx[i] * z, y = oy + S.hy[i] * z;
        if (x < -160 || x > w + 160 || y < -60 || y > h + 60) continue;
        const f = fit(i), px = Math.min(18, f.size * z), gap = Math.min(5.4, 2.6 * z) + 3;
        let spot = null;
        for (const k of [1, 0.75]) {
          const s = px * k; if (s < READ) break;
          const tw = Math.max(...f.len) * s, th = f.lines.length * s * 1.12;
          for (const [bx, by, al] of [[x + gap, y - th / 2, 0], [x - gap - tw, y - th / 2, 2], [x - tw / 2, y + gap, 1], [x - tw / 2, y - gap - th, 1]]) {
            const r = { i, x0: bx, y0: by, x1: bx + tw, y1: by + th };
            if (clear(r)) { spot = { r, al, s }; break; }
          }
          if (spot) break;
        }
        if (!spot) { bars.push({ i, x: x + gap, y, f, px: Math.min(px, READ) }); continue; }
        take(spot.r); hits.push(spot.r);
        names.push({ r: spot.r, font: (model.nodes[i].depth < 2 ? '700 ' : '500 ') + Math.round(spot.s * 4) / 4 + 'px ' + SANS, lines: f.lines, lh: spot.s * 1.12, al: spot.al });
      }
      for (const b of bars) {
        const lh = b.px * 1.12, top = b.y - (b.f.lines.length - 1) * lh / 2, thick = Math.max(0.8, b.px * 0.45), state = stateOf(b.i);
        const wide = Math.max(...b.f.len) * b.px, r = { x0: b.x, y0: top - lh / 2, x1: b.x + wide, y1: top - lh / 2 + b.f.lines.length * lh };
        if (!state && !clear(r)) continue;
        take(r);
        if (state) fill(state, r.x0 - 1, r.y0, Math.max(4, wide + 2), Math.max(4, r.y1 - r.y0));
        pen.fillStyle = inkColor; pen.globalAlpha = 0.3;
        b.f.len.forEach((l, k) => pen.fillRect(b.x, top + k * lh - thick / 2, l * b.px, thick));
        pen.globalAlpha = 1;
      }
      for (const n of names) {
        const { r } = n, state = stateOf(r.i), wide = r.x1 - r.x0;
        if (state && !r.area) fill(state, r.x0 - 3, r.y0 - 1, wide + 6, r.y1 - r.y0 + 2);
        pen.font = n.font; pen.textAlign = ['left', 'center', 'right'][n.al];
        const x = n.al === 0 ? r.x0 + 1 : n.al === 1 ? r.x0 + wide / 2 : r.x1 - 1;
        n.lines.forEach((line, k) => {
          const y = r.y0 + n.lh * (k + 0.5);
          if (n.halo && (!state || r.area)) { pen.lineWidth = 3.5; pen.strokeStyle = paper; pen.strokeText(line, x, y); }
          pen.fillStyle = inkColor; pen.fillText(line, x, y);
        });
        const done = sums[1][r.i], part = sums[2][r.i], plan = sums[3][r.i];
        if (r.area && done + part + plan) { // progress under an area's name
          pen.font = '600 11px ' + SANS; pen.textAlign = 'center';
          const t = done + '/' + total[r.i] + (part ? ' · ' + part + ' partly' : '') + (plan ? ' · ' + plan + ' planned' : '');
          pen.lineWidth = 3.5; pen.strokeStyle = paper; pen.strokeText(t, r.x0 + wide / 2, r.y1 + 8); pen.fillStyle = inkColor; pen.fillText(t, r.x0 + wide / 2, r.y1 + 8);
        }
        if (r.i === S.sel) { pen.lineWidth = 2; pen.strokeStyle = inkColor; pen.strokeRect(r.x0 - 4, r.y0 - 3, wide + 8, r.y1 - r.y0 + 6); }
      }
      // the reader's own labels, on top
      pen.font = '700 14px ' + SANS; pen.textAlign = 'center';
      for (const l of study.labels()) {
        const a = model.index.get(l.anchor); if (a === undefined) continue;
        const x = ox + (S.hx[a] + l.dx) * z, y = oy + (S.hy[a] + l.dy) * z, half = pen.measureText(l.text).width / 2 + 9;
        pen.fillStyle = dark ? '#e4ece4' : '#202d24'; pen.fillRect(x - half, y - 13, 2 * half, 26);
        pen.fillStyle = dark ? '#111b1b' : '#f5f4ee'; pen.fillText(l.text, x, y + 0.5);
        hits.unshift({ label: l, x0: x - half, y0: y - 13, x1: x + half, y1: y + 13 });
      }
    }

    // Move the finished bitmap with the camera; draw again when it would blur, run out, or the view rests.
    function follow() {
      if (!on || !S.model) return;
      prepare();
      const o = world.origin();
      let k = drawn ? o.z / drawn.z : 0;
      const tx = () => o.x - drawn.x * k - drawn.pad[0] * k, ty = () => o.y - drawn.y * k - drawn.pad[1] * k;
      const moving = drawn && (o.x !== drawn.x || o.y !== drawn.y || o.z !== drawn.z);
      const stale = !drawn || drawn.regions !== S.regions || drawn.dark !== S.dark || drawn.sel !== S.sel || drawn.W !== S.W || drawn.H !== S.H || (!moving && drawn.placed !== S.labelAt) || k > 1.35 || k < 0.75 ||
        tx() > 0 || ty() > 0 || tx() + (S.W + 2 * drawn.pad[0]) * k < S.W || ty() + (S.H + 2 * drawn.pad[1]) * k < S.H;
      clearTimeout(rest);
      if (stale) { paint(); k = 1; }
      else if (moving) rest = setTimeout(() => { if (on) redraw(); }, 90);
      layer.style.transform = 'translate3d(' + tx() + 'px,' + ty() + 'px,0) scale(' + k + ')';
    }
    function redraw() { drawn = null; follow(); }

    // ---------- the note above the tools ----------
    function say(message) {
      clearTimeout(noteTimer); noteTimer = 0;
      if (!message) {
        undo = null;
        const parts = [1, 2, 3].map(s => [overall(s), NAMES[s].toLowerCase()]).filter(([n], k) => n || k === 0);
        message = mode === 'circle' ? 'Draw a loop around the names' : mode === 'label' ? 'Tap the map to add a label'
          : parts.map(([n, name]) => n.toLocaleString() + ' ' + name).join(' · ') + ' of ' + S.N.toLocaleString();
      }
      text.textContent = message + (study.saved ? '' : ' · not saved on this device');
      undoButton.hidden = !undo;
    }
    function flash(message, back, ms = 6000) { undo = back; say(message); noteTimer = setTimeout(() => say(), ms); }
    const changed = () => { count(); redraw(); };
    // Marks the list with the chosen state, or clears it if it already has that state throughout.
    function mark(list, what) {
      const ids = list.map(i => model.nodes[i].id), value = ids.every(id => study.state(id) === brush) ? 0 : brush;
      const back = study.set(ids, value);
      changed();
      flash((value ? NAMES[value] + ': ' : 'Cleared: ') + what, () => { back(); changed(); });
    }
    // Every concept mark at once. Labels and pen notes stay.
    function clearAll() {
      const ids = Object.entries(study.data().marks).filter(([, m]) => m[0]).map(([id]) => id);
      if (!ids.length) return flash('There are no marks to clear', null);
      const back = study.set(ids, 0);
      changed();
      flash('Cleared all marks (' + ids.length.toLocaleString() + ')', () => { back(); changed(); }, 20000);
    }
    function subtree(v) { const out = [v]; for (let k = 0; k < out.length; k++) out.push(...kids[out[k]]); return out; }

    // ---------- labels ----------
    function closeEditor(keep = true) {
      if (!editor) return;
      const e = editor; editor = null; e.input.remove();
      const value = e.input.value.trim();
      if (!keep || value === e.label.text) return;
      study.putLabel({ ...e.label, text: value });
      redraw();
      flash(value ? 'Label saved' : 'Label removed', () => { study.putLabel(e.label); redraw(); });
    }
    function edit(p, label) {
      closeEditor();
      if (!label) {
        const o = world.origin(), wx = (p.x - o.x) / o.z, wy = (p.y - o.y) / o.z;
        let a = 0, best = Infinity;
        for (let i = 0; i < S.N; i++) { const d = (S.hx[i] - wx) ** 2 + (S.hy[i] - wy) ** 2; if (d < best) { best = d; a = i; } }
        label = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 8), text: '', anchor: model.nodes[a].id, dx: wx - S.hx[a], dy: wy - S.hy[a], t: 0 };
      }
      const input = document.createElement('input'); input.className = 'study-label'; input.maxLength = 60; input.value = label.text; input.placeholder = 'Your label'; input.setAttribute('aria-label', 'Map label');
      input.style.left = clamp(p.x, 100, S.W - 100) + 'px'; input.style.top = clamp(p.y, 60, S.H - 60) + 'px';
      stage.append(input); editor = { input, label }; input.focus();
      input.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter') closeEditor(); else if (e.key === 'Escape') closeEditor(false); });
      input.addEventListener('blur', () => closeEditor());
    }

    // ---------- taps and loops ----------
    const onBitmap = p => { const o = world.origin(), k = o.z / drawn.z; return { x: (p.x - (o.x - (drawn.x + drawn.pad[0]) * k)) / k, y: (p.y - (o.y - (drawn.y + drawn.pad[1]) * k)) / k }; };
    function tap(p, type) {
      prepare();
      if (!drawn) return;
      const b = onBitmap(p), slop = type === 'mouse' ? 2 : 8;
      let hit = null, near = Infinity;
      for (const r of hits) {
        const d = Math.hypot(Math.max(r.x0 - b.x, 0, b.x - r.x1), Math.max(r.y0 - b.y, 0, b.y - r.y1));
        if (d <= slop && d < near) { hit = r; near = d; }
      }
      if (hit?.label) return edit(p, hit.label);
      if (mode === 'label') return edit(p);
      if (!hit) { if (world.camera.z < 2) world.zoomAt(2, p.x, p.y); return; }
      if (hit.area) mark(subtree(hit.i), nameOf(hit.i) + ' (' + total[hit.i].toLocaleString() + ')');
      else mark([hit.i], nameOf(hit.i));
    }
    function circle(points) {
      prepare();
      const o = world.origin(), b = points.map(([x, y]) => { const q = onBitmap({ x, y }); return [q.x, q.y]; });
      // a concept is in the loop if its drawn name is, or (too small to read) its point
      const centres = new Map(hits.filter(r => !r.label).map(r => [r.i, [(r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2]]));
      const list = [];
      for (let i = 0; i < S.N; i++) {
        const c = centres.get(i);
        if (c ? inside(b, ...c) : inside(points, o.x + S.hx[i] * o.z, o.y + S.hy[i] * o.z)) list.push(i);
      }
      if (list.length) mark(list, list.length === 1 ? nameOf(list[0]) : list.length.toLocaleString() + ' concepts');
    }
    const local = e => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    const path = points => loop.firstChild.setAttribute('d', points.length ? 'M' + points.join('L') + 'Z' : '');
    function endDraw(cancel) { const d = draw; draw = null; path([]); if (!cancel) d.far ? circle(d.points) : tap({ x: d.points[0][0], y: d.points[0][1] }, d.type); }
    // Ahead of the map's own handlers: a loop is drawn instead of a pan.
    stage.addEventListener('pointerdown', e => {
      if (!on || e.target !== canvas || document.body.classList.contains('noting')) return;
      if (draw) { // a second finger: this was a pinch after all
        if (e.pointerType === 'touch' && draw.type === 'touch') { const first = draw.event; draw = null; path([]); world.adopt(first); }
        else e.stopPropagation();
        return;
      }
      if (e.button !== 0 || !e.isPrimary || !(mode === 'circle' || (e.pointerType === 'pen' && !mode))) return;
      e.stopPropagation(); e.preventDefault();
      closeEditor(); world.grab(); prepare();
      canvas.setPointerCapture(e.pointerId);
      draw = { id: e.pointerId, type: e.pointerType, event: { pointerId: e.pointerId, pointerType: e.pointerType, clientX: e.clientX, clientY: e.clientY }, points: [local(e)], far: false };
      world.invalidate();
    }, true);
    stage.addEventListener('pointermove', e => {
      if (!draw || e.pointerId !== draw.id) return;
      e.stopPropagation();
      const p = local(e), first = draw.points[0];
      draw.far ||= Math.hypot(p[0] - first[0], p[1] - first[1]) > 14;
      draw.points.push(p);
      if (draw.far) path(draw.points);
    }, true);
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) stage.addEventListener(type, e => {
      if (!draw || e.pointerId !== draw.id) return;
      e.stopPropagation(); endDraw(type !== 'pointerup');
    }, true);

    // ---------- tools ----------
    function setMode(value) {
      mode = value; closeEditor();
      for (const b of tools.querySelectorAll('[data-do="circle"],[data-do="label"]')) b.setAttribute('aria-pressed', String(b.dataset.do === mode));
      if (on) say();
    }
    function openMenu(open) { menu.hidden = !open; tools.querySelector('[data-do="more"]').setAttribute('aria-expanded', String(open)); }
    async function backup() {
      const data = study.data();
      try { Object.assign(data, await ink.read()); } catch { flash('Pen notes could not be read, so they are not in this backup', null); }
      const link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([JSON.stringify(data)], { type: 'application/json' }));
      link.download = 'TGeo-study-' + new Date().toISOString().slice(0, 10) + '.json';
      document.body.append(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    }
    async function restore(source) {
      try {
        const data = JSON.parse(await source.text());
        const n = study.merge(data);
        changed();
        const strokes = data.strokes?.length ? await ink.merge(data) : 0;
        flash('Loaded ' + (n + strokes).toLocaleString() + ' changes', null);
      } catch { flash('That file could not be loaded', null); }
    }
    file.addEventListener('change', () => { const f = file.files[0]; file.value = ''; if (f) restore(f); });
    bar.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      const act = b.dataset.do;
      if (b.dataset.state) { brush = +b.dataset.state; for (const s of tools.querySelectorAll('[data-state]')) s.setAttribute('aria-pressed', String(s === b)); if (mode === 'label') setMode(''); }
      else if (act === 'circle' || act === 'label') setMode(mode === act ? '' : act);
      else if (act === 'undo') { undo?.(); say(); }
      else if (act === 'more') openMenu(menu.hidden);
      else if (act === 'backup') { openMenu(false); backup(); }
      else if (act === 'clear') { openMenu(false); clearAll(); }
      else if (act === 'restore') { openMenu(false); file.click(); }
    });

    function set(value) {
      if (on === value) return;
      on = value; tool.setAttribute('aria-pressed', String(on));
      clearTimeout(offTimer); clearTimeout(rest);
      stage.classList.add('turning'); offTimer = setTimeout(() => stage.classList.remove('turning'), 320);
      S.outline = on ? api : null; S.hover = -1; document.getElementById('tip').hidden = true;
      if (on) { redraw(); say(); stage.classList.add('outlined'); }
      else { stage.classList.remove('outlined'); openMenu(false); setMode(''); draw = null; path([]); }
      world.invalidate();
    }
    const api = {
      follow, tap, set, study, get on() { return on; },
      // where each name and label was drawn, in screen pixels
      rects: () => { const o = world.origin(), k = o.z / drawn.z; return hits.map(r => ({ i: r.i, label: r.label?.text, area: !!r.area, x0: o.x + (r.x0 - drawn.x - drawn.pad[0]) * k, y0: o.y + (r.y0 - drawn.y - drawn.pad[1]) * k, x1: o.x + (r.x1 - drawn.x - drawn.pad[0]) * k, y1: o.y + (r.y1 - drawn.y - drawn.pad[1]) * k })); },
      // A second quick tap zooms: take back what the first one marked.
      takeBack() { closeEditor(false); if (undo) { undo(); say(); } },
    };
    tool.addEventListener('click', () => set(!on));
    return api;
  }
  root.AtlasSkeleton = { create };
})(globalThis);
