#!/usr/bin/env python3
"""Re-inline geolab-shell.css/js into every lab (labs stay single files) and refresh their copies in
03_Atlas_Core/geolab, 04_Website/src/geolab and 05_Renderer/geolab where a copy already exists.
Usage: python3 inline.py   (run from anywhere). Replaces text between the GL markers, so labs never drift from the shell."""
import re, pathlib
here = pathlib.Path(__file__).resolve().parent
root = here.parents[1]
css = (here / "geolab-shell.css").read_text(encoding="utf-8")
js = (here / "geolab-shell.js").read_text(encoding="utf-8")
twins = [root / "03_Atlas_Core/geolab", root / "04_Website/src/geolab", root / "05_Renderer/geolab"]
for lab in sorted(root.glob("06_GeoLab/*/outputs/*-lab.html")):
    t = lab.read_text(encoding="utf-8")
    t, n1 = re.subn(r"/\*GL-CSS\*/.*?/\*END-GL-CSS\*/", lambda m: "/*GL-CSS*/\n" + css + "/*END-GL-CSS*/", t, flags=re.S)
    t, n2 = re.subn(r"/\*GL-JS\*/.*?/\*END-GL-JS\*/", lambda m: "/*GL-JS*/\n" + js + "/*END-GL-JS*/", t, flags=re.S)
    assert n1 == 1 and n2 == 1, lab
    lab.write_text(t, encoding="utf-8")
    copies = [d / lab.name for d in twins if (d / lab.name).exists()]
    for c in copies: c.write_text(t, encoding="utf-8")
    print("updated", lab.name, "+", len(copies), "copies")
