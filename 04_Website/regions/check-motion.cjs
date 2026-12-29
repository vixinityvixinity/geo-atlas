// Guards the per-frame savings of the WebGL map. Needs a release: ATLAS_RELEASE_DIST=<dist> node check-motion.cjs
// Software WebGL is enough: this counts work and compares pixels. It does not time frames.
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const url = pathToFileURL(path.resolve(process.env.ATLAS_RELEASE_DIST, 'index.html')).href + '?gpu=1';
const core = name => require('../../03_Atlas_Core/data/' + name + '.json');

(async () => {
  const browser = await chromium.launch({ args: ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  try {
    for (const phone of [false, true]) {
      const page = await browser.newPage(phone ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 }
        : { viewport: { width: 1200, height: 760 } });
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.addInitScript(() => {
        // Keep the drawing buffer readable after each frame, and count work.
        const get = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function (kind, o) { return get.call(this, kind, kind === 'webgl2' ? { ...o, preserveDrawingBuffer: true } : o); };
        window.work = { lines: 0, fills: 0, tiles: 0, restarts: 0 };
        const gl = WebGL2RenderingContext.prototype, draw = gl.drawArraysInstanced, tile = gl.texSubImage2D;
        gl.drawArraysInstanced = function (a, b, c, n) { if (n > 4000 && n !== window.__atlas?.model?.nodes.length) work.lines++; return draw.apply(this, arguments); };
        gl.texSubImage2D = function () { if (arguments.length === 9 && arguments[8] instanceof HTMLCanvasElement) { work.tiles++; if (!arguments[2] && !arguments[3]) work.restarts++; } return tile.apply(this, arguments); };
        const fill = CanvasRenderingContext2D.prototype.fill;
        CanvasRenderingContext2D.prototype.fill = function () { work.fills++; return fill.apply(this, arguments); };
      });
      await page.goto(url);
      await page.waitForFunction(() => window.__atlas?.world.state.gpu && __atlas.world.state.regions.every(r => r.outer && r.inner));
      const r = await page.evaluate(async () => {
        const w = __atlas.world, s = w.state, next = () => new Promise(requestAnimationFrame);
        const at = w.worldPosition(__atlas.model.index.get('G000057')), layer = document.querySelector('#map + canvas');
        const settle = async () => { do await next(); while (s.raf || s.anim); };
        const pixels = () => { const c = document.createElement('canvas'); c.width = layer.width; c.height = layer.height; const x = c.getContext('2d'); x.drawImage(layer, 0, 0); return x.getImageData(0, 0, c.width, c.height).data; };
        const out = {};
        // Names fade by the clock, so on a slow machine two captures differ in them. Compare lines and dots alone.
        const label = s.gpu.label;
        s.gpu.label = () => true;
        for (const z of [s.fitZ * 1.3, 0.5, 1.4]) {
          s.bench = true;
          w.flyTo({ ...at, z }, { instant: true }); await next(); await next();
          Object.assign(work, { lines: 0, fills: 0 });
          const px = 1 / (s.DPR * z);
          for (let i = 1; i <= 20; i++) { w.flyTo({ x: at.x + 4 * i * px, y: at.y + 3 * i * px, z }, { instant: true }); await next(); }
          const seen = { ...work }, moved = pixels();
          // Same camera with the copy switched off: every line is drawn again.
          Object.defineProperty(s, 'inMotion', { configurable: true, get: () => false, set() {} });
          w.invalidate(); await next(); await next();
          const direct = pixels();
          delete s.inMotion; s.inMotion = false;
          let different = 0;
          for (let i = 0; i < moved.length; i += 4) if (Math.abs(moved[i] - direct[i]) + Math.abs(moved[i + 1] - direct[i + 1]) + Math.abs(moved[i + 2] - direct[i + 2]) + Math.abs(moved[i + 3] - direct[i + 3]) > 48) different++;
          out[z.toFixed(2)] = { ...seen, different: different / (moved.length / 4) };
          s.bench = false; w.invalidate(); await settle();
        }
        s.gpu.label = label;
        // Names fading in over a resting camera leave the territories alone.
        w.flyTo({ ...at, z: 1.4 }, { instant: true }); await settle();
        work.fills = 0; s.labels.clear(); s.labelKey = ''; w.invalidate(); await settle();
        const fade = work.fills;
        // A small zoom reuses the names that are already drawn.
        // A full name atlas is emptied and every name drawn into it again. When that lands on this step (it depends on
        // the system's fonts), measure the next 1% step instead, which starts from the atlas just refilled.
        for (const z of [1.41, 1.42]) {
          Object.assign(work, { tiles: 0, restarts: 0 }); w.flyTo({ ...at, z }, { instant: true }); await settle();
          if (!work.restarts) break;
        }
        const tiles = work.tiles, names = s.labelRects.length;
        const blur = [...document.querySelectorAll('.glass')].filter(e => (getComputedStyle(e).backdropFilter || 'none') !== 'none').length;
        await __atlas.loadEvidence();
        return { out, fade, tiles, names, blur };
      });
      for (const [z, v] of Object.entries(r.out)) {
        assert.ok(v.lines <= 4, `zoom ${z}: lines were drawn ${v.lines} times during a 20 frame pan`);
        assert.ok(v.fills <= 400, `zoom ${z}: territories were filled ${v.fills} times during a 20 frame pan`);
        assert.ok(v.different < 0.001, `zoom ${z}: copied lines differ from drawn lines in ${(v.different * 100).toFixed(2)}% of pixels`);
      }
      assert.equal(r.fade, 0, 'a resting map filled its territories again');
      assert.ok(r.names > 5 && r.tiles <= r.names / 3, `a 1% zoom drew ${r.tiles} of ${r.names} names again`);
      assert.equal(r.blur, 0, 'a panel over the map blurs its backdrop');
      // The split payload must give the inspector the complete Core records.
      const data = await page.evaluate(() => JSON.stringify([__atlas.data.concepts, __atlas.data.relationships, __atlas.data.claims, __atlas.data.scientific_findings]));
      // Concept text arrives grouped by concept, so claims and findings may be ordered differently from Core.
      const byId = rows => rows.slice().sort((a, b) => a.id < b.id ? -1 : 1);
      const plain = rows => rows.map(({ description_links, ...row }) => row); // in-text links are a separate layer, not Core data
      assert.deepEqual(JSON.parse(data).map((rows, i) => i === 0 ? plain(rows) : rows).map(byId), ['concepts', 'relationships', 'claims', 'scientific_findings'].map(name => byId(core(name))));
      assert.deepEqual(errors, []);
      console.log(phone ? 'phone' : 'desktop', JSON.stringify(r));
      await page.close();
    }
    console.log('PASS motion work');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
