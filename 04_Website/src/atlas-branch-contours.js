function rasterContour({left,right,top,bottom,unit,band,blend,margin,primitives}) {
  const step = Math.max(3*unit,(right-left)/85,(bottom-top)/85);
  const x0 = left-step, y0 = top-step;
  const cols = Math.ceil((right-x0)/step)+2, rows = Math.ceil((bottom-y0)/step)+2;
  const field = new Float32Array(cols*rows).fill(2*band+blend+step);
  // Sample only near each topic or branch, then blend where their footprints meet.
  for (const p of primitives) {
    const xs = clamp(Math.floor((p.left-margin-x0)/step),0,cols-1);
    const xe = clamp(Math.ceil((p.right+margin-x0)/step),0,cols-1);
    const ys = clamp(Math.floor((p.top-margin-y0)/step),0,rows-1);
    const ye = clamp(Math.ceil((p.bottom+margin-y0)/step),0,rows-1);
    for (let y = ys; y <= ye; y++) {
      for (let x = xs, i = y*cols+xs; x <= xe; x++, i++) {
        const a = field[i], b = p.distance(x0+x*step,y0+y*step);
        const overlap = Math.max(0,blend-Math.abs(a-b));
        field[i] = Math.min(a,b)-overlap*overlap/(4*blend);
      }
    }
  }
  return {field,cols,rows,x0,y0,step};
}

function traceContour({field,cols,rows,x0,y0,step}, level) {
  const offset = cols*rows;
  const arcs = new Map();
  function link(a,b) {
    if (!arcs.has(a)) arcs.set(a,[]);
    if (!arcs.has(b)) arcs.set(b,[]);
    arcs.get(a).push(b);
    arcs.get(b).push(a);
  }
  // Marching squares joins crossings using shared grid edges, so each outline closes.
  for (let y = 0; y < rows-1; y++) {
    for (let x = 0, i = y*cols; x < cols-1; x++, i++) {
      const a = field[i], b = field[i+1], c = field[i+cols+1], d = field[i+cols];
      const top = (a < level) !== (b < level), right = (b < level) !== (c < level);
      const bottom = (d < level) !== (c < level), left = (a < level) !== (d < level);
      if (!top && !right && !bottom && !left) continue;
      const crossings = [];
      if (top) crossings.push(i);
      if (right) crossings.push(offset+i+1);
      if (bottom) crossings.push(i+cols);
      if (left) crossings.push(offset+i);
      if (crossings.length === 2) link(crossings[0],crossings[1]);
      if (crossings.length === 4) {
        if (((a+b+c+d)/4 < level) === (a < level)) {
          link(crossings[0],crossings[1]);
          link(crossings[2],crossings[3]);
        } else {
          link(crossings[0],crossings[3]);
          link(crossings[1],crossings[2]);
        }
      }
    }
  }
  function crossing(key) {
    const vertical = key >= offset;
    const i = vertical ? key-offset : key;
    const t = (level-field[i])/(field[i+(vertical ? cols : 1)]-field[i]);
    return [x0+(i%cols+(vertical ? 0 : t))*step,y0+(Math.floor(i/cols)+(vertical ? t : 0))*step];
  }
  const pair = (x,y) => x.toFixed(1)+' '+y.toFixed(1);
  const midpoint = (a,b) => pair((a[0]+b[0])/2,(a[1]+b[1])/2);
  const seen = new Set();
  let path = '';
  for (const start of arcs.keys()) {
    if (seen.has(start)) continue;
    const points = [];
    let prev = null, next = start;
    while (next !== undefined && !seen.has(next)) {
      seen.add(next);
      points.push(crossing(next));
      const current = next;
      next = arcs.get(current).find(edge => edge !== prev);
      prev = current;
    }
    if (next !== start || points.length < 4) continue;
    path += 'M'+midpoint(points[points.length-1],points[0]);
    for (let i = 0; i < points.length; i++) {
      path += 'Q'+pair(...points[i])+' '+midpoint(points[i],points[(i+1)%points.length]);
    }
    path += 'Z';
  }
  return path;
}

const legacyBranchNames = {
  core:{label:'Core concepts',x:380,y:105}, physical:{label:'Physical',x:203,y:340},
  human:{label:'Human',x:569,y:405}, integrated:{label:'Integrated',x:394,y:560},
  technical:{label:'Techniques',x:183,y:745}, regional:{label:'Regional',x:550,y:775}
};
const branchLabelHits = [];
const branchLabelTop = new Map();
let contourGroups = [], contourUnit = 1;

function isFullView() { return fullAtlas && focus === null; }

function rootBranch(id) {
  while (clusters.get(id)?.parent_cluster) id = clusters.get(id).parent_cluster;
  return id;
}

function arrangeGlobal(items, portrait) {
  const seeds = new Map(data.layout.map(seed => [seed.concept_id,seed]));
  const branches = new Map();
  for (const node of items) add(branches,rootBranch(node.cluster),node);
  let branchIndex = 0;
  for (const branch of branches.values()) {
    const root = branch[0];
    const name = legacyIds.get(root.id);
    const origin = seeds.get(root.id) || {x:300+branchIndex*350,y:350};
    const center = portrait ? legacyBranchNames[name] || origin : origin;
    branchIndex++;
    const unplaced = [];
    const used = [];
    for (const n of branch) {
      const seed = seeds.get(n.id);
      if (!seed && n !== root) { unplaced.push(n); continue; }
      n.x = n.hx = center.x + ((seed?.x ?? origin.x)-origin.x)*(portrait?.63:1);
      n.y = n.hy = center.y + ((seed?.y ?? origin.y)-origin.y)*(portrait?.66:1);
      used.push(n);
    }
    // Unseeded concepts stay near their own branch and clear space for seeded dots.
    let slot = 0;
    for (const n of unplaced) {
      let x, y;
      do {
        const angle = slot*2.399963;
        const radius = 26*Math.sqrt(++slot);
        x = center.x+Math.cos(angle)*radius;
        y = center.y+Math.sin(angle)*radius;
      } while (unplaced.length < 150 && used.some(p => Math.hypot(p.x-x,p.y-y)<21));
      n.x=n.hx=x; n.y=n.hy=y;
      used.push(n);
    }
  }
}

function refreshGeometry() {
  viewBounds = boundsOf(nodes);
  regrid();
  contourGroups = [];
  branchLabelTop.clear();
  const groups = new Map();
  for (const n of nodes) {
    const id = isFullView() ? rootBranch(n.cluster) : focus || n.cluster;
    add(groups,id,n);
    branchLabelTop.set(id,Math.min(branchLabelTop.get(id) ?? Infinity,n.y));
  }
  const byBranch = new Map();
  for (const [id,items] of groups) {
    if (items.length < 2 || items.length > 350) continue;
    const group = {items, edges:[], color:items[0].color, path:null, bounds:boundsOf(items), wasMoving:false};
    contourGroups.push(group);
    for (const n of items) byBranch.set(n,group);
  }
  for (const edge of links) {
    const group = byBranch.get(edge.a);
    if (edge.kind === 'navigation' && group && group === byBranch.get(edge.b)) group.edges.push(edge);
  }
}

function contourGeometry(group, unit) {
  const primitives = [];
  function capsule(x,y,ex,ey,radius) {
    const dx = ex-x, dy = ey-y, length = dx*dx+dy*dy || 1;
    primitives.push({
      left:Math.min(x,ex)-radius,right:Math.max(x,ex)+radius,
      top:Math.min(y,ey)-radius,bottom:Math.max(y,ey)+radius,
      distance(px,py) {
        const t = clamp(((px-x)*dx+(py-y)*dy)/length,0,1);
        return Math.hypot(px-x-t*dx,py-y-t*dy)-radius;
      }
    });
  }
  for (const n of group.items) capsule(n.x,n.y,n.x,n.y,(7+12*sceneImportance(n))*unit);
  for (const {a,b} of group.edges) capsule(a.x,a.y,b.x,b.y,5.5*unit);
  const band = 3*unit, blend = 7*unit, margin = 17*unit;
  const field = rasterContour({
    left:Math.min(...primitives.map(p=>p.left))-margin,
    right:Math.max(...primitives.map(p=>p.right))+margin,
    top:Math.min(...primitives.map(p=>p.top))-margin,
    bottom:Math.max(...primitives.map(p=>p.bottom))+margin,
    unit,band,blend,margin,primitives
  });
  return new Path2D(traceContour(field,band));
}

function contourPigment(group,paints,unit) {
  const b=group.bounds, padding=45*unit;
  const left=b.minX-padding, top=b.minY-padding;
  const width=b.maxX-b.minX+2*padding, height=b.maxY-b.minY+2*padding;
  // Cache a small world-space color field. The contour itself stays a vector path.
  const scale=Math.min(1,512/Math.max(width,height));
  const surface=group.pigmentSurface || document.createElement('canvas');
  group.pigmentSurface=surface;
  const rasterWidth=Math.ceil(width*scale), rasterHeight=Math.ceil(height*scale);
  if (surface.width!==rasterWidth) surface.width=rasterWidth;
  if (surface.height!==rasterHeight) surface.height=rasterHeight;
  const buffer=surface.getContext('2d');
  buffer.setTransform(1,0,0,1,0,0);
  buffer.clearRect(0,0,rasterWidth,rasterHeight);
  buffer.setTransform(scale,0,0,scale,-left*scale,-top*scale);

  group.items.forEach((node,index)=>{
    const paint=paints[index];
    const core=(7+12*sceneImportance(node))*unit;
    const radius=core+29*unit;
    const gradient=buffer.createRadialGradient(node.x,node.y,0,node.x,node.y,radius);
    gradient.addColorStop(0,paint.fill);
    gradient.addColorStop(.25+core/radius/2,paint.fill);
    gradient.addColorStop(1,'transparent');
    buffer.globalAlpha=paint.alpha;
    buffer.fillStyle=gradient;
    buffer.fillRect(node.x-radius,node.y-radius,2*radius,2*radius);
  });

  const pattern=ctx.createPattern(surface,'no-repeat');
  pattern?.setTransform(new DOMMatrix().translate(left,top).scale(1/scale));
  return pattern;
}

function paintBranchContours(dark) {
  // Keep the world-space curves stable when panning. Only moving or resized
  // branches need fresh geometry; the cache survives ordinary camera movement.
  const unit = contourUnit;
  ctx.save();
  ctx.translate(W/2-camera.x*camera.z,H/2-camera.y*camera.z);
  ctx.scale(camera.z,camera.z);
  ctx.lineWidth = .9/camera.z;
  const viewport=viewportBounds(56);
  for (const group of contourGroups) {
    const isMoving=group.items.some(n=>moving.has(n));
    if (isMoving || group.wasMoving) group.bounds=boundsOf(group.items);
    group.wasMoving=isMoving;
    const b=group.bounds, padding=32*unit;
    if (b.maxX+padding<viewport.minX || b.minX-padding>viewport.maxX ||
        b.maxY+padding<viewport.minY || b.minY-padding>viewport.maxY) continue;
    const positions = group.items.flatMap(n => [n.x,n.y]);
    const reshaped=!group.path || group.unit!==unit ||
      positions.some((value,i)=>value!==group.positions[i]);
    if (reshaped) {
      group.path=contourGeometry(group,unit);
      group.unit=unit;
      group.positions=positions;
    }
    const paints=group.items.map(dotPaint);
    const recolored=paints.some((paint,i)=>paint.fill!==group.paints?.[i]?.fill ||
      paint.alpha!==group.paints?.[i]?.alpha);
    if (reshaped || recolored) {
      group.pigment=contourPigment(group,paints,unit);
      group.paints=paints;
    }
    ctx.fillStyle=group.color+(dark?'0f':'12');
    ctx.fill(group.path,'evenodd');
    ctx.strokeStyle=group.color+(dark?'65':'60');
    ctx.stroke(group.path);
    if (group.pigment) {
      ctx.fillStyle=group.pigment;
      ctx.globalAlpha=dark?.28:.25;
      ctx.fill(group.path,'evenodd');
      ctx.strokeStyle=group.pigment;
      ctx.globalAlpha=dark?.84:.82;
      ctx.stroke(group.path);
      ctx.globalAlpha=1;
    }
  }
  ctx.restore();
}
