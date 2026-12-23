// Larger and awkward test maps for stress-map.cjs. Test data only: reads a built release, writes
// disposable pages to a new folder, never touches Core or the release.
//   ATLAS_RELEASE_DIST=<dist> node stress-fixtures.cjs <new folder> [scenario ...]
'use strict';
const fs = require('node:fs'), path = require('node:path');
const { gzipSync, gunzipSync } = require('node:zlib');
const { mulberry } = require('./src/atlas-graph.js');
const precompute = require('./precompute.cjs');

const DATA = /(<script id="atlas-data" type="application\/gzip">)(.*?)<\/script>/s;
const GEOMETRY = /(<script id="atlas-geometry" [^>]+>).*?<\/script>/s;
const EVIDENCE = /<script id="atlas-evidence"[^>]*data-first="([^"]*)"[^>]*data-files="([^"]*)"[^>]*><\/script>/;
const DIAGRAMS = /<script id="atlas-diagrams"[^>]*><\/script>/;
const pack = text => gzipSync(text).toString('base64');
const unpack = text => gunzipSync(Buffer.from(text, 'base64')).toString('utf8');

// size: map nodes including headings. The other fields bend the shape away from ordinary growth.
const SCENARIOS = {
  '5k': { size: 5000 }, '10k': { size: 10000 }, '20k': { size: 20000 }, '35k': { size: 35000 }, '50k': { size: 50000 }, '100k': { size: 100000 },
  'one-branch': { size: 20000, note: 'all growth inside one branch', oneBranch: true },
  'giant-heading': { size: 20000, note: '5,000 subtopics directly under one concept', heading: 5000 },
  'hub': { size: 20000, note: 'one concept with 3,000 connections', hub: 3000 },
  'dense-links': { size: 20000, note: 'five times as many connections', links: 5 },
  'deep-chain': { size: 20000, note: 'one chain of subtopics 300 levels deep', chain: 300 },
  'long-names': { size: 20000, note: 'very long, Thai, unbroken and emoji names', names: true },
};

function readRelease(dist) {
  const html = fs.readFileSync(path.join(dist, 'index.html'), 'utf8');
  if (!DATA.test(html) || !GEOMETRY.test(html)) throw Error('Build the release with 08_Tools/build_site.py first');
  const core = JSON.parse(unpack(html.match(DATA)[2])), details = new Map(), findings = new Map();
  const tag = html.match(EVIDENCE), first = tag ? tag[1].split(',') : [], files = tag ? tag[2].split(',') : [];
  // A release ships concept text as files of [key, rows] lines grouped by concept id. Each file's rows are copied as they are.
  for (const file of files) for (const line of unpack(fs.readFileSync(path.join(dist, file), 'utf8').match(/"[^"]*","([^"]*)"/)[1]).split('\n')) {
    const [key, rows] = JSON.parse(line);
    if (key === 'concepts') for (const row of rows) details.set(row.id, row);
    else if (key === 'scientific_findings') for (const row of rows) (findings.get(row.subject) || findings.set(row.subject, []).get(row.subject)).push(row);
  }
  return { html, core, details, findings, dist, first, files };
}

const LONG = ['Convention for the protection of transboundary mountain watersheds and associated high-altitude wetland ecosystems of Southeast Asia (revised)',
  'การเปลี่ยนแปลงสภาพภูมิอากาศและผลกระทบต่อระบบนิเวศชายฝั่งทะเลในภูมิภาคเอเชียตะวันออกเฉียงใต้',
  'Donaudampfschifffahrtselektrizitätenhauptbetriebswerkbauunterbeamtengesellschaft', '🌋 Stratovolcano 🗻 (火山)', 'X'];

function grow(core, s, seed = 13) {
  const rnd = mulberry(seed), any = list => list[(rnd() * list.length) | 0];
  const headings = core.headings || [], start = core.concepts.length;
  const add = s.size - start - headings.length;
  if (add <= 0) throw Error('Size must exceed the release (' + (start + headings.length) + ')');
  const next = Math.max(...core.concepts.map(c => +c.id.slice(1) || 0)) + 1;
  const concepts = core.concepts.slice(), navigation = core.navigation.slice(), spatial = core.spatial_memberships.slice();
  const memberships = core.memberships.slice(), relationships = core.relationships.slice();
  const clusterOf = new Map(spatial.map(m => [m.concept_id, m.cluster_id])), categoryOf = new Map(memberships.map(m => [m.concept_id, m.category_id]));
  const depth = new Map(), parentOf = new Map(navigation.map(e => [e.child, e.parent])), like = new Map();
  const depthOf = id => { let d = 0; for (let p = parentOf.get(id); p && d < 400; p = parentOf.get(p)) d++; return d; };
  for (const c of concepts) depth.set(c.id, depthOf(c.id));
  let pool = concepts.map(c => c.id);
  if (s.oneBranch) {
    const root = id => { while (parentOf.has(id)) id = parentOf.get(id); return id; }, count = new Map();
    for (const id of pool) count.set(root(id), (count.get(root(id)) || 0) + 1);
    const biggest = [...count].sort((a, b) => b[1] - a[1])[0][0];
    pool = pool.filter(id => root(id) === biggest);
  }
  const words = core.concepts.map(c => c.label.en).filter(Boolean);
  const giant = pool[(pool.length * .4) | 0];
  let previous = giant;
  for (let k = 0; k < add; k++) {
    const id = 'G' + String(next + k).padStart(6, '0');
    // Prefer existing groups mildly and keep ordinary growth under seven levels, like the real taxonomy.
    let parent = k < (s.heading || 0) ? giant : k < (s.chain || 0) ? previous : any(pool);
    if (k >= (s.heading || 0) && k >= (s.chain || 0)) for (let t = 0; t < 6 && depth.get(parent) > 5; t++) parent = any(pool);
    const model = any(core.concepts), label = s.names && rnd() < .5 ? any(LONG) + ' ' + k : model.label.en + ' · ' + any(words).split(' ')[0] + ' ' + k;
    concepts.push({ ...model, id, label: { en: label, th: model.label.th || null }, aliases: model.aliases || [] });
    like.set(id, model.id);
    navigation.push({ parent, child: id, origin: 'stress_test' });
    parentOf.set(id, parent); depth.set(id, depth.get(parent) + 1);
    clusterOf.set(id, clusterOf.get(parent)); categoryOf.set(id, categoryOf.get(parent));
    spatial.push({ concept_id: id, cluster_id: clusterOf.get(parent), placement: 'provisional' });
    memberships.push({ concept_id: id, category_id: categoryOf.get(parent), role: 'primary', origin: 'stress_test' });
    if (k < (s.heading || 0) || k < (s.chain || 0)) { previous = id; if (s.chain) continue; }
    pool.push(id, parent);
  }
  // Same number of connections per concept as the release: half near the hierarchy, half anywhere.
  const kids = new Map(); for (const [c, p] of parentOf) (kids.get(p) || kids.set(p, []).get(p)).push(c);
  const wanted = Math.round(core.relationships.length / start * concepts.length * (s.links || 1));
  const link = (from, to) => { if (from && to && from !== to) relationships.push({ id: 'RT' + relationships.length, from, to, type: 'associated_with', scientific_status: 'pending', strength: +(.2 + .7 * rnd()).toFixed(2), visibility: 'provisional' }); };
  const hub = concepts[start + ((add * .5) | 0)].id;
  for (let k = 0; k < (s.hub || 0); k++) link(hub, any(concepts).id);
  for (let guard = 0; relationships.length < wanted && guard < wanted * 3; guard++) {
    const a = any(concepts).id, near = kids.get(parentOf.get(a));
    link(a, rnd() < .5 && near ? any(near) : any(concepts).id);
  }
  const giantId = s.heading ? giant : null;
  return { data: { ...core, concepts, navigation, memberships, spatial_memberships: spatial, relationships },
    like, picks: { hub: s.hub ? hub : null, giant: giantId, deepest: s.chain ? previous : null, last: concepts.at(-1).id } };
}

// Each new concept carries the description and findings of a real one, so the download grows as it really would.
// Returns concept-grouped files for the new concepts only, in the release's own format (08_Tools/build_site.py).
function evidence({ details, findings }, data, like, name) {
  const files = [], SHARD = 768 * 1024;
  // Vary every copy, or gzip would remove the repetition and flatter the numbers.
  const vary = (text, k) => text.replace(/[0-9a-f]{64}/g, h => { let r = ''; const rnd = mulberry(k * 7919 + h.charCodeAt(0)); for (let i = 0; i < 8; i++) r += ((rnd() * 2 ** 32) >>> 0).toString(16).padStart(8, '0'); return r; });
  let lines = [], size = 0, first = null, n = 0;
  const close = () => { if (!lines.length) return; files.push({ first, text: lines.join('\n') }); lines = []; size = 0; first = null; };
  const push = (id, key, text) => { if (size + text.length > SHARD) close(); first = first || id; lines.push(`["${key}",[${text}]]`); size += text.length; };
  data.concepts.filter(c => like.has(c.id)).sort((a, b) => a.id < b.id ? -1 : 1).forEach((c, i) => {
    const model = like.get(c.id);
    push(c.id, 'concepts', vary(JSON.stringify({ ...(details.get(model) || {}), id: c.id }), i));
    for (const f of findings.get(model) || []) push(c.id, 'scientific_findings', vary(JSON.stringify({ ...f, id: 'FT-' + n, subject: c.id }), n++));
  });
  close();
  return files.map((f, i) => ({ ...f, name: `${name}-evidence-${i}.js` }));
}

function write(release, name, out) {
  const s = SCENARIOS[name]; if (!s) throw Error('Unknown scenario ' + name + '. Known: ' + Object.keys(SCENARIOS).join(', '));
  let t = performance.now();
  const { data, like, picks } = grow(release.core, s), grownMs = performance.now() - t;
  t = performance.now();
  const { overview, detail } = precompute(data), layoutMs = Math.round(performance.now() - t);
  const extra = evidence(release, data, like, name);
  const files = { contours: name + '-contours.js' };
  fs.writeFileSync(path.join(out, files.contours), 'window.atlasContours(' + JSON.stringify(detail) + ');\n');
  for (const f of release.files) fs.copyFileSync(path.join(release.dist, f), path.join(out, f));
  for (const f of extra) fs.writeFileSync(path.join(out, f.name), `window.atlasEvidence("${f.name}","${pack(f.text)}");\n`);
  const first = release.first.concat(extra.map(f => f.first)), names = release.files.concat(extra.map(f => f.name));
  const html = release.html.replace(DIAGRAMS, '').replace(EVIDENCE, tag => tag.replace(/data-first="[^"]*"/, `data-first="${first}"`).replace(/data-files="[^"]*"/, `data-files="${names}"`))
    .replace(GEOMETRY, (_, tag) => tag.replace(/data-detail="[^"]+"/, `data-detail="${files.contours}"`) + pack(JSON.stringify(overview)) + '</script>')
    .replace(DATA, (_, tag) => tag + pack(JSON.stringify(data).replace(/</g, '\\u003c')) + '</script>');
  fs.writeFileSync(path.join(out, name + '.html'), html);
  const size = f => fs.existsSync(path.join(out, f)) ? fs.statSync(path.join(out, f)).size : 0;
  return { name, note: s.note, nodes: overview.ids.length, links: data.relationships.length, picks, buildMs: layoutMs, growMs: Math.round(grownMs),
    pageBytes: size(name + '.html'), contourBytes: size(files.contours), evidenceBytes: names.reduce((sum, f) => sum + size(f), 0), evidenceFiles: names.length };
}

if (require.main === module) {
  const [, , out, ...names] = process.argv;
  if (!out) throw Error('Name an output folder');
  fs.mkdirSync(out, { recursive: true });
  const release = readRelease(process.env.ATLAS_RELEASE_DIST), index = path.join(out, 'fixtures.json');
  const list = fs.existsSync(index) ? JSON.parse(fs.readFileSync(index)) : [];
  for (const name of names.length ? names : Object.keys(SCENARIOS)) {
    let row; try { row = write(release, name, out); } catch (e) { row = { name, note: SCENARIOS[name]?.note, failed: String(e.stack || e).split('\n').slice(0, 3).join(' | ') }; }
    console.log(JSON.stringify(row));
    const at = list.findIndex(x => x.name === name); if (at >= 0) list[at] = row; else list.push(row);
    fs.writeFileSync(index, JSON.stringify(list, null, 1));
  }
}
module.exports = { SCENARIOS, readRelease, grow };
