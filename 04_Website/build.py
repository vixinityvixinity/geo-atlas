# Deprecated for release. Use 08_Tools/build_site.py from the repository root.
from pathlib import Path
import json
import shutil

root = Path(__file__).resolve().parent
src = root / "src"
output = root / "dist"
output.mkdir(exist_ok=True)
data = src / "data"
manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
packed = {key:json.loads((data / path).read_text(encoding="utf-8"))
          for key,path in manifest["files"].items()}
packed["manifest"] = manifest
html = (src / "atlas-shell.html").read_text(encoding="utf-8-sig")
styles = (src / "atlas.css").read_text(encoding="utf-8-sig")
script = "\n".join((src / name).read_text(encoding="utf-8-sig") for name in [
    "atlas-renderer.js", "atlas-labels.js", "atlas-branch-contours.js", "atlas-semantic.js", "atlas-diagrams.js", "atlas-ui.js", "atlas-sheet.js"
])
payload = json.dumps(packed,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
html = html.replace("<!-- styles -->",styles).replace("<!-- data -->",payload).replace("<!-- logic -->",script)
(output / "index.html").write_bytes(html.encode("utf-8"))
shutil.copytree(src / "geolab",output / "geolab",dirs_exist_ok=True)

