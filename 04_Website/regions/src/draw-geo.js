// Geography pieces for the drawing tool: flow arrows whose width says how much, map symbols with their key, and a
// climate graph and population pyramid drawn from typed numbers. Nothing here makes up data: every value is the
// reader's.
(() => {
  'use strict';
  const M = globalThis.TGeoMarks;
  const INK = '#2f2a24';
  const f = n => Math.round(n * 10) / 10;
  const esc = t => String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const FONT = '-apple-system,BlinkMacSystemFont,&quot;Segoe UI&quot;,&quot;Noto Sans Thai&quot;,Arial,sans-serif';
  const text = (x, y, size, words, anchor = 'middle', colour = INK) =>
    `<text x="${f(x)}" y="${f(y)}" font-family="${FONT}" font-size="${size}" text-anchor="${anchor}" fill="${colour}">${esc(words)}</text>`;
  const rect = (x, y, w, h, colour, extra = '') => `<rect x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}" fill="${colour}" ${extra}/>`;
  const rule = (x1, y1, x2, y2, colour = INK, w = 1.2) => `<path d="M${f(x1)} ${f(y1)}L${f(x2)} ${f(y2)}" stroke="${colour}" stroke-width="${w}" fill="none"/>`;

  // ---------------------------------------------------------------- flow arrows
  function flow(o) {
    const pts = M.spline(o.points, 4);
    if (pts.length < 2) return '';
    const head = Math.max(12, o.size * 1.5), tip = pts.at(-1);
    let i = pts.length - 1;
    while (i > 1 && M.dist(pts[i], tip) < head) i--;
    const shaft = [...pts.slice(0, i), pts[i]];
    const side = (p, a, b, d) => { const n = M.dist(a, b) || 1; return [p[0] + (b[1] - a[1]) / n * d, p[1] - (b[0] - a[0]) / n * d]; };
    const edge = d => shaft.map((p, j) => side(p, shaft[Math.max(0, j - 1)], shaft[Math.min(shaft.length - 1, j + 1)], d));
    const base = pts[i];
    const wing = d => side(base, base, tip, d);
    const outline = [...edge(o.size / 2), wing(o.size), tip, wing(-o.size), ...edge(-o.size / 2).reverse()];
    return `<path d="${M.path(outline, true)}" fill="${o.colour}" fill-opacity=".82" stroke="${o.colour}" stroke-width="1" stroke-linejoin="round"/>`;
  }

  // ---------------------------------------------------------------- map symbols, drawn in a 24 by 24 square
  const SYMBOLS = {
    mountain: { name: 'Mountain', d: '<path d="M2 20L9 7l4 7 3-4 6 10z" fill="#c4ab88"/>' },
    volcano: { name: 'Volcano', d: '<path d="M3 21l6-11h6l6 11z" fill="#c4ab88"/><path d="M12 8V3M9 8L6 4M15 8l3-4" stroke="#b23a2c"/>' },
    city: { name: 'City', d: '<circle cx="12" cy="12" r="6" fill="#fffdf6"/><circle cx="12" cy="12" r="2" fill="#2f2a24"/>' },
    capital: { name: 'Capital city', d: '<path d="M12 3l2.6 5.800 6.400.6-4.800 4.300 1.400 6.300-5.600-3.300-5.600 3.300 1.400-6.300L3 9.400l6.400-.6z" fill="#efb465"/>' },
    port: { name: 'Port', d: '<circle cx="12" cy="5" r="2" fill="none"/><path d="M12 7v13M8 10h8M4 13c0 4 4 7 8 7s8-3 8-7" fill="none"/>' },
    factory: { name: 'Industry', d: '<path d="M3 20V10l6 4v-4l6 4V5h4v15z" fill="#b9b4aa"/>' },
    farm: { name: 'Farming', d: '<path d="M12 22V6M12 10L8 7M12 10l4-3M12 15l-4-3M12 15l4-3M12 6V3" fill="none" stroke="#7a6320"/>' },
    mine: { name: 'Mining', d: '<path d="M5 19L17 7M19 19L7 7M4 10c1-4 5-7 9-6M20 10c-1-4-5-7-9-6" fill="none"/>' },
    dam: { name: 'Dam', d: '<path d="M3 5c3 3 6-3 9 0s6-3 9 0" fill="none" stroke="#17557c"/><path d="M5 10h14l-2 10H7z" fill="#b9b4aa"/>' },
    north: { name: 'North arrow', d: '<path d="M12 8l5 14-5-4-5 4z" fill="#2f2a24"/><path d="M9.500 6V1l5 5V1" fill="none"/>' },
  };
  const glyph = (kind, x, y, size) => `<g transform="translate(${f(x - size / 2)} ${f(y - size / 2)}) scale(${Math.round(size / 24 * 1000) / 1000})" `
    + `stroke="${INK}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round">${SYMBOLS[kind].d}</g>`;

  // ---------------------------------------------------------------- the key to the symbols
  const keyNames = o => o.kinds.map(k => o.names[k] || SYMBOLS[k].name);
  function keyBounds(o) {
    const [x, y] = o.points[0], widest = Math.max(6, ...keyNames(o).map(n => n.length));
    return [x, y, 54 + widest * 8.4, 14 + Math.max(1, o.kinds.length) * 28];
  }
  function key(o) {
    const [x, y, w, h] = keyBounds(o);
    let out = rect(x, y, w, h, '#fffdf6', 'stroke="#8a8068" stroke-width="1" rx="10"');
    if (!o.kinds.length) return out + text(x + 12, y + 26, 14, 'Key', 'start');
    keyNames(o).forEach((name, i) => { out += glyph(o.kinds[i], x + 22, y + 21 + i * 28, 22) + text(x + 42, y + 26 + i * 28, 15, name, 'start'); });
    return out;
  }

  // ---------------------------------------------------------------- charts
  // A round step that gives about `parts` of them over `span`.
  function step(span, parts) {
    const raw = span / parts || 1, unit = 10 ** Math.floor(Math.log10(raw));
    return [1, 2, 2.5, 5, 10].map(k => k * unit).find(s => s >= raw * .999);
  }
  const nice = n => String(Math.round(n * 100) / 100);
  const MONTHS = 'JFMAMJJASOND';
  function climate(o) {
    const [x, y] = o.points[0], { w, h } = o;
    const left = x + 46, right = x + w - 46, top = y + 48, bottom = y + h - 30;
    const rainStep = step(Math.max(...o.rain, 10), 5), steps = Math.ceil(Math.max(...o.rain, 10) / rainStep);
    // Temperature shares the rain's grid lines; its step is widened until every month fits on them.
    const lo = Math.min(0, ...o.temp), hi = Math.max(0, ...o.temp);
    let tStep = step(hi - lo || 10, steps), tLo = Math.floor(lo / tStep) * tStep;
    while (tLo + tStep * steps < hi) { tStep = step(tStep * steps * 1.2, steps); tLo = Math.floor(lo / tStep) * tStep; }
    const ty = v => bottom - (v - tLo) / (tStep * steps) * (bottom - top);
    const col = (right - left) / 12;
    let out = rect(x, y, w, h, '#fffdf6', 'stroke="#8a8068" stroke-width="1" rx="12"') + text(x + w / 2, y + 22, 17, o.title || 'Climate graph');
    for (let i = 0; i <= steps; i++) {
      const at = bottom - (bottom - top) * i / steps;
      out += rule(left, at, right, at, '#ddd6c4', 1) + text(left - 6, at + 4, 12, nice(tLo + i * tStep), 'end', '#b23a2c')
        + text(right + 6, at + 4, 12, nice(i * rainStep), 'start', '#17557c');
    }
    o.rain.forEach((v, i) => {
      const tall = v / (rainStep * steps) * (bottom - top);
      out += rect(left + col * i + col * .16, bottom - tall, col * .68, tall, '#86b9d6') + text(left + col * (i + .5), bottom + 17, 12, MONTHS[i]);
    });
    out += `<path d="${M.path(o.temp.map((v, i) => [left + col * (i + .5), ty(v)]))}" fill="none" stroke="#b23a2c" stroke-width="2.6" stroke-linejoin="round"/>`;
    o.temp.forEach((v, i) => { out += `<circle cx="${f(left + col * (i + .5))}" cy="${f(ty(v))}" r="3" fill="#b23a2c"/>`; });
    return out + rule(left, top, left, bottom) + rule(right, top, right, bottom) + rule(left, bottom, right, bottom)
      + text(left - 6, top - 10, 12, '°C', 'end', '#b23a2c') + text(right + 6, top - 10, 12, 'mm', 'start', '#17557c');
  }
  function pyramid(o) {
    const [x, y] = o.points[0], { w, h } = o;
    const n = o.male.length, mid = x + w / 2, top = y + 52, bottom = y + h - 42, gap = 27, half = w / 2 - gap - 14;
    const most = Math.max(...o.male, ...o.female, 1e-9), s = step(most, 4), max = Math.ceil(most / s) * s;
    const row = (bottom - top) / n;
    let out = rect(x, y, w, h, '#fffdf6', 'stroke="#8a8068" stroke-width="1" rx="12"') + text(mid, y + 22, 17, o.title || 'Population pyramid')
      + text(mid - gap - half / 2, y + 43, 13, 'Male', 'middle', '#17557c') + text(mid + gap + half / 2, y + 43, 13, 'Female', 'middle', '#b23a2c');
    for (let v = 0; v <= max + s / 2; v += s) for (const dir of [-1, 1]) {
      const at = mid + dir * (gap + half * v / max);
      out += rule(at, top, at, bottom, '#ddd6c4', 1) + text(at, bottom + 15, 11, nice(v));
    }
    for (let i = 0; i < n; i++) {
      const at = bottom - row * (i + 1), tall = row * .86;
      const men = half * o.male[i] / max, women = half * o.female[i] / max;
      out += rect(mid - gap - men, at + row * .07, men, tall, '#86b9d6') + rect(mid + gap, at + row * .07, women, tall, '#e08a76')
        + text(mid, at + row / 2 + 4, Math.min(12, row * .8), i === n - 1 ? `${i * o.band}+` : `${i * o.band}–${(i + 1) * o.band - 1}`);
    }
    return out + text(mid, y + h - 9, 12, o.unit || '');
  }

  // ---------------------------------------------------------------- typed numbers
  // "12, 14.5 16" -> [12, 14.5, 16], or null if anything is not a number.
  function numbers(words) {
    const parts = String(words).trim().replace(/−/g, '-').split(/[\s,;]+/).filter(Boolean);
    const out = parts.map(Number);
    return out.length && out.every(Number.isFinite) ? out : null;
  }

  Object.assign(M, {
    geo: o => o.type === 'flow' ? flow(o) : o.type === 'symbol' ? glyph(o.kind, ...o.points[0], o.size) : o.type === 'key' ? key(o)
      : o.type === 'climate' ? climate(o) : o.type === 'pyramid' ? pyramid(o) : '',
    symbols: SYMBOLS, keyBounds, numbers,
  });
})();
