const mobile = matchMedia('(max-width: 779px)');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const workspace = $('workspace');
const inspector = $('inspector');
const sheetToggle = $('sheetToggle');
const panel = $('panel');
const panelContent = $('panelContent');
const sheet = {open:false,y:0,vy:0,target:0,frame:0,time:0,grab:null};
const clamp = (value,min,max) => Math.max(min,Math.min(max,value));

// Wording for a directed connection read from its target end; vocabulary semantics take precedence.
const INVERSE_RELATION = {
  includes:'included in', is_type_of:'has type', part_of:'has part', drives:'driven by',
  contributes_to:'receives contribution from', modulates:'modulated by', composes:'composed of',
  measures:'measured by', maps:'mapped by', exemplifies:'exemplified by', exemplified_by:'exemplifies',
  occurs_in:'site of', depends_on:'required by', observed_using:'used to observe', studied_by:'studies'
};
function relationLabel(edge, id) {
  const forward = edge.type.replaceAll('_',' ');
  if (edge.from === id) return forward;
  return original.vocabulary?.relationship_semantics?.[edge.type]?.inverse_label || INVERSE_RELATION[edge.type] || forward;
}

function element(tag, value, parent, className) {
  const item = document.createElement(tag);
  item.textContent = value;
  if (className) item.className = className;
  parent.append(item);
  return item;
}

function button(label, action, parent, className) {
  const item = element('button',label,parent,className);
  item.type = 'button';
  item.addEventListener('click',action);
  return item;
}

function listButton(list, label, subtitle, action) {
  const item = button('',action,list,'list-button');
  const body = element('span','',item);
  element('strong',label,body);
  if (subtitle) element('small',subtitle,body);
  return item;
}

function pageList(list, entries, append) {
  const size = 60;
  function show(start) {
    list.replaceChildren();
    const end = Math.min(start+size,entries.length);
    for (const entry of entries.slice(start,end)) append(entry);
    if (entries.length <= size) return;
    const controls = element('div','',list,'actions');
    button('Previous',() => {show(start-size); list.firstElementChild?.focus()},controls).disabled = start === 0;
    button('Next',() => {show(start+size); list.firstElementChild?.focus()},controls).disabled = end === entries.length;
    element('span',(start+1)+'–'+end+' of '+entries.length,controls);
  }
  show(0);
}

function setPanel(title, template) {
  panelContent.replaceChildren();
  $('sheetTitle').textContent = title;
  $('browseBack').hidden = !focus && !selected && !template;
  if (template) panelContent.append($(template).content.cloneNode(true));
}

function renderBrowse(open = false, headingFocus = false) {
  const cluster = clusters.get(focus);
  $('mapTitle').textContent = cluster?.label || (lightweightView() ? 'All clusters' : 'Full atlas');
  $('count').textContent = concepts.size+' concepts · '+children.get(null).length+' branches';
  setPanel(cluster?.label || 'Browse clusters');
  if (!cluster) {
    panelContent.append($('browseTemplate').content.cloneNode(true));
  } else {
    element('h2',cluster.label,panelContent).tabIndex = -1;
    const controls = element('div','',panelContent,'actions');
    button('Up one level',() => {up(); panelContent.querySelector('h2').focus()},controls);
  }
  const list = panelContent.querySelector('.cluster-list') || element('div','',panelContent,'concept-list');
  pageList(list,browseNodes(),n => listButton(list,n.label,n.count ? n.count+' concepts' :
    concepts.get(n.id)?.label?.th || concepts.get(n.id)?.type,() => {
      if (n.kind === 'anchor' || n.kind === 'concept') locate(n.id);
      else { activate(n); setSheet(true); panelContent.querySelector('h2').focus(); }
    }));
  if (!cluster) {
    const cross = $('cross'), mode = $('darkMode'), overview = $('lightweightOverview');
    overview.setAttribute('aria-pressed',!fullAtlas);
    overview.onclick = () => {
      fullAtlas = !fullAtlas;
      go(null);
      if (mobile.matches && fullAtlas) setSheet(false);
      else $('lightweightOverview').focus({preventScroll:true});
    };
    cross.setAttribute('aria-pressed',showProvisional);
    mode.setAttribute('aria-pressed',document.documentElement.dataset.theme === 'dark');
    cross.onclick = () => {
      showProvisional = !showProvisional;
      cross.setAttribute('aria-pressed',showProvisional);
      buildView({keepCamera:true,redrawPanel:false});
    };
    mode.onclick = () => {
      const theme = document.documentElement.dataset;
      const dark = theme.theme !== 'dark';
      theme.theme = dark ? 'dark' : 'light';
      mode.setAttribute('aria-pressed',dark);
      document.querySelector('meta[name="theme-color"]').content = dark ? '#111b1b' : '#f5f4ee';
      try { localStorage.setItem('geography-atlas-theme',theme.theme); } catch {}
      invalidate();
    };
  }
  if (open) setSheet(true);
  if (headingFocus) panelContent.querySelector('h2')?.focus({preventScroll:true});
}

function inspectorSection(label) {
  const section = element('details','',panelContent,'inspector-section');
  element('summary',label,section);
  return element('div','',section,'inspector-section-content');
}

function renderReferences(id) {
  const covers = row => row.subject === id || row.related === id;
  const claims = (data.claims || []).filter(claim => claim.graph_policy === 'audited' && covers(claim));
  const findings = (data.scientific_findings || []).filter(covers);
  if (!claims.length && !findings.length) return;
  const sources = new Map((data.sources || []).map(source => [source.id,source]));
  const originals = new Map((data.finding_sources || []).map(row => [row.id,row]));
  const references = inspectorSection('References');
  function showPages(row, parent) {
    for (const evidence of row.evidence || []) {
      const source = sources.get(evidence.source_id);
      element('p',[source ? source.book+' · Vol. '+source.volume : evidence.source_id,
        'PDF page '+evidence.pdf_page,evidence.locator].filter(Boolean).join(' · '),parent,'eyebrow');
    }
  }
  if (findings.length) {
    element('h4','Scientific findings',references);
    for (const finding of findings) {
      const entry = element('details','',references);
      element('summary',finding.statement,entry);
      showPages(finding,entry);
      const originalClaim = originals.get(finding.id);
      if (originalClaim?.quote && finding.claim_sha256 && originalClaim.claim_sha256 === finding.claim_sha256) {
        const scanStatus = originalClaim.scan_status?.replaceAll('_',' ') || 'status unavailable';
        element('p','Original textbook wording · scan '+scanStatus,entry,'eyebrow');
        element('blockquote',originalClaim.quote,entry).lang = 'th';
      } else {
        element('p','Original wording unavailable',entry,'eyebrow');
      }
      for (const citation of finding.scientific_sources) {
        if (!/^https?:\/\//i.test(citation.url)) continue;
        const link = element('a',citation.title || citation.url,element('p','',entry));
        link.href = citation.url;
        if (citation.locator) link.parentElement.append(' · '+citation.locator);
      }
    }
  }
  if (claims.length) {
    element('h4','Textbook claims',references);
    for (const claim of claims) {
      const entry = element('details','',references);
      element('summary',claim.statement,entry);
      if (claim.quote) element('blockquote',claim.quote,entry).lang = 'th';
      showPages(claim,entry);
      element('p','Scan verified · scientifically supported',entry,'eyebrow');
      if (claim.reference_date) element('p',claim.reference_date,entry);
      if (claim.qualification) element('p',claim.qualification,entry);
    }
  }
}


function detail(id) {
  const concept = concepts.get(id);
  if (!concept) return;
  selected = id;
  setPanel(en(concept));
  element('p',[concept.label.th,concept.type,concept.id].filter(Boolean).join(' · '),panelContent,'eyebrow');
  const heading = element('h2',en(concept),panelContent);
  heading.tabIndex = -1;
  const classification=semantic.categoryLabels.get(id);
  if (classification) {
    const tag=element('span',classification,panelContent,'classification-tag');
    tag.style.setProperty('--tag-color',color(semantic.classification.get(id)));
  }
  const actions = element('div','',panelContent,'actions');
  button('Center on map',() => locate(id,{collapseSheet:true}),actions);
  button('Browse cluster',() => {selected=null;renderBrowse(true,true);invalidate()},actions);
  const overview = inspectorSection('Overview');
  element('p',concept.summary || 'No description available.',overview,'definition');
  if (concept.review?.scientific) element('p','Scientific review: '+concept.review.scientific,overview,'eyebrow');
  overview.insertAdjacentHTML('beforeend',visual(legacyIds.get(id)));
  for (const asset of assets.get(id) || []) {
    if (asset.kind === 'simulation' && asset.status === 'integrated' &&
        /^geolab\/[\w-]+\.html$/.test(asset.file)) {
      button('Open '+asset.caption_en,() => openLab(asset),actions);
    } else if (asset.caption_en) {
      element('p',asset.caption_en,overview,'eyebrow');
    }
  }

  const parentAndChildren = navigationByConcept.get(id) || [];
  if (parentAndChildren.length) {
    const list = element('div','',inspectorSection('Parent and subtopics'),'concept-list');
    pageList(list,parentAndChildren,edge => {
      const parent = edge.child === id;
      const other = parent ? edge.parent : edge.child;
      listButton(list,en(concepts.get(other)),parent?'Parent topic':'Subtopic',() => locate(other));
    });
  }
  const relations = (adj.get(id) || []).filter(eligible);
  if (relations.length) {
    const list = element('div','',inspectorSection('Connections'),'concept-list');
    pageList(list,relations,edge => {
      const other = edge.from === id ? edge.to : edge.from;
      const status = edge.visibility === 'provisional' ? ' · Provisional' : '';
      listButton(list,en(concepts.get(other)),relationLabel(edge,id)+status,() => locate(other));
    });
  }
  renderReferences(id);
  setSheet(true,true);
  heading.focus({preventScroll:true});
  invalidate();
}

function openSearch() {
  if (!$('search')) {
    setPanel('Search concepts','searchTemplate');
    $('browseBack').hidden = false;
    const input = $('search'), list = panelContent.querySelector('.concept-list');
    function update() {
      const query = input.value.trim().toLocaleLowerCase();
      const results = (query ? searchRows.filter(row => row.text.includes(query)) : searchRows)
        .map(row => concepts.get(row.id));
      results.sort((a,b) => Number(en(b).toLocaleLowerCase().startsWith(query)) -
        Number(en(a).toLocaleLowerCase().startsWith(query)) || en(a).localeCompare(en(b)));
      $('resultStatus').textContent = results.length ? results.length+' concepts' : 'No concepts found';
      pageList(list,results,c => listButton(list,en(c),c.label.th || c.type,() => locate(c.id)));
    }
    input.addEventListener('input',update);
    input.addEventListener('keydown',event => {
      if (event.key === 'Enter' || event.key === 'ArrowDown') {
        event.preventDefault();
        if (event.key === 'Enter') list.firstElementChild?.click();
        else list.firstElementChild?.focus();
      }
    });
    update();
  }
  setSheet(true,true);
  $('search').focus({preventScroll:true});
}

function openLab(asset) {
  $('labFrame').src = asset.file;
  $('labDialog').showModal();
}
$('labDialog').addEventListener('close',() => $('labFrame').removeAttribute('src'));

function resetMotion() {
  for (const n of moving) {
    if (drag?.n === n) continue;
    n.x=n.hx; n.y=n.hy; n.vx=n.vy=0;
    moving.delete(n);
    updateGrid(n);
  }
}
function resetPosition() {
  fullAtlas = defaultFullAtlas;
  if (location.hash) history.replaceState(null,'',location.pathname+location.search);
  go(null);
  setSheet(false,true);
}

$('searchTrigger').onclick = openSearch;
$('browseBack').onclick = () => {go(null);setSheet(true);panelContent.querySelector('h2')?.focus()};
$('reset').onclick = resetPosition;
$('fit').onclick = fit;
$('zoomin').onclick = () => zoomAt(1.28);
$('zoomout').onclick = () => zoomAt(1/1.28);
canvas.addEventListener('keydown',event => {
  const action = {'+':$('zoomin').onclick,'=':$('zoomin').onclick,'-':$('zoomout').onclick,'0':fit}[event.key];
  if (action) {event.preventDefault(); action();}
});
document.addEventListener('keydown',event => {
  if ($('labDialog').open) return;
  if (event.key === 'Escape') {
    if (mobile.matches && sheet.open) setSheet(false);
    else if ($('search') || selected) {selected=null;renderBrowse(true);invalidate();}
  } else if (event.key === '/' && !event.altKey && !event.ctrlKey && !event.metaKey &&
      !event.target.matches('input,textarea,[contenteditable]')) {
    event.preventDefault();
    openSearch();
  }
});
mobile.addEventListener('change',() => {setSheet(false,true);resize()});
window.visualViewport?.addEventListener('resize',resizeSheet);

const navigationByConcept = new Map();
for (const edge of original.navigation) {
  add(navigationByConcept,edge.parent,edge);
  add(navigationByConcept,edge.child,edge);
}




