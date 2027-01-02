// The Idea tool of the annotate bar: tap to write, drag to link, optional words, eraser, shared undo, reload, and
// that panning still works. Mouse on a computer screen and real (CDP) touches on a tablet and a phone.   node check-my-map.cjs
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;

function logic() {
  const L = require('./src/my-map.js');
  const T = require('./src/my-map-tools.js');
  const read = text => { const p = T.outline(text, () => null); return [p.ideas.size, p.rows.filter(r => r.from !== undefined).length]; };
  assert.deepEqual(read('a\nb\nc'), [3, 0]);
  assert.deepEqual(read('A causes B\nB causes C'), [3, 2]);
  assert.deepEqual(read('Rocks:\n- igneous\n- sedimentary'), [3, 2]);
  assert.deepEqual(read('Cats\n\tlegs\nDogs\n\tlegs'), [4, 2], 'the same word under two headings stays two ideas');
  const spots = T.arrange(['a', 'b', 'c', 'd'], [{ from: 'a', to: 'b' }, { from: 'b', to: 'c' }, { from: 'c', to: 'a' }]);
  assert.equal(new Set([...spots.values()].map(p => p.x + ',' + p.y)).size, 4, 'a loop and a loose idea all get their own place');
  assert.deepEqual(L.parseLine('Monsoon causes flooding.'), [{ from: 'Monsoon', rel: 'causes', to: 'flooding' }]);
  assert.deepEqual(L.parseLine('- Erosion is caused by rain'), [{ from: 'rain', rel: 'causes', to: 'Erosion' }]);
  assert.deepEqual(L.parseLine('Coffee -> energy -> study'), [{ from: 'Coffee', rel: '', to: 'energy' }, { from: 'energy', rel: '', to: 'study' }]);
  assert.deepEqual(L.parseLine('Sun -warms-> sea'), [{ from: 'Sun', rel: 'warms', to: 'sea' }]);
  assert.deepEqual(L.parseLine('Semi-arid climate'), [{ name: 'Semi-arid climate' }]);
  assert.deepEqual(L.parseLine('Root cause analysis', n => n === 'Root cause analysis'), [{ name: 'Root cause analysis' }]);
  const index = L.nameIndex([['a:1', 'Flood'], ['a:2', 'Monsoon']]);
  assert.deepEqual(index.find('flooding'), { ref: 'a:1', exact: false });
  assert.deepEqual(index.find('the monsoon'), { ref: 'a:2', exact: true });
  const map = L.emptyMap('t'), opts = { posOf: r => map.nodes[r], home: { x: 0, y: 0 }, gapX: 150, gapY: 60, taken: [] };
  const first = L.apply(map, L.plan('A causes B\nB causes C\nA causes B', L.nameIndex([]).find), opts);
  assert.equal(first.nodes.length, 3); assert.equal(first.links.length, 2, 'a repeated line adds nothing');
  const [a, b] = first.nodes, plain = L.addLink(map, a, first.nodes[2], '');
  assert.equal(L.addLink(map, a, b, ''), null, 'drawing over a line adds nothing');
  assert.equal(L.addLink(map, first.nodes[2], a, '').id, plain.id, 'drawing an unlabelled line the other way turns it round');
  assert.equal(map.links[plain.id].from, first.nodes[2]);
  const kept = L.clean({ mymap: 1, maps: { atlas: map } }).maps.atlas;
  assert.equal(Object.keys(kept.links).length, 3, 'a link needs no words');
  const hostile = L.clean({ mymap: 1, current: '__proto__', maps: { atlas: { nodes: { x: { id: '<img>', name: 'x', x: 0, y: 0 } }, links: {} } } });
  assert.equal(Object.keys(hostile.maps.atlas.nodes).length, 0); assert.equal(hostile.current, 'atlas');
}

const idle = page => page.waitForFunction(() => { const s = __atlas.world.state; return !s.raf && !s.anim && !s.inertia; }, null, { timeout: 15000 });
const parts = async page => page.evaluate(() => { const m = JSON.parse(localStorage.getItem('tgeo.my-maps'))?.maps.atlas; return { nodes: Object.values(m?.nodes || {}), links: Object.values(m?.links || {}) }; });
const cam = page => page.evaluate(() => ({ ...__atlas.world.camera }));
const screenOf = (page, name) => page.evaluate(name => {
  const g = [...document.querySelectorAll('.mm-node')].find(g => g.textContent === name);
  const r = g.querySelector('circle').getBoundingClientRect();
  return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
}, name);
// A screen point with no concept, control or idea of the reader's under or near it.
const emptyPoint = (page, from) => page.evaluate(([x0, y0]) => {
  const w = __atlas.world, map = document.getElementById('map'), box = map.getBoundingClientRect();
  const ideas = [...document.querySelectorAll('.mm-node circle, .mm-link text')].map(e => e.getBoundingClientRect());
  for (let r = 0; r < 500; r += 6) for (let a = 0; a < 6.28; a += .3) {
    const x = x0 + Math.cos(a) * r, y = y0 + Math.sin(a) * r;
    if (document.elementFromPoint(x, y) === map && w.hit(x - box.x, y - box.y, 24) < 0 && ideas.every(q => Math.hypot(q.x - x, q.y - y) > 80)) return { x, y };
  }
}, from);
const FIELD = '.mm-field input';
const write = async (page, text) => { await page.waitForSelector(FIELD); await page.fill(FIELD, text); await page.press(FIELD, 'Enter'); };
const tool = (page, name) => page.locator('.ink-map-bar').getByRole('button', { name, exact: true });
const ideaTool = page => page.locator('.ink-map-bar .ink-idea');

async function computer(browser) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 820 }, reducedMotion: 'reduce' });
  const page = await context.newPage(), errors = [], requests = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => requests.push(r.url()));
  await backend.navigate(page, url);
  await page.waitForFunction(() => window.__atlas?.model);
  await idle(page);
  assert(!requests.some(s => s.includes('my-map.') || s.includes('annotations.')), 'nothing loads until the reader writes');
  assert.equal(await page.locator('.mymap-tool').count(), 0, 'no button of its own');
  const atlas = () => page.evaluate(() => [...__atlas.world.state.hx.slice(0, 200), __atlas.model.nodes.length]);
  const points = await atlas();
  await page.click('.map-tools .note-tool');
  await page.locator('.ink-map-bar .ink-tools:not([inert])').waitFor();
  await ideaTool(page).click();
  assert.equal(await ideaTool(page).getAttribute('aria-pressed'), 'true');
  assert(await page.isVisible('.ink-idea-hint'), 'the bar says what this tool does');
  assert.equal(await page.locator('.ink-map-bar select, .ink-map-bar textarea').count(), 0);

  // Zoomed out, a tap on a dot writes there; it does not open the concept or move the map.
  const dot = await page.evaluate(() => { const w = __atlas.world, b = document.getElementById('map').getBoundingClientRect(); for (let y = 200; y < 600; y += 4) for (let x = 500; x < 900; x += 4) if (w.hit(x - b.x, y - b.y, 1) >= 0) return { x, y }; });
  const overview = await cam(page);
  await page.mouse.click(dot.x, dot.y); await page.waitForSelector(FIELD); await page.press(FIELD, 'Escape');
  await page.waitForTimeout(400); await idle(page);
  assert.equal(await page.evaluate(() => __atlas.world.selected), -1);
  assert.deepEqual(await cam(page), overview);

  // Tap empty space and write; nothing to choose.
  const one = await emptyPoint(page, [300, 250]);
  await page.mouse.click(one.x, one.y); await write(page, 'Sandbags');
  const two = await emptyPoint(page, [620, 300]);
  await page.mouse.click(two.x, two.y); await write(page, 'My village');
  const from = await screenOf(page, 'Sandbags'), to = await screenOf(page, 'My village');
  assert(Math.hypot(from.x - one.x, from.y - one.y) < 3, 'the idea is where it was written');

  // Drag from one to the other: a line, with no question asked.
  const still = await cam(page);
  const drag = async (a, b) => { await page.mouse.move(a.x, a.y); await page.mouse.down(); await page.mouse.move(b.x, b.y, { steps: 8 }); await page.mouse.up(); };
  await drag(from, to);
  let now = await parts(page);
  assert.deepEqual(now.links.map(l => l.rel), ['']);
  assert.deepEqual(await cam(page), still, 'a link drag does not move the map');
  assert.equal(await page.locator(FIELD).count(), 0, 'nothing interrupts');

  // Words on a line, only if wanted.
  await page.mouse.click((from.x + to.x) / 2, (from.y + to.y) / 2); await write(page, 'protect');
  assert.deepEqual((await parts(page)).links.map(l => l.rel), ['protect']);

  // A line into empty space ends in a new idea.
  const three = await emptyPoint(page, [900, 520]);
  await drag(await screenOf(page, 'My village'), three); await write(page, 'Dry homes');
  now = await parts(page);
  assert.equal(now.nodes.length, 3); assert.equal(now.links.length, 2);

  // Suggestions link to what the atlas already has instead of writing it again.
  const four = await emptyPoint(page, [250, 560]);
  await drag(await screenOf(page, 'Sandbags'), four);
  await page.fill(FIELD, 'Monso'); await page.click('.mm-suggest button:text-is("Monsoon")');
  now = await parts(page);
  assert.equal(now.nodes.length, 3); assert.equal(now.links.length, 3);
  assert(now.links.some(l => l.to.startsWith('a:')));

  // The eraser removes the reader's things, and one Undo brings back ink and ideas in order.
  await tool(page, 'Stroke eraser').click();
  await page.mouse.click(...Object.values(await screenOf(page, 'Sandbags')));
  now = await parts(page);
  assert.equal(now.nodes.length, 2); assert.equal(now.links.length, 1, 'its links go with it');
  assert.equal(await page.evaluate(() => __atlas.myMap.count), 3, 'the count follows the map');
  await tool(page, 'Undo').click();
  now = await parts(page);
  assert.equal(now.nodes.length, 3); assert.equal(now.links.length, 3);
  await tool(page, 'Redo').click(); assert.equal((await parts(page)).nodes.length, 2);
  await tool(page, 'Undo').click();

  // The pen draws ink where the Idea tool would have linked.
  await tool(page, 'Pen').click();
  await drag(await screenOf(page, 'Sandbags'), await screenOf(page, 'Dry homes'));
  assert.equal((await parts(page)).links.length, 3);
  assert(await page.isVisible('.ink-map'), 'the pen drew');
  await tool(page, 'Undo').click();

  // Pasted lines are shown first, then become ideas and links.
  await ideaTool(page).click();
  const five = await emptyPoint(page, [1000, 250]);
  await page.mouse.click(five.x, five.y);
  await page.locator(FIELD).evaluate(el => { const d = new DataTransfer(); d.setData('text/plain', 'Rain causes mud\nmud -> slow roads'); el.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, cancelable: true })); });
  assert.equal((await parts(page)).nodes.length, 2 + 1, 'nothing is added before the reader says so');
  assert.equal(await page.locator('.mm-sheet li').count(), 2);
  await page.click('.mm-sheet .mm-add');
  now = await parts(page);
  assert.deepEqual(await atlas(), points, 'atlas points never move');
  const total = now.nodes.length;
  assert(total >= 5, 'pasted ideas are added');

  // Done keeps them on the map; a reload brings them back.
  await page.click('.map-tools .note-tool');
  assert(await page.isVisible('.mymap-layer .mm-node'));
  await page.reload(); await page.waitForSelector('.mymap-layer .mm-node', { state: 'attached' });
  assert.equal((await parts(page)).nodes.length, total);

  // Without any tool: a tap on your idea reads it, not the atlas dot underneath, and search finds it.
  await idle(page);
  const mine = await screenOf(page, 'Sandbags'), view = await cam(page);
  await page.mouse.click(mine.x, mine.y);
  await page.waitForSelector('.mm-card');
  assert.match(await page.textContent('.mm-card'), /Sandbags.*Your idea.*My village · protect/s);
  await page.waitForTimeout(400); await idle(page);
  assert.equal(await page.evaluate(() => __atlas.world.selected), -1, 'no concept opens');
  assert.deepEqual(await cam(page), view);
  await page.click('.mm-card button:has-text("My village")');
  assert.match(await page.textContent('.mm-card-head'), /My village/);
  await page.click('.mm-card button[aria-label="Close"]');
  await idle(page);
  await page.click('#searchTrigger');
  await page.fill('#search', 'sandba');
  const found = page.locator('.concept-list button').first();
  assert.match(await found.textContent(), /Sandbags.*Your idea/s, 'search lists your idea first');
  await page.press('#search', 'Enter');
  await page.waitForSelector('.mm-card');
  assert.match(await page.textContent('.mm-card-head'), /Sandbags/);
  await page.keyboard.press('Escape');
  await page.waitForSelector('.mm-card', { state: 'detached' });
  assert.deepEqual(errors, []);
  await context.close();
}

// Blank maps, outlines, files, pictures, tidying and the self-test.
async function basics(browser, viewport, touch) {
  const context = await browser.newContext({ viewport, reducedMotion: 'reduce', acceptDownloads: true, ...(touch && { hasTouch: true, isMobile: true }) });
  const page = await context.newPage(), errors = [];
  page.on('pageerror', e => errors.push(e.message));
  // A headless tablet has no share sheet; take the download path.
  await page.addInitScript(() => { navigator.canShare = () => false; });
  await backend.navigate(page, url);
  await page.waitForFunction(() => window.__atlas?.model);
  await idle(page);
  const press = l => touch ? l.tap() : l.click();
  const pop = name => page.locator('.ink-pop button', { hasText: name });
  const menu = async name => { await press(page.locator('.mm-maps')); await press(pop(name)); };
  const store = () => page.evaluate(() => JSON.parse(localStorage.getItem('tgeo.my-maps')));
  const current = async () => { const s = await store(); return s.maps[s.current]; };
  const count = async () => { const m = await current(); return [Object.keys(m.nodes).length, Object.keys(m.links).length]; };
  const names = () => page.locator('.mm-node').allTextContents();
  await press(page.locator('.map-tools .note-tool'));
  await page.locator('.ink-map-bar .ink-tools:not([inert])').waitFor();
  await press(ideaTool(page));
  assert.match(await page.locator('.mm-maps').textContent(), /On the atlas/);

  // A blank map hides the atlas, and nothing on it is matched to atlas concepts.
  const camera = await cam(page);
  await menu('New blank map');
  assert.equal(await page.locator('#map').isVisible(), false);
  assert.match(await page.locator('.mm-maps').textContent(), /Blank map 1/);

  // An outline: indented lines belong to the line above, link words still work, and it is previewed first.
  await menu('Paste a list');
  await page.fill('.mm-sheet textarea', '# Bread\n- Ingredients:\n  - flour\n  - yeast\n- Method\n  - kneading causes gluten\n## Cake\n- Ingredients\n  - flour');
  assert.match(await page.locator('.mm-add').textContent(), /^Add 10 ideas, 9 links$/);
  await press(page.locator('.mm-add'));
  assert.deepEqual(await count(), [10, 9]);
  const boxes = await page.locator('.mm-node circle').evaluateAll(list => list.map(c => { const r = c.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }));
  for (const [x, y] of boxes) assert(x > 0 && x < viewport.width && y > 0 && y < viewport.height, 'everything added is in view');
  for (let i = 0; i < boxes.length; i++) for (let j = 0; j < i; j++) assert(Math.hypot(boxes[i][0] - boxes[j][0], boxes[i][1] - boxes[j][1]) > 12, 'no two ideas on one spot');

  // Tap empty paper to write, and drag to link, with the same gestures as on the atlas.
  const r = await page.locator('.mymap-layer').boundingBox();
  const blankPoint = () => page.evaluate(() => {
    const svg = document.querySelector('.mymap-layer'), marks = [...document.querySelectorAll('.mm-node circle, .mm-node text, .mm-link line, .mm-link text')].map(e => e.getBoundingClientRect()), box = svg.getBoundingClientRect();
    for (let y = box.y + 90; y < box.bottom - 160; y += 20) for (let x = box.x + 60; x < box.right - 70; x += 20)
      if (document.elementFromPoint(x, y) === svg && marks.every(q => x < q.x - 45 || x > q.right + 45 || y < q.y - 45 || y > q.bottom + 45)) return { x, y };
  });
  const spot = await blankPoint();
  await (touch ? page.touchscreen.tap(spot.x, spot.y) : page.mouse.click(spot.x, spot.y));
  await write(page, 'Oven');
  assert.deepEqual(await count(), [11, 9]);

  // Undo on a blank map is the blank map's own, and the eraser works there.
  await press(tool(page, 'Undo')); assert.deepEqual(await count(), [10, 9]);
  await press(tool(page, 'Redo')); assert.deepEqual(await count(), [11, 9]);
  await press(tool(page, 'Stroke eraser'));
  const oven = await screenOf(page, 'Oven');
  await (touch ? page.touchscreen.tap(oven.x, oven.y) : page.mouse.click(oven.x, oven.y));
  assert.deepEqual(await count(), [10, 9]);
  await press(tool(page, 'Undo')); assert.deepEqual(await count(), [11, 9]);
  await press(ideaTool(page));

  // Tidy up rearranges without adding or losing anything, and Undo puts it back.
  const before = await current();
  await menu('Tidy up');
  assert.deepEqual(await count(), [11, 9]);
  assert.notDeepEqual(await current(), before);
  await press(tool(page, 'Undo'));
  assert.deepEqual(await current(), before);

  // The self-test hides every name; a tap reveals one and changes nothing.
  await menu('Hide names');
  assert.equal(await page.locator('.mm-node.secret').count(), 11);
  assert(!(await names()).some(n => n !== '?'), 'no name can be read');
  const hidden = await page.evaluate(() => { const g = document.querySelector('.mm-node.secret'), c = g.querySelector('circle').getBoundingClientRect(); return { x: c.x + c.width / 2, y: c.y + c.height / 2 }; });
  await (touch ? page.touchscreen.tap(hidden.x, hidden.y) : page.mouse.click(hidden.x, hidden.y));
  assert.equal(await page.locator('.mm-node.secret').count(), 10);
  assert.equal(await page.locator(FIELD).count(), 0);
  await press(page.locator('.mm-all')); assert.equal(await page.locator('.mm-node.secret').count(), 0);
  await press(page.locator('.mm-all')); assert.equal(await page.locator('.mm-node.secret').count(), 11);
  await press(page.locator('.mm-test .mm-add'));
  assert.equal(await page.locator('.mm-node.secret').count(), 0);
  assert.deepEqual(await current(), before);

  // A picture, and a file that opens again after the map is deleted.
  const save = async name => { const [d] = await Promise.all([page.waitForEvent('download'), menu(name)]); return d; };
  const png = await save('Save as a picture');
  assert.equal(png.suggestedFilename(), 'Blank map 1.png');
  const bytes = require('node:fs').readFileSync(await png.path());
  assert(bytes.length > 5000 && bytes.subarray(1, 4).toString() === 'PNG');
  if (process.env.MYMAP_PICTURE) require('node:fs').copyFileSync(await png.path(), process.env.MYMAP_PICTURE);
  const file = await save('Save to a file');
  assert.equal(file.suggestedFilename(), 'Blank map 1.json');
  const saved = require('node:fs').readFileSync(await file.path());
  await menu('Rename');
  await page.fill('.ink-pop input', 'Baking'); await page.press('.ink-pop input', 'Enter');
  assert.match(await page.locator('.mm-maps').textContent(), /Baking/);
  await menu('Delete this map'); await press(pop('Tap again'));
  assert.equal(Object.keys((await store()).maps).length, 1);
  assert(await page.locator('#map').isVisible());
  await page.setInputFiles('.mm-file', { name: 'x.json', mimeType: 'application/json', buffer: saved });
  await page.waitForSelector('.mm-node');
  assert.deepEqual(await count(), [11, 9]);
  await page.setInputFiles('.mm-file', { name: 'y.json', mimeType: 'application/json', buffer: Buffer.from('{"nope":1}') });
  assert.match(await page.locator('.ink-status').textContent(), /not a saved map/);

  // The pen returns to the atlas, where it was, and ideas there are untouched; Done leaves the blank map.
  await press(tool(page, 'Pen'));
  assert(await page.locator('#map').isVisible());
  assert.deepEqual(await cam(page), camera);
  assert.equal(await page.locator('.mm-node').count(), 0);
  await press(ideaTool(page));
  assert.equal(await page.locator('#map').isVisible(), false);
  await press(page.locator('.map-tools .note-tool:not(.in-sheet)'));
  assert(await page.locator('#map').isVisible());
  assert.equal(await page.locator('.mm-sheet, .mm-test').count(), 0);
  assert.deepEqual(errors, []);
  await context.close();
}

async function touchScreen(browser, viewport) {
  const context = await browser.newContext({ viewport, hasTouch: true, isMobile: true, reducedMotion: 'reduce' });
  const page = await context.newPage(), errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const cdp = await context.newCDPSession(page);
  const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id = 1]) => ({ x, y, id })) });
  const drag = async (a, b, hold = 0) => {
    await touch('touchStart', [[a.x, a.y]]);
    await page.waitForTimeout(hold);
    for (let k = 1; k <= 8; k++) await touch('touchMove', [[a.x + (b.x - a.x) * k / 8, a.y + (b.y - a.y) * k / 8]]);
    // Rest before lifting, or Chromium reads a flick and eats the next tap to stop it.
    if (a !== b) { await page.waitForTimeout(150); await touch('touchMove', [[b.x, b.y]]); }
    await touch('touchEnd', []);
  };
  const tap = p => drag(p, p);
  await backend.navigate(page, url);
  await page.waitForFunction(() => window.__atlas?.model);
  await idle(page);
  await page.tap('.map-tools .note-tool');
  await page.locator('.ink-map-bar .ink-tools:not([inert])').waitFor();
  await ideaTool(page).tap();
  const w = viewport.width, h = viewport.height;
  await tap(await emptyPoint(page, [w * .3, h * .3]));
  await page.waitForSelector(FIELD);
  assert.equal(await page.evaluate(() => document.activeElement.getAttribute('aria-label')), 'New idea', 'the line keeps the keyboard');
  await write(page, 'Dam');
  await tap(await emptyPoint(page, [w * .7, h * .45]));
  await write(page, 'Flood risk here');
  await page.evaluate(() => document.activeElement.blur());
  const before = await cam(page);
  await drag(await screenOf(page, 'Flood risk here'), await screenOf(page, 'Dam'));
  await idle(page);
  assert.equal((await parts(page)).links.length, 1, 'a finger drag between two ideas links them');
  assert.deepEqual(await cam(page), before);

  // Press and hold moves an idea.
  const dam = await screenOf(page, 'Dam'), spot = await emptyPoint(page, [w * .4, h * .6]);
  await drag(dam, spot, 500);
  const moved = await screenOf(page, 'Dam');
  assert(Math.hypot(moved.x - spot.x, moved.y - spot.y) < 4, 'held then dragged, it moves');
  assert.equal((await parts(page)).links.length, 1);

  // With the pen, and with no tool, a tap on your idea reads it.
  const press = async el => { const b = await el.boundingBox(); await tap({ x: b.x + b.width / 2, y: b.y + b.height / 2 }); };
  await press(tool(page, 'Pen'));
  assert.equal(await tool(page, 'Pen').getAttribute('aria-pressed'), 'true');
  await tap(await screenOf(page, 'Dam'));
  await page.waitForSelector('.mm-card');
  await press(page.locator('.mm-card button[aria-label="Close"]'));
  await press(page.locator('.map-tools .note-tool')); await idle(page);
  await tap(await screenOf(page, 'Dam'));
  await page.waitForSelector('.mm-card');
  assert.equal(await page.evaluate(() => __atlas.world.selected), -1);
  await press(page.locator('.mm-card button[aria-label="Close"]'));
  await press(page.locator('.map-tools .note-tool')); await press(ideaTool(page)); await idle(page);

  // A finger drag from an atlas concept pans; after a tap on it, the drag links.
  const dot = await page.evaluate(([w0, h0]) => {
    const w = __atlas.world, map = document.getElementById('map'), box = map.getBoundingClientRect();
    for (let y = h0 * .35; y < h0 * .7; y += 5) for (let x = 40; x < w0 - 40; x += 5)
      if (document.elementFromPoint(x, y) === map && w.hit(x - box.x, y - box.y, 2) >= 0 && ![...document.querySelectorAll('.mm-node circle, .mm-link line')].some(c => { const r = c.getBoundingClientRect(); return x > r.x - 40 && x < r.right + 40 && y > r.y - 40 && y < r.bottom + 40; })) return { x, y };
  }, [w, h]);
  await drag(dot, { x: dot.x - 90, y: dot.y - 60 });
  await idle(page);
  assert(Math.abs((await cam(page)).x - before.x) > 10, 'a finger drag that starts on a concept pans');
  assert.equal((await parts(page)).links.length, 1);

  // Two fingers still zoom.
  const z = (await cam(page)).z;
  await touch('touchStart', [[w * .35, h * .6, 1], [w * .6, h * .6, 2]]);
  for (let k = 1; k <= 6; k++) await touch('touchMove', [[w * .35 - k * 8, h * .6, 1], [w * .6 + k * 8, h * .6, 2]]);
  await touch('touchEnd', []);
  await idle(page);
  assert((await cam(page)).z > z * 1.1, 'pinch still zooms');
  assert.equal((await parts(page)).links.length, 1);
  assert.deepEqual(errors, []);
  await context.close();
}

(async () => {
  logic();
  const browser = await chromium.launch(backend.launch);
  try { await computer(browser); await basics(browser, { width: 1280, height: 820 }); await basics(browser, { width: 820, height: 1180 }, true); await basics(browser, { width: 390, height: 844 }, true); await touchScreen(browser, { width: 820, height: 1180 }); await touchScreen(browser, { width: 390, height: 844 }); } finally { await browser.close(); }
  console.log('Idea tool: ok');
})().catch(error => { console.error(error); process.exit(1); });
