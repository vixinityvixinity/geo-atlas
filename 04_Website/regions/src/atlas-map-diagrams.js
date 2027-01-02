/* Diagrams on the map (test).
 *
 * Every diagram is a small triangle beside its main concept. A tap opens the figure in place, on the map itself:
 * it pans and zooms with the atlas, has no window around it, and can be dragged and resized to lay figures out side
 * by side. A figure can also be dragged out of a concept's window (a finger holds first), or sent with the triangle
 * button under it. What is open, and where, is remembered on this device. Nothing here is written to Core. */
const MAP_DIAGRAMS_KEY = 'tgeo.map-diagrams';
const mapDiagrams = (() => {
  const stage = canvas.parentElement, S = world.state;
  const layer = document.createElement('div'); layer.className = 'map-diagrams';
  stage.insertBefore(layer, stage.querySelector('.brand'));
  const lines = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); lines.classList.add('md-lines'); lines.setAttribute('aria-hidden', 'true'); layer.append(lines);
  const BASE = 480; // layout width of an open figure; the camera scales it
  const open = new Map(); // diagram id -> { x, y: top centre in world units, w: width in world units, el }
  let built = null, metas = [], drawn = '', hot = null, active = null, top = 2;
  const saved = loadPref(MAP_DIAGRAMS_KEY) || {};
  const save = () => {
    for (const [id, item] of open) saved[id] = { x: item.x, y: item.y, w: item.w };
    for (const id of Object.keys(saved)) if (!open.has(id) && metas.some(m => m.id === id)) delete saved[id];
    storePref(MAP_DIAGRAMS_KEY, saved);
  };

  const indexOf = id => model.index?.get(id) ?? model.index?.get(aliases.get(id));
  function catalogue() {
    if (original.diagrams) return original.diagrams.map(d => ({ id: d.id, title: d.title, main: d.main, concepts: d.subjects?.length ? d.subjects : [d.main, ...d.parts.map(p => p.concept)] }));
    diagramEntries(''); // reads the release index
    return (diagramIndex || []).map(e => ({ id: e.id, title: e.title || 'Diagram', main: e.main || e.concepts[0], concepts: e.concepts, entry: e }));
  }
  function figureData(meta) {
    return meta.entry ? loadDiagram(meta.entry).then(() => lazyDiagrams.get(meta.id)) : Promise.resolve(original.diagrams.find(d => d.id === meta.id));
  }
  function rebuild() {
    built = model; drawn = '';
    for (const m of metas) { m.marker?.remove(); open.get(m.id)?.el.remove(); }
    open.clear();
    const beside = new Map();
    metas = catalogue().filter(m => indexOf(m.main) !== undefined);
    for (const m of metas) {
      m.node = indexOf(m.main);
      m.nodes = [...new Set(m.concepts.filter(Boolean).map(indexOf).filter(i => i !== undefined))];
      const k = beside.get(m.node) || 0; beside.set(m.node, k + 1);
      // Beside the dot, above and to the right, far enough that a tap on the concept never lands on it; further figures fan round.
      const a = -Math.PI / 4 + k * Math.PI / 2.4;
      m.dx = Math.cos(a) * 34; m.dy = Math.sin(a) * 34;
    }
    for (const m of metas) if (saved[m.id]) show(m, saved[m.id]);
  }
  function marker(m) {
    if (m.marker) return m.marker;
    const b = m.marker = document.createElement('button'); b.type = 'button'; b.className = 'md-marker'; b.dataset.diagram = m.id;
    b.setAttribute('aria-label', 'Diagram: ' + m.title); b.title = m.title;
    const color = colorOf(model.nodes[m.node]);
    b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5 21.5 20h-19z"/></svg>';
    b.style.setProperty('--c', color);
    b.addEventListener('click', () => toggle(m));
    b.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') { hot = m; paint(true); } });
    b.addEventListener('pointerleave', () => { if (hot === m) { hot = null; paint(true); } });
    passThrough(b);
    layer.append(b);
    return b;
  }

  const screen = (x, y) => { const o = world.origin(); return { x: o.x + x * o.z, y: o.y + y * o.z }; };
  const worldAt = (clientX, clientY) => { const o = world.origin(), r = canvas.getBoundingClientRect(); return { x: (clientX - r.left - o.x) / o.z, y: (clientY - r.top - o.y) / o.z }; };
  function paint(force) {
    if (typeof model === 'undefined' || !model || !original) return; // a phone's first map is drawn before Core is parsed
    if (built !== model) rebuild();
    const o = world.origin(), key = [o.x, o.y, o.z, S.W, S.H, S.sel].join();
    if (!force && key === drawn) return;
    drawn = key;
    const t = o.z / S.fitZ, far = Math.min(1, Math.max(0, (t - 3.2) / 1)); // triangles wait until the reader is among the concepts, past the relationship lines
    const strong = [], faint = [];
    const at = i => [o.x + S.hx[i] * o.z, o.y + S.hy[i] * o.z];
    for (const m of metas) {
      const item = open.get(m.id), near = S.sel >= 0 && m.nodes.includes(S.sel);
      const alpha = item || near ? 1 : far;
      const x = o.x + S.hx[m.node] * o.z + m.dx, y = o.y + S.hy[m.node] * o.z + m.dy;
      const inside = x > -30 && y > -30 && x < S.W + 30 && y < S.H + 30;
      if (alpha > .02 && inside) {
        const b = marker(m);
        b.hidden = false; b.style.opacity = alpha; b.style.transform = `translate(${x}px, ${y}px)`;
        b.classList.toggle('open', !!item);
      } else if (m.marker) m.marker.hidden = true;
      // The tie to its concepts: a short stem to the main one, and, once the reader picks out the diagram or one of
      // its concepts, a line to each of them.
      const lit = near || hot === m || active === m.id;
      if (alpha > .02 && !lit) faint.push([x, y, ...at(m.node)]);
      if (lit) for (const i of new Set([m.node, ...m.nodes])) (i === m.node || i === S.sel ? strong : faint).push([x, y, ...at(i)]);
      if (!item) continue;
      const p = screen(item.x, item.y), k = item.w * o.z / BASE;
      item.el.style.transform = `translate(${p.x - item.w * o.z / 2}px, ${p.y}px) scale(${k})`;
      item.el.style.setProperty('--k', k);
      const cy = p.y + item.el.offsetHeight * k / 2;
      // A thin tie back to the triangle once the figure has been moved away from it.
      if (x < p.x - item.w * o.z / 2 - 8 || x > p.x + item.w * o.z / 2 + 8 || y < p.y - 40 || y > p.y + item.el.offsetHeight * k + 8) (lit ? strong : faint).push([x, y, p.x, cy]);
    }
    const draw = (list, name) => list.length ? `<path class="${name}" d="` + list.map(l => `M${l[0].toFixed(1)} ${l[1].toFixed(1)}L${l[2].toFixed(1)} ${l[3].toFixed(1)}`).join('') + '"/>' : '';
    lines.innerHTML = draw(faint, 'faint') + draw(strong, 'strong');
  }

  // Wheel, pinch and a drag that begins on a triangle belong to the map.
  function toCanvas(e, type = 'pointerdown') {
    canvas.dispatchEvent(new PointerEvent(type, { pointerId: e.pointerId, pointerType: e.pointerType, isPrimary: false, button: 0, buttons: 1, clientX: e.clientX, clientY: e.clientY, bubbles: true }));
  }
  function passThrough(el) {
    el.addEventListener('wheel', e => { e.preventDefault(); e.stopPropagation(); canvas.dispatchEvent(new WheelEvent('wheel', e)); }, { passive: false, capture: true });
    if (!el.matches('.md-marker')) return;
    let from = null, quiet = false;
    el.addEventListener('pointerdown', e => { from = e; quiet = false; });
    el.addEventListener('pointermove', e => { if (from && from.pointerId === e.pointerId && Math.hypot(e.clientX - from.clientX, e.clientY - from.clientY) > dragSlop(e, 6)) { toCanvas(from); from = null; quiet = true; } });
    el.addEventListener('pointerup', () => { from = null; });
    el.addEventListener('click', e => { if (quiet) { quiet = false; e.stopImmediatePropagation(); } }, true);
  }

  // Where a figure opens: under its triangle, stepping aside from figures already there.
  function spot(m, d) {
    const o = world.origin(), aspect = aspectOf(d);
    const px = Math.max(220, Math.min(460, (S.W - S.left) * .84, (S.H - S.inset - S.top) * .6 / aspect));
    const w = px / o.z, h = w * aspect, x = S.hx[m.node] + m.dx / o.z, y = S.hy[m.node] + (m.dy + 16) / o.z, gap = 36 / o.z;
    // Concept boxes count as taken too, so a figure does not open underneath one.
    const boxes = [...document.querySelectorAll('.concept-window')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(), a = worldAt(r.left, r.top); return { x: a.x + r.width / o.z / 2, y: a.y, w: r.width / o.z, h: r.height / o.z }; });
    const clear = p => ![...open.values(), ...boxes].some(q => Math.abs(q.x - p.x) < (q.w + w) / 2 && p.y < q.y + q.h + gap && q.y < p.y + h + gap);
    const tries = [[0, 0], [w + gap, 0], [-w - gap, 0], [0, h + gap * 2], [w + gap, h + gap * 2], [-w - gap, h + gap * 2], [0, -h - gap * 3]];
    const found = tries.map(([a, b]) => ({ x: x + a, y: y + b, w })).find(clear);
    return found || { x, y, w };
  }
  // Move the camera only as far as needed to bring a freshly opened figure into the free part of the screen.
  function reveal(item) {
    const o = world.origin(), p = screen(item.x, item.y), half = item.w * o.z / 2, high = item.h * o.z + 24;
    const l = S.left + 12, r = S.W - 12, t = S.top + 8, b = S.H - S.inset - 12;
    const dx = p.x - half < l ? l - (p.x - half) : p.x + half > r ? r - (p.x + half) : 0;
    const dy = p.y < t ? t - p.y : p.y + high > b ? Math.max(t - p.y, b - (p.y + high)) : 0;
    if (dx || dy) world.flyTo({ x: world.camera.x - dx / o.z, y: world.camera.y - dy / o.z, z: world.camera.z });
  }
  function show(m, at, asked) {
    if (open.has(m.id)) return Promise.resolve(open.get(m.id));
    if (m.loading) return m.loading;
    return m.loading = figureData(m).then(d => {
      m.loading = null;
      if (!d || !metas.includes(m)) return;
      const place = at || spot(m, d), el = document.createElement('div');
      const item = { ...place, h: place.w * aspectOf(d), el };
      el.className = 'md-item'; el.dataset.diagram = m.id; el.style.width = BASE + 'px'; el.style.zIndex = ++top;
      const grow = document.createElement('div'); grow.className = 'md-grow'; el.append(grow);
      buildDiagram(d, '', grow, { pinch: false, dblTap: false }); // no box is "here" on the map, so every label, the main concept's too, opens its box
      const tool = (name, label, text) => { const b = document.createElement('button'); b.type = 'button'; b.className = name; b.setAttribute('aria-label', label); b.title = label; b.textContent = text; grow.append(b); return b; };
      tool('md-close', 'Fold this diagram back into its triangle', '×').addEventListener('click', e => { e.stopPropagation(); hide(m); });
      handle(m, item, tool('md-size', 'Resize this diagram', ''));
      drag(m, item);
      passThrough(el);
      el.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') { hot = m; paint(true); } });
      el.addEventListener('pointerleave', () => { if (hot === m) { hot = null; paint(true); } });
      open.set(m.id, item); layer.append(el);
      if (asked) { el.classList.add('opening'); select(m.id); setTimeout(() => el.classList.remove('opening'), 400); }
      paint(true); save();
      // The picture decides the real height; measure once it is laid out.
      requestAnimationFrame(() => { if (!el.offsetHeight) return; item.h = el.offsetHeight * item.w / BASE; if (asked && !at) reveal(item); paint(true); });
      return item;
    }, () => { m.loading = null; });
  }
  function hide(m) {
    const item = open.get(m.id); if (!item) return;
    closePeek(); open.delete(m.id); if (active === m.id) active = null; if (hot === m) hot = null;
    item.el.classList.add('closing'); setTimeout(() => item.el.remove(), reduced.matches ? 0 : 180);
    save(); paint(true);
  }
  const toggle = m => open.has(m.id) ? hide(m) : show(m, null, true);
  function select(id) {
    active = id;
    for (const [key, item] of open) item.el.classList.toggle('active', key === id);
    paint(true);
  }
  document.addEventListener('pointerdown', e => { if (active && e.target === canvas) select(null); }, true);

  // One finger, pen or mouse moves a figure. A second finger turns both into a pinch of the map.
  function drag(m, item) {
    let s = null, quiet = false;
    const el = item.el;
    const stop = () => { s = null; el.classList.remove('dragging'); };
    el.addEventListener('click', e => { if (quiet) { quiet = false; e.stopPropagation(); e.preventDefault(); } }, true);
    el.addEventListener('dragstart', e => e.preventDefault());
    el.addEventListener('pointerdown', e => {
      if (e.button !== 0 || e.target.closest('.md-close, .md-size, a')) return;
      e.stopPropagation(); quiet = false;
      if (s && e.pointerType === 'touch' && s.type === 'touch') { pinch(e); return; }
      if (s) return;
      el.style.zIndex = ++top; select(m.id);
      s = { id: e.pointerId, type: e.pointerType, first: e, x: e.clientX, y: e.clientY, ix: item.x, iy: item.y, moved: false };
    });
    function pinch(second) {
      const first = s.first, last = s.last || first; stop();
      toCanvas(last); toCanvas(second);
    }
    // A second finger that lands on the map while one holds a figure.
    document.addEventListener('pointerdown', e => { if (s && s.type === 'touch' && e.pointerType === 'touch' && e.target === canvas && e.isTrusted) { toCanvas(s.last || s.first); stop(); } }, true);
    el.addEventListener('pointermove', e => {
      if (!s || e.pointerId !== s.id) return;
      s.last = e;
      if (!s.moved) {
        if (Math.hypot(e.clientX - s.x, e.clientY - s.y) < dragSlop(e, 5)) return;
        s.moved = true; el.classList.add('dragging'); try { el.setPointerCapture(e.pointerId); } catch {} closePeek();
      }
      const z = world.origin().z;
      item.x = s.ix + (e.clientX - s.x) / z; item.y = s.iy + (e.clientY - s.y) / z; paint(true);
    });
    const end = e => { if (!s || e.pointerId !== s.id) return; if (s.moved) { quiet = true; save(); } stop(); };
    el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
  }
  function handle(m, item, grip) {
    let s = null;
    grip.addEventListener('pointerdown', e => {
      if (e.button !== 0) return;
      e.preventDefault(); e.stopPropagation(); grip.setPointerCapture(e.pointerId);
      s = { id: e.pointerId, x: e.clientX, w: item.w, left: item.x - item.w / 2 };
    });
    grip.addEventListener('pointermove', e => {
      if (!s || e.pointerId !== s.id) return;
      const z = world.origin().z;
      item.w = Math.max(120 / z, s.w + (e.clientX - s.x) / z); item.h = item.el.offsetHeight * item.w / BASE;
      item.x = s.left + item.w / 2; paint(true); // the top left corner stays where it is
    });
    const end = e => { if (s && e.pointerId === s.id) { s = null; save(); } };
    grip.addEventListener('pointerup', end); grip.addEventListener('pointercancel', end);
  }

  // Put a figure on the map from a concept's window, panel or floating card.
  function put(id, clientX, clientY) {
    if (built !== model) rebuild();
    const m = metas.find(x => x.id === id); if (!m) return;
    const dropped = clientX !== undefined;
    const done = () => {
      if (mobile.matches) { if (pip) pip.hidden = true; setSheet(false); syncInset(); }
    };
    done();
    figureData(m).then(d => {
      if (!d) return;
      let at = null;
      if (dropped) { const s = spot(m, d), p = worldAt(clientX, clientY); at = { x: p.x, y: p.y - s.w * aspectOf(d) / 2, w: s.w }; }
      const item = open.get(m.id);
      if (item) {
        if (at) Object.assign(item, { x: at.x, y: at.y }); else reveal(item);
        item.el.style.zIndex = ++top; select(m.id); save(); return;
      }
      if (!at && (world.camera.z < S.fitZ * 1.9)) { // sent from far out: come in to its concept first
        const z = S.fitZ * 2.2; world.flyTo({ x: S.hx[m.node], y: S.hy[m.node], z }, { instant: true });
      }
      show(m, at, true).then(made => { if (made && !dropped) requestAnimationFrame(() => reveal(made)); });
    });
  }

  // Drag a figure (or its thumbnail) out of a concept's window. A finger holds for a moment first, so scrolling stays.
  document.addEventListener('pointerdown', e => {
    const from = e.target.closest?.('.diagram-window figure.diagram .zoom-view, .concept-window .diagram-thumb, .concept-window .diagram-link');
    if (!from || e.button !== 0 || e.target.closest('.zoom-ctl') || document.body.matches('.noting, .finger-ink')) return;
    if (from.matches('.zoom-view') && (from._zoom?.s || 1) > 1.01) return;
    const id = from.closest('[data-diagram]').dataset.diagram;
    const start = { x: e.clientX, y: e.clientY };
    let ghost = null, ready = e.pointerType !== 'touch', hold = 0;
    if (!ready) hold = setTimeout(() => { ready = true; haptic(); from.classList.add('pressing'); }, HOLD_MS);
    const still = ev => { if (ready) ev.preventDefault(); };
    const over = ev => { const hit = document.elementFromPoint(ev.clientX, ev.clientY); return !!hit && (hit === canvas || !!hit.closest('.map-diagrams')); };
    const move = ev => {
      if (ev.pointerId !== e.pointerId) return;
      const far = Math.hypot(ev.clientX - start.x, ev.clientY - start.y);
      if (!ghost) {
        if (!ready) { if (far > 10) end(ev, true); return; }
        if (far < 8) return;
        const art = from.querySelector('svg:not([aria-hidden])') || from.querySelector('svg');
        ghost = document.createElement('div'); ghost.className = 'md-ghost';
        if (art && from.matches('.zoom-view')) { const copy = art.cloneNode(true); copy.removeAttribute('style'); ghost.append(copy); } else ghost.textContent = from.querySelector('span')?.textContent || 'Diagram';
        document.body.append(ghost); document.body.classList.add('calm'); closePeek();
      }
      ghost.style.translate = `${ev.clientX}px ${ev.clientY}px`;
      ghost.classList.toggle('over', over(ev));
    };
    const end = (ev, cancelled) => {
      if (ev.pointerId !== e.pointerId) return;
      clearTimeout(hold); from.classList.remove('pressing');
      removeEventListener('pointermove', move, true); removeEventListener('pointerup', up, true); removeEventListener('pointercancel', cancel, true); removeEventListener('touchmove', still);
      if (!ghost) return;
      ghost.remove(); document.body.classList.remove('calm');
      // The release must not also count as a click on the thumbnail or a part.
      const swallow = c => { c.stopPropagation(); c.preventDefault(); };
      addEventListener('click', swallow, { capture: true, once: true }); setTimeout(() => removeEventListener('click', swallow, true), 60);
      if (cancelled !== true && over(ev)) put(id, ev.clientX, ev.clientY);
    };
    const up = ev => end(ev), cancel = ev => end(ev, true);
    addEventListener('pointermove', move, true); addEventListener('pointerup', up, true); addEventListener('pointercancel', cancel, true);
    addEventListener('touchmove', still, { passive: false });
  }, true);

  world.on('follow', () => paint());
  world.invalidate();
  return { put, open, get list() { return metas; }, show: id => { const m = metas.find(x => x.id === id); return m && show(m, null, true); }, hide: id => { const m = metas.find(x => x.id === id); if (m) hide(m); } };
})();
if (typeof api !== 'undefined') api.mapDiagrams = mapDiagrams;
