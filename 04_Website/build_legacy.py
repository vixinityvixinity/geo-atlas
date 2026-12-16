# Deprecated for release. Use 08_Tools/build_site.py from the repository root.
from pathlib import Path
import json
import os
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "08_Tools"))
from build_site import load_preview

root = Path(__file__).resolve().parent
src = root / "src"
output = root / "dist"
output.mkdir(exist_ok=True)
# ATLAS_CORE_DIR pins the legacy site to a frozen Core (CI uses 08_Tools/fixtures/core-pre-fill).
packed = load_preview(root, Path(os.environ.get("ATLAS_CORE_DIR") or root.parent / "03_Atlas_Core/data"))
html = (src / "atlas-shell.html").read_text(encoding="utf-8-sig")
styles = (src / "atlas.css").read_text(encoding="utf-8-sig")
script = "\n".join((src / name).read_text(encoding="utf-8-sig") for name in [
    "atlas-renderer.js", "atlas-labels.js", "atlas-branch-contours.js", "atlas-semantic.js", "atlas-diagrams.js", "atlas-ui.js", "atlas-sheet.js"
])
payload = json.dumps(packed,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
html = html.replace("<!-- styles -->",styles).replace("<!-- data -->",payload).replace("<!-- logic -->",script)
(output / "index.html").write_bytes(html.encode("utf-8"))
shutil.copytree(src / "geolab",output / "geolab",dirs_exist_ok=True)

