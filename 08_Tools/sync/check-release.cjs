// Test the actual immutable package. The legacy page uses different asset metadata.
const assert = require('node:assert/strict');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');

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
  await activate(page.locator('#langToggle'));
  assert.equal(await page.locator('#langToggle').getAttribute('aria-pressed'), 'true');
  const reset = page.getByRole('button', {name: 'Reset position'});
  await activate(reset);
  assert.equal(await page.locator('#search').count(), 0);
  assert.equal(await page.locator('#langToggle').getAttribute('aria-pressed'), 'true');
  await activate(page.locator('#langToggle'));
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
  assert.equal(await page.locator('#panelContent h2').first().textContent(), 'Browse');
  for (const key of ['claims', 'scientific_findings']) {
    const statement = await page.evaluate(key => {
      const data = JSON.parse(document.getElementById('atlas-data').textContent);
      const ids = new Set(__atlas.model.nodes.map(n => n.id));
      const row = data[key].find(r => ids.has(r.subject) &&
        (key !== 'claims' || r.graph_policy === 'audited'));
      __atlas.locate(row.subject);
      return row.statement;
    }, key);
    const refs = page.locator('#panelContent details.inspector-section')
      .filter({has: page.getByText('References', {exact: true})});
    await activate(refs.locator(':scope > summary'));
    await refs.getByText(statement, {exact: true}).first().waitFor({state: 'visible'});
  }
  await page.evaluate(() => __atlas.locate('G000015'));
  await activate(page.getByRole('button', {name: 'Open Dune Wind Lab'}));
  await page.locator('#labDialog[open] #labFrame').waitFor({state: 'visible'});
  await page.frameLocator('#labFrame').locator('canvas').first().waitFor({state: 'attached'});
  assert.ok(page.frames().some(f => f.url() === new URL('geolab/dune-wind-lab.html', url).href));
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
