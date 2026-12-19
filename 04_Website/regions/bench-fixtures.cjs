'use strict';
// Derived inputs only. Reuse the exact same payloads for both backends.
const fs = require('node:fs'), path = require('node:path');
const { gzipSync, gunzipSync } = require('node:zlib');
const G = require('./src/atlas-graph.js');
const synthetic = require('./synthetic-core.cjs');
const precompute = require('./precompute.cjs');
const pack = obj => gzipSync(JSON.stringify(obj)).toString('base64');
const data = /(<script id="atlas-data" type="application\/gzip">)(.*?)<\/script>/s;
const geometry = /(<script id="atlas-geometry" [^>]+>).*?<\/script>/s;
function inputs(html) {
  const payload = html.match(data)?.[2];
  if (!payload || !geometry.test(html)) throw Error('Build the release with 08_Tools/build_site.py first');
  const core = JSON.parse(gunzipSync(Buffer.from(payload, 'base64')));
  return { core, base: G.fromCore(core, null), payload };
}
function prepare(html, dir) {
  const { core, base, payload } = inputs(html);
  fs.mkdirSync(dir);
  for (const n of [10000, 50000, 100000]) {
    if (n <= base.nodes.length) throw Error('Synthetic size must exceed Core');
    console.time(String(n));
    const graph = synthetic(core, base, n);
    const { overview, detail } = precompute(graph);
    fs.writeFileSync(path.join(dir, n + '.js'), 'window.atlasContours(' + JSON.stringify(detail) + ');\n');
    fs.writeFileSync(path.join(dir, n + '.json'), JSON.stringify([pack(graph), pack(overview)]));
    console.timeEnd(String(n));
  }
  fs.writeFileSync(path.join(dir, 'source.txt'), payload);
}
function install(html, dir, n) {
  const [graph, coords] = JSON.parse(fs.readFileSync(path.join(dir, n + '.json')));
  return html.replace(geometry, (_, tag) => tag.replace(/contours-[a-f0-9]+\.js/, n + '.js') + coords + '</script>')
    .replace(data, (_, tag) => tag + graph + '</script>');
}
if (require.main === module) {
  prepare(fs.readFileSync(path.join(process.env.ATLAS_RELEASE_DIST, 'index.html'), 'utf8'), process.argv[2]);
}
module.exports = { inputs, install };
