from pathlib import Path
import hashlib, json, re, shutil
import zipfile

inputs = Path(".inputs")
site = Path("atlas-site")
src = site / "src"
src.mkdir(parents=True,exist_ok=True)
core = inputs / "tgeo_core_v02"
data = src / "data"
shutil.copytree(core / "data",data,dirs_exist_ok=True)
shutil.copy(core / "validate.py",src / "validate-core.py")
central = Path.home() / "OneDrive/Documents/TGeo Atlas/Source/geography-concept-space-source.zip"
assert hashlib.sha256(central.read_bytes()).hexdigest() == "960bf0d92fc6ac36e4942d9bd02cc8be3eedf9742e490d0a159512e57be8bb78"
with zipfile.ZipFile(central) as original:
    shell = original.read("atlas-shell.html").decode()
    (src / "atlas.css").write_bytes(original.read("atlas.css"))
    legacy = original.read("atlas-data.js").decode()
    former_ui = original.read("atlas.js").decode()

lab = src / "geolab"
lab.mkdir(exist_ok=True)
for name in ("dune-wind-lab.html","simulation-assets.json","simulation-assets.schema.json"):
    shutil.copyfile(inputs / "lab" / name,lab / name)
sim = json.loads((lab / "simulation-assets.json").read_text())["assets"][0]
aliases = json.loads((data / "id_aliases.json").read_text())
assert sim["conceptRefs"] == [{"namespace":"tgeo.viewer","id":"dunes"}]
target = next(a["concept_id"] for a in aliases if a["namespace"]=="viewer-v01" and a["legacy_id"]=="dunes")
assets_file = data / "assets.json"
assets = json.loads(assets_file.read_text(encoding="utf-8"))
asset = next(a for a in assets if a["id"]=="V000006")
assert asset["nodes"]==[target] and (lab / sim["entry"]).is_file()
asset.update(file="geolab/"+sim["entry"],status="integrated",simulation_id=sim["id"],
    manifest="geolab/simulation-assets.json",note="Bundled simulation. See its manifest for model assumptions and limitations.")
assets_file.write_text(json.dumps(assets,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

shell = shell.replace("47 concepts across six branches","concepts across six branches")
shell = re.sub(r'<svg id="map".*?</svg>', '''<canvas id="map" tabindex="0" aria-label="Interactive geography map. Pinch or use plus and minus to zoom. Use Explore for keyboard browsing."></canvas>''',shell,flags=re.S)
shell = shell.replace('<!-- data -->','</script>\n<script id="atlas-data" type="application/json"><!-- data --></script>\n<script>')
shell = shell.replace('<script>\n</script>\n<script id="atlas-data"', '<script id="atlas-data"')
shell = shell.replace('<script id="atlas-data"', '''<dialog id="labDialog" aria-labelledby="labTitle">
  <header class="lab-bar"><h2 id="labTitle">Dune Wind Lab</h2><form method="dialog"><button type="submit">Back to atlas</button></form></header>
  <iframe id="labFrame" title="Dune Wind Lab"></iframe>
</dialog>
<script id="atlas-data"''')
shell = shell.replace('aria-pressed="true">Show cross-links','aria-pressed="false">Show provisional cross-links')
shell = shell.replace('>Cross-link</span>', '>Provisional cross-link</span>')
(src / "atlas-shell.html").write_text(shell,encoding="utf-8")
visual = re.search(r'^function visual\([^\n]+',legacy,re.M).group(0)
sheet = former_ui[former_ui.index("function sample("):former_ui.index("const pointers =")]
spring = former_ui[former_ui.index("function spring("):former_ui.index("let cameraFrame")]
(src / "atlas-sheet.js").write_text(spring+sheet,encoding="utf-8")
(src / "atlas-diagrams.js").write_text(visual+"\n",encoding="utf-8")

renderer = (inputs / "renderer" / "renderer.js").read_text()
renderer = renderer[:renderer.index("$('plus').onclick")]
a = renderer.index("function breadcrumbs()")
b = renderer.index("function locate(",a)
renderer = renderer[:a]+'''function go(id, group = null) {
  focus = id;
  band = group;
  selected = null;
  buildView();
}
function up() {
  if (band !== null) go(focus);
  else if (focus) go(clusters.get(focus)?.parent_cluster || null);
}
function activate(n) {
  if (!n) return;
  if (n.kind === 'cluster') go(n.cluster);
  else if (n.kind === 'band') go(n.cluster, Number(n.id.split(':')[1]));
  else detail(n.id);
}
'''+renderer[b:]
renderer = renderer.replace("canvas=$('graph'), ctx=canvas.getContext('2d',{alpha:false})","canvas=$('map'), ctx=canvas.getContext('2d')")
renderer = renderer.replace("synthetic=false,","").replace("focus===null&&!synthetic","focus===null")
renderer = renderer.replace("searchTimer, lastTap=null","")
renderer = renderer.replace("renderMs=0,;","renderMs=0;")
renderer = renderer.replace("closePanel();calcCounts()", "calcCounts()")
renderer = renderer.replace("... (c.aliases", "...(c.aliases")
renderer = renderer.replace("c.id].filter(Boolean)", "c.id,legacyIds.get(c.id)].filter(Boolean)")
renderer = renderer.replace("for(const a of d.id_aliases||[])aliases.set(a.legacy_id,a.concept_id);", """for(const a of d.id_aliases||[]) {
  if(a.namespace !== 'viewer-v01') continue;
  aliases.set(a.legacy_id,a.concept_id);
  legacyIds.set(a.concept_id,a.legacy_id);
}""")
renderer = renderer.replace("function install(d){", "const legacyIds = new Map();\nfunction install(d){legacyIds.clear();")
renderer = renderer.replace("if(anchor)for(const n of nodes)if(n!==anchor)links.push({a:anchor,b:n,kind:'navigation'});", """const authored = new Set();
for (const edge of data.navigation) {
  const a = byId.get(edge.parent), b = byId.get(edge.child);
  if (a && b && a !== b) { links.push({a,b,kind:'navigation'}); authored.add(b); }
}
if(anchor)for(const n of nodes)if(n!==anchor&&!authored.has(n))links.push({a:anchor,b:n,kind:'navigation'});""")
renderer = re.sub(r"breadcrumbs\(\);\$\('hint'\).*?;invalidate\(\)\}", "renderBrowse();invalidate()}",renderer,count=1)
renderer = renderer.replace("function buildView(){", "function buildView({keepCamera=false, redrawPanel=true}={}){")
renderer = renderer.replace("regrid();fit();renderBrowse();invalidate()}", "regrid();if(!keepCamera)fit();if(redrawPanel)renderBrowse();invalidate()}")
renderer = renderer.replace("ctx.fillStyle='#12181d';ctx.fillRect(0,0,W,H);", "ctx.clearRect(0,0,W,H);const dark=document.documentElement.dataset.theme==='dark';")
renderer = renderer.replace("'#34464b':e.kind==='provisional'?'#a9996b':'#78b6a9'", "(dark?'#769387':'#829b8d'):e.kind==='provisional'?(dark?'#d3aa74':'#956442'):'#3a997b'")
renderer = renderer.replace("ctx.fillStyle='#e8eeee'", "ctx.fillStyle=dark?'#fff':'#263c2d'")
renderer = renderer.replace("ctx.fillStyle='#12181deb';ctx.fillRect(x,y,width,17);ctx.fillStyle='#e3ebec'", "ctx.fillStyle=dark?'#1c302def':'#f8faedee';ctx.beginPath();ctx.roundRect(x,y,width,17,6);ctx.fill();ctx.fillStyle=dark?'#e3ebec':'#263c2d'")
renderer = re.sub(r"\$\('status'\)\.textContent=.*?;if\(moving", "if(moving", renderer,count=1)
renderer = renderer.replace("if(!moving.size)return;const step", "if(!moving.size)return;if(reduced.matches){resetMotion();return}const step")
renderer = renderer.replace("else{selected=null;closePanel()}", "else{selected=null;renderBrowse()}")
renderer = renderer.replace("const p=pos(e);canvas.setPointerCapture", "if(e.button!==0||pointers.size>=2)return;const p=pos(e);canvas.setPointerCapture")
renderer = renderer.replace("if(pointers.size===0)gesture=null;invalidate();return", """if(pointers.size<2){
  gesture=null;
  const [remaining]=pointers;
  if(remaining)drag={id:remaining[0],n:null,start:remaining[1],last:remaining[1],moved:true};
}invalidate();return""")
renderer = renderer.replace("n.x+=dx/camera.z;n.y+=dy/camera.z;tug", "n.x+=dx/camera.z;n.y+=dy/camera.z;tug")
renderer = renderer.replace("if(!other)continue;", "if(!other||moving.size>=24)continue;")
renderer = renderer.replace("if(band!==null){for", "if(band!==null){for")
renderer = renderer.replace("fit();invalidate()}","fit();resizeSheet();invalidate()}",1)
renderer = renderer.replace("const seeds=new Map", "const seeds=new Map")
(src / "atlas-renderer.js").write_text(renderer,encoding="utf-8")

