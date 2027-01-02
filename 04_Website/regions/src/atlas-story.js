// River pilot: a few landmark ideas stand out on the map with a drawing and a name, and tapping one opens
// its story: what leads to it, what it leads to, and its parts. Base positions never move.
// Content: 03_Atlas_Core/proposals/river-story-01 (candidate links, not yet in Core).
function startStory() {
  if (typeof ATLAS_STORY === 'undefined' || !model) return;
  const data = ATLAS_STORY, byId = new Map(data.concepts.map(c => [c.id, c]));
  const nodeOf = new Map(model.nodes.map((n, i) => [n.id, i]));
  if (data.concepts.some(c => !nodeOf.has(c.id))) return; // not the Core map
  const make = (tag, cls, parent, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; parent?.append(e); return e; };
  const tap = (cls, parent, label) => { const b = make('button', cls, parent, label); b.type = 'button'; return b; };
  const stage = $('stage'), layer = make('div', 'rv-layer', stage), lines = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  lines.setAttribute('class', 'rv-lines'); lines.setAttribute('aria-hidden', 'true'); layer.append(lines);
  // Directions to the nearest dots on the map: each drawing's outline leans their way.
  const reach = id => {
    const me = world.worldPosition(nodeOf.get(id)), near = [];
    for (let i = 0; i < model.nodes.length; i++) { const p = world.worldPosition(i), d = Math.hypot(p.x - me.x, p.y - me.y); if (d > 0 && d < 90) near.push([d, +Math.atan2(p.y - me.y, p.x - me.x).toFixed(2)]); }
    return near.sort((a, b) => a[0] - b[0]).slice(0, 4).map(n => n[1]);
  };
  const shapes = new Map(data.concepts.map(c => [c.id, reach(c.id)])), drawing = (c, cls) => riverArt(c.art, cls, shapes.get(c.id));
  const marks = data.concepts.map(c => {
    const el = tap('rv-mark', layer); make('span', '', el, c.name); el.hidden = true; el.dataset.id = c.id;
    el.addEventListener('click', e => { if (e.detail === 0) open(c.id, el); }); // keyboard; pointer taps come through the map below
    return { c, el, i: nodeOf.get(c.id), spot: null };
  });
  // The river neighbourhood as one sign while the whole atlas is in view.
  const core = ['G001002', 'G001394', 'G001281', 'G001190', 'G001548', 'G001136', 'G000689', 'G000905'];
  const region = tap('rv-region', layer); make('span', '', region, 'Rivers'); region.hidden = true;
  const toRegion = () => world.fitNodes(core.map(id => nodeOf.get(id)));
  // One drawing per task, the opening sign first, so a finger on the map is never kept waiting.
  const unpainted = [() => region.insertAdjacentHTML('afterbegin', riverArt('river')), ...marks.map(m => () => m.el.insertAdjacentHTML('afterbegin', drawing(m.c)))];
  const paint = () => { unpainted.shift()(); if (unpainted.length) setTimeout(paint); };
  setTimeout(paint);
  region.addEventListener('click', e => { if (e.detail === 0) toRegion(); });

  // ------------------------------------------------------------ the map's look
  // One button, three looks over the same camera and positions: drawings, dots (the plain map) and outline.
  const LOOKS = [['drawings', 'Drawings'], ['dots', 'Dots'], ['outline', 'Outline']], LOOK_KEY = 'tgeo.map-look';
  let look = 'drawings', menu = null;
  try { const saved = localStorage.getItem(LOOK_KEY); if (LOOKS.some(l => l[0] === saved)) look = saved; } catch {}
  const toggle = document.querySelector('.outline-tool');
  function setLook(value) {
    look = value;
    try { localStorage.setItem(LOOK_KEY, value); } catch {}
    api.outline?.set(value === 'outline');
    world.state.labelKey = ''; world.state.reservedAt = -1e9; world.invalidate();
  }
  function closeMenu(refocus) {
    if (!menu) return;
    menu.remove(); menu = null; toggle.setAttribute('aria-expanded', 'false');
    document.removeEventListener('pointerdown', outside, true);
    if (refocus) toggle.focus({ preventScroll: true });
  }
  const outside = e => { if (!menu.contains(e.target) && !toggle.contains(e.target)) closeMenu(); };
  function openMenu() {
    menu = make('div', 'rv-looks glass', stage); menu.setAttribute('role', 'menu'); menu.setAttribute('aria-label', 'Map look');
    const now = world.state.outline ? 'outline' : look === 'outline' ? 'drawings' : look;
    for (const [value, label] of LOOKS) {
      const item = tap('', menu, label); item.dataset.look = value; item.setAttribute('role', 'menuitemradio'); item.setAttribute('aria-checked', String(value === now));
      item.addEventListener('click', () => { closeMenu(true); setLook(value); });
    }
    // Beside the button it grew from.
    const b = toggle.getBoundingClientRect(), s = stage.getBoundingClientRect();
    menu.style.right = Math.round(s.right - b.left + 8) + 'px'; menu.style.bottom = Math.round(s.bottom - b.bottom) + 'px';
    menu.addEventListener('keydown', e => {
      e.stopPropagation();
      if (e.key === 'Escape') return closeMenu(true);
      const step = e.key === 'ArrowDown' ? 1 : e.key === 'ArrowUp' ? -1 : 0; if (!step) return;
      e.preventDefault(); const all = [...menu.children]; all[(all.indexOf(document.activeElement) + step + all.length) % all.length].focus();
    });
    toggle.setAttribute('aria-expanded', 'true'); document.addEventListener('pointerdown', outside, true);
    menu.querySelector('[aria-checked="true"]').focus({ preventScroll: true });
  }
  if (toggle) {
    toggle.title = 'Map look'; toggle.setAttribute('aria-label', 'Map look'); toggle.setAttribute('aria-haspopup', 'menu'); toggle.setAttribute('aria-expanded', 'false');
    // Ahead of the outline view's own on/off handler: the button now offers all three looks.
    toggle.parentElement.addEventListener('click', e => { if (!toggle.contains(e.target)) return; e.stopPropagation(); menu ? closeMenu() : openMenu(); }, true);
    if (look === 'outline') api.outline?.set(true);
  }

  // ------------------------------------------------------------ placing
  let boxes = []; // [{x0,y0,x1,y1,go}] in canvas coordinates: what a tap on the map can hit
  const hits = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;
  let shown = [];
  world.state.extraReserved = () => shown; // map names keep clear of the drawings
  function hidden() { return world.state.outline || document.body.classList.contains('noting') || model !== world.state.model; }
  function place() {
    const S = world.state, cam = world.camera, home = world.homeView();
    boxes = []; shown = []; S.marked = new Set();
    layer.hidden = look !== 'drawings' || !!hidden(); if (layer.hidden || !home) return;
    const ratio = cam.z / home.z, phone = S.W < 600, W = phone ? 66 : 94, H = W * .74 + 16, gap = phone ? 10 : 22;
    const c = canvas.getBoundingClientRect();
    const taken = [];
    for (const e of document.querySelectorAll('.map-tools, .brand, .search-pill, .concept-win:not([hidden]), .diagram-win:not([hidden]), #inspector:not(.collapsed)')) {
      const b = e.getBoundingClientRect(); if (b.width) taken.push({ x0: b.left - c.left, y0: b.top - c.top, x1: b.right - c.left, y1: b.bottom - c.top });
    }
    const inside = r => r.x0 > S.left + 4 && r.x1 < S.W - 4 && r.y0 > 44 && r.y1 < S.H - S.inset - 4;
    const take = r => { taken.push(r); shown.push(r); };
    const put = (el, r) => { el.hidden = false; el.style.transform = `translate(${Math.round(r.x0)}px, ${Math.round(r.y0)}px)`; };
    lines.replaceChildren();
    const segment = (a, b, cls) => { const l = document.createElementNS(lines.namespaceURI, 'line'); for (const [k, v] of Object.entries({ x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: cls })) l.setAttribute(k, v); lines.append(l); };
    region.hidden = true;
    if (ratio < 2.2) { // far: one sign for the area, placed at its middle
      const pts = core.map(id => world.position(nodeOf.get(id)));
      const x = pts.reduce((s, p) => s + p.x, 0) / pts.length, y = pts.reduce((s, p) => s + p.y, 0) / pts.length;
      const w = W * 1.25, h = w * .7 + 19, r = { x0: x - w / 2, y0: y - h / 2, x1: x + w / 2, y1: y + h / 2 };
      if (inside(r) && !taken.some(t => hits(r, t))) { put(region, r); take(r); boxes.push({ ...r, go: toRegion }); }
    }
    const level = ratio < 2.2 ? 0 : ratio < 6 ? 1 : ratio < 11 ? 2 : 3;
    const drawn = new Map();
    for (const m of marks) {
      m.el.hidden = true;
      if (m.c.level > level || S.sel === m.i) { m.el.hidden = true; continue; }
      const p = world.position(m.i);
      if (p.x < S.left - W || p.x > S.W + W || p.y < -H || p.y > S.H + H) continue;
      const g = 9, around = [[-W / 2, -H - g], [g, -H / 2], [-W - g, -H / 2], [-W / 2, g], [g, -H - g], [-W - g, -H - g], [g, g], [-W - g, g],
        [-W / 2, -H * 2], [W * .75, -H / 2], [-W * 1.75, -H / 2], [-W / 2, H]];
      const order = m.spot === null ? around.map((_, k) => k) : [m.spot, ...around.map((_, k) => k).filter(k => k !== m.spot)];
      for (const k of order) {
        const r = { x0: p.x + around[k][0], y0: p.y + around[k][1] }; r.x1 = r.x0 + W; r.y1 = r.y0 + H;
        const room = { x0: r.x0 - gap, y0: r.y0 - gap, x1: r.x1 + gap, y1: r.y1 + gap };
        if (!inside(r) || taken.some(t => hits(room, t))) continue;
        m.spot = k; put(m.el, r); take(r); S.marked.add(m.i); boxes.push({ ...r, go: () => open(m.c.id, m.el) });
        const box = { x: (r.x0 + r.x1) / 2, y: r.y0 + H / 2 - 8, r };
        drawn.set(m.c.id, box);
        // a short leader ties the drawing to the concept's own dot, which stays visible
        segment(p, { x: Math.max(r.x0 + 8, Math.min(r.x1 - 8, p.x)), y: Math.max(r.y0 + 4, Math.min(r.y1 - 4, p.y)) }, 'rv-leader');
        break;
      }
    }
    // Close enough to read: the relations between visible landmarks, worded on the line.
    if (level >= 2) for (const l of data.links) {
      const a = drawn.get(l.from), b = drawn.get(l.to); if (!a || !b) continue;
      const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy); if (d < W * 1.7 || d > W * 4) continue; // long lines cross everything and read as noise
      const cut = t => ({ x: a.x + dx * t, y: a.y + dy * t }), pad = Math.min(.42, W * .6 / d);
      const mid = cut(.5), w = l.verb.length * 6.2 + 12, label = { x0: mid.x - w / 2, x1: mid.x + w / 2, y0: mid.y - 9, y1: mid.y + 9 };
      if (!inside(label) || taken.some(t => hits(label, t))) continue;
      take(label); segment(cut(pad), cut(1 - pad), 'rv-link');
      const t = document.createElementNS(lines.namespaceURI, 'text'); t.setAttribute('x', mid.x); t.setAttribute('y', mid.y + 4); t.textContent = l.verb + ' ' + (dx >= 0 ? '→' : '←'); lines.append(t);
    }
    S.reservedAt = -1e9;
  }
  let key = '';
  world.on('drawn', () => {
    const S = world.state, c = world.camera;
    const k = [c.x.toFixed(1), c.y.toFixed(1), c.z.toFixed(4), S.W, S.H, S.left, S.inset, S.sel, !!S.outline, document.body.classList.contains('noting'), look, document.querySelectorAll('.concept-win,.diagram-win').length].join();
    if (k !== key) { key = k; place(); world.invalidate(); }
  });
  // A tap on a drawing reaches the map canvas, so dragging and pinching work there too.
  stage.addEventListener('pointerup', e => {
    const S = world.state, d = S.drag;
    if (e.target !== canvas || !d || d.id !== e.pointerId || d.moved || d.held || S.outline || layer.hidden) return;
    const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    const box = boxes.find(b => x > b.x0 && x < b.x1 && y > b.y0 && y < b.y1);
    if (box) { d.held = true; swallow = e.pointerType !== 'mouse'; box.go(); } // "held" tells the map this was not a tap on itself
  }, true);
  // A finger's synthetic click follows the lift; without this it would land on whatever the story just put there.
  let swallow = false;
  canvas.addEventListener('touchend', e => { if (swallow && e.cancelable) e.preventDefault(); swallow = false; }, { passive: false });

  // ------------------------------------------------------------ the story
  let view = null, trail = [], from = null;
  const name = id => byId.get(id)?.name || id;
  const linkBetween = (a, b) => data.links.find(l => (l.from === a && l.to === b) || (l.from === b && l.to === a));
  const lower = (s, first) => first ? s : s.charAt(0).toLowerCase() + s.slice(1);
  const a = (id, first) => { const c = byId.get(id), s = c.a ? c.a + ' ' + lower(c.name) : lower(c.name); return first ? s.charAt(0).toUpperCase() + s.slice(1) : s; };
  const sentence = l => `${a(l.from, true)} ${l.verb} ${a(l.to)}.`;
  function card(id, parent, verbText) {
    const c = byId.get(id), b = tap('rv-card', parent); b.dataset.id = id;
    b.innerHTML = drawing(c); make('span', 'rv-name', b, c.name);
    if (verbText) b.setAttribute('aria-label', verbText);
    b.addEventListener('click', () => go(id, b.querySelector('svg')));
    return b;
  }
  function column(parent, cls, title, list, render) {
    const col = make('section', 'rv-col ' + cls, parent); if (!list.length) { col.classList.add('empty'); return col; }
    make('h3', '', col, title); for (const l of list) render(l, col); return col;
  }
  function render(id) {
    const c = byId.get(id), body = view.querySelector('.rv-body'); body.replaceChildren();
    const causes = data.links.filter(l => l.kind === 'leads' && l.to === id), results = data.links.filter(l => l.kind === 'leads' && l.from === id);
    const other = data.links.filter(l => l.kind !== 'leads' && (l.from === id || l.to === id));
    column(body, 'rv-causes', 'What leads to it', causes, (l, col) => { const row = make('div', 'rv-row', col); card(l.from, row, sentence(l)); make('i', 'rv-arrow', row, l.verb); });
    const centre = make('section', 'rv-centre', body);
    centre.innerHTML = drawing(c, 'rv-big'); const h = make('h2', '', centre, c.name); h.tabIndex = -1;
    make('p', '', centre, c.blurb);
    const read = tap('rv-read', centre, 'Read the full entry'); read.addEventListener('click', () => { close(); locate(id); });
    column(body, 'rv-results', 'What it leads to', results, (l, col) => { const row = make('div', 'rv-row', col); make('i', 'rv-arrow', row, l.verb); card(l.to, row, sentence(l)); });
    column(body, 'rv-other', 'Parts, places and kinds', other, (l, col) => { const o = l.from === id ? l.to : l.from, row = make('div', 'rv-pair', col); card(o, row, sentence(l)); make('p', '', row, sentence(l)); });
    // Sources for the sentences on screen, then the atlas's other links, which this pilot has not checked.
    const foot = make('div', 'rv-foot', body);
    const src = make('details', '', foot); make('summary', '', src, 'Sources'); const used = new Set([...causes, ...results, ...other].flatMap(l => l.sources));
    for (const k of used) { const a = make('a', '', make('p', '', src), data.sources[k].title); a.href = data.sources[k].url; a.target = '_blank'; a.rel = 'noopener noreferrer'; }
    const i = nodeOf.get(id), curated = new Set([...causes, ...results, ...other].flatMap(l => [l.from, l.to]));
    const rest = (world.state.gpu ? world.relationships(i) : model.edges.filter(e => e.a === i || e.b === i)).map(e => e.a === i ? e.b : e.a)
      .filter((o, k, all) => all.indexOf(o) === k && !curated.has(model.nodes[o].id));
    if (rest.length) {
      const more = make('details', '', foot); make('summary', '', more, rest.length + (rest.length === 1 ? ' more link' : ' more links') + ' in the atlas, not checked yet');
      for (const o of rest.sort((a, b) => model.nodes[b].imp - model.nodes[a].imp)) {
        const oid = model.nodes[o].id, b = tap('rv-chip', more, en(model.nodes[o]));
        b.addEventListener('click', () => { if (byId.has(oid)) go(oid); else { close(); locate(o); } });
      }
    }
    // The path walked, as chips and as sentences.
    const path = view.querySelector('.rv-trail'); path.replaceChildren();
    trail.forEach((t, k) => { const b = tap('rv-chip', path, name(t)); if (k === trail.length - 1) b.setAttribute('aria-current', 'step'); else b.addEventListener('click', () => { trail = trail.slice(0, k + 1); render(t); view.querySelector('h2').focus({ preventScroll: true }); }); });
    const told = trail.slice(1).map((t, k) => linkBetween(trail[k], t)).filter(Boolean).map(sentence);
    view.querySelector('.rv-told').textContent = told.join(' ');
    view.querySelector('.rv-back').hidden = trail.length < 2;
    view.scrollTop = 0; path.scrollLeft = path.scrollWidth;
  }
  const calmly = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  function glide(start) { // the tapped drawing travels to the centre, so the next view grows out of the last
    const big = view.querySelector('.rv-big'), end = big.getBoundingClientRect();
    view.querySelectorAll('.rv-col, .rv-foot, .rv-centre > :not(svg)').forEach(e => e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 220, easing: 'ease-out' }));
    if (!start || calmly() || !start.width) return void big.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 160 });
    big.animate([{ transformOrigin: '0 0', transform: `translate(${start.left - end.left}px, ${start.top - end.top}px) scale(${start.width / end.width}, ${start.height / end.height})` }, { transformOrigin: '0 0', transform: 'none' }],
      { duration: 280, easing: 'cubic-bezier(.23,1,.32,1)' });
  }
  function go(id, el) {
    const start = el?.getBoundingClientRect();
    const back = trail.indexOf(id); trail = back >= 0 ? trail.slice(0, back + 1) : [...trail, id];
    render(id); glide(start); view.querySelector('h2').focus({ preventScroll: true });
  }
  function open(id, origin) {
    const start = origin?.querySelector('svg')?.getBoundingClientRect();
    if (!view) {
      from = document.activeElement;
      view = make('div', 'rv-story', document.body); view.setAttribute('role', 'dialog'); view.setAttribute('aria-modal', 'true'); view.setAttribute('aria-label', 'How it connects');
      const head = make('header', '', view);
      const back = tap('rv-back glass', head, 'Back'); back.addEventListener('click', () => { trail.pop(); render(trail[trail.length - 1]); view.querySelector('h2').focus({ preventScroll: true }); });
      make('nav', 'rv-trail', head).setAttribute('aria-label', 'Path so far');
      const x = tap('rv-close glass', head, 'Back to map'); x.addEventListener('click', close);
      make('p', 'rv-told', view).setAttribute('aria-live', 'polite');
      make('div', 'rv-body', view);
      // Keys stay inside the story while it is open.
      view.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Escape') close(); });
      view.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 180, easing: 'ease-out' });
      $('workspace').inert = true;
    }
    trail = [id]; render(id); glide(start); view.querySelector('h2').focus({ preventScroll: true });
  }
  function close() { if (!view) return; view.remove(); view = null; trail = []; $('workspace').inert = false; (from && from.isConnected ? from : canvas).focus({ preventScroll: true }); }
  place(); world.invalidate(); // the map may already be at rest
  api.story = { open, close, setLook, get look() { return look; }, has: id => byId.has(id), get trail() { return [...trail]; }, get boxes() { return boxes; } };
  world.invalidate();
}
// The concept panel offers the story for the concepts the pilot covers.
function storyButton(id, parent) {
  if (!api.story?.has(id)) return;
  button('See how it connects', () => api.story.open(id), parent, 'rv-read');
}
