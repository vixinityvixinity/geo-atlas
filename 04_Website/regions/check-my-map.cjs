// My map: typed lines, paste, drag-to-link, edit, delete, undo, a blank map, reload, and that panning still works.
// Mouse on a computer screen and real (CDP) touches on a tablet.   node check-my-map.cjs
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;

function logic() {
  const L = require('./src/my-map.js');
  assert.deepEqual(L.parseLine('Monsoon causes flooding.'), [{ from: 'Monsoon', rel: 'causes', to: 'flooding' }]);
  assert.deepEqual(L.parseLine('- Erosion is caused by rain'), [{ from: 'rain', rel: 'causes', to: 'Erosion' }]);
  assert.deepEqual(L.parseLine('Coffee -> energy -> study'), [{ from: 'Coffee', rel: 'leads to', to: 'energy' }, { from: 'energy', rel: 'leads to', to: 'study' }]);
  assert.deepEqual(L.parseLine('Sun -warms-> sea'), [{ from: 'Sun', rel: 'warms', to: 'sea' }]);
  assert.deepEqual(L.parseLine('delta is a type of landform'), [{ from: 'delta', rel: 'is a type of', to: 'landform' }]);
  assert.deepEqual(L.parseLine('Semi-arid climate'), [{ name: 'Semi-arid climate' }]);
  assert.deepEqual(L.parseLine('Root cause analysis', n => n === 'Root cause analysis'), [{ name: 'Root cause analysis' }]);
  const index = L.nameIndex([['a:1', 'Flood'], ['a:2', 'Monsoon']]);
  assert.deepEqual(index.find('flooding'), { ref: 'a:1', exact: false });
  assert.deepEqual(index.find('the monsoon'), { ref: 'a:2', exact: true });
  const map = L.emptyMap('t'), opts = { posOf: r => map.nodes[r], home: { x: 0, y: 0 }, gapX: 150, gapY: 60, taken: [] };
  const first = L.apply(map, L.plan('A causes B\nB causes C\nA causes B', L.nameIndex([]).find), opts);
  assert.equal(first.nodes.length, 3); assert.equal(first.links.length, 2, 'a repeated line adds nothing');
  const before = structuredClone(map.nodes);
  L.apply(map, L.plan('D causes B', L.nameIndex(Object.values(map.nodes).map(n => [n.id, n.name])).find), { ...opts, taken: Object.values(map.nodes) });
  for (const [id, n] of Object.entries(before)) assert.deepEqual(map.nodes[id], n, 'existing ideas do not move');
  const spots = Object.values(map.nodes);
  for (const a of spots) for (const b of spots) if (a !== b) assert(Math.abs(a.x - b.x) >= 150 || Math.abs(a.y - b.y) >= 60, 'ideas do not overlap');
  assert.equal(L.asText(map, id => map.nodes[id].name), 'A causes B\nB causes C\nD causes B');
  const hostile = L.clean({ mymap: 1, current: '__proto__', maps: { atlas: { nodes: { x: { id: '<img>', name: 'x', x: 0, y: 0 } }, links: {} } } });
  assert.equal(Object.keys(hostile.maps.atlas.nodes).length, 0); assert.equal(hostile.current, 'atlas');
}

const idle = page => page.waitForFunction(() => { const s = __atlas.world.state; return !s.raf && !s.anim && !s.inertia; }, null, { timeout: 15000 });
const store = page => page.evaluate(() => JSON.parse(localStorage.getItem('tgeo.my-maps')));
const parts = async page => { const s = await store(page), m = s.maps[s.current]; return { nodes: Object.values(m.nodes), links: Object.values(m.links) }; };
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
// Search stays reachable while adding, clear of the adding controls, and what it finds is ready to link.
const search = async (page, name) => {
  const clear = await page.evaluate(() => {
    const b = document.querySelector('#searchTrigger'), r = b.getBoundingClientRect();
    return r.width > 0 && b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
  });
  assert(clear, 'the search button is visible and uncovered while adding');
  await page.click('#searchTrigger');
  await page.fill('#search', name); await page.press('#search', 'Enter');
  await page.waitForFunction(name => document.querySelector('.mymap-card')?.textContent.includes(name + ' · in the atlas'), name);
  await page.waitForSelector('.mymap-card', { state: 'visible' });
};
const add = async (page, text) => {
  await page.fill('.mymap-bar textarea', text);
  await page.press('.mymap-bar textarea', 'Enter');
  if (await page.isVisible('.mymap-preview')) await page.press('.mymap-bar textarea', 'Enter');
};

async function computer(browser) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 820 }, reducedMotion: 'reduce' });
  const page = await context.newPage(), errors = [], requests = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => requests.push(r.url()));
  await backend.navigate(page, url);
  await page.waitForFunction(() => window.__atlas?.model);
  await idle(page);
  assert(!requests.some(s => s.includes('my-map.')), 'no My map files until it is used');
  const atlas = () => page.evaluate(() => [...__atlas.world.state.hx.slice(0, 200), __atlas.model.nodes.length]);
  const points = await atlas();
  await page.click('.mymap-tool');
  await page.waitForSelector('.mymap-bar');
  await search(page, 'Delta');
  await idle(page);

  await page.fill('.mymap-bar textarea', 'Monsoon causes flooding\nFlooding affects My village');
  await page.press('.mymap-bar textarea', 'Enter');
  assert.match(await page.textContent(".mymap-preview"), /Monsoon\s+—causes→\s+Flood.*Already there/s, "shows what was understood");
  assert.equal(await store(page), null, 'nothing is added before it is confirmed');
  await page.press('.mymap-bar textarea', 'Enter');
  let now = await parts(page);
  assert.deepEqual(now.nodes.map(n => n.name), ['My village'], 'matched names are not copied');
  assert.equal(now.links.length, 2);
  await idle(page);

  // A drag from empty map pans; nothing is added.
  const home = await cam(page);
  await page.mouse.move(900, 600); await page.mouse.down(); await page.mouse.move(700, 500, { steps: 6 }); await page.mouse.up();
  await idle(page);
  assert(Math.abs((await cam(page)).x - home.x) > 20, 'panning still works');
  assert.equal((await parts(page)).nodes.length, 1);

  // Click empty space to add there, then drag from the new idea to another to link them.
  const free = await emptyPoint(page, [1000, 650]);
  await page.mouse.click(free.x, free.y);
  await page.fill('.mymap-popup input', 'Sandbags'); await page.press('.mymap-popup input', 'Enter');
  const from = await screenOf(page, 'Sandbags'), to = await screenOf(page, 'My village');
  assert(Math.hypot(from.x - free.x, from.y - free.y) < 3, 'the idea is where it was clicked');
  const still = await cam(page);
  await page.mouse.move(from.x, from.y); await page.mouse.down(); await page.mouse.move(to.x, to.y, { steps: 8 }); await page.mouse.up();
  now = await parts(page);
  assert.equal(now.links.length, 3, 'dragging links');
  assert.deepEqual(await cam(page), still, 'a link drag does not move the map');

  // Change the relation, rename, delete, undo.
  await page.selectOption('.mymap-card select', 'prevents');
  assert((await parts(page)).links.some(l => l.rel === 'prevents'));
  const sand = await screenOf(page, 'Sandbags');
  await page.mouse.click(sand.x, sand.y);
  await page.fill('.mymap-card input[aria-label="Name"]', 'Sand bags'); await page.press('.mymap-card input[aria-label="Name"]', 'Enter');
  assert((await parts(page)).nodes.some(n => n.name === 'Sand bags'));
  await page.click('.mymap-card button:has-text("Delete idea")');
  now = await parts(page);
  assert.equal(now.nodes.length, 1); assert.equal(now.links.length, 2, 'its links go with it');
  await page.click('.mymap-bar button:has-text("Undo")');
  now = await parts(page);
  assert.equal(now.nodes.length, 2); assert.equal(now.links.length, 3, 'undo brings them back');
  assert.deepEqual(await atlas(), points, 'atlas points never move');

  // Done keeps the additions on the map; a reload brings them back.
  await page.click('.mymap-done');
  assert(await page.isVisible('.mymap-layer .mm-node'));
  await page.reload(); await page.waitForSelector('.mymap-layer .mm-node', { state: 'attached' });

  // A blank map of the reader's own knows nothing about the atlas.
  await page.click('.mymap-tool');
  await page.selectOption('.mymap-bar select', '+');
  await add(page, 'Monsoon causes flooding');
  now = await parts(page);
  assert.deepEqual(now.nodes.map(n => n.name).sort(), ['Monsoon', 'flooding']);
  assert.equal(await page.locator('#map').isVisible(), false);
  await page.click('.mymap-done');
  assert.equal(await page.locator('#map').isVisible(), true);
  assert.deepEqual(errors, []);
  await context.close();
}

async function tablet(browser) {
  const context = await browser.newContext({ viewport: { width: 820, height: 1180 }, hasTouch: true, isMobile: true, reducedMotion: 'reduce' });
  const page = await context.newPage(), errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const cdp = await context.newCDPSession(page);
  const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id = 1]) => ({ x, y, id })) });
  const drag = async (a, b) => {
    await touch('touchStart', [[a.x, a.y]]);
    for (let k = 1; k <= 8; k++) await touch('touchMove', [[a.x + (b.x - a.x) * k / 8, a.y + (b.y - a.y) * k / 8]]);
    await touch('touchEnd', []);
  };
  const tap = p => drag(p, p);
  await backend.navigate(page, url);
  await page.waitForFunction(() => window.__atlas?.model);
  await idle(page);
  await page.tap('.mymap-tool');
  await page.waitForSelector('.mymap-bar');
  await search(page, 'Delta');
  await page.tap('.mymap-card button:has-text("Close")');
  await idle(page);
  await add(page, 'Dam prevents Flood risk here');
  await idle(page);
  const a = await screenOf(page, 'Dam'), b = await screenOf(page, 'Flood risk here');
  await page.evaluate(() => document.activeElement.blur());
  const before = await cam(page);
  await drag(b, a);
  await idle(page);
  const links = (await parts(page)).links;
  assert.equal(links.length, 2, 'a finger drag between two ideas links them');
  assert.deepEqual(await cam(page), before);

  // An atlas concept that is not selected pans like any other part of the map; selected, it links.
  const dot = await page.evaluate(() => {
    const w = __atlas.world, box = document.getElementById('map').getBoundingClientRect();
    for (let y = 700; y < 950; y += 7) for (let x = 100; x < 700; x += 7) if (w.hit(x, y, 2) >= 0 && ![...document.querySelectorAll('.mm-node circle')].some(c => { const r = c.getBoundingClientRect(); return Math.hypot(r.x - x, r.y - y) < 60; })) return { x: x + box.x, y: y + box.y };
  });
  await drag(dot, { x: dot.x - 120, y: dot.y - 60 });
  await idle(page);
  assert(Math.abs((await cam(page)).x - before.x) > 20, 'a drag that starts on an unselected concept pans');
  assert.equal((await parts(page)).links.length, 2);

  // Two fingers still zoom.
  const z = (await cam(page)).z;
  await touch('touchStart', [[300, 800, 1], [500, 800, 2]]);
  for (let k = 1; k <= 6; k++) await touch('touchMove', [[300 - k * 12, 800, 1], [500 + k * 12, 800, 2]]);
  await touch('touchEnd', []);
  await idle(page);
  assert((await cam(page)).z > z * 1.2, 'pinch still zooms');

  // Tap empty space, type, done.
  await page.evaluate(() => document.activeElement.blur());
  await page.tap('.mymap-bar button:has-text("More")');
  await page.tap('.mymap-bar button:has-text("More")');
  await page.tap('.mymap-card button:has-text("Close")');
  await tap(await emptyPoint(page, [700, 400]));
  await page.waitForSelector('.mymap-popup input');
  assert.equal(await page.evaluate(() => document.activeElement.getAttribute('aria-label')), 'New idea', 'the box keeps the keyboard');
  await page.fill('.mymap-popup input', 'Levee we built'); await page.press('.mymap-popup input', 'Enter');
  assert((await parts(page)).nodes.some(n => n.name === 'Levee we built'));
  assert.deepEqual(errors, []);
  await context.close();
}

async function phone(browser) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, reducedMotion: 'reduce' });
  const page = await context.newPage(), errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await backend.navigate(page, url);
  await page.waitForFunction(() => window.__atlas?.model);
  await idle(page);
  await page.tap('.mymap-tool');
  await page.waitForSelector('.mymap-bar');
  await search(page, 'Delta');
  assert.deepEqual(errors, []);
  await context.close();
}

(async () => {
  logic();
  const browser = await chromium.launch(backend.launch);
  try { await computer(browser); await tablet(browser); await phone(browser); } finally { await browser.close(); }
  console.log('My map: ok');
})().catch(error => { console.error(error); process.exit(1); });
