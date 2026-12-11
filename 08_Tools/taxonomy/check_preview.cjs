// Desktop and phone-sized checks of both previews. node check_preview.cjs <preview out dir> [out.json] [shots dir]
// ATLAS_PLAYWRIGHT = path to playwright, ATLAS_CHANNEL = browser channel (for example msedge).
'use strict';
const path = require('path'), fs = require('fs'), { pathToFileURL } = require('url');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const views = { desktop: { viewport: { width: 1440, height: 900 } }, phone: { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 } };
(async () => {
  const [dir, outFile, shots] = process.argv.slice(2);
  const browser = await chromium.launch(process.env.ATLAS_CHANNEL ? { channel: process.env.ATLAS_CHANNEL } : {}), out = {}, fails = [];
  for (const variant of ['original', 'revised']) for (const [vn, opt] of Object.entries(views)) {
    const ctx = await browser.newContext(opt), page = await ctx.newPage(), errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    const t0 = Date.now();
    await page.goto(pathToFileURL(path.resolve(dir, variant, 'dist/index.html')).href + '?data=core');
    await page.waitForFunction(() => window.__atlas && window.__atlas.model, null, { timeout: 60000 });
    const readyMs = Date.now() - t0;
    await page.waitForTimeout(600);
    const run = async () => page.evaluate(() => { const m = window.__atlas.world.metrics(); return { nodes: m.nodes, labels: m.labels, labelOverlaps: m.labelOverlaps, labelsUnderControls: m.labelsUnderControls }; });
    const overview = await run();
    if (shots) await page.screenshot({ path: path.join(shots, variant + '-' + vn + '-overview.png') });
    await page.evaluate(() => window.__atlas.focusOn(window.__atlas.model.nodes.findIndex(n => n.id === 'G000046')));
    await page.waitForTimeout(1800);
    const tourism = await run();
    if (shots) await page.screenshot({ path: path.join(shots, variant + '-' + vn + '-tourism.png') });
    // Contested classifications: footnote with every view, and the concept listed under both parents.
    let notes = 0;
    if (variant === 'revised') {
      const noted = await page.evaluate(() => window.__atlas.model.nodes.filter(n => n.concept && n.concept.classification_note).map(n => ({ i: n.i, label: n.label.en, parents: n.concept.classification_note.views.map(v => window.__atlas.model.index.get(v.parent)) })));
      for (const c of noted) {
        await page.evaluate(i => window.__atlas.locate(i), c.i);
        const foot = await page.locator('.footnote p').count();
        if (foot < c.parents.length + 1) fails.push(variant + ' ' + vn + ': footnote missing for ' + c.label);
        if (shots && c.label === 'Jainism') { await page.waitForTimeout(1200); await page.locator('.footnote').scrollIntoViewIfNeeded(); await page.screenshot({ path: path.join(shots, vn + '-footnote.png') }); }
        for (const p of c.parents) {
          await page.evaluate(p => window.__atlas.focusOn(p), p);
          if (!(await page.locator('.cluster-list').innerText()).includes(c.label)) fails.push(variant + ' ' + vn + ': ' + c.label + ' not listed under one of its parents');
        }
        notes++;
      }
      if (!notes) fails.push(variant + ' ' + vn + ': no classification notes found');
    }
    const bench = await page.evaluate(() => window.__atlas.world.benchmark(2));
    out[variant + ' ' + vn] = { readyMs, footnotes: notes, overview, tourism, drawMsP95: bench.drawMsP95, frameMsP95: bench.frameMsP95, errors: errors.length };
    if (errors.length) fails.push(variant + ' ' + vn + ': ' + errors[0]);
    if (overview.labelOverlaps || tourism.labelOverlaps) fails.push(variant + ' ' + vn + ': label overlaps');
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(out, null, 1));
  if (outFile) fs.writeFileSync(outFile, JSON.stringify(out, null, 1) + '\n');
  if (fails.length) { console.error('FAIL\n' + fails.join('\n')); process.exit(1); }
})();
