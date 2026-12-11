/* Atlas app shell: datasets, browse, search, inspector, sheet, theme. */
const $ = id => document.getElementById(id);
const original = JSON.parse($('atlas-data').textContent);
const mobile = matchMedia('(max-width: 779px)');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const workspace = $('workspace'), inspector = $('inspector'), sheetToggle = $('sheetToggle'), panel = $('panel'), panelContent = $('panelContent');
const canvas = $('map');
const sheet = { open: false, y: 0, vy: 0, target: 0, frame: 0, time: 0, grab: null };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const world = AtlasWorld.create(canvas);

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
const BRANCH_LIGHT = G.BRANCH_COLORS, BRANCH_DARK = ['#e3a56e', '#62c3cb', '#a9cd6c', '#93a3e4', '#d393c6', '#cdc08e'];
const coreConcepts = new Map(original.concepts.map(c => [c.id, c]));
const knowledgeBy = new Map();
for (const k of original.staged.knowledge) { if (!knowledgeBy.has(k.concept)) knowledgeBy.set(k.concept, []); knowledgeBy.get(k.concept).push(k); }
const assetsBy = new Map();
for (const a of original.assets || []) for (const id of a.nodes) { if (!assetsBy.has(id)) assetsBy.set(id, []); assetsBy.get(id).push(a); }
const aliases = new Map(), legacyIds = new Map();
for (const a of original.id_aliases || []) if (a.namespace === 'viewer-v01') { aliases.set(a.legacy_id, a.concept_id); legacyIds.set(a.concept_id, a.legacy_id); }
const sources = new Map((original.sources || []).map(s => [s.id, s]));

const DATASETS = [
  { key: 'core', title: 'Core concepts', note: original.concepts.length + ' concepts · production', real: true },
  { key: 'staged', title: 'Core + staged proposals', note: (original.concepts.length + original.staged.concepts.length) + ' concepts · real, ' + original.staged.concepts.length + ' pending editorial approval', real: true },
  { key: 'records-664', title: 'Extracted records', note: 'every approved extracted record as a node · reference, not production', real: true, fixture: true },
  { key: 'syn-1900', title: 'Synthetic 1,900', note: 'performance fixture, not Atlas data', synthetic: true, size: 1900 },
  { key: 'syn-5000', title: 'Synthetic 5,000', note: 'performance fixture, not Atlas data', synthetic: true, size: 5000 },
];
const built = new Map();
let current = null, model = null, dark = document.documentElement.dataset.theme === 'dark', lang = 'en', showLinks = true, focus = -1, kids = [], searchRows = [];
let layoutSerial = 0;

function loadFixture(name) {
  return new Promise((resolve, reject) => {
    if (window.ATLAS_FIXTURES && window.ATLAS_FIXTURES[name]) return resolve(window.ATLAS_FIXTURES[name]);
    const s = document.createElement('script'); s.src = 'fixtures/' + name + '.js';
    s.onload = () => window.ATLAS_FIXTURES && window.ATLAS_FIXTURES[name] ? resolve(window.ATLAS_FIXTURES[name]) : reject(new Error('fixture empty'));
    s.onerror = () => reject(new Error('fixture file not found: fixtures/' + name + '.js')); document.head.append(s);
  });
}
let worker = null;
function runLayout(nodes, edges, opts) {
  if (nodes.length <= 900 || !window.Worker) return Promise.resolve(AtlasLayout.layout(nodes, edges, opts));
  const src = $('layout-src').textContent + ';self.onmessage=function(e){var r=self.AtlasLayout.layout(e.data.nodes,e.data.edges,e.data.opts);self.postMessage({x:r.x,y:r.y},[r.x.buffer,r.y.buffer]);};';
  const url = URL.createObjectURL(new Blob([src], { type: 'text/javascript' }));
  return new Promise((resolve, reject) => {
    const w = new Worker(url); worker = w;
    w.onmessage = e => { resolve(e.data); w.terminate(); URL.revokeObjectURL(url); };
    w.onerror = err => { reject(err); w.terminate(); };
    w.postMessage({ nodes, edges, opts });
  });
}
async function buildDataset(key) {
  if (built.has(key)) return built.get(key);
  const def = DATASETS.find(d => d.key === key);
  let m, seeds = null;
  if (key === 'core') m = G.fromCore(original, null);
  else if (key === 'staged') { m = G.fromCore(original, original.staged); seeds = (await buildDataset('core')); }
  else if (key === 'records-664') { m = G.withRecords(G.fromCore(original, original.staged), await loadFixture('records-664')); seeds = await buildDataset('core'); }
  else { const base = await buildDataset('records-664'); m = G.grow(base.model, def.size, key === 'syn-1900' ? 11 : 13); seeds = base; }
  const nodes = m.nodes.map(n => {
    const s = seeds && seeds.index.has(n.id) ? seeds.pos(n.id) : null;
    return { id: n.id, parent: n.parent, branch: n.branch, level: n.level, seed: s, pin: s ? 0.12 : 0 };
  });
  const t0 = performance.now();
  const r = await runLayout(nodes, m.edges.concat(m.soft || []).map(e => ({ a: e.a, b: e.b, w: e.w })), {});
  const x = r.x, y = r.y, index = new Map(m.nodes.map(n => [n.id, n.i]));
  const entry = { model: m, x, y, index, layoutMs: performance.now() - t0, pos: id => { const i = index.get(id); return { x: x[i], y: y[i] }; } };
  built.set(key, entry); return entry;
}
async function load(key, { keepFocus = false } = {}) {
  const serial = ++layoutSerial, def = DATASETS.find(d => d.key === key); if (!def) return;
  const note = $('layoutNote');
  const slow = !built.has(key) && (def.size || 0) > 900;
  if (slow) { note.textContent = 'Laying out ' + def.size.toLocaleString() + ' nodes…'; note.hidden = false; }
  let entry;
  try { entry = await buildDataset(key); } catch (err) { note.textContent = String(err.message || err); note.hidden = false; return; }
  if (serial !== layoutSerial) return;
  note.hidden = true; current = def; model = entry.model; focus = -1;
  kids = Array.from({ length: model.nodes.length }, () => []);
  model.nodes.forEach(n => { if (n.parent >= 0) kids[n.parent].push(n.i); });
  for (const l of kids) l.sort((a, b) => model.nodes[b].imp - model.nodes[a].imp || (model.nodes[a].id < model.nodes[b].id ? -1 : 1));
  world.setTheme(dark); world.setModel(model, entry.x, entry.y, dark ? BRANCH_DARK : BRANCH_LIGHT);
  const counts = { core: 0, proposed: 0, record: 0, synthetic: 0 }; for (const n of model.nodes) counts[n.status]++;
  $('count').textContent = [counts.core + ' concepts', counts.proposed && counts.proposed + ' proposed', counts.record && counts.record + ' records', counts.synthetic && counts.synthetic.toLocaleString() + ' synthetic'].filter(Boolean).join(' · ');
  const banner = $('banner');
  if (def.synthetic) { banner.textContent = 'Synthetic performance fixture · ' + model.nodes.length.toLocaleString() + ' generated nodes · not Atlas data'; banner.hidden = false; }
  else if (def.fixture) { banner.textContent = 'Reference view · every approved extracted record drawn as a node · not production'; banner.hidden = false; }
  else banner.hidden = true;
  buildSearch(); renderBrowse(); syncInset();
  try { const u = new URL(location.href); u.searchParams.set('data', key); history.replaceState(null, '', u); } catch {}
  window.dispatchEvent(new CustomEvent('atlas-loaded', { detail: key }));
}
const statusLabel = n => n.status === 'core' ? 'Core concept' : n.status === 'proposed' && n.concept && n.concept.status === 'enrichment_provisional' ? (n.concept.enrichment && n.concept.enrichment.review === 'claude_secondary' ? 'Proposed · Claude secondary review, not independent' : 'Proposed · enrichment, awaiting independent review') : n.status === 'proposed' ? 'Proposed · pending editorial' : n.status === 'record' ? 'Extracted record' : 'Synthetic';
const colorOf = n => (dark ? BRANCH_DARK : BRANCH_LIGHT)[n.branch % 6];
const en = n => (n.label && n.label.en) || n.id;
const subtreeOf = i => { const out = [], stack = [i]; while (stack.length) { const v = stack.pop(); out.push(v); for (const c of kids[v]) stack.push(c); } return out; };

// ---------------------------------------------------------------- browse
function setPanel(title) { panelContent.replaceChildren(); $('sheetTitle').textContent = title; $('browseBack').hidden = focus < 0 && world.selected < 0; }
function renderBrowse(open = false, headingFocus = false) {
  world.select(-1, { silent: true });
  const f = focus >= 0 ? model.nodes[focus] : null;
  $('mapTitle').textContent = f ? en(f) : 'All branches';
  setPanel(f ? en(f) : 'Browse');
  const h = element('h2', f ? en(f) : 'Browse', panelContent); h.tabIndex = -1;
  if (f) {
    element('p', [f.label.th, f.type].filter(Boolean).join(' · '), panelContent, 'eyebrow');
    const actions = element('div', '', panelContent, 'actions');
    button('Open concept', () => locate(focus), actions);
    button('Up one level', () => { focusOn(f.parent); panelContent.querySelector('h2').focus(); }, actions);
  } else element('p', 'Related ideas sit close together. Zoom for detail; tap a concept to read it.', panelContent, 'sub');
  const list = element('div', '', panelContent, 'cluster-list');
  const entries = f ? kids[focus] : model.nodes.filter(n => n.parent < 0).map(n => n.i);
  pageList(list, entries, i => {
    const n = model.nodes[i], leaf = !kids[i].length;
    listButton(list, en(n), leaf ? (n.label.th || n.type) : (n.sub - 1) + ' ' + (n.sub === 2 ? 'concept' : 'concepts'),
      () => leaf ? locate(i) : focusOn(i), { color: colorOf(n), proposed: n.status === 'proposed', badge: n.status === 'proposed' ? 'Proposed' : '', next: !leaf });
  });
  if (!f) renderSettings();
  if (open) setSheet(true);
  if (headingFocus) h.focus({ preventScroll: true });
}
function focusOn(i) {
  focus = i < 0 ? -1 : i; renderBrowse(true, false);
  if (focus < 0) world.fit(); else world.fitNodes(subtreeOf(focus));
}
function toggleRow(label, hint, pressed, action) {
  const b = button(label, () => { const v = action(); b.setAttribute('aria-pressed', v); }, panelContent, 'setting-toggle'); element('span', '', b);
  b.setAttribute('aria-pressed', pressed);
  if (hint) element('p', hint, panelContent, 'setting-hint');
}
function renderSettings() {
  const sec = inspectorSection('Preview data');
  const seg = element('div', '', sec, 'segmented');
  for (const d of DATASETS) {
    const b = button('', () => load(d.key), seg); b.setAttribute('aria-pressed', current && current.key === d.key);
    const t = element('span', '', b); t.append(d.title); element('small', d.note, t);
  }
  const view = inspectorSection('View');
  const wrap = element('div', '', view);
  const mk = (label, hint, pressed, action) => { const b = button(label, () => { const v = action(); b.setAttribute('aria-pressed', v); }, wrap, 'setting-toggle'); element('span', '', b); b.setAttribute('aria-pressed', pressed); if (hint) element('p', hint, wrap, 'setting-hint'); };
  mk('Relationship lines', 'Faint lines join related concepts across branches. Provisional until scientifically reviewed.', showLinks, () => { showLinks = !showLinks; world.setShowLinks(showLinks); return showLinks; });
  mk('Dark mode', '', dark, () => { setDark(!dark); return dark; });
  const lg = element('div', '', view, 'legend');
  const row = (cls, text, color) => { const s = element('span', '', lg); const i = element('i', '', s, cls); if (color) i.style.cssText = 'width:.62rem;height:.62rem;border-radius:50%;' + color; s.append(text); };
  row('dot', 'Core concept (in the atlas)', 'background:var(--accent)');
  row('', 'Proposed concept (pending editorial approval)', 'border:1.6px solid var(--accent)');
  row('l-tree', 'Parent and subtopic');
  row('l-rel', 'Relationship (provisional)');
  const q = original.queue, report = original.report.counts;
  const qs = inspectorSection('Editorial queue · not on the map');
  const box = element('div', '', qs, 'queue');
  element('p', 'Held back from the graph until the owner decides. ' + q.ontology_questions.length + ' ontology questions, ' + q.held_items.length + ' held records, ' + q.held_relationships.length + ' held relationships; ' + q.withdrawn.items + ' records and ' + q.withdrawn.relationships + ' relationships withdrawn.', box);
  element('p', report.routing['index-only, no concept'] + ' approved records have no concept yet and stay index-only. ' + (report.routing['held: ontology review open'] || 0) + ' wait on an open ontology question.', box);
  for (const o of q.ontology_questions) { const d = element('details', '', box); element('summary', o.label.en + (o.label.th ? ' · ' + o.label.th : ''), d); element('p', o.question || 'Open question.', d); }
}
function setDark(v) {
  dark = v; document.documentElement.dataset.theme = v ? 'dark' : 'light';
  document.querySelector('meta[name="theme-color"]').content = v ? '#101518' : '#f4f1ea';
  try { localStorage.setItem('geography-atlas-theme', v ? 'dark' : 'light'); } catch {}
  world.setTheme(v); world.setColors(v ? BRANCH_DARK : BRANCH_LIGHT);
}
function inspectorSection(label, open = false) {
  const s = element('details', '', panelContent, 'inspector-section'); if (open) s.open = true;
  element('summary', label, s); return element('div', '', s, 'inspector-section-content');
}

// ---------------------------------------------------------------- inspector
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
      const entry = element('details', '', refs); element('summary', f.statement, entry); showPages(f, entry);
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
const KIND_LABEL = { concept: 'Definition', example: 'Example', figure: 'Figure', classification: 'Classification', terminology: 'Term', formula: 'Formula' };
function detail(i) {
  const n = model.nodes[i]; if (!n) return;
  setPanel(en(n));
  element('p', [n.label.th, n.type, n.id].filter(Boolean).join(' · '), panelContent, 'eyebrow');
  const h = element('h2', en(n), panelContent); h.tabIndex = -1;
  const chip = element('span', statusLabel(n), element('p', '', panelContent, 'eyebrow'), 'chip' + (n.status === 'proposed' ? ' proposed' : '')); chip.style.setProperty('--c', colorOf(n));
  const actions = element('div', '', panelContent, 'actions');
  button('Center on map', () => locate(i, { collapse: true }), actions);
  if (n.parent >= 0 || kids[i].length) button('Browse here', () => focusOn(kids[i].length ? i : n.parent), actions);
  for (const a of assetsBy.get(n.id) || []) if (a.kind === 'simulation' && a.status === 'integrated' && /^geolab\/[\w-]+\.html$/.test(a.file)) button('Open ' + a.caption_en, () => openLab(a), actions);
  const ov = inspectorSection('Overview', true);
  const c = n.concept || {};
  if (n.status === 'core') {
    element('p', c.summary || 'No description available.', ov, 'definition');
    if (c.review && c.review.scientific) element('p', 'Scientific review: ' + c.review.scientific, ov, 'eyebrow');
    ov.insertAdjacentHTML('beforeend', visual(legacyIds.get(n.id)));
    for (const a of assetsBy.get(n.id) || []) if (!(a.kind === 'simulation' && a.status === 'integrated') && a.caption_en) element('p', a.caption_en, ov, 'eyebrow');
  } else if (n.status === 'proposed') {
    element('p', c.rationale || 'Proposed from the textbook extraction.', ov, 'definition');
    const parent = n.parent >= 0 ? model.nodes[n.parent] : null;
    element('p', 'Proposed under ' + (parent ? en(parent) : 'its branch') + '. ' + (c.status === 'enrichment_provisional'
      ? (c.enrichment && c.enrichment.review === 'claude_secondary' ? 'Ontology enrichment preview: placement, type, links and evidence claims were accepted by a Claude secondary review (a fresh reviewer, not independent ChatGPT confirmation). It is not in Atlas Core, and its identifier is provisional.' : 'Ontology enrichment preview: placement, type and links were accepted provisionally and await independent review. It is not in Atlas Core, and its identifier is provisional.')
      : 'It is not in Atlas Core: the editorial review has not admitted it, and its identifier is provisional.'), ov, 'eyebrow');
  } else if (n.status === 'record') element('p', 'An approved extracted record (' + n.type + ') shown as its own node only in this reference view. In the atlas it is attached knowledge on its concept.', ov, 'definition');
  else element('p', 'Generated for performance testing. Not Atlas data.', ov, 'definition');
  const ev = c && c.enrichment && c.enrichment.evidence;
  if (ev && (ev.items.length || ev.citations.length)) {  // ontology-enrichment evidence: approved textbook items and external citations
    const sec = inspectorSection('Enrichment evidence · ' + (ev.items.length + ev.citations.length));
    element('p', 'Evidence for the provisional ' + (c.enrichment.kind || 'placement') + ' (tier: ' + (ev.tier || 'textbook') + '). ' + (c.enrichment.review === 'claude_secondary' ? 'Accepted by Claude secondary review; not independent.' : 'Awaiting independent review.'), sec, 'eyebrow');
    const byId = new Map(original.staged.knowledge.map(k => [k.id, k]));
    for (const id of ev.items) { const k = byId.get(id), r = element('div', '', sec, 'record'); element('b', k ? (KIND_LABEL[k.kind] || k.kind) + ' · ' + k.label : id, r); element('p', k ? sourceLine(k) : id, r, 'src'); }
    for (const x of ev.citations) { const r = element('div', '', sec, 'record'); const a = element('a', x.title, r); a.href = x.url; a.target = '_blank'; a.rel = 'noopener'; element('p', '“' + x.quote + '” · ' + x.source_class + ' · ' + x.locator + ' · accessed ' + x.accessed, r, 'src'); }
  }
  const recs = knowledgeBy.get(n.id) || [];
  if (recs.length) {
    const sec = inspectorSection('Textbook records · ' + recs.length);
    element('p', 'Approved for the index; pending editorial admission. These are source records, not verified science.', sec, 'eyebrow');
    for (const k of recs) {
      const r = element('div', '', sec, 'record'); element('b', (KIND_LABEL[k.kind] || k.kind) + ' · ' + k.label, r);
      if (k.gloss) element('p', k.gloss, r);
      if (k.correction) element('p', 'Reviewed correction: ' + k.correction, r);
      element('p', sourceLine(k), r, 'src');
    }
  }
  const hier = [];
  if (n.parent >= 0) hier.push({ i: n.parent, role: 'Parent topic' });
  for (const k of kids[i]) hier.push({ i: k, role: 'Subtopic' });
  if (hier.length) { const list = element('div', '', inspectorSection('Parent and subtopics · ' + hier.length), 'concept-list'); pageList(list, hier, e => listButton(list, en(model.nodes[e.i]), e.role, () => locate(e.i), { color: colorOf(model.nodes[e.i]), proposed: model.nodes[e.i].status === 'proposed' })); }
  const rel = model.edges.filter(e => e.a === i || e.b === i);
  if (rel.length) {
    const list = element('div', '', inspectorSection('Connections · ' + rel.length), 'concept-list');
    pageList(list, rel, e => { const o = e.a === i ? e.b : e.a; listButton(list, en(model.nodes[o]), String(e.type || 'related').replaceAll('_', ' ') + ' · provisional' + (e.w != null ? ' · strength ' + e.w.toFixed(2) : ''), () => locate(o), { color: colorOf(model.nodes[o]), proposed: model.nodes[o].status === 'proposed' }); });
  }
  if (n.status === 'core') renderReferences(n.id);
  setSheet(true, true); h.focus({ preventScroll: true });
}
function locate(i, { collapse = false } = {}) {
  if (typeof i === 'string') { i = aliases.get(i) || i; i = model.index ? model.index.get(i) : model.nodes.findIndex(n => n.id === i); }
  if (i === undefined || i < 0) return;
  if (collapse && mobile.matches) { setSheet(false, true); syncInset(); }
  detail(i);
  if (collapse && mobile.matches) { setSheet(false, true); syncInset(); }
  world.select(i, { fly: true, zoom: Math.max(world.camera.z, 1.25), silent: true });
}
world.on('select', i => { if (i >= 0) { const n = model.nodes[i]; if (n) { detail(i); syncInset(); world.flyTo({ x: world.worldPosition(i).x, y: world.worldPosition(i).y, z: Math.max(world.camera.z, 0.9) }); } } else if (!$('search')) { /* keep panel */ } });
world.on('hover', (i, p) => { const tip = $('tip'); if (i < 0 || !p) { tip.hidden = true; return; } tip.textContent = en(model.nodes[i]); tip.style.left = p.x + 'px'; tip.style.top = p.y + 'px'; tip.hidden = false; });

// ---------------------------------------------------------------- search
const fold = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase();
function buildSearch() {
  const idx = new Map(model.nodes.map(n => [n.id, n.i]));
  model.index = idx;
  searchRows = model.nodes.map(n => ({ i: n.i, text: [n.label.en, n.label.th, n.id, ...((n.concept && n.concept.aliases) || []), legacyIds.get(n.id)].filter(Boolean).join(' ') }));
  for (const r of searchRows) r.text = fold(r.text);
  const via = [];
  if (current.key === 'staged' || current.key === 'core') for (const k of original.staged.knowledge) if (idx.has(k.concept)) via.push({ i: idx.get(k.concept), text: fold([k.label, k.gloss].filter(Boolean).join(' ')), via: k.label });
  searchRows.via = via;
}
function openSearch() {
  if (!$('search')) {
    setPanel('Search'); $('browseBack').hidden = false; panelContent.append($('searchTemplate').content.cloneNode(true));
    const input = $('search'), list = panelContent.querySelector('.concept-list');
    function update() {
      const q = fold(input.value.trim());
      let rows = q ? searchRows.filter(r => r.text.includes(q)).map(r => ({ i: r.i })) : searchRows.slice(0, 400).map(r => ({ i: r.i }));
      const seen = new Set(rows.map(r => r.i));
      rows.sort((a, b) => Number(en(model.nodes[b.i]).toLocaleLowerCase().startsWith(q)) - Number(en(model.nodes[a.i]).toLocaleLowerCase().startsWith(q)) || model.nodes[b.i].imp - model.nodes[a.i].imp);
      if (q) for (const r of searchRows.via) if (r.text.includes(q) && !seen.has(r.i)) { seen.add(r.i); rows.push({ i: r.i, via: r.via }); }
      $('resultStatus').textContent = rows.length ? rows.length.toLocaleString() + (rows.length === 1 ? ' result' : ' results') : 'No matches';
      pageList(list, rows, r => { const n = model.nodes[r.i]; listButton(list, en(n), r.via ? 'In textbook records: ' + r.via : (n.label.th || n.type), () => locate(r.i), { color: colorOf(n), proposed: n.status === 'proposed', badge: n.status === 'proposed' ? 'Proposed' : '' }); });
    }
    input.addEventListener('input', update);
    input.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === 'ArrowDown') { e.preventDefault(); if (e.key === 'Enter') list.firstElementChild?.click(); else list.firstElementChild?.focus(); } });
    update();
  }
  setSheet(true, true); $('search').focus({ preventScroll: true });
}
function openLab(asset) { $('labFrame').src = asset.file; $('labDialog').showModal(); }
$('labDialog').addEventListener('close', () => $('labFrame').removeAttribute('src'));

// ---------------------------------------------------------------- sheet and chrome
function syncInset() { const px = mobile.matches ? (sheet.open ? Math.round(inspector.offsetHeight * 0.94) : 74) : 0; workspace.style.setProperty('--inset', px + 'px'); world.setInset(px); }
{ const raw = setSheet; setSheet = function (open, immediate) { raw(open, immediate); syncInset(); }; }
$('searchTrigger').onclick = openSearch;
$('browseBack').onclick = () => { focusOn(-1); setSheet(true); panelContent.querySelector('h2')?.focus(); };
$('fit').onclick = () => world.fit();
$('zoomin').onclick = () => world.zoomAt(1.4);
$('zoomout').onclick = () => world.zoomAt(1 / 1.4);
$('langToggle').onclick = () => { lang = lang === 'en' ? 'th' : 'en'; world.setLang(lang); $('langToggle').textContent = lang === 'en' ? 'EN' : 'ไทย'; $('langToggle').setAttribute('aria-pressed', lang === 'th'); };
canvas.addEventListener('keydown', e => {
  const k = e.key, step = 80 / world.camera.z, c = world.camera;
  if (k === '+' || k === '=') { e.preventDefault(); $('zoomin').onclick(); } else if (k === '-') { e.preventDefault(); $('zoomout').onclick(); } else if (k === '0') { e.preventDefault(); world.fit(); }
  else if (k.startsWith('Arrow')) { e.preventDefault(); world.flyTo({ x: c.x + (k === 'ArrowRight' ? step : k === 'ArrowLeft' ? -step : 0), y: c.y + (k === 'ArrowDown' ? step : k === 'ArrowUp' ? -step : 0), z: c.z }); }
});
document.addEventListener('keydown', e => {
  if ($('labDialog').open) return;
  if (e.key === 'Escape') { if (mobile.matches && sheet.open) setSheet(false); else if ($('search') || world.selected >= 0) renderBrowse(true); }
  else if (e.key === '/' && !e.altKey && !e.ctrlKey && !e.metaKey && !e.target.matches('input,textarea,[contenteditable]')) { e.preventDefault(); openSearch(); }
});
mobile.addEventListener('change', () => { setSheet(false, true); world.resize(); });
window.visualViewport && window.visualViewport.addEventListener('resize', resizeSheet);
new ResizeObserver(() => { world.resize(); syncInset(); }).observe(canvas);
function followAtlasLink() { const id = location.hash.slice(1); if (id && model && (model.index.has(id) || aliases.has(id))) locate(id); }
window.addEventListener('hashchange', followAtlasLink);
window.__atlas = { world, load, get model() { return model; }, get dataset() { return current && current.key; }, locate, focusOn, openSearch, setDark, get sheet() { return sheet; }, built };
(async () => {
  const q = new URLSearchParams(location.search).get('data');
  world.resize(); setSheet(false, true);
  await load(DATASETS.some(d => d.key === q) ? q : 'staged');
  followAtlasLink();
})();
