// Benchmark fresh, local navigations through the release shell. Never change dist or Core.
'use strict';
const backend = require('./test-backend.cjs');
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const { pathToFileURL } = require('node:url');
// Never silently substitute installed Chrome or an executable-path wrapper.
const { chromium } = require('playwright');
const pw = require('playwright/package.json').version;
if (pw !== '1.62.1') throw Error('Match verify.yml: playwright@1.62.1');
const G = require('./src/atlas-graph.js'), synthetic = require('./synthetic-core.cjs');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'atlas-perf-'));
const file = path.join(dir, 'index.html');
const release = path.resolve(process.argv[2] || path.join(process.env.ATLAS_RELEASE_DIST, 'index.html'));
const html = fs.readFileSync(release, 'utf8');
const { gzipSync, gunzipSync } = require('node:zlib');
const pack = data => gzipSync(JSON.stringify(data), { level: 9 }).toString('base64');
const dataTag = /(<script id="atlas-data" type="application\/gzip">)(.*?)<\/script>/s;
const core = JSON.parse(gunzipSync(Buffer.from(html.match(dataTag)[2], 'base64')));
if (core.staged || !html.includes('id="atlas-geometry"')) throw Error('Expected Core-only release');
const base = G.fromCore(core, null);

// Measure parsing, hydration and the first rendered map, including labels.
async function sample(browser, phone, size, sweep) {
  const page = await browser.newPage(phone ?
    { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } :
    { viewport: { width: 1440, height: 900 } });
  try {
    const session = await page.context().newCDPSession(page);
    await session.send('Network.setCacheDisabled', {cacheDisabled: true});
    await session.send('Emulation.setCPUThrottlingRate', {rate: phone ? 4 : 1});
    const errors = [];
    page.on('pageerror', e => errors.push(e));
    await page.addInitScript(() => window.addEventListener('atlas-loaded', () => {
      requestAnimationFrame(() => requestAnimationFrame(() => { window.firstMap = performance.now(); }));
    }));
    // Reading __atlas activates deferred Canvas hydration. Verify the requested
    // backend only after the same first-map timestamp as the unflagged run.
    await backend.navigate(page, pathToFileURL(size === base.nodes.length ? release : file).href,
      true, () => window.firstMap);
    await page.waitForFunction(() => window.firstMap, null, { timeout: 120000 });
    if (errors.length) throw errors[0];
    if (!sweep) return await page.evaluate(() => window.firstMap);
    await page.waitForFunction(() => __atlas.world.state.regions.every(r => r.outer && r.inner));
    const result = await page.evaluate(async size => {
      const w = __atlas.world, m = w.metrics();
      if (!__atlas.built.get('core').precomputed || m.overlappingDots || m.nodes !== size || !m.labels || !m.regions || m.labelOverlaps || m.labelsUnderControls) throw Error(JSON.stringify(m));
      const b = await w.benchmark(2);
      return { ready: Math.round(window.firstMap), layout: Math.round(__atlas.built.get('core').layoutMs),
        draw95: b.drawMsP95, frame95: b.frameMsP95, avg: b.frameMsAvg, dots: m.overlappingDots };
    }, size);
    // Exercise the handoff back to live vectors. Interrupt the spring mid-flight,
    // then verify that detail labels, visible nodes and the search index still work.
    await page.evaluate(async () => {
      const w = __atlas.world, next = () => new Promise(resolve => requestAnimationFrame(resolve));
      const i = __atlas.model.nodes.length - 1, target = w.worldPosition(i);
      // Explicitly cross from the far overview into detail, even when the
      // starting fit zoom is already above the bitmap threshold.
      if (w.state.N >= 1000) {
        w.flyTo({ ...target, z: 0.1 }, { instant: true });
        w.flyTo({ ...target, z: 0.11 });
        await next();
        if (w.state.gpu) {
          if (!w.state.visible.length || w.state.overview) throw Error('GPU overview missing');
        } else { // without dots (painted theme, far out) the cached picture is the ground alone
          const cache = w.state.dotAlpha() ? w.state.overview : w.state.ground;
          if (!cache || cache.layer.hidden) throw Error('Overview cache not exercised');
        }
      }
      w.flyTo({ ...target, z: 1.5 });
      await next();
      w.flyTo({ ...target, z: 2 }, { instant: true });
      await next();
      const s = w.state;
      if (s.anim || (s.N >= 1000 && !s.gpu && [s.overview, s.ground].some(c => c && !c.layer.hidden)) || w.camera.z !== 2 || !s.visible.includes(i) ||
          !s.labelRects.some(l => l.kind === 2)) throw Error('Detail did not return after motion');
      __atlas.openSearch();
      if (!document.getElementById('search')) throw Error('Search failed to open');
    });
    if (errors.length) throw errors[0];
    return result;
  } finally { await page.close(); }
}

(async () => {
  const browser = await chromium.launch(backend.launch);
  try {
    console.log({pw, browser: browser.version(), node: process.version, os: os.platform(), cpu: os.cpus()[0].model});
    const failures = [];
    for (const size of new Set([base.nodes.length, 1000, 5000, 10000].map(n => Math.max(n, base.nodes.length)))) {
      if (size !== base.nodes.length) {
        const data = synthetic(core, base, size);
        const { overview, detail } = require('./precompute.cjs')(data);
        fs.writeFileSync(path.join(dir, 'test-contours.js'), 'window.atlasContours(' + JSON.stringify(detail) + ');\n');
        const page = html.replace(/(<script id="atlas-geometry" [^>]+>).*?<\/script>/s,
          (_, tag) => tag.replace(/contours-[a-f0-9]+\.js/, 'test-contours.js') +
            pack(overview) + '</script>')
          .replace(dataTag, (_, tag) => tag + pack(data) + '</script>');
        fs.writeFileSync(file, page);
      }
      for (const phone of [false, true]) {
        const result = await sample(browser, phone, size, true);
        const times = [result.ready];
        for (let i = 0; i < 4; i++) times.push(Math.round(await sample(browser, phone, size, false)));
        const median = times.slice().sort((a, b) => a - b)[2];
        const label = (size === base.nodes.length ? 'release ' + core.concepts.length + ' concepts / ' : 'synthetic ') + size + (phone ? ' phone 4x' : ' desktop');
        console.log(label, { ...result, times, median });
        const budget = size >= 10000 ? (phone ? 1250 : 400) : (phone ? 1500 : 800);
        if (size >= 10000 ? median > budget : median >= budget) failures.push(label + ' median startup ' + median + ' ms');
        if (!(result.draw95 > 0 && result.draw95 <= 16.7)) failures.push(label + ' p95 draw ' + result.draw95 + ' ms');
      }
    }
    if (failures.length) throw Error(failures.join('\n'));
  } finally { await browser.close(); fs.rmSync(dir, { recursive: true, force: true }); }
})().catch(e => { console.error(e); process.exitCode = 1; });
