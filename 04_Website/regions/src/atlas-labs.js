// GeoLab inside the atlas. A lab opens the way a diagram does: a movable, resizable window beside its concept on desktop
// (the map stays alive behind it), a card over the lower part of the map on phones. Lab pages are packaged as inert text
// and only parsed into an iframe when one is opened, so startup cost is unchanged.
const labPages = (() => { let cache = null; return () => cache || (cache = JSON.parse($('atlas-lab-pages')?.textContent || '{}')); })();
const labCards = new Map(); // asset id -> its window or card
const LAB_ASSETS = () => (original && original.assets || []).filter(a => a.kind === 'simulation' && a.status === 'integrated' && /^geolab\/[\w-]+\.html$/.test(a.file || ''));
const labFrame = (asset, parent) => {
  const f = document.createElement('iframe'); f.title = asset.caption_en; f.loading = 'lazy'; f.className = 'lab-frame';
  f.setAttribute('sandbox', 'allow-scripts allow-same-origin');
  const html = labPages()[asset.file]; if (html) f.srcdoc = html; else f.src = asset.file;
  parent.append(f); return f;
};
function closeLab(id) { const c = labCards.get(id); if (!c) return; cancelAnimationFrame(c._raf); c.remove(); labCards.delete(id); document.body.classList.toggle('lab-up', [...labCards.values()].some(x => x._asset)); for (const w of conceptWins.values()) if (w._lab === c) w._lab = null; }
function closeLabsOf(w) { if (w._lab) { for (const [id, c] of labCards) if (c === w._lab) labCards.delete(id); w._lab.remove(); w._lab = null; } }
function openLab(asset) {
  const done = labCards.get(asset.id);
  if (done) { done.hidden = false; done.style.zIndex = ++topZ; done.classList.add('nudge'); setTimeout(() => done.classList.remove('nudge'), 500); return; }
  if (mobile.matches) return openLabCard(asset);
  const cw = conceptWins.get(world.selected), a = freeArea(), size = loadPref('tgeo.size.lab');
  const width = Math.min(size ? size.w : 760, a.right - a.left), height = Math.max(300, Math.min(size ? size.h : 560, a.bottom - a.top));
  // wide enough to use, clear of every open window and of the node: try wide first, narrow only when nothing wide is free
  const cands = [], want = { x: a.right - width, y: a.top };
  for (const w of [...new Set([width, 640, 520, 420, 340].map(v => Math.min(width, v)))]) {
    const h = Math.min(height, a.bottom - a.top);
    for (let x = a.left; x <= a.right - w + .5; x += 32) for (let y = a.top; y <= a.bottom - h + .5; y += 32) cands.push({ l: x, t: y, r: x + w, b: y + h, cost: (width - w) * .6 });
  }
  if (!cands.length) cands.push({ l: a.left, t: a.top, r: a.left + width, b: a.top + height });
  const spot = bestRect(cands, a, nodeSpot(world.selected), obstacles(null), want);
  // reuses the diagram window, so it drags, resizes and clamps exactly like one
  const lw = element('section', '', $('stage'), 'diagram-window lab-window glass'); lw.setAttribute('aria-label', asset.caption_en); lw._lab = asset.id;
  const bar = element('header', '', lw, 'drag-handle'); element('b', asset.caption_en, bar);
  button('×', () => closeLab(asset.id), bar, 'win-close').setAttribute('aria-label', 'Close lab');
  const body = element('div', '', lw, 'lab-body'); labFrame(asset, body);
  lw.style.width = (spot.r - spot.l) + 'px'; lw.style.height = (spot.b - spot.t) + 'px';
  placeAt(lw, spot, nodeSpot(world.selected)); lw.style.zIndex = ++topZ;
  draggable(lw, 'lab', bar, null, false);
  makeResizable(lw, { place: (el, x, y) => place(el, x, y), onEnd: clampInto, enabled: () => !mobile.matches });
  new ResizeObserver(() => { if (lw.offsetWidth) { if (lw._sized) storePref('tgeo.size.lab', { w: lw.offsetWidth, h: lw.offsetHeight }); lw._sized = true; } }).observe(lw);
  lw.addEventListener('pointerdown', () => { lw.style.zIndex = ++topZ; });
  labCards.set(asset.id, lw); if (cw) { closeLabsOf(cw); cw._lab = lw; labCards.set(asset.id, lw); }
  requestAnimationFrame(() => { clampInto(lw); panNodeClear(world.selected); }); // after the lab has its place: slide the map if it still covers the node
}
// Phone: a card over the lower map (the map keeps running above it). The card is one full-height sheet moved with translateY, so it can
// follow the finger from the grabber or the title bar, settle on half / full / closed by release velocity (the same spring as the concept
// sheet), be caught mid-flight by a new touch, and close when flung down. A tap on the grabber still toggles half and full.
const labStops = () => ({ full: 0, half: Math.round(innerHeight * .42), closed: innerHeight });
function labPaint(card, y) { card._y = y; card.style.transform = 'translateY(' + y + 'px)'; }
function labSettle(card, stop) { // stop: 'full' | 'half' | 'closed'
  const target = labStops()[stop]; card._stop = stop; cancelAnimationFrame(card._raf); card._time = 0;
  const done = () => { card._raf = 0; labPaint(card, target); card.style.setProperty('--lab-hide', (stop === 'closed' ? 0 : target) + 'px'); card.classList.toggle('is-full', stop === 'full'); if (stop === 'closed') closeLab(card._asset.id); };
  if (reduced.matches) return done();
  const step = now => {
    const dt = card._time ? Math.min(.05, (now - card._time) / 1000) : 1 / 60; card._time = now;
    [card._y, card._vy] = spring(card._y, card._vy || 0, target, dt, 19);
    if (Math.abs(card._y - target) < .4 && Math.abs(card._vy) < 5) return done();
    labPaint(card, card._y); card._raf = requestAnimationFrame(step);
  };
  card._raf = requestAnimationFrame(step);
}
function labDrag(card, bar) {
  let g = null;
  bar.addEventListener('pointerdown', e => {
    if (e.button !== 0 || g || e.target.closest('.win-close')) return;
    cancelAnimationFrame(card._raf); card._raf = 0; card._time = 0; // catch it mid-flight
    g = { id: e.pointerId, start: e.clientY, origin: card._y, samples: [], moved: false }; sample(g.samples, 0, e.clientY, e.timeStamp);
    bar.setPointerCapture(e.pointerId);
  });
  bar.addEventListener('pointermove', e => {
    if (!g || g.id !== e.pointerId) return;
    const d = e.clientY - g.start; if (!g.moved && Math.abs(d) < 6) return;
    if (!g.moved) { card.classList.add('dragging'); card.style.setProperty('--lab-hide', '0px'); } g.moved = true; // lay the lab out for full height while it moves, so lifting never reveals a blank lower part
    sample(g.samples, 0, e.clientY, e.timeStamp);
    const raw = g.origin + d, hard = clamp(raw, 0, innerHeight);
    labPaint(card, hard + soften(raw - hard, 85));
  });
  const end = e => {
    if (!g || g.id !== e.pointerId) return; const m = g; g = null; card.classList.remove('dragging');
    if (!m.moved) { if (e.type === 'pointerup' && e.target.closest('.lab-grab')) labSettle(card, card._stop === 'full' ? 'half' : 'full'); else labSettle(card, card._stop); return; }
    if (e.type !== 'pointerup') return labSettle(card, card._stop);
    const v = clamp(velocity(m.samples, e.timeStamp).y, -1800, 1800); card._vy = v;
    const aim = card._y + v * .17, st = labStops(), stops = ['full', 'half', 'closed'];
    labSettle(card, stops.reduce((a, b) => Math.abs(st[b] - aim) < Math.abs(st[a] - aim) ? b : a));
  };
  for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) bar.addEventListener(ev, end);
}
function openLabCard(asset) {
  const card = element('section', '', document.body, 'lab-card glass'); card.setAttribute('role', 'dialog'); card.setAttribute('aria-label', asset.caption_en); card._asset = asset;
  const bar = element('header', '', card);
  const grab = element('span', '', bar, 'lab-grab'); grab.setAttribute('role', 'button'); grab.setAttribute('aria-label', 'Drag to resize or close the lab; tap to expand or shrink');
  element('b', asset.caption_en, bar);
  button('×', () => labSettle(card, 'closed'), bar, 'win-close').setAttribute('aria-label', 'Close lab');
  labFrame(asset, element('div', '', card, 'lab-body'));
  card.style.zIndex = 30; labCards.set(asset.id, card); document.body.classList.add('lab-up');
  labDrag(card, bar); labPaint(card, innerHeight); card._stop = 'half'; card._vy = 0;
  requestAnimationFrame(() => labSettle(card, 'half'));
  addEventListener('resize', () => { if (card.isConnected && !card.classList.contains('dragging') && !card._raf) { labPaint(card, labStops()[card._stop]); card.style.setProperty('--lab-hide', labStops()[card._stop] + 'px'); } });
}
// Labs entry beside the map tools: every lab, each opening on its first concept.
(() => {
  const labs = LAB_ASSETS(), btn = $('labsTool'); if (!btn || !labs.length) return;
  btn.hidden = false;
  let menu = null;
  const close = () => { menu?.remove(); menu = null; btn.setAttribute('aria-expanded', 'false'); };
  btn.addEventListener('click', e => {
    e.stopPropagation(); if (menu) return close();
    menu = element('div', '', btn.parentElement, 'glass labs-menu'); menu.setAttribute('role', 'menu');
    for (const a of labs) { const row = button('', () => { close(); const first = (a.nodes || [])[0]; if (first && world.selected !== (model.index ? model.index.get(first) : -1)) locate(first); setTimeout(() => openLab(a), 60); }, menu, 'labs-item'); row.setAttribute('role', 'menuitem'); element('b', a.caption_en, row); element('span', (a.nodes || []).length + ' concepts', row); }
    btn.setAttribute('aria-expanded', 'true');
  });
  document.addEventListener('pointerdown', e => { if (menu && !menu.contains(e.target) && e.target !== btn) close(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && menu) close(); });
})();
