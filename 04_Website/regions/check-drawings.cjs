// The drawing studio: a concept opens it, a river gets its banks by itself, marks can be labelled, moved, undone,
// kept on the device and exported. Mouse and synthetic pointers; no physical Pencil required.   node check-drawings.cjs
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;

(async () => {
  // Which side of a bend is which, on the marks alone: a river flowing east that bows north has its outer bank north.
  require('./src/draw-marks.js');
  const M = globalThis.TGeoMarks;
  const arc = Array.from({ length: 20 }, (_, i) => [100 + i * 12, 300 - 80 * Math.sin(Math.PI * i / 19), .5]);
  const river = { id: 'r', type: 'river', seed: 1, size: 38, points: M.controls(arc, 23) };
  const sides = M.bends(river).map(b => b.side);
  assert(sides.length && sides.every(s => s === 1), 'cut bank is on the left (north) bank: ' + sides);
  const reversed = { ...river, points: river.points.slice().reverse() };
  assert(M.bends(reversed).every(s => s.side === -1), 'the same bend seen downstream the other way');
  assert.equal(M.bends({ ...river, points: [[100, 300], [200, 300], [300, 300]] }).length, 0, 'a straight reach has no bars');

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
    await drag([[300, 420], [420, 300], [540, 420], [660, 540], [780, 420]]);
    await press('Label');
    await drag([[420, 330], [360, 220]]);
    await page.keyboard.type('Point bar <&>');
    await page.keyboard.press('Enter');
    await press('Line');
    await press('Arrow');
    await drag([[300, 600], [450, 600]]);
    let drawing = await saved();
    assert.deepEqual(drawing.objects.map(o => o.type), ['river', 'label', 'shape']);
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
    await press('Change the map');
    await press('Map of Thailand');
    await country('Chiang Mai').waitFor();
    assert.deepEqual((await map()).fills, { Brazil: 'red' }, 'colours are kept when the map changes');

    await press('Done');
    await page.locator('.draw-studio').waitFor({ state: 'detached' });
    await page.locator('.own-drawing').first().waitFor();
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.model);
    await page.evaluate(() => __atlas.locate(__atlas.model.nodes.findIndex(n => n.concept?.label?.en === 'Meander')));
    await page.locator('.own-drawing').nth(1).waitFor();
    await page.locator('.own-drawing').last().click();
    await page.locator('.draw-studio').waitFor();
    await page.waitForTimeout(800);
    assert.deepEqual(await page.locator('.draw-studio [data-id]').evaluateAll(ns => new Set(ns.map(n => n.dataset.id)).size), 2, 'still there after a reload');
    assert.deepEqual(errors, []);
    console.log('drawings ok');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
