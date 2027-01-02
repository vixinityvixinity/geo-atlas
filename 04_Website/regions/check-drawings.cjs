// The drawing studio: a concept opens it; marks can be painted, labelled, filled, rubbed out, moved, undone, kept on
// the device and exported. Mouse and synthetic pointers; no physical Pencil required.   node check-drawings.cjs
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;

(async () => {
  require('./src/draw-marks.js');
  const M = globalThis.TGeoMarks;
  // Drawings made with the retired river brush still open, as plain water paint with nothing added by itself.
  const old = { id: 'r', type: 'river', seed: 1, size: 38, points: [[100, 300, .5], [200, 240, .5], [300, 300, .5]] };
  assert.deepEqual([M.upgrade(old).type, M.upgrade(old).material], ['paint', 'water']);
  assert(M.render([old]).includes(M.PAINT.water.body));

  // Held still, a rough stroke becomes the clean shape it was meant to be.
  const wobbly = at => Array.from({ length: 61 }, (_, i) => at(i / 60).map((v, k) => v + 2 * Math.sin(i * (1.7 + k))));
  assert.equal(M.recognise(wobbly(t => [100 + 300 * t, 200])).kind, 'line');
  assert.equal(M.recognise(wobbly(t => [300 + 80 * Math.cos(t * 2 * Math.PI), 300 + 80 * Math.sin(t * 2 * Math.PI)])).kind, 'ellipse');
  const box = [[100, 100], [300, 100], [300, 220], [100, 220], [100, 100]];
  assert.equal(M.recognise(M.resample(box, 6)).kind, 'rect');
  assert.equal(M.recognise(wobbly(t => [100 + 300 * t, 300 + 140 * t * t * (3 - 2 * t)])).kind, 'curve');

  const browser = await chromium.launch(backend.launch);
  try {
    const context = await browser.newContext({ viewport: { width: 1180, height: 820 }, reducedMotion: 'reduce', acceptDownloads: true });
    const page = await context.newPage();
    const errors = [], requests = [];
    page.on('pageerror', e => errors.push(e.stack));
    page.on('request', r => requests.push(r.url()));
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas?.model);
    assert(!requests.some(s => s.includes('draw-') || /map-\w+\.js/.test(s)), 'no drawing assets on the map');
    await page.evaluate(() => __atlas.locate(__atlas.model.nodes.findIndex(n => n.concept?.label?.en === 'Meander')));

    const drag = async points => {
      await page.mouse.move(...points[0]);
      await page.mouse.down();
      for (const p of points.slice(1)) await page.mouse.move(...p, { steps: 4 });
      await page.mouse.up();
    };
    const press = name => page.locator('.draw-studio').getByRole('button', { name, exact: true }).click();
    const saved = async () => {
      await page.waitForTimeout(800);
      return page.evaluate(async () => (await TGeoDrawing.store.all())[0]);
    };
    await page.getByRole('button', { name: 'Draw your own' }).click();
    await page.locator('.draw-studio').waitFor();
    await press('Paint');
    await drag([[300, 420], [420, 300], [540, 420], [660, 540], [780, 420]]);
    await press('Text');
    await drag([[420, 330], [360, 220]]);
    await page.keyboard.type('Point bar <&>');
    await page.keyboard.press('Enter');
    await press('Shapes');
    await press('Arrow');
    await drag([[300, 600], [450, 600]]);
    let drawing = await saved();
    assert.deepEqual(drawing.objects.map(o => o.type), ['paint', 'label', 'shape']);
    assert.equal(drawing.title, 'Meander');
    assert(drawing.concept, 'attached to the concept');

    const tail = () => drawing.objects.find(o => o.type === 'shape').points[0];
    const before = tail();
    await press('Select');
    await drag([[340, 600], [340, 650]]);
    drawing = await saved();
    assert(tail()[1] > before[1] + 20, 'arrow moved');
    await press('Undo');
    drawing = await saved();
    assert.deepEqual(tail(), before);
    await press('Delete');
    assert.equal((await saved()).objects.length, 2);

    await press('Pen');
    await page.mouse.move(300, 250);
    await page.mouse.down();
    await page.mouse.move(700, 256, { steps: 20 });
    await page.waitForTimeout(800);
    await page.mouse.up();
    drawing = await saved();
    const straight = drawing.objects.at(-1);
    assert.equal(straight.type + ' ' + straight.kind, 'shape line');
    assert.equal(straight.points[0][1], straight.points[1][1], 'nearly level lines are made level');
    await press('Undo');

    // Rubbing across the middle of a stroke leaves the two ends; rubbing all of it removes it.
    await press('Pen');
    await drag([[300, 650], [600, 650]]);
    await press('Erase');
    await drag([[450, 620], [450, 690]]);
    drawing = await saved();
    assert.deepEqual(drawing.objects.slice(-2).map(o => o.type), ['pen', 'pen'], 'a pen line is cut in two');
    await drag([[290, 650], [610, 650]]);
    assert.deepEqual((await saved()).objects.map(o => o.type), ['paint', 'label']);
    await press('Undo');
    await press('Undo');
    await press('Undo');

    // Fill colours the area inside a box, and stays within it.
    await press('Shapes');
    await press('Box');
    await drag([[800, 560], [900, 640]]);
    await press('Fill');
    await page.mouse.click(850, 600);
    await page.waitForFunction(() => document.querySelectorAll('.ds-page image').length === 1);
    drawing = await saved();
    // The fill lies under the outline.
    const filled = drawing.objects.find(o => o.fill === true), box_ = drawing.objects.at(-1);
    assert(filled.fill && Math.abs(filled.w - (box_.points[1][0] - box_.points[0][0])) < 6, 'fill stays inside the box');
    await press('Undo');
    await press('Undo');

    // A hand-drawn ring that stops short of closing still holds its colour.
    await press('Pen');
    await drag(Array.from({ length: 25 }, (_, i) => { const a = i / 24 * (Math.PI * 2 - .12); return [900 + 50 * Math.cos(a), 600 + 50 * Math.sin(a)]; }));
    await press('Fill');
    await page.mouse.click(900, 600);
    await page.waitForFunction(() => document.querySelectorAll('.ds-page image').length === 1);
    const ring = (await saved()).objects.find(o => o.fill === true);
    assert(ring.w < 140 && ring.h < 140, `a small gap does not let the colour out: ${ring.w} x ${ring.h}`);
    await press('Undo');
    await press('Undo');

    // A white line on the paper is still a wall.
    await press('Shapes');
    await press('White ink');
    await press('Box');
    await drag([[800, 560], [900, 640]]);
    await press('Fill');
    await page.mouse.click(850, 600);
    await page.waitForFunction(() => document.querySelectorAll('.ds-page image').length === 1);
    const pale = (await saved()).objects.find(o => o.fill === true);
    assert(pale.w < 140 && pale.h < 140, `pale ink holds the colour: ${pale.w} x ${pale.h}`);
    await press('Undo');
    await press('Undo');
    await press('Shapes');
    await press('Ink ink');

    await press('Drawings and export');
    const [file] = await Promise.all([page.waitForEvent('download'), press('Export SVG')]);
    const svg = fs.readFileSync(await file.path(), 'utf8');
    assert.equal(file.suggestedFilename(), 'Meander.svg');
    assert(svg.startsWith('<svg ') && svg.includes('Point bar &lt;&amp;&gt;'), 'export holds the escaped label');

    // A map template: tap to colour, a legend that follows the colours, and colours that survive a new projection.
    await press('Drawings and export');
    await press('New drawing');
    await press('Map');
    await press('Map of World');
    const country = name => page.locator(`.draw-studio [data-area="${name}"]`).first();
    await country('Brazil').waitFor();
    const tapOn = async name => {
      // A point that is really inside the country, not just inside its bounding box.
      const at = await country(name).evaluate(node => {
        const r = node.getBoundingClientRect();
        for (let i = 1; i < 20; i++) for (let j = 1; j < 20; j++) {
          const x = r.left + r.width * i / 20, y = r.top + r.height * j / 20;
          if (document.elementFromPoint(x, y) === node) return [x, y];
        }
      });
      await page.mouse.click(...at);
    };
    // The Map tool only adds and sets up maps. Fill colours a country, as a property of the map.
    const map = async () => (await saved()).objects.find(o => o.type === 'map');
    assert.equal(await page.getByRole('button', { name: 'Red', exact: true }).count(), 0, 'no colours of its own');
    await press('Fill');
    await press('Red fill');
    await tapOn('Brazil');
    await press('Blue fill');
    await tapOn('China');
    await page.waitForTimeout(400);
    assert.deepEqual((await map()).fills, { Brazil: '#e8a99a', China: '#bcd9e8' });
    assert.equal(await page.locator('.draw-studio [data-legend]').count(), 0, 'no legend of its own');
    await press('Map');
    await press('Mercator projection');
    assert.deepEqual((await map()).fills, { Brazil: '#e8a99a', China: '#bcd9e8' }, 'colours survive the projection');
    await press('Drawings and export');
    const [mapFile] = await Promise.all([page.waitForEvent('download'), press('Export SVG')]);
    const mapSvg = fs.readFileSync(await mapFile.path(), 'utf8');
    assert(mapSvg.includes('#e8a99a') && !mapSvg.includes('data-legend') && mapSvg.includes('Natural Earth'), 'colours and source in the export');
    // The same colour again clears, and so does no fill.
    await press('Fill');
    await tapOn('China');
    await page.waitForTimeout(400);
    assert.deepEqual((await map()).fills, { Brazil: '#e8a99a' });
    await press('Red fill');
    await tapOn('China');
    await press('No fill');
    await tapOn('China');
    await page.waitForTimeout(400);
    assert.deepEqual((await map()).fills, { Brazil: '#e8a99a' });
    // A ring drawn inside a country marks off its own area; outside the ring the tap still means the country.
    const land = await country('Brazil').evaluate(n => n.getBoundingClientRect().toJSON());
    const mid = [land.x + land.width * .55, land.y + land.height * .45], span_ = Math.min(land.width, land.height) * .16;
    await press('Pen');
    await page.mouse.move(mid[0] + span_, mid[1]);
    await page.mouse.down();
    for (let i = 1; i <= 36; i++) await page.mouse.move(mid[0] + span_ * Math.cos(i / 36 * 2 * Math.PI), mid[1] + span_ * Math.sin(i / 36 * 2 * Math.PI));
    await page.mouse.up();
    await press('Fill');
    await press('Green fill');
    const count_ = async () => (await saved()).objects.filter(o => o.type === 'image' && o.fill).length;
    await page.mouse.click(...mid);
    await page.waitForTimeout(700);
    assert.equal(await count_(), 1, 'the drawn area is filled');
    assert.deepEqual((await map()).fills, { Brazil: '#e8a99a' }, 'not the country');
    await page.mouse.click(mid[0] - span_ * 1.6, mid[1]);
    await page.waitForTimeout(700);
    assert.deepEqual((await map()).fills, { Brazil: '#cfe0b4' }, 'beside the ring the country is filled');
    await page.mouse.click(...mid);
    await page.waitForTimeout(700);
    assert.equal(await count_(), 0, 'the same colour again clears the drawn area');
    // A map from before keeps the legend it had, and new colours are not added to it.
    const olderId = await page.evaluate(async () => {
      const store = TGeoDrawing.store;
      const d = (await store.all())[0];
      const m = d.objects.find(o => o.type === 'map');
      delete m.plain; m.fills = { Brazil: 'red' }; m.names = { red: 'Emerging <&>' };
      await store.put({ ...d, id: 'oldmap', title: 'Older map', updated: Date.now() + 1000 });
      return 'oldmap';
    });
    await press('Drawings and export');
    await page.locator('.ds-saved button', { hasText: 'Older map' }).click();
    await country('Brazil').waitFor();
    assert.equal(await page.locator('.draw-studio [data-legend="red"]').count(), 1, 'the old legend still shows');
    await press('Fill');
    await press('Blue fill');
    await tapOn('China');
    await page.waitForTimeout(700);
    assert.equal(await page.locator('.draw-studio [data-legend]').count(), 1, 'and gains nothing');
    await press('Map');
    // A second map goes beside the first, with its own colours and legend.
    await press('Add another map');
    await press('Map of Thailand');
    await country('Chiang Mai').waitFor();
    const maps = (await saved()).objects.filter(o => o.type === 'map');
    assert.deepEqual(maps.map(o => o.template), ['world', 'thailand']);
    assert(maps[1].points[0][0] > maps[0].points[0][0] + 300, 'beside, not on top');
    assert.deepEqual(maps[1].fills, {});
    // The active map can be deleted with the key, and comes back with Undo.
    const count = async () => (await saved()).objects.filter(o => o.type === 'map').length;
    await page.keyboard.press('Delete');
    assert.equal(await count(), 1);
    await press('Undo');
    assert.equal(await count(), 2);
    await page.keyboard.press('Delete');
    assert.equal(await count(), 1);
    await press('Undo');
    await press('Scale bar');
    await page.locator('.draw-studio').getByText(/km at \d+°N/).waitFor();

    // There is no Insert tool, but graphs, keys and symbols drawn with it still open, move and delete.
    assert.equal(await page.locator('.draw-studio [data-tool="insert"]').count(), 0);
    await page.evaluate(() => TGeoDrawing.store.put({ id: 'older', title: 'Older', concept: __atlas.model.nodes.find(n => n.concept?.label?.en === 'Meander').concept.id,
      width: 1100, height: 760, updated: Date.now(), objects: [
        { id: 'c', type: 'climate', title: 'Bangkok', temp: Array(12).fill(28), rain: Array(12).fill(100), w: 400, h: 300, points: [[60, 80]] },
        { id: 'p', type: 'pyramid', title: 'Town', male: [8, 7], female: [8, 6], band: 5, unit: '%', w: 400, h: 300, points: [[600, 80]] },
        { id: 'v', type: 'symbol', kind: 'volcano', size: 34, points: [[200, 500]] },
        { id: 'k', type: 'key', kinds: ['volcano'], names: {}, points: [[60, 560]] }] }));
    await press('Drawings and export');
    await page.locator('.ds-saved button', { hasText: 'Older' }).click();
    for (const id of ['c', 'p', 'v', 'k']) await page.locator(`.ds-page [data-id="${id}"]`).waitFor();
    await press('Select');
    await page.locator('.ds-page [data-id="p"]').click();
    await press('Delete');
    assert.deepEqual((await saved()).objects.map(o => o.id), ['c', 'v', 'k']);
    // Select and resize without changing tools first: a tap in Shapes picks a thing up, and each side or corner
    // moves while the opposite one stays.
    const fresh = async () => { await press('Drawings and export'); await press('New drawing'); };
    const frame = () => page.locator('.ds-selection rect').evaluate(n => { const r = n.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); });
    const grip = id => page.locator(`.ds-selection [data-handle="${id}"]`).evaluate(n => { const r = n.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
    const pull = async (id, dx, dy) => { const [x, y] = await grip(id), before = await frame(); await drag([[x, y], [x + dx, y + dy]]); return (await frame()).map((v, i) => v - before[i]); };
    const tool = () => page.locator('.draw-studio').getAttribute('data-tool');
    await fresh();
    await press('Shapes');
    await press('Box');
    await drag([[500, 300], [640, 420]]);
    await page.mouse.click(500, 360);
    assert.equal(await tool(), 'select');
    for (const [id, dx, dy, edges] of [['n', 0, -20, [0, -20, 0, 0]], ['s', 0, 20, [0, 0, 0, 20]], ['e', 20, 0, [0, 0, 20, 0]],
      ['w', -20, 0, [-20, 0, 0, 0]], ['nw', -20, -20, [-20, -20, 0, 0]], ['se', 20, 20, [0, 0, 20, 20]]]) {
      (await pull(id, dx, dy)).forEach((v, i) => assert(Math.abs(v - edges[i]) <= 1, `box ${id}`));
    }
    // Several at once: drag round them, then move, copy and delete them together.
    await fresh();
    await press('Shapes');
    await press('Box');
    await drag([[300, 300], [420, 420]]);
    await drag([[480, 300], [540, 360]]);
    await press('Select');
    const xs = async () => (await saved()).objects.map(o => Math.round(o.points[0][0]));
    const chosen = () => page.locator('.ds-selection circle').count();
    await drag([[250, 250], [600, 460]]);
    await page.locator('.ds-options').getByText('2 selected').waitFor();
    const start = await xs();
    await drag([[330, 330], [380, 330]]);
    const after = await xs();
    assert(after[0] > start[0] + 40 && after[0] - start[0] === after[1] - start[1], 'moved together');
    await press('Duplicate');
    assert.equal((await saved()).objects.length, 4);
    await press('Delete');
    assert.equal((await saved()).objects.length, 2);

    // Selecting is forgiving: choosing Select takes what was just drawn, a tap nearby is enough, a box that only
    // touches things takes them, and the nearer of two close things wins.
    await fresh();
    await press('Shapes');
    await press('Box');
    await drag([[300, 300], [420, 420]]);
    await press('Straight line');
    await drag([[440, 300], [440, 420]]);
    await press('Select');
    await page.locator('.ds-selection circle[data-handle="1"]').waitFor({ state: 'attached' });
    const ids = async () => (await saved()).objects.map(o => o.id);
    const marked = async () => page.locator('.ds-selection circle').count();
    await page.mouse.click(800, 200);
    assert.equal(await marked(), 0);
    await page.mouse.click(360, 360);
    assert.equal(await marked(), 8, 'anywhere inside an empty box picks it');
    await page.mouse.click(800, 200);
    await page.mouse.click(449, 360);
    assert.equal(await marked(), 2, 'near the line picks the line, not the box beside it');
    await page.mouse.click(800, 200);
    await page.mouse.click(426, 360);
    assert.equal(await marked(), 8, 'and near the box edge picks the box');
    await page.mouse.click(800, 200);
    await page.mouse.move(250, 250);
    await page.mouse.down();
    await page.mouse.move(450, 330, { steps: 4 });
    assert(await page.locator('.ds-selection rect').count() >= 3, 'outlined while dragging');
    await page.mouse.up();
    await page.locator('.ds-options').getByText('2 selected').waitFor();
    assert.equal((await ids()).length, 2);

    // Fingers move and zoom the page while the Pencil or a finger holds something: tool and selection stay.
    const touch = await context.newCDPSession(page);
    const fingers = (type, at) => touch.send('Input.dispatchTouchEvent', { type, touchPoints: at.map(([x, y, id]) => ({ x, y, id })) });
    const pencil = (type, x, y) => touch.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1, pointerType: 'pen' });
    const picked = async () => [await tool(), await chosen() > 0];
    const pinch = async () => {
      await fingers('touchStart', [[800, 200, 1]]);
      await fingers('touchStart', [[800, 200, 1], [900, 300, 2]]);
      await fingers('touchMove', [[780, 180, 1], [920, 320, 2]]);
    };
    const edge = async () => page.locator('.ds-page [data-id] rect').first().evaluate(n => { const r = n.getBoundingClientRect(); return [r.left + 1, r.top + r.height / 4]; });
    await press('Fit to screen');
    let [ex, ey] = await edge();
    await pencil('mousePressed', ex, ey);
    const still = JSON.stringify(await xs());
    await pinch();
    await fingers('touchEnd', []);
    await pencil('mouseReleased', ex, ey);
    assert.equal(JSON.stringify(await xs()), still, 'zooming round a still Pencil moves nothing');
    assert.deepEqual(await picked(), ['select', true]);
    await press('Fit to screen');
    [ex, ey] = await edge();
    const was = await xs();
    await pencil('mousePressed', ex, ey);
    await pencil('mouseMoved', ex + 30, ey);
    await pinch();
    await pencil('mouseMoved', ex + 60, ey);
    await fingers('touchEnd', []);
    await pencil('mouseMoved', ex + 60, ey);
    await page.waitForTimeout(100);
    const [hx] = await edge();
    assert(Math.abs(hx - (ex + 60)) < 12, `the held box stays under the Pencil: ${hx} and ${ex + 60}`);
    await pencil('mouseReleased', ex + 60, ey);
    assert((await xs()).some((x, i) => x !== was[i]), 'the drag carried on');
    assert.deepEqual(await picked(), ['select', true]);
    // Once a Pencil is in use a finger only moves the page.
    const kept = JSON.stringify(await xs());
    [ex, ey] = await edge();
    await fingers('touchStart', [[ex, ey, 1]]);
    await fingers('touchMove', [[ex + 50, ey + 20, 1]]);
    await fingers('touchEnd', []);
    assert.equal(JSON.stringify(await xs()), kept);
    assert.deepEqual(await picked(), ['select', true]);
    await press('Fit to screen');
    await page.mouse.click(800, 200);
    assert.deepEqual(await picked(), ['select', false]);
    // A circle stays a circle from a corner.
    await fresh();
    await press('Shapes');
    await press('Circle from its centre');
    await drag([[500, 400], [560, 400]]);
    await page.mouse.click(440, 400);
    await pull('se', 30, 30);
    const [c, r] = (await saved()).objects[0].points;
    assert(Math.abs((r[0] - c[0]) - (r[1] - c[1])) < .01, 'circle stays round');

    // Pressing and holding picks a thing up with the other tools.
    await press('Pen');
    await drag([[700, 600], [850, 640]]);
    await press('Shapes');
    await page.mouse.move(700, 600);
    await page.mouse.down();
    await page.waitForTimeout(800);
    await page.mouse.move(700, 560, { steps: 4 });
    await page.mouse.up();
    assert.equal(await tool(), 'select');
    assert.equal((await saved()).objects.length, 2, 'moved, not drawn');

    // Handwriting: quick separate strokes and dots, each one kept, with a palm resting. Lifts that go missing or are
    // cancelled do not stop the next stroke, and holding still beside earlier ink does not switch tools.
    await fresh();
    await press('Pen');
    const nib = await context.newCDPSession(page);
    const nibAt = (type, x, y) => nib.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1, pointerType: 'pen', force: .5 });
    await nib.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 900, y: 650, id: 9, radiusX: 40, radiusY: 40 }] });
    for (let i = 0; i < 12; i++) {
      await nibAt('mousePressed', 300 + i * 14, 300);
      if (i % 3) await nibAt('mouseMoved', 308 + i * 14, 318);
      await nibAt('mouseReleased', i % 3 ? 308 + i * 14 : 300 + i * 14, i % 3 ? 318 : 300);
      await page.waitForTimeout(60);
    }
    await nib.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    assert.equal((await saved()).objects.length, 12);
    const send = (type, x, id) => page.evaluate(([type, x, id]) => document.querySelector('.ds-stage').dispatchEvent(
      new PointerEvent(type, { pointerId: id, pointerType: 'pen', clientX: x, clientY: 420, buttons: 1, pressure: .5, bubbles: true })), [type, x, id]);
    for (const [type, x, id] of [['pointerdown', 300, 51], ['pointermove', 330, 51], ['pointerdown', 380, 52], ['pointermove', 410, 52], ['pointercancel', 410, 52],
      ['pointerdown', 450, 53], ['pointermove', 480, 53], ['pointerup', 480, 53]]) await send(type, x, id);
    assert.equal((await saved()).objects.length, 15, 'no stroke lost');
    await nibAt('mousePressed', 300, 300);
    await page.waitForTimeout(800);
    await nibAt('mouseReleased', 300, 300);
    assert.equal(await tool(), 'pen');
    assert.equal((await saved()).objects.length, 16);
    assert(await page.evaluate(() => {
      const touch = new Touch({ identifier: 1, target: document.querySelector('.ds-stage'), clientX: 1, clientY: 1 });
      Object.defineProperty(touch, 'touchType', { value: 'stylus' });
      const e = new TouchEvent('touchstart', { changedTouches: [], bubbles: true, cancelable: true });
      Object.defineProperty(e, 'changedTouches', { value: [touch] });
      document.querySelector('.ds-stage').dispatchEvent(e);
      return e.defaultPrevented;
    }), 'Scribble is kept off the Pencil');

    // The brush starts plain; textured brushes are picked, and the reader can save one.
    await press('Paint');
    await drag([[200, 500], [300, 500]]);
    await press('Brushes');
    await press('Sand');
    await press('Paint #e07a5f');
    await press('Brushes');
    await press('Save this brush');
    await press('Brushes');
    await drag([[200, 560], [300, 560]]);
    const strokes = (await saved()).objects.filter(o => o.type === 'paint');
    assert.deepEqual(strokes.map(o => [o.material, o.colour]), [['colour', '#e07a5f'], ['sand', '#e07a5f']]);
    assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem('tgeo.brushes'))[0].name), 'My brush 1');

    // One sweep takes ink, shapes and words together, and so does Clear all.
    await fresh();
    await press('Pen');
    await drag([[300, 300], [300, 360]]);
    await press('Shapes');
    await press('Box');
    await drag([[420, 300], [480, 360]]);
    await press('Text');
    await page.mouse.click(600, 330);
    await page.keyboard.type('word');
    await page.keyboard.press('Enter');
    assert.equal((await saved()).objects.length, 3);
    await press('Erase');
    await press('Remove whole things');
    await page.mouse.move(250, 330);
    await page.mouse.down();
    await page.mouse.move(700, 330); // one fast movement
    await page.mouse.up();
    assert.equal((await saved()).objects.length, 0, 'everything under a quick sweep goes');
    await press('Undo');
    await press('Clear the whole drawing');
    assert.equal((await saved()).objects.length, 0);
    await press('Undo');
    assert.equal((await saved()).objects.length, 3);

    // Writing is kept as written: every point of a small zigzag word, its dot and its bar.
    await fresh();
    await press('Rub out part').catch(() => {});
    await press('Pen');
    const word = Array.from({ length: 41 }, (_, i) => [300 + i * 3, 300 + (i % 4 < 2 ? i % 4 : 4 - i % 4) * 9]);
    await page.mouse.move(...word[0]);
    await page.mouse.down();
    for (const q of word) await page.mouse.move(...q);
    await page.waitForTimeout(900);
    await page.mouse.up();
    await drag([[330, 280], [336, 280]]);
    await page.mouse.click(360, 270);
    const written = (await saved()).objects;
    assert.deepEqual(written.map(o => o.type), ['pen', 'pen', 'pen'], 'holding still does not turn writing into a curve');
    const ys = written[0].points.map(q => q[1]), view = await page.locator('.ds-page').evaluate(n => new DOMMatrix(n.style.transform).a);
    assert(written[0].points.length >= 38 && (Math.max(...ys) - Math.min(...ys)) * view > 13, 'the zigzag keeps its height');
    assert(written[1].points.length > 1, 'a short bar is a bar, not a dot');

    // A sweep that starts on bare map takes the map and what lies on it; one that starts on ink leaves the map.
    await fresh();
    await press('Map');
    await press('Map of World');
    await country('Brazil').waitFor();
    await tapOn('Brazil');
    await press('Pen');
    await drag([[200, 400], [600, 400]]);
    await press('Erase');
    const cuts = async () => (await saved()).objects.map(o => o.type + ' ' + (o.cuts?.length || 0));
    await drag([[400, 400], [400, 470]]);
    assert.deepEqual(await cuts(), ['map 0', 'pen 0', 'pen 0']);
    await drag([[650, 300], [700, 300]]);
    assert.deepEqual(await cuts(), ['map 1', 'pen 0', 'pen 0']);
    const spot = await country('Brazil').evaluate(n => n.getBoundingClientRect().toJSON());
    await press('Wide');
    await page.mouse.move(spot.x - 5, spot.y - 5);
    await page.mouse.down();
    for (let y = spot.y - 5; y <= spot.bottom + 10; y += 20) {
      await page.mouse.move(spot.x - 5, y);
      await page.mouse.move(spot.right + 5, y, { steps: 10 });
    }
    await page.mouse.up();
    assert.deepEqual((await map()).fills, {}, 'a country rubbed away leaves the legend');
    const holes = (await map()).cuts.length;
    await press('Map');
    await press('Mercator projection');
    assert.equal((await map()).cuts.length, holes, 'holes are carried to the new projection');
    await press('Erase');
    await press('Remove whole things');
    await page.mouse.click(420, 300);
    assert.equal((await saved()).objects.length, 3, 'a click keeps the map');
    await drag([[420, 300], [480, 300]]);
    assert.deepEqual((await saved()).objects.map(o => o.type), ['pen', 'pen'], 'a sweep takes it');
    await press('Undo');

    // Tracing: faint, underneath and locked until unlocked.
    await press('Map');
    await press('Trace');
    assert.equal(await tool(), 'pen');
    await drag([[300, 250], [500, 260]]);
    await press('Erase');
    await press('Rub out part');
    const held = (await map()).cuts.length;
    await drag([[650, 250], [720, 250]]);
    assert.equal((await map()).cuts.length, held, 'the eraser leaves a traced map alone');
    await press('Select');
    await page.mouse.click(420, 300);
    assert.equal(await page.locator('.ds-selection circle').count(), 0, 'locked');
    assert(!(await page.evaluate(async () => TGeoMarks.toSVG((await TGeoDrawing.store.all())[0]))).includes('data-area'), 'left out of the export');
    await press('Tracing · Unlock');
    assert.equal((await map()).trace, false);
    assert(await page.locator('.ds-selection circle').count(), 'selected after unlocking');

    await press('Done');
    await page.locator('.draw-studio').waitFor({ state: 'detached' });
    await page.locator('.own-drawing').first().waitFor();
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.model);
    await page.evaluate(() => __atlas.locate(__atlas.model.nodes.findIndex(n => n.concept?.label?.en === 'Meander')));
    await page.locator('.own-drawing').nth(2).waitFor();
    await page.locator('.own-drawing').last().click();
    await page.locator('.draw-studio').waitFor();
    await page.waitForTimeout(800);
    assert.deepEqual(await page.locator('.draw-studio [data-id]').evaluateAll(ns => new Set(ns.map(n => n.dataset.id)).size), 2, 'still there after a reload');
    assert.deepEqual(errors, []);
    console.log('drawings ok');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
