/* TGeo Concept Space renderer. No dependencies. Atlas Core v0.2 input. */
'use strict';
const $=s=>document.getElementById(s), canvas=$('map'), ctx=canvas.getContext('2d');
const original=JSON.parse($('atlas-data').textContent), CELL=180, TAU=2*Math.PI, palette=['#8bc0a9','#d3aa74','#cc8e91','#8db8da','#b3a0dc','#a9bd84'];
let data,concepts,clusters,children,members,primary,aliases,adj,assets,searchRows,rootColor,focus=null,nodes=[],links=[],grid=new Map(),camera={x:0,y:0,z:1},W=1,H=1,DPR=1,selected=null,drag=null,pointers=new Map(),gesture=null,raf=0,last=0,moving=new Set(),showProvisional=false,viewBounds,visibleCount=0,frames=0,renderMs=0;
const en=c=>c?.label?.en||c?.id||'', key=(x,y)=>`${x},${y}`, add=(map,k,v)=>{if(!map.has(k))map.set(k,[]);map.get(k).push(v)}, hash=s=>{let h=2166136261;for(const c of s)h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0};
const defaultFullAtlas = true;
let fullAtlas = defaultFullAtlas;
const overviewTileWidths = [45,90,180,360,720];
let overviewTiles = [];
let sceneNodes = new Map(), sceneEdges = new Map(), paintedNodes = [];
let conceptPositions = null, browseByCluster, focusedBounds, rootLandmarks;
const labelHits = [];
const legacyIds = new Map();
function install(d){legacyIds.clear();data=d;concepts=new Map(d.concepts.map(c=>[c.id,c]));clusters=new Map(d.clusters.map(c=>[c.id,c]));children=new Map();members=new Map();primary=new Map();aliases=new Map();adj=new Map();assets=new Map();rootColor=new Map();for(const c of d.clusters)add(children,c.parent_cluster||null,c);for(const m of d.spatial_memberships){if(!primary.has(m.concept_id)||m.placement==='primary')primary.set(m.concept_id,m.cluster_id)}for(const [id,c] of primary)add(members,c,concepts.get(id));for(const a of d.id_aliases||[]) {
  if(a.namespace !== 'viewer-v01') continue;
  aliases.set(a.legacy_id,a.concept_id);
  legacyIds.set(a.concept_id,a.legacy_id);
}for(const a of d.assets||[])for(const id of a.nodes)add(assets,id,a);for(const r of d.relationships||[]){if(r.visibility==='verified'&&r.scientific_status==='verified'||r.visibility==='provisional'){add(adj,r.from,r);add(adj,r.to,r)}}for(const [i,c] of (children.get(null)||[]).entries())rootColor.set(c.id,palette[i%palette.length]);searchRows=d.concepts.map(c=>({id:c.id,text:[en(c),c.label?.th,...(c.aliases||[]),c.id,legacyIds.get(c.id)].filter(Boolean).join(' ').toLocaleLowerCase()}));focus=null;selected=null;calcCounts();semantic=buildSemanticModel(d);conceptPositions=null;buildView()}
function color(c){let i=0;while(c&&!rootColor.has(c)&&i++<100)c=clusters.get(c)?.parent_cluster;return rootColor.get(c)||'#93acae'}
function descendantsCount(id){return counts.get(id)||0}let counts=new Map();function calcCounts(){counts=new Map();for(const [id,c] of primary){let k=c,seen=new Set();while(k&&!seen.has(k)){seen.add(k);counts.set(k,(counts.get(k)||0)+1);k=clusters.get(k)?.parent_cluster}}}
function makeNode(id,label,kind,cluster,count=0){return {id,label,kind,cluster,count,color:color(cluster),x:0,y:0,hx:0,hy:0,vx:0,vy:0,r:kind==='cluster'?30:8}}
function boundsOf(ns){if(!ns.length)return {minX:-100,maxX:100,minY:-100,maxY:100};return {minX:Math.min(...ns.map(n=>n.x-95)),maxX:Math.max(...ns.map(n=>n.x+95)),minY:Math.min(...ns.map(n=>n.y-65)),maxY:Math.max(...ns.map(n=>n.y+65))}}
function eligible(r){return r.visibility==='verified'&&r.scientific_status==='verified'||showProvisional&&r.visibility==='provisional'}
function buildView({keepCamera=false, redrawPanel=true}={}) {
  drag=null; gesture=null; pointers.clear(); moving.clear();
  const roots = children.get(null) || [];
  const rootAnchors = new Map(roots.map(cluster => [cluster.anchor,cluster]));
  nodes = [...concepts.values()].map(concept => {
    const cluster = rootAnchors.get(concept.id);
    return cluster ? makeNode(concept.id,cluster.label,'cluster',cluster.id,descendantsCount(cluster.id)) :
      makeNode(concept.id,en(concept),'concept',primary.get(concept.id));
  });
  rootLandmarks = nodes.filter(n => n.kind==='cluster');
  layoutScene();
  sceneNodes = new Map(nodes.map(n => [n.id,n]));
  for (const n of nodes) n.color=color(semantic.classification.get(n.id)||n.cluster);

  // The browse hierarchy and its bounds reference the same world as the map.
  browseByCluster = new Map();
  focusedBounds = new Map();
  for (const c of clusters.values()) {
    const anchor = sceneNodes.get(c.anchor);
    if (!anchor) continue;
    const own = (members.get(c.id) || []).filter(concept => concept && concept.id !== c.anchor);
    const sub = (children.get(c.id) || []).filter(child => sceneNodes.has(child.anchor));
    const entries = [{...anchor,kind:'anchor',label:en(concepts.get(anchor.id)),count:0},
      ...sub.map(child => ({...sceneNodes.get(child.anchor),kind:'cluster',
        cluster:child.id,label:child.label,count:descendantsCount(child.id)})),
      ...own.map(concept => sceneNodes.get(concept.id))];
    browseByCluster.set(c.id,entries);
    focusedBounds.set(c.id,boundsOf(entries));
  }

  links = [];
  const authored = new Set();
  for (const edge of data.navigation) {
    const a=sceneNodes.get(edge.parent), b=sceneNodes.get(edge.child);
    if (a && b && a!==b) {
      links.push({a,b,kind:'navigation'});
      authored.add(b);
    }
  }
  for (const n of nodes) {
    const branch = clusters.get(rootBranch(n.cluster));
    const anchor = sceneNodes.get(branch?.anchor);
    if (anchor && anchor!==n && !authored.has(n)) links.push({a:anchor,b:n,kind:'navigation'});
  }
  const pairs = new Map();
for (const r of semantic.relationships) {
  if (!eligible(r)) continue;
  const a=sceneNodes.get(r.from), b=sceneNodes.get(r.to);
  if (!a || !b || a===b) continue;
  const pair=JSON.stringify([...[a.id,b.id].sort(),r.visibility]);
  const strength=assessedWeight(r);
  const existing=pairs.get(pair);
  if (existing) {
    existing.count++;
    if (strength!==null && (existing.strength===null || strength>existing.strength)) existing.strength=strength;
  } else pairs.set(pair,{a,b,kind:r.visibility,strength,count:1});
}
links.push(...pairs.values());
sceneEdges = new Map();
for (const e of links) {add(sceneEdges,e.a.id,e);add(sceneEdges,e.b.id,e);}
for (const edges of sceneEdges.values()) edges.sort((a,b)=>(b.strength??-1)-(a.strength??-1));
refreshGeometry();
if (!keepCamera) fit();
if (redrawPanel) renderBrowse();
invalidate();
}

function updateGrid(n) {
  const x=Math.floor(n.x/CELL), y=Math.floor(n.y/CELL), cell=key(x,y);
  if (cell===n.cell) return;
  const previous=grid.get(n.cell);
  if (previous) {
    previous.nodes.delete(n);
    if (!previous.nodes.size) grid.delete(n.cell);
  }
  if (!grid.has(cell)) grid.set(cell,{x,y,nodes:new Set()});
  grid.get(cell).nodes.add(n);
  n.cell=cell;
}

function regrid() {
  grid.clear();
  for (const n of nodes) {n.cell=null;updateGrid(n);}
  overviewTiles=[];
  if (nodes.length<=520) return;
  const ordered=[...nodes].sort((a,b)=>
    Number(b.kind==='cluster')-Number(a.kind==='cluster') || sceneImportance(b)-sceneImportance(a) || a.id.localeCompare(b.id));
  for (const width of overviewTileWidths) {
    const tiles=new Map();
    for (const n of ordered) {
      const x=Math.floor(n.hx/width), y=Math.floor(n.hy/width), cell=key(x,y);
      if (!tiles.has(cell)) tiles.set(cell,{x,y,nodes:[n]});
    }
    overviewTiles.push({width,tiles});
  }
}

function viewportBounds(pad=0) {
  const a=world(-pad,-pad), b=world(W+pad,H+pad);
  return {minX:a.x,minY:a.y,maxX:b.x,maxY:b.y};
}

function inBounds(n,b) {
  return n.x>=b.minX && n.x<=b.maxX && n.y>=b.minY && n.y<=b.maxY;
}

function visitTiles(index,width,b,visit) {
  const x0=Math.floor(b.minX/width), x1=Math.floor(b.maxX/width);
  const y0=Math.floor(b.minY/width), y1=Math.floor(b.maxY/width);
  if ((x1-x0+1)*(y1-y0+1)>index.size*3+20) {
    for (const {x,y,nodes} of index.values()) {
      if (x>=x0 && x<=x1 && y>=y0 && y<=y1) visit(nodes);
    }
    return;
  }
  for (let x=x0;x<=x1;x++) for (let y=y0;y<=y1;y++) {
    const tile=index.get(key(x,y));
    if (tile) visit(tile.nodes);
  }
}

function candidates(pad=56,{overview=false}={}) {
  const bounds=viewportBounds(pad), visible=new Set();
  const collect=items=>{
    for (const n of items) if (inBounds(n,bounds)) visible.add(n);
  };
  // Far away, use cached representatives at the resolution supported by the
  // screen. Zooming in switches to the live index of individual concepts.
  const level=overview && camera.z<.55 ?
    overviewTiles.find(l=>l.width*camera.z>=10) || overviewTiles.at(-1) : null;
  if (level) {
    visitTiles(level.tiles,level.width,bounds,collect);
    collect(moving);
    collect(rootLandmarks);
    const active=sceneNodes.get(selected);
    if (active) collect([active]);
  } else visitTiles(grid,CELL,bounds,collect);
  return [...visible];
}
function resize() {
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(1,rect.width), height = Math.max(1,rect.height);
  const dpr = Math.min(window.devicePixelRatio || 1,2);
  if (width === W && height === H && dpr === DPR && canvas.width === Math.round(W*DPR)) return;
  const initialSize = W===1 && H===1;
  W=width; H=height; DPR=dpr;
  canvas.width=Math.round(W*DPR);
  canvas.height=Math.round(H*DPR);
  if (initialSize) fit();
  else invalidate();
  resizeSheet();
}
function browseNodes() {
  return browseByCluster.get(focus) || rootLandmarks;
}

function fit() {
  const bounds = focusedBounds.get(focus) || viewBounds;
  if (!bounds) return;
  const dock = mobile.matches ? 106 : 0;
  const scale = Math.min((W-20)/(bounds.maxX-bounds.minX),(H-48-dock)/(bounds.maxY-bounds.minY));
  camera.z=clamp(scale,.035,1.25);
  camera.x=(bounds.minX+bounds.maxX)/2;
  camera.y=(bounds.minY+bounds.maxY)/2+dock/2/camera.z;
  contourUnit=1/clamp(camera.z,.25,1);
  invalidate();
}

function world(x,y){return {x:(x-W/2)/camera.z+camera.x,y:(y-H/2)/camera.z+camera.y}}function screen(n){return {x:(n.x-camera.x)*camera.z+W/2,y:(n.y-camera.y)*camera.z+H/2}}function zoomAt(f,x=W/2,y=H/2){const before=world(x,y);camera.z=Math.min(5,Math.max(.035,camera.z*f));const after=world(x,y);camera.x+=before.x-after.x;camera.y+=before.y-after.y;invalidate()}
function invalidate() { if (!raf) raf=requestAnimationFrame(draw); }
function physics(dt) {
  if (reduced.matches) { if (moving.size) resetMotion(); return; }
  const step=Math.min(2,dt/16.67), damping=Math.pow(.82,step);
  for (const n of moving) {
    if (drag?.n===n) continue;
    // Interaction has a fixed return stiffness, independent of relationship weights.
    n.vx=(n.vx+(n.hx-n.x)*.013*step)*damping;
    n.vy=(n.vy+(n.hy-n.y)*.013*step)*damping;
    n.x+=n.vx*step; n.y+=n.vy*step;
    if (Math.hypot(n.x-n.hx,n.y-n.hy)<.3 && Math.hypot(n.vx,n.vy)<.08) {
      n.x=n.hx;n.y=n.hy;n.vx=n.vy=0;moving.delete(n);
    }
    updateGrid(n);
  }
}

function drawEdges(shown,dark) {
  const ids = new Set(shown.map(n=>n.id)), drawn = new Set();
  const dense = nodes.length>520;
  const budget = dense ? Math.max(48,Math.floor(W*H/2400)) : 1250;
  const selectedNode = sceneNodes.get(selected);
  const ordered = dense && ids.has(selected) ? [selectedNode,...shown.filter(n=>n!==selectedNode)] : shown;
  for (const n of ordered) {
    if (drawn.size>=budget) break;
    let used = 0;
    for (const edge of sceneEdges.get(n.id)||[]) {
      if (drawn.size>=budget || (dense && used>=(n===selectedNode?12:3))) break;
      if (drawn.has(edge)) continue;
      const bothShown = ids.has(edge.a.id) && ids.has(edge.b.id);
      if ((dense || camera.z<.55) && !bothShown && n!==selectedNode) continue;
      const a=screen(edge.a), b=screen(edge.b);
      // Keep dense views readable without sacrificing selected relationships.
      if (dense && n!==selectedNode && Math.hypot(a.x-b.x,a.y-b.y)>Math.min(W,H)*.42) continue;
      drawn.add(edge);
      used++;
      const navigation=edge.kind==='navigation', weight=edge.strength;
      ctx.strokeStyle=navigation?(dark?'#9ab6ad':'#648479'):
        edge.kind==='provisional'?(dark?'#efc891':'#956442'):'#388a79';
      ctx.lineWidth=navigation?.8:weight===null?.85:.65+2.25*weight;
      ctx.globalAlpha=navigation?.43:weight===null?.25:.24+.65*weight;
      ctx.setLineDash(navigation||edge.kind==='verified' ? [] : weight===null?[1,4]:[4,4]);
      ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();
    }
  }
  ctx.globalAlpha=1;
  ctx.setLineDash([]);
}

function draw(t) {
  raf=0;
  const start=performance.now();
  physics(last?Math.min(34,t-last):16.7); last=t;
  ctx.setTransform(DPR,0,0,DPR,0,0);
  ctx.clearRect(0,0,W,H);
  const dark=document.documentElement.dataset.theme==='dark';
  if (!lightweightView()) paintBranchContours(dark);
  const shown=lightweightView() ? rootLandmarks.filter(n=>inBounds(n,viewportBounds(56))) :
    progressiveNodes(candidates(56,{overview:true}));
  paintedNodes=shown;
  visibleCount=shown.length;
  drawEdges(shown,dark);
  const labels=[];
  for (const n of shown) {
    const p=screen(n), r=nodeRadius(n);
    const active=selected===n.id || drag?.n===n;
    ctx.beginPath();ctx.arc(p.x,p.y,r,0,TAU);
    const paint=dotPaint(n);
    ctx.fillStyle=paint.fill;
    ctx.globalAlpha=paint.alpha;
    ctx.fill();
    ctx.strokeStyle=active?(dark?'#fff':'#203c33'):paint.fill;
    ctx.globalAlpha=active?1:paint.alpha;
    ctx.lineWidth=active?2:1;
    ctx.stroke();
    ctx.globalAlpha=1;
    if (lightweightView() && n.kind==='cluster') {
      ctx.fillStyle=dark?'#fff':'#263c2d';
      ctx.font='11px system-ui';
      ctx.textAlign='center';
      ctx.fillText(String(n.count),p.x,p.y+4);
    }
    labels.push({n,p,r});
  }
  labelHits.length=0;
  const occupied = new ScreenLabelIndex();
  occupied.reserveControls();
  const labelBudget = shown.length>130 ? Math.max(12,Math.floor(W*H/9500)) : Infinity;
  labels.sort((a,b)=>Number(b.n.id===selected)-Number(a.n.id===selected) ||
    Number(b.n.kind==='cluster')-Number(a.n.kind==='cluster') ||
    sceneImportance(b.n)-sceneImportance(a.n) || a.n.id.localeCompare(b.n.id));
  for (const {n,p,r} of labels) {
    if (labelHits.length>=labelBudget) break;
    const importance=sceneImportance(n);
    if (n.kind==='concept' && n.id!==selected && camera.z < 1.31-importance*.78) continue;
    const title=n.kind==='cluster' ? legacyBranchNames[legacyIds.get(n.id)]?.label||n.label : n.label;
    const label=title.length>32?title.slice(0,30)+'…':title;
    ctx.font=(importance>.52?'600 ':'')+(n.kind==='concept'?'12px':'13px')+' system-ui';
    const width=ctx.measureText(label).width+12;
    const contourTop = (branchLabelTop.get(n.cluster)-camera.y)*camera.z+H/2-17;
    const preferredY = n.kind==='cluster' && !lightweightView() ? contourTop : p.y+r+4;
    const b=occupied.place(p,r,width,preferredY);
    if (!b) continue;
    const {x,y}=b;
    labelHits.push({box:b,n});
    const channels=rgbChannels(n.color).join(',');
    ctx.fillStyle=dark?'#142322':'#fafbf6';
    ctx.beginPath();ctx.roundRect(x,y,width,b.h,8);ctx.fill();
    ctx.fillStyle='rgba('+channels+','+(dark?.19:.24)+')';
    ctx.fill();
    ctx.strokeStyle='rgba('+channels+','+(dark?.75:.9)+')';
    ctx.lineWidth=1;
    ctx.stroke();
    ctx.fillStyle=dark?'#e3ebec':'#263c2d';
    ctx.textAlign='center';
    ctx.fillText(label,x+width/2,y+13);
  }
  frames++;
  renderMs=performance.now()-start;
  if (moving.size && (!drag || moving.size>1)) invalidate();
}
function lightweightView() { return !fullAtlas && focus===null; }

function go(id) {
  focus = clusters.has(id) ? id : null;
  selected = null;
  fit();
  renderBrowse();
}
function up() {
  if (focus) go(clusters.get(focus)?.parent_cluster || null);
}
function activate(n) {
  if (!n) return;
  if (n.kind==='cluster') { go(n.cluster); setSheet(true); }
  else detail(n.id);
}
function locate(id, {collapseSheet=false} = {}) {
  id = aliases.get(id) || id;
  const node = sceneNodes.get(id);
  if (!node) return;
  if (lightweightView()) go(primary.get(id));
  camera.z = Math.max(camera.z,.85);
  camera.x = node.x;
  camera.y = node.y + (mobile.matches ? 68/camera.z : 0);
  if (collapseSheet && mobile.matches) setSheet(false,true);
  else detail(id);
  selected = id;
  invalidate();
}
function hit(x,y){for (const {box,n} of labelHits) {
  if (x>=box.x && x<=box.x+box.w && y>=box.y && y<=box.y+box.h) return n;
}
let best=null,dist=Infinity;for(const n of paintedNodes){const p=screen(n),d=Math.hypot(p.x-x,p.y-y),r=n.kind==='concept'?23:Math.max(25,Math.min(46,n.r*camera.z+10));if(d<(lightweightView() ? r : Math.min(r,15))&&d<dist){dist=d;best=n}}return best}function pos(e){const r=canvas.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top}}function tug(n,dx,dy) {
  updateGrid(n);
  if (reduced.matches) return;
  for (const edge of sceneEdges.get(n.id)||[]) {
    const other=edge.a===n?edge.b:edge.a;
    if (!moving.has(other) && moving.size>=24) break;
    const factor=edge.kind==='navigation'?.05:edge.strength===null?.025:.045+.17*edge.strength;
    other.x+=clamp(dx*factor,-12,12);
    other.y+=clamp(dy*factor,-12,12);
    updateGrid(other);
    moving.add(other);
  }
}
canvas.addEventListener('pointerdown',e=>{if(e.button!==0||pointers.size>=2)return;const p=pos(e);canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,p);if(pointers.size===2){const [a,b]=[...pointers.values()];gesture={d:Math.max(1,Math.hypot(a.x-b.x,a.y-b.y)),x:(a.x+b.x)/2,y:(a.y+b.y)/2};if(drag?.n)moving.add(drag.n);drag=null;invalidate();return}if(pointers.size!==1)return;const n=hit(p.x,p.y);drag={id:e.pointerId,n,start:p,last:p,moved:false,samples:[]};if(n){n.vx=n.vy=0;moving.add(n);sample(drag.samples,p.x,p.y,e.timeStamp);invalidate()}});
canvas.addEventListener('pointermove',e=>{if(!pointers.has(e.pointerId))return;const p=pos(e);pointers.set(e.pointerId,p);if(pointers.size===2&&gesture){const [a,b]=[...pointers.values()],d=Math.max(1,Math.hypot(a.x-b.x,a.y-b.y)),x=(a.x+b.x)/2,y=(a.y+b.y)/2;camera.x-=(x-gesture.x)/camera.z;camera.y-=(y-gesture.y)/camera.z;zoomAt(d/gesture.d,x,y);gesture={d,x,y};return}if(!drag||drag.id!==e.pointerId)return;const prior=drag.moved?drag.last:drag.start;const dx=p.x-prior.x,dy=p.y-prior.y;if(Math.hypot(p.x-drag.start.x,p.y-drag.start.y)>5)drag.moved=true;if(drag.n)sample(drag.samples,p.x,p.y,e.timeStamp);if(drag.moved){if(drag.n){const n=drag.n;n.x+=dx/camera.z;n.y+=dy/camera.z;tug(n,dx/camera.z,dy/camera.z)}else{camera.x-=dx/camera.z;camera.y-=dy/camera.z}invalidate()}drag.last=p});
function end(e,cancel=false){pointers.delete(e.pointerId);if(gesture){if(pointers.size<2){
  gesture=null;
  const [remaining]=pointers;
  if(remaining)drag={id:remaining[0],n:null,start:remaining[1],last:remaining[1],moved:true};
}invalidate();return}if(!drag||drag.id!==e.pointerId)return;const d=drag;drag=null;if(d.n){
  if (!cancel && d.moved && !reduced.matches) {
    const speed=velocity(d.samples,e.timeStamp);
    d.n.vx=clamp(speed.x/(60*camera.z),-12,12);
    d.n.vy=clamp(speed.y/(60*camera.z),-12,12);
  }
  moving.add(d.n);
}if(!cancel&&!d.moved){if(d.n)activate(d.n);else{selected=null;renderBrowse()}}invalidate()}canvas.addEventListener('pointerup',e=>end(e));canvas.addEventListener('pointercancel',e=>end(e,true));canvas.addEventListener('lostpointercapture',e=>{if(pointers.has(e.pointerId))end(e,true)});canvas.addEventListener('wheel',e=>{e.preventDefault();let p=pos(e);zoomAt(Math.exp(-e.deltaY*.0015),p.x,p.y)},{passive:false});

