// Drawing marks: a list of drawn things in, SVG markup out. No page state, no randomness that changes between
// renders. Paint textures follow the soft-paint figure style (08_Tools/diagrams/paint.py): smooth curves, seeded
// unevenness, a darker dried rim and tapered pen lines.
(() => {
  'use strict';
  const INK = '#2f2a24';
  const PAPER = '#fbf6ea';
  const PAINT = {
    land: { body: '#dde3bb', rim: '#a9b57c' },
    sand: { body: '#ead193', rim: '#b89a55' },
    water: { body: '#a7cfdf', rim: '#55808f' },
    rock: { body: '#c4ab88', rim: '#7a5d3c' },
    trees: { body: '#93a967', rim: '#5d7040' },
  };

  // ---------------------------------------------------------------- geometry
  const f = n => Math.round(n * 10) / 10;
  const path = (pts, close) => 'M' + pts.map(p => f(p[0]) + ' ' + f(p[1])).join('L') + (close ? 'Z' : '');
  const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const length = pts => pts.reduce((sum, p, i) => sum + (i ? dist(pts[i - 1], p) : 0), 0);

  function random(seed) {
    let s = seed >>> 0 || 1;
    return (lo = 0, hi = 1) => {
      s = s + 0x6D2B79F5 >>> 0;
      let t = Math.imul(s ^ s >>> 15, 1 | s);
      t ^= t + Math.imul(t ^ t >>> 7, 61 | t);
      return lo + (hi - lo) * ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  // Smooth 1-D value noise in -1..1.
  function noise(seed, scale) {
    const r = random(seed), v = Array.from({ length: 256 }, () => r(-1, 1));
    return x => {
      x /= scale;
      const i = Math.floor(x);
      let t = x - i;
      t = t * t * (3 - 2 * t);
      return v[i & 255] * (1 - t) + v[(i + 1) & 255] * t;
    };
  }
  // Even spacing along a polyline. Keeps the third value (pressure).
  function resample(pts, step) {
    if (pts.length < 2) return pts.slice();
    const out = [pts[0]];
    let left = step;
    for (let i = 1; i < pts.length; i++) {
      let [x0, y0, p0 = .5] = pts[i - 1];
      const [x1, y1, p1 = .5] = pts[i];
      let seg = Math.hypot(x1 - x0, y1 - y0);
      while (seg >= left) {
        const t = left / seg;
        x0 += (x1 - x0) * t; y0 += (y1 - y0) * t; p0 += (p1 - p0) * t;
        out.push([x0, y0, p0]);
        seg -= left;
        left = step;
      }
      left -= seg;
    }
    if (dist(out.at(-1), pts.at(-1)) > step * .3) out.push(pts.at(-1));
    return out;
  }
  // Catmull-Rom through the points, then evenly spaced.
  function spline(pts, step = 3) {
    if (pts.length < 3) return resample(pts, step);
    const p = [pts[0], ...pts, pts.at(-1)], dense = [];
    for (let s = 0; s + 3 < p.length; s++) {
      const [a, b, c, d] = p.slice(s, s + 4);
      const n = Math.max(4, Math.ceil(dist(b, c) / 2));
      for (let i = 0; i < n; i++) {
        const t = i / n;
        const at = k => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
          + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t);
        dense.push([at(0), at(1), (b[2] ?? .5) * (1 - t) + (c[2] ?? .5) * t]);
      }
    }
    dense.push(pts.at(-1));
    return resample(dense, step);
  }
  // A raw finger or pencil trace -> a few points that a smooth curve can run through. The reader drags these to
  // reshape what they drew.
  function controls(raw, spacing) {
    let pts = resample(raw, 3);
    for (let pass = 0; pass < 8; pass++)
      pts = pts.map((p, i) => i === 0 || i === pts.length - 1 ? p
        : [(pts[i - 1][0] + 2 * p[0] + pts[i + 1][0]) / 4, (pts[i - 1][1] + 2 * p[1] + pts[i + 1][1]) / 4, p[2]]);
    const out = resample(pts, spacing);
    if (out.length > 2 && dist(out.at(-1), out.at(-2)) < spacing * .5) out.splice(-2, 1);
    return out.map(p => [f(p[0]), f(p[1]), Math.round((p[2] ?? .5) * 100) / 100]);
  }
  // Handwriting is kept as written: one light pass against the jitter of the tip, and every point stays.
  const gentle = pts => pts.map((p, i) => {
    const a = pts[i - 1], b = pts[i + 1];
    const at = k => a && b ? (a[k] + 2 * p[k] + b[k]) / 4 : p[k];
    return [Math.round(at(0) * 100) / 100, Math.round(at(1) * 100) / 100, Math.round((p[2] ?? .5) * 100) / 100];
  });
  function normals(pts) {
    return pts.map((p, i) => {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)];
      const n = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      return [(b[1] - a[1]) / n, -(b[0] - a[0]) / n]; // left of travel on screen
    });
  }
  const off = (pts, nrm, d) => pts.map((p, i) => {
    const k = typeof d === 'number' ? d : typeof d === 'function' ? d(i) : d[i];
    return [p[0] + nrm[i][0] * k, p[1] + nrm[i][1] * k];
  });
  function rough(pts, seed, amp = 1.2, scale = 9) {
    const a = noise(seed, scale), b = noise(seed + 1, scale / 3.1);
    return off(pts, normals(pts), i => amp * (a(i * 3) + .45 * b(i * 3)));
  }
  const circle = (x, y, r) => `M${f(x - r)} ${f(y)}a${f(r)} ${f(r)} 0 1 1 ${f(2 * r)} 0a${f(r)} ${f(r)} 0 1 1 ${f(-2 * r)} 0Z`;

  // ---------------------------------------------------------------- marks
  const fill = (d, colour, op = 1) => `<path d="${d}" fill="${colour}"${op < 1 ? ` fill-opacity="${op}"` : ''}/>`;
  const line = (d, colour, w, op = 1, extra = '') => `<path d="${d}" fill="none" stroke="${colour}" stroke-width="${f(w)}" `
    + `stroke-linecap="round" stroke-linejoin="round"${op < 1 ? ` stroke-opacity="${op}"` : ''}${extra}/>`;
  // A pen stroke: width swells and thins along the line and tapers at both ends.
  function pen(pts, w, seed, colour = INK, taper = 8, op = 1, pressure = false, swell = .45) {
    if (pts.length < 2) return pts.length ? fill(circle(pts[0][0], pts[0][1], w * .6), colour, op) : '';
    const n = noise(seed, 38), nrm = normals(pts), m = pts.length - 1;
    const half = pts.map((p, i) => w / 2 * (1 + swell * n(i * 3)) * (pressure ? .45 + 1.1 * (p[2] ?? .5) : 1)
      * Math.min(1, .3 + i / taper, .3 + (m - i) / taper));
    return fill(path(off(pts, nrm, half).concat(off(pts, nrm, half.map(h => -h)).reverse()), true), colour, op);
  }

  // ---------------------------------------------------------------- paint brush
  function blob(o) {
    const pts = spline(o.points, 4);
    const r = o.size / 2, nrm = normals(pts), a = noise(o.seed, 30), b = noise(o.seed + 5, 11);
    // A plain colour is even; the textures have an uneven edge.
    const plainly = o.material === 'colour';
    const half = pts.map((p, i) => plainly ? r : r * (1 + .16 * a(i * 4) + .07 * b(i * 4)) * (.8 + .4 * (p[2] ?? .5)));
    let d = '';
    // One quad a step, all wound the same way, plus round joints: a stroke crossing itself stays solid.
    const left = off(pts, nrm, half), right = off(pts, nrm, half.map(h => -h));
    for (let i = 1; i < pts.length; i++) d += path([left[i - 1], left[i], right[i], right[i - 1]], true);
    for (let i = 0; i < pts.length; i += 2) d += circle(pts[i][0], pts[i][1], half[i] * .99);
    if (pts.length) d += circle(pts.at(-1)[0], pts.at(-1)[1], half.at(-1));
    // Drawn round and back to the start: fill the middle too, so a lake or an island is one stroke.
    if (closed(o)) d += path(clockwise(pts), true);
    return { pts, half, d };
  }
  // Strokes saved before filling had its own tool were filled when drawn back to their start; they still are.
  const closed = o => !o.open && o.points.length > 4 && dist(o.points[0], o.points.at(-1)) < Math.max(28, o.size * .8)
    && length(o.points) > o.size * 4;
  function clockwise(pts) {
    let area = 0;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[i], b = pts[(i + 1) % pts.length];
      area += a[0] * b[1] - b[0] * a[1];
    }
    // Circles and quads above run clockwise on screen (positive area); match them.
    return area < 0 ? pts.slice().reverse() : pts;
  }
  function inside(x, y, poly) {
    let hit = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const [x0, y0] = poly[j], [x1, y1] = poly[i];
      if ((y0 > y) !== (y1 > y) && x < (x1 - x0) * (y - y0) / (y1 - y0) + x0) hit = !hit;
    }
    return hit;
  }
  // Seeded points scattered over what a stroke covers.
  function scatter(o, shape, per, visit) {
    const rnd = random(o.seed + 11), { pts, half } = shape;
    for (let i = 0; i < pts.length; i++) {
      const n = Math.floor(per * half[i] * 8 + rnd());
      for (let k = 0; k < n; k++) {
        const a = rnd(0, 6.283), r = Math.sqrt(rnd()) * half[i] * .85;
        visit(pts[i][0] + Math.cos(a) * r, pts[i][1] + Math.sin(a) * r, rnd);
      }
    }
    if (closed(o)) {
      const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
      const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
      const n = Math.min(900, Math.floor((x1 - x0) * (y1 - y0) * per / 3));
      for (let k = 0; k < n; k++) {
        const x = rnd(x0, x1), y = rnd(y0, y1);
        if (inside(x, y, pts)) visit(x, y, rnd);
      }
    }
  }
  // A textured brush used in a colour of the reader's own takes its rim and marks from that colour.
  const shade = (hex, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(hex.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
  function texture(o, shape) {
    const own = o.colour && shade(o.colour, .55);
    if (o.material === 'sand' || o.material === 'rock') {
      let d = '';
      scatter(o, shape, o.material === 'sand' ? .012 : .005, (x, y) => { d += `M${f(x)} ${f(y)}h.1`; });
      return line(d, own || (o.material === 'sand' ? '#8a6a2c' : '#6e5132'), 1.7, .7);
    }
    if (o.material === 'land') {
      let d = '';
      scatter(o, shape, .00045, (x, y) => { d += `M${f(x - 4)} ${f(y - 3)}l3 6M${f(x)} ${f(y - 6)}v9M${f(x + 4)} ${f(y - 3)}l-3 6`; });
      return line(d, own || '#77864f', 1, .75);
    }
    if (o.material === 'water') {
      const nrm = normals(shape.pts);
      let s = '';
      const at = off(shape.pts, nrm, i => shape.half[i] * .25);
      for (let i = 8; i + 10 < at.length; i += 30) s += pen(at.slice(i, i + 10), 1.5, o.seed + i, '#f4fbfd', 4, .85);
      return s;
    }
    return '';
  }
  // Trees are stamped one by one along the stroke rather than laid as a wash.
  function trees(o, shape) {
    const spots = [];
    scatter(o, shape, .0022, (x, y, rnd) => {
      const r = rnd(9, 13);
      if (spots.every(s => Math.hypot(s.x - x, s.y - y) > (s.r + r) * .85)) spots.push({ x, y, r, seed: Math.floor(rnd(1, 1e6)) });
    });
    spots.sort((a, b) => a.y - b.y);
    return spots.map(({ x, y, r, seed }) => {
      const rnd = random(seed);
      const ring = Array.from({ length: 11 }, (_, t) => [x + (r + rnd(-1.5, 2)) * Math.cos(t / 11 * 6.283),
        y + (r * .82 + rnd(-1.5, 1.5)) * Math.sin(t / 11 * 6.283)]);
      const loop = spline([...ring, ring[0]], 3);
      return fill(path(loop.map(p => [p[0] + 3.5, p[1] + 4]), true), '#6f7f52', .25) + fill(path(loop, true), '#8aa35c', .92)
        + pen(rough(loop.slice(loop.length >> 3), seed, .35, 8), 1.3, seed, '#3f4a2c', 5);
    }).join('');
  }
  function paintLayers(o) {
    const shape = blob(o);
    if (o.material === 'trees') return { under: '', rim: '', body: '', over: trees(o, shape) };
    // A plain colour is just that colour; land, sand, water and rock have their textures.
    if (o.material === 'colour') return { under: '', rim: '', body: fill(shape.d, o.colour), over: '' };
    const c = o.colour ? { body: o.colour, rim: shade(o.colour, .7) } : PAINT[o.material];
    const mottle = spline(o.points, 6);
    const wob = rough(mottle, o.seed + 31, o.size * .12, 26);
    return {
      under: '',
      rim: line(shape.d, c.rim, 2.6, .85),
      body: fill(shape.d, c.body),
      over: (closed(o) ? '' : line(path(wob), c.rim, o.size * .36, o.material === 'land' ? .13 : .1)) + texture(o, shape),
    };
  }

  // ---------------------------------------------------------------- everything
  // Rubbing and moving replace an object but keep its points array, so its paint is worked out only once.
  const cache = new WeakMap();
  function layers(o) {
    const key = [o.size, o.material, o.colour, o.seed].join();
    let got = cache.get(o.points);
    if (got?.key !== key) cache.set(o.points, got = { key, ...paintLayers(o) });
    return got;
  }
  const groupOf = o => o.type === 'paint' ? o.material + (o.colour || '') : null;
  // The old river brush is gone; what it drew opens as plain water paint.
  const upgrade = o => o.type === 'river' ? { id: o.id, seed: o.seed, size: o.size, points: o.points, cuts: o.cuts, type: 'paint', material: 'water', open: true } : o;
  // Rubbed-out parts: the object is shown through a mask with the eraser's path cut from it. Ids only need to be
  // unique on the page, and thumbnails are separate documents.
  let masks = 0;
  // Everything an object can draw lies within this box; a mask any larger is slow to paint on a full page.
  function reach(o) {
    const pts = o.w ? [o.points[0], [o.points[0][0] + o.w, o.points[0][1] + o.h]] : o.kind === 'ellipse'
      ? [o.points[1], [2 * o.points[0][0] - o.points[1][0], 2 * o.points[0][1] - o.points[1][1]]] : o.points;
    const pad = 60 + (o.type === 'key' ? 500 : o.type === 'label' ? o.size * o.text.length : o.size || 0);
    const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), x = Math.min(...xs) - pad, y = Math.min(...ys) - pad;
    return `x="${f(x)}" y="${f(y)}" width="${f(Math.max(...xs) + pad - x)}" height="${f(Math.max(...ys) + pad - y)}"`;
  }
  function cutout(o, html) {
    if (!o.cuts?.length) return html;
    const id = 'ds-cut-' + ++masks;
    const holes = o.cuts.map(c => line(path(c.points.length > 1 ? c.points : [c.points[0], c.points[0]]), '#000', c.r * 2)).join('');
    const box = reach(o);
    return `<mask id="${id}" maskUnits="userSpaceOnUse" ${box}><rect ${box} fill="#fff"/>${holes}</mask><g mask="url(#${id})">${html}</g>`;
  }
  // A map cuts its own drawing only (draw-maps.js), so its name, legend and source line stay whole.
  const tag = (o, html) => html ? `<g data-id="${o.id}">${o.type === 'map' ? html : cutout(o, html)}</g>` : '';
  // Whether a point has been rubbed out of an object.
  const fine = new WeakMap(); // one sweep's path is shared by everything it passed over
  const rubbed = (o, p, spare = 0) => !!o.cuts?.some(c => {
    let pts = fine.get(c.points);
    if (!pts) fine.set(c.points, pts = resample(c.points, 3));
    return pts.some(q => dist(q, p) <= c.r - spare);
  });
  const esc = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const FONT = '-apple-system,BlinkMacSystemFont,&quot;Segoe UI&quot;,&quot;Noto Sans Thai&quot;,Arial,sans-serif';
  // An arrow runs from its first point to its last, bowed through the middle one.
  function arrow(o) {
    const pts = spline(o.points, 3);
    if (pts.length < 2) return '';
    const tip = pts.at(-1), back = pts[Math.max(0, pts.length - 5)];
    const ang = Math.atan2(tip[1] - back[1], tip[0] - back[0]);
    const head = 6 + o.size * 3;
    let out = pen(pts, o.size, o.seed, o.colour, 5);
    for (const turn of [2.65, -2.65])
      out += pen(spline([[tip[0] + head * Math.cos(ang + turn), tip[1] + head * Math.sin(ang + turn)], tip], 2), o.size, o.seed + 3, o.colour, 3);
    return out;
  }
  // ---------------------------------------------------------------- clean shapes, for models and graphs
  const TINTS = { Red: '#e8a99a', Orange: '#f2c999', Yellow: '#f3e3a6', Green: '#cfe0b4', Blue: '#bcd9e8', Grey: '#e0ddd3' };
  // A curve through every point with no unevenness, as cubic Béziers.
  function smooth(pts, shut) {
    const n = pts.length, at = i => shut ? pts[(i + n) % n] : pts[Math.max(0, Math.min(n - 1, i))];
    let d = 'M' + f(pts[0][0]) + ' ' + f(pts[0][1]);
    for (let i = 0; i < (shut ? n : n - 1); i++) {
      const a = at(i - 1), b = at(i), c = at(i + 1), e = at(i + 2);
      d += `C${f(b[0] + (c[0] - a[0]) / 6)} ${f(b[1] + (c[1] - a[1]) / 6)} ${f(c[0] - (e[0] - b[0]) / 6)} ${f(c[1] - (e[1] - b[1]) / 6)} ${f(c[0])} ${f(c[1])}`;
    }
    return d + (shut ? 'Z' : '');
  }
  function head(from, tip, size, colour) {
    const ang = Math.atan2(tip[1] - from[1], tip[0] - from[0]), len = 6 + size * 2.6;
    const side = turn => [tip[0] - len * Math.cos(ang + turn), tip[1] - len * Math.sin(ang + turn)];
    return fill(path([tip, side(.42), side(-.42)], true), colour);
  }
  // A line stops inside its arrowhead, so the point stays sharp.
  const short = (from, tip, size) => {
    const d = dist(from, tip) || 1, k = Math.max(0, 1 - (3 + size * 1.5) / d);
    return [from[0] + (tip[0] - from[0]) * k, from[1] + (tip[1] - from[1]) * k];
  };
  function shape(o) {
    const [a, b] = o.points;
    const stroke = `stroke="${o.colour}" stroke-width="${o.size}" stroke-linecap="round" stroke-linejoin="round"`
      + (o.dash ? ` stroke-dasharray="${o.size * 3} ${o.size * 2.5}"` : '');
    const area = `fill="${o.fill ? TINTS[o.fill] || o.fill : 'none'}" ${stroke}`;
    if (o.kind === 'rect') return `<rect x="${f(Math.min(a[0], b[0]))}" y="${f(Math.min(a[1], b[1]))}" width="${f(Math.abs(b[0] - a[0]))}" height="${f(Math.abs(b[1] - a[1]))}" ${area}/>`;
    if (o.kind === 'ellipse') return `<ellipse cx="${f(a[0])}" cy="${f(a[1])}" rx="${f(Math.abs(b[0] - a[0]))}" ry="${f(Math.abs(b[1] - a[1]))}" ${area}/>`;
    if (o.kind === 'axes') {
      // a: top of the upright axis, b: right-hand end of the level one.
      const top = [a[0], a[1]], origin = [a[0], b[1]], right = [b[0], b[1]];
      return `<path d="${path([short(origin, top, o.size), origin, short(origin, right, o.size)])}" fill="none" ${stroke}/>`
        + head(origin, top, o.size, o.colour) + head(origin, right, o.size, o.colour);
    }
    if (o.kind === 'curve') return `<path d="${smooth(o.points, o.closed)}" ${o.closed ? area : 'fill="none" ' + stroke}/>`;
    return `<path d="${path([a, o.arrow ? short(a, b, o.size) : b])}" fill="none" ${stroke}/>` + (o.arrow ? head(a, b, o.size, o.colour) : '');
  }
  // The outline of a shape as points, for touching it and for finding its ends.
  function trace(o) {
    const [a, b] = o.points;
    if (o.kind === 'rect') return [a, [b[0], a[1]], b, [a[0], b[1]], a];
    if (o.kind === 'axes') return [a, [a[0], b[1]], b];
    if (o.kind === 'ellipse') return Array.from({ length: 73 }, (_, i) =>
      [a[0] + Math.abs(b[0] - a[0]) * Math.cos(i / 36 * Math.PI), a[1] + Math.abs(b[1] - a[1]) * Math.sin(i / 36 * Math.PI)]);
    if (o.kind === 'curve') return spline(o.closed ? [...o.points, o.points[0]] : o.points, 6);
    return [a, b];
  }

  // A rough stroke, held still at its end -> the clean shape it was meant to be.
  function recognise(raw) {
    const pts = resample(raw, 4);
    const len = length(pts);
    if (len < 30) return null;
    const first = pts[0], last = pts.at(-1);
    const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const shut = dist(first, last) < len * .16 && Math.min(x1 - x0, y1 - y0) > 24;
    const round = p => [f(p[0]), f(p[1])];
    if (shut) {
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, rx = (x1 - x0) / 2, ry = (y1 - y0) / 2;
      const oval = pts.reduce((s, p) => s + Math.abs(Math.hypot((p[0] - cx) / rx, (p[1] - cy) / ry) - 1), 0) / pts.length;
      const box = pts.reduce((s, p) => s + Math.min(p[0] - x0, x1 - p[0], p[1] - y0, y1 - p[1]), 0) / pts.length / Math.min(rx, ry);
      if (box < .09 && box < oval) return { kind: 'rect', points: [round([x0, y0]), round([x1, y1])] };
      if (oval < .13) {
        const even = rx / ry > .85 && rx / ry < 1.18, r = (rx + ry) / 2;
        return { kind: 'ellipse', points: [round([cx, cy]), round([cx + (even ? r : rx), cy + (even ? r : ry)])] };
      }
    } else {
      const chord = dist(first, last) || 1;
      const off_ = pts.reduce((m, p) => Math.max(m, Math.abs((last[0] - first[0]) * (p[1] - first[1]) - (last[1] - first[1]) * (p[0] - first[0])) / chord), 0);
      if (off_ < Math.max(6, chord * .035)) return { kind: 'line', points: [round(first), round(last)] };
    }
    let even = pts;
    for (let pass = 0; pass < 40; pass++)
      even = even.map((p, i) => !shut && (i === 0 || i === even.length - 1) ? p
        : [0, 1].map(k => (even[(i - 1 + even.length) % even.length][k] + 2 * p[k] + even[(i + 1) % even.length][k]) / 4));
    const few = resample(even, Math.max(28, len / 9));
    if (shut && few.length > 3 && dist(few[0], few.at(-1)) < 30) few.pop();
    return { kind: 'curve', closed: shut, points: few.map(round) };
  }

  // points: where the words sit, and (optionally) the thing they point at.
  function label(o) {
    const [[x, y], target] = o.points;
    const rows = o.text.split('\n');
    const anchor = !target ? 'middle' : target[0] < x ? 'start' : 'end';
    let out = '';
    if (target) {
      const start = [x + (anchor === 'start' ? -5 : 5), y - o.size * .35];
      out += line(path([start, target]), INK, 1.4) + fill(circle(target[0], target[1], 2.8), INK);
    }
    return out + `<text x="${f(x)}" y="${f(y)}" text-anchor="${anchor}" font-family="${FONT}" font-size="${o.size}" fill="${o.colour}" `
      + `stroke="${PAPER}" stroke-width="${f(o.size * .24)}" stroke-linejoin="round" paint-order="stroke">`
      + rows.map((row, i) => `<tspan x="${f(x)}" dy="${i ? f(o.size * 1.25) : 0}">${esc(row)}</tspan>`).join('') + '</text>';
  }
  const picture = (o, exporting) => exporting && o.trace ? '' : `<image x="${f(o.points[0][0])}" y="${f(o.points[0][1])}" width="${f(o.w)}" `
    + `height="${f(o.h)}" href="${esc(o.src)}" preserveAspectRatio="none"${o.trace ? ' opacity="0.45" pointer-events="none"' : ''}/>`;
  function mark(o, exporting) {
    if (o.type === 'pen') return pen(spline(o.points, 1.2), o.size, o.seed, o.colour, 6, 1, true, 0);
    if (o.type === 'arrow') return arrow(o);
    if (o.type === 'shape') return shape(o);
    if (o.type === 'label') return label(o);
    if (o.type === 'map') { // draw-maps.js
      if (!o.trace) return globalThis.TGeoMarks.map(o);
      return exporting ? '' : `<g opacity="0.65" pointer-events="none">${globalThis.TGeoMarks.map(o)}</g>`;
    }
    if (o.type !== 'image') return globalThis.TGeoMarks.geo(o); // draw-geo.js
    return picture(o, exporting);
  }
  // Bottom to top: anything being traced (faint, and locked); maps; paint and pictures in the order they were made;
  // then everything drawn in line or written.
  const rank = o => groupOf(o) || (o.type === 'image' && !o.fill) ? 0 : 1;
  const plain = (objects, exporting) => objects.map(o => tag(o, mark(o, exporting))).join('');
  // Neighbouring strokes of one material flow together: every rim is laid first and the paint covers the inner
  // parts, so two dabs of sea become one sea.
  function paint(objects) {
    let out = '';
    for (let i = 0; i < objects.length;) {
      const kind = groupOf(objects[i]);
      let j = i;
      while (j < objects.length && groupOf(objects[j]) === kind) j++;
      const run = objects.slice(i, j);
      if (!kind) { out += plain(run); i = j; continue; }
      for (const part of ['under', 'rim', 'body', 'over']) out += run.map(o => tag(o, layers(o)[part])).join('');
      i = j;
    }
    return out;
  }
  // -> [painted, traced, written, maps]. Maps lie under the drawing, so paint can go on them.
  const split = objects => {
    const free = objects.filter(o => !o.trace && o.type !== 'map');
    return [free.filter(o => !rank(o)), objects.filter(o => o.trace), free.filter(o => rank(o)), objects.filter(o => o.type === 'map' && !o.trace)];
  };
  function render(objects, exporting) {
    const [painted, traced, written, maps] = split(objects.map(upgrade));
    return plain(traced, exporting) + plain(maps) + paint(painted) + plain(written, exporting);
  }
  function toSVG(doc, title = 'Drawing') {
    const size = globalThis.TGeoMarks.pageSize?.(doc) || doc; // draw-maps.js
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size.width} ${size.height}" width="${size.width}" height="${size.height}" role="img" aria-label="${esc(title)}">`
      + `<title>${esc(title)}</title><rect width="${size.width}" height="${size.height}" rx="18" fill="${PAPER}"/>${render(doc.objects, true)}</svg>`;
  }

  globalThis.TGeoMarks = { INK, PAPER, PAINT, TINTS, recognise, trace, upgrade, rubbed, render, paint, plain, split, rank, cutout, gentle, groupOf, toSVG, controls, spline, resample, closed, dist, inside, pen, path };
})();
