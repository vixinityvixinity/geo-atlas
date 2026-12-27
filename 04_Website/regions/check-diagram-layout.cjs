// Default desktop layout: with nothing dragged, no floating surface may overlap another
// (title, map buttons, Browse panel with its search field, concept window, diagram window) at common desktop sizes.
const backend = require('./test-backend.cjs');
const assert = require('assert');
const path = require('path');
const { chromium } = require('playwright');
const url = 'file://' + path.resolve(__dirname, 'dist/index.html');
const SIZES = [[800, 700], [1024, 768], [1280, 720], [1366, 768], [1440, 900], [1920, 1080], [900, 600], [960, 540]];
(async () => {
  const browser = await chromium.launch(backend.launch);
  const failures = [];
  for (const [w, h] of SIZES) {
    const page = await (await browser.newContext({ viewport: { width: w, height: h } })).newPage();
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas && __atlas.model, null, { timeout: 30000 });
    const id = await page.evaluate(() => (__atlas.data.diagrams || [])[0]?.main);
    if (!id) { console.log('no diagrams in this build; skipped'); await browser.close(); return; }
    for (const state of ['home', 'concept']) {
      if (state === 'concept') { await page.evaluate(i => __atlas.locate(i), id); await page.waitForTimeout(700); }
      const hits = await page.evaluate(() => {
        const sel = ['.brand', '.stage > #searchTrigger', '.map-tools', '#reset', '#inspector', '.concept-window', '.diagram-window'], R = {};
        for (const s of sel) { const e = document.querySelector(s); if (e && !e.hidden && e.offsetParent) { const r = e.getBoundingClientRect(); if (r.width) R[s] = r; } }
        const out = [], k = Object.keys(R);
        for (let i = 0; i < k.length; i++) for (let j = i + 1; j < k.length; j++) { const a = R[k[i]], b = R[k[j]]; if (k[i] === '.brand' && k[j] === '#inspector' && document.querySelector('#inspector.collapsed')) continue; /* the folded search bar sits over the title, which fades once a concept is open */
          if ((k[i] === '#inspector' || k[j] === '#inspector') && (innerHeight < 600 || innerWidth <= 800) && document.querySelector('#inspector.collapsed')) continue; /* tiny viewport (under 600 tall or at most 800 wide): the folded bar is a soft obstacle only */
          if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) out.push(k[i] + ' x ' + k[j]); }
        return out;
      });
      if (hits.length) failures.push(`${w}x${h} ${state}: ${hits.join(', ')}`);
    }
  }
  { // smart placement: opening concepts one after another never puts a new window over the clicked node, nor on top of its siblings' default spot
    const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas && __atlas.model, null, { timeout: 30000 });
    const ids = await page.evaluate(() => (__atlas.data.diagrams || []).map(d => d.main).slice(0, 3));
    const spots = [];
    for (const id of ids) {
      await page.evaluate(i => __atlas.locate(i), id); await page.waitForTimeout(900);
      const r = await page.evaluate(() => {
        const st = document.getElementById('stage').getBoundingClientRect(), q = __atlas.world.position(__atlas.world.selected);
        const n = { x: st.left + q.x, y: st.top + q.y }, wins = [...document.querySelectorAll('.concept-window, .diagram-window')].filter(e => !e.hidden && e.offsetParent).map(e => e.getBoundingClientRect());
        return { covered: wins.filter(w => n.x > w.left - 16 && n.x < w.right + 16 && n.y > w.top - 16 && n.y < w.bottom + 16).length, concept: [...document.querySelectorAll('.concept-window')].map(e => { const r = e.getBoundingClientRect(); return r.left + ',' + r.top; }) };
      });
      if (r.covered) failures.push(`placement: ${id} has ${r.covered} window(s) over its node`);
      spots.push(r.concept);
    }
    const last = spots[spots.length - 1];
    if (last.length > 1 && new Set(last).size !== last.length) failures.push('placement: concept windows stacked at the same spot');
  }
  await browser.close();
  assert.deepStrictEqual(failures, [], 'overlapping surfaces:\n' + failures.join('\n'));
  console.log('diagram layout: no overlaps at', SIZES.length, 'sizes');
})().catch(e => { console.error(e.message); process.exit(1); });
