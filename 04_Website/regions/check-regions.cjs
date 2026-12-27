// Browser comparison of the regions renderer against the existing world renderer, 72 to 5,000 concepts.
// node check-regions.cjs [out.json]   (needs dist builds: python ../build_regions.py ; python ../build_world.py)
'use strict';
const backend = require('./test-backend.cjs');
const path = require('path'), fs = require('fs'), { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const builds = { regions: path.join(__dirname, 'dist/index.html'), world: path.join(__dirname, '../world/dist/index.html') };
const sets = ['core', 'staged', 'records-664', 'syn-1900', 'syn-5000'];
const views = { desktop: { viewport: { width: 1440, height: 900 } }, phone: { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } };
(async () => {
  const browser = await chromium.launch(backend.launch), out = {}, fails = [];
  for (const [name, file] of Object.entries(builds)) for (const [vn, vopt] of Object.entries(views)) for (const key of sets) {
    const ctx = await browser.newContext(vopt), page = await ctx.newPage(), errors = [];
    page.on('pageerror', e => errors.push(String(e))); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    const t0 = Date.now();
    try {
      await backend.navigate(page, 'file://' + file + '?data=' + key, name === 'regions'); await page.waitForFunction(k => window.__atlas && window.__atlas.dataset === k && window.__atlas.model, key, { timeout: 120000 });
      const readyMs = Date.now() - t0;
      await page.waitForTimeout(400);
      const m = await page.evaluate(async () => { const w = window.__atlas.world; const base = w.metrics(); const bench = await w.benchmark(2); return { base, bench }; });
      // interaction: wheel zoom, drag pan, tap
      const box = await page.locator('#map').boundingBox();
      let interact = 'skipped';
      if (vn === 'desktop') { await page.mouse.move(box.x + 500, box.y + 400); await page.mouse.wheel(0, -400); await page.mouse.down(); await page.mouse.move(box.x + 400, box.y + 350, { steps: 6 }); await page.mouse.up(); await page.waitForTimeout(500); interact = await page.evaluate(() => window.__atlas.world.camera.z.toFixed(2)); }
      out[[name, vn, key].join('|')] = { readyMs, nodes: m.base.nodes, regions: m.base.regions, labels: m.base.labels, labelOverlaps: m.base.labelOverlaps, labelsUnderControls: m.base.labelsUnderControls, drawP95: m.bench.drawMsP95, frameP95: m.bench.frameMsP95, zoomAfterInteraction: interact, errors: errors.length };
      if (errors.length) fails.push(name + ' ' + vn + ' ' + key + ': ' + errors[0]);
      if (name === 'regions' && m.base.clippedOutline) fails.push('regions ' + vn + ' ' + key + ': ' + m.base.clippedOutline + ' outline points outside the cached map bitmap');
      if (name === 'regions' && (m.base.labelOverlaps || m.base.labelsUnderControls)) fails.push('regions ' + vn + ' ' + key + ': label overlaps ' + m.base.labelOverlaps + ', under controls ' + m.base.labelsUnderControls);
      if (process.env.ATLAS_SHOTS && key === 'staged') await page.screenshot({ path: path.join(process.env.ATLAS_SHOTS, name + '-' + vn + '.png') });
    } catch (e) { out[[name, vn, key].join('|')] = { error: String(e).slice(0, 160) }; if (name === 'regions') fails.push('regions ' + vn + ' ' + key + ': ' + String(e).slice(0, 120)); }
    await ctx.close();
  }
  await browser.close();
  console.table(Object.entries(out).map(([k, v]) => Object.assign({ run: k }, v)));
  if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
  if (fails.length) { console.error('FAIL\n' + fails.join('\n')); process.exit(1); }
  console.log('regions browser checks passed');
})();
