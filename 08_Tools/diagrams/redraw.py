#!/usr/bin/env python3
"""Redraw our own figures (meander, stratovolcano) and draw the Prebisch-Singer sketch. Deterministic, no model calls.

  python3 08_Tools/diagrams/redraw.py && python3 08_Tools/diagrams/links.py build

Style: one warm land palette, one water blue, labels beside what they name with a hairline leader, type large enough
to read on a phone. CSS is scoped to each figure's class because inline SVG styles are shared by the whole page.
Label strings are the contract with visuals/links/*.json (region.svg_text): change both together.
"""
import math
from pathlib import Path

DRAW = Path(__file__).resolve().parents[2] / "03_Atlas_Core/visuals/diagrams"
INK, GREY, RULE = "#1d1d1f", "#62626a", "#8e8e93"
WATER, WATER_D, SAND, LAND, SOIL, ROCK, HOT, RED = (
    "#a9d3ee", "#1f6690", "#e9c877", "#e6ead6", "#c3ab86", "#8f7f6b", "#e4622a", "#b4432e")


def text(x, y, s, cls="", anchor="", fill=""):
    a = (f' class="{cls}"' if cls else "") + (f' text-anchor="{anchor}"' if anchor else "") + (f' style="fill:{fill}"' if fill else "")
    return f'<text x="{x:g}" y="{y:g}"{a}>{s}</text>'


def path(d, fill="none", stroke="none", w=1, extra=""):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{extra}/>'


def poly(pts, close=False):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + ("Z" if close else "")


def leader(x1, y1, x2, y2):
    return path(f"M{x1} {y1}L{x2} {y2}", stroke=INK, w=1) + f'<circle cx="{x2}" cy="{y2}" r="2.4" fill="{INK}"/>'


def save(name, key, title, sub, desc, body, height):
    style = (f'<style>.{key} text{{font-family:-apple-system,"SF Pro Text","Helvetica Neue",Arial,sans-serif;font-size:15px;fill:{INK}}}'
             f'.{key} .s{{fill:{GREY};font-size:13px}}.{key} .t{{font-size:19px;font-weight:650;letter-spacing:-.01em}}'
             f'.{key} .h{{font-weight:600}}</style>')
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" class="{key}" viewBox="0 0 680 {height}" role="img" aria-label="{title}">'
            f'<title>{title}</title><desc>{desc}</desc>{style}\n' + text(24, 34, title, "t") + text(24, 55, sub, "s") + "\n")
    (DRAW / name).write_text(head + "".join(body) + "</svg>\n", encoding="utf-8")


def meander():
    x0, x1, mid, amp, wave, half = 24, 656, 214, 62, 330, 27
    first = 150  # crest of the first bend (top of the figure)

    def y(x):
        return mid - amp * math.cos(2 * math.pi * (x - first) / wave)

    def bend(x):  # +1 where the outer bank is the upper one, -1 where it is the lower one
        return math.cos(2 * math.pi * (x - first) / wave)

    def offset(x, d):  # point at distance d from the centreline, positive = up the page
        slope = (y(x + .5) - y(x - .5))
        n = math.hypot(1, slope)
        return x + d * slope / n, y(x) - d / n

    xs = [x0 - 40 + i * 3 for i in range((x1 - x0 + 80) // 3 + 1)]
    upper, lower = [offset(x, half) for x in xs], [offset(x, -half) for x in xs]
    b = [f'<clipPath id="mdr-plan"><rect x="24" y="72" width="632" height="278" rx="14"/></clipPath>',
         f'<g clip-path="url(#mdr-plan)"><rect x="24" y="72" width="632" height="278" fill="{LAND}"/>',
         path(poly(upper + lower[::-1], True), WATER)]
    crests = [first + wave / 2 * i for i in range(3)]
    for i, c in enumerate(crests):
        side = 1 if i % 2 == 0 else -1  # outer side of this bend
        span = [c - 78 + j * 3 for j in range(53)]
        bulge = [max(0.0, math.cos(math.pi * (x - c) / 156)) for x in span]
        bar = [offset(x, -side * half) for x in span]  # along the inner bank, reaching into the channel
        tip = [offset(x, -side * half + side * 25 * k) for x, k in zip(span, bulge)]
        b.append(path(poly(bar + tip[::-1], True), SAND))
        cut = [offset(c - 62 + j * 3, side * half) for j in range(42)]
        b.append(path(poly(cut), stroke="#7a4a2b", w=6))
    for edge in (upper, lower):
        b.append(path(poly(edge), stroke=WATER_D, w=1))
    thal = [offset(x, 15 * bend(x - 14)) for x in xs]  # fastest flow swings to the outer bank, a little past each apex
    b.append(path(poly(thal), stroke=WATER_D, w=2.2, extra=' stroke-dasharray="7 6"'))
    for x in (232, 398):
        (ax, ay), (bx, by) = offset(x - 9, 15 * bend(x - 23)), offset(x + 9, 15 * bend(x - 5))
        ang = math.degrees(math.atan2(by - ay, bx - ax))
        b.append(f'<path d="M-7 -6L6 0L-7 6Z" fill="{WATER_D}" transform="translate({bx:.1f} {by:.1f}) rotate({ang:.1f})"/>')
    b.append("</g>")
    ytop, ybot = offset(first, half)[1], offset(first, -half)[1]
    b += [path(f"M{first} {ytop - 16}V{ybot + 24}", stroke=INK, w=1.4, extra=' stroke-dasharray="3 3"'),
          text(first - 8, ytop - 8, "A", "h", "end"), text(first - 8, ybot + 24, "A′", "h", "end")]
    # cut bank of the middle bend (below), point bar inside the same bend (above)
    c = crests[1]
    b += [leader(c - 20, 322, c - 20, offset(c - 20, -half)[1] + 1), text(c - 30, 338, "Cut bank", "h", "end"),
          text(c - 20, 338, "erosion, outer bend", "s"),
          leader(c, 190, c, offset(c, half)[1] + 10), text(c, 168, "Point bar", "h", "middle"),
          text(c, 184, "deposition, inner bend", "s", "middle"),
          path("M498 92h30", stroke=WATER_D, w=2.2, extra=' stroke-dasharray="7 6"'), text(536, 97, "Thalweg")]
    # cross-section
    top, water = 392, 428
    bed = "M24 412H150C160 416 158 432 172 448C188 468 180 500 226 516C268 530 316 520 372 496C438 470 500 438 566 424C596 418 620 412 656 410"
    b += [f'<rect x="24" y="{top - 22}" width="632" height="188" rx="14" fill="#f5f5f7"/>',
          path("M158.5 428C162 436 165 441 172 448C188 468 180 500 226 516C268 530 316 520 372 496C438 470 495 442 545 429Z", WATER),
          path(bed + "V544Q656 558 642 558H38Q24 558 24 544Z", SOIL),
          path("M262 522C306 522 338 511 372 496C438 470 500 438 566 424C548 440 500 462 440 490C384 516 322 530 262 522Z", SAND),
          path(bed, stroke=INK, w=1.6), path("M158.5 428H545", stroke=WATER_D, w=1.2),
          path("M150 412C160 416 158 432 172 448C188 468 180 500 226 516", stroke="#7a4a2b", w=5),
          f'<ellipse cx="228" cy="468" rx="30" ry="18" fill="{WATER_D}" opacity=".28"/>',
          text(228, 473, "fast", "s", "middle", INK), text(455, 447, "slow", "s", "middle", INK),
          path("M262 441C318 441 372 446 414 456", stroke=WATER_D, w=1.6), path("M262 441l10-4.5M262 441l10 4.5", stroke=WATER_D, w=1.6),
          path("M392 478C346 494 300 506 262 506", stroke=WATER_D, w=1.6), path("M392 478l-11 0M392 478l-7 9", stroke=WATER_D, w=1.6),
          text(38, 394, "A  outer bank", "h"), text(642, 394, "inner bank  A′", "h", "end"),
          text(38, 470, "steep, undercut", "s", fill=INK), text(642, 470, "gentle slope of", "s", "end", INK),
          text(642, 486, "sand and gravel", "s", "end", INK),
          text(24, 586, "Water near the bed moves from the outer to the inner bank, carrying sediment with it,", "s"),
          text(24, 604, "so the bend grows outwards and slowly migrates.", "s")]
    save("meander.svg", "fg-meander", "River meander", "Seen from above, and cut across at A–A′. Not to scale.",
         "Plan view of a meandering river with a cut bank on each outer bend, a point bar on each inner bend and the "
         "thalweg swinging between them; below, an asymmetric cross-section, deep at the outer bank.", b, 622)


def stratovolcano():
    base = 468
    left = "M52 468C170 452 246 360 318 190"
    cone = left + "L340 206L362 190C434 360 510 452 628 468"
    b = [f'<clipPath id="sv-cone"><path d="{cone}Z"/></clipPath>',
         f'<rect x="24" y="72" width="632" height="516" rx="14" fill="#f2f6f9"/>',
         path("M24 468H656V574Q656 588 642 588H38Q24 588 24 574Z", SOIL),
         path("M24 526C140 516 240 540 340 532C450 522 560 540 656 528V574Q656 588 642 588H38Q24 588 24 574Z", ROCK),
         path(cone + "Z", "#a8998a"), '<g clip-path="url(#sv-cone)">']
    for i in range(6):  # alternating lava (dark) and tephra (light) sheets, each parallel to the slope of its day
        d = 30 + i * 46
        b.append(path(f"M52 {468 + d * .15:g}C170 {452 + d * .35:g} 246 {360 + d:g} 340 {172 + d:g}C434 {360 + d:g} 510 {452 + d * .35:g} 628 {468 + d * .15:g}",
                      stroke="#75675a" if i % 2 == 0 else "#d3c6b4", w=15))
    b += ["</g>", path(cone, stroke="#54483d", w=1.6),
          path("M340 545V206", stroke=HOT, w=13), path("M340 360C304 350 280 332 244 318", stroke=HOT, w=7),
          path("M196 364C218 352 230 332 240 311L247 318L256 310C262 320 272 326 288 329L262 352Z", "#a8998a"),
          path("M196 364C218 352 230 332 240 311L247 318L256 310C262 320 272 326 288 329", stroke="#54483d", w=1.6),
          path("M244 318L247 314", stroke=HOT, w=5),
          f'<ellipse cx="340" cy="548" rx="92" ry="30" fill="{HOT}"/>', f'<ellipse cx="340" cy="546" rx="58" ry="17" fill="#f29a3f"/>',
          path("M360 193C384 232 404 292 434 338C456 374 484 408 520 432", stroke=HOT, w=8),
          path("M322 192Q340 214 358 192Q340 199 322 192Z", HOT),
          '<g fill="#c9c9cf"><circle cx="338" cy="168" r="17"/><circle cx="356" cy="146" r="24"/><circle cx="330" cy="128" r="22"/></g>',
          '<g fill="#dcdce1"><circle cx="370" cy="112" r="30"/><circle cx="416" cy="104" r="26"/><circle cx="452" cy="112" r="18"/></g>',
          leader(232, 118, 318, 124), text(224, 123, "Ash plume", "h", "end"),
          leader(462, 190, 355, 196), text(470, 195, "Crater", "h"),
          leader(512, 298, 418, 314), text(520, 303, "Lava flow", "h"),
          leader(478, 386, 343, 400), text(486, 391, "Conduit", "h"),
          leader(174, 262, 238, 312), text(166, 258, "Parasitic cone", "h", "end"),
          text(166, 276, "fed by a side vent", "s", "end"),
          leader(512, 552, 428, 548), text(520, 557, "Magma chamber", "h"),
          text(40, 381, "layers of lava", "s"), text(40, 398, "and tephra (ash)", "s"), leader(148, 392, 204, 394),
          text(24, 614, "Steep sides build up from repeated explosive and effusive eruptions of sticky (viscous) magma.", "s")]
    save("stratovolcano.svg", "fg-volcano", "Stratovolcano", "Cut through the middle. Not to scale.",
         "A steep cone of alternating lava and tephra layers over a magma chamber, with a central conduit, summit crater, "
         "ash plume, lava flow and a parasitic cone fed by a side vent.", b, 632)


def prebisch_singer():
    b = [path("M64 96V330H640", stroke=RULE, w=1.2), path("M640 330l-9-5M640 330l-9 5M64 96l-5 9M64 96l5 9", stroke=RULE, w=1.2),
         text(352, 356, "Time, over many decades", "s", "middle"),
         '<text class="s" x="40" y="213" text-anchor="middle" transform="rotate(-90 40 213)">Primary prices ÷ manufacture prices</text>']
    trend = [(x, 150 + (x - 88) * .24) for x in range(88, 617, 8)]
    swing = [(x, 150 + (x - 88) * .24 - 30 * math.sin((x - 88) / 132 * 2 * math.pi)) for x in range(88, 617, 4)]
    b += [path(poly(swing), stroke="#d9a59b", w=1.8), path(poly(trend), stroke=RED, w=3.4),
          leader(452, 148, 430, trend[43][1] - 2), text(460, 140, "Long-run trend: falling", "h", fill=RED),
          text(460, 158, "booms and slumps come and go", "s"),
          text(88, 316, "Sketch of the idea. No real price data.", "s")]
    for x, head, lines in ((24, "Demand", ("As incomes rise, spending on food and", "raw materials grows more slowly than", "spending on manufactures.")),
                           (352, "Productivity gains", ("Makers of manufactures keep them as", "higher wages and profits; primary", "producers pass them on as lower prices."))):
        b += [f'<rect x="{x}" y="380" width="304" height="108" rx="12" fill="#f5f5f7"/>', text(x + 14, 405, head, "h")]
        b += [text(x + 14, 429 + 20 * n, line, "s", fill=INK) for n, line in enumerate(lines)]
    b.append(text(24, 514, "A hypothesis: how strong and steady the fall has been is still debated.", "s"))
    save("prebisch-singer.svg", "fg-prebisch", "Prebisch–Singer hypothesis", "The terms of trade of primary-product exporters worsen over time",
         "Schematic line falling over time, with short cycles around it, for the price of primary commodities relative to "
         "manufactures; two causes are given: slow demand growth and unequal sharing of productivity gains. No real data.", b, 532)


if __name__ == "__main__":
    meander()
    stratovolcano()
    prebisch_singer()
