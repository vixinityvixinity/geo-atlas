// Map templates for the drawing tool: outlines from Natural Earth (public domain) in three projections, areas that the
// Fill tool can colour, and the legend of drawings made before people wrote their own. The outlines are separate files, loaded when first needed.
(() => {
  'use strict';
  const M = globalThis.TGeoMarks;
  // window: west, south, east, north. A continent is a window onto the world data, so its neighbours show too.
  const TEMPLATES = {
    world: { name: 'World', data: 'world', window: [-180, -58, 180, 84] },
    asia: { name: 'Asia', data: 'world', window: [25, -12, 150, 80] },
    europe: { name: 'Europe', data: 'world', window: [-25, 34, 60, 72] },
    africa: { name: 'Africa', data: 'world', window: [-20, -36, 55, 38] },
    northAmerica: { name: 'North America', data: 'world', window: [-170, 7, -50, 84] },
    southAmerica: { name: 'South America', data: 'world', window: [-84, -56, -33, 14] },
    oceania: { name: 'Oceania', data: 'world', window: [110, -48, 180, 2] },
    sea: { name: 'Southeast Asia', data: 'sea', window: [91, -11.5, 142, 29], scale: true },
    thailand: { name: 'Thailand', data: 'thailand', window: [96.5, 5, 106.5, 21], scale: true },
  };
  const RAD = Math.PI / 180;
  // Longitude (measured from the middle of the map) and latitude in radians -> x east, y north.
  const PROJECTIONS = {
    equal: { name: 'Equal Earth', at(l, p) { // Šavrič, Patterson and Jenny 2018
      const a = 1.340264, b = -.081106, c = .000893, d = .003796, m = Math.sqrt(3) / 2;
      const t = Math.asin(m * Math.sin(p)), t2 = t * t, t6 = t2 * t2 * t2;
      return [l * Math.cos(t) / (m * (a + 3 * b * t2 + t6 * (7 * c + 9 * d * t2))), t * (a + b * t2 + t6 * (c + d * t2))];
    } },
    mercator: { name: 'Mercator', at: (l, p) => [l, Math.log(Math.tan(Math.PI / 4 + p / 2))] },
    carree: { name: 'Plate carrée', at: (l, p) => [l, p] },
  };
  const COLOURS = { red: '#e08a76', orange: '#efb465', yellow: '#f0dc82', green: '#a9c77e', blue: '#86b9d6', purple: '#b9a3cf' };
  const CREDIT = 'Borders: Natural Earth’s de facto lines, not a claim by this atlas.';
  const f = n => Math.round(n * 10) / 10;
  const esc = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  // The projected outline of a window, in projection units.
  function outline(template, projection) {
    const [w, s, e, n] = TEMPLATES[template].window, half = (e - w) / 2, pts = [];
    const put = (l, p) => pts.push(PROJECTIONS[projection].at(l * RAD, p * RAD));
    for (let i = 0; i < 60; i++) put(-half + 2 * half * i / 60, n);
    for (let i = 0; i < 60; i++) put(half, n - (n - s) * i / 60);
    for (let i = 0; i < 60; i++) put(half - 2 * half * i / 60, s);
    for (let i = 0; i < 60; i++) put(-half, s + (n - s) * i / 60);
    return pts;
  }
  // Where a map object lies on the page: it is fitted inside its box (o.w by o.h), so that changing the projection
  // never pushes it off the page.
  function frame(o) {
    const pts = outline(o.template, o.projection), xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const k = Math.min(o.w / (x1 - x0), o.h / (y1 - y0));
    const w = (x1 - x0) * k, h = (y1 - y0) * k, x = o.points[0][0] + (o.w - w) / 2, y = o.points[0][1];
    return { x, y, w, h, k, at: p => [x + (p[0] - x0) * k, y + (y1 - p[1]) * k], from: p => [(p[0] - x) / k + x0, y1 - (p[1] - y) / k], edge: pts };
  }

  // Projection units back to longitude and latitude (radians).
  const INVERSE = {
    carree: (x, y) => [x, y],
    mercator: (x, y) => [x, 2 * Math.atan(Math.exp(y)) - Math.PI / 2],
    equal(x, y) {
      const a = 1.340264, b = -.081106, c = .000893, d = .003796, m = Math.sqrt(3) / 2;
      let t = y / a;
      for (let i = 0; i < 12; i++) {
        const t2 = t * t, t6 = t2 * t2 * t2;
        t -= (t * (a + b * t2 + t6 * (c + d * t2)) - y) / (a + 3 * b * t2 + t6 * (7 * c + 9 * d * t2));
      }
      const t2 = t * t, t6 = t2 * t2 * t2;
      return [x * m * (a + 3 * b * t2 + t6 * (7 * c + 9 * d * t2)) / Math.cos(t), Math.asin(Math.max(-1, Math.min(1, Math.sin(t) / m)))];
    },
  };
  // Rubbed-out parts stay over the same places when the projection changes.
  function reproject(o, projection) {
    if (!o.cuts?.length) return undefined;
    const old = frame(o), next = frame({ ...o, projection });
    const move = p => next.at(PROJECTIONS[projection].at(...INVERSE[o.projection](...old.from(p))));
    return o.cuts.map(c => ({ r: c.r * next.k / old.k, points: c.points.map(move) }));
  }

  // Legend entries, in the order of the colours, placed in rows under the map.
  function legend(o, box = frame(o)) {
    // Only what is coloured on this map: after a change of map some countries may be off it.
    const source = data()[TEMPLATES[o.template].data];
    const here = source && new Set(source.areas.map(a => a.n));
    // New maps have no legend: people write their own key. An older map keeps the one it had (`keyed`), which the
    // Fill tool never adds to.
    const shown = o.plain ? [] : Object.entries(o.fills).filter(([name]) => !here || here.has(name)).map(e => e[1])
      .filter(colour => !o.keyed || o.keyed.includes(colour));
    // The palette first, then any other colour poured in with the fill tool.
    const used = [...Object.keys(COLOURS).filter(c => shown.includes(c)), ...new Set(shown.filter(c => /^#[0-9a-f]{6}$/i.test(c)))];
    const entries = [];
    let x = 0, y = box.y + box.h + 12;
    used.forEach((colour, i) => {
      const name = o.names[colour] || 'Group ' + (i + 1), width = 30 + name.length * 8.6 + 22;
      if (x && x + width > Math.max(box.w, 320)) { x = 0; y += 28; }
      entries.push({ colour, name, x: box.x + x, y, width });
      x += width;
    });
    return { entries, bottom: used.length ? y + 28 : box.y + box.h + 6 };
  }
  // x, y, width, height of everything the object draws.
  function bounds(o) {
    const box = frame(o), { entries, bottom } = legend(o, box);
    const right = Math.max(box.x + Math.max(box.w, 400), ...entries.map(e => e.x + e.width)); // 400: the source line
    return [box.x, box.y - 26, right - box.x, bottom + 42 - box.y];
  }

  // The page grows to the right or downwards to hold every map, and shrinks again when one is removed.
  function pageSize(doc) {
    let { width, height } = doc;
    for (const o of doc.objects) {
      if (o.type !== 'map') continue;
      const [x, y, w, h] = bounds(o);
      width = Math.max(width, Math.ceil(x + w + 16));
      height = Math.max(height, Math.ceil(y + h + 16));
    }
    return { width, height };
  }

  const data = () => globalThis.TGeoMapData || {};
  const loading = new Map();
  function load(template) {
    const key = TEMPLATES[template].data;
    if (data()[key]) return Promise.resolve();
    if (!loading.has(key)) loading.set(key, new Promise((resolve, reject) => {
      const node = document.createElement('script');
      node.src = `map-${key}.js`;
      node.onload = resolve;
      node.onerror = () => { loading.delete(key); node.remove(); reject(new Error('The map did not load')); };
      document.head.append(node);
    }));
    return loading.get(key);
  }
  const ready = o => !!data()[TEMPLATES[o.template].data];

  // One area's rings -> path data. Longitudes are unwrapped round the middle of the map, so a ring never jumps across
  // the page; a ring that runs past one side is drawn again at the other, and the outline clips both.
  function trace(rings, template, projection, box) {
    const [w, s, e, n] = TEMPLATES[template].window, mid = (w + e) / 2, half = (e - w) / 2;
    const project = PROJECTIONS[projection].at;
    let d = '';
    for (const ring of rings) {
      const pts = [];
      let x = 0, y = 0, before = null, lo = Infinity, hi = -Infinity, south = Infinity, north = -Infinity;
      for (let i = 0; i < ring.length; i += 2) {
        x += ring[i]; y += ring[i + 1];
        let l = ((x / 100 - mid) % 360 + 540) % 360 - 180;
        if (before !== null) l += Math.round((before - l) / 360) * 360;
        before = l;
        const p = y / 100;
        pts.push([l, p]);
        lo = Math.min(lo, l); hi = Math.max(hi, l); south = Math.min(south, p); north = Math.max(north, p);
      }
      if (north < s || south > n) continue;
      for (const turn of [-360, 0, 360]) {
        if (hi + turn < -half || lo + turn > half) continue;
        d += 'M' + pts.map(([l, p]) => {
          // Mercator runs to infinity at the poles.
          const q = box.at(project((l + turn) * RAD, Math.max(-85, Math.min(85, p)) * RAD));
          return f(q[0]) + ' ' + f(q[1]);
        }).join('L') + 'Z';
      }
    }
    return d;
  }
  const shapes = new Map(); // colouring a country must not mean projecting the world again
  function geometry(o, box) {
    const key = [o.template, o.projection, f(box.x), f(box.y), f(box.k * 1000)].join();
    let got = shapes.get(key);
    if (got) return got;
    const source = data()[TEMPLATES[o.template].data];
    const each = list => (list || []).map(a => ({ name: a.n, d: trace(a.r, o.template, o.projection, box) })).filter(a => a.d);
    got = { areas: each(source.areas), context: each(source.context),
      edge: 'M' + box.edge.map(p => box.at(p).map(f).join(' ')).join('L') + 'Z' };
    if (shapes.size > 7) shapes.delete(shapes.keys().next().value);
    shapes.set(key, got);
    return got;
  }

  const FONT = '-apple-system,BlinkMacSystemFont,&quot;Segoe UI&quot;,&quot;Noto Sans Thai&quot;,Arial,sans-serif';
  const words = (x, y, size, colour, text) => `<text x="${f(x)}" y="${f(y)}" font-family="${FONT}" font-size="${size}" fill="${colour}">${esc(text)}</text>`;
  // East-west distance along the middle latitude of the map, which the label names.
  function scaleBar(o, box) {
    const [, s, , n] = TEMPLATES[o.template].window, lat = Math.round((s + n) / 2);
    const project = PROJECTIONS[o.projection].at;
    const pixels = (project(RAD, lat * RAD)[0] - project(0, lat * RAD)[0]) * box.k;
    const perKm = pixels / (111.32 * Math.cos(lat * RAD));
    const km = [2000, 1000, 500, 250, 200, 100, 50, 20, 10].find(v => v * perKm <= box.w * .45) || 10;
    const long = km * perKm, x = box.x + 10, y = box.y + box.h - 12, label = `${km} km at ${Math.abs(lat)}°${lat < 0 ? 'S' : 'N'}`;
    return `<rect x="${f(x - 5)}" y="${f(y - 22)}" width="${f(Math.max(long, label.length * 6.4) + 10)}" height="29" rx="6" fill="#fbf6ea" fill-opacity=".88"/>`
      + `<path d="M${f(x)} ${f(y - 5)}V${f(y)}H${f(x + long)}V${f(y - 5)}" fill="none" stroke="#2f2a24" stroke-width="2"/>` + words(x, y - 9, 11, '#2f2a24', label);
  }
  function draw(o) {
    const box = frame(o);
    if (!ready(o)) return `<rect x="${f(box.x)}" y="${f(box.y)}" width="${f(box.w)}" height="${f(box.h)}" fill="#d7e7ee"/>`
      + words(box.x + 14, box.y + 24, 14, '#6a6156', 'Loading the map…');
    const shape = geometry(o, box), clip = 'mc-' + o.id;
    const outline_ = (d, extra) => `<path d="${d}" stroke="#8a8068" stroke-width=".6" stroke-linejoin="round" fill-rule="evenodd" ${extra}/>`;
    const title = words(box.x, box.y - 9, 15, '#2f2a24', TEMPLATES[o.template].name);
    let out = `<clipPath id="${clip}"><path d="${shape.edge}"/></clipPath><path d="${shape.edge}" fill="#d7e7ee"/><g clip-path="url(#${clip})">`;
    for (const a of shape.context) out += outline_(a.d, 'fill="#dcd8cc" stroke-opacity=".6"');
    for (const a of shape.areas) out += outline_(a.d, `fill="${esc(COLOURS[o.fills[a.name]] || o.fills[a.name] || '#f1ead6')}" data-area="${esc(a.name)}"`);
    out += `</g><path d="${shape.edge}" fill="none" stroke="#8a8068" stroke-width="1"/>`;
    out = title + M.cutout(o, out);
    if (o.scale && TEMPLATES[o.template].scale) out += scaleBar(o, box);
    const key = legend(o, box);
    for (const e of key.entries) out += `<g data-legend="${e.colour}"><rect x="${f(e.x - 4)}" y="${f(e.y - 4)}" width="${f(e.width - 10)}" height="26" fill="#fbf6ea" fill-opacity="0"/>`
      + `<rect x="${f(e.x)}" y="${f(e.y + 1)}" width="17" height="17" rx="4" fill="${COLOURS[e.colour] || e.colour}" stroke="#8a8068" stroke-width=".6"/>`
      + words(e.x + 25, e.y + 15, 16, '#2f2a24', e.name) + '</g>';
    return out + words(box.x, key.bottom + 11, 11, '#6a6156', CREDIT);
  }

  Object.assign(M, { mapLegend: o => legend(o).entries.map(e => e.colour), map: draw, mapTemplates: TEMPLATES, mapProjections: PROJECTIONS, mapColours: COLOURS,
    mapFrame: frame, mapBounds: bounds, mapReproject: reproject, pageSize, mapReady: ready,
    loadMaps: objects => Promise.all(objects.filter(o => o.type === 'map').map(o => load(o.template))) });
})();
