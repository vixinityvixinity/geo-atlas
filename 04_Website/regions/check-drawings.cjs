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
    assert(!requests.some(s => s.includes('draw-')), 'no drawing assets on the map');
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
    const filled = drawing.objects.at(-1), box_ = drawing.objects.at(-2);
    assert(filled.fill && Math.abs(filled.w - (box_.points[1][0] - box_.points[0][0])) < 6, 'fill stays inside the box');
    await press('Undo');
    await press('Undo');

    await press('Drawings and export');
    const [file] = await Promise.all([page.waitForEvent('download'), press('Export SVG')]);
    const svg = fs.readFileSync(await file.path(), 'utf8');
    assert.equal(file.suggestedFilename(), 'Meander.svg');
    assert(svg.startsWith('<svg ') && svg.includes('Point bar &lt;&amp;&gt;'), 'export holds the escaped label');

    await press('Done');
    await page.locator('.draw-studio').waitFor({ state: 'detached' });
    await page.locator('.own-drawing').first().waitFor();
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.model);
    await page.evaluate(() => __atlas.locate(__atlas.model.nodes.findIndex(n => n.concept?.label?.en === 'Meander')));
    await page.locator('.own-drawing').first().click();
    await page.locator('.draw-studio').waitFor();
    assert.equal((await saved()).objects.length, 2, 'still there after a reload');
    assert.deepEqual(errors, []);
    console.log('drawings ok');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
