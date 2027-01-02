// River pilot: from the first view, reach Oxbow lake from Erosion with taps only, without moving a base position.
//   node check-story.cjs   (build first: python ../build_regions.py)
'use strict';
const backend = require('./test-backend.cjs');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;
(async () => {
  const browser = await chromium.launch(backend.launch);
  for (const phone of [false, true]) {
    const ctx = await browser.newContext(phone ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true } : { viewport: { width: 1280, height: 800 } });
    const page = await ctx.newPage(), errors = [];
    page.on('pageerror', e => errors.push(String(e.message)));
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas && __atlas.story && __atlas.story.boxes.length > 0, null, { timeout: 90000 });
    const press = async locator => { if (phone) await locator.tap(); else await locator.click(); };
    const before = await page.evaluate(() => [...Array(__atlas.model.nodes.length).keys()].map(i => __atlas.world.worldPosition(i)));
    const at = await page.locator('.rv-mark[data-id="G000035"]').boundingBox();
    assert.ok(at, 'Erosion stands out on the first view');
    if (phone) await page.touchscreen.tap(at.x + at.width / 2, at.y + at.height / 3); else await page.mouse.click(at.x + at.width / 2, at.y + at.height / 3);
    await page.locator('.rv-story').waitFor();
    for (const id of ['G001002', 'G001548', 'G001190']) await press(page.locator(`.rv-body .rv-card[data-id="${id}"]`).first());
    assert.equal(await page.locator('.rv-told').textContent(), 'Erosion helps form a meander. A meander can end in a meander cutoff. A meander cutoff leaves behind an oxbow lake.');
    await press(page.locator('.rv-back'));
    assert.deepEqual(await page.evaluate(() => __atlas.story.trail), ['G000035', 'G001002', 'G001548']);
    await press(page.locator('.rv-close'));
    assert.equal(await page.locator('.rv-story').count(), 0);
    assert.equal(await page.evaluate(() => document.getElementById('workspace').inert), false);
    assert.deepEqual(await page.evaluate(() => [...Array(__atlas.model.nodes.length).keys()].map(i => __atlas.world.worldPosition(i))), before, 'no position moved');
    assert.deepEqual(errors, []);
    await ctx.close();
  }
  console.log('river story: ok'); await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
