// Which pixels the fill tool colours. A hand-drawn outline often stops a little short of closing, so a colour that
// would escape through a small gap is held back: the walls are thickened until the gap shuts, the space is filled,
// and the fill is then grown back out to the real walls.
(() => {
  'use strict';
  // Gaps of up to about this many page units are closed (the raster is two pixels to a unit).
  const REACH = [6, 12, 20];
  // How far a pixel may differ from the tapped one (summed over red, green, blue, alpha) and still take the colour.
  // Kept low: white ink on the paper differs by only 23, and map land by 42.
  const TOLERANCE = 16;
  function region(data, W, H, sx, sy) {
    const N = W * H, at = (sy * W + sx) * 4;
    const seed = [data[at], data[at + 1], data[at + 2], data[at + 3]];
    // Steps from each pixel to the nearest wall (a pixel of another colour), counted up to the largest reach.
    const far = REACH.at(-1) + 1, depth = new Uint8Array(N).fill(far), queue = new Int32Array(N);
    let tail = 0;
    for (let i = 0; i < N; i++) {
      if (Math.abs(data[i * 4] - seed[0]) + Math.abs(data[i * 4 + 1] - seed[1]) + Math.abs(data[i * 4 + 2] - seed[2])
        + Math.abs(data[i * 4 + 3] - seed[3]) >= TOLERANCE) { depth[i] = 0; queue[tail++] = i; }
    }
    for (let head = 0; head < tail; head++) {
      const i = queue[head], d = depth[i] + 1, x = i % W;
      if (d >= far) continue;
      for (let dy = -W; dy <= W; dy += W) for (let dx = -1; dx <= 1; dx++) {
        const j = i + dy + dx;
        if (j >= 0 && j < N && x + dx >= 0 && x + dx < W && depth[j] > d) { depth[j] = d; queue[tail++] = j; }
      }
    }
    const next = (i, visit) => {
      const x = i % W;
      if (x > 0) visit(i - 1);
      if (x < W - 1) visit(i + 1);
      if (i >= W) visit(i - W);
      if (i < N - W) visit(i + W);
    };
    // Everything joined to the tapped pixel that is more than `keep` steps from a wall, grown back `keep` steps.
    function fill(keep) {
      const mask = new Uint8Array(N), found = [sy * W + sx];
      mask[found[0]] = 1;
      for (let head = 0; head < found.length; head++)
        next(found[head], j => { if (!mask[j] && depth[j] > keep) { mask[j] = 1; found.push(j); } });
      let ring = found;
      for (let step = 0; step < (keep && keep + 1); step++) {
        const grown = [];
        // Square steps, to match how the walls were thickened; never diagonally between two wall pixels.
        for (const i of ring) {
          const x = i % W;
          for (let dy = -W; dy <= W; dy += W) for (let dx = -1; dx <= 1; dx++) {
            const j = i + dy + dx;
            if (j < 0 || j >= N || x + dx < 0 || x + dx >= W || mask[j] || !depth[j]) continue;
            if (dx && dy && !depth[i + dx] && !depth[i + dy]) continue;
            mask[j] = 1;
            grown.push(j);
          }
        }
        for (const j of grown) found.push(j);
        ring = grown;
      }
      let x0 = sx, x1 = sx, y0 = sy, y1 = sy, edge = false;
      for (const i of found) {
        const x = i % W, y = (i - x) / W;
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
        if (!x || !y || x === W - 1 || y === H - 1) edge = true;
      }
      return { mask, area: found.length, edge, x0, y0, x1, y1 };
    }
    const open = fill(0);
    for (const reach of REACH) {
      if (depth[sy * W + sx] <= reach) break; // tapped in a space too narrow to thicken its walls
      const shut = fill(reach);
      // Shutting the gaps kept the colour off the page edge, or out of a much larger space: that was a leak.
      if (!shut.edge && (open.edge || open.area > shut.area * 1.6)) return shut;
    }
    return open;
  }
  globalThis.TGeoMarks.region = region;
})();
