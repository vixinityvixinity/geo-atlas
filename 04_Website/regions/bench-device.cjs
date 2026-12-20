'use strict';
// Write only the synthetic map and its contour asset into a new test folder.
const fs = require('node:fs'), path = require('node:path');
const { inputs, install } = require('./bench-fixtures.cjs');
const sweep = require('./bench-sweep.cjs');
const center = require('./bench-center.cjs');
const [, , fixtures, out] = process.argv;
const release = fs.readFileSync(path.join(process.env.ATLAS_RELEASE_DIST, 'index.html'), 'utf8');
if (inputs(release).payload !== fs.readFileSync(path.join(fixtures, 'source.txt'), 'utf8')) {
  throw Error('Different Core payload');
}
function run(measure, panCenter) {
  const next = () => new Promise(requestAnimationFrame);
  function report(data) {
    const pre = document.createElement('pre');
    pre.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:white;color:black;white-space:pre-wrap;overflow-wrap:anywhere;padding:1rem;margin:0;overflow:auto';
    pre.textContent = JSON.stringify(data, null, 2);
    document.body.append(pre);
  }
  const timeout = setTimeout(() => report({ error: 'Map or contour timeout' }), 120000);
  window.addEventListener('atlas-loaded', async () => {
    try {
      await next();
      await next();
      window.firstMap = performance.now();
      while (!__atlas.world.state.regions.every(r => r.outer && r.inner)) await next();
      clearTimeout(timeout);
      const params = new URLSearchParams(location.search), gpu = params.get('gpu') === '1';
      const result = params.get('center') === '1'
        ? { nodes: __atlas.world.state.N, links: __atlas.model.edges.length,
            startupMs: Math.round(window.firstMap), center: await panCenter() }
        : await measure({ size: 100000, gpu });
      report({ ...result, gpu, width: innerWidth, height: innerHeight, dpr: devicePixelRatio,
        browser: navigator.userAgent });
    } catch (error) { clearTimeout(timeout); report({ error: String(error) }); }
  }, { once: true });
}
const html = install(release, fixtures, 100000);
const script = '<script>(' + run + ')(' + sweep + ',' + center + ')</script>';
fs.mkdirSync(out);
fs.copyFileSync(path.join(fixtures, '100000.js'), path.join(out, '100000.js'));
fs.writeFileSync(path.join(out, 'index.html'), html.replace('</head>', () => script + '</head>'));
