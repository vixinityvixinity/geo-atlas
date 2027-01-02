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
  // The river neighbourhood as one sign.
  const core = ['G001002', 'G001394', 'G001281', 'G001190', 'G001548', 'G001136', 'G000689', 'G000905'];
  const region = tap('rv-region', layer); make('span', '', region, 'Rivers'); region.hidden = true;
  const toRegion = () => world.fitNodes(core.map(id => nodeOf.get(id)));
  // One drawing per task, the branch pictures first, so a finger on the map is never kept waiting.
  const unpainted = [() => region.insertAdjacentHTML('afterbegin', riverArt('river')), ...marks.map(m => () => m.el.insertAdjacentHTML('afterbegin', drawing(m.c)))];
  const paint = () => { unpainted.shift()(); if (unpainted.length) setTimeout(paint); };
  setTimeout(paint);
  region.addEventListener('click', e => { if (e.detail === 0) toRegion(); });
  // PLACEHOLDER pictures for the main branches, one pinned inside each branch's own territory.
  const CATS = { G000027: 'cat_physical', G000038: 'cat_human', G000048: 'cat_integrated', G000054: 'cat_techniques', G000062: 'cat_regional', G000067: 'cat_core' };
  const cats = Object.entries(CATS).filter(([id]) => nodeOf.has(id)).map(([id, art]) => {
    const v = nodeOf.get(id), el = tap('rv-cat', layer); make('span', '', el, en(model.nodes[v])); el.hidden = true; el.dataset.id = id;
    // A tap on a branch picture goes to it, just far enough in that the landmarks take over.
    const toBranch = () => { const k = cats.find(k => k.v === v); world.flyTo({ x: k.spot.x, y: k.spot.y, z: world.homeView().z * 2.4 }); };
    el.addEventListener('click', e => { if (e.detail === 0) toBranch(); });
    return { v, el, art, toBranch, spot: null };
  });
  unpainted.unshift(...cats.map(k => () => k.el.insertAdjacentHTML('afterbegin', riverArt(k.art)))); // they are the first view
  // The roomiest point inside a territory: where a picture sits best.
  function roomiest(loops, box) {
    const edge = (x, y) => { let d = Infinity; for (const l of loops) for (let i = 0, j = l.length - 2; i < l.length; j = i, i += 2) { const ax = l[j], ay = l[j + 1], dx = l[i] - ax, dy = l[i + 1] - ay, t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1))); d = Math.min(d, Math.hypot(x - ax - t * dx, y - ay - t * dy)); } return d; };
    let best = { x: (box[0] + box[2]) / 2, y: (box[1] + box[3]) / 2, r: 0 };
    for (let a = 1; a < 28; a++) for (let b = 1; b < 28; b++) {
      const x = box[0] + (box[2] - box[0]) * a / 28, y = box[1] + (box[3] - box[1]) * b / 28;
      if (!AtlasTerritory.inside(loops, x, y)) continue;
      const r = edge(x, y); if (r > best.r) best = { x, y, r };
    }
    return best;
  }
  // World positions and sizes, worked out once per territory build: nothing is nudged while the map moves.
  let pinnedFor = null;
  function pin() {
    if (pinnedFor === world.state.regions) return; pinnedFor = world.state.regions;
    for (const k of cats) {
      const r = pinnedFor.find(r => r.depth === 0 && r.v === k.v);
      k.spot = r ? (({ x, y, r: room }) => ({ x, y, w: Math.max(620, Math.min(1500, room * 2.5)) }))(roomiest(r.coarse, r.box)) : null;
    }
    // Where two would touch at the first view (names included), the smaller one is settled beside its
    // territory's widest part instead. Decided here, once, so that it never moves afterwards.
    const z = world.homeView()?.z || .14, placed = [];
    for (const k of cats.filter(k => k.spot).sort((a, b) => b.spot.w - a.spot.w)) {
      const { x, y, w } = k.spot, h = w * 110 / 148 + 20 / z, wide = Math.max(w, k.el.lastElementChild.textContent.length * (world.state.W < 600 ? 6.4 : 8.5) / z);
      const clear = p => !placed.some(o => Math.abs(p.x - o.x) < (wide + o.wide) / 2 && Math.abs(p.y - o.y) < (h + o.h) / 2);
      // The nearest clear spot, in small steps, so a picture stays as close to home as it can.
      let free = { x, y };
      search: for (let step = 0; step <= 16; step++) for (const [i, j] of [[0, 1], [0, -1], [1, 0], [-1, 0], [1, 1], [-1, 1], [1, -1], [-1, -1]]) {
        const p = { x: x + i * step * w * .08, y: y + j * step * w * .08 }; if (clear(p)) { free = p; break search; }
      }
      k.spot = { x: free.x, y: free.y, w }; placed.push({ ...free, wide, h });
    }
  }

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
  // Every drawing is pinned to one world point and grows and shrinks with the map. Nothing is pushed
  // aside: a drawing that would collide with a more important one fades out, and fades back when there is room.
  let boxes = []; // [{x0,y0,x1,y1,go}] in canvas coordinates: what a tap on the map can hit
  const hits = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;
  let shown = [];
  world.state.extraReserved = () => shown; // map names keep clear of the drawings
  function hidden() { return world.state.outline || document.body.classList.contains('noting') || model !== world.state.model; }
  const smooth = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  // The largest size is approached gradually, never hit.
  const soft = (w, max) => w / (1 + (w / max) ** 4) ** .25;
  // How far the map is zoomed past the first view when each kind of drawing appears.
  const FROM = [1.9, 3, 6, 11];
  function place() {
    const S = world.state, cam = world.camera, home = world.homeView();
    boxes = []; shown = []; S.marked = new Set(); S.named = new Set();
    layer.hidden = look !== 'drawings' || !!hidden(); if (layer.hidden || !home) return;
    pin();
    const ratio = cam.z / home.z, phone = S.W < 600;
    const put = (el, p, w, alpha, go, opts = {}) => {
      const label = el.lastElementChild, h = w * 110 / 148, lh = phone ? 16 : 19, tw = Math.max(w, label.textContent.length * (phone ? 6.4 : 8));
      const r = { x0: p.x - w / 2, y0: p.y - h / 2, x1: p.x + w / 2, y1: p.y + h / 2 + lh };
      const room = { x0: p.x - tw / 2, y0: r.y0, x1: p.x + tw / 2, y1: r.y1 };
      const seen = r.x1 > -40 && r.x0 < S.W + 40 && r.y1 > -40 && r.y0 < S.H + 40;
      if (seen && alpha > .02 && shown.some(t => hits(room, t))) alpha = 0;
      el.hidden = !seen; el.style.opacity = alpha.toFixed(3); el.classList.toggle('faded', alpha < .02);
      el.style.width = w.toFixed(1) + 'px'; el.style.transform = `translate(${r.x0.toFixed(1)}px, ${r.y0.toFixed(1)}px)`;
      if (!seen || alpha < .5) return false;
      shown.push(room); boxes.push({ ...r, go }); return r;
    };
    lines.replaceChildren();
    const segment = (a, b, cls) => { const l = document.createElementNS(lines.namespaceURI, 'line'); for (const [k, v] of Object.entries({ x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: cls })) l.setAttribute(k, v); lines.append(l); };
    const screen = (x, y) => { const o = world.position(0), w = world.worldPosition(0); return { x: o.x + (x - w.x) * cam.z, y: o.y + (y - w.y) * cam.z }; };
    // First the branches: they own the first view and hand over to the landmarks as the map comes closer.
    const catAlpha = 1 - smooth(1.6, 2.1, ratio);
    for (const k of cats) {
      if (!k.spot || catAlpha < .02) { k.el.hidden = true; continue; }
      k.el.style.setProperty('--tint', S.colors[model.nodes[k.v].branch]);
      put(k.el, screen(k.spot.x, k.spot.y), soft(k.spot.w * cam.z, S.W * .6), catAlpha, k.toBranch);
      // While any of the drawing is on screen its own name stands in for the map's, so a branch is never named twice.
      if (!k.el.hidden && +k.el.style.opacity > .02) S.named.add(k.v);
    }
    const pts = core.map(id => world.worldPosition(nodeOf.get(id)));
    const mid = screen(pts.reduce((s, p) => s + p.x, 0) / pts.length, pts.reduce((s, p) => s + p.y, 0) / pts.length);
    const signAlpha = smooth(1.6, 2.1, ratio) * (1 - smooth(3.4, 4.6, ratio));
    if (signAlpha < .02) region.hidden = true;
    else put(region, mid, soft(100 * ratio / 2, phone ? 120 : 190), signAlpha, toRegion);
    const drawn = new Map();
    for (const m of [...marks].sort((a, b) => a.c.level - b.c.level)) {
      const at = FROM[Math.min(3, m.c.level)], alpha = smooth(at * .8, at * 1.15, ratio);
      if (alpha < .02 || S.sel === m.i) { m.el.hidden = true; continue; }
      // A fixed size in the world: 64px (44 on a phone) when it first appears, then it follows the zoom.
      const p = world.position(m.i), w = soft((phone ? 46 : 66) * ratio / at, phone ? 130 : 210);
      const r = put(m.el, p, w, alpha, () => open(m.c.id, m.el));
      if (!r) continue;
      S.marked.add(m.i); drawn.set(m.c.id, { x: p.x, y: p.y, w });
    }
    // Close enough to read: the relations between visible landmarks, worded on the line.
    if (ratio >= FROM[2]) for (const l of data.links) {
      const a = drawn.get(l.from), b = drawn.get(l.to); if (!a || !b) continue;
      const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy), W = (a.w + b.w) / 2; if (d < W * 1.5 || d > W * 4) continue; // long lines cross everything and read as noise
      const cut = t => ({ x: a.x + dx * t, y: a.y + dy * t }), pad = Math.min(.42, W * .6 / d);
      const m = cut(.5), w = l.verb.length * 6.2 + 12, label = { x0: m.x - w / 2, x1: m.x + w / 2, y0: m.y - 9, y1: m.y + 9 };
      if (shown.some(t => hits(label, t))) continue;
      shown.push(label); segment(cut(pad), cut(1 - pad), 'rv-link');
      const t = document.createElementNS(lines.namespaceURI, 'text'); t.setAttribute('x', m.x); t.setAttribute('y', m.y + 4); t.textContent = l.verb + ' ' + (dx >= 0 ? '→' : '←'); lines.append(t);
    }
    S.reservedAt = -1e9;
  }
  let key = '';
  world.on('drawn', () => {
    const S = world.state, c = world.camera;
    const k = [c.x.toFixed(1), c.y.toFixed(1), c.z.toFixed(4), S.W, S.H, S.left, S.inset, S.sel, !!S.outline, document.body.classList.contains('noting'), look, S.regions.length].join();
    if (k !== key) { key = k; S.labelKey = ''; place(); world.invalidate(); }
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
