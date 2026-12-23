'use strict';
// Exercise the same release UI on both backends and after losing a live context.
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');
const url = pathToFileURL(path.resolve(process.env.ATLAS_RELEASE_DIST || path.join(__dirname,'dist'), 'index.html'));
async function exercise(browser, phone, mode) {
  const page = await browser.newPage({viewport:phone ? {width:390,height:844} : {width:1440,height:900},
    hasTouch:phone, isMobile:phone, deviceScaleFactor:phone ? 2 : 1, reducedMotion:'reduce'});
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  try {
    await page.addInitScript(unavailable => {
      const get = HTMLCanvasElement.prototype.getContext;
      window.glAttempts = 0;
      HTMLCanvasElement.prototype.getContext = function(kind, ...args) {
        if (kind === 'webgl2') {
          window.glAttempts++;
          if (unavailable) return null;
        }
        const context = get.call(this, kind, ...args);
        if (kind === 'webgl2') window.mapGL = context;
        return context;
      };
    }, mode === 'unavailable');
    await page.goto(url.href + (mode === 'canvas' ? '?gpu=0' : '?gpu=1'));
    await page.waitForFunction(() => window.__atlas?.model && __atlas.world.state.regions.every(r=>r.outer && r.inner));
    const idle = () => page.waitForFunction(() => {
      const s = __atlas.world.state;
      return !s.raf && !s.anim && !s.inertia && !s.moving.size && !__atlas.sheet.frame;
    });
    const backend = () => page.evaluate(() => [!!__atlas.world.state.gpu,
      document.documentElement.hasAttribute('data-atlas-gpu'), window.glAttempts]);
    const gpu = mode === 'default' || mode === 'lost';
    assert.deepEqual(await backend(), [gpu,gpu,mode === 'canvas' ? 0 : 1]);
    const inspect = () => page.evaluate(phone => {
      const {world,model,sheet} = __atlas;
      const panel = document.querySelector(phone ? '#panelContent' : '.concept-window.front .concept-body');
      if (!panel || !panel.checkVisibility() || (phone && !sheet.open)) throw Error('Inspector closed');
      return {id:model.nodes[world.selected].id, text:panel.textContent,
        sections:[...panel.querySelectorAll('.inspector-section')].map(d=>[d.dataset.key,d.open]),
        neighbors:world.state.nbrEdges.map(e=>[e.kind,e.a,e.b])};
    },phone);
    // Concepts are located by label so no stable ID is hard-coded here.
    const idOf = name => page.evaluate(n => __atlas.model.nodes.find(x => x.label?.en === n).id, name);
    const TAP_ID = await idOf('Remote sensing'), SEARCH_ID = await idOf('Urban geography');
    await page.evaluate(async TAP_ID => {
      const {world,model,loadEvidence} = __atlas;
      await loadEvidence();
      world.flyTo({...world.worldPosition(model.index.get(TAP_ID)), z:2}, {instant:true});
    }, TAP_ID);
    await idle();
    const {x,y} = await page.evaluate(TAP_ID => {
      const {world,model} = __atlas, r = document.getElementById('map').getBoundingClientRect();
      const p = world.position(model.index.get(TAP_ID));
      return {x:r.left+p.x,y:r.top+p.y};
    }, TAP_ID);
    await (phone ? page.touchscreen.tap(x,y) : page.mouse.click(x,y));
    await idle();
    const tap = await inspect();
    assert.equal(tap.id,TAP_ID);
    assert.ok(tap.sections.length && tap.neighbors.length && tap.text.includes(tap.id));
    if (mode === 'lost') {
      const camera = await page.evaluate(() => {
        __atlas.world.state.regainHold = 1200;
        return {...__atlas.world.camera};
      });
      // Six losses in one visit, each after a layer that held: every one recovers.
      for (let n = 1; n <= 6; n++) {
        await page.evaluate(() => window.mapGL.getExtension('WEBGL_lose_context').loseContext());
        await page.waitForFunction(() => !__atlas.world.state.gpu);
        // Graphics memory comes back: the map returns to WebGL on a fresh layer, in the same place.
        await page.waitForFunction(() => __atlas.world.state.gpu, null, {timeout:15000});
        await idle();
        assert.deepEqual(await backend(), [true,true,n + 1]);
        assert.equal(await page.evaluate(() => document.querySelectorAll('canvas[aria-hidden]').length), 1);
        await page.waitForTimeout(1300);
      }
      // A context that keeps dying at once stops retrying after four tries in all and stays on Canvas.
      await page.evaluate(() => { __atlas.world.state.regainHold = 1e9; });
      for (let n = 1; n <= 4; n++) {
        await page.evaluate(() => window.mapGL.getExtension('WEBGL_lose_context').loseContext());
        await page.waitForFunction(() => !__atlas.world.state.gpu);
        if (n < 4) await page.waitForFunction(() => __atlas.world.state.gpu, null, {timeout:15000});
      }
      await page.waitForTimeout(10000);
      assert.equal(await page.evaluate(() => !!__atlas.world.state.gpu), false);
      assert.deepEqual(await page.evaluate(() => ({...__atlas.world.camera})),camera);
      await page.waitForFunction(() => __atlas.world.state.labelRects.length > 0);
    }
    const press = locator => phone ? locator.tap() : locator.click();
    await press(page.locator('#searchTrigger'));
    await page.locator('#search').fill('urban');
    const results = page.locator('#panelContent .list-button');
    const search = await results.allTextContents();
    const urban = results.filter({has:page.getByText('Urban geography',{exact:true})});
    assert.equal(await urban.count(),1);
    await press(urban);
    await idle();
    const detail = await inspect();
    assert.equal(detail.id,SEARCH_ID);
    assert.ok(detail.text.includes('Urban geography'));
    assert.deepEqual(errors,[]);
    return {tap,search,detail};
  } finally { await page.close(); }
}
(async()=>{
  const browser = await chromium.launch({args:process.platform==='win32' ?
    ['--enable-gpu','--use-angle=d3d11'] : ['--enable-gpu']});
  try {
    for (const phone of [false,true]) {
      const expected = await exercise(browser,phone,'default');
      for (const mode of ['canvas','unavailable','lost']) {
        assert.deepEqual(await exercise(browser,phone,mode),expected);
        console.log(phone?'phone':'desktop',mode,'matches default tap, search, inspector and neighbors');
      }
    }
  } finally { await browser.close(); }
})().catch(e=>{ console.error(e); process.exitCode=1; });
