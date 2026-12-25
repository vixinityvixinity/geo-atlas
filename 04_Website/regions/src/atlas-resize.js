// Reusable edge/corner resizing for floating windows (desktop). Any window can opt in:
//   makeResizable(el, { place: (el, x, y) => {...}, onEnd })
// `place` moves the window when a left/top edge is dragged (the windows are positioned by a translate offset,
// kept in el._pos). Size is plain width/height, so text reflows and anything that observes the window (the diagram
// fit) follows by itself. Eight thin invisible hit areas; the pointer is captured so a drag survives leaving the edge.
function makeResizable(el, opts = {}) {
  if (el._resizable) return; el._resizable = true;
  const EDGE = 7, CORNER = 16, margin = 8;
  const dirs = { n: 'ns', s: 'ns', e: 'ew', w: 'ew', ne: 'nesw', sw: 'nesw', nw: 'nwse', se: 'nwse' };
  el.classList.add('resizable');
  for (const d of Object.keys(dirs)) {
    const h = document.createElement('div'); h.className = 'rz rz-' + d; h.dataset.dir = d; h.setAttribute('aria-hidden', 'true');
    h.style.cursor = dirs[d] + '-resize'; h.style.touchAction = 'none'; el.append(h);
    let s = null;
    h.addEventListener('pointerdown', e => {
      if (e.button !== 0 || (opts.enabled && !opts.enabled())) return;
      e.preventDefault(); e.stopPropagation();
      const r = el.getBoundingClientRect(), cs = getComputedStyle(el), p = el._pos || { x: 0, y: 0 };
      s = { id: e.pointerId, cx: e.clientX, cy: e.clientY, r, px: p.x, py: p.y,
        minW: parseFloat(cs.minWidth) || 200, minH: parseFloat(cs.minHeight) || 160 };
      h.setPointerCapture(e.pointerId); el.classList.add('resizing'); el.style.transition = 'none';
    });
    h.addEventListener('pointermove', e => {
      if (!s || e.pointerId !== s.id) return;
      // keep the pointer inside the viewport so a window can't be dragged out of reach
      const x = Math.min(innerWidth - margin, Math.max(margin, e.clientX)), y = Math.min(innerHeight - margin, Math.max(margin, e.clientY));
      let dx = x - s.cx, dy = y - s.cy, w = s.r.width, ht = s.r.height, mx = 0, my = 0;
      if (d.includes('e')) w = Math.max(s.minW, s.r.width + dx);
      if (d.includes('w')) { w = Math.max(s.minW, s.r.width - dx); mx = s.r.width - w; }
      if (d.includes('s')) ht = Math.max(s.minH, s.r.height + dy);
      if (d.includes('n')) { ht = Math.max(s.minH, s.r.height - dy); my = s.r.height - ht; }
      el.style.width = w + 'px'; el.style.height = ht + 'px';
      if (mx || my || el._pos) (opts.place || ((el, px, py) => { el._pos = { x: px, y: py }; el.style.translate = px + 'px ' + py + 'px'; }))(el, s.px + mx, s.py + my);
    });
    const end = e => {
      if (!s || e.pointerId !== s.id) return; s = null;
      el.classList.remove('resizing'); el.style.transition = '';
      opts.onEnd && opts.onEnd(el);
    };
    h.addEventListener('pointerup', end); h.addEventListener('pointercancel', end);
    h.addEventListener('lostpointercapture', end);
  }
}
