// Every part of the painted map has a fill: each branch is covered by its subjects' areas, every subject resolves to
// a texture, no texture leaves a bare patch, and a heading nobody has mapped still gets one.
//   node check-fill.cjs   (build first: python ../build_regions.py)
'use strict';
const backend = require('./test-backend.cjs');
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
const url = pathToFileURL(path.join(process.env.ATLAS_RELEASE_DIST || path.join(__dirname, 'dist'), 'index.html')).href;
(async () => {
  const browser = await chromium.launch(backend.launch);
  const page = await browser.newPage(), errors = [];
  page.on('pageerror', e => errors.push(String(e.message)));
  await backend.navigate(page, url);
  await page.waitForFunction(() => window.__atlas?.model, null, { timeout: 90000 });
  const result = await page.evaluate(() => {
    const S = __atlas.world.state, nodes = __atlas.model.nodes, { inside } = AtlasTerritory, { tile, presetFor, PRESETS } = AtlasPaint;
    const bare = [];
    const branches = S.regions.filter(r => r.depth === 0).map(r => {
      const [x0, y0, x1, y1] = r.box; let within = 0, filled = 0;
      for (let x = x0; x < x1; x += 20) for (let y = y0; y < y1; y += 20) {
        if (!inside(r.coarse, x, y)) continue;
        within++; if (r.zones?.some(z => inside(z.loops, x, y))) filled++;
      }
      for (const zone of r.zones || []) if (!PRESETS[presetFor(nodes[zone.v].id, nodes[r.v].id)]) bare.push(nodes[zone.v].label.en);
      return { name: nodes[r.v].label.en, within, filled };
    });
    // Every 64 px square of every tile carries some ink.
    const blank = Object.keys(PRESETS).filter(name => {
      const c = tile(name, '#000000', '#ffffff'), data = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      for (let y = 0; y < c.height; y += 64) for (let x = 0; x < c.width; x += 64) {
        let ink = false;
        for (let j = y; j < y + 64 && !ink; j++) for (let i = x; i < x + 64; i++) if (data[(j * c.width + i) * 4 + 3] > 40) { ink = true; break; }
        if (!ink) return true;
      }
      return false;
    });
    return { branches, bare, blank, unmapped: !!PRESETS[presetFor('G999999', 'G999998')] };
  });
  assert.ok(result.branches.length, 'no branches on the map');
  for (const b of result.branches) assert.ok(b.within && b.filled === b.within, `${b.name}: ${b.within - b.filled} of ${b.within} points have no fill`);
  assert.deepEqual(result.bare, [], 'subjects without a texture');
  assert.deepEqual(result.blank, [], 'textures with a bare patch');
  assert.ok(result.unmapped, 'a new heading gets no texture');
  assert.deepEqual(errors, []);
  await browser.close();
  console.log(`check-fill passed: ${result.branches.length} branches fully filled`);
})().catch(e => { console.error(e); process.exit(1); });
