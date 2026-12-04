/* Semantic scores and equilibrium are derived from Core once per dataset. */
const taxonomicBase = {
  discipline:.72, system:.68, concept:.52, process:.49, technique:.43,
  phenomenon:.42, environment:.40, region:.37, variable:.36
};
const prerequisiteTypes = new Set(['drives','modulates','contributes_to','foundational_to']);
let semantic = null;

function assessedWeight(edge) {
  const value = edge.strength;
  return typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= 1 ? value : null;
}

function buildSemanticModel(dataset) {
  const category = new Map(dataset.categories.map(c=>[c.id,c]));
  const clusterByCategory = new Map(dataset.clusters.filter(c=>c.category_hint).map(c=>[c.category_hint,c.id]));
  const primaryCategory = new Map(dataset.memberships.filter(m=>m.role==='primary').map(m=>[m.concept_id,m.category_id]));
  const classification = new Map();
  const inherited = new Map();
  function classificationBranch(id, seen = new Set()) {
    if (inherited.has(id)) return inherited.get(id);
    if (seen.has(id)) return null;
    const record = category.get(id);
    if (!record) return null;
    seen.add(id);
    for (const parent of record.parents) {
      const branch = classificationBranch(parent,seen);
      if (branch) { inherited.set(id,branch); return branch; }
    }
    const branch = clusterByCategory.get(id);
    return branch ? rootBranch(branch) : null;
  }
  for (const concept of dataset.concepts) {
    classification.set(concept.id,classificationBranch(primaryCategory.get(concept.id)) ||
      rootBranch(primary.get(concept.id)));
  }

  const relationships = dataset.relationships.filter(r => r.visibility === 'provisional' ||
    r.visibility === 'verified' && r.scientific_status === 'verified');
  const anchors = new Set(dataset.categories.map(c=>c.anchor));
  const colorContacts = new Map();
  const topAnchors = new Set((children.get(null)||[]).map(c=>c.anchor));
  const stats = new Map(dataset.concepts.map(c=>[c.id,{connections:[],facets:new Map(),prerequisites:0,children:0}]));
  for (const link of dataset.navigation) {
    const source = stats.get(link.parent);
    if (source) source.children++;
  }
  for (const edge of relationships) {
    const weight = assessedWeight(edge);
    if (weight === null || weight === 0) continue;
    for (const [id,other] of [[edge.from,edge.to],[edge.to,edge.from]]) {
      const entry = stats.get(id);
      if (!entry || !stats.has(other)) continue;
      entry.connections.push(weight);
      const branch = classification.get(other);
      if (branch && branch !== classification.get(id)) {
        if (!colorContacts.has(id)) colorContacts.set(id,new Map());
        const contacts = colorContacts.get(id);
        if (weight > (contacts.get(branch)?.weight ?? 0)) contacts.set(branch,{id:other,branch,weight});
      }
      const facet = primaryCategory.get(other) || classification.get(other);
      if (facet && facet !== (primaryCategory.get(id)||classification.get(id))) {
        entry.facets.set(facet,Math.max(entry.facets.get(facet)||0,weight));
      }
    }
    if (prerequisiteTypes.has(edge.type) && stats.has(edge.from)) {
      stats.get(edge.from).prerequisites += weight;
    }
  }
  const scores = new Map(), clusterRanges = new Map();
  for (const c of dataset.concepts) {
    const entry = stats.get(c.id);
    const strongest = entry.connections.sort((a,b)=>b-a).slice(0,4).reduce((a,b)=>a+b*b,0);
    const interdisciplinary = [...entry.facets.values()].sort((a,b)=>b-a).slice(0,3).reduce((a,b)=>a+b*b,0);
    const foundation = Math.min(1,(taxonomicBase[c.type]??.32)+
      (anchors.has(c.id)?.12:0)+(topAnchors.has(c.id)?.12:0));
    const global = .64*foundation + .15*Math.min(1,strongest/2) +
      .14*Math.min(1,(entry.prerequisites+.18*Math.log2(1+entry.children))/1.6) +
      .07*Math.min(1,interdisciplinary/1.4);
    const exam = typeof c.exam_relevance === 'number' && c.exam_relevance>=0 && c.exam_relevance<=1 ?
      c.exam_relevance : null;
    scores.set(c.id,{global,local:global,exam,status:'provisional'});
    const id = primary.get(c.id);
    const range = clusterRanges.get(id)||{min:Infinity,max:-Infinity};
    range.min=Math.min(range.min,global); range.max=Math.max(range.max,global);
    clusterRanges.set(id,range);
  }
  for (const [id,score] of scores) {
    const {min,max} = clusterRanges.get(primary.get(id));
    if (max > min) score.local = .62*score.global+.38*(score.global-min)/(max-min);
  }
  for (const [id,contacts] of colorContacts) {
    colorContacts.set(id,[...contacts.values()].sort((a,b)=>b.weight-a.weight).slice(0,3));
  }
  const categoryLabels = new Map();
  for (const [id,categoryId] of primaryCategory) {
    const name=category.get(categoryId)?.label;
    if (name) categoryLabels.set(id,name);
  }
  return {scores,classification,categoryLabels,colorContacts,relationships,topAnchors,layouts:new Map()};
}

function equilibriumDistance(weight) {
  return weight === null ? null : 52+118*(1-weight);
}

function semanticPositions(portrait) {
  if (semantic.layouts.has(portrait)) return semantic.layouts.get(portrait);
  const anchors = (children.get(null)||[]).map(c=>({id:c.anchor,cluster:c.id}));
  const items = [...anchors];
  for (const c of concepts.values()) {
    if (!semantic.topAnchors.has(c.id)) items.push({id:c.id,cluster:primary.get(c.id)});
  }
  arrangeGlobal(items,portrait);
  const positions = new Map(items.map(p=>[p.id,p]));

  // Scoped relaxation on known assessments. Fixed anchors give each scene and
  // zoom level the same coordinates. Editorial seed positions remain springs.
  const constraints = semantic.relationships.flatMap(edge=>{
    const weight = assessedWeight(edge);
    const a=positions.get(edge.from), b=positions.get(edge.to);
    return weight>0 && a && b && a!==b ? [{a,b,weight,target:equilibriumDistance(weight)}] : [];
  });
  const affected = new Set(constraints.flatMap(({a,b})=>[a,b]));
  for (let step=0;step<14;step++) {
    for (const p of affected) {
      p.dx=(p.hx-p.x)*.065;
      p.dy=(p.hy-p.y)*.065;
    }
    for (const {a,b,weight,target} of constraints) {
      const dx=b.x-a.x, dy=b.y-a.y, length=Math.hypot(dx,dy)||1;
      const difference=(length-target)*(.035+.17*weight*weight);
      const shift=clamp(difference,-11,11)/length;
      a.dx+=dx*shift; a.dy+=dy*shift;
      b.dx-=dx*shift; b.dy-=dy*shift;
    }
    for (const p of affected) {
      if (semantic.topAnchors.has(p.id)) continue;
      const dx=p.x+clamp(p.dx,-17,17)-p.hx, dy=p.y+clamp(p.dy,-17,17)-p.hy;
      const bound=Math.min(1,138/(Math.hypot(dx,dy)||1));
      p.x=p.hx+dx*bound; p.y=p.hy+dy*bound;
    }
  }
  semantic.layouts.set(portrait,positions);
  return positions;
}

function layoutScene() {
  const positions = semanticPositions(W<H*.92);
  for (const n of nodes) {
    let p = positions.get(n.id);
    if (n.kind==='band') {
      const anchor=positions.get(clusters.get(n.cluster).anchor);
      const index=Number(n.id.split(':')[1]);
      const angle=index*2.399963, radius=62*Math.sqrt(index+1);
      p={x:anchor.x+Math.cos(angle)*radius,y:anchor.y+Math.sin(angle)*radius};
    }
    if (!p) continue;
    n.x=n.hx=p.x; n.y=n.hy=p.y;
  }
}

function sceneImportance(n) {
  const score=semantic.scores.get(n.id);
  return score ? (focus===null?score.global:score.local) : .45;
}

function nodeRadius(n) {
  const importance=sceneImportance(n);
  if (n.kind==='cluster' && !isFullView()) return 12+15*importance;
  if (n.kind==='band') return 12;
  return (n.kind==='anchor'||n.kind==='cluster'?5:2.5) + importance*(3+Math.min(2,camera.z));
}

function progressiveNodes(items) {
  if (items.length<=520) return items;
  const cells=new Map();
  for (const n of items) {
    const p=screen(n);
    const id=key(Math.floor(p.x/11),Math.floor(p.y/11));
    const prior=cells.get(id);
    if (!prior || sceneImportance(n)>sceneImportance(prior)) cells.set(id,n);
  }
  const priority = items.filter(n=>n.kind==='cluster' || n.id===selected);
  const ordered = [...new Set([...priority,...[...cells.values()].sort((a,b)=>sceneImportance(b)-sceneImportance(a))])];
  return ordered.slice(0,520);
}


const colorChannels = new Map();
function rgbChannels(hex) {
  if (!colorChannels.has(hex)) {
    colorChannels.set(hex,[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)));
  }
  return colorChannels.get(hex);
}

function dotPaint(n) {
  if (!moving.size && n.dotPaint) return n.dotPaint;
  if (n.kind==='band' || semantic.topAnchors.has(n.id)) return {fill:n.color,alpha:1};

  const branch=semantic.classification.get(n.id) || rootBranch(n.cluster);
  const world=semanticPositions(W<H*.92);
  const anchorId=clusters.get(branch)?.anchor;
  const anchor=sceneNodes.get(anchorId) || world.get(anchorId);
  const distance=anchor ? Math.hypot(n.x-anchor.x,n.y-anchor.y) : 0;
  // Fade in atlas coordinates so zooming alone does not change the color.
  const alpha=.60+.40/(1+(distance/115)**2);
  let fill=n.color;
  const contacts=semantic.colorContacts.get(n.id);
  if (contacts?.length) {
    const rgb=[...rgbChannels(n.color)];
    let combined=1;
    for (const contact of contacts) {
      const other=sceneNodes.get(contact.id) || world.get(contact.id);
      if (!other) continue;
      const gap=Math.hypot(n.x-other.x,n.y-other.y);
      const influence=.95*contact.weight/(1+(gap/128)**2);
      const tint=rgbChannels(color(contact.branch));
      for (let i=0;i<rgb.length;i++) rgb[i]+=tint[i]*influence;
      combined+=influence;
    }
    fill='rgb('+rgb.map(channel=>Math.round(channel/combined)).join(',')+')';
  }
  const paint={fill,alpha};
  if (!moving.size) n.dotPaint=paint;
  return paint;
}
