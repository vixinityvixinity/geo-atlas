// A small drawing studio for diagrams: paint, a river brush that places banks and sandbars itself, a pen, labels,
// arrows and pictures. Drawings are kept on this device only; nothing here enters Core.
// Everything drawn is a plain record (points, size, material), so it can be moved, reshaped, saved and exported.
(() => {
  'use strict';
  const M = globalThis.TGeoMarks;
  const NS = 'http://www.w3.org/2000/svg';

  const ICONS = {
    river: '<path d="M5 3c0 5 12 4 12 9S6 16 6 21"/>',
    paint: '<path d="M14 4l6 6-8.5 8.5a3 3 0 01-2 .9L4 20l.6-5.5a3 3 0 01.9-2z"/><path d="M11 7l6 6"/>',
    pen: '<path d="M4 20l1-4L16 5a2.1 2.1 0 013 3L8 19z"/>',
    erase: '<path d="M8 20h11"/><path d="M4.5 14.5l9-9a2 2 0 012.8 0l3.2 3.2a2 2 0 010 2.8L12 19H8.5l-4-4a.4.4 0 010-.5z"/>',
    undo: '<path d="M8 5L3.5 9.5 8 14"/><path d="M4 9.500h10a5.5 5.5 0 010 11h-3"/>',
    redo: '<path d="M16 5l4.5 4.5L16 14"/><path d="M20 9.5H10a5.500 5.500 0 000 11h3"/>',
    fit: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    select: '<path d="M6 3l12 10-5.5.6 3 6-2.5 1.2-3-6L6 19z"/>',
    label: '<path d="M5 6V4h14v2M12 4v16M9 20h6"/>',
    arrow: '<path d="M5 19L19 5M10 5h9v9"/>',
    image: '<rect x="3.5" y="4.5" width="17" height="15" rx="2.5"/><circle cx="9" cy="10" r="1.8"/><path d="M4 17l5-4 4 3 3-2.5 4 3.500"/>',
    more: '<path d="M5 12h.01M12 12h.01M19 12h.01" stroke-width="3"/>',
  };
  const icon = name => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;
  const TOOLS = [['select', 'Move'], ['river', 'River'], ['paint', 'Paint'], ['pen', 'Pen'], ['label', 'Label'], ['arrow', 'Arrow'], ['image', 'Image'], ['erase', 'Erase']];
  const SIZES = { river: [20, 38, 60], paint: [26, 60, 120], pen: [2, 3.5, 7], arrow: [2, 3.5, 6], label: [16, 22, 32] };
  const PENS = { Ink: '#2f2a24', Blue: '#17557c', Red: '#b23a2c', Green: '#3f6b35', White: '#fffdf6' };
  const MATERIALS = { land: 'Land', sand: 'Sand', water: 'Water', rock: 'Rock', trees: 'Trees' };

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

  function download(drawing) {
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
    let objects = doc.objects.slice();
    const past = [], future = [];
    const state = { tool: 'river', size: { river: 1, paint: 1, pen: 1, arrow: 1, label: 1 }, material: 'land', colour: PENS.Ink, thalweg: false, reshape: false };
    let selected = null;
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
    // Settled paint, the paint being laid now, pictures being traced, writing, then the selection marks. A stroke in
    // progress redraws only its own run.
    const [paintLayer, liveLayer, tracedLayer, writingLayer, selectLayer] = Array.from({ length: 5 }, () => document.createElementNS(NS, 'g'));
    selectLayer.setAttribute('class', 'ds-selection');
    svg.append(paper, paintLayer, liveLayer, tracedLayer, writingLayer, selectLayer);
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
    root.append(stage, head, history, hint, optionsBar, dock, menu, picker);

    for (const [tool, name] of TOOLS) {
      const b = el('button', { type: 'button', 'data-tool': tool }, icon(tool) + `<span>${name}</span>`);
      b.onclick = () => {
        finishLabel();
        if (tool === 'image') return picker.click();
        state.tool = tool;
        if (tool !== 'select') select(null);
        controls();
      };
      dock.append(b);
    }

    // ------------------------------------------------------------ drawing and history
    let frame = 0, draft = null, preview = null, stamps = 0;
    function draw() {
      frame = 0;
      const shown = preview || (draft ? [...objects, draft] : objects);
      const [painted, traced, written] = M.split(shown);
      const put = (layer, key, html) => { if (layer.key !== key) { layer.innerHTML = html(); layer.key = key; } };
      const sig = list => list.map(o => o.stamp ||= ++stamps).join();
      put(tracedLayer, sig(traced), () => M.plain(traced));
      let from = painted.length;
      // A stroke joins the run of the same material before it, so that run is redrawn with it.
      if (draft && M.groupOf(draft)) {
        from--;
        while (from && M.groupOf(painted[from - 1]) === M.groupOf(draft)) from--;
      }
      put(paintLayer, sig(painted.slice(0, from)), () => M.paint(painted.slice(0, from)));
      put(liveLayer, sig(painted.slice(from)), () => M.paint(painted.slice(from)));
      put(writingLayer, sig(written), () => M.plain(written));
      outline(shown.find(o => o.id === selected));
      undoButton.disabled = !past.length;
      redoButton.disabled = !future.length;
      hint.hidden = objects.length > 0 || !!draft;
    }
    const soon = () => { frame ||= requestAnimationFrame(draw); };
    function commit(next) {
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
      if (!objects.some(o => o.id === selected)) selected = null;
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
      objects = doc.objects.slice();
      kept = next.updated > 0;
      past.length = future.length = 0;
      selected = null;
      titleInput.value = doc.title || '';
      paper.setAttribute('width', doc.width);
      paper.setAttribute('height', doc.height);
      svg.setAttribute('width', doc.width);
      svg.setAttribute('height', doc.height);
      svg.setAttribute('viewBox', `0 0 ${doc.width} ${doc.height}`);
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

    // ------------------------------------------------------------ selection
    function select(id) {
      if (selected === id) return;
      selected = id;
      state.reshape = false;
      controls();
      draw();
    }
    const handleSpots = o => !o ? [] : o.type === 'arrow' ? o.points
      : o.type === 'image' ? [[o.points[0][0] + o.w, o.points[0][1] + o.h]]
      : o.type === 'label' && o.points[1] ? [o.points[1]] : [];
    function bounds(o) {
      if (o.type === 'image') return [o.points[0][0], o.points[0][1], o.w, o.h];
      if (o.type === 'label') {
        const rows = o.text.split('\n'), w = Math.max(...rows.map(r => r.length)) * o.size * .56, [x, y] = o.points[0];
        const dx = !o.points[1] ? -w / 2 : o.points[1][0] < x ? 0 : -w;
        return [x + dx, y - o.size, w, rows.length * o.size * 1.25];
      }
      const xs = o.points.map(p => p[0]), ys = o.points.map(p => p[1]);
      const pad = o.type === 'river' || o.type === 'paint' ? o.size / 2 : 4;
      return [Math.min(...xs) - pad, Math.min(...ys) - pad, Math.max(...xs) - Math.min(...xs) + 2 * pad, Math.max(...ys) - Math.min(...ys) + 2 * pad];
    }
    function outline(o) {
      if (!o) { selectLayer.innerHTML = ''; return; }
      const [x, y, w, h] = bounds(o), k = view.k;
      selectLayer.innerHTML = `<rect x="${x - 6 / k}" y="${y - 6 / k}" width="${w + 12 / k}" height="${h + 12 / k}" rx="${8 / k}" stroke-width="${1.5 / k}" stroke-dasharray="${6 / k} ${5 / k}"/>`
        + handleSpots(o).map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="${9 / k}" stroke-width="${2 / k}"/>`).join('');
    }
    // The thing under the finger: what the screen shows there, else whatever lies close enough to catch.
    function hit(e, p) {
      const reach = 16 / view.k;
      const near = o => {
        const within = (o.size || 0) / 2 + reach;
        return M.spline(o.points, 6).some(q => M.dist(q, p) < within);
      };
      // Thin lines drawn over paint are caught first, with room for a fingertip.
      const thin = [...objects].reverse().find(o => (o.type === 'pen' || o.type === 'arrow') && near(o));
      if (thin) return thin;
      const id = document.elementFromPoint(e.clientX, e.clientY)?.closest?.('[data-id]')?.dataset.id;
      if (id) return objects.find(o => o.id === id);
      return [...objects].reverse().find(o => {
        if (o.type === 'image' || o.type === 'label') {
          const [x, y, w, h] = bounds(o);
          return p[0] >= x && p[0] <= x + w && p[1] >= y && p[1] <= y + h;
        }
        return near(o);
      });
    }
    const moved = (o, dx, dy) => ({ ...o, stamp: 0, points: o.points.map(p => [p[0] + dx, p[1] + dy, ...p.slice(2)]) });
    // Dragging a handle, or pushing a line into a new shape: the points near the finger follow it most.
    function changed(grab, p) {
      const o = grab.object, dx = p[0] - grab.from[0], dy = p[1] - grab.from[1];
      if (grab.handle !== null) {
        if (o.type === 'image') {
          const w = Math.max(40, o.w + dx);
          return { ...o, stamp: 0, w, h: o.h * w / o.w };
        }
        const i = o.type === 'label' ? 1 : grab.handle;
        return { ...o, stamp: 0, points: o.points.map((q, j) => j === i ? [q[0] + dx, q[1] + dy] : q) };
      }
      if (state.reshape && o.points.length > 2) {
        const line = M.resample(o.points, 10);
        let along = 0, at = 0, best = Infinity;
        const lengths = line.map((q, i) => along += i ? M.dist(line[i - 1], q) : 0);
        line.forEach((q, i) => { const d = M.dist(q, grab.from); if (d < best) { best = d; at = lengths[i]; } });
        const reach = Math.max(50, o.size * 1.6);
        return { ...o, stamp: 0, points: line.map((q, i) => {
          const pull = Math.exp(-(((lengths[i] - at) / reach) ** 2));
          return [q[0] + dx * pull, q[1] + dy * pull, q[2] ?? .5];
        }).filter((_, i) => i % 2 === 0 || i === line.length - 1) };
      }
      if (o.type === 'label' && o.points[1]) return { ...o, stamp: 0, points: [[o.points[0][0] + dx, o.points[0][1] + dy], o.points[1]] };
      return moved(o, dx, dy);
    }

    function controls() {
      for (const b of dock.children) b.setAttribute('aria-pressed', b.dataset.tool === state.tool);
      root.dataset.tool = state.tool;
      optionsBar.replaceChildren();
      const chip = (label, on, html, act) => {
        const b = el('button', { type: 'button', 'aria-label': label, title: label, 'aria-pressed': on }, html);
        b.onclick = () => { act(); controls(); };
        optionsBar.append(b);
      };
      if (state.tool === 'paint') for (const [key, name] of Object.entries(MATERIALS))
        chip(name, state.material === key, `<i class="ds-swatch" style="background:${M.PAINT[key].body};border-color:${M.PAINT[key].rim}"></i><span>${name}</span>`, () => { state.material = key; });
      const chosen = state.tool === 'select' && objects.find(o => o.id === selected);
      if (chosen) {
        const update = next => commit(objects.map(o => o.id === selected ? { ...next, stamp: 0 } : o));
        if (chosen.type === 'river' || chosen.type === 'paint') {
          chip('Move it', !state.reshape, '<span>Move</span>', () => { state.reshape = false; });
          chip('Reshape it by dragging the line', state.reshape, '<span>Reshape</span>', () => { state.reshape = true; });
        }
        if (chosen.type === 'river') chip('Reverse the flow', false, '<span>Reverse flow</span>', () => update({ ...chosen, points: chosen.points.slice().reverse() }));
        if (chosen.type === 'label') chip('Edit the words', false, '<span>Edit</span>', () => writeLabel(chosen));
        if (chosen.type === 'image') {
          chip('Trace over it: faint, and left out of the export', chosen.trace, '<span>Trace over</span>', () => update({ ...chosen, trace: !chosen.trace }));
        }
        chip('Duplicate', false, '<span>Copy</span>', () => {
          const copy = { ...moved(chosen, 24, 24), id: newId() };
          commit([...objects, copy]);
          selected = copy.id;
          draw();
        });
        chip('Bring to front', false, '<span>To front</span>', () => commit([...objects.filter(o => o !== chosen), { ...chosen, stamp: 0 }]));
        chip('Delete', false, '<span>Delete</span>', () => { selected = null; commit(objects.filter(o => o !== chosen)); });
      }
      if (state.tool === 'pen' || state.tool === 'arrow' || state.tool === 'label') for (const [name, colour] of Object.entries(PENS))
        chip(name + ' ink', state.colour === colour, `<i class="ds-swatch" style="background:${colour}"></i>`, () => { state.colour = colour; });
      const sizes = SIZES[state.tool];
      if (sizes) {
        if (optionsBar.children.length) optionsBar.append(el('b', { class: 'ds-rule' }));
        ['Thin', 'Medium', 'Wide'].forEach((name, i) => chip(name, state.size[state.tool] === i,
          `<i class="ds-dot" style="--d:${7 + i * 6}px"></i>`, () => { state.size[state.tool] = i; }));
      }
      if (state.tool === 'river') {
        optionsBar.append(el('b', { class: 'ds-rule' }));
        chip('Show the thalweg (deepest line)', state.thalweg, '<span>Thalweg</span>', () => {
          state.thalweg = !state.thalweg;
          if (objects.some(o => o.type === 'river'))
            commit(objects.map(o => o.type === 'river' ? { ...o, thalweg: state.thalweg } : o));
        });
      }
      optionsBar.hidden = !optionsBar.children.length;
      hint.textContent = {
        select: 'Tap something to move, reshape or delete it.',
        arrow: 'Drag from where the arrow starts to where it points.',
        label: 'Tap to write. Drag from a feature to where the words should sit to add a pointer line.',
        river: 'Draw a river from its source to its mouth. Bends get a cut bank and a point bar by themselves.',
        paint: 'Paint with your finger or Pencil. Draw round a shape and back to the start to fill it.',
        pen: 'Draw freely.',
        erase: 'Touch something to remove it.',
      }[state.tool];
    }

    // ------------------------------------------------------------ view
    function place() { svg.style.transform = `translate(${view.x}px,${view.y}px) scale(${view.k})`; }
    let fitted = true;
    function fit() {
      fitted = true;
      const w = stage.clientWidth, h = stage.clientHeight;
      const top = 64, bottom = 150;
      view.k = Math.min((w - 20) / doc.width, (h - top - bottom) / doc.height);
      view.x = (w - doc.width * view.k) / 2;
      view.y = top + (h - top - bottom - doc.height * view.k) / 2;
      place();
    }
    function zoom(factor, cx, cy) {
      const k = Math.max(.25, Math.min(6, view.k * factor));
      view.x = cx - (cx - view.x) * k / view.k;
      view.y = cy - (cy - view.y) * k / view.k;
      view.k = k;
      fitted = false;
      place();
      outline(objects.find(o => o.id === selected));
    }
    fitButton.onclick = fit;
    new ResizeObserver(() => { if (fitted) fit(); }).observe(stage);

    // ------------------------------------------------------------ pointers
    // One finger or the Pencil draws; two fingers move and zoom. Once a Pencil has been used, a single finger only
    // moves the page, so a resting palm leaves no marks.
    const pointers = new Map();
    let stroke = null, grab = null, pinch = null, panning = null, pencilSeen = false, erased = null;
    const local = e => { const r = stage.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    const onPage = e => {
      const [x, y] = local(e);
      return [(x - view.x) / view.k, (y - view.y) / view.k, e.pointerType === 'pen' ? e.pressure || .5 : .5];
    };
    function eraseAt(e) {
      const id = document.elementFromPoint(e.clientX, e.clientY)?.closest?.('[data-id]')?.dataset.id;
      if (!id) return;
      erased.add(id);
      inkLayer.querySelectorAll(`[data-id="${id}"]`).forEach(n => n.remove());
    }
    function cancelStroke() {
      stroke = null;
      draft = null;
      erased = null;
      for (const layer of [tracedLayer, paintLayer, liveLayer, writingLayer]) layer.key = null;
      draw();
    }
    const record = (points, done) => {
      const t = state.tool;
      const base = { id: stroke.id, seed: stroke.seed, size: SIZES[t][state.size[t]] };
      if (t === 'arrow') {
        const a = points[0], b = points.at(-1);
        // The middle point follows how far the drag bowed away from a straight line.
        let mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], far = 8;
        const len = M.dist(a, b) || 1;
        for (const q of points) {
          const d = Math.abs((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / len;
          if (d > far) { far = d; mid = q; }
        }
        return { ...base, type: 'arrow', colour: state.colour, points: [a, mid, b].map(q => [q[0], q[1]]) };
      }
      if (t === 'label') {
        const a = points[0], b = points.at(-1), dragged = M.dist(a, b) > 24 / view.k;
        return { ...base, type: 'label', colour: state.colour, text: '', points: (dragged ? [b, a] : [a]).map(q => [q[0], q[1]]) };
      }
      const spacing = t === 'river' ? Math.max(14, base.size * .6) : t === 'paint' ? 12 : 5;
      const pts = points.length > 1 ? M.controls(points, spacing) : points;
      if (t === 'river') return { ...base, type: 'river', thalweg: state.thalweg, points: pts };
      if (t === 'paint') return { ...base, type: 'paint', material: state.material, points: pts };
      return { ...base, type: 'pen', colour: state.colour, points: pts };
    };
    stage.addEventListener('pointerdown', e => {
      if (e.button > 1) return;
      closeMenu();
      if (editing) { e.preventDefault(); finishLabel(); return; }
      if (document.activeElement === titleInput) titleInput.blur();
      if (e.pointerType === 'pen') pencilSeen = true;
      try { stage.setPointerCapture(e.pointerId); } catch {}
      pointers.set(e.pointerId, local(e));
      const touches = pointers.size;
      if (e.pointerType === 'touch' && touches >= 2) {
        if (stroke?.touch) cancelStroke();
        if (grab?.touch) { grab = null; preview = null; draw(); }
        const [a, b] = [...pointers.values()];
        pinch = { d: M.dist(a, b), c: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] };
        panning = null;
        return;
      }
      if (e.button === 1 || spaceDown || (e.pointerType === 'touch' && pencilSeen)) { panning = local(e); return; }
      if (stroke || erased || grab) return;
      if (state.tool === 'select') {
        const p = onPage(e);
        const current = objects.find(o => o.id === selected);
        let handle = handleSpots(current).findIndex(q => M.dist(q, p) < 18 / view.k);
        const object = handle >= 0 ? current : hit(e, p);
        select(object?.id || null);
        if (object) grab = { pointer: e.pointerId, touch: e.pointerType === 'touch', object, from: p, handle: handle >= 0 ? handle : null, next: null };
        else panning = local(e);
        return;
      }
      if (state.tool === 'erase') { erased = new Set(); stroke = { pointer: e.pointerId, touch: e.pointerType === 'touch' }; eraseAt(e); return; }
      stroke = { pointer: e.pointerId, touch: e.pointerType === 'touch', id: newId(),
        seed: crypto.getRandomValues(new Uint32Array(1))[0] % 1e6, points: [onPage(e)] };
    });
    stage.addEventListener('pointermove', e => {
      if (!pointers.has(e.pointerId)) return;
      pointers.set(e.pointerId, local(e));
      if (pinch && pointers.size >= 2) {
        const [a, b] = [...pointers.values()];
        const d = M.dist(a, b), c = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        view.x += c[0] - pinch.c[0];
        view.y += c[1] - pinch.c[1];
        zoom(d / (pinch.d || d), c[0], c[1]);
        pinch = { d, c };
        return;
      }
      if (panning) {
        const p = local(e);
        view.x += p[0] - panning[0];
        view.y += p[1] - panning[1];
        panning = p;
        fitted = false;
        place();
        return;
      }
      if (grab?.pointer === e.pointerId) {
        const p = onPage(e);
        if (!grab.next && M.dist(p, grab.from) < 4 / view.k) return;
        grab.next = changed(grab, p);
        preview = objects.map(o => o === grab.object ? grab.next : o);
        soon();
        return;
      }
      if (stroke?.pointer !== e.pointerId) return;
      if (erased) { eraseAt(e); return; }
      for (const sample of e.getCoalescedEvents?.().length ? e.getCoalescedEvents() : [e]) {
        const p = onPage(sample);
        if (M.dist(p, stroke.points.at(-1)) >= 1.5) stroke.points.push(p);
      }
      // A label appears once it has words; until then only its pointer line would show.
      draft = state.tool === 'label' ? null : record(stroke.points);
      soon();
    });
    function end(e) {
      if (!pointers.delete(e.pointerId)) return;
      if (pointers.size < 2) pinch = null;
      if (!pointers.size) panning = null;
      if (grab?.pointer === e.pointerId) {
        const { object, next } = grab;
        grab = null;
        preview = null;
        if (next && e.type !== 'pointercancel') commit(objects.map(o => o === object ? next : o));
        else draw();
        controls();
        return;
      }
      if (stroke?.pointer !== e.pointerId) return;
      if (e.type === 'pointercancel') return cancelStroke();
      if (erased) {
        const gone = erased;
        erased = null;
        stroke = null;
        if (gone.size) commit(objects.filter(o => !gone.has(o.id)));
        return;
      }
      const points = stroke.points;
      const long = points.length > 1 && M.dist(points[0], points.at(-1)) + points.length > 12;
      // A tap leaves a dab of paint, a dot of ink or a label, but not a river or an arrow.
      const needsLine = state.tool === 'river' || state.tool === 'arrow';
      const made = long || !needsLine ? record(long ? points : [points[0]]) : null;
      stroke = null;
      draft = null;
      if (made?.type === 'label') {
        const old = made.points.length === 1 && hit(e, points[0]);
        draw();
        // Written after the finger lifts, so the keyboard opens from the touch itself.
        writeLabel(old?.type === 'label' ? old : made);
      } else if (made) commit([...objects, made]); else draw();
    }
    stage.addEventListener('pointerup', end);
    stage.addEventListener('pointercancel', end);
    stage.addEventListener('wheel', e => {
      e.preventDefault();
      const [x, y] = local(e);
      if (e.ctrlKey || e.metaKey) zoom(Math.exp(-e.deltaY * .01), x, y);
      else { view.x -= e.deltaX; view.y -= e.deltaY; fitted = false; place(); }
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
      } else if ((key === 'delete' || key === 'backspace') && selected) {
        e.preventDefault();
        const id = selected;
        select(null);
        commit(objects.filter(o => o.id !== id));
      } else if (key === 'escape') { closeMenu(); select(null); }
    };
    addEventListener('keydown', keys, true);
    addEventListener('keyup', keys, true);

    load(doc);
    return { get drawing() { return record_(); }, flush };
  }

  globalThis.TGeoDrawing = { mount, open, store };
})();
