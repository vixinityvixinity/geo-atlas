// Outline view: names never overlap, taps mark what can be read, marks survive a reload, and the map comes
// back when it is turned off.   node check-outline.cjs
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;

(async () => {
  const browser = await chromium.launch(backend.launch);
  try {
    const page = await browser.newPage({ viewport: { width: 1180, height: 820 }, hasTouch: true, reducedMotion: 'reduce' });
    const errors = []; page.on('pageerror', e => errors.push(e.message));
    const open = async () => { await page.goto(url); await page.waitForFunction(() => window.__atlas?.model && __atlas.outline, null, { timeout: 90000 }); await page.waitForTimeout(1500); };
    const text = () => page.locator('.study-chip span').textContent();
    await open();
    const overlaps = await page.evaluate(() => {
      const S = __atlas.world.state, b = AtlasSkeleton.boxes(S.hx, S.hy, S.N), order = [...Array(S.N).keys()].sort((i, j) => S.hx[i] - S.hx[j]);
      let bad = 0;
      for (let a = 0; a < S.N; a++) for (let c = a + 1; c < S.N; c++) {
        const i = order[a], j = order[c]; if (S.hx[j] - S.hx[i] > 70) break;
        if (Math.abs(S.hx[i] - S.hx[j]) < b.hw[i] + b.hw[j] - 0.01 && Math.abs(S.hy[i] - S.hy[j]) < b.hh[i] + b.hh[j] - 0.01) bad++;
      }
      return bad;
    });
    assert.equal(overlaps, 0, 'name boxes overlap');
    await page.tap('.outline-tool'); await page.waitForTimeout(600);
    assert.match(await text(), /^0 of [\d,]+ studied$/);
    // An area title marks the whole area, and Undo takes it back.
    const area = await page.evaluate(() => { const S = __atlas.world.state, r = S.regions.filter(r => r.depth === 0).sort((a, b) => b.size - a.size)[0]; return __atlas.world.position(r.v); });
    await page.touchscreen.tap(area.x, area.y); await page.waitForTimeout(400);
    assert.ok(await page.evaluate(() => __atlas.outline.marked.size > 100), 'area marked');
    await page.tap('.study-chip button'); await page.waitForTimeout(200);
    assert.equal(await page.evaluate(() => __atlas.outline.marked.size), 0, 'undo');
    // Zoomed in, a tap marks one concept without opening it.
    const id = await page.evaluate(() => {
      const W = __atlas.world, S = W.state, i = S.model.nodes.findIndex((n, k) => n.depth > 2 && !S.regionOf.has(k));
      W.flyTo({ x: S.hx[i], y: S.hy[i], z: 4 }, { instant: true }); W.invalidate(); return { i, id: S.model.nodes[i].id };
    });
    await page.waitForTimeout(500);
    const at = await page.evaluate(i => __atlas.world.position(i), id.i);
    await page.touchscreen.tap(at.x, at.y); await page.waitForTimeout(500);
    assert.deepEqual(await page.evaluate(() => [...__atlas.outline.marked]), [id.id]);
    assert.equal(await page.evaluate(() => __atlas.world.selected), -1, 'marking opened a concept');
    await open();
    await page.tap('.outline-tool'); await page.waitForTimeout(600);
    assert.match(await text(), /^1 of /, 'mark kept after reload');
    await page.tap('.outline-tool'); await page.waitForTimeout(600);
    assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector('#map')).opacity !== '0' || !!__atlas.world.state.gpu), true);
    assert.equal(await page.evaluate(() => !__atlas.world.state.quiet && getComputedStyle(document.querySelector('.skeleton')).visibility), 'hidden');
    assert.deepEqual(errors, []);
    console.log('outline view: ok');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
