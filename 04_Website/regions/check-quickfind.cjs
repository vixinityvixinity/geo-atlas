// Quick find: hold a pen on empty map or type on the map -> a field opens there; the search column returns when the last window closes.
//   node check-quickfind.cjs   (build first: python ../build_regions.py)
'use strict';
const backend = require('./test-backend.cjs');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;
const wait = (page, ms) => page.waitForTimeout(ms);
(async () => {
  const browser = await chromium.launch(backend.launch);
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage(), errors = [];
  page.on('pageerror', e => errors.push(String(e.message)));
  await backend.navigate(page, url);
  await page.waitForFunction(() => window.__atlas && __atlas.model && __atlas.model.nodes.length > 0);
  const cdp = await ctx.newCDPSession(page);
  const pen = (type, x, y) => cdp.send('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1, pointerType: 'pen' });
  await page.evaluate(() => __atlas.world.select(-1, { silent: true }));
  await page.waitForFunction(() => { const s = __atlas.world.state; return !s.raf && !s.anim && !s.inertia; });
  const findEmpty = () => page.evaluate(() => { const w = __atlas.world, r = document.getElementById('map').getBoundingClientRect(), pts = []; for (let i = 0; i < __atlas.model.nodes.length; i++) pts.push(w.position(i));
    let best = null, bd = 0; for (let y = r.height * .2; y < r.height * .8; y += 10) for (let x = r.width * .4; x < r.width - 30; x += 10) { if (document.elementFromPoint(r.left + x, r.top + y) !== document.getElementById('map')) continue; let d = 1e9; for (const p of pts) d = Math.min(d, Math.hypot(p.x - x, p.y - y)); if (d > bd) { bd = d; best = { x: r.left + x, y: r.top + y }; } } return best; });
  let empty = await findEmpty();
  assert.ok(empty, 'empty map spot');
  // 1. a pen held still on empty map opens quick find there, with recents first
  const before = await page.evaluate(() => ({ sel: __atlas.world.selected, cam: { ...__atlas.world.camera } }));
  await pen('mouseMoved', empty.x, empty.y); await pen('mousePressed', empty.x, empty.y); await wait(page, 700);
  await pen('mouseReleased', empty.x, empty.y);
  assert.ok(await page.locator('.quick input').isVisible(), 'quick find opens on hold');
  const box = await page.locator('.quick').boundingBox();
  assert.ok(Math.abs(box.x + box.width / 2 - empty.x) < 200 && box.y < empty.y + 80 && box.y + box.height > empty.y - 80, 'opens near the pen');
  assert.equal(await page.evaluate(() => document.activeElement.closest('.quick') !== null), true, 'input focused');
  const after = await page.evaluate(() => ({ sel: __atlas.world.selected, cam: { ...__atlas.world.camera } }));
  assert.deepEqual(after.cam, before.cam, 'the map did not move'); assert.equal(after.sel, before.sel);
  // 2. typing filters, choosing opens the concept and closes the field
  await page.keyboard.type('river');
  await page.waitForFunction(() => document.querySelectorAll('.quick .list-button').length > 0);
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => !document.querySelector('.quick') && document.querySelector('.concept-win, [aria-label^="Close concept"]'));
  // 3. closing the last window brings the folded search column back
  await page.evaluate(() => { __atlas.openSearch(); });
  await page.evaluate(() => document.querySelector('#inspector').classList.add('collapsed'));
  await page.locator('.win-close').first().click();
  while (await page.locator('.win-close').count()) await page.locator('.win-close').first().click();
  assert.equal(await page.evaluate(() => document.querySelector('#inspector').classList.contains('collapsed')), false, 'column returns');
  await page.waitForFunction(() => { const s = __atlas.world.state; return !s.raf && !s.anim && !s.inertia; });
  empty = await findEmpty(); // closing the window may have moved the camera: pick a spot that is empty now
  // 4. typing on the map opens it; Esc closes it; recents show next time
  await page.evaluate(() => document.getElementById('map').focus());
  await page.keyboard.press('d');
  assert.equal(await page.locator('.quick input').inputValue(), 'd');
  await page.keyboard.press('Escape'); assert.equal(await page.locator('.quick').count(), 0);
  await pen('mouseMoved', empty.x, empty.y); await pen('mousePressed', empty.x, empty.y); await wait(page, 700); await pen('mouseReleased', empty.x, empty.y);
  assert.ok(await page.locator('.quick .quick-head').first().innerText() === 'Recent', 'recents listed before typing');
  // 5. a short pen tap does not open it
  await page.keyboard.press('Escape');
  await pen('mousePressed', empty.x, empty.y); await wait(page, 80); await pen('mouseReleased', empty.x, empty.y); await wait(page, 600);
  assert.equal(await page.locator('.quick').count(), 0, 'short tap leaves it closed');
  // 3b. reaching a concept by browsing subsections folds the column too, and closing the last window returns to that subsection
  await page.evaluate(() => { const a = __atlas; a.openSearch(); document.getElementById('browseBack').click(); });
  const sub = await page.evaluate(() => { const m = __atlas.model; const l = m.nodes.find(n => n.parent >= 0 && m.nodes[n.parent].parent >= 0 && !m.nodes.some(c => c.parent === n.i)); return l ? l.parent : -1; });
  assert.ok(sub >= 0, 'a sub-heading with a leaf exists');
  {
    await page.evaluate(i => __atlas.focusOn(i), sub);
    assert.equal(await page.evaluate(() => document.querySelector('#inspector').classList.contains('collapsed')), false, 'opening a subsection does not fold');
    const title = await page.evaluate(() => document.querySelector('#panelContent h2').textContent);
    const leaf = await page.evaluate(i => { const m = __atlas.model; return m.nodes.find(n => n.parent === i && !m.nodes.some(c => c.parent === n.i))?.i ?? -1; }, sub);
    assert.ok(leaf >= 0, 'a leaf exists');
    {
      await page.evaluate(i => __atlas.locate(i), leaf);
      assert.equal(await page.evaluate(() => document.querySelector('#inspector').classList.contains('collapsed')), true, 'reaching a concept folds the column');
      assert.ok(await page.locator('#search').isVisible(), 'search bar shows while folded');
      while (await page.locator('.win-close').count()) await page.locator('.win-close').first().click();
      assert.equal(await page.evaluate(() => document.querySelector('#inspector').classList.contains('collapsed')), false);
      assert.equal(await page.evaluate(() => document.querySelector('#panelContent h2').textContent), title, 'back at the subsection');
    }
  }
  assert.deepEqual(errors, []);
  console.log('quick find: ok'); await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
