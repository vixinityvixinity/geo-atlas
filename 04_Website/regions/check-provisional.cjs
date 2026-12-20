// Checks that single-model (provisional) concepts and findings are marked in the inspector, and reviewed ones are not.
// node check-provisional.cjs   (needs: python ../build_regions.py --core-only --out dist)
'use strict';
const backend = require('./test-backend.cjs');
const path = require('path'), fs = require('fs'), { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const core = process.env.ATLAS_CORE_DIR || path.join(__dirname, '../../03_Atlas_Core/data');
const rd = f => JSON.parse(fs.readFileSync(path.join(core, f), 'utf8'));
const concepts = rd('concepts.json'), findings = rd('scientific_findings.json');
const withFinding = new Set(findings.filter(f => f.review_level === 'single-model').map(f => f.subject));
const prov = concepts.find(c => c.review_level === 'single-model' && withFinding.has(c.id));
const plain = concepts.find(c => c.review_level !== 'single-model');
if (!prov || !plain) { console.error('FAIL: no provisional/reviewed concept pair in Core'); process.exit(1); }
(async () => {
  const browser = await chromium.launch(backend.launch), page = await browser.newPage({ viewport: { width: 1440, height: 900 } }), fails = [];
  page.on('pageerror', e => fails.push(String(e)));
  await backend.navigate(page, 'file://' + path.join(__dirname, 'dist/index.html') + '?data=core');
  await page.waitForFunction(() => window.__atlas && window.__atlas.model, null, { timeout: 120000 });
  for (const [c, expect] of [[prov, true], [plain, false]]) {
    const r = await page.evaluate(async id => {
      const a = window.__atlas, i = a.model.nodes.findIndex(n => n.id === id);
      a.world.select ? a.world.select(i) : a.focusOn(i);
      await new Promise(r => setTimeout(r, 300));
      const w = document.querySelector('.concept-window.front') || document; // desktop: the concept's own window
      return { note: w.querySelectorAll('.provisional-note').length + [...w.querySelectorAll('.description-sources p')].filter(p => /^provisional/i.test(p.textContent)).length, marked: w.querySelectorAll('details.provisional').length };
    }, c.id);
    if (expect && !(r.note === 1 && r.marked >= 1)) fails.push(c.id + ' provisional not marked ' + JSON.stringify(r));
    if (!expect && (r.note || r.marked)) fails.push(c.id + ' reviewed concept wrongly marked ' + JSON.stringify(r));
  }
  await browser.close();
  if (fails.length) { console.error('FAIL\n' + fails.join('\n')); process.exit(1); }
  console.log('provisional markers ok');
})();
