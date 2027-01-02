// Map themes and the story view: Painted is the default, the choice is remembered, nothing is laid over the map,
// and a concept the river pilot covers still unfolds its causes and results.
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
    await page.waitForFunction(() => window.__atlas && __atlas.story, null, { timeout: 90000 });
    const press = async locator => { if (phone) await locator.tap(); else await locator.click(); };
    const state = () => page.evaluate(() => ({ look: __atlas.look, dots: __atlas.world.state.dotAlpha(), camera: { ...__atlas.world.camera } }));
    const first = await state();
    assert.equal(first.look, 'painted'); assert.equal(first.dots, 0, 'no dots in the first painted view');
    assert.equal(await page.locator('.rv-mark, .rv-cat, .rv-region').count(), 0, 'no drawings over the map');
    await press(page.locator('.view-tool'));
    await press(page.locator('.map-themes [data-look="dots"]'));
    const dots = await state();
    assert.equal(dots.look, 'dots'); assert.equal(dots.dots, 1); assert.deepEqual(dots.camera, first.camera, 'a theme never moves the map');
    await page.reload(); await page.waitForFunction(() => window.__atlas && __atlas.story, null, { timeout: 90000 });
    assert.equal((await state()).look, 'dots', 'theme remembered');
    await page.evaluate(() => { __atlas.setLook('painted'); __atlas.locate('G000035'); });
    await press(page.getByRole('button', { name: 'See how it connects' }));
    await page.locator('.rv-story').waitFor();
    for (const id of ['G001002', 'G001548', 'G001190']) await press(page.locator(`.rv-body .rv-card[data-id="${id}"]`).first());
    assert.equal(await page.locator('.rv-told').textContent(), 'Erosion helps form a meander. A meander can end in a meander cutoff. A meander cutoff leaves behind an oxbow lake.');
    await press(page.locator('.rv-close'));
    assert.equal(await page.locator('.rv-story').count(), 0);
    assert.deepEqual(errors, []);
    await ctx.close();
  }
  console.log('themes and story: ok'); await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
