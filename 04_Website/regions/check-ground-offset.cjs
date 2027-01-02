// The cached territory bitmaps must centre on their own canvas, whatever width the docked panel covers.
// node check-ground-offset.cjs   (ATLAS_GL=1 for the WebGL path with software graphics)   (needs dist: python ../build_regions.py)
'use strict';
const path = require('path'), assert = require('assert'), backend = require('./test-backend.cjs');
const { chromium } = require(process.env.ATLAS_PLAYWRIGHT || 'playwright');
(async () => {
  const gl = true; // the cached bitmaps are built on the WebGL path
  const browser = await chromium.launch(gl ? { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--enable-gpu'] } : backend.launch);
  const page = await (await browser.newContext({ viewport: { width: 820, height: 1010 }, hasTouch: true })).newPage();
  await page.goto('file://' + path.join(__dirname, 'dist/index.html') + '?data=core' + (gl ? '&gpu=1' : ''), { timeout: 120000 });
  await page.waitForFunction(() => window.__atlas?.world.state.N, null, { timeout: 120000 });
  await page.waitForTimeout(1500);
  await page.evaluate(() => {
    const w = __atlas.world, S = w.state; w.setLeft(320);
    window.__log = []; const orig = CanvasRenderingContext2D.prototype.setTransform;
    CanvasRenderingContext2D.prototype.setTransform = function (...a) { if (!this.canvas.isConnected) window.__log.push([this.canvas.width, this.canvas.height, ...a]); return orig.apply(this, a); };
    S.ground?.layer.remove(); S.ground = null; S.overview?.layer.remove(); S.overview = null; S.nearby?.layer.remove(); S.nearby = null; w.invalidate();
  });
  // A drag builds the cached bitmap: the ground (WebGL) or the overview (Canvas).
  await page.mouse.move(600, 500); await page.mouse.down(); await page.mouse.move(580, 500, { steps: 4 }); await page.waitForTimeout(800); await page.mouse.up();
  const r = await page.evaluate(() => ({ log: window.__log, b: (({ ground, overview }) => ground || overview)(__atlas.world.state) }));
  
  const built = r.log.filter(l => l[0] > 500 && l[2] > 0 && l[2] < 1 && l[3] === 0);
  assert.ok(built.length && r.b, 'no offscreen territory bitmap was drawn');
  for (const [W, H, z, , , , tx, ty] of built) {
    assert.ok(Math.abs(tx + r.b.x * z) < 1.5, 'bitmap shifted horizontally: x translation ' + tx.toFixed(1) + ', expected ' + (-r.b.x * z).toFixed(1));
    assert.ok(Math.abs(ty + r.b.y * z) < 1.5, 'bitmap shifted vertically');
  }
  console.log('ground offset check passed', built.length, 'bitmap draws');
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
