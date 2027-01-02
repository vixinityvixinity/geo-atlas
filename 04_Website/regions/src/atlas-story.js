// River pilot: a concept the pilot covers offers its story from its panel: what leads to it, what it leads to,
// and its parts. Nothing is drawn on the map itself.
// Content: 03_Atlas_Core/proposals/river-story-01 (candidate links, not yet in Core).
function startStory() {
  if (typeof ATLAS_STORY === 'undefined' || !model) return;
  const data = ATLAS_STORY, byId = new Map(data.concepts.map(c => [c.id, c]));
  const nodeOf = new Map(model.nodes.map((n, i) => [n.id, i]));
  if (data.concepts.some(c => !nodeOf.has(c.id))) return; // not the Core map
  const make = (tag, cls, parent, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; parent?.append(e); return e; };
  const tap = (cls, parent, label) => { const b = make('button', cls, parent, label); b.type = 'button'; return b; };
  const drawing = (c, cls) => riverArt(c.art, cls);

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
  api.story = { open, close, has: id => byId.has(id), get trail() { return [...trail]; } };
}
// The concept panel offers the story for the concepts the pilot covers.
function storyButton(id, parent) {
  if (!api.story?.has(id)) return;
  button('See how it connects', () => api.story.open(id), parent, 'rv-read');
}
