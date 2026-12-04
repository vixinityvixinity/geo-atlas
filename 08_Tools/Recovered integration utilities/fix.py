from pathlib import Path
p=Path("atlas-site/src/atlas-renderer.js")
s=p.read_text(encoding="utf-8")
s=s.replace("â€¦","…")
s=s.replace("function locate(id){id=aliases.get(id)||id;const k=primary.get(id);if(!k)return;const c=clusters.get(k), own=(members.get(k)||[]).filter(v=>v&&v.id!==c.anchor);let i=own.findIndex(v=>v.id===id);go(k,own.length>LIMIT&&i>=0?Math.floor(i/LIMIT):null);detail(id);const n=nodes.find(n=>n.id===id);if(n){camera.x=n.x;camera.y=n.y;camera.z=Math.max(camera.z,.85);invalidate()}}", """function locate(id, {collapseSheet=false} = {}) {
  id = aliases.get(id) || id;
  const cluster = primary.get(id);
  if (!cluster) return;
  const anchor = clusters.get(cluster).anchor;
  const own = members.get(cluster).filter(c => c.id !== anchor);
  const offset = own.findIndex(c => c.id === id);
  go(cluster,own.length > LIMIT && offset >= 0 ? Math.floor(offset/LIMIT) : null);
  const node = nodes.find(n => n.id === id);
  if (node) {
    camera.z = Math.max(camera.z,.85);
    camera.x = node.x;
    camera.y = node.y + (mobile.matches ? 68/camera.z : 0);
  }
  if (collapseSheet && mobile.matches) setSheet(false,true);
  else detail(id);
  selected = id;
  invalidate();
}""")
s=s.replace("if (n.kind === 'cluster') go(n.cluster);", "if (n.kind === 'cluster') { go(n.cluster); setSheet(true); }")
s=s.replace("else if (n.kind === 'band') go(n.cluster, Number(n.id.split(':')[1]));", "else if (n.kind === 'band') { go(n.cluster, Number(n.id.split(':')[1])); setSheet(true); }")
s=s.replace("function resize(){let rect=canvas.getBoundingClientRect();W=Math.max(1,rect.width);H=Math.max(1,rect.height);DPR=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(W*DPR);canvas.height=Math.round(H*DPR);fit();resizeSheet();invalidate()}", """function resize() {
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(1,rect.width), height = Math.max(1,rect.height);
  const dpr = Math.min(window.devicePixelRatio || 1,2);
  if (width === W && height === H && dpr === DPR && canvas.width === Math.round(W*DPR)) return;
  W=width; H=height; DPR=dpr;
  canvas.width=Math.round(W*DPR);
  canvas.height=Math.round(H*DPR);
  fit();
  resizeSheet();
}""")
p.write_text(s,encoding="utf-8")
p=Path("atlas-site/src/validate-core.py")
s=p.read_text(encoding="utf-8").replace(".read_text()",".read_text(encoding='utf-8')")
p.write_text(s,encoding="utf-8")
