'use strict';
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const { inputs, install } = require('./bench-fixtures.cjs');
const release = path.resolve(process.env.ATLAS_RELEASE_DIST, 'index.html');
const html = fs.readFileSync(release, 'utf8'), dir = process.argv[2];
const { base, payload } = inputs(html);
const gpu = !process.argv.includes('--canvas');
const query = gpu ? (process.argv.includes('--gpu') ? '?gpu=1' : '') : '?gpu=0';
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
    await page.goto(pathToFileURL(file).href + query);
    await page.waitForFunction(() => window.firstMap && __atlas.world.state.regions.every(r => r.outer && r.inner));
    const result = await page.evaluate(require('./bench-sweep.cjs'), { size, gpu });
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
    log({ gpu, query, device, browser: browser.version(), os: os.platform(), cpu: os.cpus()[0].model, args });
    const repeat = process.argv.includes('--repeat-100k') ? 100000 :
      process.argv.includes('--repeat-core') ? base.nodes.length : 0;
    for (const n of repeat ? [repeat] : [base.nodes.length, 10000, 50000, 100000]) {
      const file = n === base.nodes.length ? release : path.resolve(dir, n + '.html');
      if (file !== release) fs.writeFileSync(file, install(html, dir, n));
      for (let trial = 0; trial < (repeat ? 2 : 1); trial++) {
        for (const phone of [false, true]) await sample(browser, file, n, phone);
      }
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
