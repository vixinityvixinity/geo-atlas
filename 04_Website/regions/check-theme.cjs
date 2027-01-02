// Light/dark setting and phone start view, on the built page.   node check-theme.cjs   (build first)
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;
const theme = page => page.evaluate(() => ({ root: document.documentElement.dataset.theme === 'dark', map: __atlas.world.state.dark,
  scheme: getComputedStyle(document.documentElement).colorScheme, bar: document.querySelector('meta[name="theme-color"]').content }));
// The browser reports a changed device setting on its next frame.
const device = async (page, colorScheme) => { await page.emulateMedia({ colorScheme }); await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))); };
const both = async (page, dark, note) => assert.deepEqual(await theme(page),
  { root: dark, map: dark, scheme: dark ? 'dark' : 'light', bar: dark ? '#111b1b' : '#f5f4ee' }, note);
const ready = page => page.waitForFunction(() => window.__atlas?.model?.nodes.length && !__atlas.world.state.raf);

(async () => {
  const browser = await chromium.launch(backend.launch);
  // Real iPhone Safari sizes with the browser bars showing: the whole atlas and every branch name must fit.
  for (const [width, height] of [[375, 548], [390, 664], [430, 739]]) {
    const page = await browser.newPage({ viewport: { width, height }, isMobile: true, hasTouch: true, colorScheme: 'dark' });
    await page.goto(url); await ready(page);
    await both(page, true, 'a dark phone starts dark');
    const v = await page.evaluate(() => {
      const w = __atlas.world, s = w.state, xs = [], ys = [];
      for (let i = 0; i < s.N; i++) { const p = w.position(i); xs.push(p.x); ys.push(p.y); }
      const names = [...s.labels.values()].filter(l => l.on && l.kind === 0), hit = document.getElementById('searchTrigger').getBoundingClientRect();
      // A branch is named either by the map or under its drawing, never both.
      const drawn = [...document.querySelectorAll('.rv-cat:not([hidden]):not(.faded) span')];
      for (const e of drawn) names.push({ size: parseFloat(getComputedStyle(e).fontSize) });
      return { x: [xs.reduce((a, b) => Math.min(a, b)), xs.reduce((a, b) => Math.max(a, b))], y: [ys.reduce((a, b) => Math.min(a, b)), ys.reduce((a, b) => Math.max(a, b))],
        limit: s.H - s.inset, W: s.W, names: names.length, size: Math.max(...names.map(l => l.size)),
        search: [hit.top - 2, hit.bottom + 2].every(y => document.elementFromPoint(hit.left + hit.width / 2, y)?.closest('#searchTrigger')) };
    });
    assert.ok(v.x[0] >= 0 && v.x[1] <= v.W && v.y[0] >= 0 && v.y[1] <= v.limit, 'whole atlas in view ' + JSON.stringify(v));
    assert.equal(v.names, 6); assert.ok(v.size <= 14, 'phone branch names stay small'); assert.ok(v.search, 'Search keeps a full touch area');
    await page.close();
  }
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: 'light' }), page = await context.newPage();
  await page.goto(url); await ready(page); await both(page, false, 'light device');
  await device(page, 'dark'); await both(page, true, 'follows a live change');
  const toggle = page.getByRole('button', { name: 'Dark mode' });
  await toggle.click(); await both(page, false, 'explicit light');
  await page.reload(); await ready(page); await both(page, false, 'explicit choice survives reload');
  await page.getByRole('button', { name: 'Dark mode' }).click(); await both(page, true, 'back to the device setting');
  await device(page, 'light'); await both(page, false, 'and follows it again');
  // Brightness and contrast: a closed drop-down under Dark mode, separate values per mode; one root filter, remembered.
  const filter = () => page.evaluate(() => document.documentElement.style.filter), sliders = page.locator('.display-row input'), reset = page.locator('.display-reset'), box = page.locator('.display-adjust');
  const dark = () => page.getByRole('button', { name: 'Dark mode' }).click();
  await device(page, 'light'); await both(page, false, 'light for the slider check');
  assert.ok(await box.isVisible()); assert.equal(await box.evaluate(e => e.open), false, 'closed by default');
  await box.locator('summary').click();
  assert.equal(await filter(), '', 'no filter at the defaults'); assert.ok(await reset.isDisabled());
  await sliders.nth(0).fill('80'); await sliders.nth(1).fill('120');
  assert.equal(await filter(), 'brightness(80%) contrast(120%)', 'works in light mode');
  await dark(); await both(page, true, 'dark');
  assert.equal(await filter(), '', 'dark keeps its own default'); assert.equal(await sliders.nth(0).inputValue(), '100');
  await sliders.nth(0).fill('90');
  assert.equal(await filter(), 'brightness(90%) contrast(100%)');
  await dark(); assert.equal(await filter(), 'brightness(80%) contrast(120%)', 'light value untouched');
  await dark(); await page.reload(); await ready(page);
  assert.equal(await filter(), 'brightness(90%) contrast(100%)', 'remembered on this device');
  await box.locator('summary').click(); assert.equal(await sliders.nth(0).inputValue(), '90');
  await reset.click(); assert.equal(await filter(), '');
  await dark(); assert.equal(await filter(), 'brightness(80%) contrast(120%)', 'reset only changes the current mode');
  await reset.click(); assert.equal(await filter(), ''); assert.equal(await page.evaluate(() => localStorage.getItem('geography-atlas-display')), null);
  assert.equal(await page.locator('meta[name="darkreader-lock"]').count(), 1);
  await browser.close(); console.log('PASS theme and phone start view');
})().catch(e => { console.error(e); process.exit(1); });
