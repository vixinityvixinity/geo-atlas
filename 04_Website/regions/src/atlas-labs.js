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
function closeLab(id) { const c = labCards.get(id); if (!c) return; c.remove(); labCards.delete(id); for (const w of conceptWins.values()) if (w._lab === c) w._lab = null; }
function closeLabsOf(w) { if (w._lab) { for (const [id, c] of labCards) if (c === w._lab) labCards.delete(id); w._lab.remove(); w._lab = null; } }
function openLab(asset) {
  const done = labCards.get(asset.id);
  if (done) { done.hidden = false; done.style.zIndex = ++topZ; done.classList.add('nudge'); setTimeout(() => done.classList.remove('nudge'), 500); return; }
  if (mobile.matches) return openLabCard(asset);
  const cw = conceptWins.get(world.selected), a = freeArea(), size = loadPref('tgeo.size.lab');
  const width = Math.min(size ? size.w : 760, a.right - a.left), height = Math.max(300, Math.min(size ? size.h : 560, a.bottom - a.top));
  // wide enough to use, clear of every open window and of the node: try wide first, narrow only when nothing wide is free
  const cands = [], want = { x: a.right - width, y: a.top };
  for (const w of [width, Math.min(width, 640), Math.min(width, 520)]) {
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
  requestAnimationFrame(() => clampInto(lw));
}
// Phone: a card over the lower map (the map keeps running above it); the grabber toggles half and full height.
function openLabCard(asset) {
  const card = element('section', '', document.body, 'lab-card glass'); card.setAttribute('role', 'dialog'); card.setAttribute('aria-label', asset.caption_en);
  const bar = element('header', '', card);
  const grab = button('', () => card.classList.toggle('full'), bar, 'lab-grab'); grab.setAttribute('aria-label', 'Expand or shrink the lab');
  element('b', asset.caption_en, bar);
  button('×', () => closeLab(asset.id), bar, 'win-close').setAttribute('aria-label', 'Close lab');
  labFrame(asset, element('div', '', card, 'lab-body'));
  card.style.zIndex = 30; labCards.set(asset.id, card);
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
