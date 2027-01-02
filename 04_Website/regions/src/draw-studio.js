// A small drawing studio for diagrams and maps: pen, paint, fill, lines and shapes, text, pictures, map templates
// (draw-maps.js), a selection tool and an eraser. Graphs, keys and symbols made earlier still open (draw-geo.js). Drawings are kept on this device only; nothing here
// enters Core.
// Everything drawn is a plain record (points, size, material), so it can be moved, reshaped, saved and exported.
(() => {
  'use strict';
  const M = globalThis.TGeoMarks;
  const NS = 'http://www.w3.org/2000/svg';

  const ICONS = {
    bucket: '<path d="M11 4l8 8-7.500 7.500a2 2 0 01-2.8 0L3.500 14.300a2 2 0 010-2.8z"/><path d="M4 13h14M20 16s2 2.500 2 3.800a2 2 0 01-4 0c0-1.300 2-3.800 2-3.800z"/>',
    paint: '<path d="M14 4l6 6-8.5 8.5a3 3 0 01-2 .9L4 20l.6-5.5a3 3 0 01.9-2z"/><path d="M11 7l6 6"/>',
    pen: '<path d="M4 20l1-4L16 5a2.1 2.1 0 013 3L8 19z"/>',
    erase: '<path d="M8 20h11"/><path d="M4.5 14.5l9-9a2 2 0 012.8 0l3.2 3.2a2 2 0 010 2.8L12 19H8.5l-4-4a.4.4 0 010-.5z"/>',
    undo: '<path d="M8 5L3.5 9.5 8 14"/><path d="M4 9.500h10a5.5 5.5 0 010 11h-3"/>',
    redo: '<path d="M16 5l4.5 4.5L16 14"/><path d="M20 9.5H10a5.500 5.500 0 000 11h3"/>',
    fit: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    map: '<path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14"/>',
    flow: '<path d="M3 14c5-5 8-5 11-3l1-4 6 7-8 4 .8-3c-3-2-6-1-9 2z"/>',
    select: '<path d="M6 3l12 10-5.5.6 3 6-2.5 1.2-3-6L6 19z"/>',
    label: '<path d="M5 6V4h14v2M12 4v16M9 20h6"/>',
    line: '<path d="M5 19L19 5"/>',
    arrow: '<path d="M5 19L19 5M10 5h9v9"/>',
    axes: '<path d="M5 3v16h16M3 5l2-2 2 2M19 17l2 2-2 2"/>',
    rect: '<rect x="4" y="6" width="16" height="12" rx="1"/>',
    ellipse: '<circle cx="12" cy="12" r="8"/>',
    image: '<rect x="3.5" y="4.5" width="17" height="15" rx="2.5"/><circle cx="9" cy="10" r="1.8"/><path d="M4 17l5-4 4 3 3-2.5 4 3.500"/>',
    more: '<path d="M5 12h.01M12 12h.01M19 12h.01" stroke-width="3"/>',
  };
  const icon = name => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
  const TOOLS = [['select', 'Select'], ['map', 'Map'], ['pen', 'Pen'], ['paint', 'Paint'], ['fill', 'Fill'], ['line', 'Shapes'], ['label', 'Text'], ['image', 'Image'], ['erase', 'Erase']];
  const SIZES = { erase: [10, 24, 55], paint: [14, 40, 100], pen: [2, 3.5, 7], line: [1.5, 3, 5], label: [16, 22, 32] };
  const FLOW = [7, 15, 28];
  const SHAPES = { line: 'Straight line', arrow: 'Arrow', flow: 'Flow arrow: its width shows how much', axes: 'Graph axes', rect: 'Box', ellipse: 'Circle from its centre' };
  const PENS = { Ink: '#2f2a24', Blue: '#17557c', Red: '#b23a2c', Green: '#3f6b35', White: '#fffdf6' };
  // Brushes. Every stroke starts plain; the textured ones and the reader's own are there to be picked.
  const TEXTURES = { colour: 'Plain', land: 'Land', sand: 'Sand', water: 'Water', rock: 'Rock' };
  const BRUSHES = 'tgeo.brushes';
  function ownBrushes() {
    try {
      return JSON.parse(localStorage.getItem(BRUSHES) || '[]').filter(b => TEXTURES[b.material] && /^#[0-9a-f]{6}$/i.test(b.colour) && b.size > 0);
    } catch { return []; }
  }
  // Sides and corners of a box, as how far each one lies across and down it.
  const SIDES = { nw: [0, 0], n: [.5, 0], ne: [1, 0], e: [1, .5], se: [1, 1], s: [.5, 1], sw: [0, 1], w: [0, .5] };
  const CURSORS = { nw: 'nwse-resize', se: 'nwse-resize', ne: 'nesw-resize', sw: 'nesw-resize', n: 'ns-resize', s: 'ns-resize', e: 'ew-resize', w: 'ew-resize' };

  const el = (tag, attrs = {}, html) => {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    if (html !== undefined) node.innerHTML = html;
    return node;
  };
  const newId = () => Array.from(crypto.getRandomValues(new Uint8Array(6)), b => b.toString(16).padStart(2, '0')).join('');

  // ------------------------------------------------------------ kept on this device
  let connection;
  function database() {
    return connection ||= new Promise((resolve, reject) => {
      const request = indexedDB.open('tgeo-drawings', 1);
      request.onupgradeneeded = () => request.result.createObjectStore('drawings', { keyPath: 'id' });
      request.onsuccess = () => {
        const db = request.result;
        db.onversionchange = db.onclose = () => { db.close(); connection = null; };
        resolve(db);
      };
      request.onerror = () => reject(request.error);
    }).catch(error => { connection = null; throw error; });
  }
  async function transaction(mode, work) {
    const db = await database();
    return new Promise((resolve, reject) => {
      const tx = db.transaction('drawings', mode);
      tx.onabort = tx.onerror = () => reject(tx.error);
      const result = work(tx.objectStore('drawings'));
      tx.oncomplete = () => resolve(result?.result);
    });
  }
  const store = {
    all: () => transaction('readonly', s => s.getAll()).then(list => list.sort((a, b) => b.updated - a.updated)),
    put: drawing => transaction('readwrite', s => s.put(drawing)).then(done => {
      // Tells the atlas, on a later visit, that there are drawings to show.
      try { localStorage.setItem('tgeo.has-drawings', '1'); } catch {}
      return done;
    }),
    remove: id => transaction('readwrite', s => s.delete(id)),
  };

  // A chosen picture, scaled down so that it stays light enough to keep on the device.
  async function readPicture(file) {
    const url = URL.createObjectURL(file);
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      const w = img.naturalWidth || 800, h = img.naturalHeight || 600;
      const k = Math.min(1, 1600 / Math.max(w, h));
      const canvas = el('canvas', { width: Math.round(w * k), height: Math.round(h * k) });
      canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
      const src = /png|gif|svg|webp/.test(file.type) ? canvas.toDataURL('image/png') : canvas.toDataURL('image/jpeg', .85);
      return { src, w: canvas.width, h: canvas.height };
    } finally { URL.revokeObjectURL(url); }
  }

  async function download(drawing) {
    await M.loadMaps(drawing.objects);
    const title = drawing.title || 'Drawing';
    const link = el('a', { download: title.replace(/[\\/:*?"<>|]+/g, ' ').trim() + '.svg' });
    link.href = URL.createObjectURL(new Blob([M.toSVG(drawing, title)], { type: 'image/svg+xml' }));
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  }

  const freshPage = concept => {
    const tall = innerHeight > innerWidth * 1.15;
    return { id: newId(), title: concept?.name || '', concept: concept?.id || null,
      width: tall ? 760 : 1100, height: tall ? 1040 : 760, objects: [], updated: 0 };
  };

  // Opens the studio over whatever is on screen. options: { drawing, concept: {id, name}, onClose }.
  function open(options = {}) {
    const root = el('div', {});
    document.body.append(root);
    const before = document.activeElement;
    const studio = mount(root, { ...options, onClose: () => {
      root.remove();
      before?.focus?.();
      options.onClose?.();
    } });
    return studio;
  }

  function mount(root, options = {}) {
    let doc = options.drawing || freshPage(options.concept);
    let objects = doc.objects.map(M.upgrade);
    const past = [], future = [];
    const state = { tool: 'pen', rub: true, paintColour: '#e07a5f', fillColour: '#f3e3a6', size: { erase: 1, paint: 1, pen: 1, line: 1, label: 1 }, shape: 'line', dash: false, fill: '', material: 'colour', plainColour: '#e07a5f', paintSize: 40, colour: PENS.Ink, reshape: false, adding: false, map: null };
    let picked = [], latest = null;
    const view = { x: 0, y: 0, k: 1 };

    root.classList.add('draw-studio');
    root.innerHTML = '';
    const stage = el('div', { class: 'ds-stage' });
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('class', 'ds-page');
    const paper = document.createElementNS(NS, 'rect');
    paper.setAttribute('class', 'ds-paper');
    paper.setAttribute('width', doc.width);
    paper.setAttribute('height', doc.height);
    paper.setAttribute('rx', 18);
    paper.setAttribute('fill', M.PAPER);
    // Whatever is being traced, maps, settled paint, the paint being laid now, writing, then the selection marks. A
    // stroke in progress redraws only its own run.
    const [mapLayer, paintLayer, liveLayer, tracedLayer, writingLayer, draftLayer, selectLayer] = Array.from({ length: 7 }, () => document.createElementNS(NS, 'g'));
    selectLayer.setAttribute('class', 'ds-selection');
    svg.append(paper, tracedLayer, mapLayer, paintLayer, liveLayer, writingLayer, draftLayer, selectLayer);
    stage.append(svg);

    const history = el('div', { class: 'ds-bar ds-history' });
    const undoButton = el('button', { type: 'button', 'aria-label': 'Undo', title: 'Undo' }, icon('undo'));
    const redoButton = el('button', { type: 'button', 'aria-label': 'Redo', title: 'Redo' }, icon('redo'));
    const fitButton = el('button', { type: 'button', 'aria-label': 'Fit to screen', title: 'Fit to screen' }, icon('fit'));
    const menuButton = el('button', { type: 'button', 'aria-label': 'Drawings and export', title: 'Drawings and export', 'aria-expanded': 'false' }, icon('more'));
    history.append(undoButton, redoButton, fitButton, menuButton);
    const head = el('div', { class: 'ds-bar ds-head' });
    const doneButton = el('button', { type: 'button', class: 'ds-done' }, 'Done');
    const titleInput = el('input', { class: 'ds-title', 'aria-label': 'Drawing name', placeholder: 'Untitled drawing', maxlength: '80' });
    if (options.onClose) head.append(doneButton);
    head.append(titleInput);
    const menu = el('div', { class: 'ds-menu' });
    menu.hidden = true;
    const picker = el('input', { type: 'file', accept: 'image/*', class: 'ds-file' });
    const dock = el('div', { class: 'ds-bar ds-dock', role: 'toolbar', 'aria-label': 'Drawing tools' });
    const optionsBar = el('div', { class: 'ds-bar ds-options' });
    const hint = el('p', { class: 'ds-hint' });
    const unlockButton = el('button', { type: 'button', title: 'Traced pictures are faint, locked and left out of the export' },
      '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/></svg><span>Tracing · Unlock</span>');
    const traceBar = el('div', { class: 'ds-bar ds-trace' });
    traceBar.append(unlockButton);
    traceBar.hidden = true;
    const brushMenu = el('div', { class: 'ds-menu ds-brushes' });
    brushMenu.hidden = true;
    root.append(stage, head, history, traceBar, hint, optionsBar, dock, menu, brushMenu, picker);

    for (const [tool, name] of TOOLS) {
      const b = el('button', { type: 'button', 'data-tool': tool }, icon(tool === 'fill' ? 'bucket' : tool) + `<span>${name}</span>`);
      b.onclick = () => {
        finishLabel();
        brushMenu.hidden = true;
        if (tool === 'image') return picker.click();
        state.tool = tool;
        if (tool !== 'select') select(null);
        marquee = null;
        state.adding = false;
        aimed = null;
        // Choosing Select takes what was just drawn, or the only thing there is.
        if (tool === 'select' && !picked.length) {
          const free = objects.filter(o => !o.trace);
          const obvious = free.find(o => o.id === latest) || (free.length === 1 ? free[0] : null);
          if (obvious) picked = [obvious.id];
        }
        controls();
        draw();
      };
      dock.append(b);
    }

    // ------------------------------------------------------------ drawing and history
    let frame = 0, draft = null, preview = null, stamps = 0, aimed = null;
    function draw() {
      frame = 0;
      const shown = preview || (draft ? [...objects, draft] : objects);
      // A line being drawn is shown by itself, so that a full page is not drawn again under every movement of the tip.
      const alone = !preview && draft && !M.groupOf(draft);
      const [painted, traced, written, maps] = M.split(alone ? objects : shown);
      draftLayer.innerHTML = alone ? M.plain([draft]) : '';
      const waiting = [...maps, ...traced].filter(o => o.type === 'map' && !M.mapReady(o));
      if (waiting.length) M.loadMaps(waiting).then(() => { for (const o of shown) if (o.type === 'map') o.stamp = 0; draw(); })
        .catch(() => say('The map did not load. Check the connection and open the drawing again.'));
      const put = (layer, key, html) => { if (layer.key !== key) { layer.innerHTML = html(); layer.key = key; } };
      const sig = list => list.map(o => o.stamp ||= ++stamps).join();
      put(mapLayer, sig(maps), () => M.plain(maps));
      put(tracedLayer, sig(traced), () => M.plain(traced));
      let from = painted.length;
      // A stroke joins the run of the same material before it, so that run is redrawn with it.
      if (draft && M.groupOf(draft)) {
        from--;
        while (from && M.groupOf(painted[from - 1]) === M.groupOf(draft)) from--;
      }
      put(paintLayer, sig(painted.slice(0, from)), () => M.paint(painted.slice(0, from)));
      put(liveLayer, sig(painted.slice(from)), () => M.paint(painted.slice(from)));
      // A new stroke is added after the ones already on the page.
      const key = sig(written);
      if (writingLayer.key && key.startsWith(writingLayer.key + ',')) {
        writingLayer.insertAdjacentHTML('beforeend', M.plain(written.slice(writingLayer.key.split(',').length)));
        writingLayer.key = key;
      } else put(writingLayer, key, () => M.plain(written));
      const size = M.pageSize({ ...doc, objects: shown });
      if (svg.getAttribute('viewBox') !== `0 0 ${size.width} ${size.height}`) {
        for (const node of [paper, svg]) { node.setAttribute('width', size.width); node.setAttribute('height', size.height); }
        svg.setAttribute('viewBox', `0 0 ${size.width} ${size.height}`);
        if (fitted && stage.clientWidth) fit();
      }
      outline(selection(shown));
      traceBar.hidden = !objects.some(o => o.trace);
      undoButton.disabled = !past.length;
      redoButton.disabled = !future.length;
      hint.hidden = objects.length > 0 || !!draft;
    }
    const soon = () => { frame ||= requestAnimationFrame(draw); };
    // A key lists the symbols on the page, so it is brought up to date with every change.
    function keyed(list) {
      const kinds = [...new Set(list.filter(o => o.type === 'symbol' && o.kind !== 'north').map(o => o.kind))];
      return list.map(o => o.type === 'key' && o.kinds.join() !== kinds.join() ? { ...o, kinds, stamp: 0 } : o);
    }
    function commit(next) {
      next = keyed(next);
      const old = new Set(objects.map(o => o.id));
      latest = next.findLast(o => !old.has(o.id))?.id || latest;
      past.push(objects);
      if (past.length > 100) past.shift();
      future.length = 0;
      objects = next;
      save();
      draw();
    }
    function step(from, to) {
      if (!from.length) return;
      to.push(objects);
      objects = from.pop();
      picked = picked.filter(id => objects.some(o => o.id === id));
      save();
      controls();
      draw();
    }
    undoButton.onclick = () => step(past, future);
    redoButton.onclick = () => step(future, past);

    // ------------------------------------------------------------ saving
    let timer = 0, kept = !!options.drawing;
    const record_ = () => ({ ...doc, objects: objects.map(({ stamp, ...o }) => o), updated: Date.now() });
    function flush() {
      clearTimeout(timer);
      timer = 0;
      // An untouched new page is not worth keeping.
      if (!objects.length && !kept) return Promise.resolve();
      kept = true;
      return store.put(record_()).catch(() => say('This browser would not keep the drawing. Export it to keep a copy.'));
    }
    function save() { clearTimeout(timer); timer = setTimeout(flush, 500); }
    const hidden = () => { if (timer) flush(); };
    addEventListener('pagehide', hidden);
    document.addEventListener('visibilitychange', hidden);
    function say(text) {
      const note = el('p', { class: 'ds-note', role: 'status' });
      note.textContent = text;
      root.append(note);
      setTimeout(() => note.remove(), 4000);
    }
    function load(next) {
      doc = next;
      objects = doc.objects.map(M.upgrade);
      kept = next.updated > 0;
      past.length = future.length = 0;
      picked = [];
      latest = null;
      brushMenu.hidden = true;
      titleInput.value = doc.title || '';
      svg.removeAttribute('viewBox');
      controls();
      draw();
      if (stage.clientWidth) fit();
    }
    titleInput.oninput = () => { doc = { ...doc, title: titleInput.value }; if (objects.length || kept) save(); };
    titleInput.onkeydown = e => { if (e.key === 'Enter') titleInput.blur(); };
    doneButton.onclick = async () => {
      finishLabel();
      await flush();
      removeEventListener('pagehide', hidden);
      document.removeEventListener('visibilitychange', hidden);
      removeEventListener('keydown', keys, true);
      removeEventListener('keyup', keys, true);
      options.onClose?.();
    };

    // ------------------------------------------------------------ menu: export, new page, saved drawings
    function closeMenu() { menu.hidden = true; menuButton.setAttribute('aria-expanded', 'false'); }
    menuButton.onclick = async () => {
      if (!menu.hidden) return closeMenu();
      finishLabel();
      await flush();
      menu.replaceChildren();
      const item = (text, act) => {
        const b = el('button', { type: 'button' });
        b.textContent = text;
        b.onclick = act;
        menu.append(b);
        return b;
      };
      item('Export SVG', () => { closeMenu(); download(record_()); });
      item('New drawing', () => { closeMenu(); load(freshPage(options.concept)); });
      if (kept) {
        let sure = false;
        const remove = item('Delete this drawing', async () => {
          if (!sure) { sure = true; remove.textContent = 'Tap again to delete it'; return; }
          closeMenu();
          clearTimeout(timer);
          await store.remove(doc.id).catch(() => {});
          load(freshPage(options.concept));
        });
      }
      const list = await store.all().catch(() => []);
      const others = list.filter(d => d.id !== doc.id);
      await M.loadMaps(others.slice(0, 30).flatMap(d => d.objects)).catch(() => {});
      if (others.length) {
        const grid = el('div', { class: 'ds-saved' });
        for (const saved of others.slice(0, 30)) {
          const b = el('button', { type: 'button' });
          const thumb = el('img', { alt: '' });
          thumb.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(M.toSVG(saved));
          const name = el('span');
          name.textContent = saved.title || 'Untitled drawing';
          b.append(thumb, name);
          b.onclick = () => { closeMenu(); load(saved); };
          grid.append(b);
        }
        menu.append(grid);
      }
      menu.hidden = false;
      menuButton.setAttribute('aria-expanded', 'true');
    };

    // ------------------------------------------------------------ pictures
    picker.onchange = async () => {
      const file = picker.files[0];
      picker.value = '';
      if (!file) return;
      try {
        const { src, w, h } = await readPicture(file);
        const k = Math.min(1, doc.width * .9 / w, doc.height * .9 / h);
        const made = { id: newId(), type: 'image', src, w: w * k, h: h * k, trace: false,
          points: [[(doc.width - w * k) / 2, (doc.height - h * k) / 2]] };
        commit([...objects, made]);
        state.tool = 'select';
        select(made.id);
        controls();
      } catch { say('That picture could not be opened.'); }
    };

    // ------------------------------------------------------------ labels
    let editing = null;
    function finishLabel() {
      if (!editing) return;
      const { box, object } = editing;
      editing = null;
      const text = box.value.trim().slice(0, 300);
      box.remove();
      const others = objects.filter(o => o.id !== object.id);
      const existed = others.length !== objects.length;
      if (!text) { if (existed) commit(others); return; }
      if (existed && text === object.text) return draw();
      const made = { ...object, text, stamp: 0 };
      commit(existed ? objects.map(o => o.id === object.id ? made : o) : [...objects, made]);
    }
    function writeLabel(object) {
      finishLabel();
      const box = el('textarea', { class: 'ds-label-input', rows: '1', 'aria-label': 'Label text', placeholder: 'Label' });
      box.value = object.text || '';
      const [x, y] = object.points[0];
      const sx = Math.max(90, Math.min(stage.clientWidth - 90, x * view.k + view.x));
      const sy = Math.max(70, Math.min(stage.clientHeight - 60, y * view.k + view.y));
      box.style.left = sx + 'px';
      box.style.top = sy + 'px';
      editing = { box, object };
      root.append(box);
      box.focus();
      box.onkeydown = e => {
        e.stopPropagation();
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); finishLabel(); }
        if (e.key === 'Escape') { box.value = object.text || ''; finishLabel(); }
      };
      box.onblur = finishLabel;
    }

    // ------------------------------------------------------------ maps
    const mapsHere = () => objects.filter(o => o.type === 'map');
    // The map the Map tool acts on. One being traced is locked.
    const activeMap = () => { const free = mapsHere().filter(o => !o.trace); return free.find(o => o.id === state.map) || free.at(-1); };
    const changeMap = (map, change) => { commit(objects.map(o => o.id === map.id ? { ...o, ...change, stamp: 0 } : o)); controls(); };
    function addMap(template) {
      const map = mapsHere().at(-1);
      state.adding = false;
      const made = { id: newId(), type: 'map', template, projection: 'equal', fills: {}, names: {}, plain: true,
        points: [[20, 76]], w: doc.width - 40, h: doc.height - 250 };
      // A further map goes beside the others on a wide page and below them on a tall one, so nothing is covered.
      if (map) {
        const boxes = mapsHere().map(M.mapBounds);
        if (doc.width > doc.height) {
          made.w = Math.max(430, M.mapFrame(made).w);
          made.points = [[Math.max(...boxes.map(([x, , w]) => x + w)) + 30, 76]];
        } else {
          made.h = M.mapFrame(made).h;
          made.points = [[20, Math.max(...boxes.map(([, y, , h]) => y + h)) + 40]];
        }
      }
      state.map = made.id;
      fitted = true;
      commit([...objects, made]);
      fit();
      controls();
      draw();
    }
    // Undo brings it back.
    function deleteMap() {
      const map = activeMap();
      if (!map) return;
      pill?.remove();
      commit(objects.filter(o => o.id !== map.id));
      controls();
    }
    let pill;
    // Says what was tapped.
    function named(text) {
      pill?.remove();
      pill = el('p', { class: 'ds-note ds-area', role: 'status' });
      pill.textContent = text;
      root.append(pill);
      const mine = pill;
      setTimeout(() => mine.remove(), 2500);
    }
    // With the Map tool, a tap on a map makes it the one the settings act on.
    function tapMap(x, y) {
      for (const node of document.elementsFromPoint(x, y)) {
        const map = objects.find(o => o.id === node.closest('[data-id]')?.dataset.id);
        if (map?.type !== 'map' || map.trace || M.rubbed(map, fromScreen(x, y))) continue;
        if (state.map !== map.id) { state.map = map.id; controls(); draw(); }
        if (node.dataset.area) named(node.dataset.area);
        return;
      }
    }

    // ------------------------------------------------------------ selection
    const selection = (list = objects) => picked.length ? list.filter(o => picked.includes(o.id)) : [];
    function select(ids) {
      const next = [ids].flat().filter(Boolean);
      if (next.join() === picked.join()) return;
      picked = next;
      state.reshape = false;
      controls();
      draw();
    }
    function bounds(o) {
      if (o.type === 'shape') {
        const line = M.trace(o), xs = line.map(p => p[0]), ys = line.map(p => p[1]);
        return [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)];
      }
      if (o.type === 'image' || o.type === 'climate' || o.type === 'pyramid') return [o.points[0][0], o.points[0][1], o.w, o.h];
      if (o.type === 'symbol') return [o.points[0][0] - o.size / 2, o.points[0][1] - o.size / 2, o.size, o.size];
      if (o.type === 'key') return M.keyBounds(o);
      if (o.type === 'map') return M.mapBounds(o);
      if (o.type === 'label') {
        const rows = o.text.split('\n'), w = Math.max(...rows.map(r => r.length)) * o.size * .56, [x, y] = o.points[0];
        const dx = !o.points[1] ? -w / 2 : o.points[1][0] < x ? 0 : -w;
        return [x + dx, y - o.size, w, rows.length * o.size * 1.25];
      }
      const xs = o.points.map(p => p[0]), ys = o.points.map(p => p[1]);
      const pad = o.type === 'paint' || o.type === 'flow' ? o.size / 2 : 4;
      return [Math.min(...xs) - pad, Math.min(...ys) - pad, Math.max(...xs) - Math.min(...xs) + 2 * pad, Math.max(...ys) - Math.min(...ys) + 2 * pad];
    }
    const span = pts => {
      const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
      return [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)];
    };
    // The box a thing is resized by, or nothing for lines (resized by their ends) and the key.
    function frameOf(o) {
      if (o.type === 'image' || o.type === 'climate' || o.type === 'pyramid' || o.type === 'symbol' || o.type === 'label') return bounds(o);
      if (o.type === 'map') { const box = M.mapFrame(o); return [box.x, box.y, box.w, box.h]; }
      if (o.type === 'shape') return o.kind === 'line' ? null : span(M.trace(o));
      return o.type === 'pen' || o.type === 'paint' ? span(o.points) : null;
    }
    const boxOf = o => frameOf(o) || bounds(o);
    // The box round several things at once.
    function around(list) {
      const boxes = list.map(boxOf);
      return span(boxes.flatMap(([x, y, w, h]) => [[x, y], [x + w, y + h]]));
    }
    // Where the dashed outline goes: a little outside the things, so the handles do not cover them.
    function outlineBox(list) {
      const [x, y, w, h] = list.length > 1 ? around(list) : boxOf(list[0]), pad = 6 / view.k;
      return [x - pad, y - pad, w + 2 * pad, h + 2 * pad];
    }
    // Corners of things with a shape of their own (pictures, circles, strokes) keep it; the corners of boxes and
    // axes are free. Sides always stretch. Maps, words and symbols only scale, and so do several things together.
    const scaleOnly = o => o.type === 'map' || o.type === 'label' || o.type === 'symbol';
    function handles(list) {
      if (!list.length) return [];
      const [o] = list, one = list.length === 1;
      const ends = !one ? [] : o.type === 'arrow' ? o.points.map((p, i) => [i, p])
        : o.type === 'shape' && o.kind === 'line' || o.type === 'flow' ? [[0, o.points[0]], [1, o.points.at(-1)]]
        : o.type === 'label' && o.points[1] ? [[1, o.points[1]]] : [];
      const box = one ? frameOf(o) : around(list);
      if (!box) return ends.map(([id, p]) => ({ id, x: p[0], y: p[1] }));
      const [x, y, w, h] = outlineBox(list);
      const sides = Object.entries(SIDES).filter(([id, [u]]) => {
        if (id.length === 2) return true;
        // No side handles where there is nothing to stretch, or no room for them under a finger.
        return one && !scaleOnly(o) && (u === .5 ? box[3] > 2 && w * view.k > 70 : box[2] > 2 && h * view.k > 70);
      }).map(([id, [u, v]]) => ({ id, x: x + w * u, y: y + h * v }));
      return [...sides, ...ends.map(([id, p]) => ({ id, x: p[0], y: p[1] }))];
    }
    // The handle under the finger. Inside a small thing most of it still moves the thing.
    function handleAt(list, p, touch) {
      if (!list.length) return null;
      let reach = (touch ? 22 : 12) / view.k;
      const [x, y, w, h] = outlineBox(list);
      if (within([x, y, w, h], p) && (list.length > 1 || frameOf(list[0]))) reach = Math.min(reach, Math.max(8 / view.k, Math.min(w, h) / 3));
      let found = null;
      for (const spot of handles(list)) { const d = M.dist([spot.x, spot.y], p); if (d < reach) { reach = d; found = spot.id; } }
      return found;
    }
    const within = ([x, y, w, h], p) => p[0] >= x && p[0] <= x + w && p[1] >= y && p[1] <= y + h;
    // A thing stretched by (sx, sy) about the point (ax, ay).
    function scaled(o, ax, ay, sx, sy, alone) {
      const to = p => [ax + (p[0] - ax) * sx, ay + (p[1] - ay) * sy, ...p.slice(2)];
      if (o.type === 'label') sx = sy = Math.max(8, Math.min(160, o.size * sx)) / o.size;
      const next = { ...o, stamp: 0, ...(o.cuts && { cuts: o.cuts.map(c => ({ r: c.r * Math.sqrt(sx * sy), points: c.points.map(to) })) }) };
      if (o.type === 'symbol') return { ...next, size: o.size * sx, points: [to(o.points[0])] };
      // Alone, the words grow and still point at the same thing.
      if (o.type === 'label') return { ...next, size: o.size * sx, points: [to(o.points[0]), ...(alone ? o.points.slice(1) : o.points.slice(1).map(to))] };
      if (o.type === 'map') { const box = M.mapFrame(o); return { ...next, points: [to([box.x, box.y])], w: box.w * sx, h: box.h * sy }; }
      if (o.type === 'image' || o.type === 'climate' || o.type === 'pyramid') return { ...next, points: [to(o.points[0])], w: o.w * sx, h: o.h * sy };
      return { ...next, points: o.points.map(to) };
    }
    // A handle dragged by (dx, dy): the opposite side or corner stays where it is.
    function resized(list, id, dx, dy) {
      const one = list.length === 1, [o] = list;
      const [x, y, w, h] = one ? frameOf(o) : around(list), [u, v] = SIDES[id], out = [u * 2 - 1, v * 2 - 1];
      const least = size => Math.min(1, 16 / (size || 1));
      let sx = 1, sy = 1;
      if (id.length === 2 && !(one && o.type === 'shape' && (o.kind === 'rect' || o.kind === 'axes'))) {
        const grown = ((w + out[0] * dx) * w + (h + out[1] * dy) * h) / (w * w + h * h || 1);
        sx = sy = Math.max(least(Math.max(w, h)), grown);
      } else {
        if (out[0] && w > 2) sx = Math.max(least(w), (w + out[0] * dx) / w);
        if (out[1] && h > 2) sy = Math.max(least(h), (h + out[1] * dy) / h);
      }
      const ax = x + w * (1 - u), ay = y + h * (1 - v);
      return list.map(q => scaled(q, ax, ay, sx, sy, one));
    }
    function outline(list) {
      // With several maps, a plain frame shows which one the map buttons act on. With the eraser, a frame shows the map
      // about to be rubbed or removed.
      const active = !list.length && (state.tool === 'map' && mapsHere().length > 1 && activeMap()
        || state.tool === 'erase' && objects.find(q => q.id === aimed));
      const shown = active ? [active] : list, k = view.k;
      let html = '';
      if (shown.length) {
        const [x, y, w, h] = outlineBox(shown);
        html = `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${4 / k}" stroke-width="${1.5 / k}" stroke-dasharray="${6 / k} ${5 / k}"/>`;
        // Each of several things is framed too, so it shows what was caught.
        if (list.length > 1) for (const q of list) {
          const [x2, y2, w2, h2] = boxOf(q);
          html += `<rect x="${x2}" y="${y2}" width="${w2}" height="${h2}" stroke-width="${1 / k}" opacity=".5"/>`;
        }
        html += handles(list).map(s => `<circle data-handle="${s.id}" cx="${s.x}" cy="${s.y}" r="${(isNaN(s.id) && String(s.id).length === 1 ? 5.5 : 7.5) / k}" stroke-width="${2 / k}"/>`).join('');
      }
      if (marquee?.to) {
        const [x, y, w, h] = span([marquee.from, marquee.to]);
        html += `<rect class="ds-marquee" x="${x}" y="${y}" width="${w}" height="${h}" stroke-width="${1.5 / k}"/>`;
      }
      selectLayer.innerHTML = html;
    }
    // The thing under the finger: what the screen shows there, else whatever lies close enough to catch.
    function hit(e, p) {
      const reach = 16 / view.k;
      // How far the spot is from a thing's line, less half the line's own width.
      const away = o => {
        const line = o.type === 'shape' ? M.resample(M.trace(o), 6) : M.spline(o.points, 6);
        return line.reduce((m, q) => Math.min(m, M.dist(q, p)), Infinity) - (o.size || 0) / 2;
      };
      const near = o => away(o) < reach;
      // Thin lines drawn over paint are caught first, with room for a fingertip; of two close by, the nearer one.
      const open_ = objects.filter(o => !o.trace && !erased?.has(o.id));
      let thin = null, least = reach;
      for (const o of open_) {
        if (!(o.type === 'pen' || o.type === 'arrow' || o.type === 'shape' || o.type === 'flow') || M.rubbed(o, p)) continue;
        const d = Math.max(0, away(o));
        if (d < reach && d <= least) { thin = o; least = d; }
      }
      if (thin) return thin;
      const id = document.elementFromPoint(e.clientX, e.clientY)?.closest?.('[data-id]')?.dataset.id;
      const shown = id && open_.find(o => o.id === id);
      if (shown && !M.rubbed(shown, p)) return shown;
      return [...open_].reverse().find(o => {
        if (M.rubbed(o, p)) return false;
        if (['image', 'label', 'map', 'symbol', 'key', 'climate', 'pyramid'].includes(o.type)) {
          const [x, y, w, h] = bounds(o);
          return p[0] >= x && p[0] <= x + w && p[1] >= y && p[1] <= y + h;
        }
        return near(o);
      });
    }
    const moved = (o, dx, dy) => ({ ...o, stamp: 0, points: o.points.map(p => [p[0] + dx, p[1] + dy, ...p.slice(2)]),
      ...(o.cuts && { cuts: o.cuts.map(c => ({ r: c.r, points: c.points.map(p => [p[0] + dx, p[1] + dy]) })) }) });
    // ------------------------------------------------------------ rubbing out
    // One sweep takes everything it passes over. Maps are the exception: a sweep takes one only if it started on bare
    // map. Anything being traced is locked.
    function rubbedOut(list, trail, r, target) {
      const path = (trail.length > 1 ? M.resample(trail, 4) : trail).map(p => [Math.round(p[0] * 10) / 10, Math.round(p[1] * 10) / 10]);
      const cut = { r, points: path };
      return list.flatMap(o => {
        if (o.trace || o.type === 'map' && o.id !== target) return [o];
        const [x, y, w, h] = bounds(o);
        const near = path.filter(p => p[0] >= x - r && p[0] <= x + w + r && p[1] >= y - r && p[1] <= y + h + r);
        if (!near.length) return [o];
        // A pen line is simply cut into the pieces that are left.
        if (o.type === 'pen' && !o.cuts) {
          const line = o.points.length > 1 ? M.resample(o.points, 1.5) : o.points;
          const pieces = [[]];
          for (const q of line) {
            if (near.some(p => M.dist(p, q) <= r)) { if (pieces.at(-1).length) pieces.push([]); } else pieces.at(-1).push(q);
          }
          const left = pieces.filter(piece => piece.length > 1);
          if (left.length === 1 && left[0].length === line.length) return [o];
          return left.map((points, i) => ({ ...o, id: i ? newId() : o.id, stamp: 0, points }));
        }
        const next = { ...o, stamp: 0, cuts: [...(o.cuts || []), cut] };
        const stroke = o.type === 'pen' || o.type === 'paint' || (o.type === 'shape' && !o.fill);
        if (stroke) {
          const line = o.type === 'shape' ? M.resample(M.trace(o), 4) : M.spline(o.points, 4);
          const spare = o.type === 'paint' ? Math.min(r - 2, o.size / 2) : 0;
          if (line.every(q => M.rubbed(next, q, spare))) return [];
        }
        return [next];
      });
    }
    // While the eraser is down, its path is simply cut out of the page as seen, which keeps up however full it is.
    const wipeId = 'ds-wipe-' + newId();
    let wipe = null;
    function wiping(points, r, target) {
      if (!wipe) {
        const size = M.pageSize({ ...doc, objects });
        wipe = document.createElementNS(NS, 'mask');
        wipe.id = wipeId;
        wipe.setAttribute('maskUnits', 'userSpaceOnUse');
        for (const [k, v] of [['x', 0], ['y', 0], ['width', size.width], ['height', size.height]]) wipe.setAttribute(k, v);
        wipe.innerHTML = `<rect width="${size.width}" height="${size.height}" fill="#fff"/><path fill="none" stroke="#000" stroke-width="${2 * r}" stroke-linecap="round" stroke-linejoin="round"/>`;
        svg.append(wipe);
        for (const layer of [paintLayer, liveLayer, writingLayer, ...(target ? [mapLayer] : [])]) layer.setAttribute('mask', `url(#${wipeId})`);
      }
      const line = points.length > 1 ? points : [points[0], points[0]];
      wipe.lastChild.setAttribute('d', M.path(line));
    }
    function wiped() {
      wipe?.remove();
      wipe = null;
      for (const layer of [mapLayer, paintLayer, liveLayer, writingLayer]) layer.removeAttribute('mask');
    }
    function clearAll() {
      const left = objects.filter(o => o.trace);
      if (left.length === objects.length) return;
      picked = [];
      commit(left);
      named('Cleared. Undo brings it back.');
    }

    // The map a rub starting here works on: only where nothing drawn is under any part of the eraser, so starting a
    // little beside a line still rubs the line and leaves the map.
    function eraseTarget(p, r) {
      const within = (o, [x, y, w, h]) => p[0] >= x - r && p[0] <= x + w + r && p[1] >= y - r && p[1] <= y + h + r;
      const drawn = objects.some(o => {
        if (o.type === 'map' || o.trace || M.rubbed(o, p)) return false;
        if (['pen', 'paint', 'arrow', 'flow'].includes(o.type) || o.type === 'shape' && !o.fill) {
          if (!within(o, bounds(o))) return false;
          const line = o.type === 'shape' ? M.resample(M.trace(o), 4) : M.spline(o.points, 4);
          return line.some(q => M.dist(q, p) < r + (o.size || 0) / 2 && !M.rubbed(o, q));
        }
        return within(o, bounds(o));
      });
      if (drawn) return null;
      return mapsHere().filter(o => !o.trace).reverse().find(o => {
        const box = M.mapFrame(o);
        return p[0] >= box.x && p[0] <= box.x + box.w && p[1] >= box.y && p[1] <= box.y + box.h && !M.rubbed(o, p);
      })?.id || null;
    }
    // A country rubbed out altogether leaves the legend too.
    function dropGone(list, id) {
      const map = list.find(o => o.id === id), fills = { ...map.fills };
      for (const name of Object.keys(fills)) {
        const node = svg.querySelector(`[data-id="${id}"] [data-area="${CSS.escape(name)}"]`);
        if (!node) continue;
        const box = node.getBBox();
        let inside = 0, left = 0;
        for (let i = 0; i <= 24 && !left; i++) for (let j = 0; j <= 24 && !left; j++) {
          const at = new DOMPoint(box.x + box.width * i / 24, box.y + box.height * j / 24);
          if (!node.isPointInFill(at)) continue;
          inside++;
          if (!M.rubbed(map, [at.x, at.y])) left++;
        }
        if (inside && !left) delete fills[name];
      }
      return list.map(o => o === map ? { ...o, fills } : o);
    }

    // ------------------------------------------------------------ fill
    // The area round the tapped point, up to whatever lines and colours bound it, as the page shows it.
    let filling = false;
    // Under the lines, over whatever is already coloured, so an outline stays crisp on top of its fill.
    function underLines(made) {
      const solid = o => o.type === 'image' && !o.trace || o.type === 'climate' || o.type === 'pyramid' || o.type === 'key' || (o.type === 'shape' && o.fill);
      const line = o => ['pen', 'arrow', 'shape', 'flow', 'label', 'symbol'].includes(o.type) && !solid(o);
      let last = -1;
      objects.forEach((o, i) => { if (solid(o)) last = i; });
      const at = objects.findIndex((o, i) => i > last && line(o));
      return at < 0 ? [...objects, made] : [...objects.slice(0, at), made, ...objects.slice(at)];
    }
    // ---- countries: colouring one is a property of the map, so it stays sharp and follows every change of the map.
    const hex = colour => (M.mapColours[colour] || colour || '').toLowerCase();
    function countryAt(p) {
      const r = stage.getBoundingClientRect();
      for (const node of document.elementsFromPoint(p[0] * view.k + view.x + r.left, p[1] * view.k + view.y + r.top)) {
        if (!node.dataset.area || !svg.contains(node)) continue;
        const map = objects.find(o => o.id === node.closest('[data-id]')?.dataset.id);
        if (map && !map.trace && !M.rubbed(map, p)) return { map, node, name: node.dataset.area };
      }
      return null;
    }
    function fillCountry({ map, name }, colour) {
      const now = objects.find(o => o.id === map.id), fills = { ...now.fills };
      // The same colour again, or no fill, clears it.
      if (!colour || hex(fills[name]) === colour.toLowerCase()) delete fills[name];
      else fills[name] = colour;
      named(name);
      if (fills[name] === now.fills[name]) return;
      // An older map's legend stays as it was: colours poured in from now on are not added to it.
      changeMap(now, { fills, ...(!now.plain && !now.keyed && { keyed: M.mapLegend(now) }) });
    }
    async function rendered(markup, x, y, W, H, k) {
      const img = new Image();
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(
        `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${x} ${y} ${W / k} ${H / k}" width="${W}" height="${H}">${markup}</svg>`);
      await img.decode();
      const ctx = el('canvas', { width: W, height: H }).getContext('2d', { willReadFrequently: true });
      ctx.drawImage(img, 0, 0, W, H);
      return ctx;
    }
    // A drawn area's colour, as a picture: `mask` marks its pixels in a W by H raster at k pixels to a unit.
    function poured(found, W, H, k, x, y, colour) {
      const { mask } = found;
      // One pixel wider all round, so no pale seam is left against a line.
      const x0 = Math.max(0, found.x0 - 1), y0 = Math.max(0, found.y0 - 1), x1 = Math.min(W - 1, found.x1 + 1), y1 = Math.min(H - 1, found.y1 + 1);
      const w = x1 - x0 + 1, h = y1 - y0 + 1;
      const out = el('canvas', { width: w, height: h }), pen = out.getContext('2d');
      pen.fillStyle = colour;
      for (let j = y0; j <= y1; j++) for (let i = x0; i <= x1; i++) {
        const n = j * W + i;
        if (mask[n] || (i > 0 && mask[n - 1]) || (i < W - 1 && mask[n + 1]) || mask[n - W] || mask[n + W]) pen.fillRect(i - x0, j - y0, 1, 1);
      }
      return { id: newId(), type: 'image', fill: true, colour, src: out.toDataURL('image/png'), w: w / k, h: h / k, points: [[x + x0 / k, y + y0 / k]] };
    }
    // What was drawn over a country counts: closed lines that mark off clearly less than the country give the area to
    // colour. Gives that area, or null when the country itself is meant.
    async function drawnArea(country, p, colour) {
      const marks = objects.filter(o => o.type !== 'map' && !o.trace && !(o.type === 'image' && o.fill));
      if (!marks.length) return null;
      const box = country.node.getBBox(), k = 2, pad = 12;
      const x = box.x - pad, y = box.y - pad, W = Math.ceil((box.width + 2 * pad) * k), H = Math.ceil((box.height + 2 * pad) * k);
      const ink = (await rendered(M.render(marks, true), x, y, W, H, k)).getImageData(0, 0, W, H).data;
      const land = el('canvas', { width: W, height: H }).getContext('2d', { willReadFrequently: true });
      land.setTransform(k, 0, 0, k, -x * k, -y * k);
      land.fill(new Path2D(country.node.getAttribute('d')), 'evenodd');
      const inside = land.getImageData(0, 0, W, H).data;
      const sx = Math.floor((p[0] - x) * k), sy = Math.floor((p[1] - y) * k), seed = sy * W + sx;
      if (!(sx >= 0 && sy >= 0 && sx < W && sy < H) || inside[seed * 4 + 3] < 128 || ink[seed * 4 + 3] >= 64) return null;
      const bare = new Uint8ClampedArray(W * H * 4), lined = new Uint8ClampedArray(W * H * 4);
      for (let i = 0; i < W * H; i++) {
        const on = inside[i * 4 + 3] >= 128 ? 255 : 0;
        bare.fill(on, i * 4, i * 4 + 3);
        lined.fill(ink[i * 4 + 3] < 64 ? on : 0, i * 4, i * 4 + 3);
        bare[i * 4 + 3] = lined[i * 4 + 3] = 255;
      }
      const found = M.region(lined, W, H, sx, sy);
      // Measured against the same spot with nothing drawn, so one island of many is still the whole of it.
      return found.area < M.region(bare, W, H, sx, sy).area * .75 ? poured(found, W, H, k, x, y, colour || '#f1ead6') : null;
    }
    // The colour of a drawn area that is under the finger.
    async function pourAt(p) {
      for (const o of [...objects].reverse()) {
        if (o.type !== 'image' || !o.fill || M.rubbed(o, p)) continue;
        const i = p[0] - o.points[0][0], j = p[1] - o.points[0][1];
        if (i < 0 || j < 0 || i >= o.w || j >= o.h) continue;
        const img = new Image();
        img.src = o.src;
        await img.decode();
        const ctx = el('canvas', { width: img.width, height: img.height }).getContext('2d', { willReadFrequently: true });
        ctx.drawImage(img, 0, 0);
        if (ctx.getImageData(Math.floor(i / o.w * img.width), Math.floor(j / o.h * img.height), 1, 1).data[3] > 127) return o;
      }
      return null;
    }
    async function flood(p, colour) {
      if (filling) return;
      filling = true;
      const page = doc, before = objects;
      // The page may change while an area is being found.
      const stale = () => doc !== page || objects !== before;
      try {
        const old = await pourAt(p);
        if (stale()) return;
        // Its own colour again, or no fill, clears a drawn area.
        if (old && (!colour || old.colour === colour)) return commit(objects.filter(o => o !== old));
        const country = countryAt(p);
        // Paint, pictures and filled shapes are coloured as what they are, not as the land beneath them.
        const solid = country && objects.some(o => {
          if (o.type === 'map' || o.trace || M.rubbed(o, p)) return false;
          if (o.type === 'paint') return M.spline(o.points, 4).some(q => M.dist(q, p) < o.size / 2);
          if (!(o.type === 'image' && !o.fill || o.type === 'shape' && o.fill || ['climate', 'pyramid', 'key'].includes(o.type))) return false;
          return within(bounds(o), p);
        });
        if (country && !solid) {
          const area = await drawnArea(country, p, colour);
          if (stale()) return;
          if (!area) return fillCountry(country, colour);
          if (colour) return commit(underLines(area).filter(o => o !== old));
          return;
        }
        if (!colour) return;
        const size = M.pageSize({ ...page, objects: before });
        const k = 2, W = size.width * k, H = size.height * k;
        const data = (await rendered(M.toSVG({ ...page, objects: before }).replace(/^<svg[^>]*>|<\/svg>$/g, ''), 0, 0, W, H, k)).getImageData(0, 0, W, H).data;
        const sx = Math.floor(p[0] * k), sy = Math.floor(p[1] * k);
        if (sx < 0 || sy < 0 || sx >= W || sy >= H) return;
        const found = M.region(data, W, H, sx, sy);
        if (stale()) return;
        commit(underLines(poured(found, W, H, k, 0, 0, colour)).filter(o => o !== old));
        if (found.edge) say('This space is open to the rest of the page. To fill just a shape, undo and close its outline.');
      } catch (error) { console.warn(error); say('That area could not be filled.'); } finally { filling = false; }
    }
    // Dragging a handle, moving what is selected, or pushing a line into a new shape (the points near the finger follow
    // it most). Gives the things in grab.objects as they would be with the finger at p.
    function changed(grab, p) {
      const [o] = grab.objects, one = grab.objects.length === 1, dx = p[0] - grab.from[0], dy = p[1] - grab.from[1];
      if (typeof grab.handle === 'string') return resized(grab.objects, grab.handle, dx, dy);
      if (grab.handle !== null) {
        if (o.type === 'flow') return [{ ...o, stamp: 0, points: o.points.map((q, i) => {
          const t = i / (o.points.length - 1 || 1), k = grab.handle ? t : 1 - t;
          return [q[0] + dx * k, q[1] + dy * k];
        }) }];
        if (o.type === 'shape') {
          const other = o.points[1 - grab.handle];
          return [{ ...o, stamp: 0, points: o.points.map((q, j) => j === grab.handle ? straighten(other, snap(p)) : q) }];
        }
        const i = o.type === 'label' ? 1 : grab.handle;
        return [{ ...o, stamp: 0, points: o.points.map((q, j) => j === i ? [q[0] + dx, q[1] + dy] : q) }];
      }
      if (one && state.reshape && o.points.length > 2) {
        const line = M.resample(o.points, 10);
        let along = 0, at = 0, best = Infinity;
        const lengths = line.map((q, i) => along += i ? M.dist(line[i - 1], q) : 0);
        line.forEach((q, i) => { const d = M.dist(q, grab.from); if (d < best) { best = d; at = lengths[i]; } });
        const reach = Math.max(50, o.size * 1.6);
        return [{ ...o, stamp: 0, points: line.map((q, i) => {
          const pull = Math.exp(-(((lengths[i] - at) / reach) ** 2));
          return [q[0] + dx * pull, q[1] + dy * pull, q[2] ?? .5];
        }).filter((_, i) => i % 2 === 0 || i === line.length - 1) }];
      }
      if (one && o.type === 'label' && o.points[1]) return [{ ...o, stamp: 0, points: [[o.points[0][0] + dx, o.points[0][1] + dy], o.points[1]] }];
      return grab.objects.map(q => moved(q, dx, dy));
    }
    // The page as it looks with the drag so far.
    const dragged = grab => objects.map(o => { const i = grab.objects.indexOf(o); return i < 0 ? o : grab.next[i]; });
    // Things that are only a line on the page: touched where the line runs, not anywhere in their box.
    const isLine = o => ['pen', 'paint', 'arrow', 'flow'].includes(o.type) || o.type === 'shape' && !o.fill;
    const courses = new WeakMap();
    function course(o) {
      let got = courses.get(o);
      if (!got) courses.set(o, got = (o.type === 'shape' ? M.resample(M.trace(o), 4) : M.spline(o.points, 4)).filter(q => !M.rubbed(o, q)));
      return got;
    }
    // Everything unlocked that a dragged rectangle touches. A map is the background: it is taken only if the rectangle
    // goes right round it.
    function caught([x, y, w, h]) {
      return objects.filter(o => {
        if (o.trace) return false;
        const [x2, y2, w2, h2] = boxOf(o);
        if (o.type === 'map') return x2 >= x && y2 >= y && x2 + w2 <= x + w && y2 + h2 <= y + h;
        if (!(x2 <= x + w && x2 + w2 >= x && y2 <= y + h && y2 + h2 >= y)) return false;
        const pad = (o.size || 0) / 2;
        return isLine(o) ? course(o).some(q => within([x - pad, y - pad, w + 2 * pad, h + 2 * pad], q)) : !M.rubbed(o, [x2 + w2 / 2, y2 + h2 / 2]);
      }).map(o => o.id);
    }
    // What a tap means when it is not right on something: the nearest thing within a finger's reach on the screen, or
    // else the smallest one whose box holds the spot.
    function nearest(p, reach) {
      let best = null, least = reach / view.k, holder = null, smallest = Infinity;
      for (const o of objects) {
        if (o.trace || o.type === 'map') continue;
        const [x, y, w, h] = boxOf(o);
        if (within([x, y, w, h], p) && w * h <= smallest && !M.rubbed(o, p)) { holder = o; smallest = w * h; }
        const away = Math.hypot(Math.max(x - p[0], 0, p[0] - x - w), Math.max(y - p[1], 0, p[1] - y - h));
        if (away > least + (o.size || 0) || o.type === 'image' && o.fill) continue;
        const d = isLine(o) ? course(o).reduce((m, q) => Math.min(m, M.dist(q, p)), Infinity) - (o.size || 0) / 2 : away;
        if (d <= least) { best = o; least = Math.max(0, d); }
      }
      return best || holder;
    }

    // ------------------------------------------------------------ brushes
    function takeBrush({ material, colour, size }) {
      state.material = material;
      state.paintColour = colour || (material === 'colour' ? state.plainColour : M.PAINT[material].body);
      if (material === 'colour') state.plainColour = state.paintColour;
      if (size) state.paintSize = size;
      brushMenu.hidden = true;
      controls();
    }
    const swatch = (material, colour) => `<i class="ds-swatch" style="background:${colour};border-color:${material === 'colour' ? '#0002' : M.PAINT[material].rim}"></i>`;
    function keepBrushes(list) {
      try { localStorage.setItem(BRUSHES, JSON.stringify(list)); } catch { say('This browser would not keep the brush.'); }
    }
    function brushes() {
      brushMenu.replaceChildren();
      const row = (brush, name, on, remove) => {
        const line_ = el('div', { class: 'ds-row' });
        const b = el('button', { type: 'button', 'aria-pressed': on });
        b.innerHTML = swatch(brush.material, brush.colour || (brush.material === 'colour' ? state.plainColour : M.PAINT[brush.material].body));
        b.append(name);
        b.onclick = () => takeBrush(brush);
        line_.append(b);
        if (remove) {
          const x = el('button', { type: 'button', class: 'ds-drop', 'aria-label': 'Remove ' + name, title: 'Remove ' + name }, '×');
          x.onclick = remove;
          line_.append(x);
        }
        brushMenu.append(line_);
      };
      for (const [material, name] of Object.entries(TEXTURES)) row({ material }, name, state.material === material);
      const mine = ownBrushes();
      mine.forEach((brush, i) => row(brush, brush.name, false, () => { keepBrushes(mine.filter((_, j) => j !== i)); brushes(); }));
      const size = el('input', { type: 'range', min: '4', max: '160', value: state.paintSize, 'aria-label': 'Brush size' });
      const wide = el('label');
      wide.append('Size', size);
      size.oninput = () => { state.paintSize = Number(size.value); };
      size.onchange = () => controls();
      const save_ = el('button', { type: 'button' }, 'Save this brush');
      save_.onclick = () => {
        const used = mine.map(b => Number(/\d+$/.exec(b.name)?.[0]) || 0);
        keepBrushes([...mine, { name: 'My brush ' + (Math.max(0, ...used) + 1), material: state.material, colour: state.paintColour, size: state.paintSize }]);
        brushes();
      };
      brushMenu.append(wide, save_);
    }

    // ------------------------------------------------------------ tracing and picking
    const TRACE = 'Trace over it: faint, locked underneath, and left out of the export';
    // Locked underneath, and the pen in hand.
    function trace_(o) {
      picked = [];
      state.tool = 'pen';
      commit(objects.map(q => q.id === o.id ? { ...q, trace: true, stamp: 0 } : q));
      controls();
    }
    unlockButton.onclick = () => {
      finishLabel();
      const locked = objects.filter(o => o.trace);
      commit(objects.map(o => o.trace ? { ...o, trace: false, stamp: 0 } : o));
      if (locked.length) pick(locked.at(-1).id);
    };
    function pick(id) {
      state.tool = 'select';
      state.adding = false;
      state.reshape = false;
      picked = [id];
      controls();
      draw();
    }
    // Whether anything in the same layer lies over it, so that bringing it forward would show.
    function covered(o) {
      if (o.type === 'map') return false;
      const [x, y, w, h] = bounds(o);
      return objects.slice(objects.indexOf(o) + 1).some(q => {
        if (q.trace || q.type === 'map' || M.rank(q) !== M.rank(o)) return false;
        const [x2, y2, w2, h2] = bounds(q);
        return x2 < x + w && x2 + w2 > x && y2 < y + h && y2 + h2 > y;
      });
    }

    function controls() {
      for (const b of dock.children) b.setAttribute('aria-pressed', b.dataset.tool === state.tool);
      root.dataset.tool = state.tool;
      optionsBar.replaceChildren();
      const chip = (label, on, html, act) => {
        const b = el('button', { type: 'button', 'aria-label': label, title: label, 'aria-pressed': on }, html);
        b.onclick = () => { act(); controls(); };
        optionsBar.append(b);
        return b;
      };
      // Any colour at all, through the device's own picker.
      const any = (now, set) => {
        const holder = el('label', { class: 'ds-any', title: 'Any colour' }, '<i></i>');
        const input = el('input', { type: 'color', 'aria-label': 'Any colour', value: /^#[0-9a-f]{6}$/i.test(now) ? now : '#e07a5f' });
        input.onchange = () => { set(input.value); controls(); };
        holder.append(input);
        optionsBar.append(holder);
      };
      const tints = (now, set) => {
        for (const [name, colour] of [['', 'transparent'], ...Object.entries(M.TINTS)])
          chip(name ? name + ' fill' : 'No fill', (now || '') === name, `<i class="ds-swatch ds-tint${name ? '' : ' ds-none'}" style="background:${colour}"></i>`, () => set(name));
      };
      if (state.tool === 'paint') {
        const use = colour => { state.paintColour = colour; if (state.material === 'colour') state.plainColour = colour; };
        for (const colour of [PENS.Ink, '#e07a5f', '#f2cc8f'])
          chip('Paint ' + colour, state.paintColour === colour, `<i class="ds-swatch" style="background:${colour}"></i>`, () => use(colour));
        any(state.paintColour, use);
        optionsBar.append(el('b', { class: 'ds-rule' }));
        const button = el('button', { type: 'button', class: 'ds-brush', 'aria-label': 'Brushes', 'aria-expanded': !brushMenu.hidden },
          `<span class="ds-name">${TEXTURES[state.material]} brush</span>`);
        button.onclick = () => { brushMenu.hidden = !brushMenu.hidden; controls(); };
        optionsBar.append(button);
      } else brushMenu.hidden = true;
      if (!brushMenu.hidden) brushes();
      if (state.tool === 'fill') {
        for (const [name, colour] of Object.entries(M.TINTS))
          chip(name + ' fill', state.fillColour === colour, `<i class="ds-swatch" style="background:${colour}"></i>`, () => { state.fillColour = colour; });
        any(state.fillColour, colour => { state.fillColour = colour; });
        chip('No fill', !state.fillColour, '<i class="ds-swatch ds-tint ds-none"></i>', () => { state.fillColour = ''; });
      }
      if (state.tool === 'erase') {
        chip('Rub out part', state.rub, '<span>Rub out</span>', () => { state.rub = true; });
        chip('Remove whole things', !state.rub, '<span>Whole object</span>', () => { state.rub = false; });
      }
      const many = state.tool === 'select' ? selection() : [];
      const copy = () => {
        const made = many.map(o => ({ ...moved(o, 24, 24), id: newId() }));
        commit([...objects, ...made]);
        select(made.map(o => o.id));
      };
      const remove = () => { picked = []; commit(objects.filter(o => !many.includes(o))); };
      const chosen = many.length === 1 && many[0];
      if (many.length > 1) {
        const lead = el('span', { class: 'ds-lead' });
        lead.textContent = many.length + ' selected';
        optionsBar.append(lead);
        chip('Duplicate', false, '<span>Copy</span>', copy);
        chip('Delete', false, '<span>Delete</span>', remove);
      }
      if (chosen) {
        const update = next => commit(objects.map(o => o.id === chosen.id ? { ...next, stamp: 0 } : o));
        if (chosen.type === 'paint') {
          chip('Move it', !state.reshape, '<span>Move</span>', () => { state.reshape = false; });
          chip('Reshape it by dragging the line', state.reshape, '<span>Reshape</span>', () => { state.reshape = true; });
        }
        if (chosen.type === 'label') chip('Edit the words', false, '<span>Edit</span>', () => writeLabel(chosen));
        if (chosen.type === 'image' && !chosen.fill || chosen.type === 'map') chip('Trace', false, '<span>Trace</span>', () => trace_(chosen)).title = TRACE;
        if (chosen.type === 'flow') for (const [name, by] of [['Narrower', .75], ['Wider', 4 / 3]])
          chip(name, false, `<span>${name}</span>`, () => update({ ...chosen, size: Math.max(3, Math.min(60, chosen.size * by)) }));
        if (chosen.type === 'shape') {
          chip('Dashed', chosen.dash, '<span>Dashed</span>', () => update({ ...chosen, dash: !chosen.dash }));
          if (chosen.kind === 'rect' || chosen.kind === 'ellipse' || chosen.closed)
            {
            tints(chosen.fill, fill => update({ ...chosen, fill }));
            any(chosen.fill, fill => update({ ...chosen, fill }));
          }
        }
        chip('Duplicate', false, '<span>Copy</span>', copy);
        if (covered(chosen)) chip('Bring to front', false, '<span>To front</span>', () => commit([...objects.filter(o => o !== chosen), { ...chosen, stamp: 0 }]));
        chip('Delete', false, '<span>Delete</span>', remove);
      }
      if (state.tool === 'map') {
        const map = activeMap(), rule = () => optionsBar.append(el('b', { class: 'ds-rule' }));
        if (!map || state.adding) {
          for (const [key, t] of Object.entries(M.mapTemplates)) chip('Map of ' + t.name, false, `<span>${t.name}</span>`, () => addMap(key));
        } else {
          for (const [key, p] of Object.entries(M.mapProjections))
            chip(p.name + ' projection', map.projection === key, `<span>${p.name}</span>`, () => { if (map.projection !== key) changeMap(map, { projection: key, ...(map.cuts && { cuts: M.mapReproject(map, key) }) }); });
          rule();
          chip('Move', false, '<span>Move</span>', () => pick(map.id)).title = 'Move or resize this map';
          chip('Trace', false, '<span>Trace</span>', () => trace_(map)).title = TRACE;
          if (M.mapTemplates[map.template].scale) chip('Scale bar', !!map.scale, '<span>Scale bar</span>', () => changeMap(map, { scale: !map.scale }));
          chip('Add another map', false, '<span>Add map</span>', () => { state.adding = true; });
        }
      }
      if (state.tool === 'line') {
        for (const [key, name] of Object.entries(SHAPES)) chip(name, state.shape === key, icon(key), () => { state.shape = key; });
        optionsBar.append(el('b', { class: 'ds-rule' }));
        chip('Dashed', state.dash, '<span>Dashed</span>', () => { state.dash = !state.dash; });
        if (state.shape === 'rect' || state.shape === 'ellipse') {
          tints(state.fill, fill => { state.fill = fill; });
          any(state.fill, fill => { state.fill = fill; });
        }
        optionsBar.append(el('b', { class: 'ds-rule' }));
      }
      if (state.tool === 'pen' || state.tool === 'line' || state.tool === 'label') for (const [name, colour] of Object.entries(PENS))
        chip(name + ' ink', state.colour === colour, `<i class="ds-swatch" style="background:${colour}"></i>`, () => { state.colour = colour; });
      if (state.tool === 'pen' || state.tool === 'line' || state.tool === 'label') any(state.colour, colour => { state.colour = colour; });
      const sizes = state.tool === 'erase' && !state.rub ? null : SIZES[state.tool];
      if (sizes) {
        if (optionsBar.children.length) optionsBar.append(el('b', { class: 'ds-rule' }));
        const brush = state.tool === 'paint';
        ['Thin', 'Medium', 'Wide'].forEach((name, i) => chip(name, brush ? state.paintSize === sizes[i] : state.size[state.tool] === i,
          `<i class="ds-dot" style="--d:${7 + i * 6}px"></i>`, () => { if (brush) state.paintSize = sizes[i]; else state.size[state.tool] = i; }));
      }
      // An action, not a way of erasing: it sits apart at the far end.
      if (state.tool === 'erase') {
        const b = chip('Clear the whole drawing', false, '<span>Clear all</span>', clearAll);
        b.classList.add('ds-clear');
        b.removeAttribute('aria-pressed');
      }
      optionsBar.hidden = !optionsBar.children.length;
      // The brush list sits on top of the options, however many rows they take.
      if (!brushMenu.hidden) brushMenu.style.bottom = root.clientHeight - optionsBar.offsetTop + 8 + 'px';
      hint.textContent = {
        map: 'Choose a map. To colour a country, tap it with Fill.',
        select: 'Tap something, or drag round several. Then drag to move, or pull a handle to resize.',
        line: 'Drag to draw a clean line, arrow, pair of axes, box or circle. Tap something to adjust it.',
        label: 'Tap to write. Drag from a feature to where the words should sit to add a pointer line.',
        fill: 'Tap a country or inside an outline to fill it. The same colour again clears it.',
        paint: 'Paint with your finger or Pencil.',
        pen: 'Draw freely. Hold still at the end of a stroke to turn it into a clean line, shape or curve.',
        erase: 'Drag to rub out, or remove whole things.',
      }[state.tool];
    }

    // ------------------------------------------------------------ view
    function place() { svg.style.transform = `translate(${view.x}px,${view.y}px) scale(${view.k})`; }
    let fitted = true;
    function fit() {
      fitted = true;
      const w = stage.clientWidth, h = stage.clientHeight;
      const top = 64, bottom = 150;
      const page = M.pageSize({ ...doc, objects });
      view.k = Math.min((w - 20) / page.width, (h - top - bottom) / page.height);
      view.x = (w - page.width * view.k) / 2;
      view.y = top + (h - top - bottom - page.height * view.k) / 2;
      place();
      outline(selection());
    }
    function zoom(factor, cx, cy) {
      const k = Math.max(.25, Math.min(6, view.k * factor));
      view.x = cx - (cx - view.x) * k / view.k;
      view.y = cy - (cy - view.y) * k / view.k;
      view.k = k;
      fitted = false;
      place();
      follow();
      outline(dragging());
    }
    fitButton.onclick = fit;
    new ResizeObserver(() => { if (fitted) fit(); }).observe(stage);

    // ------------------------------------------------------------ pointers
    // One finger or the Pencil draws; two fingers move and zoom. Once a Pencil has been used, a single finger only
    // moves the page, so a resting palm leaves no marks.
    const pointers = new Map(); // id -> { at, type }
    let stroke = null, grab = null, pinch = null, panning = null, marquee = null, pencilSeen = false, erased = null, tap = null;
    const local = e => { const r = stage.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    const fromScreen = (x, y) => { const r = stage.getBoundingClientRect(); return [(x - r.left - view.x) / view.k, (y - r.top - view.y) / view.k]; };
    const onPage = e => {
      const [x, y] = local(e);
      return [(x - view.x) / view.k, (y - view.y) / view.k, e.pointerType === 'pen' ? e.pressure || .5 : .5];
    };
    // Everything between the last place and this one, so a quick sweep misses nothing.
    function eraseAt(e) {
      const here = local(e), r = stage.getBoundingClientRect(), from = stroke.last;
      const steps = Math.max(1, Math.ceil(M.dist(from, here) / 5));
      for (let i = 1; i <= steps; i++) {
        const x = from[0] + (here[0] - from[0]) * i / steps, y = from[1] + (here[1] - from[1]) * i / steps;
        const found = hit({ clientX: x + r.left, clientY: y + r.top }, [(x - view.x) / view.k, (y - view.y) / view.k]);
        if (!found || found.type === 'map' || erased.has(found.id)) continue;
        erased.add(found.id);
        svg.querySelectorAll(`[data-id="${found.id}"]`).forEach(n => n.remove());
      }
      stroke.last = here;
      // A map goes with a sweep that started on it, never with a click.
      if (stroke.target && !stroke.swept && M.dist(stroke.from, here) > 12) {
        stroke.swept = true;
        erased.add(stroke.target);
        svg.querySelectorAll(`[data-id="${stroke.target}"]`).forEach(n => n.remove());
      }
    }
    function cancelStroke() {
      clearTimeout(holdTimer);
      stroke = null;
      preview = null;
      draft = null;
      erased = null;
      aimed = null;
      wiped();
      for (const layer of [tracedLayer, mapLayer, paintLayer, liveLayer, writingLayer]) layer.key = null;
      draw();
    }
    // Lines within a few degrees of level, upright or 45° are made exactly so.
    function straighten(a, b) {
      const angle = Math.atan2(b[1] - a[1], b[0] - a[0]), step = Math.PI / 4, near = Math.round(angle / step) * step;
      if (Math.abs(angle - near) > .07) return b;
      const d = (b[0] - a[0]) * Math.cos(near) + (b[1] - a[1]) * Math.sin(near);
      return [a[0] + d * Math.cos(near), a[1] + d * Math.sin(near)];
    }
    // Ends, corners and centres of clean shapes catch a nearby point, so lines meet and rings share a centre.
    function snap(p) {
      let best = p, reach = 12 / view.k;
      for (const o of objects) {
        if (o.type !== 'shape') continue;
        const spots = o.kind === 'ellipse' ? [o.points[0]] : o.kind === 'axes' || o.kind === 'rect' ? M.trace(o) : [o.points[0], o.points.at(-1)];
        for (const q of spots) { const d = M.dist(p, q); if (d < reach) { reach = d; best = [q[0], q[1]]; } }
      }
      return best;
    }
    // A filled ring drawn round earlier shapes goes under them, so zones can be drawn in either order.
    function placed(made) {
      if (!made.fill) return [...objects, made];
      const [x, y, w, h] = bounds(made);
      const at = objects.findIndex(o => {
        if (o.trace || o.type === 'image' || o.type === 'paint') return false;
        const [x2, y2, w2, h2] = bounds(o);
        return x2 >= x && y2 >= y && x2 + w2 <= x + w && y2 + h2 <= y + h;
      });
      return at < 0 ? [...objects, made] : [...objects.slice(0, at), made, ...objects.slice(at)];
    }
    // Pressing and holding on something picks it up, whatever tool is in hand.
    let press = null;
    const letGo = () => { clearTimeout(press?.timer); press = null; };
    function watchPress(e) {
      letGo();
      // Not with the pen or the brush: a dot or a slow start beside earlier writing would be taken for picking it up.
      if (['select', 'erase', 'pen', 'paint'].includes(state.tool)) return;
      const p = onPage(e), object = hit(e, p);
      // A map is the background of a drawing, so only the Map tool picks it up this way.
      if (!object || object.type === 'map' && state.tool !== 'map') return;
      const pointer = e.pointerId, touch = e.pointerType === 'touch';
      press = { pointer, at: local(e), timer: setTimeout(() => {
        press = null;
        tap = null;
        cancelStroke();
        pick(object.id);
        grab = { pointer, touch, objects: selection(), was: [object.id], from: p, at: pointers.get(pointer).at, last: null, handle: null, next: null };
        navigator.vibrate?.(8);
      }, 600) };
    }
    // Holding still at the end of a pen stroke cleans it up.
    let holdTimer = 0, holdAt = null;
    function watchHold(p) {
      if (state.tool !== 'pen' || stroke.clean) return;
      if (holdAt && M.dist(p, holdAt) < 6 / view.k) return;
      holdAt = p;
      clearTimeout(holdTimer);
      holdTimer = setTimeout(() => {
        if (!stroke?.points || stroke.points.length < 3) return;
        stroke.clean = figure(stroke.points);
        if (!stroke.clean) return;
        draft = record(stroke.points);
        navigator.vibrate?.(8);
        draw();
      }, 700);
    }
    // Writing is smaller than a figure, and turns back on itself far more than a single curve does.
    function figure(points) {
      const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
      if (Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) * view.k < 90) return null;
      const found = M.recognise(points);
      if (found?.kind !== 'curve') return found;
      const pts = M.resample(points, 14);
      let turned = 0;
      for (let i = 2; i < pts.length; i++) {
        const a = Math.atan2(pts[i - 1][1] - pts[i - 2][1], pts[i - 1][0] - pts[i - 2][0]);
        const b = Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]);
        turned += Math.abs(Math.atan2(Math.sin(b - a), Math.cos(b - a)));
      }
      return turned < (found.closed ? 7.5 : 4.5) ? found : null;
    }

    const record = (points, done) => {
      const t = state.tool;
      const base = { id: stroke.id, seed: stroke.seed, size: t === 'paint' ? state.paintSize : SIZES[t]?.[state.size[t]] };
      if (t === 'line' && state.shape === 'flow')
        return { ...base, type: 'flow', colour: state.colour, size: FLOW[state.size.line], points: points.length > 1 ? M.controls(points, 24) : points };
      if (t === 'line') {
        const a = stroke.start, b = points.at(-1).slice(0, 2);
        const made = { ...base, type: 'shape', colour: state.colour, dash: state.dash, kind: state.shape === 'arrow' ? 'line' : state.shape };
        if (state.shape === 'arrow') made.arrow = true;
        if (made.kind === 'line') return { ...made, points: [a, straighten(a, snap(b))] };
        if (made.kind === 'axes') return { ...made, points: [[Math.min(a[0], b[0]), Math.min(a[1], b[1])], [Math.max(a[0], b[0]), Math.max(a[1], b[1])]] };
        made.fill = state.fill;
        if (made.kind === 'rect') return { ...made, points: [a, snap(b)] };
        const r = M.dist(a, b);
        return { ...made, points: [a, [a[0] + r, a[1] + r]] };
      }
      if (stroke.clean) {
        const made = { id: base.id, seed: base.seed, type: 'shape', colour: state.colour, size: SIZES.line[state.size.pen], ...stroke.clean };
        // Still held down: the end of a straight line follows the finger.
        if (made.kind === 'line') made.points = [made.points[0], straighten(made.points[0], points.at(-1).slice(0, 2))];
        return made;
      }
      if (t === 'label') {
        const a = points[0], b = points.at(-1), dragged = M.dist(a, b) > 24 / view.k;
        return { ...base, type: 'label', colour: state.colour, text: '', points: (dragged ? [b, a] : [a]).map(q => [q[0], q[1]]) };
      }
      const spacing = 12;
      // Smoothing suits paint; the pen keeps what was written.
      const pts = t === 'pen' ? M.gentle(points) : points.length > 1 ? M.controls(points, spacing) : points;
      if (t === 'paint') {
        const own = state.material === 'colour' || state.paintColour !== M.PAINT[state.material].body;
        return { ...base, type: 'paint', material: state.material, ...(own && { colour: state.paintColour }), open: true, points: pts };
      }
      return { ...base, type: 'pen', colour: state.colour, points: pts };
    };
    // The two fingers that zoom: where their middle is and how far apart they are.
    function spread() {
      const fingers = [...pointers].filter(([, q]) => q.type === 'touch').slice(0, 2);
      if (fingers.length < 2) return null;
      const [a, b] = fingers.map(([, q]) => q.at);
      return { ids: fingers.map(([id]) => id), d: M.dist(a, b), c: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] };
    }
    // What a finger had started is taken back: it turned out to be zooming, or a resting palm.
    function dropTouch() {
      tap = null;
      letGo();
      if (marquee?.touch) marquee = null;
      if (panning && pointers.get(panning.pointer)?.type === 'touch') panning = null;
      if (stroke?.touch) cancelStroke();
      if (grab?.touch) { const { was } = grab; grab = null; preview = null; select(was); }
      draw();
    }
    const dragging = () => selection(preview || objects);
    // What the rectangle has hold of so far shows while it is dragged.
    function sweepOutline() {
      const ids = new Set([...(marquee.add ? picked : []), ...caught(span([marquee.from, marquee.to]))]);
      outline(objects.filter(o => ids.has(o.id)));
    }
    // The page moved under a Pencil or mouse that is holding something: what is held stays under its tip, and a thing
    // not yet dragged stays where it is.
    function follow() {
      if (marquee?.last) { marquee.to = onPage(marquee.last); sweepOutline(); }
      if (!grab || grab.touch || !grab.last) return;
      if (!grab.next) { grab.from = onPage(grab.last); return; }
      grab.next = changed(grab, onPage(grab.last));
      preview = dragged(grab);
      soon();
    }
    const at = e => ({ clientX: e.clientX, clientY: e.clientY, pointerType: e.pointerType, pressure: e.pressure });
    stage.addEventListener('pointerdown', e => {
      if (e.button > 1) return;
      const finger = e.pointerType === 'touch', pencil = e.pointerType === 'pen';
      // There is one Pencil: if it touches down again, the last lift never arrived.
      if (pencil) for (const [id, q] of [...pointers]) if (q.type === 'pen') end({ type: 'pointerup', pointerId: id, ...q.last });
      // While the Pencil is drawing, a touch is a resting palm. So is a broad one just after it lifts.
      if (finger && (stroke && !stroke.touch || e.timeStamp - penLifted < 700 && Math.max(e.width, e.height) > 42)) return;
      closeMenu();
      if (!brushMenu.hidden) { brushMenu.hidden = true; controls(); }
      letGo();
      if (editing) { e.preventDefault(); finishLabel(); return; }
      if (document.activeElement === titleInput) titleInput.blur();
      if (pencil) { pencilSeen = true; dropTouch(); }
      try { stage.setPointerCapture(e.pointerId); } catch {}
      pointers.set(e.pointerId, { at: local(e), type: e.pointerType, last: at(e) });
      const others = [...pointers.values()];
      if (finger) {
        if (others.filter(q => q.type === 'touch').length >= 2) { dropTouch(); pinch = spread(); return; }
        // One finger beside a working Pencil does nothing until a second one joins it.
        if (others.some(q => q.type === 'pen')) return;
      }
      // A short tap on a map picks it even for a finger that otherwise only moves the page.
      tap = state.tool === 'map' && e.button === 0 && !spaceDown && !stroke && !grab ? { pointer: e.pointerId, at: local(e), x: e.clientX, y: e.clientY } : null;
      // Once a Pencil is in use, fingers only move the page.
      if (e.button === 1 || spaceDown || (finger && pencilSeen)) { panning = { pointer: e.pointerId, at: local(e) }; return; }
      if (stroke || erased || grab || marquee) return;
      // Drawing with the Pencil: fingers already down no longer move the page under the line.
      if (pencil && state.tool !== 'select') {
        pinch = null;
        for (const [id, q] of pointers) if (q.type === 'touch') pointers.delete(id);
      }
      if (state.tool === 'select') {
        const p = onPage(e), current = selection();
        const handle = handleAt(current, p, e.pointerType !== 'mouse');
        const under = handle !== null ? null : hit(e, p);
        const inside = current.length && within(outlineBox(current), p);
        if (e.shiftKey && under) { select(picked.includes(under.id) ? picked.filter(id => id !== under.id) : [...picked, under.id]); return; }
        const was = picked;
        const hold = list => {
          grab = { pointer: e.pointerId, touch: finger, objects: list, was, from: p, at: local(e), last: at(e), handle, next: null, under: under?.id };
        };
        // A handle, something already selected, or empty room inside the outline: the selection is held. A map under
        // several selected things is their background.
        if (handle !== null || under && picked.includes(under.id)
          || inside && (!under || under.type === 'map' && current.length > 1)) return hold(current);
        if (under && under.type !== 'map') { select(under.id); return hold(selection()); }
        // Empty paper or a map not yet selected: a drag goes round things, and a tap picks the map or lets go.
        marquee = { pointer: e.pointerId, touch: finger, from: p, to: null, at: local(e), last: null, under: under?.id, add: e.shiftKey };
        return;
      }
      if (state.tool === 'map') return watchPress(e);
      if (state.tool === 'erase' && !state.rub) {
        const p = onPage(e), target = eraseTarget(p, 6 / view.k);
        aimed = target;
        erased = new Set();
        stroke = { pointer: e.pointerId, touch: e.pointerType === 'touch', target, from: local(e), last: local(e), swept: false };
        eraseAt(e);
        return;
      }
      if (state.tool === 'erase') {
        const p = onPage(e), r = SIZES.erase[state.size.erase];
        stroke = { pointer: e.pointerId, touch: e.pointerType === 'touch', rub: r, points: [p], target: eraseTarget(p, r) };
        aimed = stroke.target;
        if (aimed) named('Rubbing out the map too');
        wiping(stroke.points, r, stroke.target);
        return;
      }
      stroke = { pointer: e.pointerId, touch: e.pointerType === 'touch', id: newId(),
        seed: crypto.getRandomValues(new Uint32Array(1))[0] % 1e6, points: [onPage(e)] };
      stroke.start = snap(stroke.points[0].slice(0, 2));
      holdAt = null;
      watchHold(stroke.points[0]);
      watchPress(e);
    });
    stage.addEventListener('pointermove', e => {
      if (!pointers.has(e.pointerId)) {
        if (state.tool === 'erase' && e.pointerType !== 'touch') {
          const id = eraseTarget(onPage(e), state.rub ? SIZES.erase[state.size.erase] : 6 / view.k);
          if (id !== aimed) { aimed = id; outline(selection()); }
        }
        if (e.pointerType === 'mouse') {
          const current = state.tool === 'select' ? selection() : [];
          const id = current.length ? handleAt(current, onPage(e), false) : null;
          stage.style.cursor = id === null ? '' : CURSORS[id] || 'move';
        }
        return;
      }
      const here = local(e), pointer = pointers.get(e.pointerId);
      pointer.at = here;
      pointer.last = at(e);
      // Lifted, though no lift was reported.
      if (e.pointerType === 'pen' && !e.buttons && !e.pressure) return end({ type: 'pointerup', pointerId: e.pointerId, ...pointer.last });
      if (press?.pointer === e.pointerId && M.dist(press.at, here) > 6) letGo();
      if (pointer.type === 'touch' && pinch) {
        if (!pinch.ids.includes(e.pointerId)) return;
        const now = spread();
        view.x += now.c[0] - pinch.c[0];
        view.y += now.c[1] - pinch.c[1];
        zoom(now.d / (pinch.d || now.d), now.c[0], now.c[1]);
        pinch = now;
        return;
      }
      if (panning?.pointer === e.pointerId) {
        view.x += here[0] - panning.at[0];
        view.y += here[1] - panning.at[1];
        panning.at = here;
        fitted = false;
        place();
        follow();
        return;
      }
      if (marquee?.pointer === e.pointerId) {
        if (!marquee.to && M.dist(marquee.at, here) < 6) return;
        marquee.to = onPage(e);
        marquee.last = at(e);
        sweepOutline();
        return;
      }
      if (grab?.pointer === e.pointerId) {
        grab.last = at(e);
        if (!grab.next && M.dist(grab.at, here) < 4) return;
        grab.next = changed(grab, onPage(e));
        preview = dragged(grab);
        soon();
        return;
      }
      if (stroke?.pointer !== e.pointerId) return;
      if (erased) { eraseAt(e); return; }
      for (const sample of e.getCoalescedEvents?.().length ? e.getCoalescedEvents() : [e]) {
        const p = onPage(sample);
        // Measured on the screen, so small writing is as fine zoomed in as out.
        if (M.dist(p, stroke.points.at(-1)) >= (state.tool === 'pen' ? .7 / view.k : 1.5)) stroke.points.push(p);
      }
      if (!stroke.rub) watchHold(onPage(e));
      // A finger that has stopped still counts where it is now.
      if (state.tool === 'line' && state.shape !== 'flow' || stroke.clean) stroke.points.push(onPage(e));
      if (stroke.rub) return wiping(stroke.points, stroke.rub, stroke.target);
      // A label appears once it has words; until then only its pointer line would show.
      draft = state.tool === 'label' || state.tool === 'fill' ? null : record(stroke.points);
      soon();
    });
    let penLifted = -Infinity;
    function end(e) {
      if (pointers.get(e.pointerId)?.type === 'pen') penLifted = e.timeStamp ?? performance.now();
      if (!pointers.delete(e.pointerId)) return;
      letGo();
      // A finger lifting from a zoom leaves the others where they are, without a jump.
      if (pinch?.ids.includes(e.pointerId)) pinch = spread();
      if (panning?.pointer === e.pointerId) panning = null;
      if (tap?.pointer === e.pointerId) {
        const { at: from, x, y } = tap;
        tap = null;
        if (e.type === 'pointerup' && M.dist(from, local(e)) < 10) tapMap(x, y);
        return;
      }
      if (marquee?.pointer === e.pointerId) {
        const { from, to, under, add } = marquee;
        marquee = null;
        if (e.type === 'pointerup') {
          if (to) select([...new Set([...(add ? picked : []), ...caught(span([from, to]))])]);
          else if (!add) select(nearest(from, e.pointerType === 'mouse' ? 14 : 28)?.id || under);
        }
        outline(selection());
        return;
      }
      if (grab?.pointer === e.pointerId) {
        const held = grab;
        grab = null;
        preview = null;
        if (held.next && e.type !== 'pointercancel') commit(dragged(held));
        else {
          // A tap on one of several selected things picks just that one.
          if (!held.next && e.type === 'pointerup' && held.handle === null && held.objects.length > 1) select(held.under);
          draw();
        }
        controls();
        return;
      }
      if (stroke?.pointer !== e.pointerId) return;
      clearTimeout(holdTimer);
      // A finger the system takes back was not a mark; Pencil ink already on the glass is kept.
      if (e.type === 'pointercancel' && !(e.pointerType === 'pen' && (state.tool === 'pen' || state.tool === 'paint'))) return cancelStroke();
      if (erased) {
        const gone = erased;
        erased = null;
        aimed = null;
        stroke = null;
        if (gone.size) commit(objects.filter(o => !gone.has(o.id))); else draw();
        return;
      }
      const points = stroke.points;
      if (stroke.rub) {
        const target = stroke.target;
        let next = rubbedOut(objects, points, stroke.rub, target);
        wiped();
        const changed_ = next.length !== objects.length || next.some((o, i) => o !== objects[i]);
        if (target && changed_) next = dropGone(next, target);
        aimed = null;
        stroke = null;
        preview = null;
        if (changed_) commit(next); else draw();
        return;
      }
      if (state.tool === 'fill') {
        const at = points[0];
        stroke = null;
        draft = null;
        if (M.dist(at, points.at(-1)) < 12 / view.k) flood(at, state.fillColour);
        return;
      }
      const long = points.length > 1 && M.dist(points[0], points.at(-1)) + points.length > 12;
      // A tap on something with the shapes in hand picks it up.
      if (!long && state.tool === 'line') {
        stroke.points = null;
        draft = null;
        draw();
        const found = hit(e, points[0]);
        if (found) {
          stroke = null;
          return pick(found.id);
        }
      }
      // A tap leaves a dab of paint, a dot of ink or a label, but not a line or a shape.
      const needsLine = state.tool === 'line';
      // The shortest mark of the pen or brush is kept whole: the bar of a t, a small o.
      const mark = state.tool === 'pen' || state.tool === 'paint';
      const whole = mark ? points.some(q => M.dist(q, points[0]) > 1.5 / view.k) : long;
      const made = whole || !needsLine ? record(whole ? points : [points[0]]) : null;
      stroke = null;
      draft = null;
      if (made?.type === 'label') {
        const old = made.points.length === 1 && hit(e, points[0]);
        draw();
        // Written after the finger lifts, so the keyboard opens from the touch itself.
        writeLabel(old?.type === 'label' ? old : made);
      } else if (made) commit(placed(made)); else draw();
    }
    stage.addEventListener('pointerup', end);
    stage.addEventListener('pointercancel', end);
    stage.addEventListener('wheel', e => {
      e.preventDefault();
      const [x, y] = local(e);
      if (e.ctrlKey || e.metaKey) zoom(Math.exp(-e.deltaY * .01), x, y);
      else { view.x -= e.deltaX; view.y -= e.deltaY; fitted = false; place(); }
    }, { passive: false });
    // Safari's Scribble would otherwise claim the Pencil, and quick strokes after the first are lost.
    for (const type of ['touchstart', 'touchmove']) stage.addEventListener(type, e => {
      if (e.cancelable && [...e.changedTouches].some(t => t.touchType === 'stylus')) e.preventDefault();
    }, { passive: false });
    for (const type of ['contextmenu', 'selectstart', 'gesturestart', 'dblclick'])
      root.addEventListener(type, e => { if (!e.target.closest('input, textarea')) e.preventDefault(); });

    let spaceDown = false;
    // While the studio is open the page beneath it gets no keys.
    const keys = e => {
      if (!root.isConnected) return;
      e.stopPropagation();
      if (e.target.closest?.('input, textarea')) {
        if (e.type === 'keydown') e.target.onkeydown?.(e);
        return;
      }
      if (e.code === 'Space') { spaceDown = e.type === 'keydown'; if (e.target === document.body) e.preventDefault(); return; }
      if (e.type !== 'keydown') return;
      const key = e.key.toLowerCase();
      if ((e.ctrlKey || e.metaKey) && key === 'z') {
        e.preventDefault();
        e.shiftKey ? step(future, past) : step(past, future);
      } else if ((key === 'delete' || key === 'backspace') && picked.length) {
        e.preventDefault();
        const gone = picked;
        select(null);
        commit(objects.filter(o => !gone.includes(o.id)));
      } else if ((key === 'delete' || key === 'backspace') && state.tool === 'map' && activeMap()) {
        e.preventDefault();
        deleteMap();
      } else if (key === 'escape') { closeMenu(); if (!brushMenu.hidden) { brushMenu.hidden = true; controls(); } select(null); }
    };
    addEventListener('keydown', keys, true);
    addEventListener('keyup', keys, true);

    load(doc);
    return { get drawing() { return record_(); }, flush };
  }

  globalThis.TGeoDrawing = { mount, open, store };
})();
