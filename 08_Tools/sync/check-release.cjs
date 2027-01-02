// Test the actual immutable package. The legacy page uses different asset metadata.
const assert = require('node:assert/strict');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const labsArchived = require('../../03_Atlas_Core/data/assets.json')
  .filter(a => a.kind === 'simulation').every(a => a.status === 'archived');

async function check(browser, mobile) {
  const page = await browser.newPage({
    viewport: mobile ? {width: 390, height: 844} : {width: 1440, height: 900},
    isMobile: mobile, hasTouch: mobile
  });
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const url = pathToFileURL(path.resolve(process.env.ATLAS_RELEASE_DIST, 'index.html'));
  await page.goto(url.href);
  await page.waitForFunction(() => window.__atlas?.model?.nodes.length);
  const activate = el => mobile ? el.tap() : el.click();
  // Phone shows a concept in the bottom sheet; desktop opens it in its own window and closes Search.
  const detail = mobile ? '#panelContent' : '.concept-window.front .concept-body';
  const label = await page.evaluate(() =>
    JSON.parse(document.querySelector('#atlas-data').textContent).concepts
      .find(c => c.id === 'G000001').label);
  assert.ok(label.en && label.th);
  await activate(page.locator('#searchTrigger'));
  for (const query of [label.en, label.th, 'G000001']) {
    await page.locator('#search').fill(query);
    await page.locator('#panelContent .concept-list button')
      .filter({hasText: label.en}).first().waitFor({state: 'visible'});
  }
  // The label-language switch lives in the View menu and must survive closing it.
  const langSwitch = page.locator('.lang-switch'), view = page.locator('.view-tool');
  await activate(view);
  await activate(langSwitch);
  assert.equal(await langSwitch.getAttribute('aria-pressed'), 'true');
  const reset = page.getByRole('button', {name: 'Reset position'});
  await page.keyboard.press('Escape');
  assert.equal(await langSwitch.count(), 0);
  await activate(view);
  assert.equal(await langSwitch.getAttribute('aria-pressed'), 'true');
  await activate(langSwitch);
  await page.keyboard.press('Escape');
  await page.evaluate(() => { location.hash = 'G000015'; });
  await page.waitForFunction(() => __atlas.world.selected >= 0);
  await activate(reset);
  await page.waitForFunction(() => {
    const w = __atlas.world, s = w.state;
    return !location.hash && !s.anim && !s.inertia && w.selected === -1 &&
      Math.abs(w.camera.z - s.fitZ) < 1e-6 &&
      Math.abs(w.camera.x - (s.bounds.minX + s.bounds.maxX) / 2) < 1e-4 &&
      Math.abs(w.camera.y - (s.bounds.minY + s.bounds.maxY) / 2) < 1e-4;
  });
  assert.equal(await page.locator('#sheetToggle').getAttribute('aria-expanded'), 'false');
  assert.equal(await page.locator('#inspector').isVisible(), false, 'no panel after reset');
  for (const key of ['claims', 'scientific_findings']) {
    const statement = await page.evaluate(async key => {
      await __atlas.loadEvidence();
      const data = __atlas.data;
      const ids = new Set(__atlas.model.nodes.map(n => n.id));
      const row = data[key].find(r => ids.has(r.subject) &&
        (key !== 'claims' || r.graph_policy === 'audited'));
      __atlas.locate(row.subject);
      return row.statement;
    }, key);
    const refs = page.locator(detail + ' details.inspector-section')
      .filter({has: page.getByText('References', {exact: true})});
    if (!await refs.evaluate(d => d.open)) await activate(refs.locator(':scope > summary')); // sections start open
    await refs.getByText(statement, {exact: true}).first().waitFor({state: 'visible'});
  }
  const concepts = require('../../03_Atlas_Core/data/concepts.json');
  for (const id of ['G000001', 'G000016', 'G000052', 'G000010']) {
    const concept = concepts.find(c => c.id === id);
    await page.evaluate(id => __atlas.locate(id), id);
    const description = concept.description;
    const panel = page.locator(detail);
    assert.equal(await panel.locator('.definition').textContent(),
      description?.en || concept.summary || 'No description available.');
    const sources = panel.locator('.description-sources');
    assert.equal(await sources.count(), description ? 1 : 0);
    if (!description) continue;
    // How the text was made is bookkeeping: it sits under the closed Details section, not beside the text.
    assert.match(await panel.locator('.inspector-section[data-key="Details"]').textContent(), /model-drafted, source-checked/);
    for (const source of Object.values(description.sources)) {
      if (source.kind === 'core_claim') {
        const summary = sources.locator('details').filter({hasText: source.claim_id}).locator(':scope > summary');
        await activate(summary);
        assert.ok(await summary.locator('..').locator('p').first().isVisible());
      } else {
        const link = sources.locator('a').filter({hasText: String(source.revision)});
        assert.equal(await link.getAttribute('href'), source.url);
        assert.ok((await link.textContent()).includes(source.license));
      }
    }
  }
  await page.evaluate(() => __atlas.locate('G000015'));
  if (labsArchived) { // GeoLab V1 (06_GeoLab/ARCHIVED.md): no trace of it on the page or in the package
    await page.locator(detail + ' .definition').waitFor();
    assert.equal(await page.locator('#labsTool').isHidden(), true);
    assert.equal(await page.locator('.lab-tile, .lab-window, .lab-card').count(), 0);
    assert.doesNotMatch(await page.locator(detail).textContent(), /Dune Wind Lab|GeoLab/);
    assert.equal(fs.existsSync(path.resolve(process.env.ATLAS_RELEASE_DIST, 'geolab')), false);
  } else {
    await activate(page.getByRole('button', {name: 'Open Dune Wind Lab'}));
    await page.locator('.lab-window iframe.lab-frame, .lab-card iframe.lab-frame').waitFor({state: 'visible'});
    await page.frameLocator('iframe.lab-frame').locator('canvas').first().waitFor({state: 'attached'});
    assert.ok(page.frames().some(f => f.url() === new URL('geolab/dune-wind-lab.html', url).href));
  }
  assert.deepEqual(errors, []);
  await page.close();
  console.log(mobile ? 'Phone PASS' : 'Desktop PASS');
}

(async () => {
  const browser = await chromium.launch({executablePath: process.env.ATLAS_CHROME});
  try {
    await check(browser, false);
    await check(browser, true);
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
