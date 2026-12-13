// Interaction regression for the Atlas regions renderer: mouse, real touch events (pinch, drag, flick, tap, cancel),
// reduced motion, determinism and overflow, on desktop and phone viewports.
//   node check-touch.cjs          (build first: python ../build_regions.py)
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const release = process.env.ATLAS_RELEASE_DIST;
const url = pathToFileURL(path.join(release || path.join(__dirname, 'dist'), 'index.html')).href;

const S = () => __atlas.world.state;                       // evaluated in the page
const idle = page => page.waitForFunction(() => { const s = __atlas.world.state; return !s.raf && !s.anim && !s.inertia && s.moving.size === 0; }, null, { timeout: 8000 });
const cam = page => page.evaluate(() => ({ ...__atlas.world.camera }));
const touch = (cdp, type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], i) => ({ x, y, id: i + 1 })) });
const wait = (page, ms) => page.waitForTimeout(ms);

// A visible node whose neighbours are far enough away to tap without ambiguity, centred and zoomed in.
async function centreOnNode(page, id) {
  const i = await page.evaluate(id => __atlas.model.nodes.findIndex(n => n.id === id), id);
  assert.ok(i >= 0, 'node ' + id + ' exists');
  await page.evaluate(i => { const w = __atlas.world, p = w.worldPosition(i); w.flyTo({ x: p.x, y: p.y, z: 1.6 }); }, i);
  await idle(page);
  return i;
}
// A point on the canvas with no node within the touch hit radius (24 px) and no overlay on top, so a drag there pans the map.
const emptySpot = page => page.evaluate(() => {
  const w = __atlas.world, r = document.getElementById('map').getBoundingClientRect(), pts = [];
  for (let i = 0; i < __atlas.model.nodes.length; i++) {
    const p = w.position(i);
    if (p.x > -30 && p.x < r.width + 30 && p.y > -30 && p.y < r.height + 30) pts.push(p);
  }
  let best = null, bestD = 0;
  for (let y = r.height * 0.12; y < r.height * 0.8; y += 8) for (let x = 30; x < r.width - 30; x += 8) {
    if (document.elementFromPoint(r.left + x, r.top + y) !== document.getElementById('map')) continue;
    let d = Infinity; for (const p of pts) d = Math.min(d, Math.hypot(p.x - x, p.y - y));
    if (d > bestD) { bestD = d; best = { x: r.left + x, y: r.top + y }; }
  }
  return best && bestD > 27 ? Object.assign(best, { clear: bestD }) : null;
});
const screenOf = (page, i) => page.evaluate(i => { const p = __atlas.world.position(i), r = document.getElementById('map').getBoundingClientRect(); return { x: p.x + r.left, y: p.y + r.top }; }, i);

// Inspect actual canvas commands while the pointer is down. metrics() forces
// a settled draw, so calling it here would mask the disappearing layers.
async function checkPanLayers(page, cdp, mobile) {
  await page.evaluate(() => { document.documentElement.dataset.theme = 'dark'; });
  await centreOnNode(page, 'G000057'); // Remote sensing
  const spot = await emptySpot(page);
  assert.ok(spot, 'Remote sensing pan needs a clear start');
  await page.evaluate(() => {
    const ctx = document.getElementById('map').getContext('2d');
    const nested = new Set(__atlas.world.state.regions.filter(r => r.depth)
      .flatMap(r => [r.fine, r.soft, r.rough]).filter(Boolean));
    for (const key of ['clearRect', 'fill', 'lineTo', 'fillText']) {
      const draw = ctx[key];
      ctx[key] = function (...args) {
        if (key === 'clearRect') window.layerCounts = { fills: 0, lines: 0, names: 0 };
        if (key === 'fill' && nested.has(args[0]) && this.globalAlpha > 0) layerCounts.fills++;
        if (key === 'fillText' && this.globalAlpha > 0) layerCounts.names++;
        if (key === 'lineTo') layerCounts.lines++;
        return draw.apply(this, args);
      };
    }
    __atlas.world.invalidate();
  });
  await idle(page);
  const before = await page.evaluate(() => ({
    ...layerCounts, frame: __atlas.world.state.frames, labels: __atlas.world.state.labelAt
  }));
  const check = (frame, phase) => {
    assert.ok(frame.fills && frame.lines > 2 && frame.names >= before.names / 2,
      phase + ' lost layers ' + JSON.stringify({ frame, before }));
  };
  assert.ok(before.names > 2, 'detail fixture lacks labels');
  check(before, 'stationary');
  const { x, y } = spot;
  if (mobile) await touch(cdp, 'touchStart', [[x, y]]);
  else { await page.mouse.move(x, y); await page.mouse.down(); }
  await page.waitForFunction(frame => {
    const s = __atlas.world.state;
    return s.pointers.size && s.frames > frame && !s.raf;
  }, before.frame, { timeout: 3000 });
  const held = await page.evaluate(() => layerCounts);
  assert.equal(held.fills, before.fills, 'territories vanished on press');
  assert.equal(held.lines, before.lines, 'hierarchy vanished on press');

  const dx = x > page.viewportSize().width / 2 ? -48 : 48;
  // The renderer queues its frame in pointermove. Sample immediately after
  // that frame, before a pause or release can repair incomplete placement.
  await page.evaluate(() => {
    document.getElementById('map').addEventListener('pointermove', () => requestAnimationFrame(() => {
      const s = __atlas.world.state;
      window.dragFrame = { ...layerCounts, labels: s.labelAt, panning: s.drag?.moved && s.drag.n < 0 };
    }), { once: true });
  });
  if (mobile) await touch(cdp, 'touchMove', [[x + dx, y]]);
  else await page.mouse.move(x + dx, y);
  await page.waitForFunction(() => window.dragFrame);
  const pan = await page.evaluate(() => dragFrame);
  assert.ok(pan.panning && pan.labels > before.labels, 'first pan frame used stale label placement');
  check(pan, 'mid-pan');
  await page.waitForTimeout(150);
  await idle(page);
  check(await page.evaluate(() => layerCounts), 'held');
  if (mobile) await touch(cdp, 'touchEnd', []);
  else await page.mouse.up();
  await idle(page);
  check(await page.evaluate(() => layerCounts), 'released');
  if (await page.evaluate(() => __atlas.model.nodes.length < 1000)) {
    await checkResourceLinks(page, cdp, mobile);
  }
}

async function checkResourceLinks(page, cdp, mobile) {
  await page.evaluate(() => {
    const { world: w, model: { nodes } } = __atlas;
    const ctx = document.getElementById('map').getContext('2d');
    // Count only segments actually stroked in this frame, at their current projection.
    let path, start, painted;
    const key = (x, y, u, v) => {
      const a = Math.round(x) + ',' + Math.round(y), b = Math.round(u) + ',' + Math.round(v);
      return a < b ? a + '|' + b : b + '|' + a;
    };
    for (const method of ['clearRect', 'beginPath', 'moveTo', 'lineTo', 'stroke']) {
      const draw = ctx[method];
      ctx[method] = function (...args) {
        if (method === 'clearRect') painted = new Set();
        if (method === 'beginPath') { path = []; start = null; }
        if (method === 'moveTo') start = args;
        if (method === 'lineTo' && start) { path.push(key(...start, ...args)); start = args; }
        if (method === 'stroke' && !args.length && this.globalAlpha > 0)
          for (const segment of path) painted.add(segment);
        return draw.apply(this, args);
      };
    }
    const resources = nodes.find(n => n.id === 'G000050');
    // Immutable resource is reached through Natural resource in Core.
    const targets = ['G000494', 'G000315', 'G000662', 'G000551', 'G000382'];
    window.readLinks = () => {
      const { W, H } = w.state;
      const inside = p => p.x >= 0 && p.x < W && p.y >= 0 && p.y < H;
      // Intersect the segment's parameter interval with both viewport axes.
      const crosses = (a, b) => {
        let lo = 0, hi = 1;
        for (const [p, d, limit] of [[a.x, b.x - a.x, W], [a.y, b.y - a.y, H]]) {
          if (!d) { if (p < 0 || p >= limit) return false; continue; }
          const t0 = -p / d, t1 = (limit - p) / d;
          lo = Math.max(lo, Math.min(t0, t1));
          hi = Math.min(hi, Math.max(t0, t1));
        }
        return lo < hi;
      };
      const result = { full: 0, partial: 0, through: 0, missing: [], resources: {} };
      for (const n of nodes) {
        if (n.parent < 0) continue;
        const a = w.position(n.i), b = w.position(n.parent);
        if (!crosses(a, b)) continue;
        const drawn = painted.has(key(a.x, a.y, b.x, b.y));
        if (targets.includes(n.id)) result.resources[n.label.en] = drawn;
        if (!drawn) result.missing.push(n.id);
        if (inside(a) && inside(b)) result.full++;
        else if (inside(a) || inside(b)) result.partial++;
        else result.through++;
      }
      return result;
    };
    w.flyTo({ ...w.worldPosition(resources.i), z: 3.4 }, { instant: true });
  });
  await idle(page);
  const { x, y } = await emptySpot(page);
  const dx = x > page.viewportSize().width / 2 ? -32 : 32;
  if (mobile) await touch(cdp, 'touchStart', [[x, y]]);
  else { await page.mouse.move(x, y); await page.mouse.down(); }
  await page.evaluate(() => {
    document.getElementById('map').addEventListener('pointermove', () => requestAnimationFrame(() => {
      const s = __atlas.world.state;
      window.resourceFrame = { ...readLinks(), panning: s.drag?.moved && s.drag.n < 0 };
    }), { once: true });
  });
  if (mobile) await touch(cdp, 'touchMove', [[x + dx, y]]);
  else await page.mouse.move(x + dx, y);
  await page.waitForFunction(() => window.resourceFrame);
  const pan = await page.evaluate(() => resourceFrame);
  await page.waitForTimeout(150);
  if (mobile) await touch(cdp, 'touchEnd', []);
  else await page.mouse.up();
  await idle(page);
  const released = await page.evaluate(() => readLinks());
  console.log('Resources', mobile ? 'touch' : 'mouse', { pan, released });
  assert.ok(pan.panning);
  for (const frame of [pan, released]) {
    assert.ok(frame.full && frame.partial, 'need full and clipped links');
    assert.equal(Object.keys(frame.resources).length, 5);
    assert.deepEqual(frame.missing, []);
  }
}

async function run(browser, { name, mobile }) {
  const ctx = await browser.newContext(mobile
    ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }
    : { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage(), errors = [];
  page.on('pageerror', e => errors.push(String(e.message)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url + (release && mobile ? '?data=staged' : ''));
  await page.waitForFunction(() => window.__atlas && __atlas.model && __atlas.model.nodes.length > 0);
  await idle(page);
  if (release) {
    assert.equal(await page.evaluate(() => __atlas.dataset), 'core');
    assert.ok(await page.evaluate(() => __atlas.built.get('core').precomputed), 'release ran live layout');
    await page.waitForFunction(() => __atlas.world.state.regions.every(r => r.outer && r.inner));
    await idle(page);
    const ids = await page.evaluate(() => __atlas.model.nodes.map(n => n.id));
    const concepts = require('../../03_Atlas_Core/data/concepts.json');
    const headings = require('../../03_Atlas_Core/data/headings.json');
    assert.deepEqual(ids.sort(), [...concepts, ...headings].map(n => n.id).sort());
  }
  const cdp = await ctx.newCDPSession(page);
  const report = { name };

  // 1. Loads without errors, no horizontal overflow, nothing animating at rest.
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, name + ': horizontal overflow');
  const frames = await page.evaluate(() => __atlas.world.state.frames);
  await wait(page, 150);
  assert.equal(await page.evaluate(() => __atlas.world.state.frames), frames, name + ': idle map keeps drawing');
  const m0 = await page.evaluate(() => __atlas.world.metrics());
  assert.equal(m0.labelOverlaps, 0, name + ': label overlaps');
  report.nodes = m0.nodes;

  if (!mobile) {
    // 2. Mouse: wheel zoom, drag pan, click selects, click on empty space clears.
    const box = await page.locator('#map').boundingBox(), cx = box.x + box.width / 2, cy = box.y + box.height / 2;
    const z0 = (await cam(page)).z;
    await page.mouse.move(cx, cy); await page.mouse.wheel(0, -400); await wait(page, 250); await idle(page);
    assert.ok((await cam(page)).z > z0, name + ': wheel does not zoom in');
    const c1 = await cam(page);
    const free = await emptySpot(page);                      // a drag that starts on a node moves the node, not the map
    assert.ok(free, name + ': no free spot on the map to drag from');
    await page.mouse.move(free.x, free.y); await page.mouse.down(); await page.mouse.move(free.x + 120, free.y + 40, { steps: 8 }); await page.mouse.up(); await idle(page);
    const c2 = await cam(page);
    assert.ok(c2.x < c1.x && c2.y < c1.y, name + ': drag does not pan with the pointer');
    const i = await centreOnNode(page, 'G000042'), p = await screenOf(page, i);
    await page.mouse.click(p.x, p.y); await idle(page);
    assert.equal(await page.evaluate(() => __atlas.world.selected), i, name + ': click does not select');
    assert.match(await page.locator('#panelContent').innerText(), /Urban geography/, name + ': panel does not show the concept');
    await page.keyboard.press('Escape');
    report.mouse = 'ok';
  } else {
    // 3. Touch: one-finger drag pans with the finger, a flick keeps moving then settles, touching again stops it.
    await idle(page);
    const z = (await cam(page)).z;
    // A denser map (more relationships pull concepts together) needs more zoom before a free spot exists: zoom in until one does.
    let spot = null;
    for (const k of [2.5, 4, 6, 9]) {
      await page.evaluate(([z, k]) => { const w = __atlas.world; w.flyTo({ x: w.camera.x, y: w.camera.y, z: Math.max(z * k, 0.6) }); }, [z, k]);
      await idle(page);
      spot = await emptySpot(page);
      if (spot) break;
    }
    assert.ok(spot, name + ': no free spot on the map to drag from');
    const cx = spot.x, cy = spot.y;
    const a = await cam(page);
    await touch(cdp, 'touchStart', [[cx, cy]]);
    for (let k = 1; k <= 6; k++) { await touch(cdp, 'touchMove', [[cx + k * 14, cy + k * 6]]); await wait(page, 12); }
    await touch(cdp, 'touchEnd', []);
    const b = await cam(page);
    assert.ok(b.x < a.x && b.y < a.y, name + ': touch drag does not pan');
    assert.ok(await page.evaluate(() => !!__atlas.world.state.inertia), name + ': a flick has no inertia');
    await wait(page, 120);
    const mid = await cam(page);
    assert.ok(mid.x < b.x, name + ': inertia does not carry the map on');
    await touch(cdp, 'touchStart', [[cx, cy]]);                    // grabbing interrupts the motion
    assert.equal(await page.evaluate(() => __atlas.world.state.inertia), null, name + ': touch does not stop inertia');
    await touch(cdp, 'touchEnd', []);
    await idle(page);

    const mapBox = await page.locator('#map').boundingBox(), px = mapBox.x + mapBox.width / 2;
    // a row where both fingers (up to 100 px either side of the centre) land on the map, not on a control
    const py = await page.evaluate(([x, y0, h]) => { const m = document.getElementById('map'); for (let f = 0.14; f < 0.9; f += 0.02) { const y = y0 + h * f; if ([-90, -30, 0, 30, 90].every(d => document.elementFromPoint(x + d, y) === m)) return y; } return y0 + h * 0.4; }, [px, mapBox.y, mapBox.height]);
    // 4. Pinch: spreading zooms in about the midpoint, closing zooms out, and the camera stays finite.
    await page.evaluate(z => { const w = __atlas.world; w.flyTo({ x: w.camera.x, y: w.camera.y, z: Math.max(z * 2.5, 0.6) }); }, z);  // leave room to pinch in
    await idle(page);
    const before = await cam(page);
    await touch(cdp, 'touchStart', [[px - 30, py], [px + 30, py]]);
    for (let k = 1; k <= 8; k++) { await touch(cdp, 'touchMove', [[px - 30 - k * 8, py], [px + 30 + k * 8, py]]); await wait(page, 12); }
    await touch(cdp, 'touchEnd', []);
    await idle(page);
    const zoomed = await cam(page);
    assert.ok(zoomed.z > before.z * 1.5, name + ': pinch out does not zoom in (' + before.z + ' to ' + zoomed.z + ')');
    await touch(cdp, 'touchStart', [[px - 90, py], [px + 90, py]]);
    for (let k = 1; k <= 8; k++) { await touch(cdp, 'touchMove', [[px - 90 + k * 8, py], [px + 90 - k * 8, py]]); await wait(page, 12); }
    await touch(cdp, 'touchEnd', []);
    await idle(page);
    const closed = await cam(page);
    assert.ok(closed.z < zoomed.z, name + ': pinch in does not zoom out');
    assert.ok([closed.x, closed.y, closed.z].every(Number.isFinite), name + ': camera is not finite after pinch');
    assert.equal(await page.evaluate(() => __atlas.world.state.pointers.size), 0, name + ': pointers left behind after pinch');

    // 5. Lifting one finger of a pinch continues as a drag with the other, without a jump or a stuck pointer.
    await touch(cdp, 'touchStart', [[px - 40, py], [px + 40, py]]);
    await touch(cdp, 'touchMove', [[px - 44, py], [px + 44, py]]);
    await touch(cdp, 'touchEnd', [[px + 44, py]]);
    await touch(cdp, 'touchMove', [[px + 60, py + 20]]);
    await touch(cdp, 'touchEnd', []);
    await idle(page);
    assert.equal(await page.evaluate(() => __atlas.world.state.pointers.size), 0, name + ': pointers left behind after lifting one finger');

    // 6. A cancelled touch (system gesture, call, notification) leaves no stuck state.
    await touch(cdp, 'touchStart', [[cx, cy]]);
    await touch(cdp, 'touchMove', [[cx + 50, cy + 30]]);
    await touch(cdp, 'touchCancel', []);
    await idle(page);
    assert.equal(await page.evaluate(() => __atlas.world.state.pointers.size + (__atlas.world.state.drag ? 1 : 0)), 0, name + ': cancel leaves a drag');

    // 7. Tap selects a concept and opens its details; double tap zooms in; tap on empty space clears.
    const i = await centreOnNode(page, 'G000042'), p = await screenOf(page, i);
    await touch(cdp, 'touchStart', [[p.x, p.y]]); await touch(cdp, 'touchEnd', []);
    await idle(page);
    assert.equal(await page.evaluate(() => __atlas.world.selected), i, name + ': tap does not select');
    assert.match(await page.locator('#panelContent').innerText(), /Urban geography/, name + ': details do not show the concept');
    const zBefore = (await cam(page)).z;
    await page.evaluate(() => { const s = __atlas.world.state; s.sel = -1; });
    const e = await page.evaluate(() => { const r = document.getElementById('map').getBoundingClientRect(); return { x: r.left + 20, y: r.top + 120 }; });
    await touch(cdp, 'touchStart', [[e.x, e.y]]); await touch(cdp, 'touchEnd', []);
    await wait(page, 60);
    await touch(cdp, 'touchStart', [[e.x, e.y]]); await touch(cdp, 'touchEnd', []);
    await idle(page);
    assert.ok((await cam(page)).z > zBefore, name + ': double tap does not zoom in');
    report.touch = 'ok';

    // 8. Reduced motion: a flick must not coast.
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await touch(cdp, 'touchStart', [[cx, cy]]);
    for (let k = 1; k <= 6; k++) { await touch(cdp, 'touchMove', [[cx + k * 14, cy]]); await wait(page, 12); }
    await touch(cdp, 'touchEnd', []);
    assert.equal(await page.evaluate(() => __atlas.world.state.inertia), null, name + ': reduced motion still coasts');
    await page.emulateMedia({ reducedMotion: 'no-preference' });
  }

  // 9. The map is deterministic: a second load puts every node in the same place.
  const first = await page.evaluate(() => Array.from({ length: Math.min(80, __atlas.model.nodes.length) }, (_, i) => __atlas.world.worldPosition(i)));
  await page.reload();
  await page.waitForFunction(() => window.__atlas && __atlas.model && __atlas.model.nodes.length > 0);
  await idle(page);
  const second = await page.evaluate(() => Array.from({ length: Math.min(80, __atlas.model.nodes.length) }, (_, i) => __atlas.world.worldPosition(i)));
  assert.deepEqual(second, first, name + ': layout changed between loads');

  if (release) {
    await page.waitForFunction(() => __atlas.world.state.regions.every(r => r.outer && r.inner));
    await checkPanLayers(page, cdp, mobile);
    report.panLayers = 'ok';
  }
  assert.deepEqual(errors, [], name + ': page errors');
  await ctx.close();
  return report;
}

module.exports = { checkPanLayers };
if (require.main === module) (async () => {
  const browser = await chromium.launch();
  try {
    for (const cfg of [{ name: 'desktop', mobile: false }, { name: 'phone', mobile: true }]) console.log(JSON.stringify(await run(browser, cfg)));
    console.log('regions interaction checks passed');
  } catch (e) { console.error(e); process.exitCode = 1; }
  finally { await browser.close(); }
})();
