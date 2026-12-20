'use strict';
// An uninterrupted center pan through five zoom levels. No synchronous WebGL
// queries during motion. Timer results are optional on phone browsers.
module.exports = async function center() {
  const world = __atlas.world, s = world.state, gpu = s.gpu;
  if (s.N !== 100000 || !gpu || !s.model.edges.length) throw Error('Expected 100k WebGL map');
  const gl = gpu.layer.getContext('webgl2'), timer = gl.getExtension('EXT_disjoint_timer_query_webgl2');
  const draw = gpu.draw, next = () => new Promise(requestAnimationFrame);
  const home = { ...world.camera }, samples = [];
  const hidden = () => { interrupted = true; };
  let interrupted = document.hidden, active;
  document.addEventListener('visibilitychange', hidden);
  if (timer) gl.getParameter(timer.GPU_DISJOINT_EXT);
  gpu.draw = (...args) => {
    if (!timer || !active) return draw(...args);
    const q = gl.createQuery();
    active.push(q);
    gl.beginQuery(timer.TIME_ELAPSED_EXT, q);
    try { return draw(...args); } finally { gl.endQuery(timer.TIME_ELAPSED_EXT); }
  };
  const round = x => +x.toFixed(2);
  const pct = (a, p) => round(a.sort((a,b) => a-b)[Math.floor(a.length * p)]);
  try {
    world.setShowLinks(true);
    s.bench = true;
    await next(); await next();
    let now = await next();
    for (const z of [home.z, .09, .2, .35, 1.65]) {
      const start = now, frames = s.frames, gaps = [];
      active = [];
      do {
        const t = (now - start) / 4000 * 2 * Math.PI;
        world.flyTo({ x: home.x + 75 * Math.sin(t) / z, y: home.y + 45 * Math.sin(2*t) / z, z },
          { instant: true });
        const last = now;
        now = await next();
        gaps.push(now - last);
        if (interrupted || s.gpu !== gpu || !s.showLinks) throw Error('Interrupted, hidden or backend changed');
      } while (now - start < 4000);
      if (s.frames - frames !== gaps.length || (timer && active.length !== gaps.length)) {
        throw Error('Missing map draw');
      }
      samples.push({ zoom: +z.toFixed(4), frames: gaps.length, fps: round(gaps.length * 1000 / (now - start)),
        frame95: pct(gaps, .95), over25ms: gaps.filter(ms => ms > 25).length, queries: active });
    }
    active = null;
    gpu.draw = draw;
    let valid = !!timer;
    if (timer) {
      const last = samples.at(-1).queries.at(-1);
      let tries = 120;
      while (tries-- && !gl.getQueryParameter(last, gl.QUERY_RESULT_AVAILABLE)) await next();
      valid = tries >= 0 && !gl.getParameter(timer.GPU_DISJOINT_EXT);
    }
    if (gl.getError() !== gl.NO_ERROR || interrupted || s.gpu !== gpu) throw Error('Invalid WebGL run');
    return samples.map(({ queries, ...row }) => {
      const times = valid ? queries.map(q => gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6) : [];
      return { ...row, batch50: valid ? pct(times, .5) : null, batch95: valid ? pct(times, .95) : null };
    });
  } finally {
    gpu.draw = draw;
    s.bench = false;
    document.removeEventListener('visibilitychange', hidden);
    for (const { queries } of samples) for (const q of queries) gl.deleteQuery(q);
    if (active && active !== samples.at(-1)?.queries) for (const q of active) gl.deleteQuery(q);
    world.flyTo(home, { instant: true });
  }
};

if (require.main === module) {
  process.env.ATLAS_GPU = '1';
  const { chromium } = require('playwright'), { pathToFileURL } = require('node:url');
  (async () => {
    const browser = await chromium.launch(require('./test-backend.cjs').launch);
    try {
      const page = await browser.newPage({ viewport: { width: 390, height: 844 },
        hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
      const cdp = await page.context().newCDPSession(page);
      await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.goto(pathToFileURL(process.argv[2]).href + '?gpu=1', { timeout: 120000 });
      await page.waitForFunction(() => window.__atlas?.world.state.N &&
        __atlas.world.state.regions.every(r => r.outer && r.inner), null, { timeout: 120000 });
      const rows = await page.evaluate(module.exports);
      if (errors.length) throw Error(errors.join('\n'));
      for (const row of rows) console.log(JSON.stringify(row));
    } finally { await browser.close(); }
  })().catch(e => { console.error(e); process.exitCode = 1; });
}
