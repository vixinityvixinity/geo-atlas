# Deprecated for release. Use 08_Tools/build_site.py from the repository root.
"""Build the world renderer into world/dist/index.html.

Named build_world.py (not build.py) on purpose: the workspace rebuild gate copies a build.py's folder
in isolation, and this build also reads the site's Core copy (src/data) and GeoLab (src/geolab).
Run from anywhere: python 04_Website/build_world.py
"""
from pathlib import Path
import argparse
import json
import shutil

site = Path(__file__).resolve().parent
root = site / "world"
src = root / "src"
ap = argparse.ArgumentParser(description="Build Atlas World. --staged/--out build a review preview (for example the ingestion pilot) without touching world/dist.")
ap.add_argument("--staged", default=str(root / "data" / "staged"), help="staged layer directory (default world/data/staged)")
ap.add_argument("--out", default=str(root / "dist"), help="output directory (default world/dist)")
ap.add_argument("--core", default=str(site / "src" / "data"), help="Core data directory (default the site's Core copy); a candidate Core renders a populated Atlas for review")
args = ap.parse_args()
output = Path(args.out)
output.mkdir(parents=True, exist_ok=True)
data = Path(args.core)  # default: the site's Core copy (drift-checked against 03_Atlas_Core by tgeo.py copies)
manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
packed = {key: json.loads((data / path).read_text(encoding="utf-8")) for key, path in manifest["files"].items()}
packed["manifest"] = manifest
staged = Path(args.staged)
packed["staged"] = json.loads((staged / "staged.json").read_text(encoding="utf-8"))
packed["queue"] = json.loads((staged / "editorial_queue.json").read_text(encoding="utf-8"))
packed["report"] = json.loads((staged / "stage_report.json").read_text(encoding="utf-8"))
html = (src / "atlas-shell.html").read_text(encoding="utf-8-sig")
styles = (src / "atlas.css").read_text(encoding="utf-8-sig")
layout = (src / "atlas-layout.js").read_text(encoding="utf-8-sig")
script = "(0,eval)(document.getElementById('layout-src').textContent);\n" + "\n".join(
    (src / name).read_text(encoding="utf-8-sig")
    for name in ["atlas-graph.js", "atlas-world.js", "atlas-diagrams.js", "atlas-app.js", "atlas-sheet.js"])
payload = json.dumps(packed, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
html = (html.replace("<!-- styles -->", styles).replace("<!-- data -->", payload)
        .replace("<!-- layout -->", layout.replace("</script", "<\\/script")).replace("<!-- logic -->", script.replace("</script", "<\\/script")))
(output / "index.html").write_bytes(html.encode("utf-8"))
shutil.copytree(site / "src" / "geolab", output / "geolab", dirs_exist_ok=True)  # shared with the existing site
if (src / "fixtures").exists():
    shutil.copytree(src / "fixtures", output / "fixtures", dirs_exist_ok=True)
print("built", output / "index.html", round(len(html) / 1024), "KB")