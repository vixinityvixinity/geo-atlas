function visual(id){if(id==='delta')return `<div class="visual"><svg viewBox="0 0 210 130"><rect width="210" height="130" rx="4" fill="#405a70"/><path d="M0 0H210V37Q166 38 146 77L106 109L57 80Q44 53 0 43Z" fill="#ab9c66"/><g fill="none" stroke="#70a9c7" stroke-width="6" stroke-linecap="round"><path d="M106 0V42L73 71L57 80M106 42L127 71L147 79M106 42L107 106"/></g><text x="110" y="16" fill="#fff" font-size="10">River</text><text x="8" y="120" fill="#fff" font-size="10">Receiving water</text></svg><small>Schematic delta and distributaries (not to scale).</small></div>`;if(id==='dunes')return `<div class="visual"><svg viewBox="0 0 210 130"><path d="M40 108Q22 48 77 38Q105 26 133 38Q188 48 170 108Q143 75 105 72Q67 75 40 108Z" fill="#c9aa73" stroke="#edd6a4"/><path d="M40 108Q80 45 105 46Q130 45 170 108Q143 75 105 72Q67 75 40 108Z" fill="#8d6d40"/><path d="M18 25V66M12 59L18 66L24 59" stroke="#c5d8df" fill="none" stroke-width="2"/><text x="8" y="17" fill="#fff" font-size="10">Wind</text></svg><small>Barchan example: horns point downwind.</small></div>`;if(id==='ndvi')return `<div class="visual"><p style="color:#e9efef;font-size:16px;text-align:center">(NIR − Red) / (NIR + Red)</p><small>Band wavelengths, not sensor-specific band numbers.</small></div>`;return ''}

/* Atlas app shell: datasets, search (with the branch list), inspector, sheet, view settings, theme. */
const $ = id => document.getElementById(id);
const readCore = () => JSON.parse($('atlas-data').textContent);
// One question decides the layout everywhere: bottom sheet, or column and windows. The same condition (and its exact complement)
// is written in atlas.css. A touch device in portrait has no room for a side column, whatever its width.
const mobile = matchMedia('(max-width: 779px), (orientation: portrait) and (pointer: coarse)');
// A phone release draws its first map from the small launch part of the geometry and parses Core right after.
// A link to one concept or a chosen dataset needs the records first; preview builds have no packed geometry.
let phoneLaunch = null;
if (!firstBase && preferWebGL && mobile.matches && $('atlas-geometry') && !location.hash && !/[?&]data=/.test(location.search)) {
  launchCache = JSON.parse($('atlas-geometry').textContent);
  phoneLaunch = launchCache.launch || null;
}
const launchCount = firstBase?.count ?? phoneLaunch?.count;
let original = launchCount === undefined ? readCore() : null;
const preview = Boolean(original?.staged);
const knowledge = original?.staged?.knowledge || [];
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const touch = matchMedia('(pointer: coarse)'); // iPad and phone; a PC with a mouse keeps its own window behaviour
const workspace = $('workspace'), inspector = $('inspector'), sheetToggle = $('sheetToggle'), panel = $('panel'), panelContent = $('panelContent');
const canvas = $('map');
const sheet = { open: false, y: 0, vy: 0, target: 0, frame: 0, time: 0, grab: null };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const world = AtlasWorld.create(canvas);
// The map's theme, remembered on this device. Only the chosen theme's textures are ever drawn.
const LOOKS = ['painted', 'towns', 'dots'], LOOK_KEY = 'tgeo.map-theme';
function setLook(value) {
  if (!LOOKS.includes(value)) return;
  world.setLook(value);
  try { localStorage.setItem(LOOK_KEY, value); } catch {}
}
try { const saved = localStorage.getItem(LOOK_KEY); if (LOOKS.includes(saved)) world.setLook(saved); } catch {}

function element(tag, value, parent, className) { const e = document.createElement(tag); e.textContent = value; if (className) e.className = className; parent.append(e); return e; }
function button(label, action, parent, className) { const e = element('button', label, parent, className); e.type = 'button'; e.addEventListener('click', action); return e; }
function listButton(list, label, subtitle, action, o = {}) {
  const b = button('', action, list, 'list-button'), body = element('span', '', b), s = element('strong', '', body);
  if (o.color) { const d = element('i', '', s, 'dot' + (o.proposed ? ' proposed' : '')); d.style.setProperty('--c', o.color); }
  s.append(label);
  if (o.badge) element('span', o.badge, s, 'badge');
  if (subtitle) element('small', subtitle, body);
  if (o.next) element('span', '›', b, 'list-next');
  return b;
}
function pageList(list, entries, append) {
  const size = 60;
  function show(start) {
    list.replaceChildren();
    const end = Math.min(start + size, entries.length);
    for (const entry of entries.slice(start, end)) append(entry);
    if (entries.length <= size) return;
    const controls = element('div', '', list, 'actions');
    button('Previous', () => { show(start - size); list.firstElementChild?.focus(); }, controls).disabled = start === 0;
    button('Next', () => { show(start + size); list.firstElementChild?.focus(); }, controls).disabled = end === entries.length;
    element('span', (start + 1) + '–' + end + ' of ' + entries.length, controls);
  }
  show(0);
}

// ---------------------------------------------------------------- data
const G = AtlasGraph;
const BRANCH_LIGHT = G.BRANCH_COLORS, BRANCH_DARK = ['#8bc0a9', '#d3aa74', '#cc8e91', '#8db8da', '#b3a0dc', '#a9bd84'];
const knowledgeBy = new Map();
for (const k of knowledge) { if (!knowledgeBy.has(k.concept)) knowledgeBy.set(k.concept, []); knowledgeBy.get(k.concept).push(k); }
const assetsBy = new Map(), aliases = new Map(), legacyIds = new Map();
let sources, categories;
function prepareInspector() {
  const packagedLabs = JSON.parse($('atlas-labs')?.textContent || '{}'); // release build: asset id -> lab file
  for (const asset of original.assets || []) {
    if (asset.status === 'archived') continue; // e.g. GeoLab V1: kept in Core, not shown
    const file = packagedLabs[asset.id];
    const a = file ? { ...asset, file, status: 'integrated' } : asset;
    for (const id of a.nodes) {
      if (!assetsBy.has(id)) assetsBy.set(id, []);
      assetsBy.get(id).push(a);
    }
  }
  for (const a of original.id_aliases || []) if (a.namespace === 'viewer-v01') { aliases.set(a.legacy_id, a.concept_id); legacyIds.set(a.concept_id, a.legacy_id); }
  sources = new Map((original.sources || []).map(s => [s.id, s]));
  categories = new Map((original.categories || []).map(c => [c.id, c]));
}
if (original) prepareInspector();
const PREVIEW_NOTE = original?.preview?.note || '';

const DATASETS = [
  { key: 'core', title: 'Core concepts', note: (original?.concepts.length ?? launchCount) + ' concepts · production', real: true },
  ...(preview ? [
  { key: 'staged', title: 'Core + staged proposals', note: (original.concepts.length + original.staged.concepts.length) + ' concepts · real, ' + original.staged.concepts.length + ' pending editorial approval', real: true },
  { key: 'records-664', title: 'Extracted records', note: 'every approved extracted record as a node · reference, not production', real: true, fixture: true },
  { key: 'syn-1900', title: 'Synthetic 1,900', note: 'performance fixture, not Atlas data', synthetic: true, size: 1900 },
  { key: 'syn-5000', title: 'Synthetic 5,000', note: 'performance fixture, not Atlas data', synthetic: true, size: 5000 },
  { key: 'syn-skew', title: 'Synthetic, one branch overgrown', note: 'all growth in Core concepts, to test boundaries', synthetic: true, size: 1900, only: 5 },
  ] : []),
];
const built = new Map();
let current = null, model = null, dark = document.documentElement.dataset.theme === 'dark', lang = 'en', showLinks = !!world.state.gpu, focus = -1, kids = [], searchRows = [];
if (showLinks) world.setShowLinks(true);
let layoutSerial = 0;

function loadFixture(name) {
  return new Promise((resolve, reject) => {
    if (window.ATLAS_FIXTURES && window.ATLAS_FIXTURES[name]) return resolve(window.ATLAS_FIXTURES[name]);
    const s = document.createElement('script'); s.src = 'fixtures/' + name + '.js';
    s.onload = () => window.ATLAS_FIXTURES && window.ATLAS_FIXTURES[name] ? resolve(window.ATLAS_FIXTURES[name]) : reject(new Error('fixture empty'));
    s.onerror = () => reject(new Error('fixture file not found: fixtures/' + name + '.js')); document.head.append(s);
  });
}
// Layout and territories. Small datasets run here; large ones in a Worker built from the same script.
function compute(nodes, edges, opts) {
  const p = opts.fixed || AtlasLayout.layout(nodes, edges, opts);
  return { x: p.x, y: p.y, regions: AtlasTerritory.build(nodes, edges, p.x, p.y) };
}
function runLayout(nodes, edges, opts) {
  if (nodes.length <= 400 || !window.Worker) return Promise.resolve(compute(nodes, edges, opts));
  const src = $('layout-src').textContent + '\n;' + compute.toString() + ';self.onmessage=function(e){self.postMessage(compute(e.data.nodes,e.data.edges,e.data.opts));};';
  return new Promise((resolve) => {
    const here = () => setTimeout(() => resolve(compute(nodes, edges, opts)), 30);
    let w, url; try { url = URL.createObjectURL(new Blob([src], { type: 'text/javascript' })); w = new Worker(url); } catch { return here(); }
    w.onmessage = e => { resolve(e.data); w.terminate(); URL.revokeObjectURL(url); };
    w.onerror = () => { w.terminate(); here(); };
    w.postMessage({ nodes, edges, opts });
  });
}
// The coordinate catalogue keeps a concept where readers last saw it. Concepts it does not know yet
// are placed beside their parent and the neighbourhood makes room.
function catalogued(nodes) {
  const at = original.positions && original.positions.at; if (!at) return {};
  const known = nodes.filter(n => at[n.id]).length;
  if (known === nodes.length) return { fixed: { x: Float32Array.from(nodes, n => at[n.id][0]), y: Float32Array.from(nodes, n => at[n.id][1]) } };
  return known > nodes.length * 0.6 ? { prior: at } : {};
}
async function buildDataset(key) {
  if (built.has(key)) return built.get(key);
  const geometry = key === 'core' && $('atlas-geometry');
  if (geometry) {
    const t = performance.now(), cache = launchCache || JSON.parse(geometry.textContent);
    launchCache = null;
    const { x, y, regions } = cache;
    const m = original ? G.fromGeometry(original, cache) : AtlasWorld.launchModel(cache);
    if (!original) {
      world.state.firstBase = firstBase;
      firstBase = null;
      activate = () => {
        if (original) return;
        original = readCore();
        prepareInspector();
        Object.assign(m, G.fromGeometry(original, cache));
        activate = null;
        if (model === m) {
          world.hydrate(dark ? BRANCH_DARK : BRANCH_LIGHT);
          prepareBranches();
        }
      };
    }
    const entry = { model: m, x: Float32Array.from(x), y: Float32Array.from(y), regions,
      precomputed: true, layoutMs: performance.now() - t };
    built.set(key, entry);
    return entry;
  }
  const def = DATASETS.find(d => d.key === key), core = G.fromCore(original, original.staged);
  let m;
  if (key === 'core') m = preview ? G.fromCore(original, null) : core;
  else if (key === 'staged') m = core;
  else if (key === 'records-664') m = G.withRecords(core, await loadFixture('records-664'));
  else if (key === 'syn-skew') m = G.grow(core, def.size, 17, def.only);
  else m = G.grow((await buildDataset('records-664')).model, def.size, key === 'syn-1900' ? 11 : 13);
  const nodes = m.nodes.map(n => ({ id: n.id, parent: n.parent, branch: n.branch, seed: n.seed || null }));
  const edges = m.edges.map(e => ({ a: e.a, b: e.b, w: e.w })).concat((m.soft || []).map(e => ({ a: e.a, b: e.b, w: e.w, soft: true })));
  const t0 = performance.now(), r = await runLayout(nodes, edges, key === 'staged' ? catalogued(nodes) : {});
  const entry = { model: m, x: r.x, y: r.y, regions: r.regions, layoutMs: performance.now() - t0 };
  built.set(key, entry); return entry;
}
let activate;
function prepareBranches() {
  kids = new Array(model.nodes.length).fill(null);
  secondary = world.state.gpu ? new Map() : null;
  model.nodes.forEach(n => {
    if (n.parent >= 0) (kids[n.parent] ||= []).push(n.i);
    if (!secondary) return;
    const note = noteOf(n);
    if (!note) return;
    for (const { parent } of note.views) {
      const i = model.index.get(parent);
      if (i === undefined || i === n.parent) continue;
      if (!secondary.has(i)) secondary.set(i, new Set());
      secondary.get(i).add(n.i);
    }
  });
  for (const l of kids) if (l && l.length > 1) l.sort((a, b) => model.nodes[b].imp - model.nodes[a].imp || (model.nodes[a].id < model.nodes[b].id ? -1 : 1));
  searchRows = null;
  const open = searching; searching = false; panelContent.replaceChildren();
  if (open) openSearch({ focus: false });
  syncInset();
}
async function load(key, { keepFocus = false } = {}) {
  const serial = ++layoutSerial, def = DATASETS.find(d => d.key === key); if (!def) return;
  const note = $('layoutNote');
  const slow = !built.has(key) && (def.size || def.fixture);
  if (slow) { note.textContent = 'Drawing a larger map…'; note.hidden = false; }
  let entry;
  try { entry = await buildDataset(key); } catch (err) { note.textContent = String(err.message || err); note.hidden = false; return; }
  if (serial !== layoutSerial) return;
  note.hidden = true; current = def; model = entry.model; focus = -1;
  world.setTheme(dark); world.setModel(model, entry.x, entry.y, dark ? BRANCH_DARK : BRANCH_LIGHT, entry.regions);
  const counts = { core: 0, proposed: 0, record: 0, synthetic: 0 }; for (const n of model.nodes) counts[n.status]++;
  $('count').textContent = [counts.core + ' concepts', counts.proposed && counts.proposed + ' proposed', counts.record && counts.record + ' records', counts.synthetic && counts.synthetic.toLocaleString() + ' synthetic'].filter(Boolean).join(' · ');
  const banner = $('banner');
  if (def.synthetic) { banner.textContent = 'Synthetic performance fixture · ' + model.nodes.length.toLocaleString() + ' generated nodes · not Atlas data'; banner.hidden = false; }
  else if (def.fixture) { banner.textContent = 'Reference view · every approved extracted record drawn as a node · not production'; banner.hidden = false; }
  else banner.hidden = true;
  if (!activate) prepareBranches();
  try { const u = new URL(location.href); u.searchParams.set('data', key); history.replaceState(null, '', u); } catch {}
  window.dispatchEvent(new CustomEvent('atlas-loaded', { detail: key }));
  if (activate) requestAnimationFrame(() => requestAnimationFrame(() => activate?.()));
  if (entry.precomputed && !entry.requested) {
    entry.requested = true;
    // Keep the overview usable offline if only index.html was copied. Loading
    // the full release upgrades paths without resetting the camera or selection.
    window.atlasContours = ({ paths, deep }) => {
      entry.regions.forEach((r, i) => { [r.outer, r.inner] = paths[i]; });
      for (const r of deep) entry.regions.push(r);
      if (model === entry.model) world.refine(entry.regions);
    };
    requestAnimationFrame(() => requestAnimationFrame(() => {
      const script = document.createElement('script');
      script.src = $('atlas-geometry').dataset.detail;
      document.head.append(script);
    }));
  }
}
const isNav = n => n.type === 'navigation category' || /^NAV-/.test(n.id || '');
const statusLabel = n => isNav(n) ? 'Navigation category' : n.status === 'core' ? 'Core concept' : n.status === 'proposed' ? (n.concept && n.concept.status === 'enrichment_provisional' ? (n.concept.enrichment && n.concept.enrichment.review === 'claude_secondary' ? 'Proposed · Claude secondary review, not independent' : 'Proposed · enrichment, awaiting independent review') : n.concept && n.concept.enrichment ? 'Proposed · pending editorial · enrichment attached (provisional)' : 'Proposed · pending editorial') : n.status === 'record' ? 'Extracted record' : 'Synthetic';
const colorOf = n => (dark ? BRANCH_DARK : BRANCH_LIGHT)[n.branch % 6];
// Thai is off in the interface for now; the labels stay in Core. Set true to bring back the map label switch, the
// second-language line under names and search in Thai (and the search box placeholder in atlas-shell.html).
const THAI = false;
const en = n => (lang === 'th' && n.label && n.label.th) || (n.label && n.label.en) || n.id;
const other = n => THAI && n.label ? (lang === 'th' && n.label.th ? n.label.en : n.label.th) : '';
const categoryPath = id => { const out = []; let c = categories.get(id), k = 0; while (c && k++ < 6) { out.unshift(c.label); c = categories.get((c.parents || [])[0]); } return out.join(' › '); };
const subtreeOf = i => { const out = [], stack = [i]; while (stack.length) { const v = stack.pop(); out.push(v); for (const c of kids[v] || []) stack.push(c); } return out; };

// Contested classifications: a concept record may carry classification_note (see 03_Atlas_Core/README.md).
const noteOf = n => n && n.concept && n.concept.classification_note;
let secondary;
const alsoUnder = i => secondary ? Array.from(secondary.get(i) || []) :
  model.nodes.filter(n => n.parent !== i && noteOf(n) && noteOf(n).views.some(v => v.parent === model.nodes[i].id)).map(n => n.i);
const inLang = t => (t && (t[lang] || t.en)) || '';
function sourceLink(source, parent) { const a = element('a', source.title, parent); a.href = source.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; }
function footnote(note, heading) {
  element('sup', '†', heading);
  const foot = element('aside', '', panelContent, 'footnote'); foot.setAttribute('role', 'note'); foot.lang = lang;
  element('p', '† ' + inLang(note.summary), foot);
  for (const v of note.views) {
    const p = element('p', '', foot); p.append(inLang(v.position) + ' ');
    if (v.source && /^https:\/\//.test(v.source.url)) sourceLink(v.source, p); else p.append(lang === 'th' ? '(ยังไม่ได้ค้นแหล่งอ้างอิง)' : '(no source retrieved)');
  }
  if (note.discussion && /^https:\/\//.test(note.discussion.url)) { const p = element('p', lang === 'th' ? 'อ่านเพิ่มเติม: ' : 'Discussion: ', foot); sourceLink(note.discussion, p); }
}

// ---------------------------------------------------------------- browse
// Findings, claims, descriptions and link justifications are only needed by the inspector (most of the Core JSON).
// A release ships them in files grouped by concept id (08_Tools/build_site.py); a concept's file is fetched when it opens.
let panelSerial = 0;
const shardState = new Map(); // file name -> Promise while loading, true once merged
let shardIndex = null;
function shards() {
  const tag = $('atlas-evidence');
  if (!tag) return null;
  return shardIndex ||= { first: tag.dataset.first.split(','), files: tag.dataset.files.split(',') };
}
function shardOf(id) {
  const index = shards();
  if (!index || !original) return null;
  if (!conceptRows().has(id)) return null; // staged records have no text file
  let lo = 0, hi = index.first.length - 1;
  while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (index.first[mid] <= id) lo = mid; else hi = mid - 1; }
  return index.files[lo];
}
let rowsFor = null, conceptMap = null, relationMap = null, seen = {};
function rowMaps() {
  if (rowsFor !== original) { rowsFor = original; conceptMap = new Map(original.concepts.map(c => [c.id, c])); relationMap = new Map(original.relationships.map(r => [r.id, r])); seen = {}; }
}
function conceptRows() { rowMaps(); return conceptMap; }
// With no argument: is every concept's text here? With an id: is that concept's text here?
function evidenceReady(id) {
  const index = shards();
  if (!index) return true;
  if (id === undefined) return index.files.every(f => shardState.get(f) === true);
  const file = shardOf(id);
  return !file || shardState.get(file) === true;
}
function loadShard(file) {
  if (shardState.has(file)) return shardState.get(file) === true ? Promise.resolve() : shardState.get(file);
  const pending = new Promise((resolve, reject) => {
    // The shard script reports itself by name, so any number may be in flight.
    (window.atlasEvidenceWaiters ||= new Map()).set(file, resolve);
    if (!window.atlasEvidence) window.atlasEvidence = (name, payload) => window.atlasEvidenceWaiters.get(name)?.(payload);
    const script = document.createElement('script');
    script.src = file; script.onerror = () => { shardState.delete(file); reject(new Error('Could not load ' + file)); };
    document.head.append(script);
  }).then(inflateAside).then(unpackEvidence).then(() => { shardState.set(file, true); });
  shardState.set(file, pending);
  return pending;
}
// loadEvidence(id): that concept's text. loadEvidence(): everything (tests, saved-for-offline use).
function loadEvidence(id) {
  const index = shards();
  if (!index) return Promise.resolve();
  if (id !== undefined) { const file = shardOf(id); return file ? loadShard(file) : Promise.resolve(); }
  return index.files.reduce((chain, file) => chain.then(() => loadShard(file)), Promise.resolve()).then(() => { $('atlas-evidence')?.remove(); });
}
// Decode base64 and gzip in a worker. Hosts that disallow blob workers use the same decoder here.
function inflateAside(payload) {
  return new Promise((resolve, reject) => {
    const source = inflate.toString() + ';onmessage = async ({data}) => { try { const buffer = await inflate(data); postMessage(buffer, [buffer]); } catch { postMessage(null); } }';
    const url = URL.createObjectURL(new Blob([source], { type: 'text/javascript' }));
    const worker = new Worker(url);
    const done = buffer => { worker.terminate(); URL.revokeObjectURL(url); buffer ? resolve(buffer) : reject(new Error('Worker could not unpack')); };
    worker.onmessage = e => done(e.data);
    worker.onerror = e => { e.preventDefault(); done(null); };
    worker.postMessage(payload);
  }).catch(() => inflate(payload));
}
// One JSON row block per line (08_Tools/build_site.py): [key, rows]. Parsing a file whole stalls a phone for several frames,
// right while the camera flies to the tapped concept, so parse for a few milliseconds and let the map draw between.
async function unpackEvidence(buffer) {
  activate?.();
  const bytes = new Uint8Array(buffer), utf8 = new TextDecoder();
  rowMaps();
  const rows = { concepts: conceptMap, relationships: relationMap };
  let end = performance.now() + 4;
  for (let from = 0, to; from < bytes.length; from = to + 1) {
    to = bytes.indexOf(10, from);
    if (to < 0) to = bytes.length;
    const [key, batch] = JSON.parse(utf8.decode(bytes.subarray(from, to)));
    if (rows[key]) {
      // Concepts and relationships are already on the map: complete those records in place.
      for (const row of batch) { const target = rows[key].get(row.id); if (target) Object.assign(target, row); }
    } else {
      // A claim cited by two concepts arrives in two files: keep one copy.
      const have = (seen[key] ||= new Set((original[key] ||= []).map(r => r.id)));
      for (const row of batch) if (!have.has(row.id)) { have.add(row.id); original[key].push(row); }
    }
    if (performance.now() > end) {
      await new Promise(resolve => setTimeout(resolve));
      end = performance.now() + 4;
    }
  }
}
// Nothing is docked at rest. Search opens a panel (the bottom sheet on a phone) holding the field, Recently read and the
// branches; typing replaces them with results, and closing it gives the map back. Concepts are read in their own windows.
let searching = false;
const EASE = 'cubic-bezier(.23, 1, .32, 1)', still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
function syncPanel() { inspector.classList.toggle('shut', !mobile.matches && !searching); }
function setPanel(title) {
  searching = false; panelSerial++; panelContent.replaceChildren(); $('sheetTitle').textContent = title; $('browseBack').hidden = world.selected < 0; syncChrome();
}
// The panel under an empty search box: recently read and the main branches, or one branch the reader has stepped into.
function renderHome() {
  const host = panelContent.querySelector('.search-home'); if (!host) return;
  host.replaceChildren();
  const f = focus >= 0 ? model.nodes[focus] : null;
  if (f) {
    const up = button('', () => focusOn(f.parent), host, 'back');
    element('span', '‹', up).setAttribute('aria-hidden', 'true'); up.append(' ' + (f.parent < 0 ? 'All branches' : en(model.nodes[f.parent])));
    const h = element('h2', en(f), host); h.tabIndex = -1;
    element('p', [other(f), f.type].filter(Boolean).join(' · '), host, 'eyebrow');
    // The title is the way into the concept itself. A navigation category is only a folder, so its title stays plain.
    if (!isNav(f)) {
      h.textContent = '';
      const i = focus, open = button(en(f), () => { closeSearch(false); locate(i); }, h, 'title-open');
      element('span', '›', open, 'title-next').setAttribute('aria-hidden', 'true');
      open.setAttribute('aria-label', 'Open concept: ' + en(f));
    }
  } else {
    recentSection(host);
    element('h2', 'All branches', host, 'home-head').tabIndex = -1;
  }
  const list = element('div', '', host, 'cluster-list');
  const entries = f ? (kids[focus] || []).concat(alsoUnder(focus)) : model.nodes.filter(n => n.parent < 0).map(n => n.i);
  pageList(list, entries, i => {
    const n = model.nodes[i], leaf = !kids[i]?.length, also = !!f && n.parent !== focus;
    listButton(list, en(n), also ? 'Also classed here †' : leaf ? (other(n) || n.type) : (n.sub - 1) + ' ' + (n.sub === 2 ? 'concept' : 'concepts'),
      () => { if (!leaf) return focusOn(i); closeSearch(false); locate(i); }, { color: colorOf(n), proposed: n.status === 'proposed', badge: n.status === 'proposed' ? 'Proposed' : '', next: !leaf });
  });
  if (!f) element('p', $('count').textContent, host, 'sub');
}
// The last few concepts opened on this device, newest first.
function recentSection(parent) {
  const found = recentIds().map(id => model.index.get(id)).filter(i => i !== undefined).slice(0, 4);
  if (!found.length) return;
  const box = element('section', '', parent, 'recent'); element('h2', 'Recently read', box, 'home-head');
  const list = element('div', '', box, 'concept-list');
  for (const i of found) { const n = model.nodes[i]; listButton(list, en(n), other(n) || n.type, () => { closeSearch(false); locate(i); }, { color: colorOf(n) }); }
}
function focusOn(i) {
  focus = i < 0 ? -1 : i;
  if (searching && $('search')) { $('search').value = ''; $('search').dispatchEvent(new Event('input')); panel.scrollTop = 0; setSheet(true); }
  else openSearch({ focus: false, fresh: true });
  syncCovered(); // stepping into a branch fits it beside the panel
  if (focus < 0) world.fit(); else world.fitNodes(subtreeOf(focus));
  panelContent.querySelector('.search-home h2')?.focus({ preventScroll: true });
}
let viewMenu = null;
const viewButton = element('button', '', document.querySelector('.map-tools'), 'view-tool glass');
viewButton.type = 'button'; viewButton.setAttribute('aria-haspopup', 'dialog'); viewButton.setAttribute('aria-expanded', 'false'); viewButton.setAttribute('aria-label', 'View settings');
viewButton.innerHTML = '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 8h9M19 8h1M4 16h1M11 16h9"/><circle cx="16" cy="8" r="2.6"/><circle cx="8" cy="16" r="2.6"/></svg>';
viewButton.title = 'View settings';
function closeViewMenu(refocus = false) {
  if (!viewMenu) return;
  viewMenu.remove(); viewMenu = null; viewButton.setAttribute('aria-expanded', 'false'); if (refocus) viewButton.focus({ preventScroll: true });
}
function openViewMenu() {
  if (!model) return;
  closeSearch(false); closeQuick(false); if (mobile.matches) setSheet(false);
  viewMenu = element('div', '', $('stage'), 'view-menu glass'); viewMenu.setAttribute('role', 'dialog'); viewMenu.setAttribute('aria-label', 'View settings');
  viewButton.setAttribute('aria-expanded', 'true');
  renderSettings(viewMenu);
  viewMenu.querySelector('button')?.focus({ preventScroll: true });
}
viewButton.addEventListener('click', () => viewMenu ? closeViewMenu() : openViewMenu());
document.addEventListener('pointerdown', e => { if (viewMenu && !viewMenu.contains(e.target) && !viewButton.contains(e.target)) closeViewMenu(); }, true);
function renderSettings(view) {
  const wrap = element('div', '', view);
  const mk = (label, hint, pressed, action) => { const b = button(label, () => { const v = action(); b.setAttribute('aria-pressed', v); }, wrap, 'setting-toggle'); element('span', '', b); b.setAttribute('aria-pressed', pressed); if (hint) element('p', hint, wrap, 'setting-hint'); return b; };
  const outline = document.querySelector('.outline-tool');
  if (outline) {
    const b = button('Study mode', () => { closeViewMenu(); outline.click(); }, wrap, 'setting-toggle study-toggle'); element('span', '', b);
    b.setAttribute('aria-pressed', outline.getAttribute('aria-pressed') === 'true');
    element('p', 'Outlines and names only, where you mark what you have studied.', wrap, 'setting-hint');
  }
  mk('Relationship lines', world.state.gpu
    ? 'Draws every recorded relationship once you zoom in. All are provisional until scientifically reviewed. Selecting a concept always shows its own.'
    : 'Draws every recorded relationship once you zoom in. All are provisional until scientifically reviewed, so they are off by default. Selecting a concept always shows its own.', showLinks, () => { showLinks = !showLinks; world.setShowLinks(showLinks); return showLinks; });
  mk('Dark mode', '', dark, () => { setDark(!dark); return dark; });
  displayAdjust(wrap); // directly under Dark mode: each mode keeps its own values
  {
    element('p', 'Map theme', wrap, 'setting-hint');
    const seg = element('div', '', wrap, 'segmented map-themes'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Map theme');
    for (const [value, label] of [['painted', 'Painted'], ['towns', 'With dots'], ['dots', 'Dots']]) {
      const b = button(label, () => { setLook(value); for (const o of seg.children) o.setAttribute('aria-pressed', o === b); }, seg);
      b.dataset.look = value; b.setAttribute('aria-pressed', world.state.theme === value);
    }
  }
  if (THAI) { const sw = button('', toggleLang, wrap, 'lang-switch'); sw.setAttribute('aria-label', 'Show Thai map labels'); syncLangSwitch(sw); }
  const lg = element('div', '', view, 'legend');
  const row = (cls, text, color) => { const s = element('span', '', lg); const i = element('i', '', s, cls); if (color) i.style.cssText = 'width:.62rem;height:.62rem;border-radius:50%;' + color; s.append(text); };
  row('dot', 'Core concept (in the atlas)', 'background:var(--accent)');
  if (preview) row('', 'Proposed concept (pending editorial approval)', 'border:1.6px solid var(--accent)');
  row('l-tree', 'Parent and subtopic');
  row('l-rel', 'Relationship (provisional, not yet reviewed)');
  row('l-area', 'Shaded area: a branch or subject and its concepts');
  if (!preview) return;
  const q = original.queue, report = original.report.counts;
  const host = sectionHost; sectionHost = view;
  try {
    const sec = inspectorSection('Preview data');
    const seg = element('div', '', sec, 'segmented');
    for (const d of DATASETS) {
      const b = button('', () => { closeViewMenu(); load(d.key); }, seg); b.setAttribute('aria-pressed', current && current.key === d.key);
      const t = element('span', '', b); t.append(d.title); element('small', d.note, t);
    }
    const qs = inspectorSection('Editorial queue · not on the map');
    const box = element('div', '', qs, 'queue');
    element('p', 'Held back from the graph until the owner decides. ' + q.ontology_questions.length + ' ontology questions, ' + q.held_items.length + ' held records, ' + q.held_relationships.length + ' held relationships; ' + q.withdrawn.items + ' records and ' + q.withdrawn.relationships + ' relationships withdrawn.', box);
    element('p', report.routing['index-only, no concept'] + ' approved records have no concept yet and stay index-only. ' + (report.routing['held: ontology review open'] || 0) + ' wait on an open ontology question.', box);
    for (const o of q.ontology_questions) { const d = element('details', '', box); element('summary', o.label.en + (o.label.th ? ' · ' + o.label.th : ''), d); element('p', o.question || 'Open question.', d); }
  } finally { sectionHost = host; }
}
// Brightness and contrast: a closed drop-down under the Dark mode row, with its own values for light and dark so tuning
// one never changes the other. The CSS filter exists only while the current mode's value differs from 100%, so the
// default path costs the map nothing. The ranges stop where body text still keeps about 4.5:1 contrast.
const DISPLAY_KEY = 'geography-atlas-display', DISPLAY_RANGE = { b: [70, 130], c: [80, 130] };
let displayState = null, displayRows = null, displayReset = null;
// Each half of a slider has its own scale, so 100% sits in the middle even where the two limits differ.
const DISPLAY_STEPS = 12;
const toPosition = (k, v) => Math.round((v - 100) / Math.abs(DISPLAY_RANGE[k][+(v > 100)] - 100) * DISPLAY_STEPS);
const fromPosition = (k, p) => Math.round(100 + p / DISPLAY_STEPS * Math.abs(DISPLAY_RANGE[k][+(p > 0)] - 100));
const clampDisplay = d => ({ b: Math.min(130, Math.max(70, +d?.b || 100)), c: Math.min(130, Math.max(80, +d?.c || 100)) });
function readDisplay() {
  try {
    const d = JSON.parse(localStorage.getItem(DISPLAY_KEY) || 'null');
    if (d && (d.light || d.dark)) return { light: clampDisplay(d.light), dark: clampDisplay(d.dark) };
  } catch {}
  return { light: { b: 100, c: 100 }, dark: { b: 100, c: 100 } };
}
function syncDisplay() {
  const st = (displayState ||= readDisplay())[dark ? 'dark' : 'light'], plain = st.b === 100 && st.c === 100;
  document.documentElement.style.filter = plain ? '' : 'brightness(' + st.b + '%) contrast(' + st.c + '%)';
  if (!displayRows) return;
  for (const k of ['b', 'c']) { displayRows[k].input.value = toPosition(k, st[k]); displayRows[k].out.textContent = st[k] + '%'; displayRows[k].input.setAttribute('aria-valuetext', st[k] + ' percent'); }
  displayReset.disabled = plain;
}
function displayAdjust(parent) {
  displayState = readDisplay();
  const box = element('details', '', parent, 'display-adjust'), current = () => displayState[dark ? 'dark' : 'light'];
  element('summary', 'Brightness and contrast', box);
  displayRows = {};
  const save = () => {
    const plain = ['light', 'dark'].every(m => displayState[m].b === 100 && displayState[m].c === 100);
    try { if (plain) localStorage.removeItem(DISPLAY_KEY); else localStorage.setItem(DISPLAY_KEY, JSON.stringify(displayState)); } catch {}
    syncDisplay();
  };
  for (const [k, label] of [['b', 'Brightness'], ['c', 'Contrast']]) {
    const row = element('label', '', box, 'display-row'); element('span', label, row); const out = element('output', '', row);
    const input = document.createElement('input'); input.type = 'range'; input.min = -DISPLAY_STEPS; input.max = DISPLAY_STEPS; input.step = 1; element('span', '', row, 'display-track').append(input);
    // A drag that comes close to the middle settles on 100%; arrow keys still move one step at a time.
    let dragging = false;
    input.addEventListener('pointerdown', () => { dragging = true; });
    for (const type of ['pointerup', 'pointercancel', 'keydown']) input.addEventListener(type, () => { dragging = false; });
    input.addEventListener('input', () => { if (dragging && Math.abs(+input.value) === 1) input.value = 0; current()[k] = fromPosition(k, +input.value); save(); });
    displayRows[k] = { input, out };
  }
  displayReset = button('Reset to default', () => { current().b = current().c = 100; save(); }, box, 'display-reset');
  syncDisplay();
}
const systemDark = matchMedia('(prefers-color-scheme: dark)');
// Only a choice that differs from the device is remembered; otherwise the atlas keeps following the device.
function setDark(v) {
  try { if (v === systemDark.matches) localStorage.removeItem('geography-atlas-appearance'); else localStorage.setItem('geography-atlas-appearance', v ? 'dark' : 'light'); } catch {}
  applyDark(v);
}
systemDark.addEventListener('change', e => {
  let choice = null;
  try { choice = localStorage.getItem('geography-atlas-appearance'); } catch {}
  if (!choice) applyDark(e.matches);
});
function applyDark(v) {
  dark = v; document.documentElement.dataset.theme = v ? 'dark' : 'light';
  document.querySelector('meta[name="theme-color"]').content = v ? '#111b1b' : '#f5f4ee';
  world.setTheme(v); world.setColors(v ? BRANCH_DARK : BRANCH_LIGHT); syncDisplay();
}
// A host page (such as the private phone preview) may set the theme on the root after load; the canvas follows it.
new MutationObserver(() => { const v = document.documentElement.dataset.theme === 'dark'; if (v !== dark) { dark = v; world.setTheme(v); world.setColors(v ? BRANCH_DARK : BRANCH_LIGHT); syncDisplay(); } }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
// Every section starts open; opening or closing one applies to that section in every concept, now and later.
const sectionPrefs = loadPrefSafe('tgeo.sections');
let sectionHost = null; // a desktop concept window being filled, instead of the panel
function inspectorSection(label, startOpen = true) {
  const key = label.split(' · ')[0];
  const s = element('details', '', sectionHost || panelContent, 'inspector-section'); s.dataset.key = key; s.open = sectionPrefs[key] ?? startOpen;
  s.addEventListener('toggle', () => {
    if ((sectionPrefs[key] ?? startOpen) === s.open) return; sectionPrefs[key] = s.open; storePref('tgeo.sections', sectionPrefs);
    for (const o of document.querySelectorAll('details.inspector-section')) if (o !== s && o.dataset.key === key) o.open = s.open;
  });
  element('summary', label, s); return element('div', '', s, 'inspector-section-content');
}

// ---------------------------------------------------------------- inspector
// Fill records ingested with a single-model review carry review_level 'single-model' in Core; mark them quietly.
const PROVISIONAL_NOTE = 'Provisional: checked by AI, not yet by a person';
function isProvisional(row) { return Boolean(row) && row.review_level === 'single-model'; }
function renderReferences(id) {
  const covers = row => row.subject === id || row.related === id;
  const claims = (original.claims || []).filter(c => c.graph_policy === 'audited' && covers(c));
  const findings = (original.scientific_findings || []).filter(covers);
  if (!claims.length && !findings.length) return;
  const originals = new Map((original.finding_sources || []).map(r => [r.id, r]));
  const refs = inspectorSection('References');
  const showPages = (row, parent) => { for (const ev of row.evidence || []) { const s = sources.get(ev.source_id); element('p', [s ? s.book + ' · Vol. ' + s.volume : ev.source_id, 'PDF page ' + ev.pdf_page, ev.locator].filter(Boolean).join(' · '), parent, 'eyebrow'); } };
  if (findings.length) {
    element('h4', 'Scientific findings', refs);
    for (const f of findings) {
      const entry = element('details', '', refs); const sum = element('summary', f.statement, entry); if (isProvisional(f)) { entry.classList.add('provisional'); sum.title = PROVISIONAL_NOTE; } showPages(f, entry);
      const o = originals.get(f.id);
      if (o && o.quote && f.claim_sha256 && o.claim_sha256 === f.claim_sha256) { element('p', 'Original textbook wording · scan ' + (o.scan_status ? o.scan_status.replaceAll('_', ' ') : 'status unavailable'), entry, 'eyebrow'); element('blockquote', o.quote, entry).lang = 'th'; }
      else element('p', 'Original wording unavailable', entry, 'eyebrow');
      for (const c of f.scientific_sources || []) { if (!/^https?:\/\//i.test(c.url)) continue; const a = element('a', c.title || c.url, element('p', '', entry)); a.href = c.url; if (c.locator) a.parentElement.append(' · ' + c.locator); }
    }
  }
  if (claims.length) {
    element('h4', 'Textbook claims', refs);
    for (const c of claims) { const entry = element('details', '', refs); element('summary', c.statement, entry); if (c.quote) element('blockquote', c.quote, entry).lang = 'th'; showPages(c, entry); element('p', 'Scan verified · scientifically supported', entry, 'eyebrow'); if (c.reference_date) element('p', c.reference_date, entry); if (c.qualification) element('p', c.qualification, entry); }
  }
}
function sourceLine(k) { return [k.volume, 'PDF p.' + k.pdf_page, k.printed_page ? 'printed p.' + k.printed_page : '', k.page_id].filter(Boolean).join(' · '); }
const KIND_PLURAL = { concept: 'Definitions', example: 'Examples', figure: 'Figures', classification: 'Classifications', terminology: 'Terms', formula: 'Formulas' };
const KIND_LABEL = { concept: 'Definition', example: 'Example', figure: 'Figure', classification: 'Classification', terminology: 'Term', formula: 'Formula' };
function renderMarkdown(md, parent) { // small safe subset: ## headings, lists, paragraphs, **bold**, *italic*, [text](https://link); built with DOM nodes, never innerHTML
  const inline = (text, into) => {
    const re = /\*\*([^*]+)\*\*|\*([^*]+)\*|\[([^\]]+)\]\((https:\/\/[^)\s]+)\)/g;
    let last = 0, m;
    while ((m = re.exec(text))) {
      into.append(text.slice(last, m.index));
      if (m[1]) element('strong', m[1], into); else if (m[2]) element('em', m[2], into);
      else { const a = element('a', m[3], into); a.href = m[4]; a.target = '_blank'; a.rel = 'noopener noreferrer'; }
      last = re.lastIndex;
    }
    into.append(text.slice(last));
  };
  let list = null, para = [];
  const flush = () => { if (para.length) inline(para.join(' '), element('p', '', parent)); para = []; };
  for (const line of md.split('\n')) {
    const h = /^(#{1,4})\s+(.*)$/.exec(line), li = /^\s*[-*]\s+(.*)$/.exec(line);
    if (li) { flush(); if (!list) list = element('ul', '', parent); inline(li[1], element('li', '', list)); continue; }
    list = null;
    if (h) { flush(); element('h4', h[2], parent); } else if (!line.trim()) flush(); else para.push(line.trim());
  }
  flush();
}
function showArticle(id, parent) { // owner-authored article: its own layer, always labelled, never merged into findings
  const a = (original.owner_articles || {})[id];
  if (!a) return false;
  const box = element('section', '', parent, 'owner-article');
  element('p', a.status === 'reviewed' ? 'Owner article · reviewed' : 'Owner article · draft', box, 'owner-article-badge');
  renderMarkdown(a.body, box);
  const refs = element('div', '', box, 'description-sources');
  element('p', 'By ' + (a.author === 'grok-assisted' ? 'the owner, drafted with Grok' : 'the owner') + (a.updated ? ' · ' + a.updated : ''), refs);
  for (const s of a.sources) {
    if (/^https:\/\//.test(s.url)) { const l = element('a', s.title, refs); l.href = s.url; l.target = '_blank'; l.rel = 'noopener noreferrer'; } else element('p', s.title, refs);
    if (s.locator) refs.lastChild.append(' · ' + s.locator);
  }
  return true;
}
function showDefinition(concept, parent, linkTerms = true) {
  const description = concept.description;
  const composed = !description?.en && (concept.description_findings || []).map(id => (original.scientific_findings || []).find(f => f.id === id)?.statement).filter(Boolean).join(' ');
  const pending = !evidenceReady(concept.id) && !description?.en;
  const textLinks = description?.en && (concept.description_links || original.text_links?.[concept.id]);
  if (linkTerms && textLinks?.length) linkedText(description.en, textLinks, parent, 'definition', concept.id);
  else if (pending) skeletonLines(parent); else element('p', description?.en || composed || concept.summary || 'No description available.', parent, 'definition');
  if (!description?.en) return;
  const sources = element('div', '', parent, 'description-sources');
  for (const source of Object.values(description.sources)) {
    if (source.kind === 'wikipedia_revision') {
      const link = element('a', source.title + ' · Wikipedia revision ' + source.revision, sources);
      if (/^https:\/\/(en|th)\.wikipedia\.org\/w\/index\.php\?oldid=\d+$/.test(source.url)) {
        link.href = source.url;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
      }
      link.append(' · ' + source.license);
    } else if (source.kind === 'core_claim') {
      // The first inspector renders before the claims arrive. renderDetail
      // refreshes it after hydration, including the statement and PDF pages.
      if (!evidenceReady(concept.id)) continue;
      const claim = (original.claims || []).find(c => c.id === source.claim_id);
      if (!claim) continue;
      const record = element('details', '', sources);
      element('summary', 'Textbook claim', record);
      element('p', source.claim_id, record, 'eyebrow');
      element('p', claim.statement, record);
      for (const page of claim.evidence || []) {
        element('p', page.source_id + ' · PDF page ' + page.pdf_page, record);
      }
    }
  }
}

// ---------------------------------------------------------------- diagrams (part links; in a release each diagram is its own lazy file)
// A release ships a small index (diagram -> concepts it lists) and one file per diagram, fetched only when a concept that lists it is opened.
// Figure images are separate static files the browser fetches when the figure is drawn. Preview builds embed everything in original.diagrams.
let diagramIndex = null;
const lazyDiagrams = new Map();
function diagramEntries(id) {
  if (!diagramIndex) { const tag = $('atlas-diagrams'); diagramIndex = tag && tag.dataset.index ? JSON.parse(tag.dataset.index) : []; }
  return diagramIndex.filter(e => e.concepts.includes(id));
}
function diagramsPending(id) { return !original.diagrams && diagramEntries(id).some(e => !lazyDiagrams.has(e.id)); }
function loadDiagram(entry) {
  if (lazyDiagrams.has(entry.id)) return Promise.resolve();
  return entry.loading ||= new Promise((resolve, reject) => {
    (window.atlasDiagramWaiters ||= new Map()).set(entry.file, resolve);
    if (!window.atlasDiagram) window.atlasDiagram = (name, payload) => window.atlasDiagramWaiters.get(name)?.(payload);
    const script = document.createElement('script');
    script.src = entry.file; script.onload = () => script.remove(); script.onerror = () => { script.remove(); reject(new Error('Could not load ' + entry.file)); };
    document.head.append(script);
  }).then(inflateAside).then(buffer => { lazyDiagrams.set(entry.id, JSON.parse(new TextDecoder().decode(buffer))); }, error => { entry.loading = null; throw error; });
}
function loadDiagrams(id) { return Promise.all(diagramEntries(id).map(loadDiagram)); }
function diagramsFor(id) {
  if (original.diagrams) return original.diagrams.filter(d => d.subjects ? d.subjects.includes(id) : d.main === id || d.parts.some(p => p.concept === id));
  return diagramEntries(id).map(e => lazyDiagrams.get(e.id)).filter(Boolean);
}
function fitParts(fig) {
  const svg = fig.querySelector('svg'); if (!svg || !svg.viewBox.baseVal.width) return;
  // A figure lying on the map is scaled with the camera (and grows as it opens): size its targets from the layout, not from what is on screen.
  const box = fig.closest('.md-item') ? { width: svg.parentElement.clientWidth, height: svg.parentElement.clientHeight } : svg.getBoundingClientRect(), k = Math.min(box.width / svg.viewBox.baseVal.width, box.height / svg.viewBox.baseVal.height); if (!k) return; // the enlarged view letterboxes
  // On the map a reader zooms for a bigger target, so there a target is just its label: padded targets there cover neighbours.
  const onMap = !!fig.closest('.md-item'), minW = onMap ? 0 : 44, minH = onMap ? 0 : 36;
  const set = (r, x, y, w, h) => { r.setAttribute('x', x); r.setAttribute('y', y); r.setAttribute('width', w); r.setAttribute('height', h); };
  for (const g of fig.querySelectorAll('.part')) {
    const t = g.querySelector('text');
    if (!t || g.querySelector('polygon.hit')) { // a hotspot over a third-party image: the outline is fixed, only the tap target grows
      const b = g.querySelector('.hit').getBBox(), w = Math.max(b.width + (onMap ? 2 : 8), minW / k), h = Math.max(b.height + (onMap ? 2 : 6), minH / k);
      set(g.querySelector('.tap'), b.x + b.width / 2 - w / 2, b.y + b.height / 2 - h / 2, w, h); continue;
    }
    const b = t.getBBox();
    set(g.querySelector('.hit'), b.x - 5, b.y - 2, b.width + 10, b.height + 4);
    const w = Math.max(b.width + (onMap ? 10 : 16), minW / k), h = Math.max(b.height + (onMap ? 4 : 12), minH / k);
    set(g.querySelector('.tap'), b.x + b.width / 2 - w / 2, b.y + b.height / 2 - h / 2, w, h);
  }
}
let annotationLoader;
const inkHelpers = { element, button };
function loadInk() {
  // Classic script also works for the file:// preview. Share one request across figures.
  annotationLoader ||= new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = 'annotations.js';
    script.onload = () => resolve(window.AtlasAnnotations);
    script.onerror = () => { annotationLoader = null; reject(); };
    document.head.append(script);
  });
  return annotationLoader;
}
// Notes written on the map share the diagram ink file and store. It loads when the reader first writes, or at
// idle when this device already has notes, so it stays off the startup path.
function startNotes() {
  const open = element('button', '', document.querySelector('.map-tools'), 'note-tool glass');
  open.type = 'button'; open.title = 'Annotate'; open.setAttribute('aria-label', 'Annotate');
  open.innerHTML = '<svg class="check" aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg><svg class="pen" aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="M4 20l5-1L20 8a2 2 0 0 0 0-3l-1-1a2 2 0 0 0-3 0L5 15z M13 7l4 4"/></svg>';
  // A full-height phone sheet covers the corner buttons, so it carries its own pen.
  const inSheet = open.cloneNode(true); inSheet.classList.add('in-sheet'); $('inspector').append(inSheet);
  const launch = [open, inSheet];
  let notes;
  const load = () => notes ||= loadInk().then(ink => ink.map({
    ...inkHelpers, world, canvas, model: () => model, indexOf: id => model.index.get(id) ?? model.index.get(aliases.get(id)), launch
  })).catch(error => { notes = null; throw error; });
  api.reloadNotes = () => load().then(n => n.reload());
  for (const btn of launch) btn.onclick = () => load().then(n => n.toggle(), () => { btn.title = 'Couldn’t load the pen. Tap to retry.'; });
  let saved = false;
  try { saved = localStorage.getItem('tgeo.map-notes') === '1'; } catch {}
  if (saved) (window.requestIdleCallback || setTimeout)(() => load().catch(() => {}));
}
// Outline view: the same map as region outlines and concept names only, where study progress is marked.
function startOutline() {
  const tools = document.querySelector('.map-tools'), toggle = element('button', '', tools, 'outline-tool glass');
  tools.insertBefore(toggle, tools.querySelector('.note-tool'));
  toggle.type = 'button'; toggle.title = 'Outline view: mark what you have studied'; toggle.setAttribute('aria-label', 'Study: outline view'); toggle.setAttribute('aria-pressed', 'false');
  toggle.innerHTML = '<svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="M2 9.500l10-4.500 10 4.500-10 4.500z"/><path d="M6 11.500v4.500c3 2.500 9 2.500 12 0v-4.500M22 9.500v5"/></svg><span>Study</span>';
  // Backups carry the pen notes too, which live in the notes file's own store.
  const ink = {
    read: () => loadInk().then(async notes => ({ version: notes.version, strokes: await notes.read() })),
    merge: data => loadInk().then(async notes => { const n = await notes.merge({ version: data.version, strokes: data.strokes }); if (api.reloadNotes) await api.reloadNotes(); return n; }),
  };
  api.outline = AtlasSkeleton.create({ world, canvas, button: toggle, ink, nameOf: i => { const l = model.nodes[i].label || {}; return ((lang === 'th' && l.th) || l.en || l.th || model.nodes[i].id).trim(); } });
}
function attachInk(fig, d) {
  loadInk().then(ink => {
    if (fig.isConnected) ink.attach(fig, d);
  }, () => button('Retry loading ink', e => { e.currentTarget.remove(); attachInk(fig, d); }, fig));
}
// View state only. All representations of the same diagram use its own ID.
const diagramViews = new Map();
function buildDiagram(d, id, parent, opts) {
  const fig = element('figure', '', parent, 'diagram');
  fig.dataset.diagram = d.id;
  fig.dataset.concept = id;
  fig.innerHTML = d.svg; // generated from our own SVG sources by 08_Tools/diagrams/links.py
  zoomable(fig, { ...opts, diagram: d.id });
  // The caption starts as one line, so the picture gets the room; a tap shows the whole title and the credit.
  const cap = element('figcaption', '', fig);
  const toggle = button('', () => {
    const open = toggle.getAttribute('aria-expanded') !== 'true';
    toggle.setAttribute('aria-expanded', open); more.hidden = !open;
    const dw = fig.closest('.diagram-window'); if (dw) fitDiagramHeight(dw);
  }, cap, 'cap-toggle');
  element('span', d.title, toggle);
  toggle.setAttribute('aria-expanded', 'false');
  const more = element('div', '', cap, 'cap-more'); more.hidden = true;
  if (d.source.origin !== 'original_drawing') { const a = element('a', d.source.attribution.includes(d.source.license) ? d.source.attribution : d.source.attribution + ' · ' + d.source.license, more); a.href = d.source.source_url; a.target = '_blank'; a.rel = 'noopener noreferrer'; }
  else more.append('Original drawing, not to scale');
  for (const g of fig.querySelectorAll('.part')) {
    const part = d.parts.find(p => p.part === g.dataset.part); if (!part) continue;
    if (part.concept === id) g.classList.add('self');
    g.addEventListener('click', e => { e.stopPropagation(); peek(part, g, id); });
    g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); peek(part, g, id); } });
  }
  requestAnimationFrame(() => fitParts(fig));
  attachInk(fig, d);
  return fig;
}
// Scale a figure: pinch, ctrl/trackpad wheel or the +/− buttons; drag to pan when zoomed; double-tap/click resets.
function zoomable(fig, opts = {}) {
  const svg = fig.querySelector('svg'); if (!svg) return;
  const view = document.createElement('div'); view.className = 'zoom-view'; fig.prepend(view); view.append(svg);
  const ctl = element('div', '', view, 'zoom-ctl');
  let s = 1, tx = 0, ty = 0, pts = new Map(), pinch = null, pan = null, moved = false, lastTap = 0, quiet = false;
  let lastWidth = 0, lastHeight = 0;
  view.addEventListener('click', ev => { if (quiet) { quiet = false; ev.stopPropagation(); ev.preventDefault(); } }, true); // a pan or pinch is not a tap
  const apply = (anim) => {
    const w = view.clientWidth, h = view.clientHeight;
    if (!w || !h) return;
    lastWidth = w; lastHeight = h;
    s = clamp(s, 1, 6);
    // The picture, with any writable margins, pans as one sheet and never leaves its frame. Enlarged, the frame is
    // taller or wider than the picture, so the limits are the picture's: centred while it fits, edge to edge once it does not.
    const vb = svg.viewBox.baseVal, k = vb && vb.width ? Math.min(w / vb.width, h / vb.height) : 0;
    const pw = k ? vb.width * k : w, ph = k ? vb.height * k : h;
    const hold = (t, frame, art) => art * s <= frame + .5 ? frame * (1 - s) / 2 : clamp(t, frame - s * (frame + art) / 2, -s * (frame - art) / 2);
    tx = hold(tx, w, pw); ty = hold(ty, h, ph);
    svg.style.transition = anim && !reduced.matches ? 'transform .26s cubic-bezier(.23,1,.32,1)' : 'none';
    svg.style.transform = `translate(${tx}px, ${ty}px) scale(${s})`;
    view.classList.toggle('zoomed', s > 1.01);
    if (opts.diagram && !view.closest('.big-view')) diagramViews.set(opts.diagram, { s, x: tx / w, y: ty / h });
  };
  const zoomAt = (f, cx, cy, anim) => {
    const r = view.getBoundingClientRect();
    const x = cx - r.left, y = cy - r.top, ns = clamp(s * f, 1, 6);
    tx = x - (x - tx) * ns / s; ty = y - (y - ty) * ns / s; s = ns; apply(anim);
  };
  const reset = () => { s = 1; tx = ty = 0; apply(true); };
  const center = f => { const r = view.getBoundingClientRect(); zoomAt(f, r.left + r.width / 2, r.top + r.height / 2, true); };
  button('−', e => { e.stopPropagation(); center(1 / 1.5); }, ctl).setAttribute('aria-label', 'Zoom out of diagram');
  button('+', e => { e.stopPropagation(); center(1.5); }, ctl).setAttribute('aria-label', 'Zoom into diagram');
  button('⤢', e => { e.stopPropagation(); big?.fig === fig ? shrink() : enlarge(fig); }, ctl, 'grow').setAttribute('aria-label', 'Enlarge diagram');
  const pin = button('▲', e => { e.stopPropagation(); const id = fig.dataset.diagram; shrink(); mapDiagrams.put(id); }, ctl, 'to-map'); pin.title = 'Put on the map'; pin.setAttribute('aria-label', 'Put this diagram on the map');
  view.addEventListener('wheel', e => { if (!(e.ctrlKey || e.metaKey) && s <= 1.01) return; e.preventDefault(); if (e.ctrlKey || e.metaKey) zoomAt(Math.exp(-clamp(e.deltaY, -40, 40) * 0.012), e.clientX, e.clientY); else { tx -= e.deltaX; ty -= e.deltaY; apply(); } }, { passive: false });
  view._zoom = { get s() { return s; }, zoomAt, reset, release() { pts.clear(); pan = pinch = null; } };
  view.addEventListener('pointerdown', e => {
    if (e.target.closest('.zoom-ctl')) return;
    quiet = false; pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); moved = false;
    if (pts.size === 2 && opts.pinch === false) { pan = null; return; }
    if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), s }; pan = null; try { view.setPointerCapture(e.pointerId); } catch {} }
    else if (pts.size === 1) pan = { x: e.clientX - tx, y: e.clientY - ty, sx: e.clientX, sy: e.clientY };
  });
  view.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinch && pts.size >= 2) {
      const [a, b] = [...pts.values()], d = Math.hypot(a.x - b.x, a.y - b.y);
      const cx = (a.x + b.x) / 2, cy = (a.y + b.y) / 2;
      moved = true; zoomAt(pinch.s * d / Math.max(1, pinch.d) / s, cx, cy);
    }
    else if (pan && s > 1.01) { if (!moved && Math.hypot(e.clientX - pan.sx, e.clientY - pan.sy) < dragSlop(e, 5)) return; if (!moved) try { view.setPointerCapture(e.pointerId); } catch {} moved = true; tx = e.clientX - pan.x; ty = e.clientY - pan.y; apply(); pan.x = e.clientX - tx; pan.y = e.clientY - ty; /* pushed past an edge, it follows back at once */ }
  });
  const up = e => {
    pts.delete(e.pointerId); if (pts.size < 2) pinch = null; if (!pts.size) pan = null;
    if (moved) { quiet = true; return; }
    if (e.type === 'pointerup' && opts.dblTap !== false && !e.target.closest('.part, .zoom-ctl')) { const t = e.timeStamp; if (t - lastTap < 300) { s > 1.01 ? reset() : zoomAt(2, e.clientX, e.clientY, true); lastTap = 0; } else lastTap = t; }
  };
  view.addEventListener('pointerup', up); view.addEventListener('pointercancel', up);
  function restore() {
    if (!view.clientWidth || !view.clientHeight) return;
    const saved = diagramViews.get(opts.diagram);
    if (saved) {
      s = saved.s; tx = saved.x * view.clientWidth; ty = saved.y * view.clientHeight;
    } else if (lastWidth && lastHeight) {
      tx *= view.clientWidth / lastWidth; ty *= view.clientHeight / lastHeight;
    }
    apply();
  }
  view._zoom.restore = restore;
  const observer = new ResizeObserver(restore);
  observer.observe(view);
  return () => observer.disconnect();
}

// One diagram fills the screen. The figure itself moves there, so its labels and pen notes come with it
// and the same pen writes on it; closing puts it back where it was, at the zoom it had there.
let big = null;
// Opening, closing, resizing and dragging never leave text selected: iPadOS would otherwise paint the whole box blue.
let calmTimer = 0;
function calm(ms) {
  getSelection()?.removeAllRanges(); document.body.classList.add('calm'); clearTimeout(calmTimer);
  if (ms) calmTimer = setTimeout(() => document.body.classList.remove('calm'), ms);
}
document.addEventListener('selectstart', e => { if (document.body.matches('.calm, .enlarged')) e.preventDefault(); });
function enlarge(fig) {
  shrink(); closePeek(); calm(600);
  const view = fig.querySelector('.zoom-view'), key = fig.dataset.diagram;
  const box = element('section', '', $('stage'), 'big-view'); box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Enlarged diagram');
  button('×', shrink, element('header', '', box), 'win-close').setAttribute('aria-label', 'Close enlarged diagram');
  const hold = document.createElement('div'); hold.style.height = fig.offsetHeight + 'px';
  const saved = diagramViews.get(key);
  view._zoom.reset(); diagramViews.delete(key);
  fig.replaceWith(hold); box.append(fig);
  big = { box, fig, hold, key, saved };
  document.body.classList.add('enlarged');
  fig.querySelector('.grow')?.setAttribute('aria-label', 'Close enlarged diagram');
  requestAnimationFrame(() => fitParts(fig));
}
function shrink() {
  if (!big) return;
  const { box, fig, hold, key, saved } = big, view = fig.querySelector('.zoom-view');
  big = null; closePeek(); calm(600); view._zoom.reset();
  if (saved) diagramViews.set(key, saved); else diagramViews.delete(key);
  if (hold.isConnected) hold.replaceWith(fig); // otherwise the concept was redrawn meanwhile and has its own copy
  box.remove(); document.body.classList.remove('enlarged');
  fig.querySelector('.grow')?.setAttribute('aria-label', 'Enlarge diagram');
  requestAnimationFrame(() => { if (fig.isConnected) { const dw = fig.closest('.diagram-window'); if (dw) fitDiagramHeight(dw); view._zoom.restore(); fitParts(fig); } });
}
addEventListener('hashchange', shrink);

// The concept box points to its diagrams on the map instead of repeating the picture. The figures in the box (with their
// window, floating card and enlarge view) are switched off rather than removed while the map version is on trial.
function panelFigures() { try { return localStorage.getItem('tgeo.panel-figures') === '1'; } catch { return false; } }
function diagramLinks(id, parent) {
  for (const d of original.diagrams ? diagramsFor(id) : diagramEntries(id)) {
    const link = button('', () => mapDiagrams.put(d.id), parent, 'diagram-link'); link.dataset.diagram = d.id;
    element('i', '▲', link).setAttribute('aria-hidden', 'true'); element('span', d.title || 'Diagram', link); element('small', 'Show on map', link);
  }
}
function renderDiagrams(id, parent, win) {
  if (!panelFigures()) return diagramLinks(id, parent);
  if (diagramsPending(id)) {
    const sk = element('span', '', parent, 'skeleton figure');
    loadDiagrams(id).then(() => {
      sk.remove();
      if (parent.isConnected && Boolean(win) !== mobile.matches) renderDiagrams(id, parent, win);
    }).catch(() => sk.remove());
    return;
  }
  const list = diagramsFor(id);
  if (mobile.matches) { // phone: inline under the description; lift one out to float it over the map
    const lifted = pip && !pip.hidden ? list.find(d => d === pipList[0]) : null;
    if (pip && !lifted) pip.hidden = true;
    if (lifted) showPip([lifted], id, true);
    for (const d of list) { if (d === lifted) dockSlot(d, id, parent, clamp(Math.round(parent.clientWidth * aspectOf(d)), 120, 320)); else element('span', 'Diagram', inlineDiagram(d, id, parent), 'media-tag'); }
    const active = parent.querySelector('figure[data-diagram="' + sheetDiagram + '"]');
    if (active) requestAnimationFrame(() => { if (active.isConnected) panel.scrollTop += active.getBoundingClientRect().top - panel.getBoundingClientRect().top - 8; });
    return;
  }
  if (!win) return;
  const returning = list.some(d => d.id === sheetDiagram);
  sideDiagram(win, list, id, !win._folded || returning);
  for (const d of list) {
    const row = button('', () => {
      win._folded = false;
      sideDiagram(win, list, id, true, true);
      const figure = win._diagram?.querySelector('figure[data-diagram="' + d.id + '"]');
      if (figure) {
        figure.parentElement.scrollTop = figure.offsetTop - figure.parentElement.offsetTop;
        figure.querySelector('.zoom-view')._zoom.restore();
      }
    }, parent, 'diagram-thumb');
    row.dataset.diagram = d.id;
    const t = element('span', '', row, 'thumb-svg'); t.innerHTML = d.svg; t.querySelectorAll('[tabindex]').forEach(x => x.removeAttribute('tabindex'));
    element('span', d.title, row); element('span', 'Open', row, 'media-tag');
  }
}
// Late-content placeholders. They fade in only after 150 ms (CSS), so content that arrives at once never shows one.
function skeletonLines(parent) { const box = element('div', '', parent, 'skeleton-lines'); box.setAttribute('aria-busy', 'true'); for (let k = 0; k < 4; k++) element('span', '', box, 'skeleton'); return box; }
// GeoLab as a picture, like a diagram: a still of the simulation that opens the lab. Nothing runs until it is tapped.
function labTile(asset, parent) {
  const stem = asset.file.replace(/^geolab\//, '').replace(/\.html$/, '');
  const tile = button('', () => openLab(asset), parent, 'lab-tile'); tile.setAttribute('aria-label', 'Open ' + asset.caption_en + ', an interactive simulation');
  const poster = element('span', '', tile, 'poster');
  for (const theme of ['light', 'dark']) { const img = element('img', '', poster, theme); img.alt = ''; img.loading = 'lazy'; img.decoding = 'async'; img.width = 800; img.height = 500; img.onload = () => img.classList.add('ready'); img.onerror = () => img.remove(); img.src = 'geolab/posters/' + stem + '-' + theme + '.webp'; }
  element('span', 'GeoLab', poster, 'media-tag'); element('span', '', poster, 'play');
  const cap = element('span', '', tile, 'cap'); element('span', asset.caption_en, cap); element('small', 'Interactive simulation · tap to run', cap);
  return tile;
}

// ---------------------------------------------------------------- desktop: concept windows
// Concepts are read in one draggable, resizable window: opening another replaces its contents,
// and Back returns. "Keep open" holds a window, so the next concept opens beside it. A diagram opens in a second window. Offsets and sizes are remembered.
const conceptWins = new Map(), MAX_WINS = 6;
function freeArea() {
  const stage = $('stage').getBoundingClientRect(), m = 12;
  const box = sel => { const e = document.querySelector(sel); if (!e || e.hidden || !e.offsetParent) return null; const r = e.getBoundingClientRect(); return r.width ? r : null; };
  const tops = [box('.brand'), box('#searchTrigger')].filter(Boolean).map(r => r.bottom), lows = [box('.map-tools')].filter(Boolean).map(r => r.top);
  return { stage, m, left: stage.left + (world.state ? world.state.left : 0) + m, right: stage.right - m, top: Math.max(stage.top, ...tops) + m, bottom: Math.min(stage.bottom, ...lows) - m };
}
function frontWin(w) {
  for (const o of conceptWins.values()) o.classList.toggle('front', o === w);
  w.style.zIndex = ++topZ; if (w._diagram && !w._diagram.hidden) w._diagram.style.zIndex = topZ; if (w._lab) w._lab.style.zIndex = topZ;
}
// ---- Smart placement: nothing is hard-coded to a corner. Every new window scores candidate rectangles and takes the best:
// a heavy penalty for covering the clicked node (plus padding), penalties for overlapping open windows or the open search
// panel, a penalty for leaving the free area, and a small pull toward where it wants to be (the corner for a concept,
// beside its concept window for a diagram). Windows the reader has already moved are never touched; only new ones are placed.
const NODE_PAD = 64;
let nodeBias = { x: 0, y: 0 };
function nodeSpot(i) {
  const S = world.state, st = $('stage').getBoundingClientRect();
  if (i < 0 || !S) return null;
  if (!S.anim) { nodeBias = { x: 0, y: 0 }; const p = world.position(i); return { x: st.left + p.x, y: st.top + p.y }; } // camera at rest: the real position
  return { x: st.left + S.W / 2 + S.left / 2 + nodeBias.x, y: st.top + (S.top + S.H - S.inset) / 2 + nodeBias.y }; // still flying: it will end at the middle (or where we pan it to)
}
// When a window covers the node, slide the map to the nearest spot where the node (plus padding) is clear of every window.
function panNodeClear(i) {
  const S = world.state, node = nodeSpot(i); if (!S || !node) return;
  const a = freeArea(), others = obstacles(null);
  const clear = (x, y, pad) => others.every(o => !overlapArea({ l: x - pad, r: x + pad, t: y - pad, b: y + pad }, o));
  let best = null;
  for (const pad of [NODE_PAD, 40, 22]) { // crowded screen: settle for less breathing room around the node rather than none
    if (clear(node.x, node.y, pad)) return;
    for (let x = a.left + pad; x <= a.right - pad; x += 16) for (let y = a.top + pad; y <= a.bottom - pad; y += 16) if (clear(x, y, pad)) { const d = Math.hypot(x - node.x, y - node.y); if (!best || d < best.d) best = { x, y, d }; }
    if (best) break;
  }
  if (!best) return;
  const z = S.anim ? Math.exp(S.anim.lz) : S.cam.z, c = S.anim ? S.anim : S.cam, sx = best.x - node.x, sy = best.y - node.y;
  nodeBias = { x: nodeBias.x + sx, y: nodeBias.y + sy };
  world.flyTo({ x: c.x - sx / z, y: c.y - sy / z, z });
}
const overlapArea = (a, b) => Math.max(0, Math.min(a.r, b.r) - Math.max(a.l, b.l)) * Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t));
function layoutRect(e) { // where the window rests, ignoring any entry animation in flight
  const st = $('stage').getBoundingClientRect(), p = e._pos || { x: 0, y: 0 }, l = st.left + e.offsetLeft + p.x, t = st.top + e.offsetTop + p.y;
  return { left: l, top: t, right: l + e.offsetWidth, bottom: t + e.offsetHeight };
}
function obstacles(except) {
  const out = [];
  for (const w of conceptWins.values()) for (const e of [w, w._diagram, w._lab]) if (e && e !== except && !e.hidden) { const r = layoutRect(e); out.push({ l: r.left, r: r.right, t: r.top, b: r.bottom }); }
  if (inspector.offsetParent) { const r = inspector.getBoundingClientRect(); out.push({ l: r.left, r: r.right, t: r.top, b: r.bottom }); }
  return out;
}
function scoreRect(c, a, node, others, want) {
  let s = 0;
  const area = (c.r - c.l) * (c.b - c.t);
  if (node) s += 1e4 * (overlapArea(c, { l: node.x - NODE_PAD, r: node.x + NODE_PAD, t: node.y - NODE_PAD, b: node.y + NODE_PAD }) > 0 ? 1 : 0);
  for (const o of others) s += 400 * overlapArea(c, o) / area;
  const out = Math.max(0, a.left - c.l) + Math.max(0, c.r - a.right) + Math.max(0, a.top - c.t) + Math.max(0, c.b - a.bottom);
  s += 40 * out;
  if (want) s += 0.01 * Math.hypot(c.l - want.x, c.t - want.y);
  return s;
}
function bestRect(cands, a, node, others, want) {
  let best = null;
  for (const c of cands) { const sc = scoreRect(c, a, node, others, want) + (c.cost || 0); if (!best || sc < best.score) best = { ...c, score: sc }; }
  return best;
}
function placeAt(el, rect, from) { // position in the stage, then ease out from the node
  const st = $('stage').getBoundingClientRect();
  Object.assign(el.style, { left: (rect.l - st.left) + 'px', top: (rect.t - st.top) + 'px', right: 'auto' });
  el._pos = null; el.style.translate = '';
  if (!from || matchMedia('(prefers-reduced-motion: reduce)').matches || !el.animate) return;
  const dx = from.x - (rect.l + rect.r) / 2, dy = from.y - (rect.t + rect.b) / 2;
  el.animate([{ transform: `translate(${dx * 0.35}px, ${dy * 0.35}px) scale(.82)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 260, easing: 'cubic-bezier(.23, 1, .32, 1)' });
}
function placeConcept(w, i, width, height) {
  const a = freeArea(), node = nodeSpot(i), others = obstacles(w), cands = [];
  const wantX = a.right - width, wantY = a.top, want = { x: wantX, y: wantY };
  for (let x = a.left; x <= a.right - width + 0.5; x += 32) for (let y = a.top; y <= a.bottom - height + 0.5; y += 32) cands.push({ l: x, t: y, r: x + width, b: y + height });
  for (let k = 0; k < conceptWins.size + 1; k++) cands.push({ l: wantX - k * 30, t: wantY + k * 30, r: wantX - k * 30 + width, b: wantY + k * 30 + height, cost: -3 }); // cascade
  if (!cands.length) cands.push({ l: a.left, t: a.top, r: a.left + width, b: a.top + height });
  const b = bestRect(cands, a, node, others, want);
  w._sized = false; w.style.width = width + 'px'; w.style.height = height + 'px';
  placeAt(w, b, node);
}
function placeDiagram(dw, win, i, width, height) { // adjacent to its concept window (left, else right, else below), clear of the node and of other windows
  const a = freeArea(), node = nodeSpot(i), r = layoutRect(win), others = obstacles(dw), cands = [], g = 10;
  const widths = [...new Set([width, Math.min(width, 560), touch.matches ? Math.min(width, 320) : 320])].filter(v => v <= a.right - a.left);
  for (const w of widths) {
    const h = Math.min(height, a.bottom - a.top), shrink = (width - w) * 0.2;
    for (const dy of [0, -80, 80, -160, 160]) for (const side of ['l', 'r']) {
      const l = side === 'l' ? r.left - g - w : r.right + g, t = r.top + dy;
      cands.push({ l, t, r: l + w, b: t + h, cost: shrink + Math.abs(dy) * 0.05 });
    }
    for (const dx of [0, -120, 120]) { const l = r.left + dx; cands.push({ l, t: r.bottom + g, r: l + w, b: r.bottom + g + h, cost: shrink + 30 }); cands.push({ l, t: r.top - g - h, r: l + w, b: r.top - g, cost: shrink + 30 }); }
  }
  // anywhere else on the map, so long as it stays near its concept window (the node may sit between the two)
  const gapTo = (l, t, w, h) => Math.hypot(Math.max(0, r.left - (l + w), l - r.right), Math.max(0, r.top - (t + h), t - r.bottom));
  for (const w of widths) { const h = Math.min(height, a.bottom - a.top);
    for (let x = a.left; x <= a.right - w + 0.5; x += 32) for (let y = a.top; y <= a.bottom - h + 0.5; y += 32) cands.push({ l: x, t: y, r: x + w, b: y + h, cost: (width - w) * 0.2 + gapTo(x, y, w, h) * 0.08 }); }
  // iPad: keep the pair together on first open as well as on thumbnail taps.
  // panNodeClear can move the selected node without changing the zoom.
  const beside = cands.filter(c => (c.r <= r.left - g || c.l >= r.right + g) &&
    c.l >= a.left && c.r <= a.right && c.t >= a.top && c.b <= a.bottom);
  return bestRect(touch.matches && beside.length ? beside : cands, a, node, others, null);
}
// Put another concept in an existing window (by default the one not held open). Going back does not remember where it was.
function reuseWin(i, w = [...conceptWins.values()].find(o => !o._kept), remember = true) {
  if (!w) return null;
  const from = w._i;
  closePeek(); w._diagram?.remove(); w._diagram = null; closeLabsOf(w); w._folded = false;
  conceptWins.delete(from); conceptWins.set(i, w); w._i = i; w._body.scrollTop = 0;
  const t = selTrail.indexOf(from); if (t >= 0) selTrail.splice(t, 1);
  if (remember) { w._history.push(from); if (w._history.length > 30) w._history.shift(); }
  return w;
}
function goBack(w) {
  const prev = w._history.pop(); if (prev === undefined) return false;
  if (!conceptWins.has(prev)) reuseWin(prev, w, false);
  world.select(prev, { silent: true }); openConceptWin(prev);
  const p = world.position(prev), r = canvas.getBoundingClientRect(), m = 48;
  if (p.x < m || p.y < m || p.x > r.width - m || p.y > r.height - m) world.flyTo({ ...world.worldPosition(prev), z: world.camera.z });
  syncChrome();
  return true;
}
function openConceptWin(i) {
  let w = conceptWins.get(i);
  if (!w) w = reuseWin(i);
  if (!w) {
    if (conceptWins.size >= MAX_WINS) closeConceptWin(conceptWins.keys().next().value); // the oldest makes way
    w = element('section', '', $('stage'), 'concept-window glass'); w.setAttribute('role', 'dialog');
    w._history = [];
    const bar = element('header', '', w, 'drag-handle');
    w._back = button('‹ Back', () => goBack(w), bar, 'win-back'); w._back.setAttribute('aria-label', 'Back to the previous concept');
    element('b', '', bar);
    const keep = button('Keep open', () => {
      w._kept = !w._kept; keep.setAttribute('aria-pressed', String(w._kept)); keep.textContent = w._kept ? 'Kept open' : 'Keep open';
      if (!w._kept) for (const o of [...conceptWins.values()]) if (o !== w && !o._kept) closeConceptWin(o._i); // back to one reading window
    }, bar, 'win-keep');
    keep.setAttribute('aria-pressed', 'false'); keep.title = 'Keep this window, so the next concept opens beside it';
    button('×', () => closeConceptWin(w._i), bar, 'win-close').setAttribute('aria-label', 'Close concept');
    w._body = element('div', '', w, 'concept-body'); w._i = i;
    const a = freeArea(), size = loadPref('tgeo.size.concept');
    const width = Math.min(size ? size.w : touch.matches ? 300 : 400, a.right - a.left), height = Math.max(240, Math.min(size ? size.h : 9999, a.bottom - a.top));
    placeConcept(w, i, width, height);
    conceptWins.set(i, w);
    draggable(w, 'concept', bar, null, false);
    makeResizable(w, { place: (el, x, y) => place(el, x, y), onEnd: clampInto, enabled: () => !mobile.matches });
    w.addEventListener('pointerdown', () => { frontWin(w); if (world.selected !== w._i) world.select(w._i, { silent: true }); noteSel(w._i); });
    new ResizeObserver(() => { if (w.isConnected && w.offsetWidth && w._sized) storePref('tgeo.size.concept', { w: w.offsetWidth, h: w.offsetHeight }); w._sized = true; }).observe(w);
    requestAnimationFrame(() => clampInto(w));
  }
  w._back.hidden = !w._history.length;
  w.querySelector('header b').textContent = en(model.nodes[i]); w.setAttribute('aria-label', en(model.nodes[i]));
  frontWin(w); noteSel(i);
  sectionHost = w._body; try { renderDetail(i, w._body, w); } finally { sectionHost = null; }
  panNodeClear(i); // after the diagram window has found its place too
}
// Selection trail: deselecting returns to the concept that was selected before, and the camera stays unless that node is off screen.
const selTrail = [];
function noteSel(i) { const k = selTrail.indexOf(i); if (k >= 0) selTrail.splice(k, 1); selTrail.push(i); }
function stepBack(cur = world.selected) {
  const k = selTrail.indexOf(cur); if (k >= 0) selTrail.splice(k, 1);
  let prev = -1; while (selTrail.length) { const c = selTrail.pop(); if (conceptWins.has(c) && c !== cur) { prev = c; break; } }
  const reading = [...conceptWins.values()].find(w => !w._kept);
  if (prev < 0 && reading?._history.length && goBack(reading)) return;
  if (prev < 0) { world.select(-1, { silent: true }); syncChrome(); return; } // nothing earlier: just deselect, the camera stays where it is
  world.select(prev, { silent: true }); noteSel(prev); frontWin(conceptWins.get(prev));
  const p = world.position(prev), r = canvas.getBoundingClientRect(), m = 48;
  if (p.x < m || p.y < m || p.x > r.width - m || p.y > r.height - m) world.flyTo({ ...world.worldPosition(prev), z: world.camera.z }); // interruptible spring, same zoom
  syncChrome();
}
function closeConceptWin(i) {
  const w = conceptWins.get(i); if (!w) return;
  const t = selTrail.indexOf(i); if (t >= 0) selTrail.splice(t, 1);
  sheetHistory = sheetHistory.filter(c => c !== i);
  closePeek(); w._diagram?.remove(); closeLabsOf(w); w.remove(); conceptWins.delete(i);
  if (world.selected === i) { // the selection goes back to the previous concept, if one is still open; the camera stays
    const prev = [...selTrail].reverse().find(c => conceptWins.has(c));
    if (prev !== undefined) { world.select(prev, { silent: true }); noteSel(prev); } else world.select(-1, { silent: true });
  }
  const last = [...conceptWins.values()].sort((a, b) => (+b.style.zIndex || 0) - (+a.style.zIndex || 0))[0];
  if (last) frontWin(last);
}
// Until the reader resizes it, a diagram window is only as tall as its figures and captions (never taller than it started).
function fitDiagramHeight(dw) {
  if (dw._manual || dw.hidden) return;
  const body = dw.querySelector('.diagram-body'), bar = dw.querySelector('header'); if (!body || !bar) return;
  const f = body.style.flex, h = body.style.height; body.style.flex = 'none'; body.style.height = 'auto';
  const need = Math.ceil(bar.offsetHeight + body.offsetHeight);
  body.style.flex = f; body.style.height = h;
  const max = dw._maxH || (dw._maxH = dw.offsetHeight);
  const target = Math.max(parseFloat(dw.style.minHeight) || 0, Math.min(need, max, innerHeight - 8 - dw.getBoundingClientRect().top)); // widening it never grows it past the screen
  if (Math.abs(target - dw.offsetHeight) > 1) dw.style.height = target + 'px';
}
// iPad: only an explicit fold leaves the concept with just its thumbnail. PC: it opens by itself only where it fits beside the concept.
function sideDiagram(win, list, id, open, asked) {
  let dw = win._diagram;
  if (!list.length) { dw?.remove(); win._diagram = null; return; }
  const key = list.map(d => d.id || d.title).join('|');
  if (!dw) { // the same diagram is already open for another concept: bring that window forward instead of opening a second one
    for (const o of conceptWins.values()) {
      const od = o !== win && o._diagram; if (!od || od._dkey !== key) continue;
      if (open) od.querySelectorAll('figure.diagram').forEach(fig => { fig.dataset.concept = id; });
      if (open) { od.hidden = false; od.style.zIndex = ++topZ; od.classList.add('nudge'); setTimeout(() => od.classList.remove('nudge'), 500); requestAnimationFrame(() => { clampInto(od); od.querySelectorAll('figure.diagram').forEach(fitParts); }); }
      return;
    }
  }
  if (!dw) {
    if (!open) return;
    const a = freeArea(), r = win.getBoundingClientRect(), size = loadPref('tgeo.size.diagram');
    const compact = touch.matches;
    const preferred = compact ? clamp(innerWidth * .31, 320, 380) : 720;
    const width = Math.min(size?.w || preferred, a.right - a.left);
    const height = compact ? Math.min(innerHeight * .62, size?.h || 520) : Math.max(220, Math.min(560, r.height));
    const spot = placeDiagram(null, win, win._i, width, height);
    if (!compact && spot.score > 250 && !asked) return; // nowhere good beside it: the thumbnail in the text opens it on request
    dw = win._diagram = element('section', '', $('stage'), 'diagram-window glass'); dw.setAttribute('aria-label', 'Diagram'); dw._dkey = key;
    const bar = element('header', '', dw, 'drag-handle'); element('b', '', bar);
    button('×', () => foldDiagram(win), bar, 'win-close').setAttribute('aria-label', 'Close diagram');
    const images = element('div', '', dw, 'diagram-body');
    dw._activeDiagram = list[0].id;
    images.addEventListener('scroll', () => { dw._activeDiagram = visibleDiagram(dw) || dw._activeDiagram; });
    dw.style.width = (spot.r - spot.l) + 'px'; dw.style.height = (spot.b - spot.t) + 'px';
    placeAt(dw, spot, nodeSpot(win._i));
    draggable(dw, 'cdiagram', bar, null, false);
    // Sizing the height by hand ends the fit-to-picture at once, or the fit would fight the finger and the window would jump.
    makeResizable(dw, { min: [300, 200] /* narrower, the caption wraps into a tower */, place: (el, x, y) => place(el, x, y), onStart: (el, dir) => { if (/[ns]/.test(dir)) el._manual = true; }, onEnd: el => { el._manual = true; clampInto(el); }, enabled: () => !mobile.matches });
    new ResizeObserver(() => { if (!dw.hidden && dw.offsetWidth) { dw.querySelectorAll('figure.diagram').forEach(fitParts); fitDiagramHeight(dw); if (dw._sized && dw._manual) storePref('tgeo.size.diagram', { w: dw.offsetWidth, h: dw.offsetHeight }); dw._sized = true; } }).observe(dw);
  }
  const body = dw.querySelector('.diagram-body');
  if (dw._id !== id) { closePeek(); body.replaceChildren(); for (const d of list) { const fig = buildDiagram(d, id, body), ctl = fig.querySelector('.zoom-ctl'); if (ctl) { fig.classList.add('ctl-out'); fig.append(ctl); } } dw._id = id; /* zoom buttons sit beside the caption, never over a label */ }
  dw.querySelector('header b').textContent = list.length === 1 ? list[0].title : list.length + ' diagrams';
  if (open) {
    dw.hidden = false; dw.style.zIndex = ++topZ;
    body.querySelectorAll('figure.diagram').forEach(fig => { fig.dataset.concept = id; });
    const active = body.querySelector('figure[data-diagram="' + sheetDiagram + '"]');
    requestAnimationFrame(() => {
      if (!dw.isConnected || dw.hidden || mobile.matches) return;
      fitDiagramHeight(dw); clampInto(dw);
      if (touch.matches && world.selected === win._i) panNodeClear(win._i);
      if (active) body.scrollTop = active.offsetTop - body.offsetTop;
      body.querySelectorAll('figure.diagram').forEach(fig => {
        fig.querySelector('.zoom-view')._zoom.restore();
        fitParts(fig);
      });
    });
  }
}

function foldDiagram(win) {
  const dw = win._diagram;
  if (!dw || dw.hidden) return;
  closePeek();
  if (!touch.matches) { dw.hidden = true; return; } // PC: the window closes; selecting the concept again brings it back
  const from = dw.getBoundingClientRect(), id = visibleDiagram(dw) || dw.querySelector('figure')?.dataset.diagram;
  const thumb = win.querySelector('.diagram-thumb[data-diagram="' + id + '"]');
  win._folded = true;
  sheetDiagram = null;
  dw.hidden = true;
  if (!thumb) return;
  thumb.closest('details')?.setAttribute('open', '');
  thumb.scrollIntoView({ block: 'nearest' });
  thumb.focus({ preventScroll: true });
  if (reduced.matches) return;
  // Animate a noninteractive copy. The real window keeps its scroll and zoom.
  const r = thumb.querySelector('.thumb-svg').getBoundingClientRect();
  const copy = dw.cloneNode(true);
  copy.inert = true; copy.hidden = false;
  Object.assign(copy.style, { position: 'fixed', left: from.x + 'px', top: from.y + 'px',
    translate: 'none', transformOrigin: '0 0', pointerEvents: 'none', zIndex: ++topZ });
  document.body.append(copy);
  copy.animate([{ transform: 'none' }, { transform: 'translate(' + (r.x-from.x) + 'px,' + (r.y-from.y)
    + 'px) scale(' + r.width/from.width + ',' + r.height/from.height + ')', opacity: .35 }],
    { duration: 210, easing: 'ease-out' }).finished.finally(() => copy.remove());
}
function visibleDiagram(host) {
  const bounds = host.getBoundingClientRect();
  let best = 0, id = null;
  for (const f of host.querySelectorAll('figure[data-diagram]')) {
    const r = f.getBoundingClientRect();
    const h = Math.min(r.bottom, bounds.bottom, innerHeight) - Math.max(r.top, bounds.top, 0);
    if (h > best) { id = f.dataset.diagram; best = h; }
  }
  return id;
}

// Phone, inline: the diagram sits in the text at full width and pinches in place.
// Hold it briefly and it lifts (grows a little, the phone ticks) and follows the finger as a card; drop it on its
// dashed slot to put it back, anywhere else to float it. The corner button does the same without a gesture.
const HOLD_MS = 240;
let hapticEl = null;
function haptic() { // Android vibrates; iOS Safari has no vibrate(), but toggling a native switch control ticks (iOS 18+)
  if (navigator.vibrate) { navigator.vibrate(8); return; }
  if (!hapticEl) {
    hapticEl = element('label', '', document.body, 'haptic'); hapticEl.setAttribute('aria-hidden', 'true');
    const box = document.createElement('input'); box.type = 'checkbox'; box.setAttribute('switch', ''); box.tabIndex = -1; hapticEl.append(box);
  }
  hapticEl.click();
}
function inlineDiagram(d, id, parent, before) {
  const fig = buildDiagram(d, id, parent); if (before) before.replaceWith(fig);
  fig.style.setProperty('--figure-aspect', aspectOf(d));
  fig.classList.add('inline');
  const view = fig.querySelector('.zoom-view'); if (!view) return fig;
  const lift = button('', e => { e.stopPropagation(); liftDiagram(d, id, fig); }, view, 'lift');
  lift.setAttribute('aria-label', 'Float this diagram over the map'); lift.title = 'Float over the map';
  let hold = 0, at = null, from = null, lifted = false;
  const cancel = () => { clearTimeout(hold); hold = 0; at = null; view.classList.remove('pressing'); };
  view.addEventListener('pointerdown', e => {
    // A writing finger must not lift the card it is writing on.
    if (document.body.classList.contains('finger-ink') || e.target.closest('.zoom-ctl, .lift') || view.closest('.big-view') || !e.isPrimary || (view._zoom?.s || 1) > 1.01) return;
    at = from = { x: e.clientX, y: e.clientY }; lifted = false; view.classList.add('pressing');
    hold = setTimeout(() => { hold = 0; view.classList.remove('pressing'); if (!at || !fig.isConnected) return; lifted = true; haptic(); liftDiagram(d, id, fig, e.pointerId, at); }, HOLD_MS);
  });
  view.addEventListener('pointermove', e => { if (hold && from && Math.hypot(e.clientX - from.x, e.clientY - from.y) > 10) cancel(); else if (at) at = { x: e.clientX, y: e.clientY }; }); // moving first scrolls the text
  view.addEventListener('contextmenu', e => { if (at || lifted) e.preventDefault(); }); // no callout menu under a held finger
  view.addEventListener('pointerup', cancel); view.addEventListener('pointercancel', cancel);
  view.addEventListener('touchmove', e => { if (lifted) e.preventDefault(); }, { passive: false }); // once lifted, the finger drags the card, not the text
  view.addEventListener('touchend', () => { lifted = false; });
  return fig;
}
function dockSlot(d, id, parent, height) { // the diagram's place in the text while it floats: drop the card here, or tap Put back
  const slot = element('div', '', parent, 'diagram-slot');
  slot.style.height = height + 'px';
  element('span', 'Drop here to put it back', slot).title = d.title;
  button('Put back', () => dockDiagram(), slot).setAttribute('aria-label', 'Put the diagram back in the text');
  slot._diagram = d; slot._id = id;
  return slot;
}
function liftDiagram(d, id, fig, pointerId, at) {
  closePeek();
  const r = fig.querySelector('.zoom-view').getBoundingClientRect(), parent = fig.parentNode;
  fig.replaceWith(dockSlot(d, id, parent, r.height)); // same height, so the text does not jump
  pipPrefs.tucked = null; pipPrefs.w = clamp(r.width / innerWidth, PIP_MIN, pipMax());
  showPip([d], id); pipPos.x = r.left - 4; pipPos.y = r.top - 4; placePip();
  if (pointerId !== undefined && at) pip._grab(pointerId, at); // the finger keeps dragging the card it just lifted
  else { setPipWidth(liftWidth(), true); savePip(); }
}
function dockDiagram() {
  if (!pip) return; closePeek(); pip.hidden = true; pip.classList.remove('lifted');
  const slot = panel.querySelector('.diagram-slot'); if (slot) inlineDiagram(slot._diagram, slot._id, slot.parentNode, slot);
}

// ---------------------------------------------------------------- phone: floating diagram card
// One surface, no modes: drag or throw the card to a corner, tuck it off an edge, and pinch it.
// Pinching out first grows the card to full width, then zooms inside the diagram; pinching in undoes it in reverse.
let pip = null, pipList = [], pipId = null;
const pipPrefs = Object.assign({ corner: 'br', w: 0.46, small: 0.46, tucked: null }, loadPrefSafe('tgeo.pip'));
function loadPrefSafe(k) { try { return JSON.parse(localStorage.getItem(k)) || {}; } catch { return {}; } }
function savePip() { try { localStorage.setItem('tgeo.pip', JSON.stringify(pipPrefs)); } catch {} }
function aspectOf(d) { const m = /viewBox="[\d.\s-]*?([\d.]+)\s+([\d.]+)"/.exec(d.svg); return m ? +m[2] / +m[1] : .7; }
const PIP_MIN = .3, pipMax = () => (innerWidth - 20) / innerWidth;
// Leave room to move the card in Split View. Double-tap still expands it.
function liftWidth() { return Math.min(pipMax(), 310 / innerWidth, .68, innerHeight * .48 / (pip._aspect * innerWidth)); }
const pipZoom = () => pip && pip.querySelector('.zoom-view')?._zoom;
function showPip(list, id, keep) {
  pipList = list; pipId = id;
  if (!list.length) { if (pip) pip.hidden = true; return; }
  if (!pip) buildPip();
  const body = pip.querySelector('.pip-body'); body.replaceChildren();
  buildDiagram(list[0], id, body, { pinch: false, dblTap: false });
  pip._aspect = aspectOf(list[0]); pip.hidden = false; sizePip(); if (!keep) snapPip(0, 0, true);
  requestAnimationFrame(() => body.querySelectorAll('figure.diagram').forEach(fitParts));
}
function pipRect() { const w = clamp(pipPrefs.w, PIP_MIN, pipMax()) * innerWidth; return { w, h: w * (pip._aspect || .7) + 8 }; }
function sizePip(anim) {
  const { w, h } = pipRect(); pip.classList.toggle('full', pipPrefs.w >= pipMax() - .005);
  pip.style.transition = anim && !reduced.matches ? 'width .3s cubic-bezier(.23,1,.32,1), height .3s cubic-bezier(.23,1,.32,1), scale .18s cubic-bezier(.23,1,.32,1), box-shadow .18s ease-out, opacity .15s ease-out' : ''; // '' keeps the CSS lift transition
  pip.style.width = w + 'px'; pip.style.height = h + 'px';
  if (anim) setTimeout(() => pip.querySelectorAll('figure.diagram').forEach(fitParts), 320);
}
function pipTarget() {
  const { w, h } = pipRect(), m = 10, brand = document.querySelector('.brand')?.getBoundingClientRect();
  const top = (brand ? brand.bottom : 60) + m, bottom = innerHeight - (parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--dock')) || 58) - h - 70;
  const y = pipPrefs.corner[0] === 't' ? top : Math.max(top, bottom);
  if (pipPrefs.tucked) return { x: pipPrefs.tucked === 'l' ? -w + 24 : innerWidth - 24, y };
  return { x: pipPrefs.corner[1] === 'l' ? m : innerWidth - w - m, y };
}
const pipPos = { x: 0, y: 0, vx: 0, vy: 0, raf: 0 };
function placePip() { pip.style.transform = `translate(${pipPos.x}px, ${pipPos.y}px)`; }
function snapPip(vx, vy, jump) {
  const t = pipTarget(); cancelAnimationFrame(pipPos.raf); pip.classList.toggle('tucked', Boolean(pipPrefs.tucked));
  if (jump || reduced.matches) { pipPos.x = t.x; pipPos.y = t.y; placePip(); return; }
  pipPos.vx = vx; pipPos.vy = vy; const resp = .42, z = Math.hypot(vx, vy) > 400 ? .8 : 1, k = (2 * Math.PI / resp) ** 2, c = 4 * Math.PI * z / resp; let t0 = performance.now();
  const step = now => { const dt = Math.min((now - t0) / 1e3, .032); t0 = now;
    for (const [p, v, g] of [['x', 'vx', t.x], ['y', 'vy', t.y]]) { pipPos[v] += (-k * (pipPos[p] - g) - c * pipPos[v]) * dt; pipPos[p] += pipPos[v] * dt; } // independent X and Y springs
    placePip(); if (Math.abs(pipPos.x - t.x) + Math.abs(pipPos.y - t.y) < .5 && Math.hypot(pipPos.vx, pipPos.vy) < 8) { pipPos.x = t.x; pipPos.y = t.y; placePip(); return; }
    pipPos.raf = requestAnimationFrame(step); };
  pipPos.raf = requestAnimationFrame(step);
}
function setPipWidth(w, anim) { pipPrefs.w = clamp(w, PIP_MIN, pipMax()); if (pipPrefs.w < .8) pipPrefs.small = pipPrefs.w; sizePip(anim); snapPip(0, 0); }
function expandPip() { pipPrefs.tucked = null; setPipWidth(pipMax(), true); savePip(); }
function shrinkPip() { pipZoom()?.reset(); setPipWidth(pipPrefs.small || .46, true); savePip(); }
function buildPip() {
  pip = element('div', '', document.body, 'pip'); pip.hidden = true; pip.setAttribute('role', 'group'); pip.setAttribute('aria-label', 'Diagram');
  element('div', '', pip, 'pip-body');
  button('', e => { e.stopPropagation(); dockDiagram(); }, pip, 'pip-dock').setAttribute('aria-label', 'Put the diagram back in the text');
  button('▲', e => { e.stopPropagation(); mapDiagrams.put(pipList[0].id); }, pip, 'pip-map').setAttribute('aria-label', 'Put this diagram on the map');
  const pts = new Map(); let start = null, hist = [], pinchD = 0, moved = false, quiet = false, lastTap = 0;
  pip._grab = (id, at) => { // continue a drag that began on the inline diagram, under the same finger
    const old = pipRect().w - 8, fx = (at.x - pipPos.x - 4) / old, fy = (at.y - pipPos.y - 4) / old;
    pipPrefs.w = clamp(liftWidth(), PIP_MIN, pipMax()); sizePip(); const { w } = pipRect();
    pipPos.x = at.x - 4 - fx * (w - 8); pipPos.y = at.y - 4 - fy * (w - 8); placePip();
    pts.set(id, { x: at.x, y: at.y }); start = { x: at.x - pipPos.x, y: at.y - pipPos.y, sx: at.x, sy: at.y };
    hist = [[performance.now(), pipPos.x, pipPos.y]]; moved = true; quiet = false;
    try { pip.setPointerCapture(id); } catch {} pip.classList.add('dragging', 'lifted');
  };
  const dropSlot = () => panel.querySelector('.diagram-slot');
  const overSlot = (slot, x, y) => { const r = slot.getBoundingClientRect(); return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom; };
  pip.addEventListener('click', e => { if (quiet) { quiet = false; e.stopPropagation(); e.preventDefault(); } }, true);
  pip.addEventListener('pointerdown', e => {
    quiet = false; pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); cancelAnimationFrame(pipPos.raf);
    if (pts.size === 1) { start = { x: e.clientX - pipPos.x, y: e.clientY - pipPos.y, sx: e.clientX, sy: e.clientY }; hist = [[e.timeStamp, pipPos.x, pipPos.y]]; moved = false; }
    if (pts.size === 2) { const [a, b] = [...pts.values()]; pinchD = Math.hypot(a.x - b.x, a.y - b.y); moved = true; start = null; pip.style.transition = 'none'; }
  });
  pip.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size >= 2 && pinchD) {
      const [a, b] = [...pts.values()], d = Math.hypot(a.x - b.x, a.y - b.y); let f = d / pinchD; pinchD = d;
      const z = pipZoom(), cx = (a.x + b.x) / 2, cy = (a.y + b.y) / 2;
      if (f > 1) { // grow the card first, then zoom inside it
        const room = pipMax() / pipPrefs.w, g = Math.min(f, room); if (g > 1.0005) { pipPrefs.w *= g; sizePip(); snapPip(0, 0, true); } f /= g; if (f > 1.0005 && z) z.zoomAt(f, cx, cy);
      } else if (f < 1) { // unzoom first, then shrink the card
        if (z && z.s > 1.001) { const before = z.s; z.zoomAt(f, cx, cy); f = f * before / z.s; if (f > .9995) return; }
        pipPrefs.w = Math.max(PIP_MIN, pipPrefs.w * f); sizePip(); snapPip(0, 0, true);
      }
      return;
    }
    if (!start || (pipZoom()?.s || 1) > 1.01) return; // zoomed: one finger pans the diagram instead
    if (!moved && Math.hypot(e.clientX - start.sx, e.clientY - start.sy) < dragSlop(e, 6)) return;
    if (!moved) { try { pip.setPointerCapture(e.pointerId); } catch {} pip.classList.add('dragging'); }
    moved = true; pipPos.x = e.clientX - start.x; pipPos.y = e.clientY - start.y; placePip(); hist.push([e.timeStamp, pipPos.x, pipPos.y]); if (hist.length > 6) hist.shift();
    const slot = dropSlot();
    if (slot) { const over = overSlot(slot, e.clientX, e.clientY); if (over !== slot.classList.contains('over')) { slot.classList.toggle('over', over); pip.classList.toggle('over-slot', over); if (over) haptic(); } }
  });
  const end = e => {
    if (!pts.has(e.pointerId)) return; pts.delete(e.pointerId); if (pts.size) return;
    pip.classList.remove('dragging'); if (moved) quiet = true;
    if (pinchD) { pinchD = 0; start = null; if (pipPrefs.w < .8) pipPrefs.small = pipPrefs.w; sizePip(); savePip(); snapPip(0, 0); pip.querySelectorAll('figure.diagram').forEach(fitParts); return; }
    if (!start) return; start = null;
    const slot = dropSlot(); pip.classList.remove('lifted', 'over-slot'); slot?.classList.remove('over');
    if (moved && slot && overSlot(slot, e.clientX, e.clientY)) { dockDiagram(); return; } // dropped on its place in the text
    if (!moved) { // tap: a tucked card comes back; a double-tap on empty space grows or shrinks it
      if (pipPrefs.tucked) { pipPrefs.tucked = null; savePip(); snapPip(0, 0); quiet = true; return; }
      if (e.target.closest('.part, .zoom-ctl, .pip-dock')) return;
      if (e.timeStamp - lastTap < 300) { lastTap = 0; pip.classList.contains('full') ? shrinkPip() : expandPip(); } else lastTap = e.timeStamp;
      return;
    }
    const a = hist[0], b = hist[hist.length - 1], dt = Math.max(1, b[0] - a[0]), vx = (b[1] - a[1]) / dt * 1e3, vy = (b[2] - a[2]) / dt * 1e3;
    const { w, h } = pipRect(), now = pipPos.x + w / 2, cx = now + vx * .2, py = pipPos.y + vy * .2; // project where the throw is heading
    if (now < 24) pipPrefs.tucked = 'l'; else if (now > innerWidth - 24) pipPrefs.tucked = 'r'; // tuck only when dragged half off an edge
    else { pipPrefs.tucked = null; pipPrefs.corner = (py + h / 2 < innerHeight / 2 ? 't' : 'b') + (cx < innerWidth / 2 ? 'l' : 'r'); }
    savePip(); snapPip(vx, vy);
  };
  pip.addEventListener('pointerup', end); pip.addEventListener('pointercancel', end);
  addEventListener('resize', () => { if (!pip.hidden) { sizePip(); snapPip(0, 0, true); } });
}

// ---------------------------------------------------------------- draggable floating surfaces (desktop), positions remembered
const POS_KEY = 'tgeo.pos2.'; // v2: positions saved before Search learned to follow the panel are dropped once
const loadPref = k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
const storePref = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
function clampInto(el) {
  const r = el.getBoundingClientRect(), m = 8; let dx = 0, dy = 0;
  if (r.right > innerWidth - m) dx = innerWidth - m - r.right; if (r.left + dx < m) dx = m - r.left;
  if (r.bottom > innerHeight - m) dy = innerHeight - m - r.bottom; if (r.top + dy < m) dy = m - r.top;
  if (dx || dy) { const p = el._pos || { x: 0, y: 0 }; place(el, p.x + dx, p.y + dy, true); }
}
let topZ = 6;
function place(el, x, y, save) { el._pos = { x, y }; el.style.translate = x + 'px ' + y + 'px'; if (save && el._key) storePref(POS_KEY + el._key, el._pos); }
// A finger or Pencil never lands perfectly still, so it may wander further than a mouse before a tap becomes a drag.
const dragSlop = (e, mouse) => e.pointerType === 'touch' ? 12 : e.pointerType === 'pen' ? 10 : mouse;
function draggable(el, key, handle = el, onFirst, persist = true) {
  el._key = persist ? key : null; el._dragKey = key; el.classList.add('draggable');
  // The map buttons are moved with a mouse only, so a touch screen also forgets where a stray tap once left them.
  const stray = key === 'tools' && matchMedia('(pointer: coarse)').matches;
  const saved = persist && !stray ? loadPref(POS_KEY + key) : null;
  if (saved && !mobile.matches) { onFirst && onFirst(); place(el, saved.x, saved.y); requestAnimationFrame(() => clampInto(el)); }
  let start = null, moved = false, quiet = false;
  handle.addEventListener('click', ev => { if (quiet) { quiet = false; ev.stopPropagation(); ev.preventDefault(); } }, true);
  el.addEventListener('pointerdown', () => { if (el.matches('.inspector, .diagram-window, .concept-window')) el.style.zIndex = ++topZ; });
  handle.addEventListener('pointerdown', e => {
    if (mobile.matches || start || e.button !== 0 || e.target.closest('.win-close, input, a')) return;
    quiet = false; // a new press is never swallowed because of an earlier drag
    if (e.pointerType !== 'mouse' && e.target.closest('button:not(.drag-handle)')) return; // under a finger or Pencil a button is only a button
    if (key === 'cdiagram') {
      handle.setPointerCapture(e.pointerId);
      const before = el.getBoundingClientRect();
      el.getAnimations().forEach(animation => animation.cancel());
      el.classList.add('dragging');
      const after = el.getBoundingClientRect(), p = el._pos || { x: 0, y: 0 };
      place(el, p.x + before.left - after.left, p.y + before.top - after.top);
    }
    quiet = false; const p = el._pos || { x: 0, y: 0 }; start = { x: e.clientX - p.x, y: e.clientY - p.y, cx: e.clientX, cy: e.clientY, id: e.pointerId }; moved = false;
  });
  addEventListener('pointermove', e => {
    if (!start || e.pointerId !== start.id) return;
    if (e.buttons === 0) { start = null; el.classList.remove('dragging'); return; }
    if (!moved) { if (Math.hypot(e.clientX - start.cx, e.clientY - start.cy) < dragSlop(e, 5)) return; moved = true; el.classList.add('dragging'); handle.setPointerCapture?.(e.pointerId); if (onFirst) { onFirst(); const p = el._pos || { x: 0, y: 0 }; start.x = e.clientX - p.x; start.y = e.clientY - p.y; } }
    place(el, e.clientX - start.x, e.clientY - start.y);
    if (el.matches('.diagram-window, .concept-window')) { calm(600); clampInto(el); } // a window stops at the edge of the screen
  });
  const end = e => {
    if (!start || e.pointerId !== start.id) return; start = null;
    if (!moved) { el.classList.remove('dragging'); return; }
    el.classList.remove('dragging'); clampInto(el);
    if (persist) storePref(POS_KEY + key, el._pos);
    quiet = true; // a drag is not a press
  };
  addEventListener('pointerup', end); addEventListener('pointercancel', end);
  if (key === 'cdiagram') handle.addEventListener('lostpointercapture', end);
  handle.addEventListener('dblclick', e => { if (mobile.matches || e.target.closest('button:not(.drag-handle)') && e.target !== handle) return; try { localStorage.removeItem(POS_KEY + key); } catch {} el._pos = null; el.style.translate = ''; });
}
draggable(document.querySelector('.map-tools'), 'tools');

let peekCard = null, peekPart = null;
// The card appears beside the tapped part (below it, or above where there is no room), kept inside the viewport and clear of the part.
// On a phone it stays a bottom sheet.
function placePeek(g) {
  const near = !mobile.matches && g && g.isConnected; peekCard.classList.toggle('near', near);
  if (!near) { peekCard.style.left = peekCard.style.top = ''; return; }
  const r = g.getBoundingClientRect(), w = peekCard.offsetWidth, h = peekCard.offsetHeight, m = 10;
  const left = clamp(r.left + r.width / 2 - w / 2, m, innerWidth - w - m);
  let top = r.bottom + 10; if (top + h > innerHeight - m) top = r.top - h - 10;
  peekCard.style.left = left + 'px'; peekCard.style.top = clamp(top, m, innerHeight - h - m) + 'px';
}
// Dev/testing mode (?dev=1, or Alt+D): shows hotspot boxes and outlines and part ids. Normal mode keeps parts tappable but nearly invisible.
function setDev(on) { document.body.classList.toggle('dev', on); try { localStorage.setItem('tgeo.dev', on ? '1' : ''); } catch {} }
try { const q = new URLSearchParams(location.search).get('dev'); if (q !== null) setDev(q !== '0'); else if (localStorage.getItem('tgeo.dev')) setDev(true); } catch {}
addEventListener('keydown', e => { if (e.altKey && (e.key === 'd' || e.key === 'D')) { setDev(!document.body.classList.contains('dev')); e.preventDefault(); } });
function peek(part, g, here) {
  if (!peekCard) {
    peekCard = element('div', '', document.body, 'peek glass'); peekCard.setAttribute('role', 'dialog'); peekCard.tabIndex = -1;
    peekCard.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); peekCard.click(); } });
    peekCard.addEventListener('click', () => { if (peekPart && peekPart.concept && peekPart.concept !== peekCard.dataset.here) { const c = peekPart.concept; closePeek(); shrink(); if (pip && !pip.hidden && pip.classList.contains('full')) shrinkPip(); document.querySelectorAll('.diagram-window .zoom-view').forEach(v => v._zoom?.reset()); locate(c, { collapse: true }); } });
    let y0 = null, dy = 0;
    peekCard.addEventListener('pointerdown', e => { y0 = e.clientY; dy = 0; peekCard.setPointerCapture(e.pointerId); peekCard.classList.add('drag'); });
    peekCard.addEventListener('pointermove', e => { if (y0 === null) return; dy = e.clientY - y0; peekCard.style.translate = '0 ' + (dy > 0 ? dy : -12 * (1 - Math.exp(dy / 40))) + 'px'; });
    const end = e => { if (y0 === null) return; y0 = null; peekCard.classList.remove('drag'); peekCard.style.translate = ''; if (dy > 40) { closePeek(); e.stopPropagation(); peekCard.addEventListener('click', ev => ev.stopImmediatePropagation(), { once: true, capture: true }); } };
    peekCard.addEventListener('pointerup', end); peekCard.addEventListener('pointercancel', end);
    document.addEventListener('pointerdown', e => { if (peekCard.classList.contains('open') && !peekCard.contains(e.target) && !e.target.closest('.diagram .part, .tl')) closePeek(); }, true);
  }
  document.querySelectorAll('.diagram .part.active').forEach(x => x.classList.remove('active')); g.classList.add('active');
  peekPart = part; peekCard.dataset.here = here;
  const target = part.concept && model.index ? model.index.get(part.concept) : undefined, n = target !== undefined ? model.nodes[target] : null;
  const c = n && n.concept || {};
  const text = (c.description && c.description.en) || (evidenceReady(n && n.id) && (c.description_findings || []).map(f => (original.scientific_findings || []).find(x => x.id === f)?.statement).filter(Boolean).join(' ')) || c.summary || part.caption_en;
  if (n && !(c.description && c.description.en) && !evidenceReady(n.id)) loadEvidence(n.id).then(() => { if (peekPart === part) peek(part, g, here); }).catch(() => {});
  const go = Boolean(n) && part.concept !== here;
  peekCard.replaceChildren();
  const head = element('div', '', peekCard, 'peek-head'); element('b', n ? en(n) : part.label_en, head); if (document.body.classList.contains('dev')) element('small', part.part + ' → ' + (part.concept || 'no concept'), head); if (go) element('span', '›', head, 'peek-go');
  element('p', text.length > 180 ? text.slice(0, text.lastIndexOf(' ', 176)) + '…' : text, peekCard);
  if (!n) element('small', 'Not yet a concept in the atlas', peekCard);
  else if (!go) element('small', 'You are here', peekCard);
  peekCard.classList.toggle('can-go', go); peekCard.setAttribute('aria-label', (n ? en(n) : part.label_en) + (go ? ', open concept' : ''));
  peekCard.classList.add('open');
  placePeek(g);
}
// Esc peels one layer at a time: peek card, then the diagram window, then the map's own Esc handling.
addEventListener('keydown', e => {
  if (e.key !== 'Escape' || e.defaultPrevented) return;
  if (peekCard && peekCard.classList.contains('open')) closePeek();
  else if (big) shrink();
  else if (pip && !pip.hidden && pip.classList.contains('full')) shrinkPip();
  else if (pip && !pip.hidden) dockDiagram();
  else if (viewMenu) closeViewMenu(true);
  else if (!mobile.matches && searching) closeSearch();
  else if (!mobile.matches && conceptWins.size) { const top = [...conceptWins.values()].sort((a, b) => (+b.style.zIndex || 0) - (+a.style.zIndex || 0))[0]; closeConceptWin(top._i); }
  else return;
  e.preventDefault(); e.stopImmediatePropagation();
}, true);
function closePeek() { if (!peekCard) return; peekCard.classList.remove('open'); peekPart = null; document.querySelectorAll('.diagram .part.active').forEach(x => x.classList.remove('active')); }

// The sheet replaces its contents, so keep only its own navigation history.
// Desktop selection and camera history stay with the window manager.
let sheetHistory = [];
let sheetConcept = -1, sheetDiagram = null;
const sheetClose = button('×', closeSheetConcept, sheetToggle.parentNode, 'sheet-close');
sheetClose.setAttribute('aria-label', 'Close concept');
const labelClose = text => sheetClose.setAttribute('aria-label', text);
sheetClose.hidden = true;
function closeSheetConcept() {
  if (pip) pip.hidden = true;
  sheetConcept = -1; sheetDiagram = null;
  const previous = sheetHistory.pop();
  if (previous !== undefined) locate(previous);
  else { world.select(-1, { silent: true }); searching = false; sheetHistory.length = 0; setSheet(false); }
}
function detail(i) {
  noteRecent(i);
  if (!mobile.matches) return openConceptWin(i); // desktop: Browse stays put; the concept opens in its own window
  if (sheetConcept !== i) {
    if (sheetConcept >= 0) { sheetHistory.push(sheetConcept); sheetDiagram = null; }
    sheetConcept = i;
    sheet.full = false;
    panel.scrollTop = 0;
    if (pip && pipId !== model.nodes[i].id) pip.hidden = true;
  }
  renderDetail(i);
  labelClose('Close concept'); sheetClose.hidden = false;
}
function renderDetail(i, into, win) {
  const panelContent = into || $('panelContent');
  const n = model.nodes[i]; if (!n) return;
  if (into) { panelSerial++; into.replaceChildren(); } else setPanel(en(n));
  element('p', [other(n), n.type].filter(Boolean).join(' · '), panelContent, 'eyebrow');
  const h = element('h2', en(n), panelContent); h.tabIndex = -1;
  // The phone sheet has a fixed height. Read its detent and focus the title
  // before adding lists so the tap handler doesn't force their layout.
  const earlySheet = world.state.gpu && mobile.matches && !into;
  if (earlySheet) { setSheet(true, true); h.focus({ preventScroll: true }); }
  const c = n.concept || {};
  // One plain sign, up front. The tags, numbers and IDs behind it are under Details at the end.
  const provisional = n.status === 'core' && !isNav(n) && (isProvisional(c) || (!c.description?.en && c.description_findings?.length));
  if (provisional) element('p', PROVISIONAL_NOTE, panelContent, 'provisional-note');
  if (n.status === 'proposed' || isNav(n)) { const chip = element('span', statusLabel(n), element('p', '', panelContent, 'eyebrow'), 'chip' + (isNav(n) ? ' nav' : ' proposed')); chip.style.setProperty('--c', colorOf(n)); }
  // Selecting a concept already centres the map, and Parent and subtopics leads onward, so only real actions get buttons.
  const ov = inspectorSection('Overview', true);
  if (n.status === 'core') {
    if (isNav(n)) { // a folder that organises the map, not a sourced concept
      const ks = kids[i] || [];
      showArticle(n.id, ov);
      if (c.scope_note) element('p', c.scope_note, ov, 'definition'); // provisional, model-drafted
      element('p', 'Groups ' + ks.length + ' topic' + (ks.length === 1 ? '' : 's') + ': ' + ks.slice(0, 8).map(k => en(model.nodes[k])).join(', ') + (ks.length > 8 ? ', …' : '') + '.', ov, 'definition');
      element('p', 'A navigation category groups related topics on the map. It is not a concept itself, so it has no sourced description.', ov, 'eyebrow');
    } else {
      showArticle(n.id, ov);
      storyButton(n.id, ov);
      showDefinition(c, ov); // text first; then diagrams (tagged) and the GeoLab still, in a slot that keeps its place while they load
      const media = element('div', '', ov, 'media-slot');
      renderDiagrams(n.id, media, win);
      const labs = (assetsBy.get(n.id) || []).filter(a => a.kind === 'simulation' && a.status === 'integrated' && /^geolab\/[\w-]+\.html$/.test(a.file));
      for (const a of labs) labTile(a, media);
    }
    const cats = (original.memberships || []).filter(x => x.concept_id === n.id).sort((a, b) => (b.role === 'primary') - (a.role === 'primary')).map(x => categoryPath(x.category_id)).filter(Boolean);
    if (cats.length) element('p', 'Categories: ' + cats.join(' · '), ov, 'eyebrow');
    ov.insertAdjacentHTML('beforeend', visual(legacyIds.get(n.id)));
    for (const a of assetsBy.get(n.id) || []) if (!(a.kind === 'simulation' && a.status === 'integrated') && a.caption_en) element('p', a.caption_en, ov, 'eyebrow');
  } else if (n.status === 'proposed') {
    element('p', c.rationale || 'Proposed from the textbook extraction.', ov, 'definition');
    const parent = n.parent >= 0 ? model.nodes[n.parent] : null;
    element('p', 'Proposed under ' + (parent ? en(parent) : 'its branch') + '. It is not in Atlas Core: the editorial review has not admitted it, and its identifier is provisional.', ov, 'eyebrow');
    if (c.enrichment) element('p', 'Provisional: this concept comes from the ontology enrichment (' + (c.enrichment.kind || 'node') + ', run ' + (c.enrichment.run || '') + '). It was accepted by a fresh Claude secondary review (not independent ChatGPT confirmation). Nothing here is in Atlas Core.', ov, 'eyebrow');
  } else if (n.status === 'record') element('p', 'An approved extracted record (' + n.type + ') shown as its own node only in this reference view. In the atlas it is attached knowledge on its concept.', ov, 'definition');
  else element('p', 'Generated for performance testing. Not Atlas data.', ov, 'definition');
  const note = noteOf(n);
  if (note) footnote(note, h);
  const recs = knowledgeBy.get(n.id) || [];
  if (recs.length) {
    const sec = inspectorSection('Textbook records · ' + recs.length);
    element('p', 'Approved for the index; pending editorial admission. These are source records, not verified science.', sec, 'eyebrow');
    const rank = Object.keys(KIND_LABEL); let shown = '';
    for (const k of recs.slice().sort((a, b) => rank.indexOf(a.kind) - rank.indexOf(b.kind) || (a.id < b.id ? -1 : 1))) {
      if (k.kind !== shown) { shown = k.kind; element('h4', KIND_PLURAL[k.kind] || k.kind, sec, 'kind'); }
      const r = element('div', '', sec, 'record'); element('b', k.label, r);
      if (k.gloss) element('p', k.gloss, r); else if (k.obsolete_wording) element('p', 'The source describes people by an obsolete racial typology, so its wording is not repeated here.', r);
      if (k.correction) element('p', 'Reviewed correction: ' + k.correction, r);
      element('p', sourceLine(k), r, 'src');
    }
  }
  const ev = n.concept && n.concept.enrichment && n.concept.enrichment.evidence;
  if (ev && ((ev.items || []).length || (ev.citations || []).length)) {
    const sec = inspectorSection('Enrichment evidence · ' + (ev.items || []).length + ' textbook items, ' + (ev.citations || []).length + ' external citations');
    element('p', 'Evidence tier: ' + (ev.tier || 'unstated') + '. Provisional; not independently reviewed.', sec, 'eyebrow');
    for (const it of ev.items || []) { const r = element('div', '', sec, 'record'); element('p', 'Textbook item ' + it, r, 'src'); }
    for (const ct of ev.citations || []) { const r = element('div', '', sec, 'record'); element('b', ct.title || ct.url || 'Citation', r); if (ct.locator) element('p', 'Locator: ' + ct.locator, r, 'src'); if (ct.quote) element('p', '“' + ct.quote + '”', r); }
  }
  const hier = [];
  if (n.parent >= 0) hier.push({ i: n.parent, role: 'Parent topic' });
  for (const k of kids[i] || []) hier.push({ i: k, role: 'Subtopic' });
  for (const k of alsoUnder(i)) hier.push({ i: k, role: 'Also classed here †' });
  if (note) for (const v of note.views) { const p = model.index.get(v.parent); if (p !== undefined && p !== n.parent) hier.push({ i: p, role: 'Also classed under †' }); }
  if (hier.length) { const list = element('div', '', inspectorSection('Parent and subtopics · ' + hier.length), 'concept-list'); pageList(list, hier, e => listButton(list, en(model.nodes[e.i]), e.role, () => locate(e.i), { color: colorOf(model.nodes[e.i]), proposed: model.nodes[e.i].status === 'proposed' })); }
  const rel = world.state.gpu ? world.relationships(i) : model.edges.filter(e => e.a === i || e.b === i);
  if (rel.length) {
    const list = element('div', '', inspectorSection('Connections · ' + rel.length), 'concept-list');
    if (!provisional) element('p', 'Provisional: these connections are not yet reviewed', list.parentElement, 'links-note eyebrow').after(list);
    pageList(list, rel, e => { const o = e.a === i ? e.b : e.a; listButton(list, en(model.nodes[o]), relationWords(e), () => locate(o), { color: colorOf(model.nodes[o]), proposed: model.nodes[o].status === 'proposed' }); });
  }
  if (n.status === 'core') renderReferences(n.id);
  renderDetails(n, c, i, rel);
  if (!evidenceReady(n.id)) { const serial = panelSerial; loadEvidence(n.id).then(() => { if (serial === panelSerial && model.nodes[i] === n) detail(i); }).catch(() => {}); }
  if (!earlySheet) { setSheet(true, true); h.focus({ preventScroll: true }); }
}
const relationWords = e => String(e.type || 'related').replaceAll('_', ' ');
// Bookkeeping for whoever checks the atlas: closed until asked for.
function renderDetails(n, c, i, rel) {
  const box = inspectorSection('Details', false);
  element('p', 'ID ' + n.id + ' · ' + statusLabel(n), box, 'eyebrow');
  if (c.review && c.review.scientific) element('p', 'Scientific review: ' + c.review.scientific, box, 'eyebrow');
  const d = c.description;
  if (d?.status?.startsWith('model_drafted_source_checked')) element('p', d.status.endsWith('_provisional') ? 'Text: model-drafted, source-checked by a single model' : 'Text: model-drafted, source-checked', box, 'eyebrow');
  else if (!d?.en && c.description_findings?.length) element('p', 'Text: composed from single-model-checked findings (see References)', box, 'eyebrow');
  if (rel.length) {
    element('h4', 'Connection review and strength', box);
    const list = element('div', '', box);
    pageList(list, rel, e => { const o = e.a === i ? e.b : e.a; element('p', en(model.nodes[o]) + ': ' + relationWords(e) + ' · provisional' + (e.w != null ? ' · strength ' + e.w.toFixed(2) : ''), list, 'eyebrow'); });
  }
}
function locate(i, { collapse = false } = {}) {
  if (typeof i === 'string') { i = aliases.get(i) || i; i = model.index ? model.index.get(i) : model.nodes.findIndex(n => n.id === i); }
  if (i === undefined || i < 0) return;
  if (collapse && mobile.matches) { setSheet(false, true); syncInset(); }
  if (!mobile.matches) closeSearch(false); // first, so the camera and the new windows see the whole map
  const fly = () => world.select(i, { fly: true, zoom: Math.max(world.camera.z, 1.25), silent: true });
  if (!mobile.matches) { nodeBias = { x: 0, y: 0 }; fly(); } // desktop: start the camera first, so the new windows know where the node will end up
  detail(i);
  if (collapse && mobile.matches) { setSheet(false, true); syncInset(); }
  if (mobile.matches) fly();
}
world.on('place', chain => { $('mapTitle').textContent = chain.length ? chain.map(v => en(model.nodes[v])).join(' › ') : 'All branches'; });
// Pointerup already selects the map node. A synthetic click after touchend
// can hit the newly opened sheet toggle at the same screen coordinates.
canvas.addEventListener('touchend', e => {
  if (mobile.matches && sheet.open && e.cancelable) e.preventDefault();
}, { passive: false });
world.on('select', i => {
  // iPad: tapping the map folds the departing figure into its thumbnail. The map owns deselection and camera history.
  if (i < 0 && !mobile.matches && touch.matches) {
    const win = [...conceptWins.values()].find(w => w.classList.contains('front'));
    if (win) foldDiagram(win);
  }
  if (i >= 0 && model.nodes[i]) {
    if (!mobile.matches) noteSel(i);
    detail(i);
    if (!world.state.gpu || !mobile.matches) syncInset(); // setSheet already synced the phone inset
    world.flyTo({ ...world.worldPosition(i), z: Math.max(world.camera.z, 0.9) });
  } else if (i < 0 && mobile.matches) { setSheet(false); syncInset(); }
  else if (i < 0) stepBack(selTrail[selTrail.length - 1]); // desktop: clicking off a node goes back to the one before it
});
world.on('hover', (i, p) => { const tip = $('tip'); if (i < 0 || !p) { tip.hidden = true; return; } tip.textContent = en(model.nodes[i]); tip.style.left = p.x + 'px'; tip.style.top = p.y + 'px'; tip.hidden = false; });

// ---------------------------------------------------------------- search
const fold = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLocaleLowerCase();
// When the typed text matches an alternative name and not the visible name, say which name matched.
function aliasHit(n, q) {
  if (!q || fold(n.label.en).includes(q) || (THAI && n.label.th && fold(n.label.th).includes(q))) return '';
  const a = ((n.concept && n.concept.aliases) || []).find(x => fold(x).includes(q));
  return a ? 'Also called ' + a : '';
}
function buildSearch() {
  const idx = model.index;
  searchRows = model.nodes.map(n => ({ i: n.i, text: [n.label.en, THAI && n.label.th, n.id, ...((n.concept && n.concept.aliases) || []), legacyIds.get(n.id)].filter(Boolean).join(' ') }));
  for (const r of searchRows) r.text = fold(r.text);
  // Result order is importance first, then catalogue order. Sorting once here (stable) lets every key press filter in order and only split off the prefix matches, instead of sorting all matches each time.
  searchRows.byImp = searchRows.slice().sort((a, b) => model.nodes[b.i].imp - model.nodes[a.i].imp);
  searchRows.last = null;
  const via = [];
  if (current.key === 'staged' || current.key === 'core') for (const k of knowledge) if (idx.has(k.concept)) via.push({ i: idx.get(k.concept), text: fold([k.label, k.gloss].filter(Boolean).join(' ')), via: k.label });
  searchRows.via = via;
}
function closeSearch(refocus = true) {
  if (!searching) return;
  searching = false;
  if (mobile.matches) { sheetConcept = -1; setSheet(false); }
  else { syncPanel(); syncCovered(); if (refocus) canvas.focus({ preventScroll: true }); }
  syncChrome();
}
// Opening from the button focuses the field with a mouse. On a touch screen the keyboard would cover the branches, so it
// waits for a tap on the field. The keyboard shortcuts always focus.
function openSearch({ focus: wantFocus = !touch.matches, fresh = false } = {}) {
  if (!model) return;
  if (!searchRows) buildSearch();
  closeViewMenu(); closeQuick(false);
  const again = !fresh && Boolean($('search')); // the desktop panel keeps what was typed
  if (fresh && $('search')) $('search').value = '';
  if (!$('search')) {
    setPanel('Search'); panelContent.append($('searchTemplate').content.cloneNode(true));
    panelContent.querySelector('.search-close').onclick = () => closeSearch();
    const input = $('search'), list = panelContent.querySelector('.concept-list'), home = panelContent.querySelector('.search-home');
    function update() {
      const q = fold(input.value.trim());
      let rows;
      home.hidden = Boolean(q); list.hidden = $('resultStatus').hidden = !q;
      if (!q) { list.replaceChildren(); renderHome(); return; }
      else {
        // Typing on narrows the previous matches, so only the first letter scans everything.
        const last = searchRows.last, pool = last && last.lang === lang && last.q && q.startsWith(last.q) ? last.rows : searchRows.byImp;
        const hits = pool.filter(r => r.text.includes(q)), head = [], tail = [];
        searchRows.last = { q, lang, rows: hits };
        for (const r of hits) {
          if (r.lang !== lang) { r.lang = lang; r.lo = en(model.nodes[r.i]).toLocaleLowerCase(); }
          (r.lo.startsWith(q) ? head : tail).push(r);
        }
        rows = head.concat(tail);
      }
      const seen = new Set(rows.map(r => r.i));
      if (q) for (const r of searchRows.via) if (r.text.includes(q) && !seen.has(r.i)) { seen.add(r.i); rows.push({ i: r.i, via: r.via }); }
      $('resultStatus').textContent = rows.length ? rows.length.toLocaleString() + (rows.length === 1 ? ' result' : ' results') : 'No matches';
      pageList(list, rows, r => { const n = model.nodes[r.i]; listButton(list, en(n), r.via ? 'In textbook records: ' + r.via : (aliasHit(n, q) || other(n) || n.type), () => { closeSearch(false); locate(r.i); }, { color: colorOf(n), proposed: n.status === 'proposed', badge: n.status === 'proposed' ? 'Proposed' : '' }); });
    }
    input.addEventListener('input', update);
    input.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === 'ArrowDown') { e.preventDefault(); if (e.key === 'Enter') list.firstElementChild?.click(); else list.firstElementChild?.focus(); } });
    update();
  }
  searching = true; $('sheetTitle').textContent = 'Search'; $('browseBack').hidden = true;
  if (mobile.matches) { sheetConcept = -1; sheetHistory.length = 0; sheetDiagram = null; labelClose('Close search'); sheetClose.hidden = false; }
  if (again) { if (!$('search').value.trim()) renderHome(); } else panel.scrollTop = 0; // the sheet may still be scrolled down an article: the box is at the top
  if (mobile.matches) { panel.scrollTop = 0; setSheet(true, true); } else { syncPanel(); syncCovered(); syncChrome(); }
  if (wantFocus) { $('search').focus({ preventScroll: true }); $('search').select(); }
}
// A press on the map or a window puts the search away.
document.addEventListener('pointerdown', e => { if (searching && !mobile.matches && e.target.closest?.('#map, .concept-window, .diagram-window')) closeSearch(false); }, true);
// ---------------------------------------------------------------- quick find
// A search that comes to the pen: hold still on empty map (or just start typing) and a small field opens right there, with recent concepts
// listed before anything is typed. No permanent chrome, nothing selected or moved. Esc, a tap elsewhere or a choice closes it.
const RECENT_KEY = 'tgeo.recent';
function recentIds() { try { return JSON.parse(localStorage.getItem(RECENT_KEY)) || []; } catch { return []; } }
function noteRecent(i) { const n = model && model.nodes[i]; if (!n || n.status === 'synthetic') return; try { localStorage.setItem(RECENT_KEY, JSON.stringify([n.id, ...recentIds().filter(x => x !== n.id)].slice(0, 8))); } catch {} }
let quick = null;
function closeQuick(refocus = true) { if (!quick) return; const q = quick; quick = null; q.remove(); document.removeEventListener('pointerdown', q._out, true); if (refocus) canvas.focus({ preventScroll: true }); }
function quickFind(at, first = '') {
  if (!model || mobile.matches) { if (model && mobile.matches) openSearch(); return; } // the phone has its sheet
  if (!searchRows) buildSearch();
  closeQuick(false);
  const r = canvas.getBoundingClientRect(), W = Math.min(340, innerWidth - 24);
  const x0 = at ? r.left + at.x : r.left + r.width / 2, y0 = at ? r.top + at.y : r.top + r.height * 0.3;
  const q = element('div', '', document.body, 'quick'); q.setAttribute('role', 'dialog'); q.setAttribute('aria-label', 'Find a concept');
  const field = element('div', '', q, 'search-field'), input = element('input', '', field); input.type = 'search'; input.placeholder = 'Find a concept'; input.autocomplete = 'off'; input.spellcheck = false; input.setAttribute('aria-label', 'Find a concept');
  const list = element('div', '', q, 'concept-list');
  q.style.width = W + 'px'; q.style.left = Math.max(12, Math.min(innerWidth - W - 12, x0 - W / 2)) + 'px'; if (y0 + 340 > innerHeight) { q.classList.add('up'); q.style.bottom = Math.max(12, innerHeight - y0 - 28) + 'px'; } else q.style.top = Math.max(12, y0 - 28) + 'px'; // near the bottom the results open upward, field staying under the pen
  const pick = i => { closeQuick(false); locate(i); };
  function update() {
    const t = fold(input.value.trim()); list.replaceChildren();
    let rows, head = '';
    if (!t) { rows = recentIds().map(id => model.index.get(id)).filter(i => i !== undefined); head = rows.length ? 'Recent' : ''; }
    else {
      const hits = searchRows.byImp.filter(x => x.text.includes(t)), a = [], b = [];
      for (const x of hits) (en(model.nodes[x.i]).toLocaleLowerCase().startsWith(t) ? a : b).push(x.i);
      rows = a.concat(b).slice(0, 7);
    }
    if (head) element('small', head, list, 'quick-head');
    for (const i of rows.slice(0, 7)) { const n = model.nodes[i]; listButton(list, en(n), t ? (aliasHit(n, t) || other(n) || n.type) : other(n) || n.type, () => pick(i), { color: colorOf(n) }); }
    if (t && !rows.length) element('small', 'No matches', list, 'quick-head');
    list.hidden = !list.children.length;
  }
  input.addEventListener('input', update);
  input.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeQuick(); }
    else if (e.key === 'Enter') { e.preventDefault(); list.querySelector('button')?.click(); }
    else if (e.key === 'ArrowDown') { e.preventDefault(); list.querySelector('button')?.focus(); }
  });
  list.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); closeQuick(); } else if (e.key === 'ArrowDown') { e.preventDefault(); e.target.nextElementSibling?.focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); (e.target.previousElementSibling?.matches('button') ? e.target.previousElementSibling : input).focus(); } });
  q._out = e => { if (quick && !q.contains(e.target)) closeQuick(false); };
  document.addEventListener('pointerdown', q._out, true);
  quick = q; input.value = first; update(); input.focus({ preventScroll: true }); input.setSelectionRange(first.length, first.length);
}
world.on('longpress', p => quickFind(p));
// ---------------------------------------------------------------- sheet and chrome
function syncInset() { workspace.style.setProperty('--sheet-follow', mobile.matches ? Math.round((sheet.y - sheet.target) * 10) / 10 + 'px' : '0px'); /* floating buttons track the sheet while it moves; written with --inset so both change in the same frame */ const px = mobile.matches ? (sheet.open ? Math.round(inspector.offsetHeight - sheet.target) : sheetConcept >= 0 ? 66 : 0) : 0; workspace.style.setProperty('--inset', px + 'px'); world.setInset(px + (mobile.matches ? 58 : 0)); }
{ const raw = setSheet; setSheet = function (open, immediate) { raw(open, immediate); syncInset(); syncChrome(); }; }
$('searchTrigger').onclick = () => openSearch();
// Above a concept on the phone sheet: back to the branches.
$('browseBack').onclick = () => { world.select(-1, { silent: true }); focusOn(-1); };
$('reset').onclick = () => {
  if (!model) return;
  if (location.hash) history.replaceState(history.state, '', location.href.split('#')[0]);
  focus = -1;
  world.select(-1, { silent: true });
  closeSearch(false); closeViewMenu();
  if (mobile.matches) { sheetConcept = -1; sheetHistory.length = 0; sheetDiagram = null; }
  panelContent.replaceChildren(); $('sheetTitle').textContent = 'Search'; sheetClose.hidden = true; $('browseBack').hidden = true;
  panel.scrollTop = 0;
  setSheet(false);
  world.fit();
};
// Controls and chrome appear when they can help: Reset once the view has moved off home, the title only while the whole map is in view.
function syncChrome() {
  const h = world.homeView(), c = world.camera;
  const away = world.selected >= 0 || focus >= 0 || (h && (Math.abs(Math.log(c.z / h.z)) > .1 || Math.hypot(c.x - h.x, c.y - h.y) * c.z > 48));
  $('reset').classList.toggle('away', !!away);
  document.querySelector('.brand').classList.toggle('quiet', !!h && (c.z > h.z * 1.4 || (mobile.matches && sheet.open)));
}
world.on('camera', syncChrome);
$('zoomin').onclick = () => world.zoomAt(1.4);
$('zoomout').onclick = () => world.zoomAt(1 / 1.4);
// The label-language switch lives in the View menu.
function syncLangSwitch(b) { b.textContent = 'Map labels: ' + (lang === 'en' ? 'English' : 'ไทย'); b.setAttribute('aria-pressed', lang === 'th'); }
function toggleLang() {
  lang = lang === 'en' ? 'th' : 'en'; world.setLang(lang); document.querySelectorAll('.lang-switch').forEach(syncLangSwitch); world.state.place = null;
  if (!mobile.matches && !searching) panelContent.replaceChildren(); // a closed panel is rebuilt in the new language when it opens
  if (searching) $('search')?.dispatchEvent(new Event('input'));
  else if (world.selected >= 0) { const i = world.selected, open = sheet.open; detail(i); if (!open) setSheet(false, true); }
}
// Keyboard: nothing here animates except the camera spring, which stays interruptible so a held key moves continuously.
function mapKey(e) {
  const k = e.key, big = e.shiftKey ? 3 : 1, c = world.camera, step = 80 * big / c.z;
  if (k === '+' || k === '=') $('zoomin').onclick(); else if (k === '-' || k === '_') $('zoomout').onclick();
  else if (k === '0') world.fit(); else if (k === 'Home') $('reset').onclick();
  else if (k.startsWith('Arrow')) world.flyTo({ x: c.x + (k === 'ArrowRight' ? step : k === 'ArrowLeft' ? -step : 0), y: c.y + (k === 'ArrowDown' ? step : k === 'ArrowUp' ? -step : 0), z: c.z });
  else return false;
  e.preventDefault(); return true;
}
const SHORTCUTS = [['/ or Ctrl+F', 'Search'], ['Type, or hold a pen on the map', 'Quick find at the pointer'], ['Esc', 'Close search, view settings, panel or this list'], ['+  −', 'Zoom'], ['0', 'Fit the whole map'], ['Home', 'Reset position'], ['Arrows (Shift = faster)', 'Pan'], ['?', 'This list']];
let shortcutList = null;
function toggleShortcuts(show = !shortcutList) {
  if (!show) { shortcutList?.remove(); shortcutList = null; return; }
  shortcutList = element('div', '', $('stage'), 'shortcuts glass'); shortcutList.setAttribute('role', 'dialog'); shortcutList.setAttribute('aria-label', 'Keyboard shortcuts');
  element('h2', 'Keyboard shortcuts', shortcutList);
  for (const [keys, what] of SHORTCUTS) { const row = element('p', '', shortcutList); element('kbd', keys, row); element('span', what, row); }
}
document.addEventListener('keydown', e => {
  const typing = e.target.matches('input,textarea,[contenteditable]');
  if ((e.ctrlKey || e.metaKey) && !e.altKey && (e.key === 'f' || e.key === 'F')) { e.preventDefault(); toggleShortcuts(false); openSearch({ focus: true }); return; }
  if (e.key === 'Escape') { if (shortcutList) toggleShortcuts(false); else if (viewMenu) closeViewMenu(true); else if (mobile.matches && sheet.open) setSheet(false); else if (searching) closeSearch(); else if (world.selected >= 0) stepBack(); return; }
  if (typing || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === '/') { e.preventDefault(); toggleShortcuts(false); openSearch({ focus: true }); }
  else if (e.key === '?') { e.preventDefault(); toggleShortcuts(); }
  else if (shortcutList) toggleShortcuts(false);
  else if (e.target === canvas || e.target === document.body) { if (!mapKey(e) && /^\p{L}$/u.test(e.key) && model) { e.preventDefault(); quickFind(null, e.key); } } // typing on the map starts a search
});
// Rotation and Split View swap the layout; the concept, its diagram, the zoom and the reading history carry over.
mobile.addEventListener('change', () => {
  const selected = world.selected;
  const zoom = world.camera.z;
  closePeek(); closeViewMenu();
  const wasSearching = searching && (!mobile.matches || sheet.open); // measured after the switch: before it, desktop had the panel
  searching = false; panelContent.replaceChildren(); $('sheetTitle').textContent = 'Search'; sheetClose.hidden = true; $('browseBack').hidden = true;
  sheet.full = false; // an enlarged diagram stays open through the turn
  inspector.getAnimations().forEach(a => a.cancel());
  world.setTop(mobile.matches ? 64 : 20);
  if (mobile.matches) {
    const win = conceptWins.get(selected);
    const open = [...conceptWins.values()].sort((a, b) => a.style.zIndex - b.style.zIndex).flatMap(w => [...w._history, w._i]);
    sheetHistory = [...sheetHistory.filter(i => !open.includes(i)), ...open].filter(i => i !== selected);
    sheetDiagram = win?._diagram && !win._diagram.hidden ? win._diagram._activeDiagram : null;
    sheetConcept = -1;
    syncPanel(); syncCovered(); world.resize(); // full width before the camera centres
    if (selected >= 0) detail(selected);
    else if (wasSearching) openSearch({ focus: false });
    else setSheet(false, true);
    syncInset();
  } else {
    syncPanel();
    if (pip && !pip.hidden) { sheetDiagram = pipList[0]?.id; pip.hidden = true; }
    else if (sheet.open && sheetConcept === selected) sheetDiagram = visibleDiagram(panel) || sheetDiagram;
    sheetConcept = -1;
    setSheet(false, true);
    if (wasSearching && selected < 0) openSearch({ focus: false });
    if (selected >= 0) {
      syncCovered(); syncInset(); world.resize();
      world.select(selected, { silent: true });
      world.flyTo({ ...world.worldPosition(selected), z: zoom }, { instant: true });
      openConceptWin(selected);
      const w = conceptWins.get(selected); // what was read on the sheet is what Back returns to
      w._history = sheetHistory.filter(i => i !== selected && !conceptWins.has(i)); w._back.hidden = !w._history.length;
    }
    for (const w of conceptWins.values()) {
      clampInto(w);
      if (w._diagram && !w._diagram.hidden) clampInto(w._diagram);
    }
  }
  syncCovered(); world.resize();
  if (mobile.matches && selected >= 0) world.flyTo({ ...world.worldPosition(selected), z: zoom }, { instant: true });
});
window.visualViewport && window.visualViewport.addEventListener('resize', resizeSheet);
new ResizeObserver(() => { world.resize(); syncInset(); }).observe(canvas);
// On the desktop the title sits beside the Search button, or beside the open panel. The camera only treats the panel as
// covering the map while a branch is open in it, so opening Search never moves the map.
function syncCovered() {
  let v = 0, beside = 0;
  if (!mobile.matches) {
    const edge = (inspector.offsetParent ? inspector : $('searchTrigger')).getBoundingClientRect().right;
    beside = Math.max(0, edge - canvas.getBoundingClientRect().left);
    if (searching && focus >= 0) v = beside + 8;
  }
  world.setLeft(v); workspace.style.setProperty('--beside', beside + 'px'); workspace.style.setProperty('--covered', (inspector.offsetParent && !mobile.matches ? beside : 0) + 'px');
}
new ResizeObserver(syncCovered).observe(inspector); new MutationObserver(syncCovered).observe(inspector, { attributes: true, attributeFilter: ['class'] });
mobile.addEventListener('change', syncCovered); addEventListener('resize', syncCovered);
function followAtlasLink() { const id = location.hash.slice(1); if (id && model && (model.index.has(id) || aliases.has(id))) locate(id); }
// A touch, keyboard command, rotation or API call can precede the idle frame.
// Finish the same graph in place before any handler can consume the records.
if (!original) for (const type of ['pointerdown','wheel','keydown','click','hashchange','resize']) {
  window.addEventListener(type, () => activate?.(), { capture: true, once: true, passive: true });
}
window.addEventListener('hashchange', followAtlasLink);
const api = { world, setLook, get look() { return world.state.theme; }, load, loadEvidence, evidenceReady, get data() { return original; }, get model() { return model; }, get dataset() { return current && current.key; }, locate, focusOn, openSearch, setDark, get sheet() { return sheet; }, built };
if (original) window.__atlas = api;
else Object.defineProperty(window, '__atlas', { configurable: true, get() { activate?.(); return api; } });
(async () => {
  let q = null; try { q = new URLSearchParams(location.search).get('data'); } catch {}
  world.setTop(mobile.matches ? 64 : 20); world.resize(); syncPanel(); setSheet(false, true); syncInset(); syncCovered();
  await load(DATASETS.some(d => d.key === q) ? q : (preview ? 'staged' : 'core'));
  startNotes();
  startOutline();
  // The drawings wait until the plain map is on screen, so they never slow its first appearance.
  requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(startStory)));
  followAtlasLink();
})();

function spring(value, velocity, target, dt, omega) {
  const error = value - target, b = velocity + omega * error, decay = Math.exp(-omega * dt);
  return [target + (error + b * dt) * decay, (velocity - omega * b * dt) * decay];
}
function sample(list, x, y, t) {
  list.push({x,y,t});
  if (list.length > 10) list.shift();
}
function velocity(list, t) {
  const last = list[list.length-1];
  const first = list.find(p => last.t-p.t <= 95);
  const d = last.t-first.t;
  return d >= 5 && t-last.t < 75 ? {x:(last.x-first.x)*1000/d, y:(last.y-first.y)*1000/d} : {x:0,y:0};
}
function sheetDistance() { return Math.max(0, inspector.offsetHeight-sheetToggle.offsetHeight-1); }
// Phone sheet detents: closed, half (the reading height) and full screen; drag the top bar between them.
function halfOffset() { const h = inspector.offsetHeight; return Math.max(0, h - Math.min(innerHeight*.54, h - 66)); }
function renderSheet() {
  inspector.style.transform = mobile.matches ? 'translateY(' + sheet.y + 'px)' : '';
  const closed = !sheet.open && !sheet.frame && !sheet.grab;
  inspector.classList.toggle('closed', closed);
  inspector.classList.toggle('empty', mobile.matches && closed && sheetConcept < 0);
  if (typeof syncInset==='function') syncInset();
}
function moveSheet(now) {
  const dt = sheet.time ? Math.min(.05, (now-sheet.time)/1000) : 1/60;
  sheet.time = now;
  [sheet.y, sheet.vy] = spring(sheet.y, sheet.vy, sheet.target, dt, 19);
  if (Math.abs(sheet.y-sheet.target) < .25 && Math.abs(sheet.vy) < 4) {
    sheet.y = sheet.target;
    sheet.frame = sheet.time = sheet.vy = 0;
  } else sheet.frame = requestAnimationFrame(moveSheet);
  renderSheet();
}
function setSheet(open, immediate = false) {
  const closing = mobile.matches && !open;
  if (closing && panel.contains(document.activeElement)) sheetToggle.focus({preventScroll:true});
  sheet.open = open;
  if (!open) sheet.full = false;
  workspace.classList.toggle('sheet-full', Boolean(mobile.matches && sheet.full));
  sheetToggle.setAttribute('aria-expanded', open);
  panel.inert = closing;
  panel.setAttribute('aria-hidden', String(closing));
  sheet.target = !mobile.matches || (open && sheet.full) ? 0 : open ? halfOffset() : sheetDistance();
  panel.style.setProperty('--sheet-hidden', (mobile.matches && open ? sheet.target : 0) + 'px');
  if (!mobile.matches || immediate || reduced.matches) {
    cancelAnimationFrame(sheet.frame);
    sheet.y = sheet.target;
    sheet.frame = sheet.time = sheet.vy = 0;
    renderSheet();
  } else if (!sheet.frame) {
    sheet.frame = requestAnimationFrame(moveSheet);
  }
}
function resizeSheet() {
  const viewport = window.visualViewport;
  const keyboard = mobile.matches && viewport ?
    Math.max(0, workspace.getBoundingClientRect().bottom - viewport.height - viewport.offsetTop) : 0;
  workspace.style.setProperty('--surface-bottom', keyboard + 'px');
  if (!sheet.grab) setSheet(sheet.open, !sheet.frame);
}
function soften(offset, size) {
  return offset*size*.43/(size+.43*Math.abs(offset));
}
sheetToggle.addEventListener('pointerdown', e => {
  if (!mobile.matches || e.button !== 0 || sheet.grab) return;
  cancelAnimationFrame(sheet.frame);
  sheet.frame = sheet.time = 0;
  sheet.grab = {id:e.pointerId, start:e.clientY, origin:sheet.y, samples:[], moved:false};
  sample(sheet.grab.samples, 0, e.clientY, e.timeStamp);
  sheetToggle.setPointerCapture(e.pointerId);
});
sheetToggle.addEventListener('pointermove', e => {
  const g = sheet.grab;
  if (!g || g.id !== e.pointerId) return;
  const delta = e.clientY-g.start;
  if (!g.moved && Math.abs(delta) < 6) return;
  g.moved = true;
  sample(g.samples, 0, e.clientY, e.timeStamp);
  const travel = sheetDistance(), raw = g.origin+delta, hard = clamp(raw,0,travel);
  sheet.y = hard + soften(raw-hard, 85);
  renderSheet();
});
let suppressSheetClick = false;
function releaseSheet(e) {
  const g = sheet.grab;
  if (!g || g.id !== e.pointerId) return;
  sheet.grab = null;
  const cancelled = e.type !== 'pointerup';
  if (g.moved && !cancelled) {
    const speed = clamp(velocity(g.samples, e.timeStamp).y,-1500,1500);
    sheet.vy = speed;
    const aim = sheet.y + speed*.17, stops = [0, halfOffset(), sheetDistance()];
    const stop = stops.reduce((a, b) => Math.abs(b-aim) < Math.abs(a-aim) ? b : a);
    sheet.full = stop === 0;
    setSheet(stop !== stops[2]);
    suppressSheetClick = true;
    setTimeout(() => { suppressSheetClick = false; }, 0);
  } else setSheet(sheet.open);
}
for (const event of ['pointerup','pointercancel','lostpointercapture']) sheetToggle.addEventListener(event, releaseSheet);
sheetToggle.onclick = () => { if (!suppressSheetClick) setSheet(!sheet.open); };
