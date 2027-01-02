'use strict';
// Run after build_regions.py. Fail closed on a silent fallback during the GPU test.
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
process.env.ATLAS_GPU = '1';
const { launch, navigate } = require('./test-backend.cjs');
const file = pathToFileURL(require('node:path').join(__dirname, 'dist/index.html')).href;
(async () => {
  const browser = await chromium.launch(launch);
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await navigate(page, file + '?data=core');
    const browse = page.locator('.search-home');
    await page.locator('#searchTrigger').click();
    await browse.getByRole('button', { name: /Physical geography/i }).first().click();
    assert.match(await browse.locator('h2').innerText(), /Physical geography/i);
    await browse.locator('.back').click();
    assert.equal(await browse.locator('h2').last().innerText(), 'All branches');
    await page.evaluate(() => __atlas.locate(__atlas.data.diagrams[0].main));
    await page.locator('.diagram-window .part .tap').first().click({ timeout: 5000 });
    await page.locator('.peek.open').waitFor({ timeout: 3000 });
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.world.state.gpu && __atlas.world.state.N);
    await page.evaluate(require('./inspect-lines.cjs'));
    // At overview zoom a concept can be drawn and picked without belonging
    // to the CPU label candidates. Exercise the real pointer path.
    const pick = await page.evaluate(() => {
      const w = __atlas.world, s = w.state;
      const i = s.model.nodes.findIndex(n => n.depth > 1 && n.status === 'core');
      w.flyTo({ ...w.worldPosition(i), z: .1 }, { instant: true });
      w.metrics();
      const rect = document.getElementById('map').getBoundingClientRect();
      return { i, candidate:s.visible.includes(i), x:rect.left+s.W/2,
        y:rect.top+(s.top+s.H-s.inset)/2 };
    });
    assert.equal(pick.candidate, false);
    await page.mouse.move(pick.x, pick.y);
    await page.mouse.down();
    assert.equal(await page.evaluate(() => __atlas.world.state.drag?.hit), pick.i);
    await page.mouse.move(pick.x+20, pick.y);
    await page.mouse.up();
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.world.state.gpu && __atlas.world.state.N);
    const result = await page.evaluate(async () => {
      const w = __atlas.world, s = w.state, gl = s.gpu.layer.getContext('webgl2');
      const next = () => new Promise(requestAnimationFrame);
      const calls = new Set(), draw = gl.drawArraysInstanced;
      let maxLinks = 0;
      gl.drawArraysInstanced = function (...args) {
        const p = gl.getParameter(gl.CURRENT_PROGRAM);
        if (args[3]) calls.add(gl.getUniform(p, gl.getUniformLocation(p, 'mode')));
        if (gl.getParameter(gl.BLEND_EQUATION_RGB) === gl.MAX && args[3] === s.model.edges.length) maxLinks = args[3];
        return draw.apply(this, args);
      };
      w.fit({ instant: true });
      const far = w.metrics();
      const target = __atlas.model.index.get('G000057');
      w.flyTo({ ...w.worldPosition(target), z: .35 }, { instant: true });
      const middle = w.metrics();
      w.setShowLinks(true);
      w.setLang('th');
      w.setTheme(true);
      w.flyTo({ ...w.worldPosition(target), z: 1.6 }, { instant: true });
      const detail = w.metrics();
      w.select(target, { silent: true });
      await next();
      const selected = s.visible.includes(target) && s.nbrEdges.length > 0;
      const blended = maxLinks === s.model.edges.length && gl.getParameter(gl.BLEND_EQUATION_RGB) === gl.FUNC_ADD;
      const error = gl.getError();
      gl.getExtension('WEBGL_lose_context').loseContext();
      return { far, middle, detail, selected, blended, error, calls: [...calls] };
    });
    assert.deepEqual(result.calls, [0, 3, 2, 1]);
    assert.equal(result.error, 0);
    assert.equal(result.far.visibleNodes, result.far.nodes);
    assert.ok(result.far.branchNames);
    assert.ok(result.middle.subjectNames);
    assert.ok(result.detail.labels > result.detail.branchNames + result.detail.subjectNames);
    assert.ok(result.selected);
    assert.ok(result.blended);
    for (const m of [result.far, result.middle, result.detail]) {
      assert.equal(m.labelOverlaps + m.labelsUnderControls + m.labelsOffEdge, 0);
    }
    await page.waitForFunction(() => !__atlas.world.state.gpu && !__atlas.world.state.raf);
    assert.ok(await page.evaluate(() => __atlas.world.selected >= 0 && __atlas.world.metrics().labels > 0));
    await page.addInitScript(() => {
      const original = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (kind,...args) {
        return kind === 'webgl2' ? null : original.call(this, kind,...args);
      };
    });
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.world.state.labelRects.length);
    assert.equal(await page.evaluate(() => !!__atlas.world.state.gpu), false);
    assert.deepEqual(errors, []);
    if (process.argv[2]) {
      const large = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
      large.on('pageerror', e => errors.push(e.message));
      await navigate(large, pathToFileURL(process.argv[2]).href + '?data=core');
      assert.equal(await large.evaluate(() => __atlas.world.state.N), 100000);
      console.log('100k line readback', await large.evaluate(require('./inspect-lines.cjs')));
      const portrait = await large.evaluate(() => __atlas.world.state.W);
      await large.setViewportSize({ width: 844, height: 390 });
      await large.waitForFunction(width => __atlas.world.state.W !== width, portrait);
      await large.evaluate(require('./inspect-lines.cjs'));
      assert.deepEqual(errors, []);
    }
    console.log('GPU layers, branch list, diagram peek, semantic zoom, Thai labels, selection and Canvas fallback passed');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
