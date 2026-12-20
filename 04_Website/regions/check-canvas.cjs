'use strict';
const assert = require('node:assert/strict');
const path = require('node:path'), { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
// Pass two release dist directories built with the same Core, before and after.
async function capture(browser, dist, phone) {
  const page = await browser.newPage({ viewport: phone ? {width:390,height:844} : {width:1440,height:900},
    deviceScaleFactor: phone ? 2 : 1, hasTouch:phone, isMobile:phone, reducedMotion:'reduce' });
  const shots = {}, errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    window.glRequests = 0;
    HTMLCanvasElement.prototype.getContext = function(kind, ...rest) {
      if (kind.startsWith('webgl')) window.glRequests++;
      return original.call(this,kind,...rest);
    };
  });
  await page.goto(pathToFileURL(path.resolve(dist,'index.html')).href + '?gpu=0');
  await page.waitForFunction(() => window.__atlas?.model && __atlas.world.state.regions.every(r=>r.outer && r.inner));
  async function snapshot(name) {
    await page.waitForFunction(() => {
      const s = __atlas.world.state;
      return !s.raf && !s.anim && !s.inertia && !s.moving.size && !__atlas.sheet.frame;
    });
    await page.evaluate(() => document.fonts.ready);
    // Wait for Chromium's transient scroll indicator to fade after a list changes.
    await page.waitForTimeout(1200);
    shots[name] = await page.screenshot({animations:'disabled'});
  }
  await snapshot('overview');
  await page.evaluate(() => __atlas.focusOn(__atlas.model.nodes.find(n=>n.parent<0).i));
  await snapshot('browse');
  await page.evaluate(() => __atlas.locate('G000042'));
  await page.waitForFunction(() => !document.getElementById('atlas-evidence'));
  await page.getByText('Urban geography',{exact:true}).first().waitFor({state:'attached'});
  await snapshot('concept');
  const info = await page.evaluate(() => {
    const { world, model } = __atlas;
    if (window.glRequests || window.AtlasGPU || window.AtlasLOD || world.state.gpu ||
        document.documentElement.hasAttribute('data-atlas-gpu')) throw Error('GPU initialized despite gpu=0');
    if (model.nodes[world.selected].id !== 'G000042') throw Error('Unexpected selection');
    return { ids:model.nodes.map(n=>n.id), edges:world.state.nbrEdges, labels:world.state.labelRects,
      details:(document.querySelector('.concept-window.front .concept-body') || document.querySelector('#panelContent')).innerText,
      lists:[...document.querySelectorAll('.inspector-section')].map(s=>s.innerText) };
  });
  await page.evaluate(() => __atlas.openSearch());
  await page.locator('#search').fill('urban');
  await page.locator('#search').blur();
  await snapshot('search');
  info.search = await page.evaluate(() => ({
    text: document.body.innerText,
    bounds: [...document.querySelectorAll('#panelContent *, #search')].map(e => e.getBoundingClientRect().toJSON())
  }));
  assert.deepEqual(errors,[]);
  await page.close();
  return {shots,info};
}
(async()=>{
  // Keep exact pixel checks independent of GPU tile reuse and blur rounding.
  // getContext above still rejects any attempt to initialize WebGL.
  const browser = await chromium.launch({args:['--disable-partial-raster','--disable-gpu-compositing']});
  try {
    for (const phone of [false,true]) {
      const left = await capture(browser,process.argv[2],phone);
      const right = await capture(browser,process.argv[3],phone);
      assert.deepEqual(right.info,left.info);
      for (const name of Object.keys(left.shots)) {
        assert.ok(left.shots[name].equals(right.shots[name]),'Different '+name+' on '+(phone?'phone':'desktop'));
      }
      console.log(phone?'phone':'desktop',left.info.ids.length,'nodes, zero GL requests, identical',Object.keys(left.shots));
    }
  } finally { await browser.close(); }
})().catch(e=>{ console.error(e.message.slice(0,300)); process.exitCode=1; });
