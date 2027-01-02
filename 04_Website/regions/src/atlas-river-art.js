// Small soft-paint drawings for the river pilot's landmarks (the style of 08_Tools/diagrams/handdrawn.py).
// Plan views are seen from above; the others are cut through. Shapes are deterministic.
// Each drawing is cut to a natural outline made by the map's own territory builder, not to a frame.
// On a bend the dark cut bank is on the outer side and the sand point bar on the inner side; both are computed
// from the channel's curvature.
const RIVER_ART = (() => {
  const seeded = s => () => (s = (s * 48271) % 2147483647) / 2147483647;
  const noise = (seed, scale) => {
    const r = seeded(seed * 7919 + 13), v = Array.from({ length: 64 }, () => r() * 2 - 1);
    return x => { x /= scale; const i = Math.floor(x), f = x - i, t = f * f * (3 - 2 * f); return v[((i % 64) + 64) % 64] * (1 - t) + v[(((i + 1) % 64) + 64) % 64] * t; };
  };
  // Catmull-Rom through the points, resampled evenly.
  function spline(pts, step = 2) {
    const p = [pts[0], ...pts, pts[pts.length - 1]], out = [pts[0]]; let left = step, last = pts[0];
    for (let s = 0; s + 3 < p.length; s++) for (let i = 1; i <= 24; i++) {
      const t = i / 24, [a, b, c, d] = p.slice(s, s + 4);
      const q = [0, 1].map(k => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3));
      let seg = Math.hypot(q[0] - last[0], q[1] - last[1]), from = last;
      while (seg >= left) { const f = left / seg; from = [from[0] + (q[0] - from[0]) * f, from[1] + (q[1] - from[1]) * f]; out.push(from); seg -= left; left = step; }
      left -= seg; last = q;
    }
    out.push(pts[pts.length - 1]); return out;
  }
  const normals = p => p.map((_, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], n = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[1] - a[1]) / n, -(b[0] - a[0]) / n]; });
  const off = (p, nrm, d) => p.map((q, i) => { const k = typeof d === 'function' ? d(i) : d; return [q[0] + nrm[i][0] * k, q[1] + nrm[i][1] * k]; });
  const rough = (p, seed, amp = .6, scale = 7) => { const f = noise(seed, scale); return off(p, normals(p), i => amp * f(i * 2)); };
  const P = (p, close) => 'M' + p.map(q => q[0].toFixed(1) + ' ' + q[1].toFixed(1)).join('L') + (close ? 'Z' : '');
  const fill = (p, c, op = 1) => `<path d="${P(p, true)}" fill="${c}"${op < 1 ? ` fill-opacity="${op}"` : ''}/>`;
  const line = (p, c, w = .8, op = 1, extra = '') => `<path d="${P(p)}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"${op < 1 ? ` stroke-opacity="${op}"` : ''}${extra}/>`;
  // A pen stroke: the width swells and thins and tapers at both ends.
  function pen(p, c, w = 1.4, seed = 1) {
    if (p.length < 2) return '';
    const f = noise(seed, 16), nrm = normals(p), m = p.length - 1, half = i => w / 2 * (1 + .45 * f(i * 2)) * Math.min(1, .3 + i / 5, .3 + (m - i) / 5);
    return fill(off(p, nrm, half).concat(off(p, nrm, i => -half(i)).reverse()), c);
  }
  // Watercolour: two uneven layers and a darker dried rim.
  function wash(pts, c, seed, op = .6, bleed = 1.4, edge = true) {
    const loop = spline(pts.concat([pts[0]]), 3), a = rough(loop, seed, bleed, 9), b = rough(loop, seed + 7, bleed * 1.6, 15);
    return fill(a, c, op) + fill(b, c, op * .55) + (edge ? line(a, c, .9, .55) : '');
  }
  function stipple(box, n, seed, c = '#8a6a2c', r = 1.3) {
    const q = seeded(seed + 3); let d = '';
    for (let i = 0; i < n; i++) d += `M${(box[0] + q() * box[2]).toFixed(1)} ${(box[1] + q() * box[3]).toFixed(1)}h.1`;
    return `<path d="${d}" stroke="${c}" stroke-width="${r}" stroke-linecap="round" stroke-opacity=".7" fill="none"/>`;
  }
  const oval = (x, y, rx, ry, seed, n = 10) => { const q = seeded(seed + 5); return Array.from({ length: n }, (_, i) => { const a = i / n * 6.283, k = .85 + .3 * q(); return [x + rx * k * Math.cos(a), y + ry * k * Math.sin(a)]; }); };
  const rect = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];

  const SAND = '#e8cf8c', WATER = '#a7cfdf', BANK = '#55808f', BROWN = '#5b3820', ROCK = '#c9ae84', INK = '#2f4a55';
  const land = seed => fill(rect(-20, -20, 140, 104), '#e4e6c4') + [[14, 16], [104, 66], [96, 8], [18, 74], [62, 78]].map(([x, y], i) => wash(oval(x, y, 24, 13, seed + i), '#c3cf94', seed + i, .35, 3, false)).join('') +
    [[10, 22], [108, 20], [16, 66], [106, 76], [62, 6], [60, 80]].map(([x, y]) => `<path d="M${x - 3} ${y - 2}l2 4M${x} ${y - 4}v6M${x + 3} ${y - 2}l-2 4" stroke="#77864f" stroke-width=".9" fill="none" stroke-linecap="round"/>`).join('');
  const sky = () => fill(rect(-20, -20, 140, 104), '#e9eff0') + wash(oval(66, 8, 66, 22, 9), '#cfe0e8', 9, .6, 4, false);
  // Rock or sediment below a surface line, with bedding lines and grain.
  function ground(surface, seed, colour = ROCK, beds = [66, 78]) {
    const top = spline(surface, 2.5);
    return fill(rough(top, seed, .5).concat([[140, 104], [-20, 104]]), colour) + beds.map((y, i) => pen(spline([[-12, y + 2], [30, y - 2], [66, y + 3], [96, y - 1], [134, y + 1]], 3), '#7a5d3c', .7, seed + i)).join('') +
      stipple([-6, Math.max(...surface.map(p => p[1])) + 4, 132, 16], 40, seed, '#6e5132', 1) + pen(rough(top, seed, .5), '#6b5438', 1.2, seed + 4);
  }
  // Water between two banks, with a paler middle and a few flow strokes.
  function channel(c, half, seed, strokes = true) {
    const nrm = normals(c), f = noise(seed, 20), w = i => half * (1 + .18 * f(i * 2));
    const l = rough(off(c, nrm, w), seed + 1), r = rough(off(c, nrm, i => -w(i)), seed + 2);
    let s = fill(l.concat([...r].reverse()), WATER) + line(c, '#7fb2cc', half * .8, .4) + pen(l, BANK, 1, seed + 3) + pen(r, BANK, 1, seed + 4);
    if (strokes) for (let j = 8, k = 0; j < c.length - 8; j += 17, k++) s += pen(off(c.slice(j, j + 6), nrm.slice(j, j + 6), half * (k % 2 ? .3 : -.35)), '#f4fbfd', 1.1, j);
    return s;
  }
  // A winding channel: point bars on the inner side of each bend, cut banks on the outer side.
  function bends(pts, half, seed, { bars = true, cuts = true, cutWidth = 2.6, grain = true } = {}) {
    const c = spline(pts, 2), nrm = normals(c), turn = c.map((p, i) => {
      if (!i || i === c.length - 1) return 0;
      const a = Math.atan2(p[1] - c[i - 1][1], p[0] - c[i - 1][0]), b = Math.atan2(c[i + 1][1] - p[1], c[i + 1][0] - p[0]);
      return ((b - a + Math.PI * 3) % (Math.PI * 2)) - Math.PI; // above 0 turns right on screen, so the left bank is outer
    });
    const k = turn.map((_, i) => { const s = turn.slice(Math.max(0, i - 6), i + 7); return s.reduce((a, b) => a + b, 0) / s.length; });
    const top = Math.max(...k.map(Math.abs)) || 1, runs = []; let start = -1;
    for (let i = 0; i <= c.length; i++) {
      const on = i < c.length && Math.abs(k[i] / top) > .4 && (start < 0 || Math.sign(k[i]) === Math.sign(k[start]));
      if (on && start < 0) start = i;
      if (!on && start >= 0) { if (i - start >= 7) runs.push([start, i]); start = -1; }
    }
    let under = '', over = channel(c, half, seed);
    for (const [a, b] of runs) {
      const outer = k.slice(a, b).reduce((s, v) => s + v, 0) > 0 ? 1 : -1, ramp = i => Math.max(0, Math.sin(Math.PI * i / (b - a - 1))) ** .7;
      const cc = c.slice(a, b), n = nrm.slice(a, b);
      if (bars) {
        const inner = off(cc, n, i => -outer * (half + 1.6 * ramp(i))), tip = off(cc, n, i => -outer * (half - half * .9 * ramp(i)));
        const bar = inner.concat(rough(tip, a, .8, 6).reverse()), m = off(cc, n, -outer * half * .55)[(b - a) >> 1];
        over += fill(bar, SAND) + line(rough(tip, a, .8, 6), '#b4954f', .7, .8) + (grain ? stipple([m[0] - 7, m[1] - 3, 14, 6], 12, a) : '');
      }
      if (cuts) {
        const bank = off(cc, n, outer * half), crest = off(cc, n, i => outer * (half + cutWidth * 1.7 * ramp(i)));
        over += fill(bank.concat([...crest].reverse()), '#a9764c', .85) + pen(bank, BROWN, cutWidth, a + 5);
      }
    }
    return under + over;
  }
  const arrow = (pts, c = INK, w = 2) => {
    const p = spline(pts, 2), [x1, y1] = p[p.length - 1], [x0, y0] = p[p.length - 3], a = Math.atan2(y1 - y0, x1 - x0);
    return pen(p, c, w, 31) + fill([[x1 + 4 * Math.cos(a), y1 + 4 * Math.sin(a)], [x1 + 5 * Math.cos(a + 2.4), y1 + 5 * Math.sin(a + 2.4)], [x1 + 5 * Math.cos(a - 2.4), y1 + 5 * Math.sin(a - 2.4)]], c);
  };
  const tree = (x, y, r, seed) => fill(oval(x + 1.5, y + 2, r, r * .85, seed), '#6f7f52', .25) + wash(oval(x, y, r, r * .85, seed), '#8aa35c', seed, .75, .6, false);
  const pebbles = (list, r, seed) => list.map(([x, y], i) => { const s = spline(oval(x, y, r * 1.2, r * .85, seed + i, 7).concat([oval(x, y, r * 1.2, r * .85, seed + i, 7)[0]]), 2); return fill(s, '#c2a86c') + line(s, '#6a5230', .6, .9); }).join('');

  const oneBend = [[-16, 72], [10, 68], [26, 50], [40, 33], [60, 27], [80, 33], [94, 50], [110, 68], [136, 72]];
  const sediments = (x0, y0, x1, y1) => fill(rough(spline([[x0, y0], [x1, y0]], 4), 3, 1).concat([[x1, y1], [x0, y1]]), '#d8c58f');
  const art = {
    meander: () => land(11) + bends([[-16, 54], [6, 53], [20, 30], [36, 23], [50, 33], [60, 48], [72, 61], [88, 60], [100, 44], [114, 30], [136, 29]], 7.5, 12),
    cutbank: () => land(21) + bends(oneBend, 9.5, 22, { bars: false, cutWidth: 4.2 }) + arrow([[46, 32], [60, 26], [73, 31]], '#f4fbfd', 2.4),
    pointbar: () => land(31) + bends(oneBend, 10.5, 32, { cutWidth: 1.8 }) + stipple([50, 38, 20, 8], 22, 33),
    cutoff: () => land(41) + channel(spline([[-16, 76], [20, 73], [40, 66], [49, 55], [40, 44], [30, 30], [40, 14], [60, 10], [80, 14], [90, 30], [80, 44], [71, 55], [80, 66], [100, 73], [136, 75]], 2), 6, 42) +
      channel(spline([[39, 68], [60, 70], [81, 68]], 2), 4, 43, false) + arrow([[50, 69], [70, 69]], '#f4fbfd', 2),
    oxbow: () => land(51) + channel(spline([[-16, 70], [24, 66], [62, 72], [98, 70], [136, 66]], 2), 7.5, 52) +
      channel(spline([[45, 48], [32, 38], [34, 21], [48, 13], [64, 11], [82, 17], [90, 31], [84, 43], [76, 48]], 2), 5.5, 53, false) +
      [[45, 51], [50, 55], [76, 51], [71, 55]].map(([x, y], i) => tree(x, y, 2.4, 54 + i)).join(''),
    floodplain: () => sky() + ground([[-20, 14], [2, 28], [22, 55], [36, 56], [50, 58], [55, 70], [62, 72], [69, 68], [73, 58], [90, 56], [100, 55], [118, 28], [140, 14]], 61) +
      wash([[18, 56], [49, 58], [53, 68], [61, 72], [69, 68], [73, 58], [103, 56], [96, 72], [62, 78], [26, 72]], '#d8c58f', 62, .9, .6, false) +
      fill(spline([[50, 59], [55, 69], [61, 71], [68, 68], [73, 59], [62, 58], [50, 59]], 2), WATER) + pen(spline([[49, 58.5], [62, 58], [74, 58.5]], 2), '#2b6d93', 1, 63) +
      pen(spline([[21, 54.5], [36, 55.5], [49, 57.5]], 2), '#7f9a52', 2.4, 64) + pen(spline([[73, 57.5], [90, 55], [101, 54]], 2), '#7f9a52', 2.4, 65) + tree(30, 49, 4, 66) + tree(93, 48, 3.5, 67),
    flood: () => sky() + ground([[-20, 16], [4, 32], [22, 56], [50, 59], [55, 70], [62, 72], [69, 68], [73, 59], [98, 56], [116, 32], [140, 16]], 71) +
      fill(spline([[15, 47], [60, 48], [106, 47], [98, 56], [73, 59], [69, 68], [62, 72], [55, 70], [50, 59], [22, 56], [15, 47]], 2), WATER) + pen(spline([[15, 47], [40, 46], [60, 48], [82, 46], [106, 47]], 2), '#2b6d93', 1.4, 72) +
      line(spline([[28, 52], [40, 51], [52, 52]], 2), '#f4fbfd', 1) + line(spline([[68, 53], [80, 52], [90, 53]], 2), '#f4fbfd', 1) +
      fill([[27, 47], [27, 38], [35, 31], [43, 38], [43, 47]], '#a4574a') + line([[27, 38], [35, 31], [43, 38]], BROWN, 1.4) + line([[84, 47], [84, 36]], BROWN, 1.6) + tree(84, 32, 8, 73),
    levee: () => sky() + ground([[-20, 68], [12, 66], [30, 63], [41, 49], [48, 50], [52, 63], [60, 72], [70, 63], [74, 50], [81, 49], [92, 63], [110, 66], [140, 68]], 81, '#d8c58f', [76]) +
      fill(spline([[48.5, 53], [52, 63], [60, 72], [70, 63], [73.5, 53], [61, 52], [48.5, 53]], 2), WATER) + pen(spline([[48.5, 53], [61, 52], [73.5, 53]], 2), '#2b6d93', 1.2, 82) +
      pebbles([[37, 57], [42, 52], [80, 52], [85, 57]], 1.7, 83) + tree(16, 58, 5, 84),
    delta: () => fill(rect(-20, -20, 140, 104), WATER) + [[14, 58], [108, 60], [60, 86]].map(([x, y], i) => wash(oval(x, y, 24, 12, 91 + i), '#7fb2cc', 91 + i, .4, 3, false)).join('') +
      fill(spline([[-20, -20], [140, -20], [136, 30], [96, 34], [72, 33], [50, 32], [26, 34], [-14, 30], [-20, -20]], 3), '#e4e6c4') +
      wash([[60, 30], [78, 40], [96, 56], [108, 66], [86, 74], [60, 77], [36, 74], [12, 66], [26, 54], [44, 40]], SAND, 92, .95, 1.2) + stipple([36, 46, 50, 24], 40, 93) +
      channel(spline([[64, -18], [58, 4], [62, 18], [60, 31]], 2), 4.5, 94, false) + channel(spline([[60, 30], [50, 45], [35, 54], [22, 70]], 2), 2, 95, false) +
      channel(spline([[60, 30], [62, 46], [56, 61], [61, 80]], 2), 2, 96, false) + channel(spline([[60, 30], [70, 45], [86, 53], [100, 70]], 2), 2, 97, false) + tree(26, 20, 5, 98) + tree(98, 18, 6, 99),
    fan: () => fill(rect(-20, -20, 140, 104), '#e9ddba') + wash([[-20, -20], [50, -20], [56, 25], [36, 40], [8, 32], [-20, 36]], ROCK, 101, 1, 2) + wash([[140, -20], [70, -20], [64, 25], [84, 40], [112, 32], [140, 36]], ROCK, 102, 1, 2) +
      pen(spline([[8, 6], [28, 16], [44, 14], [54, 26]], 2), '#7a5d3c', 1.2, 103) + pen(spline([[112, 4], [92, 16], [78, 13], [66, 26]], 2), '#7a5d3c', 1.2, 104) +
      wash([[60, 23], [76, 38], [92, 56], [104, 72], [82, 82], [60, 81], [38, 82], [16, 72], [28, 56], [44, 38]], SAND, 105, .95, 1.4) + stipple([36, 40, 48, 36], 55, 106) +
      channel(spline([[62, -16], [58, 4], [62, 14], [60, 26]], 2), 3.5, 107, false) + pen(spline([[60, 25], [52, 40], [44, 52], [34, 68]], 2), '#5f9fc0', 2.2, 108) + pen(spline([[60, 25], [63, 44], [59, 58], [63, 74]], 2), '#5f9fc0', 2.2, 109) + pen(spline([[60, 25], [70, 40], [76, 52], [90, 66]], 2), '#5f9fc0', 2.2, 110),
    braided: () => land(111) + wash([[-20, 22], [30, 18], [70, 24], [140, 19], [140, 66], [84, 70], [40, 64], [-20, 68]], SAND, 112, .95, 1.5) + stipple([0, 24, 120, 38], 70, 113) +
      channel(spline([[-16, 40], [14, 28], [36, 30], [54, 43], [74, 56], [98, 56], [136, 42]], 2), 3.6, 114) + channel(spline([[-16, 40], [12, 54], [36, 56], [54, 43], [72, 27], [96, 27], [136, 44]], 2), 3.6, 115) +
      channel(spline([[14, 52], [40, 45], [62, 34], [80, 38], [104, 35]], 2), 1.8, 116, false),
    island: () => land(121) + channel(spline([[-16, 42], [10, 43], [30, 42]], 2), 6, 122) + channel(spline([[30, 42], [42, 22], [60, 17], [78, 22], [90, 42]], 2), 5.5, 123) +
      channel(spline([[30, 42], [42, 62], [60, 68], [78, 62], [90, 42]], 2), 5.5, 124) + channel(spline([[90, 42], [110, 41], [136, 43]], 2), 6, 125) + [[51, 41], [62, 35], [69, 45], [57, 49]].map(([x, y], i) => tree(x, y, 6, 126 + i)).join(''),
    river: () => land(131) + wash([[-20, -20], [46, -20], [28, 20], [18, 12], [-2, 34], [-20, 34]], ROCK, 132, 1, 2) + wash([[140, 34], [112, 46], [96, 64], [82, 104], [140, 104]], WATER, 133, 1, 1.5) +
      channel(spline([[20, 10], [28, 27], [46, 25], [51, 38], [56, 51], [73, 45], [76, 58], [80, 69], [92, 64], [106, 69]], 2), 3, 134) + channel(spline([[64, 3], [60, 19], [49, 25], [51, 38]], 2), 1.5, 135, false) + tree(30, 58, 6, 136) + tree(42, 66, 5, 137) + tree(94, 24, 6, 138),
    waterfall: () => sky() + ground([[-20, 24], [20, 25], [56, 24], [57, 44], [55, 64], [64, 76], [76, 76], [88, 66], [110, 66], [140, 66]], 141, ROCK, [46, 80]) +
      pen(spline([[-12, 28], [20, 30], [55, 29]], 2), '#8a6e54', 5, 142) + fill(spline([[56, 63], [90, 63], [140, 63], [140, 67], [88, 68], [76, 77], [64, 77], [56, 66], [56, 63]], 2), WATER) +
      channel(spline([[-16, 21], [20, 22], [50, 21], [61, 26], [64, 40], [66, 64]], 2), 3.4, 143, false) + line(spline([[58, 24], [62, 40], [64, 60]], 2), '#f4fbfd', 1.2) + pebbles([[59, 63], [73, 62]], 2.2, 144) + stipple([56, 56, 22, 8], 20, 145, '#ffffff', 2.4),
    plungepool: () => sky() + ground([[-20, 15], [20, 14], [42, 14], [43, 46], [48, 70], [62, 79], [80, 74], [89, 60], [92, 52], [112, 51], [140, 50]], 151, ROCK, [32, 66]) +
      fill(spline([[42, 48], [60, 47], [90, 50], [89, 60], [80, 74], [62, 79], [48, 70], [42, 48]], 2), '#5f97b4') + wash(oval(64, 63, 15, 9, 152), '#3f7fa6', 152, .6, 2, false) + pen(spline([[42, 48], [66, 47], [91, 50]], 2), '#2b6d93', 1.3, 153) +
      channel(spline([[-16, 11], [16, 11], [40, 11], [52, 16], [55, 30], [58, 50]], 2), 3.6, 154, false) + arrow([[62, 58], [70, 68], [58, 72], [50, 64]], '#f4fbfd', 2) + stipple([50, 46, 16, 6], 14, 155, '#ffffff', 2.2),
    erosion: () => sky() + ground([[-20, 30], [20, 31], [52, 30], [44, 41], [37, 52], [39, 63], [46, 70], [80, 71], [140, 72]], 161, ROCK, [50, 80]) +
      fill(spline([[42, 46], [90, 45], [140, 46], [140, 71], [80, 71], [46, 70], [39, 63], [37, 52], [42, 46]], 2), WATER, .96) + pen(spline([[41, 46], [80, 45], [134, 46]], 2), '#2b6d93', 1.2, 162) +
      pen(spline([[-14, 30], [20, 30], [52, 29]], 2), '#7f9a52', 4, 163) + tree(18, 20, 7, 164) + pebbles([[61, 58], [79, 65], [52, 65]], 3.6, 165) + arrow([[108, 55], [86, 52], [66, 55], [48, 57]], '#f4fbfd', 2.4) +
      pen(spline([[52, 30], [44, 41], [37, 52], [39, 63], [46, 70]], 2), BROWN, 2.6, 166),
    sediment: () => sky() + fill(spline([[-20, 22], [30, 20], [70, 24], [140, 21]], 3).concat([[140, 104], [-20, 104]]), WATER) + pen(spline([[-14, 22], [30, 20], [70, 24], [134, 21]], 2), '#2b6d93', 1.2, 171) +
      wash([[-20, 66], [36, 63], [82, 70], [140, 63], [140, 104], [-20, 104]], '#d2ae68', 172, 1, 1) + wash([[-20, 75], [44, 71], [86, 78], [140, 72], [140, 104], [-20, 104]], SAND, 173, 1, 1) +
      stipple([4, 76, 112, 10], 40, 174) + pebbles([[22, 32], [48, 28], [80, 36], [100, 30]], 1.2, 175) + pebbles([[34, 45], [66, 50], [92, 46]], 2.2, 176) + pebbles([[20, 60], [52, 60], [78, 61], [104, 58]], 3.2, 177) + arrow([[60, 30], [60, 43]], INK, 2),
    transport: () => sky() + fill(spline([[-20, 20], [36, 18], [80, 22], [140, 19]], 3).concat([[140, 104], [-20, 104]]), WATER) + pen(spline([[-14, 20], [36, 18], [80, 22], [134, 19]], 2), '#2b6d93', 1.2, 181) +
      ground([[-20, 69], [30, 67], [70, 70], [140, 68]], 182, ROCK, [80]) + arrow([[18, 30], [50, 30]], INK, 2) + stipple([66, 26, 44, 22], 14, 183, '#6e5132', 1.8) +
      line(spline([[12, 66], [18, 49], [24, 46], [30, 50], [36, 66], [41, 55], [46, 52], [51, 56], [56, 66]], 2), INK, .9, 1, ' stroke-dasharray="3 3"') + pebbles([[24, 47], [46, 53]], 2.2, 184) + pebbles([[72, 64], [90, 63], [106, 65]], 4, 185),
    discharge: () => sky() + ground([[-20, 34], [6, 35], [24, 34], [32, 62], [44, 76], [60, 79], [76, 76], [88, 62], [96, 34], [116, 35], [140, 34]], 191, ROCK, [54, 82]) +
      fill(spline([[27, 44], [60, 43], [93, 44], [88, 62], [76, 76], [60, 79], [44, 76], [32, 62], [27, 44]], 2), WATER) + pen(spline([[26, 44], [60, 43], [94, 44]], 2), '#2b6d93', 1.4, 192) +
      line(spline([[28, 46], [34, 62], [45, 74], [60, 77], [75, 74], [86, 62], [92, 46], [60, 45], [28, 46]], 2), '#f4fbfd', 1.2, 1, ' stroke-dasharray="4 3"') + arrow([[46, 58], [72, 58]], '#f4fbfd', 2.4),
  };
  // PLACEHOLDER pictures for the six main branches, here to judge the look of the overview. Not final art.
  Object.assign(art, {
    cat_physical: () => sky() + wash([[-20, 66], [10, 34], [24, 14], [38, 36], [50, 26], [68, 8], [86, 34], [100, 24], [140, 60], [140, 104], [-20, 104]], ROCK, 201, 1, 1) +
      fill(spline([[15, 27], [24, 14], [33, 28], [28, 25], [24, 30], [20, 25], [15, 27]], 2), '#f7fbfc') + fill(spline([[59, 20], [68, 8], [78, 23], [73, 21], [68, 27], [64, 20], [59, 20]], 2), '#f7fbfc') +
      pen(spline([[24, 15], [28, 36], [22, 50]], 2), '#8a6e54', 1, 202) + pen(spline([[68, 9], [64, 32], [72, 50]], 2), '#8a6e54', 1, 203) +
      wash([[-20, 56], [30, 50], [70, 55], [140, 48], [140, 104], [-20, 104]], '#c3cf94', 204, 1, 1.5) + channel(spline([[46, 49], [40, 58], [58, 65], [52, 74], [70, 82], [74, 98]], 2), 4.2, 205) +
      tree(18, 66, 6, 206) + tree(28, 72, 5, 207) + tree(94, 66, 6, 208) + tree(106, 60, 5, 209),
    cat_human: () => {
      const house = (x, y, w, h, roof) => fill(rect(x, y, x + w, y + h), '#f1e3c4') + fill([[x - 2, y], [x + w / 2, y - h * .75], [x + w + 2, y]], roof) + pen([[x - 2, y], [x + w / 2, y - h * .75], [x + w + 2, y]], BROWN, 1.1, x) + line([[x, y], [x, y + h], [x + w, y + h], [x + w, y]], BROWN, .8, .8) + fill(rect(x + w * .38, y + h * .45, x + w * .62, y + h), '#8a6e54');
      return land(211) + wash([[-20, 60], [28, 54], [40, 76], [20, 104], [-20, 104]], SAND, 212, .9, 1.2) + wash([[92, 50], [140, 44], [140, 82], [100, 78]], '#b9cc7e', 213, .95, 1.2) +
        [62, 68, 74, 80].map((y, i) => line(spline([[-14, y], [8, y - 4], [30, y - 2]], 2), '#a8863f', .8, .8, '')).join('') +
        fill(spline([[-20, 44], [30, 52], [66, 48], [140, 30], [140, 37], [68, 56], [30, 60], [-20, 52], [-20, 44]], 3), '#d9c7a0') + line(spline([[-14, 48], [30, 56], [66, 52], [134, 35]], 2), '#fbf6ea', 1, 1, ' stroke-dasharray="5 4"') +
        house(30, 30, 16, 13, '#b5604c') + house(50, 24, 14, 14, '#5f7f99') + house(70, 22, 18, 15, '#b5604c') + house(52, 66, 16, 12, '#a4574a') + house(74, 62, 13, 12, '#5f7f99') + tree(22, 26, 5, 214) + tree(96, 22, 6, 215) + tree(98, 68, 4, 216);
    },
    cat_integrated: () => sky() + ground([[-20, 30], [14, 32], [30, 44], [46, 44], [60, 56], [76, 56], [88, 68], [140, 70]], 221, '#d2b48a', [82]) +
      [[-18, 30, 14], [30, 44, 46], [60, 56, 76]].map(([x0, y, x1], i) => fill(rect(x0, y - 4, x1, y), '#a7c66c') + pen([[x0, y - 4], [x1, y - 4]], '#6f8a3c', 1.2, 222 + i)).join('') +
      fill(spline([[88, 62], [140, 62], [140, 70], [88, 68], [88, 62]], 2), WATER) + pen([[88, 62], [134, 62]], '#2b6d93', 1.2, 226) +
      tree(6, 20, 6, 227) + fill([[35, 40], [35, 33], [41, 28], [47, 33], [47, 40]], '#a4574a') + line([[35, 33], [41, 28], [47, 33]], BROWN, 1.3) + tree(70, 45, 5, 228) +
      arrow([[102, 52], [100, 34], [80, 24], [60, 26]], INK, 2) + wash(oval(106, 16, 16, 7, 229), '#f7fbfc', 229, .95, 1, false) + line([[100, 26], [98, 32]], '#5f9fc0', 1.2) + line([[108, 27], [106, 33]], '#5f9fc0', 1.2) + line([[116, 26], [114, 32]], '#5f9fc0', 1.2),
    cat_techniques: () => {
      const ring = (x, y, rx, ry, seed) => { const o = oval(x, y, rx, ry, seed, 11); return line(spline(o.concat([o[0]]), 2), '#9a7448', .8, .85); };
      return fill(rect(-20, -20, 140, 104), '#f0e8d2') + wash([[-20, 52], [20, 60], [34, 78], [30, 104], [-20, 104]], WATER, 231, .9, 1.4) +
        [[34, 20], [24, 14], [14, 8]].map(([rx, ry], i) => ring(46, 34, rx, ry, 232 + i)).join('') +
        [14, 44, 74, 104].map(x => line([[x, -14], [x, 98]], '#6d8794', .5, .5)).join('') + [14, 42, 70].map(y => line([[-16, y], [136, y]], '#6d8794', .5, .5)).join('') +
        line(spline([[20, 72], [42, 56], [66, 62], [94, 44], [124, 46]], 2), '#b5604c', 1.6, 1, ' stroke-dasharray="5 3"') +
        wash(oval(94, 62, 17, 17, 236), '#fbf6ea', 236, .95, .6) + fill([[94, 46], [98, 62], [90, 62]], '#b5604c') + fill([[94, 78], [98, 62], [90, 62]], INK) + pen([[77, 62], [84, 62]], INK, 1.1, 237) + pen([[104, 62], [111, 62]], INK, 1.1, 238) +
        fill([[42, 34], [36, 24], [36, 19], [40, 15], [46, 15], [50, 19], [50, 24]], '#b5604c') + fill(oval(43, 21, 2.4, 2.4, 239), '#fbf6ea');
    },
    cat_regional: () => fill(rect(-20, -20, 140, 104), '#cfe0e8') + [[10, 70], [112, 18], [100, 80]].map(([x, y], i) => wash(oval(x, y, 22, 10, 241 + i), WATER, 241 + i, .6, 3, false)).join('') +
      wash([[12, 20], [34, 8], [58, 14], [56, 36], [38, 44], [18, 38]], '#c3cf94', 244, 1, 2) + wash([[58, 14], [88, 10], [102, 26], [94, 42], [56, 36]], SAND, 245, 1, 1.2) +
      wash([[38, 44], [56, 36], [94, 42], [84, 62], [62, 74], [46, 64]], '#e0b8a8', 246, 1, 1.5) + wash([[12, 54], [26, 50], [32, 64], [18, 70]], '#cbb7d8', 247, 1, 1.2) +
      [[[58, 14], [56, 36], [38, 44]], [[56, 36], [94, 42]]].map((p, i) => line(spline(p, 2), BROWN, 1, .8, ' stroke-dasharray="3 3"')).join('') + tree(30, 24, 4, 248) + pebbles([[76, 25], [66, 54]], 2.4, 249),
    cat_core: () => fill(rect(-20, -20, 140, 104), '#e4e6c4') + wash(oval(60, 42, 44, 34, 251), WATER, 251, .95, 1) +
      [[34, 15], [34, 69]].map(([y, h], i) => '').join('') + [15, 30].map((rx, i) => line(spline([[60, 8], [60 - rx, 24], [60 - rx, 60], [60, 76], [60 + rx, 60], [60 + rx, 24], [60, 8]], 2), '#4f7f99', .9, .8)).join('') +
      line([[60, 8], [60, 76]], '#4f7f99', .9, .8) + [26, 42, 58].map((y, i) => line(spline([[y === 42 ? 16 : 22, y], [60, y + 3], [y === 42 ? 104 : 98, y]], 2), '#4f7f99', .9, .8)).join('') +
      wash([[32, 24], [48, 20], [54, 32], [44, 40], [46, 56], [38, 60], [30, 42]], '#c3cf94', 252, .95, 1.4) + wash([[66, 28], [84, 24], [94, 38], [82, 46], [80, 60], [70, 54], [68, 40]], '#c3cf94', 253, .95, 1.4) +
      fill([[76, 32], [68, 18], [68, 12], [72, 8], [80, 8], [84, 12], [84, 18]], '#b5604c') + fill(oval(76, 15, 3, 3, 254), '#fbf6ea'),
  });
  return art;
})();

// The outline: the map's territory builder run over a patch of points, reaching a little towards the concept's
// real neighbours on the map (their directions), so every drawing gets its own natural shape.
const riverOutline = (() => {
  const cache = new Map();
  return (key, reach = []) => {
    const id = key + reach.join();
    if (cache.has(id)) return cache.get(id);
    let s = [...key].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 2147483647, 7);
    const q = () => (s = (s * 48271) % 2147483647) / 2147483647, pts = [[0, 0]];
    for (let a = 0; a < 14; a++) { const t = a / 14 * 6.283, k = .82 + .36 * q(); pts.push([Math.cos(t) * 205 * k, Math.sin(t) * 128 * k]); }
    for (let y = -64; y <= 64; y += 64) for (let x = -135; x <= 135; x += 67) pts.push([x + q() * 16 - 8, y + q() * 16 - 8]);
    for (const t of reach) pts.push([Math.cos(t) * 245, Math.sin(t) * 165]);
    const nodes = pts.map((_, i) => ({ id: 'o' + i, parent: i ? 0 : -1, branch: 0 }));
    const region = AtlasTerritory.build(nodes, [], Float32Array.from(pts, p => p[0]), Float32Array.from(pts, p => p[1]))[0];
    const loop = region.outer.reduce((a, b) => b.length > a.length ? b : a);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (let i = 0; i < loop.length; i += 2) { x0 = Math.min(x0, loop[i]); x1 = Math.max(x1, loop[i]); y0 = Math.min(y0, loop[i + 1]); y1 = Math.max(y1, loop[i + 1]); }
    const n = loop.length / 2, at = k => [(loop[2 * (k % n)] - x0) / (x1 - x0) * 136 - 8, (loop[2 * (k % n) + 1] - y0) / (y1 - y0) * 100 - 8];
    const mid = k => { const a = at(k), b = at(k + 1); return ((a[0] + b[0]) / 2).toFixed(1) + ' ' + ((a[1] + b[1]) / 2).toFixed(1); };
    let d = 'M' + mid(0); for (let k = 1; k <= n; k++) { const p = at(k); d += 'Q' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ' ' + mid(k); }
    cache.set(id, d + 'Z'); return d + 'Z';
  };
})();
let riverSerial = 0;
const riverBodies = new Map();
function riverArt(key, cls = '', reach = []) {
  if (!riverBodies.has(key)) riverBodies.set(key, RIVER_ART[key]());
  const d = riverOutline(key, reach), id = 'rv-o' + ++riverSerial;
  // A faint wash beyond the edge lets the drawing sink into the map; the thin rim is the map's own territory line.
  return `<svg class="rv-art ${cls}" viewBox="-14 -13 148 110" aria-hidden="true"><clipPath id="${id}"><path d="${d}"/></clipPath>` +
    `<path class="rv-bleed" d="${d}"/><g clip-path="url(#${id})">${riverBodies.get(key)}</g><path class="rv-rim" d="${d}"/></svg>`;
}
