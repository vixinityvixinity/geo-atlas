// Device-private stroke records. The drawing surface supplies the target and its coordinate system.
// No dependency on atlas content, map state, or the currently selected concept.
(() => {
  'use strict';
  const version = 1;
  const colors = { Blue: '#0064dc', Red: '#dc283e', Yellow: '#ffbf00', Green: '#008855' };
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
  function write(add, remove) {
    return transaction('readwrite', store => {
      for (const stroke of add) store.put(stroke);
      for (const stroke of remove) store.delete(stroke.id);
    });
  }
  function valid(s) {
    return s?.version === version && typeof s.id === 'string' && /^[a-f0-9]{32}$/.test(s.id)
      && typeof s.target?.kind === 'string' && typeof s.target.id === 'string' && s.target.kind && s.target.id
      && Number.isSafeInteger(s.createdAt) && ['pen', 'highlighter'].includes(s.tool)
      && Object.values(colors).includes(s.color) && Number.isFinite(s.width) && s.width > 0 && s.width <= 1000
      && Array.isArray(s.points) && s.points.length && s.points.every(p =>
        Array.isArray(p) && (p.length === 3 || p.length === 5) && p.every(Number.isFinite)
        && Math.abs(p[0]) < 1e7 && Math.abs(p[1]) < 1e7 && p[2] >= 0 && p[2] <= 1
        && p.slice(3).every(n => Math.abs(n) <= 90));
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
        const p = s.points[index], [x, y] = p, r = radius(s, p);
        const prev = s.points[index - 1];
        if (prev) {
          const [a, b] = prev, len = Math.hypot(y - b, x - a) || 1;
          const u = (b - y) / len, v = (x - a) / len, k = radius(s, prev);
          d += 'M' + [a+u*k,b+v*k] + 'L' + [a-u*k,b-v*k,x-u*r,y-v*r,x+u*r,y+v*r] + 'Z';
        }
        d += 'M' + [x-r,y] + 'a' + [r,r,0,1,1,2*r,0] + 'a' + [r,r,0,1,1,-2*r,0] + 'Z';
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

  // Every instance (including an inline figure moved to a floating card) reads
  // by diagram ID. Repaint open copies after closing or importing a backup.
  const targets = new WeakMap();
  const hidden = new Set();
  const order = (a, b) => a.createdAt - b.createdAt || a.id.localeCompare(b.id);
  async function refresh(layer) {
    const target = targets.get(layer);
    if (!target) return;
    const strokes = await read(target);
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
    'Ink options': 'M5 12h.1 M12 12h.1 M19 12h.1'
  };
  function icon(btn, label) {
    btn.title = label;
    btn.setAttribute('aria-label', label);
    btn.innerHTML = '<svg aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="'
      + (label === 'Ink options' ? 4 : 1.8) + '" stroke-linejoin="round" stroke-linecap="round"><path d="' + icons[label] + '"/></svg>';
  }

  function editor(d, target, { element, button, zoomable }) {
    const dialog = element('dialog', '', document.body, 'ink-editor');
    dialog.setAttribute('aria-label', 'Annotate diagram');
    dialog.addEventListener('keydown', e => e.stopPropagation());
    const head = element('header', '', dialog);
    element('strong', d.title, head);
    const fig = element('div', '', dialog, 'diagram');
    fig.innerHTML = d.svg;
    const svg = fig.querySelector('svg'), box = svg.viewBox.baseVal;
    // Distinguish the drawable figure from the margins in a tall or wide view.
    const paper = document.createElementNS(svg.namespaceURI, 'rect');
    for (const key of ['x','y','width','height']) paper.setAttribute(key, box[key]);
    paper.setAttribute('fill', 'white');
    svg.prepend(paper);
    svg.querySelectorAll('[tabindex]').forEach(el => el.removeAttribute('tabindex'));
    const layer = group(svg, 'ink-drawing');
    const disconnect = zoomable(fig, { direct: true, dblTap: false });
    const view = fig.querySelector('.zoom-view');
    // A separate, bounded bitmap keeps Pencil updates off the artwork and
    // committed SVG paths. Only the active stroke is rasterized here.
    const live = element('canvas', '', view, 'ink-live');
    const ctx = live.getContext('2d');
    function prepareInk() {
      const scale = Math.min(devicePixelRatio, 2);
      live.width = Math.round(view.clientWidth * scale);
      live.height = Math.round(view.clientHeight * scale);
    }
    const sizing = new ResizeObserver(() => {
      releaseInput();
      prepareInk();
    });
    sizing.observe(view);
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
    button('Fit', () => { releaseInput(); view._zoom.reset(); }, zoom, 'ink-fit');
    const more = button('', () => toggleOptions(options.hidden), head);
    icon(more, 'Ink options');
    const done = button('Done', () => { releaseInput(); dialog.close(); }, head, 'ink-done');
    const options = element('div', '', dialog, 'ink-options glass');
    function toggleOptions(open) {
      options.hidden = !open;
      more.setAttribute('aria-expanded', String(open));
    }
    toggleOptions(false);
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
    const backup = button('Export all annotations', exportAll, options);
    const restore = button('Import and merge…', () => file.click(), options);
    file.onchange = importFile;
    const status = element('div', '', dialog, 'ink-status');
    status.setAttribute('role', 'status');
    const warning = element('div', '', dialog, 'ink-warning');
    warning.setAttribute('role', 'alert');
    const tools = element('div', '', dialog, 'ink-tools glass');
    tools.setAttribute('role', 'group');
    tools.setAttribute('aria-label', 'Drawing tools');
    const brushes = element('div', '', tools);
    const swatches = element('div', '', tools, 'ink-colors');
    const actions = element('div', '', tools);
    let tool = 'pen', color = colors.Blue, visible = !hidden.has(target.id);
    let strokes = [], nodes = new Map(), current, loaded = false, importing = false, failed = false;
    let undo = [], redo = [];
    const choices = new Map(), palette = new Map();
    for (const [value, name] of [['pen', 'Pen'], ['highlighter', 'Highlighter'], ['eraser', 'Stroke eraser']]) {
      const btn = button('', () => { tool = value; visible = true; update(); }, brushes);
      icon(btn, name);
      choices.set(value, btn);
    }
    for (const [name, value] of Object.entries(colors)) {
      const btn = button('', () => { color = value; visible = true; if (tool === 'eraser') tool = 'pen'; update(); }, swatches);
      btn.setAttribute('aria-label', name);
      btn.title = name;
      btn.style.setProperty('--swatch', value);
      palette.set(value, btn);
    }
    const back = button('', () => historyStep(undo, redo, true), actions);
    const forward = button('', () => historyStep(redo, undo, false), actions);
    const eye = button('', () => { visible = !visible; update(); }, actions);
    icon(back, 'Undo');
    icon(forward, 'Redo');
    function update() {
      visible ? hidden.delete(target.id) : hidden.add(target.id);
      layer.style.display = visible ? '' : 'none';
      icon(eye, visible ? 'Hide ink' : 'Show ink');
      for (const [value, btn] of choices) btn.setAttribute('aria-pressed', String(tool === value));
      for (const [value, btn] of palette) btn.setAttribute('aria-pressed', String(color === value && tool !== 'eraser'));
      back.disabled = !visible || !undo.length;
      forward.disabled = !visible || !redo.length;
      tools.inert = !loaded || importing || !!current;
      more.disabled = importing || !!current;
      done.disabled = importing;
      backup.disabled = restore.disabled = !loaded || importing;
      restore.disabled ||= failed;
    }
    function reload(records) {
      strokes = records.sort(order);
      nodes = render(layer, strokes);
      loaded = true;
      update();
    }
    function save(add, remove) {
      status.textContent = '';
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
      to.push(change);
      const { add, remove } = reverse ? { add: change.remove, remove: change.add } : change;
      reload(strokes.filter(s => !remove.includes(s)).concat(add));
      save(add, remove);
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
        status.textContent = count + (count === 1 ? ' stroke added.' : ' strokes added.');
      } catch { status.textContent = 'Couldn’t import. Check the backup file and available storage.'; }
      finally { importing = false; update(); }
    }

    dialog.addEventListener('cancel', e => {
      if (current || importing || !options.hidden) { e.preventDefault(); toggleOptions(false); }
    });
    dialog.addEventListener('close', () => {
      viewport?.removeEventListener('resize', fitViewport);
      viewport?.removeEventListener('scroll', fitViewport);
      sizing.disconnect();
      disconnect();
      dialog.remove();
      refreshAll();
    });
    dialog.showModal();
    update();
    status.textContent = 'Loading ink…';
    read(target).then(records => { status.textContent = ''; reload(records); }).catch(() => {
      warning.textContent = 'Device storage unavailable. Drawing is disabled to protect your ink.';
      status.textContent = '';
    });
    (async () => {
      try { if (await navigator.storage?.persist?.()) return; } catch {}
      if (!warning.textContent) warning.textContent = 'Storage isn’t persistent. Safari may clear your ink. Export a backup in •••.';
    })();

    function paintPoint(s, p, last) {
      const r = radius(s, p);
      ctx.beginPath();
      if (last) {
        ctx.lineWidth = r + radius(s, last);
        ctx.moveTo(last[0], last[1]);
        ctx.lineTo(p[0], p[1]);
        ctx.stroke();
      } else {
        ctx.arc(p[0], p[1], r, 0, 2 * Math.PI);
        ctx.fill();
      }
    }
    function sample(event) {
      const state = current;
      const { matrix, inverse } = state;
      const batch = event.getCoalescedEvents?.();
      for (const e of batch?.length ? [...batch, event] : [event]) {
        const { x, y } = new DOMPoint(e.clientX, e.clientY).matrixTransform(inverse);
        if (!Number.isFinite(x + y)) continue;
        // Keep following captured input outside the paper. Clip the result,
        // so re-entering never draws a shortcut through the figure.
        const point = [x, y, e.pressure || state.last?.[2] || .5];
        if (e.pointerType === 'pen' && Number.isFinite(e.tiltX) && Number.isFinite(e.tiltY))
          point.push(e.tiltX, e.tiltY);
        if (state.last && x === state.last[0] && y === state.last[1]) continue;
        if (state.stroke) {
          const last = state.last;
          if (last) {
            // Light pressure damping and distance-dependent stabilization.
            // Follow fast strokes directly and keep the actual lift position.
            point[2] = .65 * last[2] + .35 * point[2];
            const length = Math.hypot(x - last[0], y - last[1]) * matrix.a;
            const weight = e.type === 'pointerup' ? 1 : Math.min(1, .54 + length / 8);
            point[0] = last[0] + weight * (x - last[0]);
            point[1] = last[1] + weight * (y - last[1]);
          }
          state.stroke.points.push(point);
          paintPoint(state.stroke, point, last);
        }
        else {
          for (const s of strokes) {
            if (state.removed.has(s) || !hit(s, state.last || point, point, 9 / matrix.a)) continue;
            nodes.get(s.id).style.display = 'none';
            state.removed.add(s);
          }
        }
        state.last = point;
      }
    }
    function finish(cancel) {
      const state = current;
      current = null;
      if (state.stroke) {
        ctx.restore();
        ctx.clearRect(0, 0, live.width, live.height);
      }
      if (cancel) {
        for (const s of state.removed) nodes.get(s.id).style.display = '';
      } else if (state.stroke?.points.length) {
        strokes.push(state.stroke);
        nodes.set(state.stroke.id, brush(layer, state.stroke).g);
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
      const pen = e.pointerType === 'pen', touch = e.pointerType === 'touch';
      if (current?.type === 'pen' || e.button !== 0) { e.stopImmediatePropagation(); return; }
      try { view.setPointerCapture(e.pointerId); } catch {}
      if (touch) touches.add(e.pointerId);
      if (current?.type === 'touch' && (pen || touches.size > 1)) finish(true);
      if (palm(e)) return; // contact size may also describe a thumb in a pinch
      if (!loaded || importing || !visible || current || (!pen && (!finger.checked || touches.size > 1 || !e.isPrimary))) return;
      if (!pen && !touch && e.pointerType !== 'mouse') return;
      const matrix = svg.getScreenCTM();
      if (!matrix) return;
      const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(matrix.inverse());
      if (p.x < box.x || p.x > box.x + box.width || p.y < box.y || p.y > box.y + box.height) return;
      if (!touch) e.stopImmediatePropagation();
      e.preventDefault();
      current = { id: e.pointerId, type: e.pointerType, matrix, inverse: matrix.inverse(), removed: new Set() };
      if (tool !== 'eraser') current.stroke = {
        version, target, id: uuid(), createdAt: Date.now(), tool, color,
        width: (tool === 'pen' ? 2 : 15) / (matrix.a * Math.max(1, viewport?.scale || 1)), points: []
      };
      if (current.stroke) {
        const r = view.getBoundingClientRect();
        ctx.save();
        ctx.scale(live.width / r.width, live.height / r.height);
        ctx.translate(-r.left, -r.top);
        ctx.transform(matrix.a, matrix.b, matrix.c, matrix.d, matrix.e, matrix.f);
        ctx.beginPath();
        ctx.rect(box.x, box.y, box.width, box.height);
        ctx.clip();
        ctx.fillStyle = ctx.strokeStyle = color;
        ctx.lineCap = 'round';
        live.style.opacity = tool === 'pen' ? 1 : .36;
      }
      update();
      sample(e);
    }, true);
    view.addEventListener('pointermove', e => {
      if (!current) return;
      e.stopImmediatePropagation();
      if (current.id !== e.pointerId) return;
      if (palm(e)) finish(true);
      else sample(e);
    }, true);
    function end(e) {
      touches.delete(e.pointerId);
      if (e.pointerId !== current?.id) return;
      if (e.type === 'pointerup') sample(e);
      finish((e.type !== 'pointerup' && current.type !== 'pen') || palm(e));
    }
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) view.addEventListener(type, end, true);
    view.addEventListener('contextmenu', e => e.preventDefault());
    view.addEventListener('wheel', e => { if (current) e.stopImmediatePropagation(); }, true);
  }

  const styles = document.createElement('link');
  styles.rel = 'stylesheet';
  styles.href = 'annotations.css';
  document.head.append(styles);
  function attach(fig, d, helpers) {
    const target = { kind: 'diagram', id: d.id };
    const layer = group(fig.querySelector('.zoom-view > svg'), 'ink-overlay');
    targets.set(layer, target);
    const host = fig.closest('.pip') ? fig.querySelector('.zoom-ctl') : fig.querySelector('figcaption');
    const launch = helpers.button('Annotate', () => editor(d, target, helpers), host, 'ink-open');
    launch.parentElement.prepend(launch);
    refresh(layer).catch(() => { launch.title = 'Couldn’t read annotations on this device'; });
  }
  window.AtlasAnnotations = { attach };
})();
