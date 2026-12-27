// Synthetic Pencil, coalesced samples and simultaneous touches. No physical Pencil required.
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium, webkit } = require('playwright');
const backend = require('./test-backend.cjs');
const url = pathToFileURL(path.join(__dirname, 'dist/index.html')).href;
const portrait = { width: 820, height: 1180 };
const landscape = { width: 1180, height: 820 };
const split = { width: 375, height: 780 };

(async () => {
  const browser = process.env.ATLAS_WEBKIT === '1' ? await webkit.launch() : await chromium.launch(backend.launch);
  try {
    const page = await browser.newPage({ viewport: { width: 1025, height: 768 }, hasTouch: true, reducedMotion: 'reduce' });
    const errors = [], requests = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', req => requests.push(req.url()));
    await page.addInitScript(() => {
      Object.defineProperty(navigator, 'storage', { value: { persist: async () => false } });
    });
    await backend.navigate(page, url);
    await page.waitForFunction(() => window.__atlas?.model);
    assert(!requests.some(s => s.includes('annotations.')), 'no ink assets on the map');
    const dialog = page.locator('.ink-editor');
    const control = name => dialog.getByRole('button', { name, exact: true });
    const count = () => dialog.locator('.ink-stroke').count();
    async function open(first = false) {
      await page.evaluate(() => __atlas.locate('G003546'));
      const pinned = page.locator('.sheet-annotate');
      await pinned.waitFor();
      await page.waitForFunction(() => {
        const r = document.querySelector('.sheet-annotate').getBoundingClientRect();
        return r.top > 0 && r.bottom <= innerHeight && document.elementFromPoint(r.x+10, r.y+20).closest('.sheet-annotate');
      });
      await pinned.tap();
      await dialog.locator('.ink-tools:not([inert])').waitFor();
      assert.match(await dialog.locator('.ink-warning').innerText(), first ? /may clear/ : /^$/);
      assert.equal(await dialog.locator('.ink-status').innerText(), first ? 'Pencil draws' : '');
      assert.equal(await control('Stroke eraser').innerText(), 'Eraser');
      for (const label of ['Pen', 'Highlighter', 'Undo', 'Redo'])
        assert.equal(await control(label).innerText(), label);
      assert.equal(await dialog.locator('.diagram').evaluate(el => el.style.transform), '', 'reduced motion');
    }
    async function gesture(events) {
      await dialog.locator('.zoom-view').evaluate((view, events) => {
        const m = view.querySelector('svg').getScreenCTM();
        for (const [type, x, y, pointerId = 1, pointerType = 'pen', width = 1, coalesced] of events) {
          const make = (x, y) => {
            const p = new DOMPoint(x, y).matrixTransform(m);
            const sample = new PointerEvent(type === 'lost' ? 'lostpointercapture' : 'pointer' + type, {
              bubbles: true, cancelable: true, isPrimary: pointerId !== 3, pointerType, pointerId,
              width, clientX: p.x, clientY: p.y, pressure: type === 'up' ? 0 : .75,
              buttons: type === 'up' ? 0 : 1
            });
            // WebKit derives synthetic tilt from altitude even with explicit tilt in the constructor.
            Object.defineProperties(sample, { tiltX: { value: 20 }, tiltY: { value: 10 } });
            return sample;
          };
          const event = make(x, y);
          if (coalesced) Object.defineProperty(event, 'getCoalescedEvents', { value: () => [make(...coalesced), event] });
          view.dispatchEvent(event);
        }
      }, events);
    }
    async function aligned() {
      // The 937 × 910 artwork has a writing gutter of 4% of the shorter side.
      const error = await dialog.locator('.ink-stroke path').first().evaluate(path => {
        const svg = path.closest('svg'), r = svg.getBoundingClientRect();
        const k = Math.min(r.width / (937 + 72.8), r.height / (910 + 72.8));
        const mark = path.getBBox();
        const dot = new DOMPoint(mark.x + mark.width/2, mark.y + mark.height/2).matrixTransform(path.getScreenCTM());
        return Math.hypot(dot.x - (r.left + r.width/2 + (455 - 937/2)*k),
          dot.y - (r.top + r.height/2 + (402.5 - 910/2)*k));
      });
      assert(error < 1, 'ink drift ' + error);
    }
    async function layout(size) {
      await page.setViewportSize(size);
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      assert(await dialog.evaluate(el => [...el.querySelectorAll('button')].every(btn => {
        const r = btn.getBoundingClientRect();
        return !r.width || (r.width >= 44 && r.height >= 44 && r.x >= 0 && r.y >= 0 && r.right <= innerWidth && r.bottom <= innerHeight);
      })), 'toolbar fits at ' + size.width);
      await aligned();
    }
    async function exportJSON() {
      await control('Ink options').click();
      const download = page.waitForEvent('download');
      await control('Export all annotations').click();
      const chunks = [];
      for await (const data of await (await download).createReadStream()) chunks.push(data);
      return JSON.parse(Buffer.concat(chunks).toString());
    }
    async function importJSON(data, message) {
      await dialog.locator('input[type=file]').setInputFiles({
        name: 'ink.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(data))
      });
      await dialog.locator('.ink-status').getByText(message).waitFor();
    }
    // Start at the narrowest window layout without first opening the sheet.
    // Previously a collision with the selected node could suppress the diagram.
    await page.evaluate(() => __atlas.locate('G003546'));
    const dw = page.locator('.diagram-window:visible').first();
    const annotate = page.locator('.sheet-annotate:visible, .ink-open:visible, .thumb-annotate:visible');
    await dw.locator('.ink-open').first().waitFor();
    assert.equal(await annotate.count(), 1);
    const initial = await dw.boundingBox();
    const beside = await page.locator('.concept-window.front').boundingBox();
    assert(initial.x + initial.width <= beside.x || initial.x >= beside.x + beside.width, 'the diagram opens beside its concept');
    await page.setViewportSize(portrait);
    await open(true);
    assert.equal(await annotate.count(), 1, 'the pinned action replaces the inline button');
    const reader = dialog.locator('.ink-reader');
    const paper = dialog.locator('.zoom-view');
    const grip = dialog.locator('.ink-grip');
    async function pull(dx, dy) {
      const r = await grip.boundingBox();
      const x = r.x + r.width / 2, y = r.y + r.height / 2;
      await page.mouse.move(x, y);
      await page.mouse.down();
      await page.mouse.move(x + dx, y + dy, { steps: 8 });
      // Pause before lifting, so a resize isn't interpreted as a flick.
      await page.waitForTimeout(110);
      await page.mouse.up();
    }
    await pull(0, -260);
    assert(Math.abs((await reader.boundingBox()).height - 260) < 2);
    await pull(0, -90);
    assert(Math.abs((await reader.boundingBox()).height - 350) < 2);
    await pull(0, 365);
    await reader.waitFor({ state: 'hidden' });
    await grip.tap();
    await reader.waitFor();
    await grip.tap();
    await reader.waitFor({ state: 'hidden' });
    assert.equal(await count(), 0);
    await control('Ink options').click();
    await control('Show concept text').click();
    await reader.locator('.definition').waitFor();
    assert(Math.abs((await reader.boundingBox()).height - 350) < 2);
    assert.equal(await reader.locator('h2').innerText(), 'Calcite');
    assert.equal(await reader.locator('.definition').textContent(), await page.locator('#panelContent .definition').first().textContent());
    assert(await reader.locator('.description-sources').count() > 0);
    assert((await reader.boundingBox()).y > (await paper.boundingBox()).y);
    await control('Add color').click();
    const hex = dialog.getByLabel('Hex color');
    await hex.fill('oops');
    assert(await control('Add').isDisabled());
    await hex.fill('#9734AC');
    await control('Add').click();
    assert.equal(await control('#9734AC').getAttribute('aria-pressed'), 'true');
    await control('Highlighter').click();
    assert.equal(await control('#9734AC').count(), 0, 'separate highlighter presets');
    await control('Pen').click();
    // Begin in the top margin, wholly outside the original SVG, with text open.
    await gesture([['down', 210, -26], ['move', 220, -25], ['up', 250, -24]]);
    assert.equal(await count(), 1);
    await page.setViewportSize(landscape);
    await page.waitForFunction(() => document.querySelector('.ink-reader').getBoundingClientRect().left >
      document.querySelector('.ink-editor .diagram').getBoundingClientRect().left);
    const width = (await reader.boundingBox()).width;
    await pull(-95, 0);
    assert(Math.abs((await reader.boundingBox()).width - width - 95) < 2);
    await control('Close concept text').click();
    await gesture([['down', -140, 470], ['up', -100, 480]]);
    assert.equal(await count(), 2);
    const marginBackup = await exportJSON();
    assert(marginBackup.strokes.every(s => s.color === '#9734ac'));
    assert(marginBackup.strokes.some(s => s.points[0][0] < -130));
    assert(marginBackup.strokes.some(s => s.points[0][1] < -20));
    await control('Done').click();
    await dialog.waitFor({ state: 'detached' });
    await dw.locator('.ink-overlay .ink-stroke').first().waitFor({ state: 'attached' });
    assert(await dw.locator('.ink-overlay').first().evaluate(layer => {
      const box = layer.ownerSVGElement.viewBox.baseVal;
      return box.x < -140 && box.y < -26;
    }), 'the regular diagram also includes margin notes');
    await page.setViewportSize(portrait);
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.model);
    await open();
    assert.equal(await count(), 2, 'margin ink persists');
    await control('#9734AC').click();
    await control('#9734AC').click();
    await hex.fill('6655BB');
    await control('Save').click();
    await control('#6655BB').click();
    await control('Remove color').click();
    assert.equal(await control('#6655BB').count(), 0);
    assert.deepEqual((await exportJSON()).strokes, marginBackup.strokes, 'editing presets leaves saved ink intact');
    await control('Zoom into diagram').click();
    await control('Fit').click();
    assert(await paper.evaluate(view => {
      const r = view.getBoundingClientRect(), g = view.querySelector('.ink-drawing');
      return getComputedStyle(g).clipPath === 'none' && [...g.children].every(mark => {
        const m = mark.getBoundingClientRect();
        return m.left >= r.left && m.right <= r.right && m.top >= r.top && m.bottom <= r.bottom;
      });
    }), 'Fit brings both margins into view');
    await control('Stroke eraser').click();
    await gesture([['down', -141, 470], ['up', -102, 479], ['down', 210, -26], ['up', 250, -24]]);
    assert.equal(await count(), 0);
    await importJSON(marginBackup, '2 strokes added.');
    assert.equal(await count(), 2);
    await gesture([['down', -141, 470], ['up', -102, 479], ['down', 210, -26], ['up', 250, -24]]);
    assert.equal(await count(), 0, 'successive erases stay aligned after importing margin notes');
    await control('Fit').click();
    await control('Pen').click();
    // A missing release must never eat the next letter. Exercise both a reused
    // pointer ID and a new one, followed by capture loss during the next mark.
    await gesture([
      ['down', 100, 200, 7], ['move', 105, 205, 7],
      ['down', 120, 200, 7], ['move', 125, 205, 7],
      ['down', 140, 200, 8], ['lost', 140, 200, 8], ['move', 145, 205, 8], ['up', 145, 205, 8]
    ]);
    assert.equal(await count(), 3, 'each pen contact should start a new stroke');
    const marks = (await exportJSON()).strokes.sort((a,b) => a.points[0][0] - b.points[0][0]);
    assert.deepEqual(marks.map(s => s.points.map(p => Math.round(p[0]))), [[100,105],[120,125],[140,145]]);
    for (const _ of marks) await control('Undo').click();
    assert.equal(await count(), 0);
    const firstRequests = requests.length;
    await gesture([['down', 400, 300, 2, 'touch'], ['up', 420, 320, 2, 'touch']]);
    assert.equal(await count(), 0);
    await gesture([['down', 420, 400], ['move', 460, 400, 1, 'pen', 1, [440, 405]], ['up', 490, 400]]);
    await layout(portrait);
    await control('Zoom into diagram').click();
    await aligned();
    const scale = () => dialog.locator('.zoom-view svg').evaluate(svg => svg.getScreenCTM().a);
    const before = await scale();
    await gesture([['down', 400, 400, 2, 'touch'], ['down', 490, 400, 3, 'touch'],
      ['move', 530, 400, 3, 'touch'], ['up', 530, 400, 3, 'touch'], ['up', 400, 400, 2, 'touch']]);
    assert(await scale() > before);
    await aligned();
    const left = async () => (await dialog.locator('.zoom-view svg').boundingBox()).x;
    const x = await left();
    await gesture([['down', 400, 400, 2, 'touch'], ['move', 420, 400, 2, 'touch'], ['up', 420, 400, 2, 'touch']]);
    assert(await left() > x);
    await layout(landscape);
    await layout(split);
    await layout(portrait);
    await control('Highlighter').click();
    await control('Yellow').click();
    await gesture([['down', 440, 470], ['up', 490, 470]]);
    await control('Stroke eraser').click();
    await gesture([['down', 450, 370], ['up', 450, 440]]);
    assert.equal(await count(), 1);
    await control('Undo').click();
    assert.equal(await count(), 2);
    await control('Redo').click();
    assert.equal(await count(), 1);
    await control('Undo').click();
    await control('Hide ink').click();
    assert(await dialog.locator('.ink-drawing').isHidden());
    await control('Show ink').click();
    assert.equal(requests.length, firstRequests, 'drawing stays local');
    const backup = await exportJSON();
    assert.equal(backup.version, 1);
    const first = backup.strokes.find(s => s.tool === 'pen');
    assert.deepEqual(first.target, { kind: 'diagram', id: 'VIS-A001' });
    assert.equal(first.points.length, 4);
    assert(Math.abs(first.points[1][0]-440) < .1 && Math.abs(first.points[1][1]-405) < .1);
    assert.deepEqual(first.points[1].slice(2), [.75, 20, 10]);
    await control('Done').click();
    await page.locator('.ink-overlay .ink-stroke').first().waitFor({ state: 'attached' });
    // The same diagram must survive changing layout, closing and reopening.
    const selected = await page.evaluate(() => __atlas.world.selected);
    const zoom = await page.evaluate(() => __atlas.world.camera.z);
    const zoomIn = page.locator('.diagram.inline .zoom-ctl button').last();
    // The sheet extends below the viewport, so reveal the control above the fold.
    await zoomIn.evaluate(btn => { btn.closest('.panel').scrollTop += btn.getBoundingClientRect().y - innerHeight + 160; });
    assert(await zoomIn.evaluate(btn => {
      const r = btn.getBoundingClientRect();
      return btn.offsetWidth === 36 && btn.offsetHeight === 36 && [-3, 39].every(x =>
        [-3, 39].every(y => document.elementFromPoint(r.left + x, r.top + y) === btn));
    }), '36px zoom button has a 44px touch target');
    await zoomIn.click();
    await page.setViewportSize(landscape);
    await dw.waitFor();
    const windowRect = await dw.boundingBox();
    const conceptRect = await page.locator('.concept-window.front').boundingBox();
    assert(windowRect.width <= 380);
    assert(windowRect.x + windowRect.width <= conceptRect.x || conceptRect.x + conceptRect.width <= windowRect.x);
    await dw.getByRole('button', { name: 'Close diagram' }).click();
    assert.equal(await annotate.count(), 0, 'a folded thumbnail only reopens the diagram');
    await page.locator('.diagram-thumb').first().click();
    await dw.locator('.ink-stroke').first().waitFor({ state: 'attached' });
    assert.equal(await dw.locator('.zoom-view').first().evaluate(v => v._zoom.s), 1.5);
    await page.emulateMedia({ reducedMotion: 'no-preference' });
    assert.equal(await annotate.count(), 1);
    await dw.locator('.ink-open').first().tap();
    await dialog.locator('.ink-tools:not([inert])').waitFor();
    await page.waitForFunction(() => !document.querySelector('.ink-editor .diagram').style.transform);
    assert.equal(await count(), 2);
    assert(await dialog.evaluate(async el => {
      el.querySelector('.ink-done').click();
      const fig = el.querySelector('.diagram');
      for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
      const shrinking = fig.offsetWidth > fig.getBoundingClientRect().width;
      el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }));
      return shrinking;
    }), 'Done shrinks toward thumbnail');
    await page.waitForFunction(() => !document.querySelector('.ink-editor .diagram').style.transform);
    await control('Done').click();
    await dialog.waitFor({ state: 'detached' });
    await page.emulateMedia({ reducedMotion: 'reduce' });
    for (const size of [portrait, { width: 620, height: 880 }, split, { width: 1024, height: 1366 }]) {
      await page.setViewportSize(size);
      await page.locator('#panelContent .diagram.inline .ink-stroke').first().waitFor({ state: 'attached' });
      await page.waitForFunction(() => __atlas.sheet.open && document.querySelector('#panelContent .zoom-view')?._zoom.s === 1.5);
      assert.equal(await page.locator('.concept-window:visible, .diagram-window:visible').count(), 0);
      assert.equal(await annotate.count(), 1);
      assert((await page.locator('#inspector').boundingBox()).y > size.height * .35);
      assert.equal(await page.evaluate(() => __atlas.world.selected), selected);
      assert(Math.abs(await page.evaluate(() => __atlas.world.camera.z) - zoom) < .01);
    }
    await page.evaluate(() => __atlas.locate('G003124'));
    await page.locator('.sheet-close').click();
    assert.equal(await page.evaluate(() => __atlas.world.selected), selected);
    await page.setViewportSize(portrait);
    await page.reload();
    await page.waitForFunction(() => window.__atlas?.model);
    await open();
    await aligned();
    assert.equal(await count(), 2);
    await control('Stroke eraser').click();
    await gesture([['down', 450, 400], ['up', 450, 400]]);
    assert.equal(await count(), 1);
    await importJSON(backup, '1 stroke added.');
    assert.equal(await count(), 2);
    await control('Undo').click();
    assert.equal(await count(), 2, 'undo erase must not duplicate a stroke restored by import');
    await control('Redo').click();
    assert.equal(await count(), 1, 'redo erase finds the imported stroke by ID');
    await control('Undo').click();
    await control('Pen').click();
    await gesture([['down', 200, 300], ['up', 250, 300]]);
    const extra = { ...first, id: 'a'.repeat(32), target: { kind: 'diagram', id: 'VIS-A002' } };
    await importJSON({ version: 1, strokes: [extra, extra, { ...first, color: '#dc283e' }] }, '1 stroke added.');
    await control('Undo').click();
    assert.equal(await count(), 2, 'undo draw finds the reloaded stroke by ID');
    await importJSON(backup, '0 strokes added.');
    await importJSON({ version: 1, strokes: [extra, {}] }, /Couldn’t import/);
    const merged = await exportJSON();
    assert.equal(merged.strokes.length, 3);
    for (const s of [...backup.strokes, extra]) assert.deepEqual(merged.strokes.find(r => r.id === s.id), s);
    // All clearing tests operate only on synthetic data in this temporary profile.
    await control('Stroke eraser').click();
    await control('Stroke eraser').click();
    await control('Clear this diagram').click();
    assert.equal(await count(), 0);
    assert.deepEqual((await exportJSON()).strokes, [extra]);
    await control('Undo').click();
    await control('Redo').click();
    assert.equal(await count(), 0);
    await control('Undo').click();
    assert.equal(await count(), 2);
    async function confirmAll() {
      await control('Ink options').click();
      await control('Clear ink…').click();
      await control('All diagrams on this device…').click();
    }
    await confirmAll();
    await control('Cancel').click();
    assert.deepEqual((await exportJSON()).strokes, merged.strokes);
    await confirmAll();
    await control('Clear all annotations').click();
    assert.equal((await exportJSON()).strokes.length, 0);
    await control('Undo').click();
    assert.deepEqual((await exportJSON()).strokes, merged.strokes);
    await control('Redo').click();
    assert.equal((await exportJSON()).strokes.length, 0);
    await control('Undo').click();
    assert.deepEqual((await exportJSON()).strokes, merged.strokes);
    assert.equal(await count(), 2);
    await control('Ink options').click();
    await dialog.getByRole('switch').check();
    await control('Ink options').click();
    await control('Pen').click();
    await gesture([['down', 420, 400, 2, 'touch', 70], ['up', 420, 400, 2, 'touch', 70],
      ['down', 420, 400, 2, 'touch'], ['down', 460, 400, 3, 'touch'], ['up', 460, 400, 3, 'touch'], ['up', 420, 400, 2, 'touch']]);
    assert.equal(await count(), 2);
    await gesture([['down', 420, 400, 2, 'touch'], ['up', 460, 400, 2, 'touch']]);
    assert.equal(await count(), 3);
    await dialog.locator('.zoom-view').click();
    assert.equal(await count(), 4);
    await control('Fit').click();
    const fitted = await scale();
    await gesture([['down', 100, 10], ['move', 110, -15], ['move', 120, 12]]);
    assert.equal(await count(), 5, 'live ink at edge');
    await gesture([['cancel', 120, 12]]);
    assert.equal(await count(), 5, 'interrupted Pencil retains the samples already drawn');
    assert(await dialog.locator('.zoom-view').evaluate(el =>
      !el.dispatchEvent(new Event('gesturestart', { bubbles: true, cancelable: true }))));
    await gesture([['down', 380, 400, 2, 'touch', 48], ['down', 510, 400, 3, 'touch', 50],
      ['move', 610, 400, 3, 'touch', 50], ['up', 610, 400, 3, 'touch'], ['up', 380, 400, 2, 'touch']]);
    assert(await scale() > fitted, 'broad fingertips still pinch');
    await control('Fit').click();
    assert.equal(await scale(), fitted);
    if (browser.browserType().name() === 'chromium') {
      const cdp = await page.context().newCDPSession(page);
      const pinch = (type, spread) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: spread ?
        [{ x: 410 - spread, y: 440, id: 1 }, { x: 410 + spread, y: 440, id: 2 }] : [] });
      await pinch('touchStart', 50);
      await pinch('touchMove', 100);
      await pinch('touchMove', 145);
      await pinch('touchEnd');
      assert(await scale() > fitted);
      assert.equal(await page.evaluate(() => visualViewport.scale), 1);
      await cdp.send('Emulation.setPageScaleFactor', { pageScaleFactor: 2 });
      await page.waitForFunction(() => document.querySelector('.ink-done').getBoundingClientRect().right <= visualViewport.width + visualViewport.offsetLeft);
      await control('Fit').click();
    }
    await control('Done').click();
    await dialog.waitFor({ state: 'detached' });
    assert(await page.evaluate(() => document.body.dispatchEvent(new Event('gesturestart', { bubbles: true, cancelable: true }))));
    assert.deepEqual(errors, []);
    console.log('Diagram ink, gestures, layout, history, IndexedDB and backup merge passed');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
