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
    const tapAt = async (box, fy = .5) => { if (phone) await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height * fy); else await page.mouse.click(box.x + box.width / 2, box.y + box.height * fy); };
    // The first view shows the six branch pictures; a tap on one hands over to its landmarks.
    await page.waitForFunction(() => document.querySelectorAll('.rv-cat:not([hidden]):not(.faded) svg').length === 6);
    // Pinned: zooming changes a picture's size and nothing else about where it sits on the map.
    const pinned = () => page.evaluate(() => [...document.querySelectorAll('.rv-cat')].map(el => {
      const c = document.getElementById('map') || document.querySelector('canvas'), r = el.querySelector('svg').getBoundingClientRect(), b = c.getBoundingClientRect(), cam = __atlas.world.camera;
      const o = __atlas.world.position(0), w = __atlas.world.worldPosition(0);
      return { x: w.x + (r.x + r.width / 2 - b.x - o.x) / cam.z, y: w.y + (r.y + r.height / 2 - b.y - o.y) / cam.z, size: r.width };
    }));
    const first = await pinned();
    await page.evaluate(() => __atlas.world.zoomAt(1.25)); await page.waitForTimeout(1500);
    (await pinned()).forEach((p, i) => { assert.ok(Math.hypot(p.x - first[i].x, p.y - first[i].y) < 8, 'picture ' + i + ' stayed put'); assert.ok(p.size > first[i].size * 1.15, 'picture ' + i + ' grew with the map'); });
    await tapAt(await page.locator('.rv-cat[data-id="G000027"] svg').boundingBox());
    await page.waitForFunction(() => document.querySelector('.rv-mark[data-id="G000035"]:not([hidden]):not(.faded)') && !__atlas.world.state.anim);
    await page.waitForTimeout(400);
    const at = await page.locator('.rv-mark[data-id="G000035"]').boundingBox();
    assert.ok(at, 'Erosion stands out on the first view');
    await tapAt(at, 1 / 3);
    await page.locator('.rv-story').waitFor();
    for (const id of ['G001002', 'G001548', 'G001190']) await press(page.locator(`.rv-body .rv-card[data-id="${id}"]`).first());
    assert.equal(await page.locator('.rv-told').textContent(), 'Erosion helps form a meander. A meander can end in a meander cutoff. A meander cutoff leaves behind an oxbow lake.');
    await press(page.locator('.rv-back'));
    assert.deepEqual(await page.evaluate(() => __atlas.story.trail), ['G000035', 'G001002', 'G001548']);
    await press(page.locator('.rv-close'));
    assert.equal(await page.locator('.rv-story').count(), 0);
    assert.equal(await page.evaluate(() => document.getElementById('workspace').inert), false);
    assert.deepEqual(await page.evaluate(() => [...Array(__atlas.model.nodes.length).keys()].map(i => __atlas.world.worldPosition(i))), before, 'no position moved');
    // One button offers the three looks; switching keeps the camera and is remembered.
    const camera = () => page.evaluate(() => ({ ...__atlas.world.camera })), cam = await camera();
    for (const look of ['dots', 'outline', 'drawings', 'dots']) {
      await press(page.locator('.outline-tool'));
      await press(page.locator(`.rv-looks [data-look="${look}"]`));
      await page.waitForFunction(l => document.querySelector('.rv-layer').hidden === (l !== 'drawings') && !!__atlas.world.state.outline === (l === 'outline'), look);
      assert.deepEqual(await camera(), cam, 'camera unchanged in ' + look);
    }
    await page.reload(); await page.waitForFunction(() => window.__atlas && __atlas.story, null, { timeout: 90000 });
    assert.equal(await page.evaluate(() => __atlas.story.look), 'dots', 'look remembered');
    assert.deepEqual(errors, []);
    await ctx.close();
  }
  console.log('river story: ok'); await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
