// Drawing marks in the soft-paint figure style: a list of drawn things in, SVG markup out. No page state, no
// randomness that changes between renders. The brush steps follow 08_Tools/diagrams/handdrawn.py: smooth curves,
// widths and bank sides worked out from the bend, seeded unevenness, a darker dried rim and tapered pen lines.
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
  function pen(pts, w, seed, colour = INK, taper = 8, op = 1, pressure = false) {
    if (pts.length < 2) return pts.length ? fill(circle(pts[0][0], pts[0][1], w * .6), colour, op) : '';
    const n = noise(seed, 38), nrm = normals(pts), m = pts.length - 1;
    const half = pts.map((p, i) => w / 2 * (1 + .45 * n(i * 3)) * (pressure ? .45 + 1.1 * (p[2] ?? .5) : 1)
      * Math.min(1, .3 + i / taper, .3 + (m - i) / taper));
    return fill(path(off(pts, nrm, half).concat(off(pts, nrm, half.map(h => -h)).reverse()), true), colour, op);
  }

  // ---------------------------------------------------------------- paint brush
  function blob(o) {
    const pts = spline(o.points, 4);
    const r = o.size / 2, nrm = normals(pts), a = noise(o.seed, 30), b = noise(o.seed + 5, 11);
    const half = pts.map((p, i) => r * (1 + .16 * a(i * 4) + .07 * b(i * 4)) * (.8 + .4 * (p[2] ?? .5)));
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
  const closed = o => o.points.length > 4 && dist(o.points[0], o.points.at(-1)) < Math.max(28, o.size * .8)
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
  function texture(o, shape) {
    const colour = PAINT[o.material];
    if (o.material === 'sand' || o.material === 'rock') {
      let d = '';
      scatter(o, shape, o.material === 'sand' ? .012 : .005, (x, y) => { d += `M${f(x)} ${f(y)}h.1`; });
      return line(d, o.material === 'sand' ? '#8a6a2c' : '#6e5132', 1.7, .7);
    }
    if (o.material === 'land') {
      let d = '';
      scatter(o, shape, .00045, (x, y) => { d += `M${f(x - 4)} ${f(y - 3)}l3 6M${f(x)} ${f(y - 6)}v9M${f(x + 4)} ${f(y - 3)}l-3 6`; });
      return line(d, '#77864f', 1, .75);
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
    const c = PAINT[o.material];
    const mottle = spline(o.points, 6);
    const wob = rough(mottle, o.seed + 31, o.size * .12, 26);
    return {
      under: '',
      rim: line(shape.d, c.rim, 2.6, .85),
      body: fill(shape.d, c.body),
      over: (closed(o) ? '' : line(path(wob), c.rim, o.size * .36, o.material === 'land' ? .13 : .1)) + texture(o, shape),
    };
  }

  // ---------------------------------------------------------------- river brush
  // The drawn direction is the direction of flow. Bends are measured along the line: the bank on the outside of a
  // bend is cut, sand collects on the inside, and both sit a little downstream of the apex.
  function channel(o) {
    const c = spline(o.points, 3), m = c.length;
    const turn = new Array(m).fill(0);
    for (let i = 1; i < m - 1; i++) {
      const a = Math.atan2(c[i][1] - c[i - 1][1], c[i][0] - c[i - 1][0]);
      const b = Math.atan2(c[i + 1][1] - c[i][1], c[i + 1][0] - c[i][0]);
      turn[i] = Math.atan2(Math.sin(b - a), Math.cos(b - a)); // > 0 turns right on screen: the left bank is outer
    }
    const w = o.size / 2;
    const span = Math.max(6, Math.round(w * .55));
    // 1 = a bend as tight as about three channel half-widths.
    const k = turn.map((_, i) => {
      let sum = 0;
      for (let j = i - span; j <= i + span; j++) sum += turn[j] || 0;
      return Math.max(-1, Math.min(1, sum / (2 * span + 1) * w * 1.15));
    });
    const wn = noise(o.seed, 55);
    // Narrow at the source, full width a short way down.
    const half = k.map((v, i) => w * (1 + .3 * Math.abs(v) + .13 * wn(i * 3)) * Math.min(1, .45 + i / (m * .45)));
    const lag = Math.round(w / 4);
    const late = k.map((_, i) => k[Math.max(0, i - lag)]);
    return { c, nrm: normals(c), k, half, late };
  }
  function runs(flags, least) {
    const out = [];
    let start = -1;
    for (let i = 0; i <= flags.length; i++) {
      if (flags[i] && start < 0) start = i;
      if (!flags[i] && start >= 0) {
        if (i - start >= least) out.push([start, i]);
        start = -1;
      }
    }
    return out;
  }
  // The bends that get a cut bank and a point bar. side: +1 when the left bank (looking downstream) is the outer one.
  function bends(o, ch = channel(o)) {
    const out = [];
    for (const side of [1, -1])
      for (const [a, b] of runs(ch.late.map(v => v * side > .17), Math.max(8, Math.round(o.size / 5))))
        out.push({ a, b, side });
    return out.sort((x, y) => x.a - y.a);
  }
  function riverLayers(o) {
    const ch = channel(o), { c, nrm, half, late } = ch;
    if (c.length < 2) return { under: '', rim: '', body: fill(circle(c[0][0], c[0][1], o.size / 2), PAINT.water.body), over: '' };
    const left = rough(off(c, nrm, half), o.seed + 11, 1.4, 14);
    const right = rough(off(c, nrm, half.map(h => -h)), o.seed + 23, 1.4, 14);
    const w = o.size / 2;
    let body = '';
    for (let i = 1; i < c.length; i++) body += path([left[i - 1], left[i], right[i], right[i - 1]], true);
    for (let i = 0; i < c.length; i += 3) body += circle(c[i][0], c[i][1], half[i] * .93);
    body += circle(c.at(-1)[0], c.at(-1)[1], half.at(-1) * .93);
    let under = '', over = '';
    over += line(path(rough(c, o.seed + 91, 5, 40)), '#7fb2cc', w * .75, .4);
    [-.45, .1, .5].forEach((d, i) => {
      const flow = off(c, nrm, j => half[j] * d);
      for (let j = 12 + i * 9; j + 12 < c.length; j += 34) over += pen(flow.slice(j, j + 11), 1.5, o.seed + i * 50 + j, '#f4fbfd', 4, .9);
    });
    for (const { a, b, side } of bends(o, ch)) {
      const inner = side > 0 ? right : left, outer = side > 0 ? left : right;
      const ramp = [];
      for (let i = a; i < b; i++) ramp.push(Math.sin(Math.PI * (i - a) / (b - a)) ** .7 * Math.min(1, Math.abs(late[i]) * 1.6));
      const at = c.slice(a, b), n = nrm.slice(a, b), h = half.slice(a, b);
      // Old positions of the inner bank, left behind on the land as the bend moved out.
      for (let s = 1; s <= 3; s++) {
        const old = off(at, n, i => -side * (h[i] + s * w * .45 * ramp[i]));
        const trim = Math.floor((b - a) / 7) + s * 3;
        if (b - a > 2 * trim + 6) under += pen(rough(old.slice(trim, -trim), o.seed + 40 + a + s, 2, 20), 2.2, o.seed + s, '#b49a55', 14, .9);
      }
      const bank = outer.slice(a, b), crest = off(at, n, i => side * (h[i] + w * .55 * ramp[i]));
      under += fill(path(bank.concat(crest.reverse()), true), '#a9764c', .85);
      under += pen(bank, 3.6 + w * .03, o.seed + 140 + a, '#5b3820', 8);
      const bar = inner.slice(a, b).concat(rough(off(at, n, i => -side * h[i] * (1 - 1.3 * ramp[i])), o.seed + a, 2.2, 16).reverse());
      const xs = bar.map(p => p[0]), ys = bar.map(p => p[1]), rnd = random(o.seed + a + 5);
      let dots = '';
      for (let tries = 0, got = 0; got < (b - a) * 2 && tries < (b - a) * 60; tries++) {
        const x = rnd(Math.min(...xs), Math.max(...xs)), y = rnd(Math.min(...ys), Math.max(...ys));
        if (inside(x, y, bar)) { dots += `M${f(x)} ${f(y)}h.1`; got++; }
      }
      over += fill(path(bar, true), '#e8cf8c') + fill(path(rough(bar, o.seed + 30 + a, 1.5, 22), true), '#dcbb6a', .35)
        + line(dots, '#8a6a2c', 1.5, .75);
    }
    if (o.thalweg) {
      const deep = off(c, nrm, i => late[i] * half[i] * .62);
      over += line(path(deep), '#17557c', 2.3, 1, ' stroke-dasharray="9 7"');
    }
    // Which way it flows: one small arrowhead part of the way along.
    const j = Math.floor(c.length * .6);
    if (c.length > 30) {
      const p = off(c, nrm, i => late[i] * half[i] * .62);
      const ang = Math.atan2(p[j + 2][1] - p[j - 2][1], p[j + 2][0] - p[j - 2][0]);
      const tip = p[j + 2];
      for (const turn of [2.6, -2.6])
        over += pen(spline([[tip[0] + 11 * Math.cos(ang + turn), tip[1] + 11 * Math.sin(ang + turn)], tip], 2), 2.6, o.seed + j, '#17557c', 3);
    }
    const edges = line(path(left) + path(right), PAINT.water.rim, 2.8, .95);
    return { under, rim: edges, body: fill(body, PAINT.water.body), over };
  }

  // ---------------------------------------------------------------- everything
  const cache = new WeakMap(); // drawn things are replaced when changed, never edited in place
  function layers(o) {
    let got = cache.get(o);
    if (!got) cache.set(o, got = o.type === 'river' ? riverLayers(o) : paintLayers(o));
    return got;
  }
  const groupOf = o => o.type === 'river' ? 'water' : o.type === 'paint' ? o.material : null;
  const tag = (o, html) => html ? `<g data-id="${o.id}">${html}</g>` : '';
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
    const area = `fill="${o.fill ? TINTS[o.fill] : 'none'}" ${stroke}`;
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
    + `height="${f(o.h)}" href="${esc(o.src)}" preserveAspectRatio="none"${o.trace ? ' opacity="0.4" pointer-events="none"' : ''}/>`;
  function mark(o, exporting) {
    if (o.type === 'pen') return pen(spline(o.points, 2.5), o.size, o.seed, o.colour, 8, 1, true);
    if (o.type === 'arrow') return arrow(o);
    if (o.type === 'shape') return shape(o);
    if (o.type === 'label') return label(o);
    if (o.type === 'map') return globalThis.TGeoMarks.map(o); // draw-maps.js
    if (o.type !== 'image') return globalThis.TGeoMarks.geo(o); // draw-geo.js
    return picture(o, exporting);
  }
  // Bottom to top: paint, rivers and kept pictures in the order they were made; then any picture being traced, which
  // lies faintly over the paint so the reader can follow it; then everything written.
  const rank = o => groupOf(o) || (o.type === 'image' && !o.trace) ? 0 : o.type === 'image' ? 1 : 2;
  const plain = (objects, exporting) => objects.map(o => tag(o, mark(o, exporting))).join('');
  // Neighbouring strokes of one material flow together: every rim is laid first and the paint covers the inner
  // parts, so a tributary joins its river and two dabs of sea become one sea.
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
  // -> [painted, traced, written, maps]. Maps lie under everything, so paint and rivers can go on them.
  const split = objects => [...[0, 1, 2].map(r => objects.filter(o => o.type !== 'map' && rank(o) === r)), objects.filter(o => o.type === 'map')];
  function render(objects, exporting) {
    const [painted, traced, written, maps] = split(objects);
    return plain(maps) + paint(painted) + plain(traced, exporting) + plain(written, exporting);
  }
  function toSVG(doc, title = 'Drawing') {
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${doc.width} ${doc.height}" width="${doc.width}" height="${doc.height}" role="img" aria-label="${esc(title)}">`
      + `<title>${esc(title)}</title><rect width="${doc.width}" height="${doc.height}" rx="18" fill="${PAPER}"/>${render(doc.objects, true)}</svg>`;
  }

  globalThis.TGeoMarks = { INK, PAPER, PAINT, TINTS, recognise, trace, render, paint, plain, split, groupOf, toSVG, controls, spline, resample, channel, bends, closed, dist, inside, pen, path };
})();
