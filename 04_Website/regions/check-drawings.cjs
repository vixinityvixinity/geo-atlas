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
    page.on('pageerror', e => errors.push(e.message));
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
    await press('Move');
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
    assert.equal(drawing.objects.at(-1).type, 'pen');
    assert.equal(drawing.objects.at(-1).cuts.length, 1);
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
    await tapOn('Brazil');
    await page.getByRole('button', { name: 'Name this colour' }).waitFor();
    await press('Blue');
    await tapOn('China');
    const map = async () => (await saved()).objects.find(o => o.type === 'map');
    assert.deepEqual((await map()).fills, { Brazil: 'red', China: 'blue' });
    await page.locator('.draw-studio [data-legend="red"]').click();
    await page.keyboard.type('Emerging <&>');
    await page.keyboard.press('Enter');
    await press('Mercator projection');
    let shown = await map();
    assert.equal(shown.projection, 'mercator');
    assert.deepEqual(shown.fills, { Brazil: 'red', China: 'blue' }, 'colours survive the projection');
    assert.deepEqual(shown.names, { red: 'Emerging <&>' });
    await press('Drawings and export');
    const [mapFile] = await Promise.all([page.waitForEvent('download'), press('Export SVG')]);
    const mapSvg = fs.readFileSync(await mapFile.path(), 'utf8');
    assert(mapSvg.includes('Emerging &lt;&amp;&gt;') && mapSvg.includes('Group 2') && mapSvg.includes('Natural Earth'), 'legend and source in the export');
    await press('Clear a country’s colour');
    await tapOn('China');
    assert.deepEqual((await map()).fills, { Brazil: 'red' });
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

    // Geography pieces: typed numbers make the graphs, a key lists the symbols, a flow arrow keeps its width.
    await press('Drawings and export');
    await press('New drawing');
    await press('Insert');
    await press('Climate graph');
    await page.getByRole('textbox', { name: /^Temperature/ }).fill('26 28 29');
    await press('Draw it');
    await page.locator('.ds-form [role="alert"]').getByText(/12 numbers/).waitFor();
    await page.getByRole('textbox', { name: /^Temperature/ }).fill('26 28 29 30 30 29 29 29 28 28 27 26');
    await page.getByRole('textbox', { name: /^Rainfall/ }).fill('9,29,29,65,220,149,155,196,344,242,48,10');
    await press('Draw it');
    await press('Insert');
    await press('Population pyramid');
    await page.getByRole('textbox', { name: /^Male/ }).fill('8 7 6 4');
    await page.getByRole('textbox', { name: /^Female/ }).fill('8 7 6 5');
    await press('Draw it');
    await press('Insert');
    await press('Volcano');
    await page.mouse.click(200, 300);
    await press('Key');
    await press('Shapes');
    await press('Flow arrow: its width shows how much');
    await press('Wide');
    await drag([[200, 500], [300, 470], [420, 520]]);
    const pieces = (await saved()).objects;
    assert.deepEqual(pieces.map(o => o.type), ['climate', 'pyramid', 'symbol', 'key', 'flow']);
    assert.deepEqual(pieces[0].rain.slice(0, 2), [9, 29]);
    assert.deepEqual(pieces[3].kinds, ['volcano']);
    assert.equal(pieces[4].size, 28);
    await page.screenshot({ path: path.join(require('node:os').tmpdir(), 'drawing-pieces.png') });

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
    // Moving or zooming the page keeps the tool and the selection; a tap on empty paper lets go.
    const picked = async () => [await tool(), await page.locator('.ds-selection rect').count()];
    await drag([[800, 200], [760, 240]]);
    await page.mouse.wheel(0, -60);
    await page.keyboard.down('Control');
    await page.mouse.wheel(0, -60);
    await page.keyboard.up('Control');
    const touch = await context.newCDPSession(page);
    const fingers = (type, at) => touch.send('Input.dispatchTouchEvent', { type, touchPoints: at.map(([x, y], id) => ({ x, y, id })) });
    await fingers('touchStart', [[800, 200]]);
    await fingers('touchStart', [[800, 200], [900, 300]]);
    await fingers('touchMove', [[780, 180], [920, 320]]);
    await fingers('touchEnd', []);
    assert.deepEqual(await picked(), ['select', 1]);
    await press('Fit to screen');
    await page.mouse.click(800, 200);
    assert.deepEqual(await picked(), ['select', 0]);
    // A circle stays a circle from a corner.
    await fresh();
    await press('Shapes');
    await press('Circle from its centre');
    await drag([[500, 400], [560, 400]]);
    await page.mouse.click(440, 400);
    await pull('se', 30, 30);
    const [c, r] = (await saved()).objects[0].points;
    assert(Math.abs((r[0] - c[0]) - (r[1] - c[1])) < .01, 'circle stays round');

    // Pressing and holding picks a thing up with any tool.
    await press('Pen');
    await drag([[700, 600], [850, 640]]);
    await page.mouse.move(700, 600);
    await page.mouse.down();
    await page.waitForTimeout(800);
    await page.mouse.move(700, 560, { steps: 4 });
    await page.mouse.up();
    assert.equal(await tool(), 'select');
    assert.equal((await saved()).objects.length, 2, 'moved, not drawn');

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

    // The eraser keeps to what it starts on; a map goes whole only on a second tap.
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
    assert.deepEqual(await cuts(), ['map 0', 'pen 1']);
    await drag([[650, 300], [700, 300]]);
    assert.deepEqual(await cuts(), ['map 1', 'pen 1']);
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
    assert.equal((await saved()).objects.length, 2, 'one tap keeps the map');
    await page.mouse.click(420, 300);
    assert.deepEqual((await saved()).objects.map(o => o.type), ['pen']);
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
    await press('Move');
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
