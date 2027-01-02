// Ideas: the reader's own ideas and links, drawn with the "Idea" tool of the annotate bar and kept on this device.
//
// A personal layer beside the atlas, never part of it: nothing here enters Core, takes a permanent ID or moves an
// atlas point. The first half is plain logic (reading typed lines, matching names, editing, placing) with no page
// or geography in it; the second half draws it over the map. A link needs no type: its words are the reader's own
// and may be left blank.
(() => {
  'use strict';
  const KEY = 'tgeo.my-maps';
  const SYMMETRIC = new Set(['is related to']); // drawn without an arrowhead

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
        if (mark === '<-' || mark === '←') out.push({ from: right, rel: '', to: left });
        else out.push({ from: left, rel: word, to: right });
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
        if (/^l:[0-9a-f]{12}$/.test(l?.id) && end(l.from) && end(l.to) && l.from !== l.to && typeof l.rel === 'string' && l.rel.length <= 60) map.links[l.id] = { id: l.id, from: l.from, to: l.to, rel: l.rel };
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
    const pair = l => (l.from === from && l.to === to) || (l.from === to && l.to === from);
    const same = Object.values(map.links).find(l => pair(l) && (l.rel === rel || !rel));
    if (same) {
      if (!rel && !same.rel && same.from === to) { same.from = from; same.to = to; return same; }
      return null;
    }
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
      else { const from = idea(r.from), to = idea(r.to); if (from !== to) rows.push({ from, rel: r.rel.slice(0, 60), to }); }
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
    const links = rows.filter(r => r.from), waiting = () => links.filter(r => ref.has(r.from) !== ref.has(r.to));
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

  // Long names wrap, so that a map stays readable. Each line keeps its trailing space, so the text reads as written.
  function wrap(text, max = 22) {
    const lines = [''];
    for (const word of text.match(/\S+\s*/g) || []) {
      if (lines.at(-1) && (lines.at(-1) + word).trimEnd().length > max) lines.push('');
      lines[lines.length - 1] += word;
    }
    return lines;
  }

  const logic = { parseLine, nameIndex, plan, apply, clean, mergeStore, addLink, removeNode, freeSpot, emptyStore, emptyMap, uid, bare, tidy, wrap, str };
  if (typeof module === 'object' && module.exports) { module.exports = logic; return; }

  // ---------------------------------------------------------------- on the page
  const NS = 'http://www.w3.org/2000/svg';
  const HOLD = 350; // press on one of your ideas this long, then drag, to move it
  // annotations.js owns the tool bar, Done, Undo and the eraser; this draws the ideas and takes the gestures of its tool.
  // There are two views. On the atlas, ideas sit on the atlas map. On "paper" (a blank map of the reader's own, or
  // the self-test) the atlas is covered and this layer has its own camera and its own Undo.
  function create({ world, canvas, model, indexOf, element, openConcept }) {
    const stage = canvas.parentElement;
    let store = emptyStore(), unreadable = false;
    try { const saved = localStorage.getItem(KEY); if (saved) store = clean(JSON.parse(saved)); }
    catch { unreadable = true; }
    let tool = null, own = false, testing = false, visible = true, picked = null, drag = null, field = null, erasing = null, pinch = null;
    let cam = { x: 0, y: 0, z: 1 };
    const key = () => own && Object.hasOwn(store.maps, store.current) ? store.current : 'atlas';
    const map = () => store.maps[key()];
    const blank = () => key() !== 'atlas';
    const adding = () => tool === 'idea' && !testing;
    const revealed = new Set(), contacts = new Map(), histories = new Map(); // one history per blank map
    const api = {
      onChange: () => {}, say: () => {}, finger: () => false, // set by the tool bar
      onView: () => {}, // set by my-map-tools.js
    };
    function save() {
      if (unreadable) return api.say('Your saved ideas could not be read. They were left untouched.'); // never write over them
      try { localStorage.setItem(KEY, JSON.stringify(store)); }
      catch { api.say('This browser is not saving. Export a backup from More.'); }
    }
    // Every change goes through here, so the tool bar's Undo covers ideas and ink alike.
    const snapshot = (k = key()) => JSON.stringify([k, store.maps[k] || null]);
    // The atlas map shares the pen's history. A blank map keeps its own, so Undo there never touches hidden ink.
    function record(before, after = snapshot()) {
      if (before === after) return;
      save();
      const k = JSON.parse(before)[0];
      if (k === 'atlas') return api.onChange(before, after);
      const h = history(k);
      h.past.push(before); if (h.past.length > 100) h.past.shift();
      h.future.length = 0;
      api.onChange(null, null);
    }
    function history(k = key()) { if (!histories.has(k)) histories.set(k, { past: [], future: [] }); return histories.get(k); }
    function step(reverse) {
      close();
      const h = history(), from = reverse ? h.past : h.future, to = reverse ? h.future : h.past, json = from.pop();
      if (!json) return;
      to.push(snapshot()); restore(json);
    }
    function change(work) {
      const before = snapshot(), result = work(map());
      record(before);
      render();
      return result;
    }
    function restore(json) {
      const [k, m] = JSON.parse(json);
      if (m) store.maps[k] = m; else delete store.maps[k];
      save(); render();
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
    const names = () => [...Object.values(map().nodes).map(n => [n.id, n.name]), ...(blank() ? [] : atlasIndexOfNames())];
    const exists = ref => ref.startsWith('m:') ? Boolean(map().nodes[ref]) : atlasIndex(ref) !== undefined;
    const nameOf = ref => ref.startsWith('m:') ? map().nodes[ref]?.name || ''
      : atlasIndex(ref) === undefined ? '(no longer in the atlas)' : atlasLabel(atlasIndex(ref));
    // Map position of a ref. An idea stays beside the concept it was added next to.
    function posOf(ref, m = map()) {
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
    function place(n, p) { n.x = p.x; n.y = p.y; const a = blank() ? null : anchor(p); if (a) n.at = a; else delete n.at; }

    const size = () => stage.getBoundingClientRect();
    const origin = () => own ? { x: size().width / 2 - cam.x * cam.z, y: size().height / 2 - cam.y * cam.z, z: cam.z } : world.origin();
    const toScreen = p => { const o = origin(); return { x: o.x + p.x * o.z, y: o.y + p.y * o.z }; };
    const toMap = p => { const o = origin(); return { x: (p.x - o.x) / o.z, y: (p.y - o.y) / o.z }; };
    const far = () => !own && world.origin().z < .6; // dots too close to aim at: a tap writes, a drag pans
    const refs = m => { const out = new Set(Object.keys(m.nodes)); for (const l of Object.values(m.links)) { out.add(l.from); out.add(l.to); } return [...out].filter(r => posOf(r, m)); };
    function fit() {
      const ps = refs(map()).map(r => posOf(r)), r = size();
      if (!ps.length) { cam = { x: 0, y: 0, z: 1 }; return; }
      const xs = ps.map(p => p.x), ys = ps.map(p => p.y);
      const w = Math.max(...xs) - Math.min(...xs) + 220, h = Math.max(...ys) - Math.min(...ys) + 300;
      cam = { x: (Math.max(...xs) + Math.min(...xs)) / 2, y: (Math.max(...ys) + Math.min(...ys)) / 2, z: Math.max(.1, Math.min(1.2, r.width / w, r.height / h)) };
    }
    function zoom(factor, p) {
      const before = toMap(p);
      cam.z = Math.max(.1, Math.min(3, cam.z * factor));
      const after = toMap(p); cam.x += before.x - after.x; cam.y += before.y - after.y;
      draw();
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
    let drawnLinks = [], drawnNodes = new Map(), rubber = null, ring = null;
    function render() {
      if (picked && !exists(picked)) picked = null;
      svg.replaceChildren(); drawnLinks = []; drawnNodes = new Map();
      svg.style.display = visible || own ? '' : 'none';
      const m = map(), ends = new Set(Object.keys(m.nodes));
      for (const l of Object.values(m.links)) {
        if (!posOf(l.from) || !posOf(l.to)) continue;
        ends.add(l.from); ends.add(l.to);
        const g = make('g', { class: 'mm-link', 'data-id': l.id }, svg);
        drawnLinks.push({ l, line: make('line', {}, g), head: SYMMETRIC.has(l.rel) ? null : make('path', {}, g), text: make('text', { 'text-anchor': 'middle' }, g, l.rel) });
      }
      if (adding() && picked) ends.add(picked);
      for (const ref of ends) {
        if (!posOf(ref)) continue;
        const mine = ref.startsWith('m:'), hidden = testing && !revealed.has(ref);
        const g = make('g', { class: 'mm-node' + (mine ? ' own' : ' atlas') + (adding() && picked === ref ? ' picked' : '') + (hidden ? ' secret' : ''), 'data-id': ref }, svg);
        make('circle', { r: mine ? 8 : 11 }, g);
        const y = mine ? 24 : 27;
        let text;
        if (hidden) { // every hidden name is the same size, so its length gives nothing away
          text = make('g', {}, g);
          make('rect', { x: -42, y: y - 15, width: 84, height: 22, rx: 11 }, text);
          make('text', { y, 'text-anchor': 'middle' }, text, '?');
        } else {
          const lines = wrap(nameOf(ref));
          text = make('text', { y, 'text-anchor': 'middle' }, g, lines.length > 1 ? undefined : lines[0]);
          if (lines.length > 1) lines.forEach((line, k) => make('tspan', { x: 0, dy: k ? 16 : 0 }, text, line));
        }
        drawnNodes.set(ref, { g, text });
      }
      rubber = make('line', { class: 'mm-rubber' }, svg); rubber.style.display = 'none';
      ring = make('circle', { class: 'mm-ring', r: 15 }, svg); ring.style.display = 'none';
      draw();
    }
    function draw() {
      if (svg.style.display !== 'none') {
        svg.classList.toggle('far', !own && world.origin().z < .45);
        for (const [ref, d] of drawnNodes) { const p = toScreen(posOf(ref)); d.g.setAttribute('transform', `translate(${p.x} ${p.y})`); }
        for (const d of drawnLinks) {
          const a = toScreen(posOf(d.l.from)), b = toScreen(posOf(d.l.to));
          const dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len, cut = Math.min(14, len / 3);
          const x1 = a.x + ux * cut, y1 = a.y + uy * cut, x2 = b.x - ux * cut, y2 = b.y - uy * cut;
          d.line.setAttribute('x1', x1); d.line.setAttribute('y1', y1); d.line.setAttribute('x2', x2); d.line.setAttribute('y2', y2);
          d.head?.setAttribute('d', `M${x2} ${y2}L${x2 - ux * 10 - uy * 5} ${y2 - uy * 10 + ux * 5}L${x2 - ux * 10 + uy * 5} ${y2 - uy * 10 - ux * 5}Z`);
          d.text.setAttribute('x', (a.x + b.x) / 2); d.text.setAttribute('y', (a.y + b.y) / 2 - 6);
        }
      }
      placeField(); placeCard();
    }
    // A concept found with search (or opened) while this tool is on is ready to link.
    let seen = -1;
    world.watch(() => {
      draw();
      const i = world.selected;
      if (i === seen) return;
      seen = i;
      if (!own && adding() && i >= 0) { picked = 'a:' + model().nodes[i].id; render(); }
    });
    new ResizeObserver(() => draw()).observe(stage);
    window.visualViewport?.addEventListener('resize', () => placeField());

    // ---- writing on the map: one bare line of text, where the idea or the link is
    // kind: 'new' (an idea at a map point, linked from `from` if given), 'name' (rename), 'words' (on a link)
    function open(kind, options) {
      close();
      const box = element('div', '', stage.parentElement, 'mm-field'), input = element('input', '', box), list = element('div', '', box, 'mm-suggest');
      input.maxLength = kind === 'words' ? 60 : 120;
      input.autocapitalize = kind === 'words' ? 'off' : 'sentences';
      input.setAttribute('enterkeyhint', 'done');
      input.setAttribute('aria-label', kind === 'new' ? 'New idea' : kind === 'name' ? 'Name' : 'Words on the link');
      input.placeholder = kind === 'words' ? 'why? (optional)' : 'write an idea';
      input.value = options.value || '';
      field = { kind, box, input, list, ...options };
      const mine = field;
      input.oninput = () => { if (kind === 'new') suggest(); };
      input.onkeydown = e => {
        e.stopPropagation(); // typing is not a map shortcut
        if (e.isComposing) return;
        if (e.key === 'Enter') { e.preventDefault(); close(); }
        else if (e.key === 'Escape') { e.preventDefault(); close(false); }
      };
      // Several pasted lines are several ideas and links at once.
      input.onpaste = e => {
        const text = e.clipboardData?.getData('text') || '';
        if (kind !== 'new' || !/\n./.test(text.trim())) return;
        e.preventDefault(); close(false); api.paste(text, mine.where);
      };
      input.onblur = () => { if (field === mine) close(); };
      placeField();
      input.focus({ preventScroll: true });
    }
    function placeField() {
      if (!field) return;
      let p;
      if (field.kind === 'new') p = toScreen(field.where);
      else if (field.kind === 'name') { const q = posOf(field.ref); if (!q) return; p = toScreen(q); p.y += 20; }
      else { const l = map().links[field.ref]; if (!l) return; const a = toScreen(posOf(l.from)), b = toScreen(posOf(l.to)); p = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 - 10 }; }
      const r = size(), seen = window.visualViewport ? visualViewport.offsetTop + visualViewport.height - r.top : r.height; // above the keyboard
      field.box.style.left = Math.max(108, Math.min(r.width - 108, p.x)) + r.left - stage.parentElement.getBoundingClientRect().left + 'px';
      field.box.style.top = Math.max(8, Math.min(Math.min(r.height, seen) - 90, p.y - 18)) + r.top - stage.parentElement.getBoundingClientRect().top + 'px';
    }
    // Names already on the map or in the atlas, so that the reader links to one instead of writing it twice.
    function suggest() {
      field.list.replaceChildren();
      const q = fold(field.input.value); if (q.length < 2) return;
      const hits = [], have = new Set([field.from]);
      for (const starts of [true, false]) for (const [ref, name] of names()) {
        if (hits.length === 3) break;
        if (!have.has(ref) && (starts ? fold(name).startsWith(q) : fold(name).includes(q))) { have.add(ref); hits.push([ref, name]); }
      }
      for (const [ref, name] of hits) {
        const b = element('button', name, field.list); b.type = 'button';
        b.onpointerdown = e => e.preventDefault(); // keep the text line
        b.onclick = () => { const f = field; close(false); put(f.where, name, f.from, ref); };
      }
    }
    // Ends the line of text, keeping what was written unless `keep` is false. Returns true if it changed something.
    function close(keep = true) {
      const f = field; if (!f) return false;
      field = null;
      const value = tidy(f.input.value);
      f.box.remove();
      if (!keep) return false;
      if (f.kind === 'new') { if (!value) return false; put(f.where, value, f.from); return true; }
      if (f.kind === 'name') { if (!value || value === f.value) return false; change(m => { if (m.nodes[f.ref]) m.nodes[f.ref].name = value; }); return true; }
      if (value === f.value) return false;
      change(m => { if (m.links[f.ref]) m.links[f.ref].rel = value.slice(0, 60); }); return true;
    }
    // A written name at a map point: linked from `from`, or on its own. A name already known is used, not copied.
    function put(where, name, from, ref) {
      const index = nameIndex(names());
      const lines = !ref && parseLine(name, index.has);
      if (!from && lines && lines[0].from) return api.paste(name, where, true);
      const hit = index.find(name), to = ref || (hit?.exact ? hit.ref : null);
      if (to && !from) { picked = to; render(); api.say(nameOf(to) + ' is already on the map. Drag from it to link.'); reveal(to); return; }
      change(m => {
        let end = to;
        if (!end) { end = 'm:' + uid(); m.nodes[end] = { id: end, name, x: 0, y: 0 }; place(m.nodes[end], where); }
        if (from) addLink(m, from, end, '');
      });
    }
    function reveal(ref) {
      if (own) return;
      const p = toScreen(posOf(ref)), r = size();
      if (p.x < 30 || p.x > r.width - 30 || p.y < 60 || p.y > r.height - 130) { const q = posOf(ref); world.flyTo({ x: q.x, y: q.y, z: Math.max(world.camera.z, 1) }); }
    }
    function link(from, to) { change(m => addLink(m, from, to, '')); }

    // ---- reading one of your ideas: what it is linked to, without picking up a tool
    let card = null;
    function closeCard() { card?.box.remove(); card = null; }
    function read(ref) {
      closeCard();
      if (!map().nodes[ref]) return;
      const box = element('div', '', stage.parentElement, 'mm-card'), head = element('div', '', box, 'mm-card-head');
      box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Your idea');
      element('b', nameOf(ref), head);
      const shut = element('button', '×', head); shut.type = 'button'; shut.setAttribute('aria-label', 'Close'); shut.onclick = closeCard;
      element('small', 'Your idea', box);
      for (const l of Object.values(map().links)) {
        const out = l.from === ref, other = out ? l.to : l.to === ref ? l.from : null;
        if (!other || !exists(other)) continue;
        const b = element('button', `${out ? '→' : '←'} ${nameOf(other)}${l.rel ? ' · ' + l.rel : ''}`, box, 'mm-card-link'); b.type = 'button';
        b.onclick = () => { if (other.startsWith('m:')) show(other); else { closeCard(); openConcept(model().nodes[atlasIndex(other)].id); } };
      }
      card = { ref, box }; placeCard();
    }
    function placeCard() {
      if (!card) return;
      const q = posOf(card.ref); if (!q) return closeCard();
      const p = toScreen(q), r = size(), base = stage.parentElement.getBoundingClientRect(), w = card.box.offsetWidth, h = card.box.offsetHeight;
      card.box.style.left = Math.max(8, Math.min(r.width - w - 8, p.x - w / 2)) + r.left - base.left + 'px';
      card.box.style.top = Math.max(8, p.y + 34 + h > r.height - 180 ? p.y - h - 18 : p.y + 34) + r.top - base.top + 'px';
    }
    // Brings an idea into view and opens it.
    function show(ref) {
      if (!visible) { visible = true; render(); }
      const q = posOf(ref); if (!q) return;
      world.flyTo({ x: q.x, y: q.y, z: Math.max(world.camera.z, 1) });
      read(ref);
    }
    // Your ideas whose name matches what was typed into search.
    const find = q => { const want = fold(q); return want ? Object.values(map().nodes).filter(n => fold(n.name).includes(want)).map(n => ({ ref: n.id, name: n.name })) : []; };
    // Your idea under a screen point, if any: it takes the tap ahead of the atlas dot beneath it.
    function ownAt(e) {
      if (!visible || world.state.outline) return null;
      const r = size(), over = hit({ x: e.clientX - r.left, y: e.clientY - r.top }, e.pointerType === 'touch', true);
      return over?.startsWith('m:') ? over : null;
    }
    // Without the Idea tool: a tap on your idea reads it. Every other gesture is the map's.
    let press = null;
    stage.addEventListener('pointerdown', e => {
      if (e.target !== canvas) return;
      press = null; closeCard();
      const ref = tool !== 'idea' && e.isPrimary && e.button === 0 && ownAt(e);
      if (!ref) return;
      press = { ref, id: e.pointerId, x: e.clientX, y: e.clientY };
      world.hush();
    });
    stage.addEventListener('pointerup', e => {
      const d = press; press = null;
      if (d && e.pointerId === d.id && Math.hypot(e.clientX - d.x, e.clientY - d.y) <= slop(e)) read(d.ref);
    });
    window.addEventListener('keydown', e => { if (e.key === 'Escape' && card) { e.stopPropagation(); closeCard(); } }, true);

    // ---- gestures: tap to write, drag from one thing to another to link; every other drag moves the map
    const at = e => { const r = size(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    const slop = e => e.pointerType === 'touch' ? 12 : e.pointerType === 'pen' ? 8 : 5;
    const inside = (p, el) => { const b = el.getBoundingClientRect(), r = size(); return b.width && p.x >= b.left - r.left && p.x <= b.right - r.left && p.y >= b.top - r.top && p.y <= b.bottom - r.top; };
    // What is under a point: one of the reader's ideas, one of their links, or a concept of the atlas.
    function hit(p, touch, ownOnly) {
      const reach = touch ? 24 : 14;
      let best = null, near = reach;
      if (visible || own) {
        for (const [ref, d] of drawnNodes) {
          const q = toScreen(posOf(ref)), dist = Math.hypot(q.x - p.x, q.y - p.y);
          if ((!ownOnly || ref.startsWith('m:')) && dist <= near) { near = dist; best = ref; }
          else if (!best && ref.startsWith('m:') && inside(p, d.text)) best = ref;
        }
        if (best) return best;
        for (const d of drawnLinks) {
          const a = toScreen(posOf(d.l.from)), b = toScreen(posOf(d.l.to)), dx = b.x - a.x, dy = b.y - a.y;
          const t = Math.max(0, Math.min(1, ((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx * dx + dy * dy || 1)));
          if (Math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy) <= reach * .6 || inside(p, d.text)) return d.l.id;
        }
      }
      if (ownOnly || own) return null;
      if (far()) return null;
      const i = world.hit(p.x, p.y, touch ? 14 : 10);
      return i >= 0 ? 'a:' + model().nodes[i].id : null;
    }
    const isNode = ref => Boolean(ref) && !ref.startsWith('l:');
    function hideGuides() { if (rubber) rubber.style.display = 'none'; if (ring) ring.style.display = 'none'; }
    function drop() { if (drag) { clearTimeout(drag.hold); if (drag.lifted) restore(drag.before); if (drag.erase) eraseDone(true); } drag = null; hideGuides(); }
    function eraseAt(x, y) {
      if (erasing === null || !(visible || own)) return;
      const r = size(), over = hit({ x: x - r.left, y: y - r.top }, false, true);
      if (!over) return;
      if (over.startsWith('l:')) delete map().links[over]; else removeNode(map(), over);
      render();
    }
    function eraseDone(cancel) {
      const before = erasing; erasing = null;
      if (before === null || snapshot(JSON.parse(before)[0]) === before) return null;
      if (cancel) { restore(before); return null; }
      return { before, after: snapshot(JSON.parse(before)[0]) };
    }
    const palm = e => e.pointerType === 'touch' && Math.max(e.width, e.height) > 42;
    function down(e) {
      if (!tool || (!own && (tool !== 'idea' || !visible)) || e.button !== 0 || (e.target !== canvas && !svg.contains(e.target)) || !model() || palm(e)) return;
      if (own) {
        if (e.isPrimary) { contacts.clear(); pinch = null; }
        contacts.set(e.pointerId, at(e));
        e.stopPropagation(); e.preventDefault(); e.target.setPointerCapture?.(e.pointerId);
      }
      if (drag && drag.id !== e.pointerId && !e.isPrimary) { // a second finger: pinch, on the atlas or on paper
        if (!own && drag.taken) world.adopt(drag.last);
        drop();
        if (own && contacts.size === 2) { const [a, b] = [...contacts.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; }
        return;
      }
      drop();
      const wrote = close(); // a tap elsewhere ends the line being written
      const p = at(e), over = hit(p, e.pointerType === 'touch'), taken = own || Boolean(over);
      if (own && tool === 'eraser') {
        erasing = snapshot();
        drag = { id: e.pointerId, start: p, last: e, taken, erase: true };
        return eraseAt(e.clientX, e.clientY);
      }
      // A drag links from one of the reader's ideas, and with a Pencil or mouse from a concept too. A finger pans
      // the crowded map unless that concept was tapped first, or "Draw with finger" is on.
      const links = adding() && isNode(over) && (own || over.startsWith('m:') || over === picked || e.pointerType !== 'touch' || api.finger());
      drag = { id: e.pointerId, start: p, last: e, over, links, taken, moved: false, wrote };
      if (adding() && over?.startsWith('m:')) {
        const mine = drag;
        drag.hold = setTimeout(() => { if (drag === mine && !mine.moved) { mine.lifted = true; mine.before = snapshot(); drawnNodes.get(over)?.g.classList.add('lifted'); } }, HOLD);
      }
      if (taken && !own) { world.grab(); e.stopPropagation(); e.preventDefault(); e.target.setPointerCapture?.(e.pointerId); }
    }
    function move(e) {
      if (own && contacts.has(e.pointerId)) {
        contacts.set(e.pointerId, at(e)); e.stopPropagation();
        if (pinch && contacts.size === 2) {
          const [a, b] = [...contacts.values()], d = Math.hypot(a.x - b.x, a.y - b.y) || 1, x = (a.x + b.x) / 2, y = (a.y + b.y) / 2;
          cam.x -= (x - pinch.x) / cam.z; cam.y -= (y - pinch.y) / cam.z; zoom(d / pinch.d, { x, y }); pinch = { d, x, y }; return;
        }
      }
      if (!drag || e.pointerId !== drag.id) return;
      const p = at(e);
      if (drag.erase) return eraseAt(e.clientX, e.clientY);
      const last = drag.point || drag.start;
      if (!drag.moved && Math.hypot(p.x - drag.start.x, p.y - drag.start.y) > slop(e)) { drag.moved = true; clearTimeout(drag.hold); }
      if (drag.taken) e.stopPropagation();
      drag.last = e;
      if (!drag.moved) return;
      drag.point = p;
      if (drag.lifted) { place(map().nodes[drag.over], toMap(p)); draw(); return; }
      if (drag.links) {
        const a = toScreen(posOf(drag.over)), target = hit(p, e.pointerType === 'touch'), to = isNode(target) && target !== drag.over ? toScreen(posOf(target)) : null;
        const end = to || p;
        rubber.style.display = ''; rubber.setAttribute('x1', a.x); rubber.setAttribute('y1', a.y); rubber.setAttribute('x2', end.x); rubber.setAttribute('y2', end.y);
        ring.style.display = to ? '' : 'none'; if (to) { ring.setAttribute('cx', to.x); ring.setAttribute('cy', to.y); }
      } else if (own) { cam.x -= (p.x - last.x) / cam.z; cam.y -= (p.y - last.y) / cam.z; draw(); }
      else if (drag.taken) { world.adopt(e); drag = null; } // not a link drag after all: pan the map
    }
    function up(e) {
      if (own && contacts.delete(e.pointerId)) { e.stopPropagation(); if (contacts.size < 2) pinch = null; }
      if (!drag || e.pointerId !== drag.id) return;
      const d = drag, p = at(e); drag = null;
      clearTimeout(d.hold); hideGuides();
      if (d.taken) e.stopPropagation();
      if (d.erase) { const step = eraseDone(e.type === 'pointercancel'); if (step) record(step.before, step.after); render(); return; }
      if (e.type === 'pointercancel') { if (d.lifted) restore(d.before); return; }
      if (d.lifted) {
        if (d.moved) record(d.before);
        render(); return;
      }
      if (d.moved) {
        if (!d.links) return;
        const over = hit(p, e.pointerType === 'touch');
        if (isNode(over) && over !== d.over) { picked = null; link(d.over, over); }
        else if (!over) { picked = null; render(); open('new', { where: toMap(p), from: d.over }); } // a line into space ends in a new idea
        return;
      }
      if (testing) { // a tap shows a hidden name, and hides it again
        if (d.over && !d.over.startsWith('l:')) { if (!revealed.delete(d.over)) revealed.add(d.over); render(); api.onView(); }
        return;
      }
      if (!d.over) { // empty map: put a picked concept down, and write here unless this tap only ended a line
        if (picked) { picked = null; render(); api.say(''); }
        if (!d.wrote) open('new', { where: toMap(p) });
      }
      else if (d.over.startsWith('l:')) { const l = map().links[d.over]; if (l) open('words', { ref: l.id, value: l.rel }); }
      else if (d.over.startsWith('m:')) open('name', { ref: d.over, value: nameOf(d.over) });
      else { picked = d.over; render(); api.say('Drag from ' + nameOf(picked) + ' to link it.'); }
    }
    stage.addEventListener('pointerdown', down, true);
    // What the map does with the same contact: it pans and pinches, but a tap with this tool never opens a concept.
    stage.addEventListener('pointerdown', e => { if (!own && adding() && visible && e.target === canvas) world.hush(); });
    stage.addEventListener('pointermove', move, true);
    stage.addEventListener('pointerup', up, true);
    stage.addEventListener('pointercancel', up, true);
    // A tap that opened the text line must not then hand the focus back to the map.
    for (const target of [canvas, svg]) {
      target.addEventListener('touchend', e => { if (tool === 'idea' && field && e.cancelable) e.preventDefault(); }, { passive: false });
      target.addEventListener('mousedown', e => { if (tool === 'idea') e.preventDefault(); });
    }
    svg.addEventListener('wheel', e => { if (!own) return; e.preventDefault(); zoom(Math.exp(-e.deltaY * (e.ctrlKey ? .01 : .0016)), at(e)); }, { passive: false });
    document.querySelector('.map-tools').addEventListener('click', e => {
      const id = own && e.target.closest('button')?.id;
      if (id !== 'zoomin' && id !== 'zoomout') return;
      e.stopImmediatePropagation();
      const r = size(); zoom(id === 'zoomin' ? 1.4 : 1 / 1.4, { x: r.width / 2, y: r.height / 2 });
    }, true);
    // On paper the atlas is out of sight, so its keyboard shortcuts are off.
    window.addEventListener('keydown', e => {
      if (own && !e.target.matches?.('input,textarea') && !e.ctrlKey && !e.metaKey && !['Tab', 'Enter', ' ', 'Escape'].includes(e.key)) e.stopPropagation();
    }, true);

    // Which view is on: paper for a blank map or a test while the Idea tool (or its eraser) is chosen.
    function view() {
      const paper = tool === 'idea' ? testing || store.current !== 'atlas' : tool === 'eraser' && own && store.current !== 'atlas';
      const changed = paper !== own;
      if (changed) closeCard();
      own = paper;
      stage.parentElement.classList.toggle('mymap-own', own);
      if (changed) { picked = null; contacts.clear(); pinch = null; }
      render();
      if (changed && own) { fit(); draw(); }
      api.onView();
    }

    render();
    // Defined property by property: Object.assign would read each getter once and freeze its first value.
    return Object.defineProperties(api, Object.getOwnPropertyDescriptors({
      setTool(next) {
        next = next === 'idea' || next === 'eraser' ? next : null;
        if (tool === next) return;
        close(); drop(); closeCard(); picked = null; seen = world.selected;
        if (next !== 'idea') testing = false;
        tool = next; view();
      },
      setVisible(on) { if (visible === on) return; if (!on) { close(); drop(); closeCard(); } visible = on; render(); },
      commit: close,
      find, show,
      // For the pen and eraser: a tap on your idea reads it instead of opening the concept beneath.
      tap(e) { const ref = ownAt(e); if (ref) read(ref); return Boolean(ref); },
      restore,
      step,
      history,
      get own() { return own; },
      get testing() { return testing; },
      // The eraser takes the reader's ideas and links, never the atlas. One swipe is one step of Undo.
      eraseStart() { erasing = snapshot(); },
      erase: eraseAt,
      get erased() { return erasing !== null && snapshot(JSON.parse(erasing)[0]) !== erasing; },
      eraseEnd(cancel) { const step = eraseDone(cancel); if (step) save(); return step; },
      clear() {
        const k = key(), before = snapshot(k);
        store.maps[k] = emptyMap(store.maps[k].name);
        const after = snapshot(k);
        if (before === after) return null;
        save(); render(); return { before, after };
      },
      clearOwn() { change(m => { m.nodes = {}; m.links = {}; }); },
      get count() { return Object.keys(map().nodes).length + Object.keys(map().links).length; },
      data: () => store,
      merge(data) { const n = mergeStore(store, data); save(); render(); api.onView(); return n; },
      screenOf: ref => toScreen(posOf(ref)),

      // ---- for my-map-tools.js: several maps, and the self-test
      get store() { return store; },
      get current() { return store.current; },
      key, map, names, nameOf, posOf, anchor, change, render, revealed, size, toMap,
      open(k) {
        close(); drop(); testing = false;
        store.current = Object.hasOwn(store.maps, k) ? k : 'atlas'; picked = null; save();
        view();
        if (own) { fit(); draw(); }
      },
      create() {
        const k = 'map-' + uid();
        let n = 1; while (Object.values(store.maps).some(m => m.name === 'Blank map ' + n)) n++;
        store.maps[k] = emptyMap('Blank map ' + n); api.open(k);
        return k;
      },
      rename(name) { name = tidy(name).slice(0, 60); if (name && blank()) { map().name = name; save(); api.onView(); } },
      remove() { const k = key(); if (k === 'atlas') return; delete store.maps[k]; histories.delete(k); save(); api.open('atlas'); },
      test(on) {
        if (on === testing) return;
        close(); drop(); testing = on; revealed.clear(); picked = null;
        view();
        if (own) { fit(); draw(); }
      },
      // After adding: bring the new things into view.
      bringIntoView(ids) { if (!ids.length) return; if (own) { fit(); draw(); } else reveal(ids[0]); },
    }));
  }

  window.AtlasMyMap = { ...logic, create };
})();
