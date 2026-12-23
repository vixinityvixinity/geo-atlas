// Opens the pages made by stress-fixtures.cjs and reports what each size or shape costs.
//   node stress-map.cjs <folder> [scenario ...] [--phone|--desktop] [--canvas] [--out file.jsonl]
// CPU work only: containers draw WebGL in software, so frame rates here say nothing about a real graphics chip.
'use strict';
const fs = require('node:fs'), path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const args = process.argv.slice(2), flag = n => args.includes('--' + n);
const outAt = args.indexOf('--out'), out = outAt >= 0 ? args[outAt + 1] : null;
const [dir, ...names] = args.filter((a, i) => !a.startsWith('--') && (outAt < 0 || i !== outAt + 1));
const fixtures = JSON.parse(fs.readFileSync(path.join(dir, 'fixtures.json'))).filter(f => !f.failed && (!names.length || names.includes(f.name)));
const profiles = flag('phone') ? [true] : flag('desktop') ? [false] : [true, false], canvas = flag('canvas');

function watch() {
  window.long = [];
  new PerformanceObserver(l => { for (const e of l.getEntries()) window.long.push([Math.round(e.startTime), Math.round(e.duration)]); }).observe({ type: 'longtask', buffered: true });
  // Hold the inspector's data back so the first map and the data behind it are measured apart.
  window.requestIdleCallback = (f => (g, o) => /loadEvidence/.test(String(g)) ? (window.loadLater = g, 0) : f.call(window, g, o))(window.requestIdleCallback);
  window.addEventListener('atlas-loaded', () => requestAnimationFrame(() => requestAnimationFrame(() => { window.firstMap = performance.now(); })));
}

async function use(picks) {
  const w = __atlas.world, s = w.state, m = __atlas.model, r = {}, next = () => new Promise(requestAnimationFrame);
  const at = id => m.index.get(id), ms = v => +v.toFixed(1), p95 = a => ms([...a].sort((x, y) => x - y)[Math.floor(a.length * .95)] || 0);
  const settle = async () => { const end = performance.now() + 4000; do await next(); while ((s.raf || s.anim) && performance.now() < end); };
  const timed = async f => { const t = performance.now(); f(); const js = performance.now() - t; void document.body.offsetHeight; await next(); await next(); return { js: ms(js), shown: ms(performance.now() - t) }; };
  await settle();
  const fit = w.metrics();
  // At the start view: how small the dots are and how many sit under one fingertip.
  const near = m.nodes.filter(n => Math.hypot((s.hx[n.i] - s.cam.x) * s.cam.z, (s.hy[n.i] - s.cam.y) * s.cam.z) < 22).length;
  r.fit = { zoom: +s.fitZ.toFixed(4), names: fit.labels, overlap: fit.labelOverlaps, underControls: fit.labelsUnderControls, dotsUnderFinger: near };
  let far = 0, tree = 0; for (const n of m.nodes) if (n.parent >= 0) { tree++; if (Math.abs(s.hx[n.i] - s.hx[n.parent]) > s.W || Math.abs(s.hy[n.i] - s.hy[n.parent]) > s.H) far++; }
  r.parentOffScreen = +(far / tree).toFixed(3); // share of topics whose parent is over a screen away at zoom 1
  // Move at three depths. Draw time is the script's own work per frame.
  const target = w.worldPosition(at(picks.last));
  s.showLinks = false; w.setShowLinks(true);
  for (const [name, z] of [['overview', s.fitZ * 1.2], ['middle', .4], ['close', 1.4]]) {
    s.bench = true; w.flyTo({ ...target, z }, { instant: true }); await next(); await next(); s.drawMs.length = 0;
    const end = performance.now() + 1500; for (let k = 1; performance.now() < end; k++) { w.flyTo({ x: target.x + 14 * k / z, y: target.y + 9 * k / z, z }, { instant: true }); await next(); }
    r[name] = { p95: p95(s.drawMs), worst: ms(Math.max(...s.drawMs)), frames: s.drawMs.length };
    s.bench = false; w.invalidate(); await settle();
  }
  const close = w.metrics(); r.close.overlap = close.labelOverlaps; r.close.dotsTouching = close.overlappingDots;
  const search = document.getElementById('search') ? null : await timed(() => __atlas.openSearch()); r.searchOpen = search;
  const input = document.getElementById('search');
  for (const [key, q] of [['searchLetter', 'a'], ['searchWord', 'river']]) r[key] = await timed(() => { input.value = q; input.dispatchEvent(new Event('input')); });
  const open = async i => { const v = await timed(() => __atlas.locate(i)); await settle(); return v; };
  r.openLast = await open(at(picks.last));
  r.openRoot = await open(m.nodes.findIndex(n => n.parent < 0));
  for (const k of ['hub', 'giant', 'deepest']) if (picks[k]) r['open_' + k] = await open(at(picks[k]));
  return r;
}

async function measure(browser, f, phone) {
  const page = await browser.newPage(phone ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } : { viewport: { width: 1440, height: 900 } });
  const errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('crash', () => errors.push('page crashed'));
  page.on('console', c => { if (/Switching map|initialization failed/.test(c.text())) errors.push(c.text()); });
  try {
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: phone ? 4 : 1 });
    await page.addInitScript(watch);
    page.setDefaultTimeout(60000);
    const heap = async () => { await cdp.send('HeapProfiler.collectGarbage'); const h = await cdp.send('Runtime.getHeapUsage'); return Math.round((h.usedSize + h.backingStorageSize) / 1048576); };
    await page.goto(pathToFileURL(path.resolve(dir, f.name + '.html')).href + (canvas ? '?gpu=0' : '?gpu=1'));
    await page.waitForFunction(() => window.firstMap && __atlas.world.state.regions.every(r => r.outer && r.inner));
    const start = await page.evaluate(() => ({ firstMap: Math.round(firstMap), longest: Math.max(0, ...long.map(l => l[1])), gpu: !!__atlas.world.state.gpu }));
    const row = { name: f.name, phone, canvas, ...start, heapMiB: await heap() };
    if (start.gpu === canvas) errors.push('unexpected backend');
    // The inspector's data comes next: a release fetches it by itself shortly after the first map.
    if (await page.evaluate(() => !!document.getElementById('atlas-evidence'))) {
      await page.waitForFunction(() => window.loadLater);
      const at = await page.evaluate(() => { const t = performance.now(); loadLater(); return t; });
      await page.waitForFunction(() => !document.getElementById('atlas-evidence'));
      row.details = await page.evaluate(t => ({ ms: Math.round(performance.now() - t), longest: Math.max(0, ...long.filter(l => l[0] >= t).map(l => l[1])) }), at);
    }
    row.heapAllMiB = await heap();
    row.use = await page.evaluate(use, f.picks);
    if (errors.length) row.errors = errors;
    return row;
  } catch (e) { return { name: f.name, phone, canvas, failed: String(e.message).split('\n')[0], errors }; } finally { await page.close(); }
}

(async () => {
  const browser = await chromium.launch({ args: ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  try {
    for (const f of fixtures) for (const phone of profiles) {
      const line = JSON.stringify(await measure(browser, f, phone)); console.log(line); if (out) fs.appendFileSync(out, line + '\n');
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
