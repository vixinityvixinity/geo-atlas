const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const claims = require('../03_Atlas_Core/data/claims.json');
const findings = require('../03_Atlas_Core/data/scientific_findings.json');
const originals = require('../03_Atlas_Core/data/finding_sources.json');
const url = pathToFileURL(path.join(__dirname, 'dist', 'index.html')).href;
const covers = (row, id) => row.subject === id || row.related === id;

async function check(page, touch) {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.setDefaultTimeout(8000);
  await page.goto(url);
  const activate = locator => touch ? locator.tap() : locator.click();
  async function openConcept(id) {
    await activate(page.locator('#searchTrigger'));
    const input = page.getByRole('searchbox');
    await input.fill(id);
    await input.press('Enter');
    await page.waitForFunction(id => selected === id, id);
  }

  const panel = page.locator('#panelContent');
  const references = panel.locator('details.inspector-section').filter({
    has: page.getByText('References', {exact: true}),
  });
  const toggle = references.locator(':scope > summary', {hasText: 'References'});
  const isOpen = () => references.evaluate(section => section.open);
  if (touch) await activate(page.locator('#sheetToggle'));
  await activate(page.locator('#cross'));
  await openConcept('G000015');
  for (const label of ['Overview', 'Parent and subtopics', 'Connections']) {
    const heading = panel.locator('details.inspector-section > summary').filter({hasText: label});
    const section = heading.locator('..');
    assert.equal(await section.evaluate(details => details.open), false);
    await activate(heading);
    assert.equal(await section.evaluate(details => details.open), true);
    await activate(heading);
    assert.equal(await section.evaluate(details => details.open), false);
  }
  for (const id of ['G000017', 'G000025', 'G000026', 'G000039', 'G000052']) {
    await openConcept(id);
    const rows = claims.filter(row => covers(row, id));
    const audited = rows.filter(row => row.graph_policy === 'audited');
    if (audited.length || findings.some(row => covers(row, id))) {
      assert.equal(await isOpen(), false);
      assert.equal(await references.getByRole('heading', {level: 4}).count(), 0);
      if (touch) await toggle.tap();
      else await toggle.press('Enter');
      assert.equal(await isOpen(), true);
    } else {
      assert.equal(await references.count(), 0);
    }
    assert.equal(await references.getByRole('heading', {name: 'Textbook claims'}).count(), Number(audited.length > 0));
    const text = await panel.textContent();
    for (const claim of rows) {
      assert.equal(await references.getByText(claim.statement, {exact: true}).count(),
        Number(claim.graph_policy === 'audited'), claim.id);
      if (claim.reason) assert.ok(!text.includes(claim.reason), claim.id);
    }
  }

  await references.getByRole('heading', {name: 'Scientific findings'}).waitFor();
  await activate(toggle);
  assert.equal(await isOpen(), false);
  assert.equal(await references.getByRole('heading', {level: 4}).count(), 0);
  await activate(toggle);
  // Findings from the independent review (FND-C...) correct a textbook claim and carry no original quote.
  const rows = findings.filter(row => covers(row, 'G000052') && originals.some(o => o.id === row.id));
  assert.equal(rows.length, 4);
  for (const finding of rows) {
    const entry = references.locator('details').filter({
      has: page.getByText(finding.statement, {exact: true}),
    });
    await activate(entry.locator('summary'));
    const original = originals.find(row => row.id === finding.id);
    assert.equal(await entry.locator('blockquote[lang="th"]').innerText(), original.quote);
    await entry.getByText('Original textbook wording · scan verified', {exact: true}).waitFor();
    assert.deepEqual(await entry.getByRole('link').evaluateAll(links => links.map(link => link.getAttribute('href'))),
      finding.scientific_sources.map(source => source.url));
  }

  // Use in-memory records to cover states absent from the approved dataset.
  await page.evaluate(([missing, mismatch, pending]) => {
    data.finding_sources = data.finding_sources.filter(row => row.id !== missing);
    data.finding_sources.find(row => row.id === mismatch).claim_sha256 = 'mismatch';
    data.finding_sources.find(row => row.id === pending).scan_status = 'pending';
  }, rows.slice(0, 3).map(row => row.id));
  await openConcept('G000052');
  assert.equal(await isOpen(), false);
  await activate(toggle);
  for (const [index, finding] of rows.slice(0, 3).entries()) {
    const entry = references.locator('details').filter({
      has: page.getByText(finding.statement, {exact: true}),
    });
    await activate(entry.locator('summary'));
    const label = index === 2 ? 'Original textbook wording · scan pending' : 'Original wording unavailable';
    await entry.getByText(label, {exact: true}).waitFor();
    assert.equal(await entry.locator('blockquote').count(), Number(index === 2));
    assert.equal(await entry.getByRole('link').count(), finding.scientific_sources.length);
  }
  assert.deepEqual(errors, []);
  console.log(`References passed (${touch ? 'touch' : 'desktop'})`);
}

(async () => {
  const browser = await chromium.launch({executablePath: process.env.ATLAS_CHROME || undefined});
  try {
    for (const touch of [false, true]) {
      const viewport = touch ? {width: 390, height: 844} : {width: 1440, height: 900};
      const page = await browser.newPage({viewport, isMobile: touch, hasTouch: touch});
      await check(page, touch);
      await page.close();
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
