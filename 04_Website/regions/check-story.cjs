// Map themes and the cause and effect chain: Painted is the default, the choice is remembered, nothing is laid over the map,
// and a concept the river pilot covers shows its causes and results on the map.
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
    // Cause and effect are drawn on the map, with no button and no second screen.
    await page.evaluate(() => { __atlas.setLook('painted'); __atlas.locate('G000035'); });
    const drawn = () => page.evaluate(() => __atlas.story.drawn.map(l => l.from + ' ' + l.verb + ' ' + l.to));
    await page.waitForFunction(() => __atlas.story.drawn.length === 4);
    assert.equal(await page.getByRole('button', { name: 'See how it connects' }).count(), 0);
    assert.equal(await page.evaluate(() => __atlas.world.state.nbrEdges.length), 0, 'other lines step back');
    assert.ok((await drawn()).includes('G000035 helps form G001002'));
    for (const to of ['G001002', 'G001548', 'G001190']) {
      // The pill can still be moving with the camera, so the event goes straight to the button.
      await page.locator(`.story-verb[data-id="${to}"]`).dispatchEvent('click');
      await page.waitForFunction(id => __atlas.model.nodes[__atlas.world.selected].id === id, to);
      await page.waitForFunction(() => !__atlas.world.state.anim);
    }
    assert.deepEqual(await drawn(), ['G001548 leaves behind G001190']);
    await page.evaluate(() => __atlas.world.select(-1, { silent: true }));
    await page.waitForFunction(() => __atlas.story.drawn.length === 0);
    assert.deepEqual(errors, []);
    await ctx.close();
  }
  console.log('themes and chain: ok'); await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
