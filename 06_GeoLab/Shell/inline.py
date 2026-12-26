#!/usr/bin/env python3
"""Re-inline geolab-shell.css/js into each lab (labs stay single files).
Usage: python3 inline.py   (run from anywhere). Replaces text between the GL markers."""
import re, pathlib
here = pathlib.Path(__file__).resolve().parent
root = here.parents[1]
css = (here / "geolab-shell.css").read_text(encoding="utf-8")
js = (here / "geolab-shell.js").read_text(encoding="utf-8")
labs = [root / "04_Website/src/geolab/dune-wind-lab.html", root / "04_Website/src/geolab/river-meander-lab.html"]
for lab in labs:
    t = lab.read_text(encoding="utf-8")
    t, n1 = re.subn(r"/\*GL-CSS\*/.*?/\*END-GL-CSS\*/", lambda m: "/*GL-CSS*/\n" + css + "/*END-GL-CSS*/", t, flags=re.S)
    t, n2 = re.subn(r"/\*GL-JS\*/.*?/\*END-GL-JS\*/", lambda m: "/*GL-JS*/\n" + js + "/*END-GL-JS*/", t, flags=re.S)
    assert n1 == 1 and n2 == 1, lab
    lab.write_text(t, encoding="utf-8")
    twin = root / "06_GeoLab" / ("Dune Wind Lab" if "dune" in lab.name else "River Meander Lab") / "outputs" / lab.name
    twin.write_text(t, encoding="utf-8")
    print("updated", lab.name, "and", twin.relative_to(root))
