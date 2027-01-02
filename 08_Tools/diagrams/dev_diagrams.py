#!/usr/bin/env python3
"""Draw the six development diagrams (study flags 234-239) and register them. Deterministic, no model calls.

  python3 08_Tools/diagrams/dev_diagrams.py [world-atlas countries-110m.json]

Writes the SVGs, their entries in visuals/diagrams/specs.json and their part lists in visuals/links/. The world map
needs Natural Earth outlines (npm world-atlas@2, public domain); without the argument the map SVG is left as it is.
The price chart reads proposals/dev-fill-01/gycpi-terms-of-trade.csv (year,index).
"""
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIS = ROOT / "03_Atlas_Core/visuals"
DRAW = VIS / "diagrams"
PRICES = ROOT / "03_Atlas_Core/proposals/dev-fill-01/gycpi-terms-of-trade.csv"
STYLE = ('<style>text{font-family:-apple-system,"SF Pro Text","Helvetica Neue",Arial,sans-serif;font-size:13px;'
         'fill:#1d1d1f}.s{fill:#6e6e73;font-size:11.5px}.t{font-size:15px;font-weight:600}'
         '.ln{stroke:#6e6e73;stroke-width:1;fill:none}</style>')
RED, BLUE, SHADE = "#c4503a", "#2a6f97", "#9ec5e8"


def text(x, y, s, cls="", anchor="", colour="", turn=False):
    attrs = (f' class="{cls}"' if cls else "") + (f' text-anchor="{anchor}"' if anchor else "")
    attrs += (f' style="fill:{colour}"' if colour else "") + (f' transform="rotate(-90 {x} {y})"' if turn else "")
    return f'<text x="{x}" y="{y}"{attrs}>{s}</text>'


def svg(name, title, sub, desc, body, height=440):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 {height}" role="img" aria-labelledby="t d">'
            f'<title id="t">{title}</title><desc id="d">{desc}</desc>{STYLE}\n'
            + text(24, 30, title, "t") + text(24, 48, sub, "s") + "\n")
    (DRAW / name).write_text(head + body + "</svg>\n", encoding="utf-8")


def line(points, colour, width=2.2, dash=""):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}"{extra}/>'


def axes(xlabel, ylabel, x0=80, y0=370, x1=640, y1=76):
    return (f'<path class="ln" d="M{x0} {y1}V{y0}H{x1}"/>'
            + text((x0 + x1) // 2, y0 + 34, xlabel, "s", "middle")
            + text(x0 - 40, (y0 + y1) // 2, ylabel, "s", "middle", turn=True))


def dual_sector():
    body = axes("Labour employed in the modern sector", "Wage and marginal product")
    body += line([(80, 260), (420, 260)], RED) + line([(420, 260), (500, 240), (560, 190), (610, 100)], RED)
    for i, shift in enumerate((0, 130, 260)):
        body += line([(100 + shift, 100), (330 + shift, 340)], BLUE, 1.6 if i else 2.2)
        body += text(334 + shift, 355, f"D{i + 1}", "s")
    body += line([(420, 370), (420, 260)], "#6e6e73", 1, "4 4")
    body += text(90, 250, "Labour supply", colour=RED) + text(112, 96, "Labour demand", colour=BLUE)
    body += text(420, 226, "Lewis turning point", "s", "middle")
    body += text(160, 292, "Surplus labour: wage stays flat", "s", "middle")
    body += text(80, 424, "Profits are reinvested, so labour demand shifts outward (D1, D2, D3).", "s")
    svg("dual-sector-model.svg", "Lewis dual-sector model", "Schematic, not to scale",
        "Labour supply to the modern sector is flat while surplus rural labour lasts, then rises after the Lewis "
        "turning point. Capital accumulation shifts labour demand outward.", body)


def solow():
    x = lambda k: 80 + k * 54  # noqa: E731
    y = lambda v: 370 - v * 62  # noqa: E731
    ks = [i / 10 for i in range(0, 101)]
    out = lambda k: 1.45 * math.sqrt(k)  # noqa: E731
    s, cost = 0.45, 0.24
    star = (s * 1.45 / cost) ** 2
    body = axes("Capital per worker (k)", "Output and investment per worker")
    body += line([(x(k), y(out(k))) for k in ks], BLUE) + line([(x(k), y(s * out(k))) for k in ks], RED)
    body += line([(x(0), y(0)), (x(10), y(cost * 10))], "#1d1d1f", 1.6)
    body += line([(x(star), 370), (x(star), y(cost * star))], "#6e6e73", 1, "4 4")
    body += f'<circle cx="{x(star):.1f}" cy="{y(cost * star):.1f}" r="4" fill="{RED}"/>'
    body += text(636, f"{y(out(10)) - 8:.0f}", "Output f(k)", anchor="end", colour=BLUE)
    body += text(636, f"{y(s * out(10)) + 30:.0f}", "Investment s·f(k)", anchor="end", colour=RED)
    body += text(636, f"{y(cost * 10) - 10:.0f}", "Break-even investment (n+δ)k", anchor="end")
    body += text(f"{x(star):.0f}", 386, "Steady state k*", "s", "middle")
    body += text(80, 424, "Left of k* capital per worker grows; right of it, it shrinks.", "s")
    svg("solow-swan-model.svg", "Solow–Swan model: the steady state", "Schematic, not to scale",
        "Investment s f(k) meets break-even investment (n plus delta) k at the steady-state capital per worker.", body)


def kuznets():
    points = [(110 + i * 5, 340 - 220 * math.sin(math.pi * i / 100)) for i in range(0, 101)]
    body = axes("Income per person", "Inequality (for example the Gini coefficient)")
    body += line(points, RED) + line([(360, 370), (360, 120)], "#6e6e73", 1, "4 4")
    body += text(360, 108, "Turning point", "s", "middle") + text(190, 150, "Kuznets curve", colour=RED)
    body += text(190, 400, "Inequality rises", "s", "middle") + text(530, 400, "Inequality falls", "s", "middle")
    body += text(80, 424, "A hypothesis: many countries do not follow it. The environmental version puts "
                          "pollution on the vertical axis.", "s")
    svg("kuznets-curve.svg", "Kuznets curve", "Schematic inverted U",
        "Inequality first rises and then falls as income per person grows.", body)


def lorenz():
    x = lambda p: 130 + p * 300  # noqa: E731
    y = lambda p: 370 - p * 290  # noqa: E731
    curve = [(x(i / 50), y((i / 50) ** 2.4)) for i in range(51)]
    body = (f'<path class="ln" d="M130 70V370H440"/>'
            + text(285, 404, "Cumulative share of people, poorest first (%)", "s", "middle")
            + text(88, 225, "Cumulative share of income (%)", "s", "middle", turn=True)
            + text(124, 84, "100", "s", "end") + text(124, 370, "0", "s", "end") + text(430, 386, "100", "s", "middle"))
    area = " L".join(f"{a:.1f} {b:.1f}" for a, b in curve)
    body += f'<path d="M{area}Z" fill="{SHADE}" opacity=".55"/>'
    body += f'<path d="M130 370 L{area.replace("130.0 370.0 L", "")} L430 370Z" fill="#f5f5f7"/>'
    body += line([(130, 370), (430, 80)], "#1d1d1f", 1.6) + line(curve, RED)
    body += text(470, 100, "Line of equality") + line([(430, 80), (466, 95)], "#6e6e73", 1)
    body += text(470, 240, "Lorenz curve", colour=RED) + line([(403, 150), (466, 235)], "#6e6e73", 1)
    body += text(300, 235, "A", "t", "middle") + text(385, 320, "B", "t", "middle")
    body += text(470, 300, "Gini coefficient = A / (A + B)")
    svg("lorenz-curve.svg", "Lorenz curve", "Schematic example",
        "The Lorenz curve sags below the line of equality. The Gini coefficient is area A divided by areas A plus B.",
        body)


# Only the countries and regions the source names (irows working paper 86); everything else stays grey.
CORE = ["United States of America", "Canada", "Japan", "Australia", "New Zealand", "Norway", "Sweden", "Finland",
        "Denmark", "Iceland", "United Kingdom", "Ireland", "France", "Spain", "Portugal", "Italy", "Germany",
        "Netherlands", "Belgium", "Luxembourg", "Switzerland", "Austria"]
SEMI = ["Indonesia", "Mexico", "Brazil", "China", "India", "South Africa", "Taiwan", "South Korea"]
PERIPHERY = ["Bangladesh", "Senegal", "Haiti", "Bolivia"]


def world_map(source):
    topo = json.loads(Path(source).read_text(encoding="utf-8"))
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        px = py = 0
        points = []
        for dx, dy in arc:
            px, py = px + dx, py + dy
            points.append((px * sx + tx, py * sy + ty))
        arcs.append(points)

    def ring(ids):
        out = []
        for i in ids:
            part = arcs[i] if i >= 0 else arcs[~i][::-1]
            out += part if not out else part[1:]
        return out

    def path(rings):
        d = ""
        for r in rings:
            points, last = ring(r), None
            for lon, lat in points:
                x, y = 20 + (lon + 180) * 640 / 360, 66 + (84 - lat) * 640 / 360
                jump = last is not None and abs(x - last) > 320  # do not draw across the date line
                d += f'{"M" if last is None or jump else "L"}{x:.1f} {y:.1f}'
                last = x
            d += "Z"
        return d

    groups = {name: colour for names, colour in ((CORE, BLUE), (SEMI, "#d99a2b"), (PERIPHERY, RED)) for name in names}
    found, body = set(), ""
    for g in topo["objects"]["countries"]["geometries"]:
        name = g["properties"]["name"]
        if name == "Antarctica" or not g.get("type"):
            continue
        rings = g["arcs"] if g["type"] == "Polygon" else [r for poly in g["arcs"] for r in poly]
        found.add(name)
        body += f'<path d="{path(rings)}" fill="{groups.get(name, "#d9d9de")}" stroke="#fff" stroke-width=".5"/>'
    if set(groups) - found:
        raise SystemExit(f"countries not on the map: {sorted(set(groups) - found)}")
    y = 400
    for x, colour, label in ((24, BLUE, "Core countries"), (180, "#d99a2b", "Semi-periphery countries"),
                             (390, RED, "Periphery countries")):
        body += f'<rect x="{x}" y="{y - 11}" width="13" height="13" rx="3" fill="{colour}"/>' + text(x + 20, y, label)
    body += text(24, 424, "Grey: not named. The authors call the boundaries approximate and also describe most of "
                          "Africa as periphery.", "s")
    svg("world-system-map.svg", "Core, semi-periphery and periphery",
        "Countries named as examples by Chase-Dunn, Kawano and Brewer (2000)",
        "World map colouring the countries the authors name as core, semi-periphery and periphery.", body)


def price_chart():
    rows = [(int(r["year"]), float(r["index"])) for r in csv.DictReader(PRICES.open(encoding="utf-8"))]
    first, last = rows[0][0], rows[-1][0]
    low, high = min(v for _, v in rows) * 0.9, max(v for _, v in rows) * 1.05
    x = lambda t: 80 + (t - first) * 560 / (last - first)  # noqa: E731
    y = lambda v: 370 - (v - low) * 290 / (high - low)  # noqa: E731
    n = len(rows)
    mt = sum(t for t, _ in rows) / n
    mv = sum(math.log(v) for _, v in rows) / n
    slope = sum((t - mt) * (math.log(v) - mv) for t, v in rows) / sum((t - mt) ** 2 for t, _ in rows)
    trend = [(x(t), y(math.exp(mv + slope * (t - mt)))) for t in range(first, last + 1)]
    body = axes("Year", "Commodity prices relative to manufactures")
    for t in range((first // 20 + 1) * 20, last + 1, 20):
        body += text(f"{x(t):.0f}", 386, t, "s", "middle")
    body += text(80, 386, first, "s", "middle")
    body += line([(x(t), y(v)) for t, v in rows], BLUE, 1.6) + line(trend, RED, 2.2, "6 4")
    body += text(636, f"{trend[-1][1] + 24:.0f}", f"Trend: {slope * 100:+.1f}% a year", anchor="end", colour=RED)
    body += text(80, 424, "Grilli–Yang commodity price index divided by the manufactures unit value index.", "s")
    svg("prebisch-singer-trend.svg", "Prebisch–Singer: commodity prices against manufactures", f"{first}–{last}",
        "The price of primary commodities relative to manufactured goods, with its long-run trend line.", body)


def part(key, label, concept, caption, role="subject"):
    return {"part": key, "label_en": label, "concept": concept, "region": {"svg_text": [label]},
            "caption_en": caption, "status": "accepted", "method": "manual", "role": role}


def register():
    by = {c["label"]["en"]: c["id"] for c in json.loads((ROOT / "03_Atlas_Core/data/concepts.json").read_text("utf-8"))}
    items = [
        ("VIS-P012", "dual-sector-model.svg", "Lewis dual-sector model", "line_chart", "Dual-sector model",
         ["Dual-sector model", "Lewis turning point"],
         [("turning", "Lewis turning point", "Lewis turning point", "Surplus rural labour is used up.")]),
        ("VIS-P013", "solow-swan-model.svg", "Solow–Swan model: the steady state", "line_chart", "Solow–Swan model",
         ["Solow–Swan model"],
         [("steady", "Steady state k*", "Solow–Swan model", "Capital per worker stops changing here.")]),
        ("VIS-P014", "world-system-map.svg", "Core, semi-periphery and periphery", "map", "World-systems theory",
         ["World-systems theory", "Core countries", "Semi-periphery countries", "Periphery countries"],
         [("core", "Core countries", "Core countries", "The high-income countries that dominate the system."),
          ("semi", "Semi-periphery countries", "Semi-periphery countries", "Between the core and the periphery."),
          ("periphery", "Periphery countries", "Periphery countries", "Mainly suppliers of labour and raw materials.")]),
        ("VIS-P015", "kuznets-curve.svg", "Kuznets curve", "line_chart", "Kuznets curve", ["Kuznets curve"],
         [("curve", "Kuznets curve", "Kuznets curve", "Inequality rises, then falls.")]),
        ("VIS-P016", "lorenz-curve.svg", "Lorenz curve", "line_chart", "Lorenz curve",
         ["Lorenz curve", "Gini coefficient"],
         [("lorenz", "Lorenz curve", "Lorenz curve", "Income share of the poorest part of the population."),
          ("gini", "Gini coefficient = A / (A + B)", "Gini coefficient", "0 is full equality, 1 full inequality.")]),
    ]
    if PRICES.exists():
        items.append(("VIS-P017", "prebisch-singer-trend.svg", "Prebisch–Singer: commodity prices against manufactures",
                      "line_chart", "Prebisch–Singer hypothesis", ["Prebisch–Singer hypothesis", "Terms of trade"], []))
    specs = json.loads((DRAW / "specs.json").read_text(encoding="utf-8"))
    specs["items"] = [i for i in specs["items"] if i["id"] not in {x[0] for x in items}]
    for vid, name, title, kind, main, nodes, parts in items:
        shows = (DRAW / name).read_text(encoding="utf-8").split('<desc id="d">')[1].split("</desc>")[0]
        specs["items"].append({
            "id": vid, "kind": "diagram", "visual_type": kind, "title_en": title, "nodes": [by[n] for n in nodes],
            "file": f"03_Atlas_Core/visuals/diagrams/{name}", "shows": shows, "alt_en": shows,
            "origin": "original_drawing", "derived_from_textbook_figure": False,
            "scientific_basis": "general textbook knowledge; independent scientific review pending",
            "review": {"scientific": "pending", "design": "pending"}, "status": "pilot_draft",
            "display": "thumbnail_on_focus"})
        links = {"schema": "tgeo-diagram-links-0.1", "diagram": vid, "file": f"03_Atlas_Core/visuals/diagrams/{name}",
                 "source": {"origin": "original_drawing"}, "main_concept": by[main],
                 "authored_by": "agent (Claude), pending independent review",
                 "parts": [part(k, label, by[c], cap) for k, label, c, cap in parts]}
        (VIS / "links" / f"{vid}.json").write_text(json.dumps(links, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (DRAW / "specs.json").write_text(json.dumps(specs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    dual_sector()
    solow()
    kuznets()
    lorenz()
    if len(sys.argv) > 1:
        world_map(sys.argv[1])
    if PRICES.exists():
        price_chart()
    register()
