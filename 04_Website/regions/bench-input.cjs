'use strict';
// Cold first gesture on a linked map. Measure synchronous event dispatch in-page
// so CDP transport, contour hydration and the spring duration are not included.
const assert = require('node:assert/strict');
const fs = require('node:fs'), path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const { inputs, install } = require('./bench-fixtures.cjs');
const dist = process.env.ATLAS_RELEASE_DIST, dir = process.argv[2];
const release = fs.readFileSync(path.join(dist, 'index.html'), 'utf8');
const { payload } = inputs(release);
assert.ok(payload === fs.readFileSync(path.join(dir, 'source.txt'), 'utf8'), 'Different Core');
const file = path.resolve(dir, 'input.html');
const evidence = release.match(/data-src="(evidence-[a-f0-9]+\.js)"/)[1];
fs.copyFileSync(path.join(dist, evidence), path.join(dir, evidence));
fs.writeFileSync(file, install(release, dir, 100000));

// Real touch start/end provide capture. Replay moves on the page's frame
// clock to avoid adding CDP round trips to the intervals being measured.
async function pinch(page, cdp) {
  await cdp.send('Input.dispatchTouchEvent', { type:'touchStart',
    touchPoints:[{id:1,x:145,y:350},{id:2,x:245,y:350}] });
  const result = await page.evaluate(async () => {
    const s = __atlas.world.state, map = document.querySelector('#map');
    if (!s.gesture || s.pointers.size !== 2 || s.bench) throw Error('Missing pinch');
    const ids = [...s.pointers.keys()], next = () => new Promise(requestAnimationFrame);
    const gaps = [], start = await next(), frames = s.frames, initial = s.cam.z;
    let last = start, peak = initial;
    while (last - start < 4000) {
      const span = 50 + 84 * Math.sin((last - start) * Math.PI / 2000) ** 2;
      ids.forEach((pointerId, i) => map.dispatchEvent(new PointerEvent('pointermove', {
        pointerId, pointerType:'touch', clientX:195 + (i ? span : -span), clientY:350
      })));
      const now = await next();
      gaps.push(now - last);
      peak = Math.max(peak, s.cam.z);
      last = now;
    }
    if (!s.gpu || !s.showLinks || !s.gesture || s.frames - frames < gaps.length - 1 ||
        peak < initial * 2 || document.hidden) throw Error('Incomplete gesture');
    gaps.sort((a,b) => a-b);
    return {gesture:'pinch', nodes:s.N, links:s.model.edges.length,
      fps:+(1000 * gaps.length / (last - start)).toFixed(2),
      frame95:+gaps[Math.floor(gaps.length * .95)].toFixed(1),
      maxMs:+gaps.at(-1).toFixed(1), over25ms:gaps.filter(g => g > 25).length,
      evidenceLoaded:!document.getElementById('atlas-evidence')};
  });
  await cdp.send('Input.dispatchTouchEvent', {type:'touchEnd', touchPoints:[]});
  await page.waitForFunction(() => !__atlas.world.state.pointers.size && !__atlas.world.state.gesture);
  return result;
}

async function trial(browser, drag, warm = false) {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 },
    hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  try {
    const cdp = await page.context().newCDPSession(page);
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    await page.goto(pathToFileURL(file).href + '?gpu=1', { timeout: 120000 });
    await page.waitForFunction(() => window.__atlas?.world.state.N &&
      __atlas.world.state.regions.every(r => r.outer && r.inner), null, { timeout: 120000 });
    const replay = process.argv.includes('--pinch');
    const id = await page.evaluate(replay => {
      const { model, world } = __atlas;
      if (model.nodes.length !== 100000 || !world.state.gpu) throw Error('Wrong scene');
      const i = model.index.get('G000057');
      world.setShowLinks(true);
      if (!replay) world.flyTo({ ...world.worldPosition(i), z: 2 }, { instant: true });
      return i;
    }, replay);
    const idle = () => page.waitForFunction(() => {
      const s = __atlas.world.state;
      return !s.raf && !s.anim && !s.moving.size && !s.inertia;
    });
    await idle();
    if (replay) {
      const result = await pinch(page, cdp);
      // Exercise a real sourced concept immediately after the cold gesture.
      // The first render must survive the missing sidecar and then hydrate.
      await page.evaluate(() => __atlas.locate('G000016'));
      await page.waitForFunction(() => {
        const text = document.querySelector('#panelContent').textContent;
        const claim = __atlas.data.claims?.find(c => c.id === 'C000634');
        return claim && text.includes('Textbook claim ' + claim.id) && text.includes(claim.statement);
      });
      assert.deepEqual(errors, []);
      console.log(JSON.stringify(result));
      return;
    }
    if (warm) await page.evaluate(() => __atlas.loadEvidence());
    const { x, y } = await page.evaluate(({ id, drag }) => {
      const canvas = document.querySelector('#map'), box = canvas.getBoundingClientRect();
      window.sheetClicks = 0;
      document.querySelector('#sheetToggle').addEventListener('click', () => window.sheetClicks++);
      const type = drag ? 'pointermove' : 'pointerup';
      let start;
      canvas.addEventListener(type, () => { start = performance.now(); }, true);
      canvas.addEventListener(type, () => {
        if (drag && !__atlas.world.state.drag?.moved) return;
        window.dispatchMs ??= performance.now() - start;
      });
      const p = __atlas.world.position(id);
      return { x: p.x + box.left, y: p.y + box.top };
    }, { id, drag });
    const touch = (type, dx) => cdp.send('Input.dispatchTouchEvent',
      { type, touchPoints: type === 'touchEnd' ? [] : [{ id: 1, x: x + dx, y }] });
    await touch('touchStart', 0);
    if (drag) {
      await touch('touchMove', 60);
      await page.waitForFunction(i => __atlas.world.state.ox[i] > 10, id);
    }
    await touch('touchEnd');
    await idle();
    // Keep the post-gesture memory sample comparable with earlier releases.
    // A tap must still hydrate its own content without test assistance.
    if (drag) await page.evaluate(() => __atlas.loadEvidence());
    await page.waitForFunction(() => !document.getElementById('atlas-evidence'));
    await idle();
    if (!drag) {
      assert.deepEqual(await page.evaluate(() => [window.sheetClicks, __atlas.sheet.open]),
        [0, true], 'A map tap must open the sheet without activating its toggle');
      const connection = page.locator('#panelContent [data-key="Connections"] .list-button').first();
      await connection.scrollIntoViewIfNeeded();
      await connection.click({ trial: true });
    }
    const result = await page.evaluate(({ id, drag }) => {
      const { model, world } = __atlas, s = world.state;
      if (!s.gpu || s.ox[id] || s.oy[id] || !Number.isFinite(window.dispatchMs)) throw Error('Gesture failed');
      if (!drag) {
        const indices = model.edges.flatMap((e,k) => e.a === id || e.b === id ? [k] : []);
        const selected = s.nbrEdges.filter(e => e.kind === 'rel').map(e => e.k);
        if (!indices.length || indices.join() !== selected.join() || world.selected !== id ||
            !document.querySelector('#panelContent').innerText.includes(model.nodes[id].label.en)) {
          throw Error('Selection or incident links changed');
        }
      }
      return { gesture: drag ? 'drag' : 'tap', nodes: s.N, links: model.edges.length,
        dispatchMs: +window.dispatchMs.toFixed(2) };
    }, { id, drag });
    if (warm) {
      await page.locator('#sheetToggle').tap();
      await page.waitForFunction(() => !__atlas.sheet.open && !__atlas.sheet.frame);
      assert.equal(await page.evaluate(() => window.sheetClicks), 1);
      result.gesture = 'tap-warm';
    }
    assert.deepEqual(errors, []);
    await cdp.send('HeapProfiler.collectGarbage');
    const heap = await cdp.send('Runtime.getHeapUsage');
    const mib = n => +(n / 1048576).toFixed(1);
    console.log(JSON.stringify({ ...result, heapMiB: mib(heap.usedSize), buffersMiB: mib(heap.backingStorageSize) }));
  } finally { await page.close(); }
}
(async () => {
  const browser = await chromium.launch({ args: process.platform === 'win32' ?
    ['--enable-gpu', '--use-angle=d3d11'] : ['--enable-gpu'] });
  try {
    if (process.argv.includes('--pinch')) {
      for (let i = 0; i < 3; i++) await trial(browser, false);
      return;
    }
    for (const drag of [true, false]) await trial(browser, drag);
    await trial(browser, false, true);
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
