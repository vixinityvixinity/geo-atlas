/* Study data: concept marks and the reader's own labels, kept on this device.
 *
 * Every entry carries the time it last changed, and a removal is stored too (state 0, or a label with no
 * text), so two copies from two devices merge by keeping the newer of each entry. A backup file, and any
 * later sync, both go through merge().
 */
(function (root) {
  'use strict';
  const KEY = 'tgeo.study', OLD = 'tgeo.studied', STATES = ['studied', 'partly', 'planned'];
  const newer = (a, b) => !a || b.t > a.t;
  const validMark = m => Array.isArray(m) && [0, 1, 2, 3].includes(m[0]) && Number.isFinite(m[1]);
  const validLabel = l => l && typeof l.id === 'string' && typeof l.text === 'string' && l.text.length <= 200 && typeof l.anchor === 'string' && [l.dx, l.dy, l.t].every(Number.isFinite);

  function open(storage) {
    const marks = new Map(), labels = new Map();
    let saved = true;
    function merge(data) {
      if (data?.study !== 1 || typeof data.marks !== 'object' || !Array.isArray(data.labels)) throw new Error('Invalid backup');
      let changed = 0;
      for (const [id, m] of Object.entries(data.marks)) if (validMark(m) && newer(marks.has(id) && { t: marks.get(id)[1] }, { t: m[1] })) { marks.set(id, [m[0], m[1]]); changed++; }
      for (const l of data.labels) if (validLabel(l) && newer(labels.get(l.id), l)) { labels.set(l.id, { id: l.id, text: l.text, anchor: l.anchor, dx: l.dx, dy: l.dy, t: l.t }); changed++; }
      return changed;
    }
    const data = () => ({ study: 1, marks: Object.fromEntries(marks), labels: [...labels.values()] });
    function save() {
      try { storage.setItem(KEY, JSON.stringify(data())); saved = true; } catch { saved = false; }
    }
    try {
      const stored = JSON.parse(storage.getItem(KEY));
      if (stored) merge(stored);
      else for (const id of JSON.parse(storage.getItem(OLD)) || []) marks.set(id, [1, 1]); // the first preview kept a plain list
    } catch {}
    const state = id => marks.get(id)?.[0] || 0;
    return {
      state, data, merge(d) { const n = merge(d); save(); return n; },
      // Sets every listed concept to a state (0 clears) and returns a function that takes it back.
      set(ids, value) {
        const before = ids.map(id => [id, state(id)]).filter(([, s]) => s !== value);
        const apply = list => { const t = Date.now(); for (const [id, s] of list) marks.set(id, [s, t]); save(); };
        apply(before.map(([id]) => [id, value]));
        return () => apply(before);
      },
      labels: () => [...labels.values()].filter(l => l.text),
      putLabel(label) { labels.set(label.id, { ...label, t: Date.now() }); save(); },
      get saved() { return saved; },
    };
  }
  root.AtlasStudy = { open, STATES };
})(globalThis);
