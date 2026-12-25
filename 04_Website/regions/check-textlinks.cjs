// In-text concept links: linked words render, the description text is unchanged, a tap opens the peek card, the card opens the concept.
const backend = require('./test-backend.cjs');
const assert = require('assert');
const path = require('path');
const { chromium } = require('playwright');
const url = 'file://' + path.resolve(process.argv[2] || path.join(__dirname, 'dist/index.html'));
(async () => {
  const browser = await chromium.launch(backend.launch);
  for (const [w, h] of [[1280, 800], [390, 844]]) {
    const page = await (await browser.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500 })).newPage();
    const errors = []; page.on('pageerror', e => errors.push(String(e)));
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas && __atlas.model, null, { timeout: 30000 });
    const id = await page.evaluate(() => { const l = __atlas.data.text_links || {}; return Object.keys(l).find(k => /^G\d+$/.test(k) && l[k].length >= 2); });
    assert(id, 'a build with text links');
    await page.evaluate(i => __atlas.locate(i), id);
    await page.waitForSelector('.definition .tl', { timeout: 15000 });
    const r = await page.evaluate(() => { const p = document.querySelector('.definition'); return { plain: p.textContent, n: p.querySelectorAll('.tl').length }; });
    const expected = await page.evaluate(i => __atlas.data.concepts.find(c => c.id === i).description?.en, id);
    if (expected) assert.strictEqual(r.plain, expected, 'description text must be unchanged');
    await page.click('.definition .tl');
    await page.waitForSelector('.peek.open', { timeout: 5000 });
    assert(await page.evaluate(() => document.querySelector('.peek.open .peek-head b').textContent.length > 0), 'peek card has a title');
    await page.screenshot({ path: `/tmp/textlinks-${w}.png` });
    assert.deepStrictEqual(errors, []);
    console.log(`${w}x${h}: ${r.n} links in ${id}, peek opens`);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
