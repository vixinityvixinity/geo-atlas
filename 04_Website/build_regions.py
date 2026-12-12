"""Build the regions renderer (organic branch territories, Browse panel) into regions/dist/index.html.

Named build_regions.py (not build.py) for the same reason as build_world.py: the workspace rebuild gate
copies a build.py's folder in isolation, and this build reads the site's Core copy and GeoLab.
Release mode (--core-only) reads 03_Atlas_Core/data directly.
Preview data comes from the Core copy (src/data), the staged extraction layer (world/data/staged) and, optionally,
a candidate Core overlay passed with --preview <dir> (a folder holding staged.json, editorial_queue.json,
stage_report.json). Nothing here writes to 03_Atlas_Core.
Run from anywhere: python 04_Website/build_regions.py [--preview DIR] [--out DIR]
"""
from pathlib import Path
import argparse
import json
import shutil

site = Path(__file__).resolve().parent
root = site / "regions"
src = root / "src"
world = site / "world"

ap = argparse.ArgumentParser()
mode = ap.add_mutually_exclusive_group()
mode.add_argument("--core-only", action="store_true", help="exclude preview datasets and fixtures")
mode.add_argument("--preview", help="folder with staged.json, editorial_queue.json, stage_report.json to use instead of world/data/staged")
ap.add_argument("--out", help="output folder (default regions/dist)")
args = ap.parse_args()
output = Path(args.out) if args.out else root / "dist"
output.mkdir(parents=True, exist_ok=True)
data = site.parent / "03_Atlas_Core/data" if args.core_only else site / "src/data"
manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
packed = {key: json.loads((data / path).read_text(encoding="utf-8")) for key, path in manifest["files"].items()}
packed["manifest"] = manifest
if not args.core_only:
    staged = Path(args.preview) if args.preview else world / "data" / "staged"
    packed["staged"] = json.loads((staged / "staged.json").read_text(encoding="utf-8"))
    packed["queue"] = json.loads((staged / "editorial_queue.json").read_text(encoding="utf-8"))
    packed["report"] = json.loads((staged / "stage_report.json").read_text(encoding="utf-8"))
    if (staged / "positions.json").exists():
        packed["positions"] = json.loads((staged / "positions.json").read_text(encoding="utf-8"))
html = (src / "atlas-shell.html").read_text(encoding="utf-8-sig")
if not args.core_only:
    html = html.replace("<!-- preview-title -->", " · regions renderer (draft)")
    html = html.replace("<!-- preview-note -->", '<span class="provnote" style="display:block;font-size:11px;color:#8a5a1f;letter-spacing:.02em">Draft build · provisional data · not Core</span>')
styles = (src / "atlas.css").read_text(encoding="utf-8-sig")
layout = "\n".join((src / n).read_text(encoding="utf-8-sig") for n in ["atlas-layout.js", "atlas-territory.js"])
script = "(0,eval)(document.getElementById('layout-src').textContent);\n" + "\n".join(
    (src / name).read_text(encoding="utf-8-sig") for name in ["atlas-graph.js", "atlas-world.js", "atlas-app.js"])
payload = json.dumps(packed, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
html = (html.replace("<!-- styles -->", styles).replace("<!-- data -->", payload)
        .replace("<!-- layout -->", layout.replace("</script", "<\\/script")).replace("<!-- logic -->", script.replace("</script", "<\\/script")))
(output / "index.html").write_bytes(html.encode("utf-8"))
shutil.copytree(site / "src" / "geolab", output / "geolab", dirs_exist_ok=True)
fixtures = world / "src" / "fixtures"
if not args.core_only and fixtures.exists():
    shutil.copytree(fixtures, output / "fixtures", dirs_exist_ok=True)
print("built", output / "index.html", round(len(html) / 1024), "KB")
