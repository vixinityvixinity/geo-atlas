// Device-private stroke records. The drawing surface supplies the target and its coordinate system.
// No dependency on atlas content, map state, or the currently selected concept.
(() => {
  'use strict';
  const version = 1;
  const colors = { Blue: '#0064dc', Red: '#dc283e', Yellow: '#ffbf00', Green: '#008855' };
  const isColor = value => typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value);
  const uuid = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, '0')).join('');
  let connection;
  function database() {
    return connection ||= new Promise((resolve, reject) => {
      const request = indexedDB.open('tgeo-annotations', 1);
      request.onupgradeneeded = () => {
        const store = request.result.createObjectStore('strokes', { keyPath: 'id' });
        store.createIndex('target', ['target.kind', 'target.id']);
      };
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
      const tx = db.transaction('strokes', mode);
      tx.onabort = () => reject(tx.error);
      try {
        const result = work(tx.objectStore('strokes'));
        tx.oncomplete = () => resolve(result?.result);
      } catch (error) { tx.abort(); reject(error); }
    });
  }
  function read(target) {
    return transaction('readonly', store => target
      ? store.index('target').getAll([target.kind, target.id]) : store.getAll());
  }
  // Tells the map, on its next visit, that this device has notes to load.
  function markNotes(strokes) {
    if (strokes.some(s => s.target.kind === 'map')) try { localStorage.setItem('tgeo.map-notes', '1'); } catch {}
  }
  function write(add, remove) {
    markNotes(add);
    return transaction('readwrite', store => {
      for (const stroke of add) store.put(stroke);
      for (const stroke of remove) store.delete(stroke.id);
    });
  }
  function valid(s) {
    return s?.version === version && typeof s.id === 'string' && /^[a-f0-9]{32}$/.test(s.id)
      && typeof s.target?.kind === 'string' && typeof s.target.id === 'string' && s.target.kind && s.target.id
      && Number.isSafeInteger(s.createdAt) && ['pen', 'highlighter'].includes(s.tool)
      && isColor(s.color) && Number.isFinite(s.width) && s.width > 0 && s.width <= 1000
      && Array.isArray(s.points) && s.points.length && s.points.every(p =>
        Array.isArray(p) && (p.length === 3 || p.length === 5) && p.every(Number.isFinite)
        && Math.abs(p[0]) < 1e7 && Math.abs(p[1]) < 1e7 && p[2] >= 0 && p[2] <= 1
        && p.slice(3).every(n => Math.abs(n) <= 90))
      // A map note also says which concept it was written beside, and where that concept was.
      && (s.target.kind !== 'map' || (typeof s.anchor?.id === 'string' && Number.isFinite(s.anchor.x) && Number.isFinite(s.anchor.y)));
  }
  async function merge(data) {
    if (data?.version !== version || !Array.isArray(data.strokes) || !data.strokes.every(valid))
      throw new Error('Invalid backup');
    // Check and add in a single transaction, including duplicate IDs within the file.
    const unique = new Map(data.strokes.map(s => [s.id, s]));
    let added = 0;
    await transaction('readwrite', store => {
      for (const [id, stroke] of unique) {
        const lookup = store.getKey(id);
        lookup.onsuccess = () => { if (lookup.result === undefined) { store.add(stroke); added++; } };
      }
    });
    markNotes(data.strokes);
    return added;
  }
  function download(strokes, ideas) {
    const file = new Blob([JSON.stringify({ version, strokes, ...(ideas && { ideas }) })], { type: 'application/json' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(file);
    link.download = 'TGeo-annotations-' + new Date().toISOString().slice(0, 10) + '.json';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  }

  // SVG paths sit above the original artwork in the same viewBox. Chunks bound
  // the cost of extending a long stroke. Group opacity keeps marker joins even.
  function group(parent, name) {
    const g = document.createElementNS(parent.namespaceURI, 'g');
    g.setAttribute('class', name);
    g.setAttribute('pointer-events', 'none');
    g.setAttribute('aria-hidden', 'true');
    parent.append(g);
    return g;
  }
  function radius(s, p) {
    const tilt = p.length === 5 ? Math.hypot(p[3], p[4]) / 90 : 0;
    return s.width * (s.tool === 'pen' ? .23 + .54 * p[2] : .45 + .1 * p[2] + .12 * tilt);
  }
  function outline(s, index) {
    const p = s.points[index], [x, y] = p, r = radius(s, p);
    const prev = s.points[index - 1];
    let d = '';
    if (prev) {
      const [a, b] = prev, len = Math.hypot(y - b, x - a) || 1;
      const u = (b - y) / len, v = (x - a) / len, k = radius(s, prev);
      d = 'M' + [a+u*k,b+v*k] + 'L' + [a-u*k,b-v*k,x-u*r,y-v*r,x+u*r,y+v*r] + 'Z';
    }
    return d + 'M' + [x-r,y] + 'a' + [r,r,0,1,1,2*r,0] + 'a' + [r,r,0,1,1,-2*r,0] + 'Z';
  }
  function brush(layer, s) {
    const g = group(layer, 'ink-stroke');
    g.setAttribute('fill', s.color);
    if (s.tool === 'highlighter') g.setAttribute('opacity', '.36');
    let index = 0, path, d;
    function draw() {
      for (; index < s.points.length; index++) {
        if (index % 48 === 0) {
          if (path) path.setAttribute('d', d);
          path = document.createElementNS(g.namespaceURI, 'path');
          g.append(path);
          d = '';
        }
        d += outline(s, index);
      }
      path.setAttribute('d', d);
    }
    draw();
    return { g, draw };
  }
  function render(layer, strokes) {
    layer.replaceChildren();
    const nodes = new Map();
    for (const s of strokes) nodes.set(s.id, brush(layer, s).g);
    return nodes;
  }
  // Sweep between eraser samples so a quick pass still hits a narrow line.
  function distance(p, a, b) {
    const x = b[0]-a[0], y = b[1]-a[1], u = p[0]-a[0], v = p[1]-a[1];
    const t = Math.max(0, Math.min(1, (x*u+y*v) / (x*x+y*y || 1)));
    return Math.hypot(u-t*x, v-t*y);
  }
  function side(a, b, p) {
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0]);
  }
  function hit(s, a, b, tolerance) {
    return s.points.some((p, i) => {
      const q = s.points[i-1] || p;
      if (side(a,b,p)*side(a,b,q) < 0 && side(p,q,a)*side(p,q,b) < 0) return true;
      return Math.min(distance(p,a,b), distance(q,a,b), distance(a,p,q), distance(b,p,q))
        <= tolerance + radius(s, p);
    });
  }

  // Remember the artwork's original bounds. Fit paper around the ink without
  // rewriting any points or shifting the centre when only one side has notes.
  function paperFrame(svg) {
    const { x, y, width, height } = svg.viewBox.baseVal;
    const pad = Math.min(width, height) * .04;
    let framed, count;
    return strokes => {
      // Resizing the reader changes the viewport every frame, not the ink.
      // Drawing appends, while erasing and history replace the array.
      if (framed === strokes && count === strokes.length) return;
      framed = strokes;
      count = strokes.length;
      let mx = 0, my = 0;
      for (const s of strokes) {
        const gap = s.width + pad / 4;
        for (const [px, py] of s.points) {
          mx = Math.max(mx, x - px + gap, px - x - width + gap);
          my = Math.max(my, y - py + gap, py - y - height + gap);
        }
      }
      // Preserve the aspect ratio of inline and floating diagram slots.
      const extra = Math.max(mx / width, my / height);
      mx = width * extra;
      my = height * extra;
      svg.setAttribute('viewBox', [x-mx, y-my, width+2*mx, height+2*my].join(' '));
    };
  }

  // Every instance (including an inline figure moved to a floating card) reads
  // by diagram ID. All open copies are repainted together.
  const targets = new WeakMap(); // overlay layer -> { target, frame, strokes, nodes }
  let inkVisible = true, writing = false; // one switch for the map and every diagram
  const order = (a, b) => a.createdAt - b.createdAt || a.id.localeCompare(b.id);
  // The paper is only refitted while nobody is writing, so it never moves under the pen.
  function show(layer, entry) {
    if (!writing) entry.frame(inkVisible ? entry.strokes : []);
    entry.nodes = render(layer, entry.strokes);
    layer.style.display = inkVisible ? '' : 'none';
  }
  async function refresh(layer) {
    const entry = targets.get(layer);
    if (!entry) return;
    entry.strokes = (await read(entry.target)).sort(order);
    show(layer, entry);
  }
  const layers = () => [...document.querySelectorAll('.ink-overlay')].filter(layer => targets.has(layer));
  function refreshAll() {
    layers().forEach(layer => refresh(layer).catch(() => {}));
  }
  // Apply one change to the open copies without re-reading, so a stroke in progress is never repainted away.
  function patch(add, remove) {
    for (const layer of layers()) {
      const entry = targets.get(layer), mine = s => s.target.kind === 'diagram' && s.target.id === entry.target.id;
      if (!entry.strokes || ![...add, ...remove].some(mine)) continue;
      const gone = new Set(remove.map(s => s.id));
      for (const id of gone) { entry.nodes.get(id)?.remove(); entry.nodes.delete(id); }
      entry.strokes = entry.strokes.filter(s => !gone.has(s.id));
      for (const stroke of add) if (mine(stroke) && !entry.nodes.has(stroke.id)) {
        entry.strokes.push(stroke);
        entry.nodes.set(stroke.id, brush(layer, stroke).g);
      }
      if (!writing) show(layer, entry);
    }
  }

  const icons = {
    Pen: 'M4 20l5-1L20 8a2 2 0 0 0 0-3l-1-1a2 2 0 0 0-3 0L5 15z M13 7l4 4M5 15l4 4',
    Highlighter: 'M9 17l-3-3 10-11 5 5-10 10z M8 12l5 5M7 15l-4 5h5l2-3M13 21h8',
    Idea: 'M9 16.5l6-9 M9 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0 M21 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
    'Stroke eraser': 'M10 20H8l-5-5a2 2 0 0 1 0-3l9-9a2 2 0 0 1 3 0l6 6-11 11h11M7 8l9 9',
    Undo: 'M9 5l-6 6 6 6 M4 11h10q7 0 7 8',
    Redo: 'M15 5l6 6-6 6 M20 11H10q-7 0-7 8',
    'Hide ink': 'M2 12Q12-3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
    'Show ink': 'M3 3l18 18 M2 12q2-3 4-4M10 5q7-1 12 7l-3 4 M2 12q5 8 13 6',
    'Ink options': 'M5 12h.1 M12 12h.1 M19 12h.1',
    trash: 'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
    export: 'M12 15V3m-5 5 5-5 5 5M4 13v7h16v-7',
    import: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5'
  };
  function icon(btn, label, caption, accessibleName = caption || label) {
    btn.title = accessibleName;
    btn.setAttribute('aria-label', accessibleName);
    btn.innerHTML = '<svg aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="'
      + (label === 'Ink options' ? 4 : 1.8) + '" stroke-linejoin="round" stroke-linecap="round"><path d="' + icons[label] + '"/></svg>';
    if (caption) {
      const text = document.createElement('span');
      text.textContent = caption;
      btn.append(text);
    }
  }

  const shown = new Set();
  function firstNotice(key, storage) {
    if (shown.has(key)) return false;
    shown.add(key);
    try {
      if (window[storage].getItem(key)) return false;
      window[storage].setItem(key, '1');
    } catch {} // Blocked web storage: the in-memory guard still covers this page.
    return true;
  }

  // Presets are a local tool preference. Strokes retain their own exact RGB.
  function colorPresets(tool) {
    const key = 'tgeo.ink.colors.' + tool;
    let values = Object.values(colors);
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      if (Array.isArray(saved) && saved.length && saved.every(isColor)) values = saved;
    } catch {}
    return { values, selected: values[0], save() {
      try { localStorage.setItem(key, JSON.stringify(values)); } catch {}
    } };
  }

  function colorPicker(pop, presets, edit, choose, { element, button }) {
    const previous = presets.selected;
    const original = edit ? previous : '#8454ce';
    element('strong', edit ? 'Edit color' : 'Add color', pop);
    const samples = element('div', '', pop, 'ink-samples');
    const row = element('div', '', pop, 'ink-custom');
    const preview = element('label', '', row, 'ink-preview');
    const wheel = element('input', '', preview);
    wheel.type = 'color';
    wheel.setAttribute('aria-label', 'Custom color');
    const hex = element('input', '', row);
    hex.type = 'text';
    hex.setAttribute('aria-label', 'Hex color');
    hex.maxLength = 7;
    hex.spellcheck = false;
    if (wheel.type !== 'color') {
      wheel.hidden = true;
      preview.onclick = () => hex.focus();
    }
    const save = button(edit ? 'Save' : 'Add', () => {
      const value = wheel.value;
      if (!presets.values.includes(value)) {
        if (edit) presets.values.splice(presets.values.indexOf(previous), 1, value);
        else presets.values.push(value);
      }
      presets.save();
      choose(value);
    }, row, 'ink-done');
    function pick(value) {
      wheel.value = value;
      preview.style.backgroundColor = value;
      hex.value = value.toUpperCase();
      save.disabled = false;
      hex.removeAttribute('aria-invalid');
    }
    for (const value of ['#202124', '#8454ce', '#e63680', '#ef701b', '#0c9fa9', '#82ba34']) {
      const swatch = button('', () => pick(value), samples);
      swatch.setAttribute('aria-label', 'Choose ' + value);
      swatch.style.setProperty('--swatch', value);
    }
    hex.oninput = () => {
      const value = '#' + hex.value.replace(/^#/, '');
      save.disabled = !isColor(value);
      hex.setAttribute('aria-invalid', String(save.disabled));
      if (!save.disabled) preview.style.backgroundColor = wheel.value = value.toLowerCase();
    };
    hex.onkeydown = e => { if (e.key === 'Enter') save.click(); };
    wheel.oninput = () => pick(wheel.value);
    pick(original);
    if (edit && presets.values.length > 1) button('Remove color', () => {
      presets.values.splice(presets.values.indexOf(previous), 1);
      presets.save();
      choose(presets.values[0]);
    }, pop, 'ink-danger');
  }

  function inkDock(parent, helpers, hooks) {
    const { element, button } = helpers;
    const dock = element('div', '', parent, 'ink-dock');
    const pop = element('div', '', dock, 'ink-pop glass');
    pop.hidden = true;
    pop.setAttribute('role', 'group');
    function closePop() { pop.hidden = true; pop.replaceChildren(); }
    function openPop(name) {
      hooks.beforePop();
      closePop();
      pop.setAttribute('aria-label', name);
      pop.hidden = false;
    }
    const tools = element('div', '', dock, 'ink-tools glass');
    tools.setAttribute('role', 'group');
    tools.setAttribute('aria-label', 'Drawing tools');
    const brushes = element('div', '', tools);
    const colorsBar = element('div', '', tools, 'ink-colors');
    const swatches = element('div', '', colorsBar, 'ink-slots');
    const actions = element('div', '', tools);
    const presets = { pen: colorPresets('pen'), highlighter: colorPresets('highlighter') };
    const state = { dock, pop, tools, openPop, closePop, tool: 'pen', color: presets.pen.selected, visible: true };
    let brushTool = 'pen';
    const choices = new Map(), palette = new Map();
    const list = [['pen', 'Pen'], ['highlighter', 'Highlighter'], ['eraser', 'Stroke eraser']];
    if (hooks.ideas) list.splice(2, 0, ['idea', 'Idea']);
    for (const [value, name] of list) {
      const btn = button('', () => {
        if (state.tool === 'eraser' && value === 'eraser') return hooks.clear();
        state.tool = value;
        state.visible = true;
        if (value !== 'eraser' && value !== 'idea') {
          brushTool = value;
          state.color = presets[value].selected;
          renderPalette();
        }
        hooks.change();
      }, brushes);
      icon(btn, name, value === 'eraser' ? 'Eraser' : name, name);
      if (value === 'idea') { btn.className = 'ink-idea'; btn.title = 'Idea: tap to write one, drag between two to link'; }
      if (value === 'eraser') btn.title = 'Stroke eraser · tap again to clear ink';
      choices.set(value, btn);
    }
    function chooseColor(value) {
      closePop();
      state.tool = brushTool;
      state.color = presets[brushTool].selected = value;
      state.visible = true;
      renderPalette();
      hooks.change();
    }
    function pickColor(edit) {
      openPop('Color presets');
      colorPicker(pop, presets[brushTool], edit, chooseColor, helpers);
    }
    function renderPalette() {
      palette.clear();
      swatches.replaceChildren();
      for (const value of presets[brushTool].values) {
        const btn = button('', () => {
          if (state.tool !== 'eraser' && value === state.color) pickColor(true);
          else chooseColor(value);
        }, swatches);
        const name = Object.keys(colors).find(key => colors[key] === value) || value.toUpperCase();
        btn.setAttribute('aria-label', name);
        btn.title = name;
        btn.style.setProperty('--swatch', value);
        palette.set(value, btn);
      }
      const selected = palette.get(state.color);
      if (selected) swatches.scrollLeft = selected.offsetLeft - (swatches.clientWidth - selected.offsetWidth) / 2;
    }
    if (hooks.ideas) {
      state.ideaRow = element('div', '', colorsBar, 'ink-idea-row');
      element('span', 'Tap to write · drag to link', state.ideaRow, 'ink-idea-hint');
    }
    const addColor = button('+', () => pickColor(false), colorsBar, 'ink-add');
    addColor.setAttribute('aria-label', 'Add color');
    const back = button('', () => hooks.undo(), actions);
    const forward = button('', () => hooks.redo(), actions);
    const eye = button('', () => { state.visible = !state.visible; hooks.change(); }, actions);
    icon(back, 'Undo', 'Undo');
    icon(forward, 'Redo', 'Redo');
    state.renderPalette = renderPalette;
    state.paint = (undo, redo) => {
      const visibility = state.visible ? 'Hide ink' : 'Show ink';
      if (eye.title !== visibility) icon(eye, visibility, state.visible ? 'Hide' : 'Show', visibility);
      for (const [value, btn] of choices) btn.setAttribute('aria-pressed', String(state.tool === value));
      for (const [value, btn] of palette) btn.setAttribute('aria-pressed', String(state.color === value && state.tool !== 'eraser'));
      back.disabled = !state.visible || !undo.length;
      forward.disabled = !state.visible || !redo.length;
    };
    return state;
  }

  // One pen for the whole atlas: ink lands on whatever is under it, the map or a diagram. Map points are kept in
  // map units, measured from the concept the note was written beside, so a note pans and zooms with the map and
  // follows that concept if a later build moves it. Diagram points are kept in the diagram's own units.
  let mapNotes;
  function map(helpers) {
    if (mapNotes) return mapNotes;
    const { element, button, world, canvas, launch, ideas } = helpers;
    const target = { kind: 'map', id: 'atlas' };
    const stage = canvas.parentElement, workspace = stage.parentElement, S = world.state;
    const layer = element('canvas', '', stage, 'ink-map');
    stage.insertBefore(layer, stage.querySelector('.brand'));
    layer.setAttribute('aria-hidden', 'true');
    layer.hidden = true;
    const pen = layer.getContext('2d');
    let strokes = [], undo = [], redo = [], current, active = false, loaded = false, failed = false, drawn = '', bar, kit, parts;
    const shapes = new WeakMap(); // stroke -> its canvas path and box, both measured from the anchor

    function shape(s) {
      let made = shapes.get(s);
      if (!made) shapes.set(s, made = { path: new Path2D(), count: 0, x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity });
      for (; made.count < s.points.length; made.count++) {
        const [x, y] = s.points[made.count], r = radius(s, s.points[made.count]);
        made.path.addPath(new Path2D(outline(s, made.count)));
        made.x0 = Math.min(made.x0, x - r); made.y0 = Math.min(made.y0, y - r);
        made.x1 = Math.max(made.x1, x + r); made.y1 = Math.max(made.y1, y + r);
      }
      return made;
    }
    function originOf(s) {
      const i = helpers.indexOf(s.anchor.id);
      return i === undefined ? [s.anchor.x, s.anchor.y] : [S.hx[i], S.hy[i]];
    }
    function paint(force) {
      if (!helpers.model()) return;
      const o = world.origin(), W = S.W, H = S.H, dpr = Math.min(window.devicePixelRatio || 1, 2);
      const key = [o.x, o.y, o.z, W, H, dpr].join();
      if (!force && key === drawn) return;
      drawn = key;
      const show = strokes.length && inkVisible;
      layer.hidden = !show;
      if (!show) return;
      const w = Math.round(W * dpr), h = Math.round(H * dpr);
      if (layer.width !== w || layer.height !== h) { layer.width = w; layer.height = h; }
      else { pen.resetTransform(); pen.clearRect(0, 0, w, h); }
      for (const s of strokes) {
        if (current?.removed.has(s)) continue;
        const made = shape(s), [ax, ay] = originOf(s), x = o.x + ax * o.z, y = o.y + ay * o.z;
        if (x + made.x1 * o.z < 0 || x + made.x0 * o.z > W || y + made.y1 * o.z < 0 || y + made.y0 * o.z > H) continue;
        pen.setTransform(dpr * o.z, 0, 0, dpr * o.z, dpr * x, dpr * y);
        pen.globalAlpha = s.tool === 'highlighter' ? .36 : 1;
        pen.fillStyle = s.color;
        pen.fill(made.path);
      }
    }
    function update() {
      if (parts) {
        kit.paint(undo, redo);
        kit.tools.inert = !loaded || !!current;
        parts.finger.closest('body').classList.toggle('finger-ink', writing && parts.finger.checked);
        launch.forEach(btn => { btn.disabled = !!current; }); // a palm can't end writing mid-stroke
        parts.more.disabled = !!current;
        parts.backup.disabled = !loaded;
        parts.restore.disabled = parts.clear.disabled = !loaded || failed;
      }
      if (ideas) {
        ideas.setTool(active ? kit.tool : null);
        ideas.setVisible(inkVisible);
        document.body.classList.toggle('idea-tool', active && kit.tool === 'idea');
        if (ideas.own) { const h = ideas.history(); kit.paint(h.past, h.future); }
      }
      paint(true);
    }
    function save(add, remove) {
      write(add, remove).catch(() => {
        failed = true;
        say('Couldn’t save ink on this device. Export before closing.');
        update();
      });
    }
    function say(text) { if (parts) parts.status.textContent = text; }
    // Every change, on the map or a diagram, goes through here, so one Undo covers them all.
    function apply(add, remove) {
      const onMap = s => s.target.kind === 'map';
      if (add.some(onMap) || remove.some(onMap)) {
        const byId = new Map(strokes.map(s => [s.id, s]));
        for (const s of remove) byId.delete(s.id);
        for (const s of add) if (onMap(s)) byId.set(s.id, s);
        strokes = [...byId.values()].sort(order);
      }
      patch(add, remove);
      save(add, remove);
    }
    // One step of history may hold ink, the reader's ideas, or both (an eraser swipe across them).
    function commit(add, remove, idea) {
      if (!add.length && !remove.length && !idea) return;
      undo.push({ add, remove, idea });
      redo = [];
      apply(add, remove);
    }
    function historyStep(from, to, reverse) {
      ideas?.commit();
      if (ideas?.own) { ideas.step(reverse); update(); return; }
      const change = from.pop();
      if (!change) return;
      if (change.idea) ideas.restore(reverse ? change.idea.before : change.idea.after);
      to.push(change);
      apply(reverse ? change.remove : change.add, reverse ? change.add : change.remove);
      update();
    }
    async function reload() {
      strokes = (await read(target)).sort(order);
      loaded = true;
      update();
    }

    // A new stroke joins the note already under the pen, so one word never splits between two concepts.
    // Otherwise it is tied to the nearest concept.
    function anchorAt(x, y, z) {
      let near = 48 / z, anchor;
      for (const s of strokes) {
        const b = shape(s), [ax, ay] = originOf(s);
        const d = Math.hypot(Math.max(ax + b.x0 - x, 0, x - ax - b.x1), Math.max(ay + b.y0 - y, 0, y - ay - b.y1));
        if (d < near) { near = d; anchor = s.anchor; }
      }
      if (anchor) return anchor;
      let best = 0, least = Infinity;
      for (let i = 0; i < S.N; i++) {
        const d = (S.hx[i] - x) ** 2 + (S.hy[i] - y) ** 2;
        if (d < least) { least = d; best = i; }
      }
      return { id: helpers.model().nodes[best].id, x: S.hx[best], y: S.hy[best] };
    }
    function point(e) {
      const r = canvas.getBoundingClientRect(), o = world.origin();
      return { x: (e.clientX - r.left - o.x) / o.z, y: (e.clientY - r.top - o.y) / o.z, z: o.z };
    }
    function sample(event) {
      const state = current, sheet = state.sheet;
      const batch = event.getCoalescedEvents?.();
      for (const e of batch?.length ? [...batch, event] : [event]) {
        let x, y, reach;
        if (sheet) ({ x, y } = new DOMPoint(e.clientX, e.clientY).matrixTransform(state.inverse)), reach = 9 / state.scale;
        else {
          const at = point(e), [ox, oy] = state.stroke ? state.origin : [0, 0];
          x = at.x - ox; y = at.y - oy; reach = 9 / at.z;
        }
        const next = [x, y, e.pressure || state.last?.[2] || .5];
        if (!Number.isFinite(x + y)) continue;
        if (!sheet && !state.stroke) ideas?.erase(e.clientX, e.clientY);
        if (e.pointerType === 'pen' && Number.isFinite(e.tiltX) && Number.isFinite(e.tiltY)) next.push(e.tiltX, e.tiltY);
        if (state.last && x === state.last[0] && y === state.last[1]) continue;
        const a = state.last || next;
        if (state.stroke) state.stroke.points.push(next);
        else if (sheet) for (const s of sheet.entry.strokes) {
          if (state.removed.has(s) || !hit(s, a, next, reach)) continue;
          sheet.entry.nodes.get(s.id).style.display = 'none';
          state.removed.add(s);
        } else for (const s of strokes) {
          if (state.removed.has(s)) continue;
          const [ax, ay] = originOf(s), b = shape(s), qx = x - ax, qy = y - ay, px = a[0] - ax, py = a[1] - ay;
          if (Math.max(qx, px) < b.x0 - reach || Math.min(qx, px) > b.x1 + reach ||
              Math.max(qy, py) < b.y0 - reach || Math.min(qy, py) > b.y1 + reach) continue;
          if (hit(s, [px, py], [qx, qy], reach)) state.removed.add(s);
        }
        state.last = next;
      }
      if (!sheet) paint(true);
      else if (state.stroke?.points.length) {
        if (!state.paint) state.paint = brush(sheet.layer, state.stroke);
        else state.paint.draw();
      }
    }
    let quiet; // the diagram just written on: its click is not a tap on a label
    function finish(cancel) {
      const state = current;
      if (!state) return;
      current = null;
      const sheet = state.sheet;
      const idea = !sheet && ideas?.eraseEnd(cancel);
      if (sheet) {
        quiet = { view: sheet.view, until: performance.now() + 500 };
        // A finger also reached the diagram's own gestures; let go of it there.
        if (state.type === 'touch' && !state.pinching) sheet.view._zoom?.release();
      }
      if (cancel) {
        state.paint?.g.remove();
        if (sheet) for (const s of state.removed) sheet.entry.nodes.get(s.id).style.display = '';
        else if (state.stroke) strokes = strokes.filter(s => s !== state.stroke);
      } else if (state.stroke?.points.length) {
        if (sheet) { sheet.entry.strokes.push(state.stroke); sheet.entry.nodes.set(state.stroke.id, state.paint.g); }
        commit([state.stroke], []);
      } else if (state.removed.size || idea) commit([], [...state.removed], idea);
      update();
    }
    const palm = e => e.pointerType === 'touch' && Math.max(e.width, e.height) > 42;
    const swallow = e => { e.stopImmediatePropagation(); if (e.cancelable) e.preventDefault(); };
    function surface(node) {
      if (node === canvas) return { canvas: true };
      const view = node.closest?.('figure.diagram .zoom-view');
      if (!view || node.closest('.zoom-ctl, .pip-dock')) return null;
      const layer = view.querySelector('.ink-overlay');
      return { view, layer, entry: layer && targets.get(layer) };
    }
    // Capture on the document runs before the map's and the diagrams' own listeners, so a stroke never pans,
    // selects, drags a card or opens a label.
    function down(e) {
      const on = surface(e.target);
      if (!on || kit.tool === 'idea') return; // the idea tool's gestures belong to its own layer
      const isPen = e.pointerType === 'pen', touch = e.pointerType === 'touch';
      // A new tip contact is definitive even if the previous lift never arrived.
      if (isPen && current) finish(current.type !== 'pen');
      if (current?.type === 'pen') return swallow(e); // a resting hand
      if (current?.type === 'touch' && touch) {
        if (e.isPrimary) finish(false); // the earlier finger's lift went missing
        else { // second finger: pinch instead
          current.pinching = true;
          if (!current.sheet) world.adopt(current.event);
          finish(true);
          return;
        }
      }
      if (current) return swallow(e);
      // iPad fingers can be as wide as a palm, so a big contact still reaches the map or diagram: it pans and pinches.
      if (palm(e)) return;
      if (e.button !== 0 || (touch && (!parts.finger.checked || !e.isPrimary))) return;
      // A finger stays visible to an inline diagram, so that a second one can still pinch it.
      if (touch && !on.canvas && !on.view.closest('.pip')) e.preventDefault(); else swallow(e);
      parts.options.hidden = true;
      kit.closePop();
      if (!loaded || !inkVisible) return;
      let drawing;
      if (on.canvas) {
        if (!helpers.model()) return;
        world.grab();
        drawing = {};
      } else {
        const matrix = on.entry?.strokes && on.layer.ownerSVGElement.getScreenCTM();
        if (!matrix) return;
        drawing = { sheet: on, inverse: matrix.inverse(), scale: matrix.a };
      }
      if (!failed) say(''); // hints make way once writing starts
      try { (on.canvas ? canvas : on.view).setPointerCapture(e.pointerId); } catch {}
      current = { ...drawing, id: e.pointerId, type: e.pointerType, start: e.timeStamp, removed: new Set(), event: e };
      if (kit.tool !== 'eraser') {
        const line = { version, id: uuid(), createdAt: Date.now(), tool: kit.tool, color: kit.color, points: [] };
        const size = kit.tool === 'pen' ? 3 : 18;
        if (drawing.sheet) {
          const zoomed = Math.max(1, window.visualViewport?.scale || 1);
          current.stroke = { ...line, target: on.entry.target, width: Math.min(1000, size / (drawing.scale * zoomed)) };
        } else {
          const at = point(e), anchor = anchorAt(at.x, at.y, at.z);
          current.origin = originOf({ anchor });
          current.stroke = { ...line, target, anchor, width: Math.min(1000, size / at.z) };
          strokes.push(current.stroke);
        }
      }
      // A mouse or finger that goes down and up in one spot may be choosing a concept. The Pencil always writes.
      current.tap = on.canvas && !isPen ? e : null;
      if (on.canvas && kit.tool === 'eraser') ideas?.eraseStart();
      sample(e);
      update();
    }
    function follow(e) {
      if (!current || e.pointerId !== current.id || e.timeStamp < current.start) return;
      e.stopImmediatePropagation();
      current.event = e; // where a finger is now, should the map need to take it over
      const tap = current.tap;
      if (tap && (e.timeStamp - current.start > 500 || Math.hypot(e.clientX - tap.clientX, e.clientY - tap.clientY) > (tap.pointerType === 'touch' ? 12 : 4))) current.tap = null;
      const lifted = e.type === 'pointermove' && !e.buttons && !e.pressure; // the lift itself went missing
      if (palm(e)) return finish(true);
      if (!lifted && e.type !== 'pointercancel') sample(e);
      // A finger the system takes back was not a note; Pencil ink already on the glass is kept.
      // A tap on a concept opens it and leaves no dot behind; the eraser still takes ink that was under it.
      if (e.type === 'pointerup' && current.tap && !current.removed.size && !ideas?.erased && (ideas?.tap(current.tap) || world.pick(current.tap))) return finish(true);
      if (lifted || e.type !== 'pointermove') finish(e.type === 'pointercancel' && current.type !== 'pen');
    }
    // Safari's Scribble, callouts and scrolling would otherwise claim the Pencil.
    function stylus(e) {
      if (e.cancelable && surface(e.target) && [...e.changedTouches].some(t => t.touchType === 'stylus')) e.preventDefault();
    }
    let listening;
    function listen() {
      listening = new AbortController();
      const signal = listening.signal, capture = { capture: true, signal };
      document.addEventListener('pointerdown', down, capture);
      // Runs after the map has taken a big contact, so lifting a resting palm never selects a concept.
      stage.addEventListener('pointerdown', e => { if (e.target === canvas && palm(e)) world.hush(); }, { signal });
      document.addEventListener('click', e => {
        if (quiet && performance.now() < quiet.until && quiet.view.contains(e.target) && e.detail) swallow(e);
      }, capture);
      for (const type of ['pointermove', 'pointerup', 'pointercancel']) document.addEventListener(type, follow, capture);
      for (const type of ['touchstart', 'touchmove']) document.addEventListener(type, stylus, { passive: false, signal });
      document.addEventListener('contextmenu', e => { if (surface(e.target)) e.preventDefault(); }, capture);
      stage.addEventListener('wheel', e => { if (current) swallow(e); }, { capture: true, passive: false, signal });
      for (const type of ['blur', 'pagehide']) window.addEventListener(type, () => finish(false), { signal });
      document.addEventListener('visibilitychange', () => { if (document.hidden) finish(false); }, { signal });
      document.addEventListener('pointerdown', e => {
        if (!kit.pop.hidden && !kit.pop.contains(e.target)) kit.closePop();
        if (!parts.options.hidden && !parts.options.contains(e.target) && !parts.more.contains(e.target)) parts.options.hidden = true;
      }, capture);
      document.addEventListener('keydown', e => {
        if (e.target.matches('input, textarea') || e.target.closest('dialog')) return;
        const z = (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z';
        if (e.key !== 'Escape' && !z) return;
        swallow(e);
        if (e.key === 'Escape') stop();
        else if (!current) e.shiftKey ? historyStep(redo, undo, false) : historyStep(undo, redo, true);
      }, capture);
    }

    function build() {
      // In the workspace, not the map, so it stays reachable over the sheet and its diagrams.
      bar = element('div', '', workspace, 'ink-map-bar ink-ui');
      bar.setAttribute('role', 'group');
      bar.setAttribute('aria-label', 'Annotate');
      const options = element('div', '', bar, 'ink-options glass');
      options.hidden = true;
      const label = element('label', 'Draw with finger', options);
      const finger = document.createElement('input');
      finger.type = 'checkbox';
      finger.setAttribute('role', 'switch');
      label.append(finger);
      finger.onchange = () => update();
      element('small', 'Leave off for Apple Pencil: fingers scroll, pan and pinch. A mouse drag always draws; a click on a concept opens it.', options);
      const file = element('input', '', options);
      file.hidden = true;
      file.type = 'file';
      file.accept = '.json,application/json';
      const backup = button('', async () => {
        options.hidden = true;
        ideas?.commit();
        try { download(await read(), ideas?.data()); }
        catch { download(strokes, ideas?.data()); say('Storage unavailable. Only the map notes were exported.'); }
      }, options);
      const restore = button('', () => file.click(), options);
      const clear = button('', () => {
        options.hidden = true;
        clearMenu();
      }, options, 'ink-danger');
      icon(backup, 'export', 'Export all annotations');
      icon(restore, 'import', 'Import and merge…');
      icon(clear, 'trash', 'Clear ink…');
      file.onchange = async () => {
        const source = file.files[0];
        if (!source) return;
        file.value = '';
        options.hidden = true;
        try {
          const data = JSON.parse(await source.text());
          const count = await merge(data);
          const added = data.ideas && ideas ? ideas.merge(data.ideas) : 0;
          await reload();
          refreshAll();
          say(count + (count === 1 ? ' stroke' : ' strokes') + (added ? ` and ${added} idea items` : '') + ' added.');
        } catch { say('Couldn’t import. Check the backup file and available storage.'); }
      };
      const status = element('div', '', bar, 'ink-status glass');
      status.setAttribute('role', 'status');
      kit = inkDock(bar, helpers, {
        beforePop: () => { options.hidden = true; }, clear: clearMenu,
        ideas, change: () => { if (inkVisible !== kit.visible) { inkVisible = kit.visible; layers().forEach(layer => show(layer, targets.get(layer))); } update(); },
        undo: () => historyStep(undo, redo, true), redo: () => historyStep(redo, undo, false)
      });
      // Options close the tool row, and their menu opens from that end.
      const more = button('', () => { kit.closePop(); options.hidden = !options.hidden; }, kit.tools, 'ink-more');
      icon(more, 'Ink options', 'More', 'Ink options');
      kit.dock.append(options);
      parts = { options, finger, backup, restore, clear, status, more };
      if (ideas) {
        Object.assign(ideas, { say, finger: () => finger.checked, onChange: (before, after) => { if (before !== null) commit([], [], { before, after }); update(); } });
        window.AtlasMyMapTools.attach(ideas, { element, button, workspace, row: kit.ideaRow, pop: kit.pop, openPop: kit.openPop, closePop: kit.closePop, say, refresh: update });
      }
    }
    async function clearSome(pick, withIdeas) {
      kit.closePop();
      ideas?.commit();
      try {
        const gone = (await read()).filter(pick);
        kit.visible = true;
        commit([], gone, withIdeas && ideas?.clear());
        update();
      } catch { say('Couldn’t read your ink. Check device storage.'); }
    }
    function clearMenu() {
      kit.openPop('Clear ink');
      if (ideas?.own) {
        element('strong', 'Clear this map', kit.pop);
        element('p', 'You can undo this until you reload the page.', kit.pop);
        const wipe = button('Every idea and link on it', () => { kit.closePop(); ideas.commit(); ideas.clearOwn(); }, kit.pop, 'ink-danger');
        wipe.disabled = !ideas.count || ideas.testing;
        button('Cancel', kit.closePop, kit.pop);
        return;
      }
      element('strong', 'Clear ink', kit.pop);
      element('p', 'You can undo this until you reload the page.', kit.pop);
      const shown = new Set(layers().filter(layer => layer.getClientRects().length).map(layer => targets.get(layer).target.id));
      const map = button('Map notes', () => clearSome(s => s.target.kind === 'map'), kit.pop, 'ink-danger');
      const here = button('Diagrams on screen', () => clearSome(s => s.target.kind === 'diagram' && shown.has(s.target.id)), kit.pop, 'ink-danger');
      const own = ideas && button('My ideas and links', () => clearSome(() => false, true), kit.pop, 'ink-danger');
      if (own) own.disabled = !ideas.count;
      const all = button('Everything on this device', () => clearSome(() => true, true), kit.pop, 'ink-danger');
      map.disabled = !strokes.length || failed;
      here.disabled = !shown.size || failed;
      all.disabled = failed;
      button('Cancel', kit.closePop, kit.pop);
    }
    function setWriting(on) {
      writing = on;
      document.body.classList.toggle('noting', on);
      refreshAll();
    }
    // The pen button turns into Done where it stands.
    function mark(on) {
      launch.forEach(btn => {
        btn.classList.toggle('writing', on);
        btn.title = on ? 'Done' : 'Annotate';
        btn.setAttribute('aria-label', btn.title);
        if (!on) btn.disabled = false;
      });
    }
    function start() {
      if (active) return;
      active = true;
      if (!bar) build();
      bar.hidden = false;
      kit.visible = inkVisible = true;
      mark(true);
      setWriting(true);
      kit.renderPalette();
      say(firstNotice('tgeo.note-hint', 'localStorage') ? 'Pencil writes on the map and diagrams. Fingers move them.' : '');
      listen();
      update();
      if (!loaded) reload().catch(() => say('Device storage unavailable. Writing is off to protect your ink.'));
      navigator.storage?.persist?.().then(kept => {
        if (!kept && firstNotice('tgeo.storage-warning', 'sessionStorage'))
          say('Storage isn’t persistent. Safari may clear your notes. Export a backup in •••.');
      }, () => {});
    }
    function stop() {
      if (!active) return;
      finish(current?.type !== 'pen');
      ideas?.commit();
      active = false;
      listening.abort();
      bar.hidden = true;
      mark(false);
      setWriting(false);
      document.body.classList.remove('idea-tool');
      ideas?.setTool(null);
      paint(true);
    }
    world.on('frame', () => paint());
    reload().catch(() => {});
    return mapNotes = { start, stop, reload, toggle: () => active ? stop() : start() };
  }

  const styles = document.createElement('link');
  styles.rel = 'stylesheet';
  styles.href = 'annotations.css';
  document.head.append(styles);
  function attach(fig, d) {
    const target = { kind: 'diagram', id: d.id };
    const layer = group(fig.querySelector('.zoom-view > svg'), 'ink-overlay');
    targets.set(layer, { target, frame: paperFrame(layer.ownerSVGElement) });
    refresh(layer).catch(() => {});
  }
  window.AtlasAnnotations = { attach, map, read, merge, version };
})();
