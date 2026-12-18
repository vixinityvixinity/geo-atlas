// Default desktop layout: with nothing dragged, no floating surface may overlap another
// (title, map buttons, Browse panel with its search field, concept window, diagram window) at common desktop sizes.
const assert = require('assert');
const path = require('path');
const { chromium } = require('playwright');
const url = 'file://' + path.resolve(__dirname, 'dist/index.html');
const SIZES = [[800, 700], [1024, 768], [1280, 720], [1366, 768], [1440, 900], [1920, 1080], [900, 600], [960, 540]];
(async () => {
  const browser = await chromium.launch();
  const failures = [];
  for (const [w, h] of SIZES) {
    const page = await (await browser.newContext({ viewport: { width: w, height: h } })).newPage();
    await page.goto(url);
    await page.waitForFunction(() => window.__atlas && __atlas.model, null, { timeout: 30000 });
    const id = await page.evaluate(() => (__atlas.data.diagrams || [])[0]?.main);
    if (!id) { console.log('no diagrams in this build; skipped'); await browser.close(); return; }
    for (const state of ['home', 'concept']) {
      if (state === 'concept') { await page.evaluate(i => __atlas.locate(i), id); await page.waitForTimeout(700); }
      const hits = await page.evaluate(() => {
        const sel = ['.brand', '.stage > #searchTrigger', '.map-tools', '#reset', '#inspector', '.concept-window', '.diagram-window'], R = {};
        for (const s of sel) { const e = document.querySelector(s); if (e && !e.hidden && e.offsetParent) { const r = e.getBoundingClientRect(); if (r.width) R[s] = r; } }
        const out = [], k = Object.keys(R);
        for (let i = 0; i < k.length; i++) for (let j = i + 1; j < k.length; j++) { const a = R[k[i]], b = R[k[j]]; if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) out.push(k[i] + ' x ' + k[j]); }
        return out;
      });
      if (hits.length) failures.push(`${w}x${h} ${state}: ${hits.join(', ')}`);
    }
  }
  await browser.close();
  assert.deepStrictEqual(failures, [], 'overlapping surfaces:\n' + failures.join('\n'));
  console.log('diagram layout: no overlaps at', SIZES.length, 'sizes');
})().catch(e => { console.error(e.message); process.exit(1); });
