// Review checks for an ingestion preview build of Atlas World (ingest_plan.py preview + build_world.py --staged --out).
//   ATLAS_WORLD_DIST=<preview dir> ATLAS_PREVIEW_STAGED=<staged dir> node check-preview.cjs [report.json]
// Verifies, on desktop and phone viewports: every enrichment node is drawn under its planned navigation parent; assessed
// strengths reach the layout (strong links sit closer than weak ones); English and Thai search find each node; the inspector
// shows status and textbook records with locators; the phone sheet opens without horizontal overflow; no labels overlap
// in the pilot neighbourhood; no page errors. Exits 1 on any failure.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs'), path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const dist = process.env.ATLAS_WORLD_DIST, stagedDir = process.env.ATLAS_PREVIEW_STAGED;
if (!dist || !stagedDir) { console.error('set ATLAS_WORLD_DIST and ATLAS_PREVIEW_STAGED'); process.exit(2); }
const staged = JSON.parse(fs.readFileSync(path.join(stagedDir, 'staged.json'), 'utf8'));
const enr = staged.concepts.filter(c => c.status === 'enrichment_provisional');
const idle = page => page.waitForFunction(() => { const s = __atlas.world.state; return !s.raf && !s.anim && !s.inertia && s.moving.size === 0; }, null, { timeout: 8000 });

async function run(browser, { name, mobile }) {
  const ctx = await browser.newContext(mobile ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1 }
                                              : { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage(), errors = [];
  page.on('pageerror', e => errors.push(String(e.message)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(pathToFileURL(path.join(dist, 'index.html')).href);
  await page.waitForFunction(() => window.__atlas && __atlas.model && __atlas.model.nodes.length > 0);
  await idle(page);
  const r = { name };
  // 1. presence and navigation parent
  const placed = await page.evaluate(list => list.map(c => {
    const m = __atlas.model, i = m.nodes.findIndex(n => n.id === c.id), n = m.nodes[i];
    return { id: c.id, found: i >= 0, parent: n && n.parent >= 0 ? m.nodes[n.parent].id : null, want: c.parent };
  }), enr.map(c => ({ id: c.id, parent: c.parent })));
  r.nodes = placed.length;
  r.missing = placed.filter(p => !p.found).map(p => p.id);
  r.parentMismatch = placed.filter(p => p.found && p.want && p.parent !== p.want).map(p => `${p.id}: ${p.parent} != ${p.want}`);
  const ids = new Set(enr.map(c => c.id));
  // 2. assessed strengths reach the layout model (the dose response itself is measured by 08_Tools/extraction/layout_compare.cjs)
  const want = new Map(staged.relationships.filter(x => typeof x.strength === 'number').map(x => [x.from + '|' + x.to, x.strength]));
  r.strength = await page.evaluate(([ids, want]) => {
    const m = __atlas.model, W = new Map(want), out = { checked: 0, mismatched: [], nullOnEnrichment: 0 };
    for (const e of m.edges) {
      if (e.soft) continue;
      const a = m.nodes[e.a].id, b = m.nodes[e.b].id, k = W.has(a + '|' + b) ? a + '|' + b : W.has(b + '|' + a) ? b + '|' + a : null;
      if (k) { out.checked++; if (Math.abs(W.get(k) - e.w) > 1e-9) out.mismatched.push(k); }
      else if (e.w == null && (ids.includes(a) || ids.includes(b))) out.nullOnEnrichment++;
    }
    return out;
  }, [[...ids], [...want]]);
  // 3. search, English and Thai
  r.searchMisses = [];
  await page.evaluate(() => __atlas.openSearch());
  for (const c of enr) for (const q of [c.label.en, c.label.th].filter(Boolean)) {
    await page.fill('#search', q);
    const exact = await page.evaluate(en => { const l = document.querySelector('.concept-list'); return !!l && [...l.children].slice(0, 12).some(b => b.textContent.includes(en)); }, c.label.en);
    if (!exact) r.searchMisses.push(`${c.id} "${q}"`);
  }
  // 4. inspector: status, records with locators
  r.inspector = [];
  for (const c of enr.slice().sort((a, b) => b.knowledge_count - a.knowledge_count).slice(0, 6)) {
    await page.evaluate(id => __atlas.locate(__atlas.model.nodes.findIndex(n => n.id === id)), c.id);
    await idle(page);
    const t = await page.evaluate(() => document.body.innerText);
    const heading = page.getByText(/^Textbook records · \d+$/).first();
    let records = !c.knowledge_count;
    if (c.knowledge_count && await heading.count()) { await heading.click(); await page.waitForTimeout(150); records = /Textbook records · \d+/.test(t) && await page.evaluate(() => [...document.querySelectorAll('.record .src')].some(e => /\d/.test(e.textContent))); }
    r.inspector.push({ id: c.id, status: t.includes('awaiting independent review') || t.includes('Claude secondary review, not independent'), records });
  }
  // 5. phone sheet and overflow, labels in the pilot neighbourhood
  r.overflowX = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  if (mobile) r.sheetOpen = await page.evaluate(() => !!(__atlas.sheet && __atlas.sheet.open));
  const anchor = enr.find(c => c.enrichment && c.enrichment.kind === 'category_anchor') || enr[0];
  await page.evaluate(id => { const w = __atlas.world, i = __atlas.model.nodes.findIndex(n => n.id === id), p = w.worldPosition(i); w.flyTo({ x: p.x, y: p.y, z: 1.4 }); }, anchor.id);
  await idle(page);
  r.labels = await page.evaluate(() => { const m = __atlas.world.metrics(); return { labels: m.labels, labelOverlaps: m.labelOverlaps, labelsCoveringDots: m.labelsCoveringDots, visibleNodes: m.visibleNodes }; });
  r.errors = errors;
  await ctx.close();
  return r;
}

(async () => {
  const browser = await chromium.launch();
  const reports = [await run(browser, { name: 'desktop 1280x800' }), await run(browser, { name: 'phone 390x844', mobile: true })];
  await browser.close();
  console.log(JSON.stringify(reports, null, 1));
  if (process.argv[2]) fs.writeFileSync(process.argv[2], JSON.stringify(reports, null, 1) + '\n');
  for (const r of reports) {
    assert.equal(r.missing.length, 0, r.name + ' missing ' + r.missing);
    assert.equal(r.parentMismatch.length, 0, r.name + ' parent ' + r.parentMismatch.join('; '));
    assert.ok(r.strength.checked > 0 && r.strength.mismatched.length === 0, r.name + ' strengths ' + JSON.stringify(r.strength));
    assert.equal(r.searchMisses.length, 0, r.name + ' search ' + r.searchMisses.join('; '));
    assert.ok(r.inspector.every(x => x.status && x.records), r.name + ' inspector ' + JSON.stringify(r.inspector));
    assert.equal(r.overflowX, false, r.name + ' horizontal overflow');
    if ('sheetOpen' in r) assert.ok(r.sheetOpen, r.name + ' sheet closed');
    assert.equal(r.labels.labelOverlaps, 0, r.name + ' label overlaps');
    assert.equal(r.errors.length, 0, r.name + ' errors ' + r.errors.join('; '));
  }
  console.log('preview checks passed');
})().catch(e => { console.error(e.message); process.exit(1); });
