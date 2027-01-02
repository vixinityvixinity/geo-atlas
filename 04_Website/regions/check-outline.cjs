// Outline view: names keep the normal map's places and never overlap; tap, area tap and a drawn loop mark;
// labels, backup and reload keep the data; the map comes back when it is turned off.   node check-outline.cjs
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;

(async () => {
  const browser = await chromium.launch(backend.launch);
  try {
    const page = await browser.newPage({ viewport: { width: 1180, height: 820 }, hasTouch: true, reducedMotion: 'reduce', acceptDownloads: true });
    const errors = []; page.on('pageerror', e => errors.push(e.message));
    const open = async () => { await page.goto(url); await page.waitForFunction(() => window.__atlas?.model && __atlas.outline, null, { timeout: 90000 }); await page.waitForTimeout(1500); };
    const note = () => page.locator('.study-note span').textContent();
    const marked = state => page.evaluate(s => Object.values(__atlas.outline.study.data().marks).filter(m => m[0] === s).length, state);
    const settle = () => page.waitForTimeout(600);
    // Study mode starts in the View menu; while it is on, its own button in the corner turns it off.
    const study = async () => { if (await page.locator('.outline-tool').isVisible()) return page.tap('.outline-tool'); await page.tap('.view-tool'); await page.tap('.study-toggle'); };
    const view = z => page.evaluate(z => {
      const W = __atlas.world, S = W.state, i = S.regions.filter(r => r.depth === 1).sort((a, b) => b.count - a.count)[0].v;
      W.flyTo({ x: S.hx[i], y: S.hy[i], z }, { instant: true }); W.invalidate();
    }, z);
    await open();
    await study(); await settle();
    assert.match(await note(), /^0 studied of [\d,]+$/);
    for (const z of [0.6, 2]) {
      await view(z); await settle();
      const r = await page.evaluate(() => {
        const S = __atlas.world.state, rects = __atlas.outline.rects();
        const moved = [...S.labels].filter(([i, l]) => l.on).filter(([i, l]) => { const p = __atlas.world.position(i), q = rects.find(r => r.i === i); return !q || Math.hypot(q.x0 - p.x - l.dx, q.y0 - p.y - l.dy) > 1; }).length;
        const own = rects.filter(q => !S.labels.get(q.i)?.on);
        const overlaps = own.filter(a => rects.some(b => a !== b && a.x0 < b.x1 - 0.5 && b.x0 < a.x1 - 0.5 && a.y0 < b.y1 - 0.5 && b.y0 < a.y1 - 0.5)).length;
        return { moved, overlaps, own: own.length, shared: rects.length - own.length };
      });
      assert.equal(r.moved, 0, 'a name left the place the normal map gives it at zoom ' + z);
      assert.equal(r.overlaps, 0, 'added names overlap at zoom ' + z);
      assert.ok(r.shared > 3 && (z < 1 || r.own > 20), JSON.stringify(r));
    }
    // A tap marks one concept without opening it; Undo takes it back.
    const one = await page.evaluate(() => __atlas.outline.rects().find(r => !r.area && !r.label && r.x0 > 450 && r.x1 < 1000 && r.y0 > 150 && r.y1 < 550));
    const tapAt = r => page.touchscreen.tap((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2);
    await tapAt(one); await settle();
    assert.equal(await marked(1), 1);
    assert.equal(await page.evaluate(() => __atlas.world.selected), -1, 'marking opened a concept');
    await page.tap('[data-do="undo"]'); assert.equal(await marked(1), 0);
    // A loop marks everything in it with the chosen state.
    await page.tap('[data-state="2"]'); await page.tap('[data-do="circle"]');
    const before = await page.evaluate(() => ({ ...__atlas.world.camera }));
    await page.mouse.move(500, 250); await page.mouse.down();
    for (const [x, y] of [[850, 250], [850, 500], [500, 500], [500, 260]]) await page.mouse.move(x, y, { steps: 8 });
    await page.mouse.up(); await settle();
    const circled = await marked(2);
    assert.ok(circled > 5, 'loop marked ' + circled);
    assert.deepEqual(await page.evaluate(() => ({ ...__atlas.world.camera })), before, 'the loop moved the map');
    await page.tap('[data-do="circle"]');
    // An area name marks its whole area.
    await page.tap('[data-state="3"]');
    await page.evaluate(() => __atlas.world.fit()); await page.waitForTimeout(1200);
    const area = await page.evaluate(() => __atlas.outline.rects().find(r => r.area && __atlas.model.nodes[r.i].label.en === 'Physical geography'));
    await tapAt(area); await settle();
    assert.ok(await marked(3) > 100, 'area planned');
    // The reader's own label.
    await page.tap('[data-do="label"]');
    await page.touchscreen.tap(1000, 200); await page.fill('.study-label', 'Revise on Friday'); await page.keyboard.press('Enter'); await settle();
    assert.ok(await page.evaluate(() => __atlas.outline.rects().some(r => r.label === 'Revise on Friday')));
    await page.tap('[data-do="label"]');
    // Kept after a reload, and a backup loads back into an empty browser.
    const planned = await marked(3);
    await open(); await study(); await settle();
    assert.equal(await marked(3), planned);
    await page.tap('[data-do="more"]');
    const [download] = await Promise.all([page.waitForEvent('download'), page.tap('[data-do="backup"]')]);
    const saved = fs.readFileSync(await download.path(), 'utf8');
    await page.evaluate(() => localStorage.clear()); await open(); await study(); await settle();
    assert.equal(await marked(3), 0);
    await page.locator('.study-menu input').setInputFiles({ name: 'study.json', mimeType: 'application/json', buffer: Buffer.from(saved) }); await settle();
    assert.equal(await marked(3), planned);
    assert.equal(await page.evaluate(() => __atlas.outline.study.labels().length), 1);
    // Clear all marks empties them, keeps the label, and can be undone.
    await page.tap('[data-do="more"]'); await page.tap('[data-do="clear"]'); await settle();
    assert.equal(await marked(1) + await marked(2) + await marked(3), 0);
    assert.equal(await page.evaluate(() => __atlas.outline.study.labels().length), 1);
    await page.tap('[data-do="undo"]'); await settle();
    assert.equal(await marked(3), planned);
    await study(); await settle();
    assert.equal(await page.evaluate(() => getComputedStyle(document.querySelector('.skeleton')).visibility), 'hidden');
    assert.deepEqual(errors, []);
    console.log('outline view: ok');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exit(1); });
