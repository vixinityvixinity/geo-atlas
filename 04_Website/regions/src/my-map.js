// My map: the reader's own ideas and links, typed or dragged, kept on this device.
//
// A personal layer beside the atlas, never part of it: nothing here enters Core, takes a permanent ID or moves an
// atlas point. The first half is plain logic (reading typed lines, matching names, editing, placing) with no page
// or geography in it; the second half draws it over the map, or on a blank map of the reader's own.
(() => {
  'use strict';
  const KEY = 'tgeo.my-maps';
  const RELATIONS = ['causes', 'leads to', 'affects', 'increases', 'decreases', 'prevents', 'needs',
    'is part of', 'is a type of', 'is an example of', 'is related to'];
  const SYMMETRIC = new Set(['is related to']);

  // ---------------------------------------------------------------- reading typed lines
  // [words as typed, relation stored, true when the sentence runs backwards]
  const PHRASES = [
    ['is caused by', 'causes', true], ['are caused by', 'causes', true], ['caused by', 'causes', true], ['results from', 'causes', true],
    ['causes', 'causes'], ['cause', 'causes'], ['leads to', 'leads to'], ['lead to', 'leads to'], ['results in', 'leads to'], ['result in', 'leads to'],
    ['affects', 'affects'], ['affect', 'affects'], ['influences', 'affects'], ['increases', 'increases'], ['decreases', 'decreases'], ['reduces', 'decreases'],
    ['prevents', 'prevents'], ['needs', 'needs'], ['requires', 'needs'], ['depends on', 'needs'],
    ['brings', 'brings'], ['creates', 'creates'], ['produces', 'produces'], ['drives', 'drives'], ['controls', 'controls'],
    ['is part of', 'is part of'], ['are part of', 'is part of'], ['part of', 'is part of'],
    ['is a type of', 'is a type of'], ['is a kind of', 'is a type of'], ['type of', 'is a type of'], ['kind of', 'is a type of'],
    ['is an example of', 'is an example of'], ['example of', 'is an example of'],
    ['is related to', 'is related to'], ['relates to', 'is related to'], ['related to', 'is related to'], ['linked to', 'is related to'], ['links to', 'is related to'],
    ['is a', 'is a type of'], ['is an', 'is a type of'],
  ];
  const phraseFinders = PHRASES.map(([words, rel, back]) => ({ re: new RegExp('\\s' + words.replaceAll(' ', '\\s+') + '\\s', 'i'), rel, back }));
  const ARROW = /\s*(<-|←|--?\s*[^<>→←]*?\s*-?->|->|=>|→|\s--\s)\s*/;
  const tidy = s => s.replace(/\s+/g, ' ').trim().slice(0, 120);

  // One line -> [{from, rel, to}] links, or [{name}] for a single idea. known(name) keeps a whole name that happens to
  // contain a link word from being cut in two.
  function parseLine(line, known = () => false) {
    const text = tidy(line.replace(/^\s*(?:[-*•]\s+|\d+[.)]\s+)/, '').replace(/[.;]\s*$/, ''));
    if (!text) return [];
    if (known(text)) return [{ name: text }];
    const parts = text.split(ARROW);
    if (parts.length > 1) {
      const out = [];
      for (let k = 1; k < parts.length; k += 2) {
        const mark = parts[k].trim(), left = tidy(parts[k - 1]), right = tidy(parts[k + 1]);
        if (!left || !right) continue;
        const word = tidy(mark.replace(/(-*->|=>|→)$/, '').replace(/^-+|-+$/g, ''));
        if (mark === '<-' || mark === '←') out.push({ from: right, rel: 'leads to', to: left });
        else out.push({ from: left, rel: word || (mark === '--' ? 'is related to' : 'leads to'), to: right });
      }
      if (out.length) return out;
    }
    const spaced = ' ' + text + ' ';
    let best = null;
    for (const f of phraseFinders) {
      const m = f.re.exec(spaced);
      // The earliest link word wins; at the same place the longer phrase does.
      if (m && (!best || m.index < best.m.index || (m.index === best.m.index && m[0].length > best.m[0].length))) best = { f, m };
    }
    if (best) {
      const left = tidy(spaced.slice(0, best.m.index)), right = tidy(spaced.slice(best.m.index + best.m[0].length));
      if (left && right) return [best.f.back ? { from: right, rel: best.f.rel, to: left } : { from: left, rel: best.f.rel, to: right }];
    }
    return [{ name: text }];
  }

  // ---------------------------------------------------------------- matching names
  const fold = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[-‐-―_]/g, ' ').replace(/\s+/g, ' ').trim();
  const bare = s => fold(s).replace(/^(the|a|an) /, '');
  // Near forms of the last word: plural and -ing. A match through these is offered, and the reader can refuse it.
  function forms(s) {
    const out = [s];
    if (/ies$/.test(s)) out.push(s.slice(0, -3) + 'y');
    if (/es$/.test(s)) out.push(s.slice(0, -2));
    if (/s$/.test(s) && !/ss$/.test(s)) out.push(s.slice(0, -1));
    if (/[a-z]{3}ing$/.test(s)) out.push(s.slice(0, -3));
    out.push(s + 's', s + 'es', s + 'ing');
    if (/y$/.test(s)) out.push(s.slice(0, -1) + 'ies');
    return out;
  }
  // names: iterable of [ref, name]. The first entry for a name wins, so list preferred refs first.
  function nameIndex(names) {
    const map = new Map();
    for (const [ref, name] of names) { const k = name && bare(name); if (k && !map.has(k)) map.set(k, ref); }
    return {
      find(name) {
        const k = bare(name);
        if (map.has(k)) return { ref: map.get(k), exact: true };
        for (const f of forms(k)) if (map.has(f)) return { ref: map.get(f), exact: false };
        return null;
      },
      has: name => map.has(bare(name)),
    };
  }

  // ---------------------------------------------------------------- the map itself
  const uid = () => Array.from(crypto.getRandomValues(new Uint8Array(6)), b => b.toString(16).padStart(2, '0')).join('');
  const emptyMap = name => ({ name, nodes: {}, links: {} });
  const emptyStore = () => ({ mymap: 1, current: 'atlas', hidden: false, maps: { atlas: emptyMap('On the atlas') } });
  const str = (v, max = 120) => typeof v === 'string' && v.length > 0 && v.length <= max;
  // Keeps only well-formed entries, so a damaged or hand-edited file cannot break drawing.
  function clean(data) {
    if (data?.mymap !== 1 || typeof data.maps !== 'object' || !data.maps) throw new Error('Not a My map file');
    const out = emptyStore();
    for (const [key, m] of Object.entries(data.maps)) {
      if (!/^[\w-]{1,32}$/.test(key) || key === '__proto__' || !m) continue;
      const map = key === 'atlas' ? out.maps.atlas : out.maps[key] = emptyMap(str(m.name) ? m.name : 'My map');
      for (const n of Object.values(m.nodes || {})) {
        if (!/^m:[0-9a-f]{12}$/.test(n?.id) || !str(n.name) || !Number.isFinite(n.x) || !Number.isFinite(n.y)) continue;
        const at = str(n.at?.id) && Number.isFinite(n.at.dx) && Number.isFinite(n.at.dy) ? { id: n.at.id, dx: n.at.dx, dy: n.at.dy } : null;
        map.nodes[n.id] = { id: n.id, name: n.name, x: n.x, y: n.y, ...(at && { at }) };
      }
      const end = r => typeof r === 'string' && (map.nodes[r] || (key === 'atlas' && /^a:[\w-]+$/.test(r)));
      for (const l of Object.values(m.links || {})) {
        if (/^l:[0-9a-f]{12}$/.test(l?.id) && end(l.from) && end(l.to) && l.from !== l.to && str(l.rel, 60)) map.links[l.id] = { id: l.id, from: l.from, to: l.to, rel: l.rel };
      }
    }
    if (str(data.current) && Object.hasOwn(out.maps, data.current)) out.current = data.current;
    out.hidden = data.hidden === true;
    return out;
  }
  // Adds what the file has and this device does not; nothing already here is overwritten.
  function mergeStore(into, data) {
    const from = clean(data);
    let added = 0;
    for (const [key, m] of Object.entries(from.maps)) {
      const map = into.maps[key] ||= emptyMap(m.name);
      for (const part of ['nodes', 'links']) for (const [id, v] of Object.entries(m[part])) if (!map[part][id]) { map[part][id] = v; added++; }
    }
    return added;
  }
  function addLink(map, from, to, rel) {
    if (from === to) return null;
    const same = Object.values(map.links).find(l => l.rel === rel && ((l.from === from && l.to === to) || (SYMMETRIC.has(rel) && l.from === to && l.to === from)));
    if (same) return null;
    const id = 'l:' + uid();
    return map.links[id] = { id, from, to, rel };
  }
  function removeNode(map, id) {
    delete map.nodes[id];
    for (const l of Object.values(map.links)) if (l.from === id || l.to === id) delete map.links[l.id];
  }

  // What the text means, before anything is added. find(name) returns {ref, exact} or null.
  // Returns {ideas: Map(key -> {name, match, keep}), rows: [{from: key, rel, to: key} | {name: key}]}.
  function plan(text, find, known) {
    const ideas = new Map(), rows = [];
    const idea = name => {
      const key = bare(name);
      if (!ideas.has(key)) ideas.set(key, { name, match: find(name), keep: false });
      return key;
    };
    for (const line of text.split(/\r?\n/).slice(0, 500)) for (const r of parseLine(line, known)) {
      if (r.name) rows.push({ name: idea(r.name) });
      else { const from = idea(r.from), to = idea(r.to); if (from !== to) rows.push({ from, rel: r.rel, to }); }
    }
    return { ideas, rows };
  }

  // The first free spot at or around `want`, on a widening oval so side-by-side names do not collide.
  function freeSpot(want, taken, gapX, gapY) {
    const clear = p => taken.every(q => Math.abs(q.x - p.x) >= gapX || Math.abs(q.y - p.y) >= gapY);
    if (clear(want)) return want;
    for (let ring = 1; ring < 60; ring++) for (let k = 0; k < ring * 8; k++) {
      const a = Math.PI / 2 + k / (ring * 8) * Math.PI * 2, p = { x: want.x + Math.cos(a) * gapX * ring * .8, y: want.y + Math.sin(a) * gapY * ring };
      if (clear(p)) return p;
    }
    return { x: want.x, y: want.y + gapY * 60 };
  }

  // Applies a plan. New ideas go beside what they link to (causes on the left, effects on the right), else near
  // `home`; existing points never move. posOf(ref) gives where an existing ref is. Returns what was created.
  function apply(map, { ideas, rows }, { posOf, home, gapX, gapY, taken, anchor }) {
    const ref = new Map(), at = new Map(), made = { nodes: [], links: [] };
    for (const [key, i] of ideas) if (i.match && !i.keep) { ref.set(key, i.match.ref); at.set(key, posOf(i.match.ref)); }
    const spots = taken.slice();
    const create = (key, want) => {
      const p = freeSpot(want, spots, gapX, gapY), id = 'm:' + uid();
      spots.push(p);
      map.nodes[id] = { id, name: ideas.get(key).name, x: p.x, y: p.y };
      const a = anchor?.(p); if (a) map.nodes[id].at = a;
      ref.set(key, id); at.set(key, p); made.nodes.push(id);
    };
    const links = rows.filter(r => r.rel), waiting = () => links.filter(r => ref.has(r.from) !== ref.has(r.to));
    for (;;) {
      const r = waiting()[0];
      if (r) {
        if (ref.has(r.from)) create(r.to, { x: at.get(r.from).x + gapX * 1.15, y: at.get(r.from).y });
        else create(r.from, { x: at.get(r.to).x - gapX * 1.15, y: at.get(r.to).y });
        continue;
      }
      const alone = [...ideas.keys()].find(k => !ref.has(k));
      if (alone === undefined) break;
      create(alone, home);
    }
    for (const r of links) { const l = addLink(map, ref.get(r.from), ref.get(r.to), r.rel); if (l) made.links.push(l.id); }
    return made;
  }

  // The map as lines that can be pasted back in.
  function asText(map, nameOf) {
    const used = new Set(), lines = [];
    for (const l of Object.values(map.links)) {
      used.add(l.from); used.add(l.to);
      lines.push(PHRASES.some(p => p[0] === l.rel && !p[2]) ? `${nameOf(l.from)} ${l.rel} ${nameOf(l.to)}` : `${nameOf(l.from)} -${l.rel}-> ${nameOf(l.to)}`);
    }
    for (const n of Object.values(map.nodes)) if (!used.has(n.id)) lines.push(n.name);
    return lines.join('\n');
  }

  const logic = { RELATIONS, parseLine, nameIndex, plan, apply, clean, mergeStore, addLink, removeNode, freeSpot, asText, emptyStore, emptyMap };
  if (typeof module === 'object' && module.exports) { module.exports = logic; return; }

  // ---------------------------------------------------------------- on the page
  const NS = 'http://www.w3.org/2000/svg';
  function create({ world, canvas, model, indexOf, element, button, launch, reveal }) {
    const workspace = document.getElementById('workspace'), stage = document.getElementById('stage');
    let store = emptyStore(), problem = '';
    try { const saved = localStorage.getItem(KEY); if (saved) store = clean(JSON.parse(saved)); }
    catch { problem = 'Saved maps could not be read. They were left untouched.'; }
    const unreadable = Boolean(problem);
    let editing = false, selected = null, pending = null, drag = null, pinch = null, cam = { x: 0, y: 0, z: 1 };
    const past = new Map(); // map key -> earlier states, for Undo

    const map = () => store.maps[store.current];
    const onAtlas = () => store.current === 'atlas';
    const blank = () => editing && !onAtlas();
    const shownMap = () => (blank() ? map() : store.maps.atlas);
    function save() {
      if (unreadable) return; // never write over data that could not be read
      try { localStorage.setItem(KEY, JSON.stringify(store)); problem = ''; }
      catch { problem = 'This browser is not saving. Use “Copy as text” before closing.'; }
    }
    function change(work) {
      const key = store.current, before = JSON.stringify(map());
      const result = work(map());
      if (JSON.stringify(map()) !== before) {
        if (!past.has(key)) past.set(key, []);
        const list = past.get(key); list.push(before); if (list.length > 100) list.shift();
        save();
      }
      render();
      return result;
    }
    function undo() {
      const list = past.get(store.current);
      if (!list?.length) return;
      store.maps[store.current] = JSON.parse(list.pop());
      selected = pending = null; save(); render(); say('Undone');
    }

    // ---- the atlas, as far as this layer needs it
    let atlasNames = null, namedModel = null;
    const atlasLabel = i => { const n = model().nodes[i], l = n.label || {}; return l.en || l.th || n.id; };
    const atlasIndex = ref => indexOf(ref.slice(2));
    function atlasIndexOfNames() {
      if (namedModel === model() && atlasNames) return atlasNames;
      namedModel = model();
      const nodes = namedModel.nodes, byWeight = nodes.map(n => n.i).sort((a, b) => nodes[b].imp - nodes[a].imp), names = [];
      for (const i of byWeight) { names.push(['a:' + nodes[i].id, atlasLabel(i)]); if (nodes[i].label?.th) names.push(['a:' + nodes[i].id, nodes[i].label.th]); }
      for (const i of byWeight) for (const a of nodes[i].concept?.aliases || []) names.push(['a:' + nodes[i].id, a]);
      return atlasNames = names;
    }
    const names = () => [...Object.values(map().nodes).map(n => [n.id, n.name]), ...(onAtlas() ? atlasIndexOfNames() : [])];
    const exists = ref => ref.startsWith('m:') ? Boolean(map().nodes[ref]) : onAtlas() && atlasIndex(ref) !== undefined;
    function nameOf(ref, m = shownMap()) {
      if (ref.startsWith('m:')) return m.nodes[ref]?.name || '';
      const i = atlasIndex(ref);
      return i === undefined ? '(no longer in the atlas)' : atlasLabel(i);
    }
    // Map position of a ref. An idea on the atlas stays beside the concept it was added next to.
    function posOf(ref, m = shownMap()) {
      if (ref.startsWith('m:')) {
        const n = m.nodes[ref]; if (!n) return null;
        const i = n.at && indexOf(n.at.id);
        if (i !== undefined && i !== null) { const p = world.worldPosition(i); return { x: p.x + n.at.dx, y: p.y + n.at.dy }; }
        return { x: n.x, y: n.y };
      }
      const i = atlasIndex(ref);
      return i === undefined ? null : world.worldPosition(i);
    }
    function anchor(p) {
      let best = -1, near = Infinity;
      const nodes = model().nodes;
      for (let i = 0; i < nodes.length; i++) { const q = world.worldPosition(i), d = (q.x - p.x) ** 2 + (q.y - p.y) ** 2; if (d < near) { near = d; best = i; } }
      if (best < 0) return null;
      const q = world.worldPosition(best);
      return { id: nodes[best].id, dx: p.x - q.x, dy: p.y - q.y };
    }

    // ---- camera: the atlas map's, or this layer's own for a blank map
    const size = () => stage.getBoundingClientRect();
    const camNow = () => blank() ? { x: size().width / 2 - cam.x * cam.z, y: size().height / 2 - cam.y * cam.z, z: cam.z } : world.origin();
    const toScreen = p => { const o = camNow(); return { x: o.x + p.x * o.z, y: o.y + p.y * o.z }; };
    const toMap = p => { const o = camNow(); return { x: (p.x - o.x) / o.z, y: (p.y - o.y) / o.z }; };
    function fitOwn() {
      const ps = Object.values(map().nodes);
      if (!ps.length) { cam = { x: 0, y: 0, z: 1 }; return; }
      const xs = ps.map(p => p.x), ys = ps.map(p => p.y), r = size();
      const w = Math.max(...xs) - Math.min(...xs) + 220, h = Math.max(...ys) - Math.min(...ys) + 260;
      cam = { x: (Math.max(...xs) + Math.min(...xs)) / 2, y: (Math.max(...ys) + Math.min(...ys)) / 2, z: Math.max(.25, Math.min(1.2, r.width / w, r.height / h)) };
    }
    function show(ids) { // bring newly added ideas into view
      const ps = ids.map(id => toScreen(posOf(id))), r = size();
      const inView = ps.every(p => p.x > 20 && p.x < r.width - 20 && p.y > 130 && p.y < r.height - 90);
      // On the atlas, names placed side by side only separate once the view is close enough to read them.
      if (!ps.length || (inView && (blank() || world.camera.z >= .9))) return;
      if (blank()) { fitOwn(); draw(); return; }
      const first = posOf(ids[0]);
      world.flyTo({ x: first.x, y: first.y, z: Math.max(world.camera.z, 1) });
    }

    // ---- drawing
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('class', 'mymap-layer'); svg.setAttribute('aria-hidden', 'true');
    stage.insertBefore(svg, canvas.nextSibling);
    const make = (tag, attrs, parent, text) => {
      const e = document.createElementNS(NS, tag);
      for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
      if (text !== undefined) e.textContent = text;
      parent.append(e); return e;
    };
    let drawnLinks = [], drawnNodes = new Map(), rubber = null;
    function render() {
      if (selected && !(selected.startsWith('l:') ? map().links[selected] : exists(selected))) selected = null;
      svg.replaceChildren(); drawnLinks = []; drawnNodes = new Map();
      const m = shownMap(), visible = editing || !store.hidden;
      svg.style.display = visible ? '' : 'none';
      if (!visible) { renderCard(); return; }
      const ends = new Set(Object.keys(m.nodes));
      for (const l of Object.values(m.links)) {
        if (!posOf(l.from, m) || !posOf(l.to, m)) continue;
        ends.add(l.from); ends.add(l.to);
        const g = make('g', { class: 'mm-link' + (selected === l.id ? ' picked' : ''), 'data-id': l.id }, svg);
        drawnLinks.push({ l, line: make('line', {}, g), head: SYMMETRIC.has(l.rel) ? null : make('path', {}, g), text: make('text', { 'text-anchor': 'middle' }, g, l.rel) });
      }
      if (selected && !selected.startsWith('l:')) ends.add(selected);
      for (const ref of ends) {
        if (!posOf(ref, m)) continue;
        const own = ref.startsWith('m:'), g = make('g', { class: 'mm-node' + (own ? ' own' : ' atlas') + (selected === ref ? ' picked' : ''), 'data-id': ref }, svg);
        make('circle', { r: own ? 8 : 11 }, g);
        const text = make('text', { y: own ? 24 : 27, 'text-anchor': 'middle' }, g, nameOf(ref, m));
        drawnNodes.set(ref, { g, text });
      }
      rubber = make('line', { class: 'mm-rubber' }, svg); rubber.style.display = 'none';
      draw(); renderCard();
    }
    function draw() {
      if (svg.style.display === 'none') return;
      const m = shownMap(), far = camNow().z < .45;
      svg.classList.toggle('far', far && !blank());
      for (const [ref, d] of drawnNodes) { const p = toScreen(posOf(ref, m)); d.g.setAttribute('transform', `translate(${p.x} ${p.y})`); }
      for (const d of drawnLinks) {
        const a = toScreen(posOf(d.l.from, m)), b = toScreen(posOf(d.l.to, m));
        const dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len, cut = Math.min(14, len / 3);
        const x1 = a.x + ux * cut, y1 = a.y + uy * cut, x2 = b.x - ux * cut, y2 = b.y - uy * cut;
        d.line.setAttribute('x1', x1); d.line.setAttribute('y1', y1); d.line.setAttribute('x2', x2); d.line.setAttribute('y2', y2);
        d.head?.setAttribute('d', `M${x2} ${y2}L${x2 - ux * 10 - uy * 5} ${y2 - uy * 10 + ux * 5}L${x2 - ux * 10 + uy * 5} ${y2 - uy * 10 - ux * 5}Z`);
        d.text.setAttribute('x', (a.x + b.x) / 2); d.text.setAttribute('y', (a.y + b.y) / 2 - 6);
      }
    }
    // A concept found with search while adding becomes the selected one, ready to link.
    let found = -1;
    world.watch(() => {
      draw();
      const i = world.selected;
      if (i === found) return;
      found = i;
      if (!editing || !onAtlas() || i < 0) return;
      selected = 'a:' + model().nodes[i].id; moving = null; menu.hidden = true; closePopup(); render(); reveal(i);
    });
    new ResizeObserver(() => draw()).observe(stage);

    // ---- controls
    const ui = element('div', '', stage, 'mymap-ui'); ui.hidden = true;
    const bar = element('div', '', ui, 'mymap-bar glass');
    const top = element('div', '', bar, 'mymap-row');
    const picker = element('select', '', top); picker.setAttribute('aria-label', 'Which map');
    const undoButton = button('Undo', undo, top);
    const more = button('More', () => { menu.hidden = !menu.hidden; more.setAttribute('aria-expanded', !menu.hidden); }, top); more.setAttribute('aria-expanded', 'false');
    button('Done', () => setEditing(false), top, 'mymap-done');
    const input = element('textarea', '', bar); input.rows = 1; input.setAttribute('aria-label', 'Add ideas or links');
    input.placeholder = 'Type an idea, or “A causes B”';
    const preview = element('div', '', bar, 'mymap-preview'); preview.hidden = true;
    const menu = element('div', '', bar, 'mymap-menu'); menu.hidden = true;
    const note = element('p', '', bar, 'mymap-note'); note.setAttribute('role', 'status');
    const card = element('div', '', ui, 'mymap-card glass'); card.hidden = true;
    const suggestions = element('datalist', '', ui); suggestions.id = 'mymapNames';
    let noteTimer = 0;
    function say(text) {
      clearTimeout(noteTimer); note.textContent = problem || text;
      if (text && !problem) noteTimer = setTimeout(() => { note.textContent = ''; }, 6000);
    }
    const hint = () => say(Object.keys(map().nodes).length || Object.keys(map().links).length ? ''
      : 'Tap empty space to add there. Drag from one idea to another to link them. Tap a concept first to drag from it.');

    function fillPicker() {
      picker.replaceChildren();
      for (const [key, m] of Object.entries(store.maps)) element('option', m.name, picker).value = key;
      element('option', '+ New blank map', picker).value = '+';
      picker.value = store.current;
    }
    function openMap(key) {
      store.current = key; selected = pending = null; closePreview(); menu.hidden = true; save();
      if (!onAtlas()) fitOwn();
      applyMode(); fillPicker(); render(); hint();
    }
    picker.onchange = () => {
      if (picker.value !== '+') return openMap(picker.value);
      const key = 'map-' + uid(), n = Object.keys(store.maps).length;
      store.maps[key] = emptyMap('My map ' + n); openMap(key); input.focus();
    };

    function renderMenu() {
      menu.replaceChildren();
      if (!onAtlas()) {
        const name = element('input', '', menu); name.value = map().name; name.setAttribute('aria-label', 'Map name'); name.maxLength = 60;
        name.onchange = () => { if (name.value.trim()) { map().name = name.value.trim(); save(); fillPicker(); } };
      }
      button('Copy as text', async () => {
        const text = asText(map(), ref => nameOf(ref, map()));
        try { await navigator.clipboard.writeText(text); say('Copied. Paste it into the box to add it again.'); }
        catch { input.value = text; grow(); say('Copy the text from the box.'); }
      }, menu);
      button('Save to a file', () => {
        const a = document.createElement('a'), url = URL.createObjectURL(new Blob([JSON.stringify(store)], { type: 'application/json' }));
        a.href = url; a.download = 'TGeo-my-maps-' + new Date().toISOString().slice(0, 10) + '.json';
        document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 60000);
      }, menu);
      button('Load a file', () => file.click(), menu);
      if (onAtlas()) {
        const b = button(store.hidden ? 'Show on the atlas after Done' : 'Hide on the atlas after Done', () => { store.hidden = !store.hidden; save(); renderMenu(); }, menu);
        b.setAttribute('aria-pressed', store.hidden);
      } else {
        const b = button('Delete this map', () => {
          if (b.dataset.sure) { delete store.maps[store.current]; past.delete(store.current); openMap('atlas'); }
          else { b.dataset.sure = '1'; b.textContent = 'Tap again to delete for good'; }
        }, menu, 'mymap-danger');
      }
    }
    more.addEventListener('click', renderMenu);
    const file = element('input', '', ui); file.type = 'file'; file.accept = '.json,application/json'; file.hidden = true;
    file.onchange = async () => {
      try {
        const n = mergeStore(store, JSON.parse(await file.files[0].text()));
        save(); fillPicker(); render(); say(n ? n + ' items added' : 'Nothing new in that file');
      } catch { say('That file is not a My map file.'); }
      file.value = '';
    };

    // ---- adding by typing
    const grow = () => { input.style.height = 'auto'; input.style.height = Math.min(input.scrollHeight + 2, 140) + 'px'; };
    let spot = null; // where the next typed idea goes, when the reader tapped a place
    function closePreview() { pending = null; preview.hidden = true; preview.replaceChildren(); }
    function read() {
      const index = nameIndex(names());
      return plan(input.value, index.find, index.has);
    }
    function submit() {
      if (pending) return commit(pending);
      const p = read();
      if (!p.ideas.size) return;
      const ideas = [...p.ideas.values()];
      // One plain new idea needs no second look; anything read as a link or matched is shown first.
      // So does the exact name of something already there: it is just shown.
      if (p.rows.length === 1 && ideas.length === 1 && (!ideas[0].match || ideas[0].match.exact)) return commit(p);
      pending = p; showPreview();
    }
    function showPreview() {
      preview.replaceChildren(); preview.hidden = false;
      const word = key => { const i = pending.ideas.get(key); return i.match && !i.keep ? nameOf(i.match.ref, map()) : i.name; };
      const list = element('ul', '', preview);
      for (const r of pending.rows.slice(0, 40)) element('li', r.rel ? `${word(r.from)}  —${r.rel}→  ${word(r.to)}` : `${word(r.name)} (no link word)`, list);
      if (pending.rows.length > 40) element('li', `and ${pending.rows.length - 40} more`, list);
      const where = i => i.match.ref.startsWith('a:') ? 'in the atlas' : 'already on this map';
      const same = [...pending.ideas.values()].filter(i => i.match?.exact);
      if (same.length) element('small', 'Already there, so linked to it: ' + same.slice(0, 12).map(i => nameOf(i.match.ref, map())).join(', ') + (same.length > 12 ? '…' : ''), preview);
      // Only a near match is a question; the same name is the same thing.
      const found = [...pending.ideas.values()].filter(i => i.match && !i.match.exact);
      for (const i of found.slice(0, 40)) {
        const row = element('label', '', preview), box = element('input', '', row); box.type = 'checkbox'; box.checked = !i.keep;
        row.append(` Treat “${i.name}” as “${nameOf(i.match.ref, map())}”, ${where(i)}`);
        box.onchange = () => { i.keep = !box.checked; showPreview(); };
      }
      const fresh = [...pending.ideas.values()].filter(i => !i.match || i.keep).length;
      const links = pending.rows.filter(r => r.rel).length;
      const actions = element('div', '', preview, 'mymap-row');
      button(`Add ${fresh} new ${fresh === 1 ? 'idea' : 'ideas'}, ${links} ${links === 1 ? 'link' : 'links'}`, () => commit(pending), actions, 'mymap-done');
      button('Cancel', () => { closePreview(); input.focus(); }, actions);
    }
    function commit(p) {
      const r = size(), z = camNow().z, k = Math.max(z, blank() ? .5 : 1);
      const home = spot || toMap({ x: r.width / 2, y: r.height * .45 });
      const first = !Object.keys(map().nodes).length;
      const made = change(m => apply(m, p, {
        posOf: ref => posOf(ref, m), home, gapX: 150 / k, gapY: 62 / k,
        taken: Object.keys(m.nodes).map(id => posOf(id, m)),
        anchor: onAtlas() ? anchor : null,
      }));
      input.value = ''; spot = null; grow(); closePreview();
      const there = p.ideas.size === 1 && !made.nodes.length ? [...p.ideas.values()][0].match?.ref : null;
      selected = p.ideas.size === 1 ? made.nodes[0] || there || null : null;
      render();
      say(made.nodes.length || made.links.length ? `Added ${made.nodes.length} new, ${made.links.length} ${made.links.length === 1 ? 'link' : 'links'}` : 'Already on the map');
      if (blank() && first) { fitOwn(); draw(); } else show(there ? [there] : made.nodes);
    }
    input.addEventListener('input', () => { closePreview(); grow(); });
    input.addEventListener('paste', () => setTimeout(() => { grow(); if (input.value.includes('\n')) submit(); }));
    input.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); submit(); }
      else if (e.key === 'Escape') { e.preventDefault(); if (pending) closePreview(); else { input.value = ''; spot = null; grow(); input.blur(); } }
    });

    // ---- the card for what is selected
    function relationPicker(parent, value, onPick) {
      const s = element('select', '', parent); s.setAttribute('aria-label', 'How they are related');
      for (const r of RELATIONS.includes(value) ? RELATIONS : [value, ...RELATIONS]) element('option', r, s).value = r;
      element('option', 'other words…', s).value = '+';
      s.value = value;
      s.onchange = () => {
        if (s.value !== '+') return onPick(s.value);
        const own = document.createElement('input'); own.placeholder = 'your words'; own.maxLength = 60; own.setAttribute('aria-label', 'Your words for the link');
        s.replaceWith(own); own.focus();
        own.onchange = () => { if (own.value.trim()) onPick(tidy(own.value)); };
      };
      return s;
    }
    function renderCard() {
      card.replaceChildren(); card.hidden = !editing || !selected;
      suggestions.replaceChildren();
      if (card.hidden) return;
      const m = map();
      const head = element('div', '', card, 'mymap-row');
      const close = () => button('Close', () => { selected = null; render(); }, head);
      if (selected.startsWith('l:')) {
        const l = m.links[selected];
        element('b', 'Link', head); close();
        const line = element('div', '', card, 'mymap-sentence');
        element('span', nameOf(l.from), line);
        relationPicker(line, l.rel, rel => change(mm => { mm.links[l.id].rel = rel; }));
        element('span', nameOf(l.to), line);
        const actions = element('div', '', card, 'mymap-row');
        button('Swap direction', () => change(mm => { const x = mm.links[l.id]; [x.from, x.to] = [x.to, x.from]; }), actions);
        button('Delete link', () => change(mm => { delete mm.links[l.id]; }), actions, 'mymap-danger');
        return;
      }
      const ref = selected, own = ref.startsWith('m:');
      if (own) {
        const name = element('input', '', head); name.value = m.nodes[ref].name; name.setAttribute('aria-label', 'Name'); name.maxLength = 120;
        name.onchange = () => { if (name.value.trim()) change(mm => { mm.nodes[ref].name = tidy(name.value); }); };
        name.onkeydown = e => { if (e.key === 'Enter') name.blur(); };
      } else element('b', nameOf(ref) + ' · in the atlas', head);
      close();
      for (const l of Object.values(m.links).filter(l => l.from === ref || l.to === ref).slice(0, 30)) {
        button(`${nameOf(l.from)} ${l.rel} ${nameOf(l.to)}`, () => { selected = l.id; render(); }, card, 'mymap-linkrow');
      }
      const add = element('form', '', card, 'mymap-sentence');
      let rel = 'causes';
      relationPicker(add, rel, v => { rel = v; const own2 = add.querySelector('input[aria-label="Your words for the link"]'); if (own2) own2.value = v; });
      const to = element('input', '', add); to.placeholder = 'another idea'; to.setAttribute('aria-label', 'Link to'); to.setAttribute('list', suggestions.id);
      button('Link', () => add.requestSubmit(), add);
      to.oninput = () => {
        suggestions.replaceChildren();
        const q = fold(to.value); if (q.length < 2) return;
        const seen = new Set();
        for (const [r, name] of names()) if (r !== ref && fold(name).includes(q) && !seen.has(r)) { seen.add(r); element('option', '', suggestions).value = name; if (seen.size === 8) break; }
      };
      add.onsubmit = e => {
        e.preventDefault();
        const name = tidy(to.value); if (!name) return;
        const typed = add.querySelector('input[aria-label="Your words for the link"]');
        if (typed && tidy(typed.value)) rel = tidy(typed.value);
        const hit = nameIndex(names()).find(name), match = hit?.exact ? hit : null;
        linkTo(ref, rel, match ? match.ref : null, name);
      };
      const actions = element('div', '', card, 'mymap-row');
      if (own) {
        button('Move', () => { moving = ref; say('Tap where it should go'); card.hidden = true; }, actions);
        button('Delete idea', () => change(mm => removeNode(mm, ref)), actions, 'mymap-danger');
      } else button('Open concept', () => { const i = atlasIndex(ref); setEditing(false); world.select(i, { fly: true }); }, actions);
    }
    // Links `from` to an existing ref, or to a new idea called `name` placed at `where` (or beside `from`).
    function linkTo(from, rel, ref, name, where) {
      const z = Math.max(camNow().z, blank() ? .5 : 1);
      const made = change(m => {
        const p = { ideas: new Map([['from', { name: '', match: { ref: from }, keep: false }], ['to', { name, match: ref ? { ref } : null, keep: false }]]), rows: [{ from: 'from', rel, to: 'to' }] };
        return apply(m, p, { posOf: r => posOf(r, m), home: where || posOf(from, m), gapX: 150 / z, gapY: 62 / z, taken: Object.keys(m.nodes).map(id => posOf(id, m)), anchor: onAtlas() ? anchor : null });
      });
      if (made.nodes[0] && where) { const n = map().nodes[made.nodes[0]]; n.x = where.x; n.y = where.y; delete n.at; if (onAtlas()) n.at = anchor(where); save(); }
      selected = made.links[0] || from; render(); show(made.nodes);
      if (!made.links.length) say('Already linked');
    }

    // A small box at a point on the map: a new idea there, or a new idea linked from `from`.
    let popup = null;
    function closePopup() { popup?.remove(); popup = null; }
    function popupAt(screen, from) {
      closePopup();
      const where = toMap(screen), r = size();
      popup = element('form', '', ui, 'mymap-popup glass');
      popup.style.left = Math.max(8, Math.min(r.width - 248, screen.x - 120)) + 'px'; popup.style.top = Math.max(8, Math.min(r.height - 110, screen.y - 22)) + 'px';
      if (from) element('small', nameOf(from) + ' leads to…', popup);
      const name = element('input', '', popup); name.placeholder = from ? 'new or existing idea' : 'new idea'; name.maxLength = 120; name.setAttribute('aria-label', 'New idea');
      popup.onsubmit = e => {
        e.preventDefault();
        const value = name.value; closePopup();
        if (!tidy(value)) return;
        if (from) { const hit = nameIndex(names()).find(value); linkTo(from, 'leads to', hit?.exact ? hit.ref : null, tidy(value), where); return; }
        spot = where; input.value = value; submit(); if (pending) input.focus();
      };
      name.onkeydown = e => { if (e.key === 'Escape') { e.preventDefault(); closePopup(); } };
      name.focus({ preventScroll: true });
    }

    // ---- pointer: drag between ideas to link; everything else still moves the map
    let moving = null;
    const at = e => { const r = size(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    const slop = e => e.pointerType === 'touch' ? 12 : e.pointerType === 'pen' ? 10 : 6;
    // What is under a point: an idea of this layer, one of its links, or (on the atlas) a concept.
    function hit(p, e) {
      const reach = e.pointerType === 'touch' ? 24 : 14, m = shownMap();
      let best = null, near = reach;
      for (const [ref, d] of drawnNodes) {
        const q = toScreen(posOf(ref, m)), dist = Math.hypot(q.x - p.x, q.y - p.y);
        if (dist <= near) { near = dist; best = ref; }
        else if (!best && ref.startsWith('m:')) { const b = d.text.getBoundingClientRect(), r = size(); if (p.x >= b.left - r.left && p.x <= b.right - r.left && p.y >= b.top - r.top && p.y <= b.bottom - r.top) best = ref; }
      }
      if (best) return best;
      for (const d of drawnLinks) {
        const a = toScreen(posOf(d.l.from, m)), b = toScreen(posOf(d.l.to, m)), dx = b.x - a.x, dy = b.y - a.y;
        const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx * dx + dy * dy || 1)));
        const b2 = d.text.getBoundingClientRect(), r = size();
        if (Math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy) <= reach * .6 || (p.x >= b2.left - r.left && p.x <= b2.right - r.left && p.y >= b2.top - r.top && p.y <= b2.bottom - r.top)) return d.l.id;
      }
      if (!onAtlas()) return null;
      const i = world.hit(p.x, p.y, e.pointerType === 'touch' ? 22 : 12);
      return i >= 0 ? 'a:' + model().nodes[i].id : null;
    }
    const pointers = new Map(); // blank map only: its own pan and pinch
    function down(e) {
      if (!editing || e.button !== 0 || (e.target !== canvas && e.target !== svg && !svg.contains(e.target))) return;
      if (e.isPrimary) { drag = pinch = null; pointers.clear(); }
      const p = at(e), own = blank();
      if (own) pointers.set(e.pointerId, p);
      if (drag && drag.id !== e.pointerId) { // a second finger: hand the first back to the map and pinch
        if (drag.taken && !own) world.adopt(drag.last);
        drag = null; if (rubber) rubber.style.display = 'none';
        if (own && pointers.size === 2) { const [a, b] = [...pointers.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; }
        return;
      }
      closePopup();
      const over = hit(p, e), node = over && !over.startsWith('l:');
      // Dragging from one of the reader's ideas links it. An atlas concept links once it is selected, so that a
      // drag starting on the crowded map still pans it.
      const links = node && (over.startsWith('m:') || selected === over) && !moving;
      const taken = own || Boolean(over);
      drag = { id: e.pointerId, start: p, point: p, last: e, over, links, taken, moved: false };
      if (taken) { world.grab(); e.stopPropagation(); e.preventDefault(); e.target.setPointerCapture?.(e.pointerId); }
    }
    function move(e) {
      if (blank() && pointers.has(e.pointerId)) pointers.set(e.pointerId, at(e));
      if (pinch && pointers.size === 2) {
        const [a, b] = [...pointers.values()], d = Math.hypot(a.x - b.x, a.y - b.y) || 1, x = (a.x + b.x) / 2, y = (a.y + b.y) / 2;
        cam.x -= (x - pinch.x) / cam.z; cam.y -= (y - pinch.y) / cam.z; zoomOwn(d / pinch.d, { x, y }); pinch = { d, x, y }; return;
      }
      if (!drag || e.pointerId !== drag.id) return;
      const p = at(e);
      if (!drag.moved && Math.hypot(p.x - drag.start.x, p.y - drag.start.y) > slop(e)) drag.moved = true;
      if (drag.taken) e.stopPropagation();
      if (drag.moved) {
        if (drag.links) {
          const a = toScreen(posOf(drag.over));
          rubber.style.display = ''; rubber.setAttribute('x1', a.x); rubber.setAttribute('y1', a.y); rubber.setAttribute('x2', p.x); rubber.setAttribute('y2', p.y);
        } else if (blank()) { cam.x -= (p.x - drag.point.x) / cam.z; cam.y -= (p.y - drag.point.y) / cam.z; draw(); }
        else if (drag.taken) { world.adopt(e); drag = null; return; } // not a link drag after all: pan the map
      }
      drag.point = p; drag.last = e;
    }
    function up(e) {
      pointers.delete(e.pointerId);
      if (pointers.size < 2) pinch = null;
      if (!drag || e.pointerId !== drag.id) return;
      const d = drag, p = at(e); drag = null;
      if (rubber) rubber.style.display = 'none';
      if (d.taken) e.stopPropagation();
      if (e.type === 'pointercancel') return;
      if (d.moved) {
        if (!d.links) return;
        const over = hit(p, e);
        if (over && !over.startsWith('l:') && over !== d.over) linkTo(d.over, 'leads to', over, '');
        else if (!over) popupAt(p, d.over);
        return;
      }
      if (moving) {
        const ref = moving, q = toMap(p); moving = null;
        change(m => { const n = m.nodes[ref]; n.x = q.x; n.y = q.y; delete n.at; if (onAtlas()) n.at = anchor(q); });
        say('Moved'); return;
      }
      if (d.over) { selected = d.over; menu.hidden = true; render(); }
      else if (selected) { selected = null; render(); }
      else popupAt(p);
    }
    stage.addEventListener('pointerdown', down, true);
    stage.addEventListener('pointermove', move, true);
    stage.addEventListener('pointerup', up, true);
    stage.addEventListener('pointercancel', up, true);
    function zoomOwn(f, p) {
      const before = toMap(p);
      cam.z = Math.max(.15, Math.min(3, cam.z * f));
      const after = toMap(p); cam.x += before.x - after.x; cam.y += before.y - after.y;
      draw();
    }
    svg.addEventListener('wheel', e => { if (!blank()) return; e.preventDefault(); zoomOwn(Math.exp(-e.deltaY * (e.ctrlKey ? .01 : .0016)), at(e)); }, { passive: false });
    const zoomButtons = (e, f) => { if (!blank()) return; e.stopImmediatePropagation(); const r = size(); zoomOwn(f, { x: r.width / 2, y: r.height / 2 }); };
    document.querySelector('.map-tools').addEventListener('click', e => { const id = e.target.closest('button')?.id; if (id === 'zoomin') zoomButtons(e, 1.4); else if (id === 'zoomout') zoomButtons(e, 1 / 1.4); }, true);

    // Ahead of the atlas's own shortcuts: on a blank map, typing and Escape belong to this layer.
    window.addEventListener('keydown', e => {
      if (!editing || e.target.matches?.('input,textarea,select,[contenteditable]')) return;
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'z') { e.preventDefault(); e.stopPropagation(); undo(); }
      else if (e.key === 'Escape') { e.stopPropagation(); if (selected || moving) { selected = moving = null; render(); } else setEditing(false); }
      else if (blank() && !e.ctrlKey && !e.metaKey && e.key !== 'Tab' && e.key !== 'Enter' && e.key !== ' ') e.stopPropagation();
    }, true);
    // Typing in these controls is not a map shortcut.
    ui.addEventListener('keydown', e => e.stopPropagation());
    // A tap that opened the box must not then hand the focus back to the map.
    canvas.addEventListener('touchend', e => { if (popup && e.cancelable) e.preventDefault(); }, { passive: false });

    function applyMode() {
      workspace.classList.toggle('mapping', editing);
      workspace.classList.toggle('mymap-own', blank());
    }
    function setEditing(on) {
      if (editing === on) return;
      editing = on; selected = moving = pending = drag = null; closePopup(); closePreview(); menu.hidden = true;
      ui.hidden = !on;
      for (const b of launch) { b.setAttribute('aria-pressed', on); }
      if (on) { world.select(-1, { silent: true }); found = -1; fillPicker(); if (!onAtlas()) fitOwn(); }
      applyMode(); render();
      if (on) hint();
    }
    // The pen takes over the map; leave adding when it starts.
    new MutationObserver(() => { if (editing && document.body.classList.contains('noting')) setEditing(false); }).observe(document.body, { attributes: true, attributeFilter: ['class'] });

    render();
    if (problem) say('');
    return { toggle: () => setEditing(!editing), get editing() { return editing; }, get store() { return store; }, screenOf: ref => toScreen(posOf(ref)) };
  }

  window.AtlasMyMap = { ...logic, create };
})();
