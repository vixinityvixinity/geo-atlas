// One pen for the map and the diagrams: ink lands where the pen is, on the diagram itself. Synthetic pen and real
// (CDP) touches; no physical Pencil required.   node check-annotations.cjs
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;
const portrait = { width: 820, height: 1180 }, landscape = { width: 1180, height: 820 };

const stored = page => page.evaluate(() => new Promise((resolve, reject) => {
  const open = indexedDB.open('tgeo-annotations');
  open.onerror = () => reject(open.error);
  open.onsuccess = () => {
    const get = open.result.transaction('strokes').objectStore('strokes').getAll();
    get.onsuccess = () => { open.result.close(); resolve(get.result.sort((a, b) => a.createdAt - b.createdAt)); };
  };
}));

// The concept box now links to diagrams on the map; the figures it used to hold are switched on here to keep covering them.
const boxFigures = context => context.addInitScript(() => localStorage.setItem('tgeo.panel-figures', '1')).then(() => context);
(async () => {
  const browser = await chromium.launch(backend.launch);
  try {
    const context = await boxFigures(await browser.newContext({ viewport: portrait, hasTouch: true, reducedMotion: 'reduce' }));
    const page = await context.newPage();
    const errors = [], requests = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => requests.push(r.url()));
    const cdp = await context.newCDPSession(page);
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas?.model);
    assert(!requests.some(s => s.includes('annotations.')), 'no ink assets on the map');

    const pen = (type, x, y) => cdp.send('Input.dispatchMouseEvent', {
      type: { down: 'mousePressed', move: 'mouseMoved', up: 'mouseReleased' }[type], x, y, button: 'left',
      buttons: type === 'up' ? 0 : 1, pointerType: 'pen', force: type === 'up' ? 0 : .6, clickCount: 1 });
    const stroke = async (x0, y0, x1, y1) => {
      await pen('down', x0, y0);
      for (let k = 1; k <= 6; k++) await pen('move', x0 + (x1 - x0) * k / 6, y0 + (y1 - y0) * k / 6);
      await pen('up', x1, y1);
      await page.waitForTimeout(80);
    };
    const touch = (type, pts, radius = 1) => cdp.send('Input.dispatchTouchEvent',
      { type, touchPoints: pts.map(([x, y, id = 1]) => ({ x, y, id, radiusX: radius, radiusY: radius })) });
    const bar = page.locator('.ink-map-bar');
    const tool = name => bar.getByRole('button', { name, exact: true });
    const writing = () => bar.locator('.ink-tools:not([inert])').waitFor();

    // The sheet at full height carries its own pen.
    await page.evaluate(() => __atlas.locate('G003546'));
    const inline = page.locator('#panelContent .diagram.inline').first();
    const view = inline.locator('.zoom-view');
    await view.locator('.ink-overlay').waitFor({ state: 'attached' });
    assert.equal(await page.locator('.ink-open').count(), 0, 'no per-diagram Annotate button');
    await page.waitForTimeout(600);
    const handle = await page.locator('#sheetToggle').boundingBox();
    const hx = handle.x + handle.width / 2, hy = handle.y + 20;
    await touch('touchStart', [[hx, hy]]);
    for (let k = 1; k <= 8; k++) await touch('touchMove', [[hx, hy - (hy - 60) * k / 8]]);
    await touch('touchEnd', []);
    await page.locator('.workspace.sheet-full').waitFor();
    await page.waitForTimeout(300);
    // Headless Chromium can drop the first tap's click after synthetic touches; spend it on the grip.
    await page.touchscreen.tap(410, 30);
    const launch = page.locator('.note-tool.in-sheet');
    await launch.tap();
    await writing();
    const show = async () => { await view.evaluate(el => el.scrollIntoView({ block: 'start' })); await page.waitForTimeout(100); return view.boundingBox(); };
    let box = await show();
    const at = (fx, fy) => [box.x + box.width * fx, box.y + box.height * fy];
    // Every button of the bar is a full target on screen.
    assert(await bar.evaluate(el => [...el.querySelectorAll('button')].every(btn => {
      const r = btn.getBoundingClientRect();
      return !r.width || (r.width >= 44 && r.height >= 44 && r.x >= 0 && r.right <= innerWidth && r.bottom <= innerHeight);
    })), 'tool bar fits');

    // The pen writes on the diagram where it is: no dialog, no scroll, no label card.
    const scroll = () => inline.evaluate(el => el.closest('.panel').scrollTop);
    const before = await scroll();
    await stroke(...at(.3, .3), ...at(.5, .35));
    let rows = await stored(page);
    assert.equal(rows.length, 1);
    assert.deepEqual(rows[0].target, { kind: 'diagram', id: 'VIS-A001' });
    assert.equal(await scroll(), before);
    assert.equal(await page.locator('dialog[open]').count(), 0);
    const drift = () => view.evaluate((v, p) => {
      const mark = v.querySelector('.ink-stroke path'), m = mark.getScreenCTM(), b = mark.getBBox();
      const dot = new DOMPoint(b.x + b.width / 2, b.y + b.height / 2).matrixTransform(m);
      const r = v.getBoundingClientRect();
      return Math.hypot(dot.x - r.left - r.width * p[0], dot.y - r.top - r.height * p[1]);
    }, [.4, .325]);
    assert(await drift() < 3, 'ink is under the pen ' + await drift());

    // Undo and redo cover the diagram; the eraser removes what it crosses.
    await tool('Undo').tap(); await page.waitForTimeout(80);
    assert.equal((await stored(page)).length, 0);
    assert.equal(await view.locator('.ink-stroke').count(), 0);
    await tool('Redo').tap(); await page.waitForTimeout(80);
    assert.equal(await view.locator('.ink-stroke').count(), 1);
    await tool('Stroke eraser').tap();
    box = await show();
    await stroke(...at(.4, .22), ...at(.4, .45));
    assert.equal((await stored(page)).length, 0, 'eraser on the diagram');
    await tool('Undo').tap(); await page.waitForTimeout(80);
    assert.equal((await stored(page)).length, 1);
    await tool('Pen').tap();
    await tool('Hide ink').tap();
    assert(await view.locator('.ink-overlay').isHidden());
    await tool('Show ink').tap();
    assert(await view.locator('.ink-overlay').isVisible());

    // A finger does not write unless asked to; two wide fingers zoom the diagram.
    box = await show();
    await touch('touchStart', [at(.5, .6)]); await touch('touchEnd', []);
    assert.equal((await stored(page)).length, 1);
    const scale = () => view.evaluate(v => v._zoom.s);
    const pinch = async () => {
      const [x, y] = at(.5, .5);
      await touch('touchStart', [[x - 30, y, 1]], 25);
      await touch('touchStart', [[x - 30, y, 1], [x + 30, y, 2]], 25);
      for (let k = 1; k <= 6; k++) await touch('touchMove', [[x - 30 - 12 * k, y, 1], [x + 30 + 12 * k, y, 2]], 25);
      await touch('touchEnd', []); await page.waitForTimeout(150);
    };
    await pinch();
    assert(await scale() > 1.3, 'wide fingers zoom the diagram');
    await view.evaluate(v => v._zoom.reset());

    // Draw with finger: one finger writes, a second one cancels that mark and pinches.
    await tool('Ink options').tap();
    await bar.getByRole('switch').check();
    await tool('Ink options').tap();
    box = await show();
    await touch('touchStart', [at(.2, .6)]);
    for (let k = 1; k <= 6; k++) await touch('touchMove', [at(.2 + .03 * k, .6)]);
    await touch('touchEnd', []); await page.waitForTimeout(100);
    assert.equal((await stored(page)).length, 2, 'finger writes');
    await pinch();
    assert(await scale() > 1.3, 'two fingers still zoom in finger mode');
    assert.equal((await stored(page)).length, 2);
    await view.evaluate(v => v._zoom.reset());
    await touch('touchStart', [at(.2, .7)]);
    for (let k = 1; k <= 6; k++) await touch('touchMove', [at(.2 + .03 * k, .7)]);
    await touch('touchEnd', []); await page.waitForTimeout(100);
    assert.equal((await stored(page)).length, 3, 'no stale finger after a pinch');
    assert.equal(await scale(), 1);

    // Leaving the pen: ink stays on the diagram and survives a reload.
    await page.locator('.note-tool.in-sheet.writing').click(); // headless can drop the first tap after synthetic touches
    assert(await bar.isHidden());
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.model);
    await page.evaluate(() => __atlas.locate('G003546'));
    await view.locator('.ink-stroke').nth(2).waitFor({ state: 'attached' });

    // Desktop-sized iPad: the floating diagram and the map share one pen and one undo.
    await page.setViewportSize(landscape);
    const dw = page.locator('.diagram-window:visible .zoom-view').first();
    await dw.locator('.ink-stroke').first().waitFor({ state: 'attached' });
    await page.locator('.map-tools .note-tool').tap();
    await writing();
    await page.waitForTimeout(200);
    box = await dw.boundingBox();
    const window0 = await page.locator('.diagram-window:visible').first().boundingBox();
    await stroke(...at(.5, .5), ...at(.7, .55));
    assert.deepEqual((await stored(page)).at(-1).target, { kind: 'diagram', id: 'VIS-A001' });
    assert.deepEqual(await page.locator('.diagram-window:visible').first().boundingBox(), window0, 'writing does not drag the window');
    await stroke(700, 620, 800, 650);
    assert.equal((await stored(page)).at(-1).target.kind, 'map');
    assert.equal((await stored(page)).length, 5);
    await tool('Undo').tap(); await tool('Undo').tap(); await page.waitForTimeout(100);
    assert.equal((await stored(page)).length, 3);
    await tool('Redo').tap(); await tool('Redo').tap(); await page.waitForTimeout(100);

    // Backup, clear (by place), import.
    await tool('Ink options').tap();
    const [download] = await Promise.all([page.waitForEvent('download'), tool('Export all annotations').tap()]);
    const backup = require('node:fs').readFileSync(await download.path(), 'utf8');
    assert.equal(JSON.parse(backup).strokes.length, 5);
    const clear = async name => { await tool('Ink options').tap(); await tool('Clear ink…').tap(); await tool(name).tap(); await page.waitForTimeout(200); };
    await clear('Diagrams on screen');
    assert.deepEqual((await stored(page)).map(s => s.target.kind), ['map']);
    assert.equal(await dw.locator('.ink-stroke').count(), 0);
    await tool('Undo').tap(); await page.waitForTimeout(100);
    assert.equal((await stored(page)).length, 5);
    await clear('Everything on this device');
    assert.equal((await stored(page)).length, 0);
    await bar.locator('input[type=file]').setInputFiles({ name: 'ink.json', mimeType: 'application/json', buffer: Buffer.from(backup) });
    await page.waitForFunction(() => document.querySelector('.ink-map-bar .ink-status').textContent === '5 strokes added.');
    await dw.locator('.ink-stroke').nth(3).waitFor({ state: 'attached' });
    assert.deepEqual(errors, []);
    console.log('One pen: map and diagram ink, undo, erase, fingers, persistence and backup passed');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
