'use strict';
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const { inputs, install } = require('./bench-fixtures.cjs');
const release = path.resolve(process.env.ATLAS_RELEASE_DIST, 'index.html');
const html = fs.readFileSync(release, 'utf8'), dir = process.argv[2];
const { base, payload } = inputs(html);
const gpu = process.argv.includes('--gpu');
if (payload !== fs.readFileSync(path.join(dir, 'source.txt'), 'utf8')) throw Error('Different Core payload');
const log = value => console.log(JSON.stringify(value));
const args = ['--enable-gpu'];
if (process.platform === 'win32') args.push('--use-angle=d3d11');

async function sample(browser, file, size, phone) {
  const page = await browser.newPage(phone ?
    { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } :
    { viewport: { width: 1440, height: 900 } });
  try {
    const errors = [];
    page.on('pageerror', e => errors.push(e));
    const session = await page.context().newCDPSession(page);
    await session.send('Network.setCacheDisabled', { cacheDisabled: true });
    await session.send('Emulation.setCPUThrottlingRate', { rate: phone ? 4 : 1 });
    await page.addInitScript(() => window.addEventListener('atlas-loaded', () => {
      requestAnimationFrame(() => requestAnimationFrame(() => { window.firstMap = performance.now(); }));
    }));
    page.setDefaultTimeout(120000);
    await page.goto(pathToFileURL(file).href + '?gpu=' + Number(gpu));
    await page.waitForFunction(() => window.firstMap && __atlas.world.state.regions.every(r => r.outer && r.inner));
    const result = await page.evaluate(async ({ size, gpu }) => {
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
    }, { size, gpu });
    if (errors.length) throw errors[0];
    await session.send('HeapProfiler.collectGarbage');
    const heap = await session.send('Runtime.getHeapUsage');
    const mib = bytes => +(bytes / 1048576).toFixed(1);
    log({ profile: phone ? 'phone4x' : 'desktop', ...result, heapMiB: mib(heap.usedSize),
      buffersMiB: mib(heap.backingStorageSize) });
  } finally { await page.close(); }
}

(async () => {
  const browser = await chromium.launch({ args });
  try {
    const probe = await browser.newPage();
    const device = await probe.evaluate(() => {
      const gl = document.createElement('canvas').getContext('webgl2');
      return gl?.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
    });
    await probe.close();
    log({ gpu, device, browser: browser.version(), os: os.platform(), cpu: os.cpus()[0].model, args });
    for (const n of [base.nodes.length, 10000, 50000, 100000]) {
      const file = n === base.nodes.length ? release : path.resolve(dir, n + '.html');
      if (file !== release) fs.writeFileSync(file, install(html, dir, n));
      for (const phone of [false, true]) await sample(browser, file, n, phone);
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
