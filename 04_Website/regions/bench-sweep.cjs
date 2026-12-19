'use strict';
// This function runs unchanged in Playwright and on a physical device.
module.exports = async ({ size, gpu }) => {
  const w = __atlas.world, s = w.state;
  if (s.N !== size || !s.labelRects.length || !__atlas.built.get('core').precomputed ||
      !!s.gpu !== gpu || !s.model.edges.length) throw Error('Invalid benchmark scene or backend');
  const next = () => new Promise(requestAnimationFrame);
  const home = { ...w.camera }, target = w.worldPosition(size - 1);
  w.setShowLinks(true);
  s.bench = true;
  await next();
  await next();
  s.drawMs.length = 0;
  const intervals = [], frames = s.frames;
  let prev = await next(), start = prev;
  // Pan at overview, zoom to a known occupied location, pan at detail, return.
  do {
    const t = Math.min(1, (prev - start) / 4000);
    const k = Math.max(0, Math.min(1, 4 * t - 0.6, 4 - 4 * t));
    const z = home.z * (1.65 / home.z) ** k;
    w.flyTo({ x: home.x + (target.x - home.x) * k + 90 * Math.sin(t * 12) / z,
      y: home.y + (target.y - home.y) * k + 55 * Math.cos(t * 10) / z, z }, { instant: true });
    const now = await next();
    intervals.push(now - prev);
    prev = now;
  } while (prev - start < 4000);
  s.bench = false;
  if (s.frames - frames < intervals.length || !!s.gpu !== gpu) throw Error('Missed draws or fallback');
  const p95 = a => +a.sort((x, y) => x - y)[Math.floor(a.length * 0.95)].toFixed(2);
  return { nodes: size, links: s.model.edges.length, startupMs: Math.round(window.firstMap),
    frames: intervals.length, fps: +(1000 * intervals.length / (prev - start)).toFixed(2),
    frame95: p95(intervals), draw95: p95(s.drawMs) };
};
