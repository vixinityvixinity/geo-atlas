#!/usr/bin/env python3
"""Inline the shared GeoLab shell css/js into this lab and its website copy (same markers as 06_GeoLab/Shell/inline.py)."""
import re, pathlib, shutil
here = pathlib.Path(__file__).resolve().parent
root = here.parents[2]
shell = root / "06_GeoLab" / "Shell"
css = (shell / "geolab-shell.css").read_text(encoding="utf-8")
js = (shell / "geolab-shell.js").read_text(encoding="utf-8")
lab = here.parent / "outputs" / "longshore-drift-lab.html"
t = lab.read_text(encoding="utf-8")
t, n1 = re.subn(r"/\*GL-CSS\*/.*?/\*END-GL-CSS\*/", lambda m: "/*GL-CSS*/\n" + css + "/*END-GL-CSS*/", t, flags=re.S)
t, n2 = re.subn(r"/\*GL-JS\*/.*?/\*END-GL-JS\*/", lambda m: "/*GL-JS*/\n" + js + "/*END-GL-JS*/", t, flags=re.S)
assert n1 == 1 and n2 == 1
lab.write_text(t, encoding="utf-8")
shutil.copy(lab, root / "04_Website/src/geolab/longshore-drift-lab.html")
print("updated", lab.name)
