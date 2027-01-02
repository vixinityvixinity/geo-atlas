"""Builds the map templates of the drawing tool from Natural Earth (public domain).

    python map_templates.py <folder with the Natural Earth geojson files>

Needs, from github.com/nvkelso/natural-earth-vector tag v5.1.2, geojson/:
ne_50m_admin_0_countries, ne_10m_admin_0_countries, ne_10m_admin_1_states_provinces.
Borders are Natural Earth's default (de facto) ones. Names are the dataset's own.
"""
import json
import math
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "04_Website/regions/src"


def simplify(points, tolerance):
    """Douglas-Peucker on an open line."""
    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = points[a], points[b]
        dx, dy = x1 - x0, y1 - y0
        long = math.hypot(dx, dy)
        worst, at = tolerance, None
        for i in range(a + 1, b):
            x, y = points[i]
            d = abs(dx * (y - y0) - dy * (x - x0)) / long if long else math.hypot(x - x0, y - y0)
            if d > worst:
                worst, at = d, i
        if at is not None:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [points[i] for i in sorted(keep)]


def area(ring):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))) / 2


def rings(geometry):
    polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    return [polygon[i] for polygon in polygons for i in range(len(polygon))]


def pack(ring, tolerance):
    """[x0, y0, dx, dy, ...] in hundredths of a degree."""
    # A ring's ends meet, so it is simplified in two halves.
    half = len(ring) // 2
    line = simplify(ring[:half + 1], tolerance)[:-1] + simplify(ring[half:], tolerance)
    out, last = [], (0, 0)
    for x, y in line:
        here = (round(x * 100), round(y * 100))
        if out and here == last:
            continue
        out += [here[0] - last[0], here[1] - last[1]]
        last = here
    return out if len(out) >= 6 else None


def shape(name, geometry, tolerance, window=None):
    """One named area. Specks are dropped, but every area keeps its largest piece."""
    parts = rings(geometry)
    if window:
        w, s, e, n = window
        parts = [r for r in parts if max(p[0] for p in r) >= w and min(p[0] for p in r) <= e
                 and max(p[1] for p in r) >= s and min(p[1] for p in r) <= n]
    if not parts:
        return None
    biggest = max(parts, key=area)
    packed = [pack(r, tolerance) for r in parts if r is biggest or area(r) > (tolerance * 3) ** 2]
    packed = [p for p in packed if p]
    if not packed:  # a country smaller than the tolerance, such as a city state
        packed = [pack(biggest, tolerance / 20)]
    return {"n": name, "r": packed}


def write(key, areas, context=()):
    data = {"areas": sorted(areas, key=lambda a: a["n"])}
    if context:
        data["context"] = list(context)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    path = OUT / f"map-{key}.js"
    path.write_text("// Made by 08_Tools/diagrams/map_templates.py from Natural Earth (public domain). Do not edit.\n"
                    f"(globalThis.TGeoMapData ||= {{}}).{key} = {text};\n", encoding="utf-8")
    print(path.name, len(data["areas"]), "areas", round(path.stat().st_size / 1024), "KB")


def main(folder):
    def load(name):
        return json.loads((Path(folder) / f"{name}.geojson").read_text(encoding="utf-8"))["features"]

    world = [shape(f["properties"]["NAME_LONG"], f["geometry"], .07) for f in load("ne_50m_admin_0_countries")
             if f["properties"]["NAME_LONG"] != "Antarctica"]
    write("world", [a for a in world if a])

    window = (91, -11.5, 142, 29)  # the same as the template in draw-maps.js
    fine = load("ne_10m_admin_0_countries")
    sea = [shape(f["properties"]["NAME_LONG"], f["geometry"], .025, window) for f in fine]
    write("sea", [a for a in sea if a])

    window = (96.5, 5, 106.5, 21)
    provinces = [shape(f["properties"]["name_en"], f["geometry"], .012)
                 for f in load("ne_10m_admin_1_states_provinces") if f["properties"]["adm0_a3"] == "THA"]
    around = [shape(f["properties"]["NAME_LONG"], f["geometry"], .012, window) for f in fine
              if f["properties"]["ADM0_A3"] != "THA"]
    write("thailand", [a for a in provinces if a], [a for a in around if a])


if __name__ == "__main__":
    main(sys.argv[1])
