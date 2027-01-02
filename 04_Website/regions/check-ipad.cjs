// iPad layouts with real touch emulation (pointer: coarse): bottom sheet in portrait and Split View, column and windows in landscape.
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium, webkit } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(__dirname, 'dist/index.html')).href;
const shots = process.env.ATLAS_SHOTS;
// The concept box now links to diagrams on the map; the figures it used to hold are switched on here to keep covering them.
const boxFigures = context => context.addInitScript(() => localStorage.setItem('tgeo.panel-figures', '1')).then(() => context);
const A = 'G003546', B = 'G003124'; // A (calcite) has a diagram
const portrait = { width: 820, height: 1180 }, landscape = { width: 1180, height: 820 };
const large = { width: 1032, height: 1376 }, split = { width: 507, height: 1180 };

(async () => {
  const browser = process.env.ATLAS_WEBKIT === '1' ? await webkit.launch() : await chromium.launch(backend.launch);
  const errors = [];
  async function start(viewport, touch = true) {
    const context = await boxFigures(await browser.newContext({ viewport, deviceScaleFactor: 1, ...(touch ? { hasTouch: true, isMobile: true } : {}) }));
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(e.message));
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas?.model);
    assert.equal(await page.evaluate(() => matchMedia('(pointer: coarse)').matches), touch);
    return page;
  }
  const settle = page => page.waitForTimeout(700);
  const shot = (page, name) => shots && page.screenshot({ path: path.join(shots, name + '.png') });
  const state = page => page.evaluate(() => {
    const S = __atlas.world.state, box = document.getElementById('inspector').getBoundingClientRect();
    const canvas = document.querySelector('#stage canvas').getBoundingClientRect();
    const i = __atlas.world.selected, node = i >= 0 ? __atlas.world.position(i) : null;
    return { left: S.left, selected: i >= 0 ? __atlas.model.nodes[i].id : null, z: __atlas.world.camera.z, node,
      sheet: __atlas.sheet.open, full: __atlas.sheet.full, x: box.x, y: box.y, w: box.width, map: [canvas.x, canvas.width], title: document.getElementById('sheetTitle').textContent,
      windows: [...document.querySelectorAll('.concept-window, .diagram-window')].filter(e => e.offsetParent).length };
  });
  const inView = locator => locator.evaluate(el => { // on screen and not covered by anything
    const r = el.getBoundingClientRect(), hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
    return r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth && el.contains(hit);
  });
  async function sheetMode(page, size, concept) {
    const s = await state(page);
    assert.equal(s.left, 0, 'no covered strip under a sheet');
    assert.deepEqual(s.map, [0, size.width], 'the map is full width');
    assert(s.x <= 9 && s.w >= size.width - 20, 'the sheet spans the width: ' + JSON.stringify(s));
    assert.equal(s.windows, 0);
    if (!concept) return s;
    assert.equal(s.selected, concept);
    assert(s.sheet && !s.full && s.y > size.height * .35, 'half open: ' + s.y);
    assert(s.node.x > 0 && s.node.x < size.width && s.node.y > 0 && s.node.y < s.y, 'the concept is visible above the sheet: ' + JSON.stringify(s.node));
    return s;
  }
  const locate = async (page, id) => { await page.evaluate(id => __atlas.locate(id), id); await settle(page); };
  try {
    { // Landscape: nothing is docked at rest; a result closes Search and leaves no box behind while writing.
      const page = await start(landscape);
      assert(await page.locator('#inspector').isHidden(), 'no panel at rest');
      await page.locator('#searchTrigger').tap(); await settle(page);
      assert(await inView(page.locator('.search-home .cluster-list .list-button').first()), 'the branches are in Search');
      await page.locator('#search').fill('Calcite'); await settle(page);
      await page.locator('#inspector .concept-list .list-button').first().tap(); await settle(page);
      await page.locator('.map-tools .note-tool').tap(); await settle(page);
      assert((await state(page)).selected && await page.locator('#inspector').isHidden(), 'search stays closed while writing');
      await page.context().close();
    }
    for (const size of [portrait, large, { width: 1024, height: 1366 }, split]) {
      const page = await start(size), name = size.width + 'x' + size.height;
      await sheetMode(page, size);
      assert(await page.locator('#inspector').isHidden(), 'no sheet at rest');
      await page.locator('#searchTrigger').tap(); await settle(page);
      assert(await inView(page.locator('#panelContent .list-button').first()), 'Search opens in the sheet with the branches');
      await shot(page, name + '-search');
      await locate(page, A);
      await sheetMode(page, size, A);
      const inline = page.locator('#panelContent .diagram.inline').first();
      await inline.locator('.zoom-view').scrollIntoViewIfNeeded();
      const [fig, view] = await Promise.all([inline, inline.locator('.zoom-view')].map(l => l.boundingBox()));
      assert(Math.abs(view.x - fig.x) < 1, 'diagram is left aligned');
      await page.locator('#inspector .panel').evaluate(el => { el.scrollTop = 0; });
      await shot(page, name + '-concept');
      // Drag to full height; the next concept comes back to half height and replaces the content.
      const bar = await page.locator('#sheetToggle').boundingBox();
      await page.mouse.move(bar.x + 60, bar.y + 20); await page.mouse.down();
      await page.mouse.move(bar.x + 60, 90, { steps: 8 }); await page.mouse.up(); await settle(page);
      assert.equal((await state(page)).full, true, 'draggable to full height');
      await locate(page, B);
      await sheetMode(page, size, B);
      await page.locator('.sheet-close').tap(); await settle(page);
      await sheetMode(page, size, A);
      await page.locator('.sheet-close').tap(); await settle(page);
      const closed = await sheetMode(page, size);
      assert.equal(closed.sheet, false); assert.equal(closed.selected, null); assert(await page.locator('#inspector').isHidden(), 'nothing left on screen');
      await page.context().close();
    }

    // Rotation both ways with a concept and its diagram open.
    let page = await start(portrait);
    await locate(page, B); await locate(page, A);
    const z = (await state(page)).z;
    await page.setViewportSize(landscape); await settle(page);
    const dw = page.locator('.diagram-window:visible'), cw = page.locator('.concept-window.front');
    await dw.waitFor();
    let s = await state(page);
    assert.equal(s.selected, A); assert(Math.abs(s.z - z) < .01, 'zoom kept');
    assert.equal((await cw.boundingBox()).width, 300);
    assert(s.node.x > 0 && s.node.x < landscape.width && s.node.y > 0 && s.node.y < landscape.height, 'concept on screen');
    await shot(page, 'landscape-diagram');
    await page.setViewportSize(portrait); await settle(page);
    await sheetMode(page, portrait, A);
    await page.locator('#panelContent .diagram.inline').first().waitFor();
    await shot(page, 'portrait-after-rotation');
    await page.locator('.sheet-close').tap(); await settle(page);
    await sheetMode(page, portrait, B); // the reading history survived both rotations
    await page.context().close();

    // A finger never lands perfectly still: a tap that wanders a few pixels is still a tap.
    page = await start(landscape);
    await locate(page, B);
    const cdp = await page.context().newCDPSession(page);
    const finger = async (x, y, dx, dy) => {
      const send = (type, px, py) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: px, y: py, id: 1 }] });
      await send('touchStart', x, y); for (let k = 1; k <= 4; k++) await send('touchMove', x + dx * k / 4, y + dy * k / 4); await send('touchEnd');
      await settle(page);
    };
    const resetAt = async () => { const r = await page.locator('#reset').boundingBox(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; };
    const home = await resetAt();
    await finger(home.x, home.y, -60, -40); // even a long slide never carries a button off under a finger
    assert.deepEqual(await resetAt(), home, 'a finger moved the Reset button');
    await locate(page, B); await page.evaluate(() => __atlas.world.select(-1)); await settle(page);
    const dot = await page.evaluate(id => { const w = __atlas.world, i = __atlas.model.nodes.findIndex(n => n.id === id), p = w.position(i), r = document.querySelector('#stage canvas').getBoundingClientRect(); return { x: p.x + r.x, y: p.y + r.y }; }, B);
    const before = await page.evaluate(() => ({ ...__atlas.world.camera }));
    await finger(dot.x, dot.y, 7, 6);
    assert.equal((await state(page)).selected, B, 'a slightly wandering tap selects the concept');
    assert(Math.abs((await page.evaluate(() => __atlas.world.camera.z)) - before.z) < .01);
    // Only reading text can be selected: a held finger or a drag never turns the controls or the whole screen blue.
    await locate(page, A);
    const selectable = sel => page.locator(sel).first().evaluate(el => getComputedStyle(el).userSelect);
    for (const s of ['body', '#reset', '.concept-window.front > header', '.concept-window.front summary']) assert.equal(await selectable(s), 'none', s);
    assert.equal(await selectable('.concept-window.front .definition'), 'text');
    await page.keyboard.press('Control+a');
    const picked = await page.evaluate(() => String(getSelection()));
    assert(!/Reset position/.test(picked), 'select all reaches the controls');
    await page.context().close();

    page = await start(landscape);
    await shot(page, 'landscape-rest');
    assert(await page.locator('#inspector').isHidden() && (await state(page)).left === 0, 'nothing covers the map');
    await locate(page, A);
    const thumb = page.locator('.concept-window.front .diagram-thumb').first();
    await page.locator('.diagram-window:visible .win-close').tap(); await settle(page);
    assert.equal(await page.locator('.diagram-window:visible').count(), 0);
    assert(await inView(thumb), 'closing folds to a visible thumbnail');
    await shot(page, 'landscape-folded');
    await thumb.tap(); await settle(page);
    assert.equal(await page.locator('.diagram-window:visible').count(), 1);
    // Tapping empty map folds it as well: nothing vanishes and no panel covers the thumbnail.
    const spot = await page.evaluate(() => {
      const w = __atlas.world, c = document.getElementById('map'), nodes = __atlas.model.nodes.map((n, i) => w.position(i));
      let best = null, far = 30;
      for (let y = 90; y < innerHeight - 90; y += 12) for (let x = 340; x < innerWidth - 30; x += 12) {
        if (document.elementFromPoint(x, y) !== c) continue;
        const box = c.getBoundingClientRect(), px = x - box.x, py = y - box.y; // a drawn name is a tap target too, and names differ with the fonts
        if (w.state.labelRects.some(r => px > r.x0 - 12 && px < r.x1 + 12 && py > r.y0 - 12 && py < r.y1 + 12)) continue;
        const d = Math.min(...nodes.map(p => Math.hypot(p.x - x, p.y - y)));
        if (d > far) { far = d; best = { x, y }; }
      }
      return best;
    });
    assert(spot, 'an empty spot on the map');
    await page.touchscreen.tap(spot.x, spot.y); await settle(page);
    assert.equal((await state(page)).selected, null);
    assert.equal(await page.locator('.diagram-window:visible').count(), 0);
    assert(await inView(thumb), 'tapping the map leaves the thumbnail visible');
    await shot(page, 'landscape-tapped-off');
    await thumb.tap(); await settle(page);
    assert.equal(await page.locator('.diagram-window:visible').count(), 1);
    // A second concept, then Split View and back.
    await locate(page, B);
    await page.setViewportSize(split); await settle(page);
    await sheetMode(page, split, B);
    await page.locator('.sheet-close').tap(); await settle(page);
    await sheetMode(page, split, A);
    await page.setViewportSize(landscape); await settle(page);
    assert.equal((await state(page)).selected, A);
    await page.context().close();

    // A diagram can be made bigger: its window resizes under a finger, and one button gives it the whole screen.
    for (const size of [landscape, portrait]) {
      page = await start(size);
      await locate(page, A);
      const wide = size === landscape, host = page.locator(wide ? '.diagram-window:visible' : '#panelContent').first();
      if (wide) {
        const win = await host.boundingBox(), grip = await host.locator('.rz-se').boundingBox();
        const cdp = await page.context().newCDPSession(page), x = grip.x + grip.width / 2, y = grip.y + grip.height / 2;
        const send = (type, dx) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: x + dx, y: y + dx / 2, id: 1 }] });
        await send('touchStart', 0); for (let k = 1; k <= 8; k++) await send('touchMove', k * 30); await send('touchEnd'); await settle(page);
        assert((await host.boundingBox()).width > win.width + 180, 'a finger resizes the diagram window');
      }
      const fig = host.locator('figure.diagram').first(), id = await fig.getAttribute('data-diagram');
      await fig.scrollIntoViewIfNeeded();
      const small = await fig.locator('.zoom-view').boundingBox();
      await fig.locator('.grow').tap(); await settle(page);
      const big = page.locator('.big-view figure[data-diagram="' + id + '"] .zoom-view'), box = await big.boundingBox();
      assert(box.width > size.width - 40 && box.height > size.height * .7 && box.height > small.height, 'enlarged to the screen: ' + JSON.stringify(box));
      assert(await inView(page.locator('.map-tools .note-tool')), 'the pen is at hand');
      await shot(page, size.width + '-enlarged');
      // Zoomed and dragged as far as a finger goes, the picture still fills its frame or sits in the middle of it.
      const zoom = page.locator('.big-view button[aria-label="Zoom into diagram"]');
      await zoom.tap(); await zoom.tap(); await settle(page);
      const touches = await page.context().newCDPSession(page);
      const slide = async (x, y, dx, dy) => {
        const send = (type, k) => touches.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: x + dx * k, y: y + dy * k, id: 1 }] });
        await send('touchStart', 0); for (let k = 1; k <= 8; k++) await send('touchMove', k / 8); await send('touchEnd'); await settle(page);
      };
      for (const [dx, dy] of [[1, 1], [-1, -1], [1, -1], [-1, 1]]) {
        await slide(box.x + box.width / 2, box.y + box.height / 2, dx * box.width * .45, dy * box.height * .45);
        await slide(box.x + box.width / 2, box.y + box.height / 2, dx * box.width * .45, dy * box.height * .45);
        const [frame, art] = await Promise.all([big, big.locator('image, svg > rect').first()].map(l => l.boundingBox()));
        for (const [at, len, from, room] of [[art.x, art.width, frame.x, frame.width], [art.y, art.height, frame.y, frame.height]]) {
          if (len <= room + 1) assert(Math.abs(at + len / 2 - from - room / 2) < 2, 'a picture that fits stays centred: ' + JSON.stringify([frame, art]));
          else assert(at <= from + 1 && at + len >= from + room - 1, 'a larger picture stays edge to edge: ' + JSON.stringify([frame, art]));
        }
      }
      // Nothing under or in the enlarged view can be selected, and reading text can again once it closes.
      const picking = () => page.locator('.definition').first().evaluate(el => getComputedStyle(el).userSelect);
      assert.equal(await picking(), 'none');
      // Turning the iPad keeps it open, and nothing else covers it.
      await page.setViewportSize(wide ? portrait : landscape); await settle(page);
      assert(await inView(page.locator('.big-view .win-close')), 'still open and uncovered after a turn');
      await page.setViewportSize(size); await settle(page);
      await page.locator('.big-view .win-close').tap(); await settle(page);
      assert.equal(await page.locator('.big-view').count(), 0);
      assert.equal(await page.locator('.zoom-view.zoomed').count(), 0, 'no zoom left behind');
      await settle(page);
      assert.equal(await picking(), 'text');
      assert.equal(await page.evaluate(() => String(getSelection())), '');
      if (wide) { // a window dragged by its title stops at the screen edge while the finger is still down
        const bar = await host.locator(':scope > header').boundingBox();
        const cdp = await page.context().newCDPSession(page), x = bar.x + 40, y = bar.y + bar.height / 2;
        const send = (type, px, py) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: px, y: py, id: 1 }] });
        for (const [tx, ty] of [[2, 2], [size.width - 2, size.height - 2]]) {
          const from = await host.locator(':scope > header').boundingBox();
          await send('touchStart', from.x + 40, from.y + from.height / 2);
          for (let k = 1; k <= 8; k++) await send('touchMove', from.x + 40 + (tx - from.x - 40) * k / 8, from.y + (ty - from.y) * k / 8);
          await page.waitForTimeout(200);
          const w = await host.boundingBox();
          assert(w.x >= 0 && w.y >= 0 && w.x + w.width <= size.width && w.y + w.height <= size.height, 'window stays on screen: ' + JSON.stringify(w));
          await send('touchEnd'); await settle(page);
        }
      }
      await page.context().close();
    }

    // Resizing hard in every direction, past the screen and back: the edges not being dragged stay put, nothing leaves the screen.
    for (const [size, finger] of [[landscape, true], [{ width: 1440, height: 900 }, false]]) {
      page = await start(size, finger);
      const cdp = await page.context().newCDPSession(page);
      const send = async (type, x, y) => {
        if (finger) return cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y, id: 1 }] });
        if (type === 'touchEnd') return page.mouse.up();
        await page.mouse.move(x, y); if (type === 'touchStart') await page.mouse.down();
      };
      for (const name of ['.diagram-window', '.concept-window']) for (const dir of ['n', 's', 'e', 'w', 'ne', 'nw', 'se', 'sw']) {
        await page.reload(); await page.waitForFunction(() => window.__atlas?.model);
        await page.evaluate(() => { localStorage.clear(); localStorage.setItem('tgeo.panel-figures', '1'); });
        await locate(page, A); await page.waitForTimeout(800);
        const host = page.locator(name + ':visible').first();
        await host.evaluate(el => { el.style.zIndex = 999; });
        const from = await host.boundingBox(), grip = await host.locator('.rz-' + dir).boundingBox();
        const x = grip.x + grip.width / 2, y = grip.y + grip.height / 2;
        const dx = dir.includes('w') ? -1 : dir.includes('e') ? 1 : 0, dy = dir.includes('n') ? -1 : dir.includes('s') ? 1 : 0;
        await send('touchStart', x, y);
        for (const k of [1, 0, 1, -.3, 1, .2, -.6, 1, 0]) {
          await send('touchMove', Math.max(0, Math.min(size.width - 1, x + dx * k * 900)), Math.max(0, Math.min(size.height - 1, y + dy * k * 700)));
          const r = await host.boundingBox(), why = `${name} ${dir} at ${k}: ${JSON.stringify(from)} -> ${JSON.stringify(r)}`;
          assert(r.x >= 0 && r.y >= 0 && r.x + r.width <= size.width && r.y + r.height <= size.height, 'off screen: ' + why);
          const same = (a, b) => Math.abs(a - b) < 1.5;
          if (!dir.includes('w')) assert(same(r.x, from.x), 'left edge moved: ' + why);
          if (!dir.includes('n')) assert(same(r.y, from.y), 'top edge moved: ' + why);
          if (!dir.includes('e')) assert(same(r.x + r.width, from.x + from.width), 'right edge moved: ' + why);
          // A diagram window widened from a side grows or shrinks downward with its picture until a height is chosen.
          if (!dir.includes('s') && !(name === '.diagram-window' && !dy)) assert(same(r.y + r.height, from.y + from.height), 'bottom edge moved: ' + why);
        }
        await send('touchEnd');
      }
      await page.context().close();
    }

    // A mouse keeps the desktop layout at every width from 780 px, portrait-shaped windows included.
    page = await start({ width: 900, height: 1100 }, false);
    s = await state(page);
    assert(await page.locator('#inspector').isHidden(), 'no panel at rest on a PC');
    await page.locator('#searchTrigger').click(); await settle(page); s = await state(page);
    assert(s.w >= 300 && s.w < 400, 'PC panel ' + s.w);
    await page.context().close();
    assert.deepEqual(errors, []);
    console.log('iPad portrait sheet, landscape column, rotation and Split View passed');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
