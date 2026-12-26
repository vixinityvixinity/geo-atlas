#!/usr/bin/env python3
"""Inline the shared GeoLab shell css/js into this lab (same markers as 06_GeoLab/Shell/inline.py)."""
import re, pathlib
here = pathlib.Path(__file__).resolve().parent
shell = here.parents[1] / "Shell"
css = (shell / "geolab-shell.css").read_text(encoding="utf-8")
js = (shell / "geolab-shell.js").read_text(encoding="utf-8")
lab = here.parent / "outputs" / "flood-hydrograph-lab.html"
t = lab.read_text(encoding="utf-8")
t, n1 = re.subn(r"/\*GL-CSS\*/.*?/\*END-GL-CSS\*/", lambda m: "/*GL-CSS*/\n" + css + "/*END-GL-CSS*/", t, flags=re.S)
t, n2 = re.subn(r"/\*GL-JS\*/.*?/\*END-GL-JS\*/", lambda m: "/*GL-JS*/\n" + js + "/*END-GL-JS*/", t, flags=re.S)
assert n1 == 1 and n2 == 1
lab.write_text(t, encoding="utf-8")
print("updated", lab.name)
