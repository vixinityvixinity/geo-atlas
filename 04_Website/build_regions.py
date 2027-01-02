"""Local regions renderer. Use 08_Tools/build_site.py for release."""
from pathlib import Path
import argparse
import base64
import json
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "08_Tools"))
from build_site import load_core, load_preview

site = Path(__file__).resolve().parent
root = site / "regions"
src = root / "src"
world = site / "world"

ap = argparse.ArgumentParser()
mode = ap.add_mutually_exclusive_group()
mode.add_argument("--core-only", action="store_true", help="exclude preview datasets and fixtures")
mode.add_argument("--preview", help="folder with staged.json, editorial_queue.json, stage_report.json to use instead of world/data/staged")
ap.add_argument("--out", help="output folder (default regions/dist)")
ap.add_argument("--candidate-labs", action="store_true", help="preview only: also offer candidate labs from 06_GeoLab/*/outputs that have no Core asset yet (no IDs are allocated)")
args = ap.parse_args()
output = Path(args.out) if args.out else root / "dist"
output.mkdir(parents=True, exist_ok=True)
data = site.parent / "03_Atlas_Core/data"
packed = load_core(data) if args.core_only else load_preview(site, data)
sys.path.insert(0, str(site.parent / "08_Tools/articles"))
import articles  # owner-authored article layer (03_Atlas_Core/articles): separate from Core data, embedded when present
packed["owner_articles"] = articles.article_index()
if not args.core_only:
    staged = Path(args.preview) if args.preview else world / "data" / "staged"
    packed["staged"] = json.loads((staged / "staged.json").read_text(encoding="utf-8"))
    packed["queue"] = json.loads((staged / "editorial_queue.json").read_text(encoding="utf-8"))
    packed["report"] = json.loads((staged / "stage_report.json").read_text(encoding="utf-8"))
    if (staged / "positions.json").exists():
        packed["positions"] = json.loads((staged / "positions.json").read_text(encoding="utf-8"))
diagrams = site.parent / "03_Atlas_Core/visuals/links/diagrams.json"
if diagrams.exists():  # owner-accepted diagram links ship in every build, release included
    packed["diagrams"] = json.loads(diagrams.read_text(encoding="utf-8"))["diagrams"]
    sys.path.insert(0, str(site.parent / "08_Tools/diagrams"))
    import display_copies  # oversized images are shown as screen-sized copies; the source files stay as they are
    for d in packed["diagrams"]:  # a third-party image travels as a data URI under its overlay
        if d.get("image"):
            ext = d["image"].lower().rsplit(".", 1)[-1]
            kind = {"png": "png", "gif": "gif", "svg": "svg+xml"}.get(ext, "jpeg")
            uri = "data:image/%s;base64,%s" % (kind, base64.b64encode(display_copies.shown(d["image"]).read_bytes()).decode())
            d["svg"] = d["svg"].replace("__TGEO_IMAGE__", uri)
text_links = site.parent / "03_Atlas_Core/text_links/description-links.json"
if text_links.exists():  # in-text concept links (08_Tools/descriptions/text_links.py): offsets into description.en, dropped when the text changed
    import zlib
    stored = json.loads(text_links.read_text(encoding="utf-8"))["links"]
    current = {c["id"]: (c.get("description") or {}).get("en") for c in packed["concepts"]}
    packed["text_links"] = {cid: v["l"] for cid, v in stored.items()
                            if current.get(cid) and format(zlib.crc32(current[cid].encode("utf-8")), "08x") == v["h"]}
html = (src / "atlas-shell.html").read_text(encoding="utf-8-sig")
if not args.core_only:
    html = html.replace("<!-- preview-title -->", " · regions renderer (draft)")
    html = html.replace("<!-- preview-note -->", '<span class="provnote" style="display:block;font-size:11px;color:#8a5a1f;letter-spacing:.02em">Draft build · provisional data · not Core</span>')
styles = "\n".join((src / n).read_text(encoding="utf-8-sig") for n in ["atlas.css", "atlas-story.css"])
layout = "\n".join((src / n).read_text(encoding="utf-8-sig") for n in ["atlas-layout.js", "atlas-territory.js"])
world_script = "\n".join((src / n).read_text(encoding="utf-8-sig") for n in ["atlas-paint.js", "atlas-sea.js", "atlas-world.js"])
script = "(0,eval)(document.getElementById('layout-src').textContent);\n" + "\n".join(
    (src / name).read_text(encoding="utf-8-sig") for name in ["atlas-graph.js", "atlas-textlinks.js", "atlas-resize.js", "atlas-study.js", "atlas-skeleton.js", "atlas-app.js", "atlas-map-diagrams.js", "atlas-labs.js", "atlas-river-art.js", "atlas-story.js"])
# River pilot: candidate links and landmark text, kept outside Core until the owner approves them.
story = json.loads((site.parent / "03_Atlas_Core/proposals/river-story-01/story.json").read_text(encoding="utf-8"))
script = "const ATLAS_STORY = " + json.dumps(story, ensure_ascii=False, separators=(",", ":")) + ";\n" + script
gpu = "\n".join((src / name).read_text(encoding="utf-8-sig") for name in ["atlas-lod.js", "atlas-gpu.js"])
script = "if (preferWebGL) {\n" + gpu + "\n}\n" + script
extra_labs = {}
if args.candidate_labs:  # candidate labs travel as pseudo-assets keyed by lab id; nothing is written to Core
    known = {a.get("file") for a in packed.get("assets", [])}
    for manifest in sorted((site.parent / "06_GeoLab").glob("*/outputs/simulation-assets.json")):
        for lab in json.loads(manifest.read_text(encoding="utf-8-sig"))["assets"]:
            page = manifest.parent / lab["entry"]; nodes = [r["id"].upper() for r in lab["conceptRefs"] if r["namespace"] == "tgeo.core"]
            if "geolab/" + lab["entry"] in known or not nodes or not page.exists(): continue
            extra_labs["geolab/" + lab["entry"]] = page.read_text(encoding="utf-8-sig")
            packed.setdefault("assets", []).append({"id": lab["id"], "kind": "simulation", "caption_en": lab["title"], "nodes": nodes, "file": "geolab/" + lab["entry"], "status": "integrated", "candidate": True})
payload = json.dumps(packed, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
labs = {}
for a in packed.get("assets", []):  # lab pages travel as inert text and are only parsed when a lab is opened
    f = a.get("file") or ""
    if a.get("kind") == "simulation" and a.get("status") == "integrated" and f.startswith("geolab/") and (f in extra_labs or (site / "src" / f).exists()):
        labs[f] = extra_labs.get(f) or (site / "src" / f).read_text(encoding="utf-8-sig")
html = (html.replace("<!-- labs -->", json.dumps(labs, ensure_ascii=False).replace("<", "\\u003c")).replace("<!-- styles -->", styles).replace("<!-- data -->", payload)
        .replace("<!-- world -->", world_script.replace("</script", "<\\/script"))
        .replace("<!-- layout -->", layout.replace("</script", "<\\/script")).replace("<!-- logic -->", script.replace("</script", "<\\/script")))
(output / "index.html").write_bytes(html.encode("utf-8"))
# Keep the editor (including styles and persistence) off the map startup path.
for name in ("annotations.js", "annotations.css"):
    shutil.copyfile(src / name, output / name)
if labs:  # an archived GeoLab ships no lab pages or stills
    shutil.copytree(site / "src" / "geolab", output / "geolab", dirs_exist_ok=True)
    posters = output / "geolab" / "posters"  # stills of each lab (06_GeoLab/Shell/poster.cjs); loaded lazily by the concept panel
    posters.mkdir(exist_ok=True)
    for still in (site.parent / "06_GeoLab").glob("*/outputs/*.poster-*.webp"):
        shutil.copy2(still, posters / still.name.replace(".poster-", "-"))
fixtures = world / "src" / "fixtures"
if not args.core_only and fixtures.exists():
    shutil.copytree(fixtures, output / "fixtures", dirs_exist_ok=True)
print("built", output / "index.html", round(len(html) / 1024), "KB")
