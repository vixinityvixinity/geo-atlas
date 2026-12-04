const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.USERPROFILE + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const url = name => pathToFileURL(process.cwd() + '/outputs/' + name).href;

(async () => {
  const browser = await chromium.launch({channel:'msedge',headless:true});
  try {
    const errors = [];
    for (const width of [320,390,1280]) {
      const page = await browser.newPage({viewport:{width,height:844},hasTouch:width<500,isMobile:width<500,reducedMotion:'reduce'});
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(url('dune-wind-lab.html'));
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      assert.equal(await page.locator('fieldset:visible').count(),1);
      assert.match(await page.locator('#shape-caption').innerText(),/Sand-bed crest/);
      if (width === 390) await page.screenshot({path:'work/dune-phone.png',fullPage:true});
      if (width === 1280) await page.screenshot({path:'work/dune-desktop.png',fullPage:true});
      await page.locator('#edit-1')[width<500?'tap':'click']();
      assert.equal(await page.locator('#edit-1').getAttribute('aria-pressed'),'true');
      await page.locator('#speed1').focus();
      await page.keyboard.press('ArrowRight');
      assert.equal(await page.locator('#speed1').inputValue(),'21');
      assert.equal(await page.locator('#preset').inputValue(),'custom');
      await page.locator('#preset').selectOption('oppose');
      assert.equal(await page.locator('#dp').innerText(),'3,872 VU');
      assert.equal(await page.locator('#rdp').innerText(),'0 VU');
      assert.equal(await page.locator('#rdd').innerText(),'—');
      await page.locator('#sand').selectOption('source');
      assert.match(await page.locator('#shape-caption').innerText(),/resultant cancels/);
      await page.locator('.challenge summary').click();
      await page.locator('#check').click();
      assert.equal(await page.locator('#feedback').innerText(),'Goal reached.');
      await page.locator('#preset').selectOption('single');
      assert.equal(await page.locator('#feedback').innerText(),'');
      await page.locator('#challenge').selectOption('east');
      await page.locator('#check').click();
      assert.equal(await page.locator('#feedback').innerText(),'Goal reached.');
      await page.locator('#sand').selectOption('none');
      assert.equal(await page.locator('#rdp').innerText(),'3,146 VU');
      assert.match(await page.locator('#shape-caption').innerText(),/No mobile sand/);
      await page.locator('#preset').selectOption('calm');
      await page.locator('#challenge').selectOption('threshold');
      await page.locator('#check').click();
      assert.equal(await page.locator('#feedback').innerText(),'Goal reached.');
      await page.locator('#share1').focus();
      await page.keyboard.press('End');
      assert.equal(await page.locator('#balance').innerText(),'0% calm or unmodeled.');
      const cases = await page.evaluate(() => {
        const west = {from:270,speed:20,share:25};
        const south = {...west,from:180};
        const model = transport([west,south]);
        return {
          single: transport([west]), orthogonal: model, axes: bedAxes(model),
          cancel: transport([west,{...west,from:90}]),
          zero: transport([{...west,speed:12},{...west,speed:30,share:0}])
        };
      });
      assert.deepEqual([cases.single.dp,cases.single.rdp,cases.single.rdd,cases.single.ratio],[800,800,90,1]);
      assert.equal(cases.orthogonal.dp,1600);
      assert.ok(Math.abs(cases.orthogonal.rdp - 800*Math.SQRT2)<1e-9);
      assert.equal(cases.orthogonal.rdd,45);
      assert.deepEqual(cases.axes,[45,135]);
      assert.deepEqual([cases.cancel.dp,cases.cancel.rdp,cases.cancel.rdd,cases.cancel.ratio],[1600,0,null,0]);
      assert.deepEqual([cases.zero.dp,cases.zero.rdp,cases.zero.rdd,cases.zero.ratio],[0,0,null,null]);
      await page.close();
    }
    const atlas = await browser.newPage({viewport:{width:390,height:844},hasTouch:true,isMobile:true,reducedMotion:'reduce'});
    atlas.on('pageerror', error => errors.push(error.message));
    await atlas.goto(url('tgeo-atlas-with-geolab.html'));
    await atlas.locator('#searchTrigger').tap();
    await atlas.locator('input:visible').fill('Dunes');
    await atlas.getByRole('button',{name:'Dunes Physical geography',exact:true}).tap();
    const launch = atlas.getByRole('link',{name:/Dune Wind Lab/});
    assert.equal(await launch.getAttribute('data-asset-id'),'geolab.dune-wind-regime');
    await Promise.all([atlas.waitForURL(url('dune-wind-lab.html')),launch.tap()]);
    assert.match(await atlas.title(),/Dune Wind Lab/);
    assert.deepEqual(errors,[]);
    console.log('Passed: 320px, 390px, 1280px, touch and keyboard, all challenges, sand supply, frequency budget, four transport cases, two tied bed axes and atlas launch.');
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
