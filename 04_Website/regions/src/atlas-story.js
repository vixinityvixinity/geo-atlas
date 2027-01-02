// River pilot: cause and effect, drawn on the map itself. Selecting a covered concept draws an arrow with a verb from
// each of its causes and to each of its results; the other relationship lines step back. Tapping the far concept (or
// its label at the edge of the view, when it is out of sight) carries the chain on. The panel says the same in words.
// Content: 03_Atlas_Core/proposals/river-story-01 (candidate links, not yet in Core).
const storyLinks = id => typeof ATLAS_STORY === 'undefined' ? [] : ATLAS_STORY.links.filter(l => l.kind === 'leads' && (l.from === id || l.to === id));
const storyName = id => ATLAS_STORY.concepts.find(c => c.id === id)?.name || id;

function startStory() {
  if (typeof ATLAS_STORY === 'undefined' || !model) return;
  const data = ATLAS_STORY, nodeOf = new Map(model.nodes.map((n, i) => [n.id, i]));
  if (data.concepts.some(c => !nodeOf.has(c.id))) return; // not the Core map
  const stage = canvas.parentElement, S = world.state, SVG = 'http://www.w3.org/2000/svg';
  const layer = document.createElement('div'); layer.className = 'story-links';
  stage.insertBefore(layer, stage.querySelector('.brand'));
  const svg = document.createElementNS(SVG, 'svg'); svg.setAttribute('aria-hidden', 'true'); layer.append(svg);
  const calmly = matchMedia('(prefers-reduced-motion: reduce)');
  let shown = -1, drawn = [];

  function build(i) {
    shown = i; drawn = []; svg.replaceChildren(); layer.querySelectorAll('button').forEach(b => b.remove());
    const id = model.nodes[i]?.id;
    for (const l of id ? storyLinks(id) : []) {
      const a = nodeOf.get(l.from), b = nodeOf.get(l.to), other = a === i ? b : a;
      const halo = document.createElementNS(SVG, 'path'), line = document.createElementNS(SVG, 'path'), head = document.createElementNS(SVG, 'path');
      halo.classList.add('halo'); line.classList.add('line'); head.classList.add('head'); svg.append(halo, line, head);
      line.setAttribute('pathLength', '1');
      const pill = document.createElement('button'); pill.type = 'button'; pill.className = 'story-verb glass';
      pill.dataset.id = model.nodes[other].id;
      pill.setAttribute('aria-label', `${storyName(l.from)} ${l.verb} ${storyName(l.to)}. Go to ${storyName(model.nodes[other].id)}.`);
      pill.addEventListener('click', () => locate(other));
      layer.append(pill);
      drawn.push({ l, a, b, other, halo, line, head, pill, text: '' });
      // The line grows from cause to effect, so the direction reads before the arrowhead is found.
      if (!calmly.matches) {
        line.animate([{ strokeDasharray: '1 1', strokeDashoffset: 1 }, { strokeDasharray: '1 1', strokeDashoffset: 0 }], { duration: 320, easing: 'cubic-bezier(.23,1,.32,1)' });
        for (const e of [head, pill]) e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, delay: 120, fill: 'backwards', easing: 'ease-out' });
      }
    }
  }

  const inside = (p, r) => p.x > r.x0 && p.x < r.x1 && p.y > r.y0 && p.y < r.y1;
  const overlaps = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;
  // What floats over the map, in stage pixels.
  function covers() {
    const o = stage.getBoundingClientRect(), out = [];
    for (const e of document.querySelectorAll('.search-pill, .brand, .map-tools, .concept-window, .diagram-window, .inspector')) {
      const r = e.getBoundingClientRect();
      if (r.width && r.height && getComputedStyle(e).visibility !== 'hidden') out.push({ x0: r.left - o.left, y0: r.top - o.top, x1: r.right - o.left, y1: r.bottom - o.top });
    }
    return out;
  }
  function paint() {
    if (world.selected !== shown) build(world.selected);
    if (!drawn.length) return;
    const view = { x0: (S.left || 0) + 8, y0: 60, x1: S.W - 8, y1: S.H - S.inset - 8 };
    const blocked = covers(), placed = [], me = world.position(shown);
    for (const d of drawn) {
      const far = world.position(d.other), out = !inside(far, view) || blocked.some(r => inside(far, r));
      const from = world.position(d.a), to = world.position(d.b);
      // A slight bend, so a cause and a result that lie the same way do not draw over each other.
      const dx = to.x - from.x, dy = to.y - from.y, len = Math.hypot(dx, dy) || 1, bend = Math.min(48, len * .14);
      const c = { x: (from.x + to.x) / 2 + dy / len * bend, y: (from.y + to.y) / 2 - dx / len * bend };
      const at = t => ({ x: (1 - t) ** 2 * from.x + 2 * t * (1 - t) * c.x + t * t * to.x, y: (1 - t) ** 2 * from.y + 2 * t * (1 - t) * c.y + t * t * to.y });
      const path = `M${from.x.toFixed(1)} ${from.y.toFixed(1)}Q${c.x.toFixed(1)} ${c.y.toFixed(1)} ${to.x.toFixed(1)} ${to.y.toFixed(1)}`;
      d.halo.setAttribute('d', path); d.line.setAttribute('d', path);
      // The arrowhead stops short of the dot it points at.
      const tip = at(Math.max(.5, 1 - 14 / len)), back = at(Math.max(.4, 1 - 24 / len));
      const ux = tip.x - back.x, uy = tip.y - back.y, u = Math.hypot(ux, uy) || 1, x = ux / u, y = uy / u;
      d.head.setAttribute('d', len < 26 ? '' : `M${tip.x.toFixed(1)} ${tip.y.toFixed(1)}L${(tip.x - x * 11 - y * 6).toFixed(1)} ${(tip.y - y * 11 + x * 6).toFixed(1)}L${(tip.x - x * 11 + y * 6).toFixed(1)} ${(tip.y - y * 11 - x * 6).toFixed(1)}Z`);
      // Near: the verb alone, on its line. Out of sight: a whole phrase with the name, where the line leaves the view.
      const name = storyName(model.nodes[d.other].id);
      const text = !out ? d.l.verb : d.other === d.b ? `${d.l.verb} ${name} →` : `← ${name} ${d.l.verb}`;
      if (text !== d.text) { d.text = text; d.pill.textContent = text; d.w = d.pill.offsetWidth; d.h = d.pill.offsetHeight; d.pill.classList.toggle('away', out); }
      const w = d.w / 2, h = d.h / 2, room = { x0: view.x0 + w, y0: view.y0 + h, x1: view.x1 - w, y1: view.y1 - h };
      const box = p => ({ x0: p.x - w - 3, y0: p.y - h - 3, x1: p.x + w + 3, y1: p.y + h + 3 });
      const free = p => { const r = box(p); return !blocked.some(q => overlaps(r, q)) && !placed.some(q => overlaps(r, q)) && !inside(me, r); };
      // Try along the line (from the far end inward when it leaves the view), then above and below.
      const ts = out ? Array.from({ length: 30 }, (_, k) => (30 - k) / 32) : [.5, .62, .38, .72, .28];
      let spot = null;
      for (const shift of [0, -1, 1, -2, 2, -3, 3]) {
        for (const t of ts) {
          const q = at(d.other === d.b ? t : 1 - t), p = { x: q.x, y: q.y + shift * (d.h + 6) };
          if (p.x >= room.x0 && p.x <= room.x1 && p.y >= room.y0 && p.y <= room.y1 && free(p)) { spot = p; break; }
          if (out) { const e = { x: clamp(p.x, room.x0, room.x1), y: clamp(p.y, room.y0, room.y1) }; if ((e.x !== p.x || e.y !== p.y) && Math.hypot(e.x - me.x, e.y - me.y) > 60 && free(e)) { spot = e; break; } }
        }
        if (spot) break;
      }
      // An effect on screen whose line is too short or crowded to carry its verb still shows the arrow.
      d.pill.hidden = !spot;
      if (spot) { placed.push(box(spot)); d.pill.style.transform = `translate(${(spot.x - w).toFixed(1)}px, ${(spot.y - h).toFixed(1)}px)`; }
    }
  }
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  world.on('chain', paint);
  // The map dims everything but the chain's own concepts, and leaves its other lines out while the chain shows.
  world.setChains(new Map(data.concepts.map(c => [nodeOf.get(c.id), storyLinks(c.id).map(l => nodeOf.get(l.from === c.id ? l.to : l.from))]).filter(([, ends]) => ends.length)));
  api.story = { has: id => storyLinks(id).length > 0, get drawn() { return drawn.map(d => ({ from: d.l.from, verb: d.l.verb, to: d.l.to })); } };
}

// The same chain in words, in the concept's panel.
function storyLine(id, parent) {
  const links = storyLinks(id); if (!links.length) return;
  const make = (tag, cls, into, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; into.append(e); return e; };
  const box = make('div', 'story-line', parent);
  for (const [title, list, end] of [['Caused by', links.filter(l => l.to === id), 'from'], ['Leads to', links.filter(l => l.from === id), 'to']]) {
    if (!list.length) continue;
    const row = make('p', '', box); make('span', 'story-title', row, title + ' ');
    list.forEach((l, k) => {
      const b = make('button', 'story-go', row, storyName(l[end])); b.type = 'button'; b.title = `${storyName(l.from)} ${l.verb} ${storyName(l.to)}`;
      b.addEventListener('click', () => locate(l[end]));
      if (k < list.length - 1) row.append(', ');
    });
  }
  const src = make('details', '', box); make('summary', '', src, 'Sources for these links (trial, not yet checked)');
  for (const k of new Set(links.flatMap(l => l.sources))) { const a = make('a', '', make('p', '', src), ATLAS_STORY.sources[k].title); a.href = ATLAS_STORY.sources[k].url; a.target = '_blank'; a.rel = 'noopener noreferrer'; }
}
