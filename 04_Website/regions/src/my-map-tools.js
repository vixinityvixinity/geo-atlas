// The basics beside the Idea tool: blank maps, pasting a list or outline, saving to a file or a picture, tidying,
// and a self-test that hides names. The first half is plain logic; the second half is one menu in the annotate bar.
(() => {
  'use strict';
  const L = typeof module === 'object' && module.exports ? require('./my-map.js') : window.AtlasMyMap;

  // ---------------------------------------------------------------- a pasted list or outline
  const BULLET = /^(?:[-*+•◦▪‣]|\d{1,3}[.)]|[a-zA-Z][.)])\s+(?:\[[ xX]?\]\s+)?/;
  // Reads pasted text into the same {ideas, rows} as typed lines. An indented line belongs to the line above it,
  // and so do bullets under a "Heading:" or a "# Heading". find(name) returns {ref, exact} or null.
  function outline(text, find, known) {
    const ideas = new Map(), rows = [], parentOf = new Map(), stack = [], colons = new Map();
    const idea = (name, key = L.bare(name)) => {
      if (!ideas.has(key)) ideas.set(key, { name, match: find(name), keep: false });
      return key;
    };
    const link = (from, to, rel) => { if (from !== to && !rows.some(r => r.from === from && r.to === to && r.rel === rel)) rows.push({ from, rel, to }); };
    // "Causes" under two different headings is two ideas, not one shared by both.
    const child = (name, parent) => {
      let key = L.bare(name), n = 1;
      while (parentOf.has(key) && parentOf.get(key) !== parent) key = L.bare(name) + '\u0000' + ++n;
      parentOf.set(key, parent);
      return idea(name, key);
    };
    for (const raw of text.split(/\r?\n/).slice(0, 500)) {
      let line = raw.trim();
      if (!line) continue;
      let depth = raw.match(/^\s*/)[0].replace(/\t/g, '    ').length;
      const heading = line.match(/^(#{1,6})\s+/);
      if (heading) { depth = heading[1].length - 100; line = line.slice(heading[0].length); }
      else if (BULLET.test(line)) { line = line.replace(BULLET, ''); if (colons.get(depth)) depth += .5; }
      else colons.set(depth, /[:：]$/.test(line));
      line = line.replace(/[:：]$/, '').trim();
      const parsed = L.parseLine(line, known);
      if (!parsed.length) continue;
      while (stack.length && stack.at(-1).depth >= depth) stack.pop();
      const parent = stack.at(-1)?.key;
      let key;
      if (parsed.length === 1 && parsed[0].name) {
        key = parent === undefined ? idea(parsed[0].name) : child(parsed[0].name, parent);
        if (parent === undefined) rows.push({ name: key }); else link(parent, key, '');
      } else {
        for (const r of parsed) { const from = idea(r.from), to = idea(r.to); link(from, to, r.rel.slice(0, 60)); key = to; }
        if (parent !== undefined) link(parent, L.bare(parsed[0].from), '');
      }
      stack.push({ depth, key });
    }
    const linked = new Set(rows.flatMap(r => r.from === undefined ? [] : [r.from, r.to]));
    return { ideas, rows: rows.filter(r => r.from !== undefined || !linked.has(r.name)) };
  }

  // ---------------------------------------------------------------- tidying
  // Places ids left to right along their links, so that a chain reads across and branches stack. Ideas with no link
  // go in a block underneath. Returns Map(id -> {x, y}), centred on (0, 0).
  function arrange(ids, links, gapX = 190, gapY = 66) {
    const mine = new Set(ids), out = new Map(ids.map(id => [id, []])), into = new Set(), linked = new Set();
    for (const l of links) if (mine.has(l.from) && mine.has(l.to) && l.from !== l.to) { out.get(l.from).push(l.to); into.add(l.to); linked.add(l.from); linked.add(l.to); }
    const at = new Map(), seen = new Set();
    let row = 0;
    const walk = (id, depth) => {
      seen.add(id);
      const ys = [];
      for (const next of out.get(id)) if (!seen.has(next)) ys.push(walk(next, depth + 1));
      const y = ys.length ? (ys[0] + ys.at(-1)) / 2 : row++ * gapY;
      at.set(id, { x: depth * gapX, y });
      return y;
    };
    for (const id of ids) if (linked.has(id) && !into.has(id) && !seen.has(id)) walk(id, 0);
    for (const id of ids) if (linked.has(id) && !seen.has(id)) walk(id, 0); // a loop has no first idea
    const alone = ids.filter(id => !linked.has(id)), across = Math.max(1, Math.round(Math.sqrt(alone.length / 2)));
    alone.forEach((id, k) => at.set(id, { x: (k % across) * gapX, y: (row + Math.floor(k / across)) * gapY }));
    const xs = [...at.values()].map(p => p.x), ys = [...at.values()].map(p => p.y);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2;
    for (const p of at.values()) { p.x -= cx; p.y -= cy; }
    return at;
  }

  if (typeof module === 'object' && module.exports) { module.exports = { outline, arrange }; return; }

  // ---------------------------------------------------------------- saving
  // A tablet offers its share sheet (Files, Photos, AirDrop); a computer downloads.
  async function deliver(blob, name) {
    const file = new File([blob], name, { type: blob.type });
    if (matchMedia('(pointer: coarse)').matches && navigator.canShare?.({ files: [file] })) {
      try { return await navigator.share({ files: [file] }); }
      catch (error) { if (error.name === 'AbortError') return; } // otherwise fall back to a download
    }
    const a = document.createElement('a'), url = URL.createObjectURL(blob);
    a.href = url; a.download = name; document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  }
  const fileName = name => (name.replace(/[\\/:*?"<>|]+/g, ' ').trim() || 'map');

  // The reader's map alone, drawn fresh: their ideas, their links and the names of any concepts they link to.
  function picture(ideas) {
    const m = ideas.map(), css = getComputedStyle(document.querySelector('.mymap-layer'));
    const paper = css.getPropertyValue('--paper').trim() || '#fff', ink = css.getPropertyValue('--ink').trim() || '#111';
    const mine = css.getPropertyValue('--mine').trim() || '#7442c8', font = getComputedStyle(document.body).fontFamily;
    const refs = new Set(Object.keys(m.nodes)), links = Object.values(m.links).filter(l => ideas.posOf(l.from) && ideas.posOf(l.to));
    for (const l of links) { refs.add(l.from); refs.add(l.to); }
    if (!refs.size) return null;
    const at = new Map([...refs].map(r => [r, ideas.posOf(r)]));
    const xs = [...at.values()].map(p => p.x), ys = [...at.values()].map(p => p.y), pad = 110;
    const x0 = Math.min(...xs) - pad, y0 = Math.min(...ys) - pad / 2, w = Math.max(...xs) + pad - x0, h = Math.max(...ys) + pad - y0;
    const scale = Math.min(2, 4096 / Math.max(w, h)); // tablets refuse very large canvases
    const canvas = document.createElement('canvas');
    canvas.width = Math.ceil(w * scale); canvas.height = Math.ceil(h * scale);
    const pen = canvas.getContext('2d');
    pen.fillStyle = paper; pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.setTransform(scale, 0, 0, scale, -x0 * scale, -y0 * scale);
    pen.textAlign = 'center'; pen.lineJoin = 'round';
    const write = (text, x, y, colour) => { pen.lineWidth = 4; pen.strokeStyle = paper; pen.strokeText(text, x, y); pen.fillStyle = colour; pen.fillText(text, x, y); };
    for (const l of links) {
      const a = at.get(l.from), b = at.get(l.to), dx = b.x - a.x, dy = b.y - a.y, len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len, cut = Math.min(14, len / 3);
      const x1 = a.x + ux * cut, y1 = a.y + uy * cut, x2 = b.x - ux * cut, y2 = b.y - uy * cut;
      pen.strokeStyle = pen.fillStyle = mine; pen.lineWidth = 2;
      pen.beginPath(); pen.moveTo(x1, y1); pen.lineTo(x2, y2); pen.stroke();
      if (l.rel !== 'is related to') { pen.beginPath(); pen.moveTo(x2, y2); pen.lineTo(x2 - ux * 10 - uy * 5, y2 - uy * 10 + ux * 5); pen.lineTo(x2 - ux * 10 + uy * 5, y2 - uy * 10 - ux * 5); pen.fill(); }
    }
    pen.font = '500 12px ' + font;
    for (const l of links) if (l.rel) { const a = at.get(l.from), b = at.get(l.to); write(l.rel, (a.x + b.x) / 2, (a.y + b.y) / 2 - 6, mine); }
    for (const [ref, p] of at) {
      const own = ref.startsWith('m:');
      pen.beginPath(); pen.arc(p.x, p.y, own ? 8 : 11, 0, Math.PI * 2);
      pen.fillStyle = own ? mine : paper; pen.fill();
      pen.strokeStyle = own ? paper : mine; pen.lineWidth = own ? 2 : 2.5; pen.stroke();
      pen.font = '600 13px ' + font;
      L.wrap(ideas.nameOf(ref)).forEach((line, k) => write(line.trim(), p.x, p.y + (own ? 24 : 27) + k * 16, ink));
    }
    return canvas;
  }

  // ---------------------------------------------------------------- the menu
  function attach(ideas, { element, button, workspace, row, pop, openPop, closePop, say, refresh }) {
    const mapName = () => ideas.current === 'atlas' ? 'On the atlas' : ideas.store.maps[ideas.current].name;
    const chip = button('', menu, row, 'mm-maps');
    row.prepend(chip);
    chip.setAttribute('aria-label', 'Maps');

    function menu() {
      if (!pop.hidden && pop.getAttribute('aria-label') === 'Maps') return closePop();
      ideas.commit(); closeSheet();
      openPop('Maps');
      element('strong', 'Maps', pop);
      for (const [key, m] of Object.entries(ideas.store.maps)) {
        const b = button(key === 'atlas' ? 'On the atlas' : m.name, () => { closePop(); ideas.open(key); refresh(); }, pop);
        b.setAttribute('aria-current', key === ideas.current);
      }
      button('+ New blank map', () => { closePop(); ideas.create(); refresh(); say('A blank map. Tap to write, drag to link.'); }, pop);
      element('hr', '', pop);
      const count = ideas.count;
      button('Paste a list…', () => { closePop(); paste(''); }, pop);
      button('Hide names and test me', () => { closePop(); ideas.test(true); refresh(); }, pop).disabled = !count;
      button('Save as a picture', () => {
        closePop();
        const canvas = picture(ideas), name = fileName(mapName()) + '.png';
        canvas?.toBlob(blob => blob ? deliver(blob, name) : say('Couldn’t make the picture.'), 'image/png');
      }, pop).disabled = !count;
      button('Save to a file', () => {
        closePop();
        const data = { mymap: 1, current: ideas.current, maps: { [ideas.current]: ideas.store.maps[ideas.current] } };
        deliver(new Blob([JSON.stringify(data)], { type: 'application/json' }), fileName(mapName()) + '.json');
      }, pop).disabled = !count;
      button('Open a file…', () => { closePop(); file.click(); }, pop);
      if (ideas.current === 'atlas') return;
      button('Tidy up', () => { closePop(); tidyUp(); }, pop).disabled = !count;
      button('Rename…', () => {
        pop.replaceChildren();
        element('strong', 'Name this map', pop);
        const input = element('input', '', pop); input.value = mapName(); input.maxLength = 60; input.setAttribute('aria-label', 'Map name');
        const done = () => { ideas.rename(input.value); closePop(); };
        input.onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter') done(); else if (e.key === 'Escape') closePop(); };
        button('Save name', done, pop);
        input.focus(); input.select();
      }, pop);
      const remove = button('Delete this map', () => {
        if (!remove.dataset.sure) { remove.dataset.sure = '1'; remove.textContent = 'Tap again to delete for good'; return; }
        closePop(); ideas.remove(); refresh();
      }, pop, 'ink-danger');
    }

    function tidyUp() {
      ideas.change(m => {
        for (const [id, p] of arrange(Object.keys(m.nodes), Object.values(m.links))) Object.assign(m.nodes[id], p);
      });
      ideas.bringIntoView(Object.keys(ideas.map().nodes));
    }

    // ---- opening a file: a saved map, or the backup that "Export all annotations" makes
    const file = element('input', '', workspace); file.type = 'file'; file.accept = '.json,application/json'; file.hidden = true; file.className = 'mm-file';
    file.onchange = async () => {
      const source = file.files[0];
      if (!source) return;
      file.value = '';
      try {
        let data = JSON.parse(await source.text());
        if (data?.ideas) data = data.ideas;
        const keys = Object.keys(L.clean(data).maps);
        const added = ideas.merge(data);
        // A saved blank map opens; so does the atlas layer when that is what the file holds.
        const key = keys.includes(data.current) ? data.current : keys.findLast(k => k !== 'atlas') || 'atlas';
        ideas.open(key); refresh();
        say(added ? 'Opened.' : 'Everything in that file is already here.');
      } catch { say('That file is not a saved map.'); }
    };

    // ---- pasting, with what it will make shown before it is made
    let sheet = null;
    function closeSheet() { sheet?.remove(); sheet = null; }
    // `direct` adds at once: a single typed sentence such as "A causes B" needs no second look.
    function paste(text, where, direct) {
      closeSheet();
      const index = () => L.nameIndex(ideas.names());
      // On the atlas, a pasted list can link to concepts. A blank map stands alone.
      const read = value => { const i = index(); return outline(value, i.find, i.has); };
      if (direct) { const p = read(text); return add(p, where); }
      sheet = element('div', '', workspace, 'mm-sheet glass');
      sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-label', 'Paste a list');
      element('strong', 'Paste a list or outline', sheet);
      const input = element('textarea', '', sheet); input.rows = 5; input.value = text;
      input.placeholder = 'Rain causes mud\nTopic\n  part of it (indented)';
      input.setAttribute('aria-label', 'List to add');
      const preview = element('ul', '', sheet);
      const actions = element('div', '', sheet, 'mm-actions');
      let plan = null, kept = new Set();
      const ok = button('Add', () => { const p = plan; closeSheet(); add(p, where); }, actions, 'mm-add');
      button('Cancel', closeSheet, actions);
      function show() {
        plan = read(input.value);
        for (const [key, i] of plan.ideas) if (kept.has(key)) i.keep = true;
        preview.replaceChildren();
        const word = key => { const i = plan.ideas.get(key); return i.match && !i.keep ? ideas.nameOf(i.match.ref) : i.name; };
        for (const r of plan.rows.slice(0, 60)) element('li', r.from === undefined ? word(r.name) : `${word(r.from)} ${r.rel ? `— ${r.rel} →` : '→'} ${word(r.to)}`, preview);
        if (plan.rows.length > 60) element('li', `and ${plan.rows.length - 60} more`, preview);
        // A name that is only close to one already there is the reader's call.
        for (const [key, i] of [...plan.ideas].filter(([, i]) => i.match && !i.match.exact).slice(0, 20)) {
          const label = element('label', '', preview), box = element('input', '', label); box.type = 'checkbox'; box.checked = !i.keep;
          label.append(` “${i.name}” is “${ideas.nameOf(i.match.ref)}”`);
          box.onchange = () => { box.checked ? kept.delete(key) : kept.add(key); show(); };
        }
        const fresh = [...plan.ideas.values()].filter(i => !i.match || i.keep).length, links = plan.rows.filter(r => r.from !== undefined).length;
        ok.textContent = plan.ideas.size ? `Add ${fresh} ${fresh === 1 ? 'idea' : 'ideas'}, ${links} ${links === 1 ? 'link' : 'links'}` : 'Add';
        ok.disabled = !plan.ideas.size;
      }
      input.oninput = show;
      input.onkeydown = e => { e.stopPropagation(); if (e.key === 'Escape') closeSheet(); };
      sheet.onkeydown = e => e.stopPropagation();
      show();
      input.focus({ preventScroll: true });
    }
    function add(p, where) {
      if (!p.ideas.size) return;
      const paper = ideas.own, r = ideas.size();
      const home = where || ideas.toMap({ x: r.width / 2, y: r.height * .42 });
      // On the atlas, names only separate once the view is close enough to read them.
      const k = paper ? 1 : Math.max(1 / (ideas.toMap({ x: 1, y: 0 }).x - ideas.toMap({ x: 0, y: 0 }).x), 1), gapX = 170 / k, gapY = 66 / k;
      const made = ideas.change(m => {
        const taken = Object.keys(m.nodes).map(id => ideas.posOf(id, m));
        const made = L.apply(m, p, { posOf: ref => ideas.posOf(ref, m), home, gapX, gapY, taken: [...taken], anchor: ideas.key() === 'atlas' ? ideas.anchor : null });
        // A batch that stands on its own is laid out as a tree, below what is already there.
        if (made.nodes.length > 1 && [...p.ideas.values()].every(i => !i.match || i.keep)) {
          const spots = arrange(made.nodes, made.links.map(id => m.links[id]), gapX * 1.1, gapY);
          const top = Math.min(...[...spots.values()].map(s => s.y)), left = Math.min(...[...spots.values()].map(s => s.x));
          const base = taken.length ? { x: Math.min(...taken.map(q => q.x)) - left, y: Math.max(...taken.map(q => q.y)) + gapY * 1.5 - top } : home;
          for (const [id, s] of spots) {
            const n = m.nodes[id]; n.x = base.x + s.x; n.y = base.y + s.y;
            delete n.at; if (ideas.key() === 'atlas') { const a = ideas.anchor(n); if (a) n.at = a; }
          }
        }
        return made;
      });
      say(made.nodes.length || made.links.length ? `Added ${made.nodes.length} ${made.nodes.length === 1 ? 'idea' : 'ideas'} and ${made.links.length} ${made.links.length === 1 ? 'link' : 'links'}.` : 'That is already on the map.');
      ideas.bringIntoView(made.nodes);
    }
    ideas.paste = paste;

    // ---- the self-test's own bar
    let test = null;
    ideas.onView = () => {
      chip.textContent = mapName() + ' ▾';
      if (!ideas.testing) { test?.remove(); test = null; return; }
      closeSheet();
      if (!test) {
        test = element('div', '', workspace, 'mm-test glass'); test.setAttribute('role', 'group'); test.setAttribute('aria-label', 'Self-test');
        element('span', 'Say a name, then tap it to check.', test);
        button('Show all', () => {
          const all = [...document.querySelectorAll('.mm-node')].map(g => g.dataset.id);
          const hide = all.every(id => ideas.revealed.has(id));
          ideas.revealed.clear(); if (!hide) for (const id of all) ideas.revealed.add(id);
          ideas.render(); ideas.onView();
        }, test, 'mm-all');
        button('Done testing', () => { ideas.test(false); refresh(); }, test, 'mm-add');
      }
      const nodes = [...document.querySelectorAll('.mm-node')];
      test.querySelector('.mm-all').textContent = nodes.every(g => ideas.revealed.has(g.dataset.id)) ? 'Hide all' : 'Show all';
    };
    ideas.onView();
    // Leaving the bar (Done) closes the paste box too.
    new MutationObserver(() => { if (!document.body.classList.contains('noting')) closeSheet(); }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  }

  window.AtlasMyMapTools = { attach, outline, arrange };
})();
