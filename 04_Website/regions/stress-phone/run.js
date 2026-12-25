// Runs inside one test map. Answers a "run" message from index.html with timings from this device.
'use strict';
{
  const started = [], lost = [];
  const say = data => parent.postMessage({ stress: 1, ...data }, '*');
  addEventListener('webglcontextlost', () => { lost.push(Math.round(performance.now())); say({ kind: 'graphics-lost' }); }, true);
  addEventListener('error', e => say({ kind: 'error', message: String(e.message).slice(0, 200) }));
  addEventListener('atlas-loaded', () => requestAnimationFrame(() => requestAnimationFrame(() => {
    window.firstMap = performance.now(); say({ kind: 'ready', firstMap: Math.round(firstMap) });
  })), { once: true });
  const next = () => new Promise(requestAnimationFrame), wait = ms => new Promise(r => setTimeout(r, ms));
  const round = v => Math.round(v * 10) / 10;

  // Real time between displayed frames while `move` steers the camera.
  async function film(ms, move) {
    const gaps = []; let prev = await next(); const start = prev;
    while (prev - start < ms) { move((prev - start) / 1000, (prev - start) / ms); const now = await next(); gaps.push(now - prev); prev = now; }
    gaps.sort((a, b) => a - b);
    return { fps: round(1000 * gaps.length / (prev - start)), p95: round(gaps[Math.floor(gaps.length * .95)]), worst: round(gaps.at(-1)), over33: gaps.filter(g => g > 34).length, frames: gaps.length };
  }
  async function until(done, ms) { const end = performance.now() + ms; while (!done() && performance.now() < end) await wait(100); return !!done(); }

  async function run(name) {
    const nav = performance.getEntriesByType('navigation')[0], w = __atlas.world, s = w.state, m = __atlas.model;
    const out = { kind: 'result', name, nodes: s.N, links: m.edges.length, firstMap: Math.round(firstMap), downloaded: nav ? Math.round(nav.responseEnd) : null,
      webgl: !!s.gpu, screen: [innerWidth, innerHeight, devicePixelRatio], browser: navigator.userAgent };
    say({ kind: 'step', text: 'Loading outlines' });
    out.outlines = await until(() => s.regions.every(r => r.outer && r.inner), 40000) ? Math.round(performance.now()) : null;
    out.settling = await film(1500, () => {}); // any freeze while the outlines are first drawn
    out.still = await film(700, () => {}); // the display's own rate: 60, 120, or 30 in Low Power Mode
    const at = w.worldPosition(m.nodes.length - 1), go = c => w.flyTo(c, { instant: true });
    const pan = z => (t, k) => go({ x: at.x + 420 * Math.sin(t * 2.2) / z, y: at.y + 300 * Math.cos(t * 1.7) / z, z });
    const hadDetails = !!document.getElementById('atlas-evidence'), ready = () => __atlas.evidenceReady(m.nodes.at(-1).id);
    s.bench = true;
    const from = performance.now();
    if (hadDetails) {
      __atlas.loadEvidence(m.nodes.at(-1).id).catch(() => {});
      say({ kind: 'step', text: 'Moving while details load' }); out.whileLoading = await film(3000, pan(.6));
      out.details = await until(ready, 60000) ? Math.round(performance.now() - from) : 'timeout';
    }
    for (const [key, text, z] of [['overview', 'Moving, zoomed out', s.fitZ * 1.2], ['middle', 'Moving, half way in', .4], ['close', 'Moving, close up', 1.4]]) {
      say({ kind: 'step', text }); go({ ...at, z }); await next(); await next(); out[key] = await film(2200, pan(z));
    }
    say({ kind: 'step', text: 'Zooming in and out' });
    const lo = Math.log(s.fitZ), hi = Math.log(1.6);
    out.zoom = await film(4000, (t, k) => { const e = (1 - Math.cos(k * 4 * Math.PI)) / 2; go({ ...at, z: Math.exp(lo + (hi - lo) * e) }); });
    s.bench = false; w.invalidate(); await wait(400);
    say({ kind: 'step', text: 'Search and tap' });
    const timed = async f => { const t = performance.now(); f(); await next(); await next(); return Math.round(performance.now() - t); };
    out.searchOpen = await timed(() => __atlas.openSearch());
    const input = document.getElementById('search');
    out.searchLetter = await timed(() => { input.value = 'a'; input.dispatchEvent(new Event('input')); });
    input.blur();
    out.openTopic = await timed(() => __atlas.locate(m.nodes.length - 1));
    await wait(600);
    out.graphicsLost = lost.length; out.webglAtEnd = !!s.gpu;
    say(out);
  }
  addEventListener('message', e => {
    if (e.source === parent && e.data?.stress && e.data.kind === 'run') run(e.data.name).catch(err => say({ kind: 'result', name: e.data.name, failed: String(err).slice(0, 300) }));
  });
}
