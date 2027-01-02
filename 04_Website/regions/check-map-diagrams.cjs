// Diagrams on the map: the concept box links to them, a figure opens on the map, and its labels open their own concept.
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(__dirname, 'dist/index.html')).href;
const CALCITE = 'G003546', FELDSPAR = 'G001581', FIGURE = 'VIS-A001';

(async () => {
  const browser = await chromium.launch(backend.launch);
  const errors = [];
  try {
    for (const options of [{ viewport: { width: 1366, height: 850 } }, { viewport: { width: 1180, height: 820 }, hasTouch: true, isMobile: true }, { viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true }]) {
      const name = options.viewport.width + ' wide';
      const page = await (await browser.newContext(options)).newPage();
      page.on('pageerror', e => errors.push(e.message));
      await backend.navigate(page, url);
      await page.waitForFunction(() => window.__atlas?.model && window.__atlas.mapDiagrams, null, { timeout: 120000 });
      const press = async locator => options.hasTouch ? locator.tap() : locator.click();
      const at = async (x, y) => options.hasTouch ? page.touchscreen.tap(x, y) : page.mouse.click(x, y);
      await page.evaluate(id => __atlas.locate(id), CALCITE);
      await page.waitForTimeout(1200);
      assert.equal(await page.locator('#inspector figure.diagram, .concept-window figure.diagram, .diagram-window').count(), 0, name + ': no figure in the concept box');
      assert(await page.locator('.md-lines path.strong').count(), name + ': a line ties the concept to its triangle');
      await press(page.locator('.diagram-link[data-diagram="' + FIGURE + '"]:visible'));
      const item = page.locator('.md-item[data-diagram="' + FIGURE + '"]');
      await item.waitFor(); await page.waitForTimeout(1200);
      for (const [part, concept] of [['calcite', CALCITE], ['feldspar', FELDSPAR]]) { // the figure's own concept opens too
        const b = await item.locator('.part[data-part="' + part + '"] .hit').boundingBox();
        await at(b.x + b.width / 2, b.y + b.height / 2);
        const card = page.locator('.peek.open'); await card.waitFor();
        const r = await card.boundingBox(); await at(r.x + 40, r.y + 20);
        await page.waitForFunction(id => __atlas.world.selected >= 0 && __atlas.model.nodes[__atlas.world.selected].id === id, concept, { timeout: 5000 });
        await page.waitForTimeout(900);
        // Bring the figure back on screen before the next label.
        await page.evaluate(id => __atlas.mapDiagrams.put(id), FIGURE); await page.waitForTimeout(900);
      }
      await page.context().close();
    }
    assert.deepEqual(errors, []);
    console.log('diagrams on the map: box links, ties and labels passed');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
