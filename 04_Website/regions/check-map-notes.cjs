// Handwritten notes on the map: the Pencil writes, fingers move the map, notes follow their concepts and survive a
// reload. Synthetic pen and real (CDP) touches; no physical Pencil required.   node check-map-notes.cjs
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;

const idle = page => page.waitForFunction(() => { const s = __atlas.world.state; return !s.raf && !s.anim && !s.inertia; }, null, { timeout: 8000 });
const cam = page => page.evaluate(() => ({ ...__atlas.world.camera }));
const stored = page => page.evaluate(() => new Promise((resolve, reject) => {
  const open = indexedDB.open('tgeo-annotations');
  open.onerror = () => reject(open.error);
  open.onsuccess = () => {
    const get = open.result.transaction('strokes').objectStore('strokes').getAll();
    get.onsuccess = () => { open.result.close(); resolve(get.result); };
  };
}));
// Done's box once the tap has let go of it: a pressed button is drawn at scale .97, and Windows Chromium can still
// report :active when the tools have already opened.
const doneBox = async page => {
  await page.waitForFunction(() => !document.querySelector('.map-tools .note-tool.writing').matches(':active'));
  return page.locator('.map-tools .note-tool.writing').boundingBox();
};
// Inked screen pixels of the notes layer: how many, and their bounding box in CSS pixels.
const inked = page => page.evaluate(() => {
  const c = document.querySelector('.ink-map');
  if (!c || c.hidden) return { n: 0 };
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, k = c.clientWidth / c.width;
  let n = 0, x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
  for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) if (d[(y * c.width + x) * 4 + 3] > 20) {
    n++; x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
  }
  return { n, x: (x0 + x1) / 2 * k, y: (y0 + y1) / 2 * k, w: (x1 - x0) * k };
});

(async () => {
  const browser = await chromium.launch(backend.launch);
  try {
    const context = await browser.newContext({ viewport: { width: 1180, height: 820 }, hasTouch: true, reducedMotion: 'reduce' });
    const page = await context.newPage();
    const errors = [], requests = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => requests.push(r.url()));
    const cdp = await context.newCDPSession(page);
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas?.model);
    await idle(page);
    assert(!requests.some(s => s.includes('annotations.')), 'no ink assets until the reader writes');
    const pen = (type, x, y) => cdp.send('Input.dispatchMouseEvent', {
      type: { down: 'mousePressed', move: 'mouseMoved', up: 'mouseReleased' }[type], x, y, button: 'left',
      buttons: type === 'up' ? 0 : 1, pointerType: 'pen', force: type === 'up' ? 0 : .6, clickCount: 1 });
    const stroke = async (x0, y0, x1, y1) => {
      await pen('down', x0, y0);
      for (let k = 1; k <= 8; k++) await pen('move', x0 + (x1 - x0) * k / 8, y0 + (y1 - y0) * k / 8);
      await pen('up', x1, y1);
    };
    const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id = 1]) => ({ x, y, id })) });
    const drag = async (x, y, dx, dy) => {
      await touch('touchStart', [[x, y]]);
      for (let k = 1; k <= 6; k++) await touch('touchMove', [[x + dx * k / 6, y + dy * k / 6]]);
      await page.waitForTimeout(120); // rest, so the lift is not a flick
      await touch('touchMove', [[x + dx, y + dy]]);
      await touch('touchEnd', []);
    };
    const settle = async () => { await idle(page); await page.waitForTimeout(60); };
    const tool = name => page.locator('.ink-map-bar').getByRole('button', { name, exact: true });
    const flyHome = () => page.evaluate(() => { const w = __atlas.world, i = __atlas.model.index.get('G000057'), p = w.worldPosition(i); w.flyTo({ x: p.x, y: p.y, z: 1.2 }, { instant: true }); });

    const penSpot = await page.locator('.map-tools .note-tool').boundingBox();
    await page.locator('.map-tools .note-tool').tap();
    await page.locator('.ink-map-bar .ink-tools:not([inert])').waitFor();
    assert.deepEqual(await doneBox(page), penSpot, 'Done sits where the pen was');
    await flyHome(); await settle();

    // The pen writes and the map stays put; no concept is selected by writing over one.
    const before = await cam(page);
    await stroke(300, 300, 420, 330);
    await stroke(430, 300, 440, 340); // joins the same note
    await settle();
    assert.deepEqual(await cam(page), before, 'pen does not pan');
    assert.equal(await page.evaluate(() => __atlas.world.selected), -1, 'pen does not select');
    let rows = await stored(page);
    assert.equal(rows.length, 2);
    assert.equal(rows[0].target.kind, 'map');
    assert.equal(rows[0].anchor.id, rows[1].anchor.id, 'neighbouring strokes share a concept');
    const first = await inked(page);
    assert(Math.abs(first.x - 370) < 4 && Math.abs(first.y - 320) < 4, 'ink is under the pen ' + JSON.stringify(first));

    // A finger pans, and the ink goes with the map.
    await drag(700, 500, 90, -60); await settle();
    const moved = await cam(page), after = await inked(page);
    assert(Math.abs((before.x - moved.x) * before.z - 90) < 12, 'finger pans');
    assert(Math.abs((after.x - first.x) - (before.x - moved.x) * moved.z) < 2 &&
      Math.abs((after.y - first.y) - (before.y - moved.y) * moved.z) < 2, 'ink follows the pan');

    // Pinch: the ink scales with the map.
    await touch('touchStart', [[420, 300, 1]]);
    await touch('touchStart', [[420, 300, 1], [520, 300, 2]]);
    for (let k = 1; k <= 6; k++) await touch('touchMove', [[420 - 10 * k, 300, 1], [520 + 10 * k, 300, 2]]);
    await touch('touchEnd', []); await settle();
    const zoomed = await cam(page), wide = await inked(page);
    assert(zoomed.z > moved.z * 1.5, 'pinch zooms');
    assert(Math.abs(wide.w / after.w - zoomed.z / moved.z) < .12, 'ink zooms with the map ' + JSON.stringify({ wide, after, zoomed, moved }));

    // Wide contacts (iPad fingers) still pinch, and a lone one never selects.
    const wideTouch = (type, pts) => cdp.send('Input.dispatchTouchEvent',
      { type, touchPoints: pts.map(([x, y, id]) => ({ x, y, id, radiusX: 25, radiusY: 25 })) });
    await wideTouch('touchStart', [[420, 300, 1]]);
    await wideTouch('touchStart', [[420, 300, 1], [520, 300, 2]]);
    for (let k = 1; k <= 6; k++) await wideTouch('touchMove', [[420 + 5 * k, 300, 1], [520 - 5 * k, 300, 2]]);
    await wideTouch('touchEnd', []); await settle();
    assert((await cam(page)).z < zoomed.z / 1.5, 'wide fingers pinch');
    await flyHome(); await settle();
    const hub = await page.evaluate(() => { const c = document.getElementById('map').getBoundingClientRect(), w = __atlas.world,
      o = w.origin(), p = w.worldPosition(__atlas.model.index.get('G000057')); return [c.left + o.x + p.x * o.z, c.top + o.y + p.y * o.z, 1]; });
    await wideTouch('touchStart', [hub]);
    await wideTouch('touchEnd', []); await settle();
    assert.equal(await page.evaluate(() => __atlas.world.selected), -1, 'a palm is not a tap');
    assert.equal((await stored(page)).length, 2);

    // A resting palm neither pans during a stroke nor is taken for a tap.
    await flyHome(); await settle();
    const still = await cam(page);
    await touch('touchStart', [[800, 600]]); // palm lands first
    await pen('down', 500, 500);
    await touch('touchMove', [[850, 640]]);
    await pen('move', 560, 520);
    await pen('up', 560, 520);
    await touch('touchEnd', []); await settle();
    assert.deepEqual(await cam(page), still, 'palm does not move the map');
    assert.equal(await page.evaluate(() => __atlas.world.selected), -1);
    assert.equal((await stored(page)).length, 3);

    // Headless Chromium drops the click of the first tap after a mixed synthetic touch and pen sequence, even on a
    // blank page; spend that tap on the title.
    await page.touchscreen.tap(30, 30);

    // Undo, redo, erase, and hide.
    await tool('Undo').tap(); await settle();
    assert.equal((await stored(page)).length, 2);
    await tool('Redo').tap(); await settle();
    assert.equal((await stored(page)).length, 3);
    await tool('Stroke eraser').tap();
    await stroke(530, 470, 530, 550); await settle();
    assert.equal((await stored(page)).length, 2, 'eraser removes the crossed stroke only');
    await tool('Undo').tap(); await settle();
    assert.equal((await stored(page)).length, 3);
    await tool('Hide ink').tap();
    assert.equal((await inked(page)).n, 0);
    await tool('Show ink').tap();
    assert((await inked(page)).n > 0);
    await tool('Pen').tap();

    // Lifts that never arrive (iPad Safari) block neither the pen nor the fingers.
    const lost = (type, id, x, y) => page.evaluate(([type, id, x, y]) => document.getElementById('map').dispatchEvent(
      new PointerEvent('pointerdown', { bubbles: true, cancelable: true, isPrimary: true, pointerId: id, pointerType: type, clientX: x, clientY: y, pressure: .5, buttons: 1 })), [type, id, x, y]);
    await lost('pen', 71, 300, 600);
    await lost('pen', 72, 320, 640);
    await lost('touch', 73, 800, 600);
    await lost('touch', 74, 820, 600);
    await stroke(300, 680, 380, 690); await settle();
    assert.equal((await stored(page)).length, 6, 'both interrupted marks are kept, and the next stroke is written');
    const stuck = await cam(page);
    await drag(700, 500, 60, 0); await settle();
    assert(Math.abs((await cam(page)).x - stuck.x) > 20, 'the map still pans');

    // A note stays beside its concept if a later build moves the concept.
    await flyHome(); await settle();
    const home = await inked(page);
    const shift = await page.evaluate(ids => {
      const s = __atlas.world.state;
      for (const id of new Set(ids)) s.hx[__atlas.model.index.get(id)] += 40;
      return 40 * __atlas.world.camera.z;
    }, (await stored(page)).map(r => r.anchor.id));
    await settle();
    await page.evaluate(() => { __atlas.world.state.cam.x += .001; __atlas.world.invalidate(); });
    await settle();
    assert(Math.abs((await inked(page)).x - home.x - shift) < 3, 'note follows its concept ' + JSON.stringify({ home, now: await inked(page), shift }));

    // Writing: a mouse click on a concept opens it without leaving a dot, a drag still writes, and nothing on the page selects.
    {
      await flyHome(); await settle();
      const at = await page.evaluate(() => { const w = __atlas.world, i = __atlas.model.index.get('G000057'), p = w.worldPosition(i), o = w.origin(), r = document.querySelector('#map').getBoundingClientRect(); return { x: r.left + o.x + p.x * o.z, y: r.top + o.y + p.y * o.z }; });
      const before = (await stored(page)).length;
      await page.mouse.click(at.x, at.y);
      await page.waitForFunction(() => __atlas.world.selected >= 0);
      await page.waitForTimeout(150);
      assert.equal((await stored(page)).length, before, 'a click on a concept left ink');
      assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector('#panelContent p')).userSelect), 'none', 'Browse text selects');
      await page.keyboard.press('Control+z'); // nothing from the click to undo
      await page.keyboard.press('Control+Shift+z');
    }

    // Done: the pen is the map's again, and holding it on empty ground still opens quick find.
    await page.locator('.map-tools .note-tool').tap();
    assert(await page.locator('.ink-map-bar').isHidden());
    assert((await inked(page)).n > 0, 'notes stay visible outside writing');
    await flyHome(); await settle();
    const spot = await page.evaluate(() => {
      const w = __atlas.world, map = document.getElementById('map'), r = map.getBoundingClientRect();
      const pts = __atlas.model.nodes.map((n, i) => w.position(i));
      for (let y = 150; y < r.height - 150; y += 9) for (let x = 100; x < r.width - 150; x += 9)
        if (document.elementFromPoint(r.left + x, r.top + y) === map && pts.every(p => Math.hypot(p.x - x, p.y - y) > 30) &&
            [...w.state.labelRects].every(l => x < l.x0 - 8 || x > l.x1 + 8 || y < l.y0 - 8 || y > l.y1 + 8)) return { x: r.left + x, y: r.top + y };
    });
    await pen('down', spot.x, spot.y);
    await page.locator('.quick').waitFor({ timeout: 2000 });
    await pen('up', spot.x, spot.y);
    await page.keyboard.press('Escape');
    assert.equal((await stored(page)).length, 6, 'nothing is written outside writing');

    // Saved notes come back after a reload, without opening the tools.
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.model);
    await page.locator('.ink-map:not([hidden])').waitFor({ state: 'attached' });
    assert((await inked(page)).n > 0);

    // Backups carry map notes; clearing every diagram's ink leaves them; clearing map notes can be undone.
    await page.locator('.map-tools .note-tool').tap();
    await page.locator('.ink-map-bar .ink-tools:not([inert])').waitFor();
    await tool('Ink options').tap();
    const [download] = await Promise.all([page.waitForEvent('download'), tool('Export all annotations').tap()]);
    const backup = require('node:fs').readFileSync(await download.path(), 'utf8');
    assert.equal(JSON.parse(backup).strokes.length, 6);
    await tool('Ink options').tap();
    await tool('Clear ink…').tap();
    await tool('Map notes').tap(); await settle();
    assert.equal((await stored(page)).length, 0);
    await page.locator('.ink-map-bar input[type=file]').setInputFiles({ name: 'notes.json', mimeType: 'application/json', buffer: Buffer.from(backup) });
    await page.waitForFunction(() => document.querySelector('.ink-map-bar .ink-status').textContent === '6 strokes added.');
    assert.equal((await stored(page)).length, 6);
    assert.deepEqual(errors, []);

    // PC: every press raises a window one step. The tool bar and Done stay above it however often that happens.
    const pc = await browser.newPage({ viewport: { width: 1400, height: 850 }, reducedMotion: 'reduce' });
    await backend.navigate(pc, url);
    await pc.waitForFunction(() => window.__atlas?.model);
    await pc.locator('#inspector .search-pill').click();
    await pc.locator('#search').fill('Calcite');
    await pc.locator('#inspector .list-button').first().click();
    await pc.locator('.concept-window').waitFor();
    await pc.locator('.map-tools .note-tool').click();
    await pc.locator('.ink-map-bar .ink-tools:not([inert])').waitFor();
    const covered = await pc.evaluate(() => {
      const win = document.querySelector('.concept-window');
      for (let k = 0; k < 100; k++) win.dispatchEvent(new PointerEvent('pointerdown'));
      // Stretch the window over the whole screen, so anything under it is caught.
      Object.assign(win.style, { left: '0', top: '0', right: 'auto', translate: 'none', width: '100vw', height: '100vh', maxWidth: 'none', maxHeight: 'none' });
      return [...document.querySelectorAll('.ink-map-bar .ink-tools button, .map-tools .note-tool.writing')].filter(el => {
        if (!el.getClientRects().length) return false; // a control of another tool is not on screen
        const r = el.getBoundingClientRect(), top = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
        return !el.contains(top);
      }).map(el => el.getAttribute('aria-label') || el.title || el.textContent);
    });
    assert.deepEqual(covered, [], 'a raised window covers no pen control');
    await pc.close();

    // Phone: the tools sit above the sheet and fit the screen.
    const phone = await browser.newPage({ viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true });
    await backend.navigate(phone, url);
    await phone.waitForFunction(() => window.__atlas?.model);
    await phone.locator('.map-tools .note-tool').tap();
    await phone.locator('.ink-map-bar .ink-tools:not([inert])').waitFor();
    const done = await doneBox(phone), dock = await phone.locator('.ink-map-bar .ink-tools').boundingBox();
    assert(dock.x + dock.width <= done.x && Math.abs(dock.y + dock.height - done.y - done.height) <= 1, 'the tools share Done\'s bottom row ' + JSON.stringify({ done, dock }));
    const box = await phone.locator('.ink-map-bar .ink-tools').boundingBox(), sheet = await phone.locator('#inspector').boundingBox();
    assert(box.x >= 0 && box.x + box.width <= 390 && box.y + box.height <= sheet.y + 1, 'phone tools fit ' + JSON.stringify({ box, sheet }));
    console.log('map notes: ok');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
