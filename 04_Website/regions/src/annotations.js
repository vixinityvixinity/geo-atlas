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
  function download(strokes) {
    const file = new Blob([JSON.stringify({ version, strokes })], { type: 'application/json' });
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
  function paperFrame(svg, editor = false) {
    const { x, y, width, height } = svg.viewBox.baseVal;
    const pad = Math.min(width, height) * .04;
    let framed, count;
    return strokes => {
      // Resizing the reader changes the viewport every frame, not the ink.
      // Drawing appends, while erasing and history replace the array.
      if (framed === strokes && count === strokes.length) return;
      framed = strokes;
      count = strokes.length;
      let mx = editor ? pad : 0, my = mx;
      for (const s of strokes) {
        const gap = s.width + pad / 4;
        for (const [px, py] of s.points) {
          mx = Math.max(mx, x - px + gap, px - x - width + gap);
          my = Math.max(my, y - py + gap, py - y - height + gap);
        }
      }
      if (!editor) {
        // Preserve the aspect ratio of inline and floating diagram slots.
        const extra = Math.max(mx / width, my / height);
        mx = width * extra;
        my = height * extra;
      }
      svg.setAttribute('viewBox', [x-mx, y-my, width+2*mx, height+2*my].join(' '));
    };
  }

  // Every instance (including an inline figure moved to a floating card) reads
  // by diagram ID. Repaint open copies after closing or importing a backup.
  const targets = new WeakMap();
  const hidden = new Set();
  const order = (a, b) => a.createdAt - b.createdAt || a.id.localeCompare(b.id);
  async function refresh(layer) {
    const entry = targets.get(layer);
    if (!entry) return;
    const { target, frame } = entry;
    const strokes = await read(target);
    frame(hidden.has(target.id) ? [] : strokes);
    render(layer, strokes.sort(order));
    layer.style.display = hidden.has(target.id) ? 'none' : '';
  }
  function refreshAll() {
    document.querySelectorAll('.ink-overlay').forEach(layer => refresh(layer).catch(() => {}));
  }

  const icons = {
    Pen: 'M4 20l5-1L20 8a2 2 0 0 0 0-3l-1-1a2 2 0 0 0-3 0L5 15z M13 7l4 4M5 15l4 4',
    Highlighter: 'M9 17l-3-3 10-11 5 5-10 10z M8 12l5 5M7 15l-4 5h5l2-3M13 21h8',
    'Stroke eraser': 'M10 20H8l-5-5a2 2 0 0 1 0-3l9-9a2 2 0 0 1 3 0l6 6-11 11h11M7 8l9 9',
    Undo: 'M9 5l-6 6 6 6 M4 11h10q7 0 7 8',
    Redo: 'M15 5l6 6-6 6 M20 11H10q-7 0-7 8',
    'Hide ink': 'M2 12Q12-3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
    'Show ink': 'M3 3l18 18 M2 12q2-3 4-4M10 5q7-1 12 7l-3 4 M2 12q5 8 13 6',
    'Ink options': 'M5 12h.1 M12 12h.1 M19 12h.1',
    book: 'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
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

  // Animate the figure's container, leaving the ink and zoom transform alone.
  function thumbnailSpring(dialog, fig, origin, id, spring) {
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    let value = 0, speed = 0, target, frame, last, dx, dy, scale;
    function settle() {
      cancelAnimationFrame(frame);
      frame = speed = 0;
      value = target;
      if (!target) dialog.close();
      fig.style.transform = '';
      dialog.style.removeProperty('--reveal');
    }
    function paint() {
      const t = 1 - value;
      fig.style.transform = 'translate(' + dx*t + 'px,' + dy*t + 'px) scale(' + (value + scale*t) + ')';
      dialog.style.setProperty('--reveal', value);
    }
    function tick(now) {
      [value, speed] = spring(value, speed, target, Math.max(0, now - last) / 1000, 24);
      last = now;
      if (Math.abs(value - target) < .001 && Math.abs(speed) < .025) return settle();
      paint();
      frame = requestAnimationFrame(tick);
    }
    function move(to) {
      target = to;
      if (reduced.matches) return settle();
      if (frame) return; // Retarget in flight, carrying the current velocity.
      // Rotation can replace the original thumbnail with a new one in the sheet.
      const thumb = origin.matches('.thumb-svg') && origin.isConnected ? origin :
        document.querySelector('[data-diagram="' + CSS.escape(id) + '"] .thumb-svg') || origin;
      if (!to && thumb.closest('.diagram-thumb')) thumb.scrollIntoView({ block: 'nearest' });
      const r = thumb.getBoundingClientRect(), bounds = dialog.getBoundingClientRect();
      if (!r.width || !r.height) return settle();
      const k = dialog.offsetWidth / bounds.width;
      dx = (r.left + r.width/2 - bounds.left)*k - fig.offsetLeft - fig.offsetWidth/2;
      dy = (r.top + r.height/2 - bounds.top)*k - fig.offsetTop - fig.offsetHeight/2;
      scale = k * Math.min(r.width/fig.offsetWidth, r.height/fig.offsetHeight);
      last = performance.now();
      paint();
      frame = requestAnimationFrame(tick);
    }
    dialog.addEventListener('pointerdown', e => {
      if (!frame) return;
      if (!target) {
        e.stopImmediatePropagation();
        e.preventDefault();
        move(1);
      } else if (fig.contains(e.target)) settle(); // Stable coordinates before pen down.
    }, true);
    return move;
  }

  // The rail stays reachable when folded. Its travel follows the available
  // editor space, including when Safari has already magnified the page.
  function readerPanel(workspace, options, conceptId, helpers, dismiss) {
    const { element, button, spring, sample, velocity, showInkText } = helpers;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    // Touch can omit the synthetic click after a swipe. Handle physical taps
    // at release, keeping click activation for keyboards and assistive input.
    const grip = button('Text', e => { if (e.detail === 0) toggle(!open); }, workspace, 'ink-grip');
    const reader = element('aside', '', workspace, 'ink-reader');
    reader.id = 'ink-reader';
    reader.setAttribute('aria-label', 'Concept text');
    const bar = element('div', '', reader, 'ink-reader-bar');
    const title = element('h2', 'Concept text', bar);
    const close = button('×', () => toggle(false), bar);
    close.setAttribute('aria-label', 'Close concept text');
    const body = element('div', '', reader, 'ink-reading');
    body.tabIndex = 0;
    const menu = button('', () => toggle(!open), options);
    for (const btn of [menu, grip]) btn.setAttribute('aria-controls', reader.id);
    let open = false, vertical, length, min, max, grab;
    let size = 0, speed = 0, target = 0, frame = 0, last = 0;
    const preferred = { bottom: .34, side: .31 };
    const axis = () => vertical ? 'bottom' : 'side';
    const limit = n => Math.max(min, Math.min(max, n));
    function show(value) {
      open = value;
      for (const btn of [menu, grip]) btn.setAttribute('aria-expanded', String(value));
      icon(menu, 'book', value ? 'Hide concept text' : 'Show concept text');
      grip.setAttribute('aria-label', value ? 'Collapse concept text' : 'Open concept text');
      reader.inert = !value;
      if (value && !body.hasChildNodes())
        showInkText(conceptId, title, body).catch(() => { body.textContent = 'Couldn’t load the concept text.'; });
    }
    function paint() {
      reader.hidden = size <= 0;
      reader.style.flexBasis = Math.max(0, Math.min(max, size)) + 'px';
    }
    function stop() {
      cancelAnimationFrame(frame);
      frame = last = speed = 0;
    }
    function tick(now) {
      [size, speed] = spring(size, speed, target, last ? Math.min(.05, (now-last)/1000) : 1/60, 22);
      last = now;
      if (reduced.matches || (Math.abs(size-target) < .3 && Math.abs(speed) < 5)) {
        stop();
        size = target;
      } else frame = requestAnimationFrame(tick);
      paint();
    }
    function toggle(value, next = preferred[axis()] * length) {
      if (!length) { measure(); next = preferred[axis()] * length; }
      dismiss();
      show(value);
      target = value ? limit(next) : 0;
      if (!frame) tick(performance.now());
      if (!value || reader.contains(document.activeElement) || options.contains(document.activeElement))
        grip.focus({ preventScroll: true });
    }
    function measure() {
      const column = getComputedStyle(workspace).flexDirection === 'column';
      const extent = column ? workspace.clientHeight : workspace.clientWidth;
      if (vertical === column && length === extent) return;
      stop();
      grab = null;
      vertical = column;
      length = extent;
      max = length * (vertical ? .70 : .56);
      min = Math.min(max, vertical ? 130 : 240);
      size = target = open ? limit(preferred[axis()] * length) : 0;
      paint();
    }
    function position(e) { return vertical ? e.clientY : e.clientX; }
    function start(e) {
      if (grab || e.button !== 0 || e.target.closest('.ink-reader-bar button')) return;
      measure();
      stop();
      e.currentTarget.setPointerCapture(e.pointerId);
      grab = { id: e.pointerId, start: position(e), size, open, moved: false, samples: [],
        scale: length / workspace.getBoundingClientRect()[vertical ? 'height' : 'width'] };
      sample(grab.samples, 0, size, e.timeStamp);
    }
    function drag(e) {
      if (!grab || grab.id !== e.pointerId) return;
      const delta = (grab.start - position(e)) * grab.scale;
      if (!grab.moved && Math.abs(delta) < 4) return;
      grab.moved = true;
      if (!open) show(true);
      size = Math.max(0, Math.min(max, grab.size + delta));
      sample(grab.samples, 0, size, e.timeStamp);
      paint();
    }
    function release(e) {
      if (!grab || grab.id !== e.pointerId) return;
      const g = grab;
      grab = null;
      if (e.type !== 'pointerup') return toggle(g.open);
      if (!g.moved) return toggle(e.currentTarget === grip ? !g.open : g.open);
      speed = Math.max(-1800, Math.min(1800, velocity(g.samples, e.timeStamp).y));
      const projected = size + speed * .14;
      const expand = projected > min * .55 && !(speed < -800 && size < g.size);
      if (expand) preferred[axis()] = limit(projected) / length;
      toggle(expand);
    }
    for (const handle of [grip, bar]) {
      handle.addEventListener('pointerdown', start);
      handle.addEventListener('pointermove', drag);
      for (const name of ['pointerup', 'pointercancel', 'lostpointercapture']) handle.addEventListener(name, release);
    }
    grip.addEventListener('keydown', e => {
      const delta = vertical ? { ArrowUp: 40, ArrowDown: -40 } : { ArrowLeft: 40, ArrowRight: -40 };
      if (!delta[e.key]) return;
      e.preventDefault();
      preferred[axis()] = limit(target + delta[e.key]) / length;
      toggle(target + delta[e.key] > 0);
    });
    show(false);
    reader.hidden = true;
    const observer = new ResizeObserver(measure);
    observer.observe(workspace);
    return { collapse() { if (open) { toggle(false); return true; } return false; },
      settle() {
        if (grab) return false;
        if (frame) { stop(); size = target; paint(); }
        return true;
      },
      lock(active) { grip.disabled = active; bar.inert = active; },
      disconnect() { stop(); observer.disconnect(); } };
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
    for (const [value, name] of [['pen', 'Pen'], ['highlighter', 'Highlighter'], ['eraser', 'Stroke eraser']]) {
      const btn = button('', () => {
        if (state.tool === 'eraser' && value === 'eraser') return hooks.clear();
        state.tool = value;
        state.visible = true;
        if (value !== 'eraser') {
          brushTool = value;
          state.color = presets[value].selected;
          renderPalette();
        }
        hooks.change();
      }, brushes);
      icon(btn, name, value === 'eraser' ? 'Eraser' : name, name);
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

  function editor(d, origin, helpers, conceptId) {
    const { element, button, zoomable, spring } = helpers;
    const target = { kind: 'diagram', id: d.id };
    const dialog = element('dialog', '', document.body, 'ink-editor ink-ui');
    dialog.setAttribute('aria-label', 'Annotate diagram');
    dialog.addEventListener('keydown', e => e.stopPropagation());
    const head = element('header', '', dialog);
    const heading = element('strong', d.title, head);
    const workspace = element('div', '', dialog, 'ink-workspace');
    const fig = element('div', '', workspace, 'diagram');
    fig.innerHTML = d.svg;
    const svg = fig.querySelector('svg');
    const frame = paperFrame(svg, true);
    svg.querySelectorAll('[tabindex]').forEach(el => el.removeAttribute('tabindex'));
    const layer = group(svg, 'ink-drawing');
    const disconnect = zoomable(fig, { direct: true, dblTap: false });
    const view = fig.querySelector('.zoom-view');
    const zoom = view.querySelector('.zoom-ctl');
    head.append(zoom);
    // The browser's visual viewport can already be zoomed when Annotate opens.
    // Keep dialog controls inside it without changing the reader's page zoom.
    const viewport = window.visualViewport;
    function fitViewport() {
      if (!viewport) return;
      const scale = Math.max(1, viewport.scale || 1);
      Object.assign(dialog.style, {
        left: viewport.offsetLeft + 'px', top: viewport.offsetTop + 'px',
        width: viewport.width * scale + 'px', height: viewport.height * scale + 'px',
        transform: scale === 1 ? 'none' : 'scale(' + 1 / scale + ')'
      });
    }
    viewport?.addEventListener('resize', fitViewport);
    viewport?.addEventListener('scroll', fitViewport);
    fitViewport();
    // iPad Safari may dispatch a page gesture before the second pointer move.
    // Cancel native magnification only inside the modal. Pointer Events still
    // drive the same zoom controller as the +/- buttons.
    function localGesture(e) {
      if (e.cancelable && (!e.touches || e.touches.length > 1)) e.preventDefault();
    }
    for (const name of ['gesturestart', 'gesturechange', 'gestureend', 'touchstart', 'touchmove'])
      dialog.addEventListener(name, localGesture, { passive: false, capture: true });
    function releaseInput() {
      if (current) finish(current.type !== 'pen');
      touches.clear();
      view._zoom.release();
    }
    button('Fit', () => { releaseInput(); frame(strokes); view._zoom.reset(); }, head, 'ink-fit');
    const more = button('', () => toggleOptions(options.hidden), head, 'ink-more');
    icon(more, 'Ink options');
    const done = button('Done', () => { releaseInput(); transition(0); }, head, 'ink-done');
    const options = element('div', '', dialog, 'ink-options glass');
    options.id = 'ink-options';
    more.setAttribute('aria-controls', options.id);
    function toggleOptions(open) {
      if (open) closePop();
      options.hidden = !open;
      more.setAttribute('aria-expanded', String(open));
    }
    toggleOptions(false);
    const reader = readerPanel(workspace, options, conceptId, helpers, () => toggleOptions(false));
    dialog.addEventListener('pointerdown', e => {
      if (!options.hidden && !options.contains(e.target) && !more.contains(e.target) && !view.contains(e.target))
        toggleOptions(false);
    }, true);
    const label = element('label', 'Draw with finger or mouse', options);
    const finger = document.createElement('input');
    finger.type = 'checkbox';
    finger.setAttribute('role', 'switch');
    label.append(finger);
    element('small', 'Leave off for Apple Pencil. One finger pans when zoomed. Pinch with two fingers.', options);
    const file = element('input', '', options);
    file.hidden = true;
    file.type = 'file';
    file.accept = '.json,application/json';
    const backup = button('', exportAll, options);
    const restore = button('', () => file.click(), options);
    icon(backup, 'export', 'Export all annotations');
    icon(restore, 'import', 'Import and merge…');
    const clear = button('', clearMenu, options, 'ink-danger');
    icon(clear, 'trash', 'Clear ink…');
    file.onchange = importFile;
    const status = element('div', '', dialog, 'ink-status');
    status.setAttribute('role', 'status');
    const warning = element('div', '', dialog, 'ink-warning');
    warning.setAttribute('role', 'alert');
    const kit = inkDock(dialog, helpers, {
      beforePop: () => toggleOptions(false), change: () => update(), clear: () => clearMenu(),
      undo: () => historyStep(undo, redo, true), redo: () => historyStep(redo, undo, false)
    });
    const { pop, tools, openPop, closePop } = kit;
    kit.visible = !hidden.has(target.id);
    dialog.addEventListener('pointerdown', e => {
      if (!pop.hidden && !pop.contains(e.target)) closePop();
    }, true);
    let strokes = [], nodes = new Map(), current, loaded = false, importing = false, failed = false;
    let undo = [], redo = [];
    function update() {
      kit.visible ? hidden.delete(target.id) : hidden.add(target.id);
      layer.style.display = kit.visible ? '' : 'none';
      kit.paint(undo, redo);
      tools.inert = !loaded || importing || !!current;
      reader.lock(!!current);
      more.disabled = importing || !!current;
      done.disabled = importing;
      backup.disabled = restore.disabled = !loaded || importing;
      restore.disabled ||= failed;
      clear.disabled = !loaded || importing || failed;
    }
    function reload(records) {
      strokes = records.sort(order);
      if (!loaded || importing) frame(strokes);
      nodes = render(layer, strokes);
      loaded = true;
      update();
    }
    function save(add, remove) {
      // Clearing a backup confirmation must not shift the paper between letters.
      if (status.parentNode === head) {
        heading.hidden = false;
        status.textContent = '';
      }
      write(add, remove).catch(() => {
        failed = true;
        warning.textContent = 'Couldn’t save ink on this device. Export before closing.';
        update();
      });
    }
    function commit(add, remove) {
      if (!add.length && !remove.length) return;
      undo.push({ add, remove });
      redo = [];
      save(add, remove);
    }
    function historyStep(from, to, reverse) {
      const change = from.pop();
      if (!change) return;
      if (change.all) return deviceHistory(change, from, to, reverse);
      to.push(change);
      const { add, remove } = reverse ? { add: change.remove, remove: change.add } : change;
      // Imports rehydrate objects and can restore an erased stroke. Apply
      // history by ID so both the view and IndexedDB keep a single copy.
      const byId = new Map(strokes.map(s => [s.id, s]));
      for (const s of remove) byId.delete(s.id);
      const missing = add.filter(s => !byId.has(s.id));
      reload([...byId.values(), ...missing]);
      save(missing, remove);
    }
    function clearMenu() {
      openPop('Clear ink');
      element('strong', 'Clear ink', pop);
      const here = button('Clear this diagram', () => {
        closePop();
        kit.visible = true;
        commit([], strokes);
        reload([]);
      }, pop, 'ink-danger');
      here.disabled = !strokes.length || failed;
      const all = button('All diagrams on this device…', () => {
        openPop('Confirm clear');
        element('strong', 'Clear all annotations?', pop);
        element('p', 'This removes ink from every diagram in this browser. Map notes stay. You can undo it until you close the editor.', pop);
        button('Clear all diagram ink', () => deviceHistory({}, null, undo, false), pop, 'ink-danger');
        button('Cancel', closePop, pop).focus({ preventScroll: true });
      }, pop);
      all.disabled = failed;
    }
    async function deviceHistory(change, from, to, reverse) {
      closePop();
      importing = true;
      update();
      try {
        if (!from) {
          // Snapshot and clear in the same transaction. Redo only removes
          // the IDs in that snapshot, leaving later imports alone.
          change.all = (await transaction('readwrite', store => {
            const snapshot = store.getAll();
            snapshot.onsuccess = () => {
              for (const s of snapshot.result) if (s.target.kind === 'diagram') store.delete(s.id);
            };
            return snapshot;
          })).filter(s => s.target.kind === 'diagram');
          redo = [];
        } else if (reverse) await merge({ version, strokes: change.all });
        else await write([], change.all);
        if (change.all.length) to.push(change);
        kit.visible = true;
        reload(await read(target));
      } catch {
        if (from && to.at(-1) !== change) from.push(change);
        warning.textContent = 'Couldn’t update all annotations. Check device storage.';
      } finally {
        importing = false;
        update();
      }
    }
    async function exportAll() {
      toggleOptions(false);
      try {
        const all = await read();
        download(failed ? all.filter(s => s.target.kind !== target.kind || s.target.id !== target.id).concat(strokes) : all);
      } catch {
        download(strokes);
        warning.textContent = 'Storage unavailable. Only this diagram was exported.';
      }
    }
    async function importFile() {
      const source = file.files[0];
      if (!source) return;
      file.value = '';
      toggleOptions(false);
      importing = true;
      update();
      try {
        const count = await merge(JSON.parse(await source.text()));
        reload(await read(target));
        head.prepend(status);
        heading.hidden = true;
        status.textContent = count + (count === 1 ? ' stroke added.' : ' strokes added.');
      } catch {
        heading.hidden = false;
        warning.before(status);
        status.textContent = 'Couldn’t import. Check the backup file and available storage.';
      }
      finally { importing = false; update(); }
    }

    dialog.addEventListener('cancel', e => {
      e.preventDefault();
      if (!pop.hidden) closePop();
      else if (current || importing || !options.hidden) toggleOptions(false);
      else if (!reader.collapse()) transition(0);
    });
    dialog.addEventListener('close', () => {
      penEvents.abort();
      releaseInput();
      viewport?.removeEventListener('resize', fitViewport);
      viewport?.removeEventListener('scroll', fitViewport);
      disconnect();
      reader.disconnect();
      resizePaper.disconnect();
      dialog.remove();
      refreshAll();
      mapReload?.(); // a backup imported here may hold map notes
    });
    dialog.showModal();
    kit.renderPalette();
    const resizePaper = new ResizeObserver(() => {
      if (loaded && !current && view._zoom.s === 1) frame(strokes);
    });
    resizePaper.observe(view);
    const transition = thumbnailSpring(dialog, fig, origin, d.id, spring);
    transition(1);
    update();
    status.textContent = 'Loading ink…';
    read(target).then(records => {
      status.textContent = firstNotice('tgeo.pencil-hint', 'localStorage') ? 'Pencil draws' : '';
      reload(records);
    }).catch(() => {
      warning.textContent = 'Device storage unavailable. Drawing is disabled to protect your ink.';
      status.textContent = '';
    });
    (async () => {
      try { if (await navigator.storage?.persist?.()) return; } catch {}
      if (dialog.open && !warning.textContent && firstNotice('tgeo.storage-warning', 'sessionStorage'))
        warning.textContent = 'Storage isn’t persistent. Safari may clear your ink. Export a backup in •••.';
    })();

    function sample(event) {
      const state = current;
      const { matrix, inverse } = state;
      const batch = event.getCoalescedEvents?.();
      for (const e of batch?.length ? [...batch, event] : [event]) {
        const { x, y } = new DOMPoint(e.clientX, e.clientY).matrixTransform(inverse);
        if (!Number.isFinite(x + y)) continue;
        // The visible margins use the same coordinates as the figure.
        const point = [x, y, e.pressure || state.last?.[2] || .5];
        if (e.pointerType === 'pen' && Number.isFinite(e.tiltX) && Number.isFinite(e.tiltY))
          point.push(e.tiltX, e.tiltY);
        if (state.last && x === state.last[0] && y === state.last[1]) continue;
        if (state.stroke) state.stroke.points.push(point);
        else {
          for (const s of strokes) {
            if (state.removed.has(s) || !hit(s, state.last || point, point, 9 / matrix.a)) continue;
            nodes.get(s.id).style.display = 'none';
            state.removed.add(s);
          }
        }
        state.last = point;
      }
      if (state.stroke?.points.length) {
        if (!state.paint) state.paint = brush(layer, state.stroke);
        else state.paint.draw();
      }
    }
    function finish(cancel) {
      const state = current;
      current = null;
      if (cancel) {
        state.paint?.g.remove();
        for (const s of state.removed) nodes.get(s.id).style.display = '';
      } else if (state.stroke?.points.length) {
        strokes.push(state.stroke);
        nodes.set(state.stroke.id, state.paint.g);
        commit([state.stroke], []);
      } else if (state.removed.size) {
        strokes = strokes.filter(s => !state.removed.has(s));
        for (const s of state.removed) { nodes.get(s.id).remove(); nodes.delete(s.id); }
        commit([], [...state.removed]);
      }
      update();
    }

    // Route touches through the existing zoom controller. In finger mode it
    // tracks the first down too, so a second finger can cancel ink and pinch.
    const touches = new Set();
    dialog.addEventListener('touchend', e => {
      if (!e.touches.length && !current) releaseInput();
    });
    const palm = e => e.pointerType === 'touch' && Math.max(e.width, e.height) > 42;
    view.addEventListener('pointerdown', e => {
      if (!options.hidden) { toggleOptions(false); e.stopImmediatePropagation(); return; }
      if (!reader.settle()) { e.stopImmediatePropagation(); return; }
      const pen = e.pointerType === 'pen', touch = e.pointerType === 'touch';
      if (e.button !== 0 || (current?.type === 'pen' && !pen)) { e.stopImmediatePropagation(); return; }
      // A new tip contact is definitive even if the previous lift never
      // reached the view. Never join two letters, even with a reused ID.
      if (pen && current) finish(current.type !== 'pen');
      try { view.setPointerCapture(e.pointerId); } catch {}
      if (touch) touches.add(e.pointerId);
      if (current?.type === 'touch' && touches.size > 1) finish(true);
      if (palm(e)) return; // contact size may also describe a thumb in a pinch
      if (!loaded || importing || !kit.visible || current || (!pen && (!finger.checked || touches.size > 1 || !e.isPrimary))) return;
      if (!pen && !touch && e.pointerType !== 'mouse') return;
      const matrix = svg.getScreenCTM();
      if (!matrix) return;
      if (!touch) e.stopImmediatePropagation();
      e.preventDefault();
      current = { id: e.pointerId, type: e.pointerType, start: e.timeStamp, matrix, inverse: matrix.inverse(), removed: new Set() };
      if (kit.tool !== 'eraser') current.stroke = {
        version, target, id: uuid(), createdAt: Date.now(), tool: kit.tool, color: kit.color,
        width: (kit.tool === 'pen' ? 3 : 18) / (matrix.a * Math.max(1, viewport?.scale || 1)), points: []
      };
      update();
      sample(e);
    }, true);
    // Capture can be lost while the tip is still touching the glass. Follow
    // pen events across the document until actual lift, cancellation or hover.
    // Touch and mouse retain the view's existing gesture/capture lifecycle.
    const penEvents = new AbortController();
    function followPen(e) {
      if (current?.type !== 'pen' || e.pointerId !== current.id || e.timeStamp < current.start) return;
      const hover = e.type === 'pointermove' && !e.buttons && !e.pressure;
      if (!hover && e.type !== 'pointercancel') sample(e);
      if (hover || e.type !== 'pointermove') finish(false);
    }
    for (const type of ['pointermove', 'pointerup', 'pointercancel'])
      document.addEventListener(type, followPen, { capture: true, signal: penEvents.signal });
    for (const type of ['blur', 'pagehide'])
      window.addEventListener(type, releaseInput, { signal: penEvents.signal });
    view.addEventListener('pointermove', e => {
      if (!current) return;
      e.stopImmediatePropagation();
      if (current.type === 'pen' || current.id !== e.pointerId) return;
      if (palm(e)) finish(true);
      else sample(e);
    }, true);
    function end(e) {
      touches.delete(e.pointerId);
      if (current?.type === 'pen' || e.pointerId !== current?.id) return;
      if (e.type === 'pointerup') sample(e);
      finish(e.type !== 'pointerup' || palm(e));
    }
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) view.addEventListener(type, end, true);
    view.addEventListener('contextmenu', e => e.preventDefault());
    view.addEventListener('wheel', e => { if (current) e.stopImmediatePropagation(); }, true);
  }

  // Notes on the map. Points are kept in map units, measured from the concept the note was written beside, so
  // a note pans and zooms with the map and follows that concept if a later build moves it.
  let mapReload, mapNotes;
  function map(helpers) {
    if (mapNotes) return mapNotes;
    const { element, button, world, canvas, launch } = helpers;
    const target = { kind: 'map', id: 'atlas' };
    const stage = canvas.parentElement, S = world.state;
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
      const show = strokes.length && (!kit || kit.visible);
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
        parts.done.disabled = parts.more.disabled = !!current;
        parts.backup.disabled = !loaded;
        parts.restore.disabled = parts.clear.disabled = !loaded || failed;
      }
      paint(true);
    }
    function save(add, remove) {
      write(add, remove).catch(() => {
        failed = true;
        say('Couldn’t save notes on this device. Export before closing.');
        update();
      });
    }
    function say(text) { if (parts) parts.status.textContent = text; }
    function commit(add, remove) {
      if (!add.length && !remove.length) return;
      undo.push({ add, remove });
      redo = [];
      save(add, remove);
    }
    function historyStep(from, to, reverse) {
      const change = from.pop();
      if (!change) return;
      to.push(change);
      const { add, remove } = reverse ? { add: change.remove, remove: change.add } : change;
      const byId = new Map(strokes.map(s => [s.id, s]));
      for (const s of remove) byId.delete(s.id);
      const missing = add.filter(s => !byId.has(s.id));
      strokes = [...byId.values(), ...missing].sort(order);
      update();
      save(missing, remove);
    }
    async function reload() {
      strokes = (await read(target)).sort(order);
      loaded = true;
      update();
    }
    mapReload = () => { if (loaded) reload().catch(() => {}); };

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
      const state = current;
      const batch = event.getCoalescedEvents?.();
      for (const e of batch?.length ? [...batch, event] : [event]) {
        const at = point(e), [ox, oy] = state.stroke ? state.origin : [0, 0];
        const next = [at.x - ox, at.y - oy, e.pressure || state.last?.[2] || .5];
        if (!Number.isFinite(next[0] + next[1])) continue;
        if (e.pointerType === 'pen' && Number.isFinite(e.tiltX) && Number.isFinite(e.tiltY)) next.push(e.tiltX, e.tiltY);
        if (state.last && next[0] === state.last[0] && next[1] === state.last[1]) continue;
        if (state.stroke) state.stroke.points.push(next);
        else for (const s of strokes) {
          if (state.removed.has(s)) continue;
          const [ax, ay] = originOf(s), tolerance = 9 / at.z, b = shape(s);
          const a = state.last || next, x = next[0] - ax, y = next[1] - ay, px = a[0] - ax, py = a[1] - ay;
          if (Math.max(x, px) < b.x0 - tolerance || Math.min(x, px) > b.x1 + tolerance ||
              Math.max(y, py) < b.y0 - tolerance || Math.min(y, py) > b.y1 + tolerance) continue;
          if (hit(s, [px, py], [x, y], tolerance)) state.removed.add(s);
        }
        state.last = next;
      }
      paint(true);
    }
    function finish(cancel) {
      const state = current;
      if (!state) return;
      current = null;
      if (cancel) {
        if (state.stroke) strokes = strokes.filter(s => s !== state.stroke);
      } else if (state.stroke) commit([state.stroke], []);
      else if (state.removed.size) {
        strokes = strokes.filter(s => !state.removed.has(s));
        commit([], [...state.removed]);
      }
      update();
    }
    const palm = e => e.pointerType === 'touch' && Math.max(e.width, e.height) > 42;
    const swallow = e => { e.stopImmediatePropagation(); if (e.cancelable) e.preventDefault(); };
    // Capture on the stage runs before the map's own listeners, so a stroke never pans or selects.
    function down(e) {
      if (e.target !== canvas) return;
      const isPen = e.pointerType === 'pen', touch = e.pointerType === 'touch';
      // A new tip contact is definitive even if the previous lift never arrived.
      if (isPen && current) finish(current.type !== 'pen');
      if (current?.type === 'pen') return swallow(e); // a resting hand
      if (current?.type === 'touch' && touch) {
        if (e.isPrimary) finish(false); // the earlier finger's lift went missing
        else { world.adopt(current.event); finish(true); return; } // second finger: pinch instead
      }
      if (current) return swallow(e);
      // iPad fingers can be as wide as a palm, so a big contact still reaches the map: it pans and pinches.
      if (palm(e)) return;
      if (e.button !== 0 || (touch && (!parts.finger.checked || !e.isPrimary))) return;
      swallow(e);
      parts.options.hidden = true;
      kit.closePop();
      if (!loaded || !kit.visible || !helpers.model()) return;
      if (!failed) say(''); // hints make way once writing starts
      world.grab();
      try { canvas.setPointerCapture(e.pointerId); } catch {}
      current = { id: e.pointerId, type: e.pointerType, start: e.timeStamp, removed: new Set(), event: e };
      if (kit.tool !== 'eraser') {
        const at = point(e), anchor = anchorAt(at.x, at.y, at.z);
        current.origin = originOf({ anchor });
        current.stroke = {
          version, target, anchor, id: uuid(), createdAt: Date.now(), tool: kit.tool, color: kit.color,
          width: Math.min(1000, (kit.tool === 'pen' ? 3 : 18) / at.z), points: []
        };
        strokes.push(current.stroke);
      }
      sample(e);
      update();
    }
    function follow(e) {
      if (!current || e.pointerId !== current.id || e.timeStamp < current.start) return;
      e.stopImmediatePropagation();
      current.event = e; // where a finger is now, should the map need to take it over
      const lifted = e.type === 'pointermove' && !e.buttons && !e.pressure; // the lift itself went missing
      if (palm(e)) return finish(true);
      if (!lifted && e.type !== 'pointercancel') sample(e);
      // A finger the system takes back was not a note; Pencil ink already on the glass is kept.
      if (lifted || e.type !== 'pointermove') finish(e.type === 'pointercancel' && current.type !== 'pen');
    }
    // Safari's Scribble and callouts would otherwise claim the Pencil.
    function stylus(e) {
      if (e.cancelable && [...e.changedTouches].some(t => t.touchType === 'stylus')) e.preventDefault();
    }
    let listening;
    function listen() {
      listening = new AbortController();
      const signal = listening.signal, capture = { capture: true, signal };
      stage.addEventListener('pointerdown', down, capture);
      // Runs after the map has taken a big contact, so lifting a resting palm never selects a concept.
      stage.addEventListener('pointerdown', e => { if (e.target === canvas && palm(e)) world.hush(); }, { signal });
      for (const type of ['pointermove', 'pointerup', 'pointercancel']) document.addEventListener(type, follow, capture);
      for (const type of ['touchstart', 'touchmove']) canvas.addEventListener(type, stylus, { passive: false, signal });
      canvas.addEventListener('contextmenu', e => e.preventDefault(), { signal });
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
      bar = element('div', '', stage, 'ink-map-bar ink-ui');
      bar.setAttribute('role', 'group');
      bar.setAttribute('aria-label', 'Map notes');
      const options = element('div', '', bar, 'ink-options glass');
      options.hidden = true;
      const label = element('label', 'Draw with finger', options);
      const finger = document.createElement('input');
      finger.type = 'checkbox';
      finger.setAttribute('role', 'switch');
      label.append(finger);
      element('small', 'Leave off for Apple Pencil: fingers pan and pinch the map. A mouse always draws.', options);
      const file = element('input', '', options);
      file.hidden = true;
      file.type = 'file';
      file.accept = '.json,application/json';
      const backup = button('', async () => {
        options.hidden = true;
        try { download(await read()); }
        catch { download(strokes); say('Storage unavailable. Only the map notes were exported.'); }
      }, options);
      const restore = button('', () => file.click(), options);
      const clear = button('', () => {
        options.hidden = true;
        clearMenu();
      }, options, 'ink-danger');
      icon(backup, 'export', 'Export all annotations');
      icon(restore, 'import', 'Import and merge…');
      icon(clear, 'trash', 'Clear map notes…');
      file.onchange = async () => {
        const source = file.files[0];
        if (!source) return;
        file.value = '';
        options.hidden = true;
        try {
          const count = await merge(JSON.parse(await source.text()));
          await reload();
          refreshAll();
          say(count + (count === 1 ? ' stroke added.' : ' strokes added.'));
        } catch { say('Couldn’t import. Check the backup file and available storage.'); }
      };
      const status = element('div', '', bar, 'ink-status glass');
      status.setAttribute('role', 'status');
      const head = element('div', '', bar, 'ink-map-head glass');
      const more = button('', () => { kit.closePop(); options.hidden = !options.hidden; }, head, 'ink-more');
      icon(more, 'Ink options');
      const done = button('Done', () => stop(), head, 'ink-done');
      kit = inkDock(bar, helpers, {
        beforePop: () => { options.hidden = true; }, change: update, clear: clearMenu,
        undo: () => historyStep(undo, redo, true), redo: () => historyStep(redo, undo, false)
      });
      parts = { options, finger, backup, restore, clear, status, more, done };
    }
    function clearMenu() {
      kit.openPop('Clear map notes');
      element('strong', 'Clear every note on the map?', kit.pop);
      element('p', 'Diagram ink stays. You can undo this until you reload the page.', kit.pop);
      const all = button('Clear map notes', () => {
        kit.closePop();
        kit.visible = true;
        commit([], strokes);
        strokes = [];
        update();
      }, kit.pop, 'ink-danger');
      all.disabled = !strokes.length || failed;
      button('Cancel', kit.closePop, kit.pop);
    }
    function start() {
      if (active) return;
      active = true;
      if (!bar) build();
      bar.hidden = false;
      document.body.classList.add('noting');
      launch.hidden = true;
      kit.visible = true;
      kit.renderPalette();
      say(firstNotice('tgeo.note-hint', 'localStorage') ? 'Pencil writes. Fingers move the map.' : '');
      listen();
      update();
      if (!loaded) reload().catch(() => say('Device storage unavailable. Writing is off to protect your notes.'));
      navigator.storage?.persist?.().then(kept => {
        if (!kept && firstNotice('tgeo.storage-warning', 'sessionStorage'))
          say('Storage isn’t persistent. Safari may clear your notes. Export a backup in •••.');
      }, () => {});
    }
    function stop() {
      if (!active) return;
      finish(current?.type !== 'pen');
      active = false;
      listening.abort();
      bar.hidden = true;
      document.body.classList.remove('noting');
      launch.hidden = false;
      paint(true);
    }
    world.on('frame', () => paint());
    reload().catch(() => {});
    return mapNotes = { start, stop, reload };
  }

  const styles = document.createElement('link');
  styles.rel = 'stylesheet';
  styles.href = 'annotations.css';
  document.head.append(styles);
  function attach(fig, d, helpers) {
    const target = { kind: 'diagram', id: d.id };
    const layer = group(fig.querySelector('.zoom-view > svg'), 'ink-overlay');
    targets.set(layer, { target, frame: paperFrame(layer.ownerSVGElement) });
    const host = fig.closest('.pip') ? fig.querySelector('.zoom-ctl') : fig.querySelector('figcaption');
    const launch = helpers.button('Annotate', () => editor(d, fig.querySelector('.zoom-view'), helpers, fig.dataset.concept), host, 'ink-open');
    launch.parentElement.prepend(launch);
    refresh(layer).catch(() => { launch.title = 'Couldn’t read annotations on this device'; });
  }
  window.AtlasAnnotations = { attach, open: editor, map };
})();
