#!/usr/bin/env python3
"""Hand-drawn style study: river meander in three treatments and a stratovolcano. Deterministic, no model calls.

  python3 08_Tools/diagrams/handdrawn.py OUTDIR HANDFONT.ttf      (needs fonttools and brotli)

The natural look comes from the forms (uneven bends, changing width, crescent bars, pinching lava sheets), not from
a wobble filter over geometry. Which side is the cut bank or point bar is computed from the channel's curvature.
Handwriting font: Patrick Hand, SIL Open Font License, subset and embedded.
"""
import base64
import io
import math
import random
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

INK = "#2f2a24"


# ---------------------------------------------------------------- geometry
def spline(pts, step=3.0):
    """Catmull-Rom through pts, resampled to even spacing."""
    p = [pts[0], *pts, pts[-1]]
    dense = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(40):
            t = i / 40
            dense.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                     + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    dense.append(pts[-1])
    out, left = [dense[0]], step
    for (x0, y0), (x1, y1) in zip(dense, dense[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        while seg >= left > 0:
            f = left / seg
            x0, y0 = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            out.append((x0, y0))
            seg -= left
            left = step
        left -= seg
    return out


def noise(seed, scale):
    """Smooth 1-D value noise in -1..1."""
    r = random.Random(seed)
    v = [r.uniform(-1, 1) for _ in range(512)]

    def f(x):
        x /= scale
        i = math.floor(x)
        t = x - i
        t = t * t * (3 - 2 * t)
        return v[i % 512] * (1 - t) + v[(i + 1) % 512] * t
    return f


def normals(pts):
    out = []
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        n = math.hypot(x1 - x0, y1 - y0) or 1
        out.append(((y1 - y0) / n, -(x1 - x0) / n))  # left of travel on screen
    return out


def off(pts, nrm, d):
    d = d if isinstance(d, list) else [d] * len(pts)
    return [(x + nx * k, y + ny * k) for (x, y), (nx, ny), k in zip(pts, nrm, d)]


def rough(pts, seed, amp=1.2, scale=9):
    n1, n2 = noise(seed, scale), noise(seed + 1, scale / 3.1)
    nrm = normals(pts)
    return off(pts, nrm, [amp * (n1(i * 3) + .45 * n2(i * 3)) for i in range(len(pts))])


def P(pts, close=False):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + ("Z" if close else "")


# ---------------------------------------------------------------- marks
def fill(pts, colour, op=1.0, extra=""):
    return f'<path d="{P(pts, True)}" fill="{colour}"' + (f' fill-opacity="{op:g}"' if op < 1 else "") + extra + "/>"


def line(pts, colour=INK, w=1.0, op=1.0, extra=""):
    return (f'<path d="{P(pts)}" fill="none" stroke="{colour}" stroke-width="{w:g}" stroke-linecap="round" '
            f'stroke-linejoin="round"' + (f' stroke-opacity="{op:g}"' if op < 1 else "") + extra + "/>")


def pen(pts, w=1.6, seed=1, colour=INK, taper=10, op=1.0):
    """A pen stroke: width swells and thins along the line and tapers at both ends."""
    if len(pts) < 2:
        return ""
    n, nrm = noise(seed, 38), normals(pts)
    m = len(pts) - 1
    half = [w / 2 * (1 + .55 * n(i * 3)) * min(1, .25 + i / taper, .25 + (m - i) / taper) for i in range(len(pts))]
    return fill(off(pts, nrm, half) + off(pts, nrm, [-h for h in half])[::-1], colour, op)


def wash(pts, colour, seed, op=.55, bleed=2.4, edge=True):
    """Watercolour: two uneven layers and a darker dried rim."""
    loop = spline(pts + [pts[0]], 5)
    a, b = rough(loop, seed, bleed, 22), rough(loop, seed + 7, bleed * 1.6, 40)
    return fill(a, colour, op) + fill(b, colour, op * .55) + (line(a, colour, 1.6, .5) if edge else "")


def inside(p, poly):
    x, y, hit = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def stipple(poly, count, seed, colour=INK, r=1.3, op=.7):
    rnd = random.Random(seed)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    dots, tries = [], 0
    while len(dots) < count and tries < count * 40:
        tries += 1
        p = (rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys)))
        if inside(p, poly):
            dots.append(f"M{p[0]:.1f} {p[1]:.1f}h.1")
    return f'<path d="{"".join(dots)}" stroke="{colour}" stroke-width="{r}" stroke-linecap="round" stroke-opacity="{op}" fill="none"/>'


def hatch(key, poly, angle, gap, seed, colour, w=1.1, op=.8):
    """Pencil shading: uneven parallel strokes clipped to a shape."""
    rnd = random.Random(seed)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    rad = math.hypot(max(xs) - cx, max(ys) - cy) + 4
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    d, k = [], -rad
    while k < rad:
        t = -rad
        while t < rad:
            ln = rnd.uniform(30, 90)
            j, q = rnd.uniform(-1.2, 1.2), k + rnd.uniform(-.8, .8)
            a = (cx + ux * t - uy * q, cy + uy * t + ux * q)
            b = (cx + ux * (t + ln) - uy * (q + j), cy + uy * (t + ln) + ux * (q + j))
            if inside(a, poly) or inside(b, poly) or inside(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), poly):
                d.append(f"M{a[0]:.0f} {a[1]:.0f}L{b[0]:.0f} {b[1]:.0f}")
            t += ln - 5
        k += gap * rnd.uniform(.8, 1.2)
    cid = f"{key}-h{seed}-{int(angle)}"
    return (f'<clipPath id="{cid}"><path d="{P(poly, True)}"/></clipPath><path clip-path="url(#{cid})" d="{"".join(d)}" '
            f'stroke="{colour}" stroke-width="{w}" stroke-opacity="{op}" fill="none" stroke-linecap="round"/>')


def text(x, y, s, cls="", anchor=""):
    a = (f' class="{cls}"' if cls else "") + (f' text-anchor="{anchor}"' if anchor else "")
    return f'<text x="{x:g}" y="{y:g}"{a}>{s}</text>'


def leader(a, b, seed):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    r = random.Random(seed)
    pts = spline([a, (mx + r.uniform(-4, 4), my + r.uniform(-4, 4)), b], 4)
    return pen(pts, 1.5, seed, taper=4) + f'<circle cx="{b[0]:.1f}" cy="{b[1]:.1f}" r="2.8" fill="{INK}"/>'


# ---------------------------------------------------------------- page
def font_face(ttf, chars, fam):
    f = TTFont(ttf)
    s = subset.Subsetter()
    s.populate(text=chars)
    s.subset(f)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    return "@font-face{font-family:" + fam + ";src:url(data:font/woff2;base64," + base64.b64encode(buf.getvalue()).decode() + ") format('woff2')}"


def page(out, ttf, name, key, title, sub, body, height, paper="#fbf6ea", clean=False):
    parts = [text(24, 38, title, "t"), text(24, 60, sub, "s"), *body]
    joined = "".join(parts)
    chars = "".join(sorted(set("".join(p.split("<")[0] for p in joined.split(">")))))
    family = ('-apple-system,"SF Pro Text","Helvetica Neue",Arial,sans-serif' if clean else f"TGeoHand-{key},cursive")
    big, small, head = (15, 13, 20) if clean else (18.5, 16, 28)
    style = (("" if clean else font_face(ttf, chars, f"TGeoHand-{key}"))
             + f".{key} text{{font-family:{family};font-size:{big}px;fill:{INK}}}.{key} .s{{fill:#6a6156;font-size:{small}px}}"
             + f".{key} .t{{font-size:{head}px;font-weight:{650 if clean else 400}}}.{key} .h{{font-weight:{600 if clean else 400}}}"
             + f".{key} .halo{{paint-order:stroke;stroke:{paper};stroke-width:4px;stroke-linejoin:round}}")
    (out / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" class="{key}" viewBox="0 0 680 {height}" role="img" aria-label="{title}">'
        f"<title>{title}</title><style>{style}</style>"
        f'<rect width="680" height="{height}" rx="16" fill="{paper}"/>{joined}</svg>\n', encoding="utf-8")


# ---------------------------------------------------------------- meander
def channel():
    # flows left to right; bends differ in size and lean downstream, as real ones do
    c = spline([(-30, 262), (30, 246), (80, 196), (122, 138), (176, 114), (222, 132), (244, 180), (262, 246),
                (298, 298), (352, 314), (398, 298), (420, 252), (438, 188), (478, 138), (536, 112), (590, 122),
                (620, 164), (636, 224), (668, 258), (710, 268)], 3)
    c = spline([(x, 207 + (y - 214) * .88) for x, y in c], 3)
    m = len(c)
    turn = [0.0] * m
    for i in range(1, m - 1):
        a = math.atan2(c[i][1] - c[i - 1][1], c[i][0] - c[i - 1][0])
        b = math.atan2(c[i + 1][1] - c[i][1], c[i + 1][0] - c[i][0])
        turn[i] = (b - a + math.pi) % (2 * math.pi) - math.pi  # >0 turns right on screen, so the left bank is outer
    k = [sum(turn[max(0, i - 11):i + 12]) / 23 for i in range(m)]
    top = max(abs(v) for v in k)
    k = [v / top for v in k]
    wn = noise(5, 55)
    half = [19 + 7 * abs(k[i]) + 3 * wn(i * 3) for i in range(m)]
    return c, normals(c), k, half


def runs(flags, least=8):
    out, start = [], None
    for i, f in enumerate([*flags, False]):
        if f and start is None:
            start = i
        if not f and start is not None:
            if i - start >= least:
                out.append((start, i))
            start = None
    return out


def meander_geometry():
    c, nrm, k, half = channel()
    m = len(c)
    left = rough(off(c, nrm, half), 11, 1.6, 14)
    right = rough(off(c, nrm, [-h for h in half]), 23, 1.6, 14)
    lag = 5  # fastest flow and most erosion sit a little downstream of the apex
    late = [k[max(0, i - lag)] for i in range(m)]
    bars, cuts, scrolls = [], [], []
    for a, b in runs([abs(v) > .22 for v in late]):
        outer = 1 if sum(late[a:b]) > 0 else -1  # +1: left bank is the outer one
        inner_bank, outer_bank = (right, left) if outer > 0 else (left, right)
        ramp = [math.sin(math.pi * (i - a) / (b - a)) ** .7 for i in range(a, b)]
        inner = inner_bank[a:b]
        tip = off(c[a:b], nrm[a:b], [-outer * (half[i] - half[i] * 1.3 * r) for i, r in zip(range(a, b), ramp)])
        bars.append(inner + rough(tip, a, 2.2, 16)[::-1])
        cuts.append((outer_bank[a:b], off(c[a:b], nrm[a:b], [outer * (half[i] + 9 * r) for i, r in zip(range(a, b), ramp)]), ramp))
        for n in (1, 2, 3):  # scroll bars: old positions of the inner bank
            d = [-outer * (half[i] + n * 9.5 * r) for i, r in zip(range(a, b), ramp)]
            s = off(c[a:b], nrm[a:b], d)
            trim = (b - a) // 7 + n * 3
            if b - a > 2 * trim + 6:
                scrolls.append(rough(s[trim:-trim], 40 + a + n, 2, 20))
    thal = off(c, nrm, [late[i] * half[i] * .62 for i in range(m)])
    return c, nrm, k, half, left, right, bars, cuts, scrolls, thal


def land_marks(c, style):
    rnd = random.Random(8)
    keep_clear = [(262, 150, 428, 215), (236, 325, 520, 352), (480, 318, 640, 350), (130, 90, 215, 215)]
    out = []
    spots = [(48, 105), (72, 122), (40, 132), (96, 100), (52, 318), (84, 330), (112, 312), (142, 336), (70, 346),
             (556, 262), (532, 282), (574, 292), (504, 258), (612, 96), (640, 108), (288, 98), (312, 110), (338, 94),
             (176, 312), (204, 334), (496, 306), (618, 316), (366, 106), (100, 292)]
    for x, y in spots:
        if min(math.hypot(x - px, y - py) for px, py in c) < 38 or any(a < x < d and b < y < e for a, b, d, e in keep_clear):
            continue
        r = rnd.uniform(9, 14)
        crown = [(x + (r + rnd.uniform(-2, 2.5)) * math.cos(t / 9 * 6.283), y + (r * .82 + rnd.uniform(-2, 2)) * math.sin(t / 9 * 6.283)) for t in range(9)]
        loop = spline(crown + [crown[0]], 3)
        if style == "pencil":
            out.append(hatch("md" + style, loop, 62, 2.6, int(x * 7 + y), "#5f7d46", 1, .85) + line(rough(loop, int(x), .8, 5), "#4d5a3c", .9, .8))
        else:
            shade = [(px + 3.5, py + 4) for px, py in loop]
            out.append(fill(shade, "#6f7f52", .22) + wash(crown, "#8aa35c", int(x + y), .55, 1.2, False))
            if style == "ink":
                out.append(pen(rough(loop[len(loop) // 8:], int(x), .7, 5), 1.3, int(y), "#3f4a2c", 5))
    for _ in range(46):  # grass tufts
        x, y = rnd.uniform(30, 650), rnd.uniform(84, 345)
        if min(math.hypot(x - px, y - py) for px, py in c) < 52 or any(a < x < d and b < y < e for a, b, d, e in keep_clear):
            continue
        out.append(f'<path d="M{x - 4:.0f} {y - 3:.0f}l3 6M{x:.0f} {y - 6:.0f}v9M{x + 4:.0f} {y - 3:.0f}l-3 6" stroke="#77864f" stroke-width="1" fill="none" stroke-linecap="round" stroke-opacity=".75"/>')
    return out


def meander_plan(style):
    key = "md" + style
    c, nrm, k, half, left, right, bars, cuts, scrolls, thal = meander_geometry()
    water = left + right[::-1]
    frame = rough(spline([(26, 76), (340, 74), (654, 77), (656, 210), (653, 354), (340, 357), (26, 353), (24, 210), (26, 76)], 6), 3, 1.4, 30)
    b = [f'<clipPath id="{key}-p"><path d="{P(frame, True)}"/></clipPath><g clip-path="url(#{key}-p)">']
    if style == "pencil":
        b += [fill(frame, "#f3efdd"), hatch(key, frame, -38, 5.5, 2, "#93a66a", 1.1, .45)]
    else:
        b += [fill(frame, "#e4e6c4", .85)]
        for i, (x, y, rx) in enumerate(((110, 120, 90), (580, 300, 100), (300, 110, 80), (120, 330, 110))):
            blob = [(x + rx * math.cos(t / 10 * 6.283), y + rx * .5 * math.sin(t / 10 * 6.283)) for t in range(10)]
            b.append(wash(blob, "#c3cf94", 60 + i, .22, 7, False))
    for i, s in enumerate(scrolls):
        b.append(pen(s, 2.2 if style == "paint" else 1.5, i + 70, "#8f7c45" if style != "paint" else "#c3ae6a", 14, .95))
    b += land_marks(c, style)
    if style == "pencil":
        b += [fill(water, "#e4eef2"), hatch(key, water, 8, 3.2, 4, "#4f8fb4", 1.2, .75)]
    else:
        b += [fill(water, "#a7cfdf"), line(rough(c, 91, 5, 40), "#7fb2cc", 15 if style == "paint" else 11, .45)]
        for i, d in enumerate((-.45, .1, .5)):  # short flow strokes
            flow = off(c, nrm, [h * d for h in half])
            for j in range(12 + i * 9, len(c) - 12, 34):
                b.append(pen(flow[j:j + 11], 1.5, i * 50 + j, "#f4fbfd", 4, .9))
    for i, bar in enumerate(bars):
        if style == "pencil":
            b += [fill(bar, "#f1e2ae"), hatch(key, bar, 55, 3, 20 + i, "#c69a3e", 1, .7)]
        else:
            b += [fill(bar, "#e8cf8c"), wash(bar, "#dcbb6a", 30 + i, .35, 1.5, False)]
        b.append(stipple(bar, max(20, len(bar) * 2), i + 5, "#8a6a2c", 1.5, .75))
    ink_edges = {"ink": (INK, 2.0), "pencil": ("#3d4650", 1.3), "paint": ("#55808f", 1.1)}[style]
    for i, edge in enumerate((left, right)):
        b.append(pen(edge, ink_edges[1], 100 + i, ink_edges[0], 2))
        if style == "pencil":  # the second, looser pass a hand makes
            b.append(line(rough(edge, 130 + i, 1.6, 25), ink_edges[0], .6, .6))
    for i, (bank, crest, ramp) in enumerate(cuts):
        b.append(fill(bank + crest[::-1], "#a9764c", .85 if style != "paint" else .75))
        b.append(pen(bank, 3.4, 140 + i, "#5b3820", 8))
        if style != "paint":  # hachures: downslope, from the bank top to the water
            d = "".join(f"M{crest[j][0]:.1f} {crest[j][1]:.1f}L{(crest[j][0] + bank[j][0] * 2) / 3:.1f} {(crest[j][1] + bank[j][1] * 2) / 3:.1f}"
                        for j in range(2, len(bank) - 2, 2))
            b.append(f'<path d="{d}" stroke="#4a2d18" stroke-width="1.5" stroke-linecap="round" fill="none"/>')
    b.append(line(thal, "#17557c", 2.3, 1, ' stroke-dasharray="9 7"'))
    for j in (len(c) * 36 // 100, len(c) * 62 // 100):
        (x0, y0), (x1, y1) = thal[j - 2], thal[j + 2]
        ang = math.atan2(y1 - y0, x1 - x0)
        for turn in (2.6, -2.6):
            b.append(pen(spline([(x1 + 11 * math.cos(ang + turn), y1 + 11 * math.sin(ang + turn)), (x1, y1)], 2), 2.6, j, "#17557c", 3))
    b.append("</g>")
    b.append(line(frame, "#8d8270", 1.1, .7))
    return b, (c, nrm, half, left, right)


def meander(out, ttf, style):
    key = "md" + style
    b, (c, nrm, half, left, right) = meander_plan(style)
    # A–A′ across the first bend, A on the outer bank
    ia = min((i for i in range(len(c)) if c[i][0] < 260), key=lambda i: c[i][1])
    a0, a1 = off([c[ia]], [nrm[ia]], half[ia] + 16)[0], off([c[ia]], [nrm[ia]], -half[ia] - 20)[0]
    b += [line([a0, a1], INK, 1.6, 1, ' stroke-dasharray="4 4"'), text(a0[0] - 12, a0[1] + 3, "A", "halo", "end"),
          text(a1[0] - 10, a1[1] + 8, "A′", "halo", "end")]
    mid = max((i for i in range(len(c)) if 260 < c[i][0] < 450), key=lambda i: c[i][1])
    lx, ly = left[mid] if left[mid][1] > right[mid][1] else right[mid]  # outer (lower) bank
    ix, iy = right[mid] if left[mid][1] > right[mid][1] else left[mid]
    b += [leader((lx - 34, 335), (lx - 14, ly + 1), 3), text(lx - 42, 347, "Cut bank", "h halo", "end"),
          text(lx - 28, 347, "erosion, outer bend", "s halo"),
          leader((ix, 199), (ix + 4, iy + 9), 4), text(ix, 174, "Point bar", "h halo", "middle"),
          text(ix, 192, "deposition, inner bend", "s halo", "middle"),
          line([(520, 336), (552, 335)], "#17557c", 2.3, 1, ' stroke-dasharray="9 7"'), text(560, 341, "Thalweg", "halo")]
    b += section(style)
    b += [text(24, 600, "Water near the bed moves from the outer to the inner bank, carrying sediment with it,", "s"),
          text(24, 620, "so the bend grows outwards and slowly migrates.", "s")]
    page(out, ttf, f"meander-{style}.svg", key, "River meander", "Seen from above, and cut across at A–A′. Not to scale.",
         b, 638, clean=style == "paint")


def section(style):
    key = "md" + style
    ground_l = spline([(24, 416), (70, 411), (112, 414), (150, 410), (168, 414)], 4)
    cut = spline([(168, 414), (170, 424), (160, 434), (163, 446), (180, 458), (184, 476), (192, 496), (210, 512), (236, 521)], 3)
    bed = spline([(236, 521), (268, 525), (300, 520), (336, 508), (372, 498), (410, 480), (446, 466), (490, 447), (530, 434), (572, 424), (612, 417), (656, 411)], 4)
    surface = ground_l[:-1] + rough(cut, 4, 1.8, 8) + rough(bed, 6, 1.3, 12)
    ground = surface + [(656, 566), (500, 570), (330, 566), (150, 571), (24, 567)]
    water_top = spline([(166, 431), (240, 428), (320, 432), (400, 429), (480, 431), (546, 429)], 5)
    under = [p for p in surface if p[1] >= 429 and 150 < p[0] < 552]
    b = [fill(water_top + under[::-1], "#a7cfdf" if style != "pencil" else "#e4eef2")]
    if style == "pencil":
        b.append(hatch(key, water_top + under[::-1], 5, 3.4, 51, "#4f8fb4", 1.2, .7))
    b += [fill(ground, "#c9ae84" if style != "pencil" else "#efe4cc")]
    strata = [[(24, 466), (90, 462), (150, 470), (184, 478)], [(24, 512), (110, 518), (196, 510), (250, 538), (360, 536), (470, 520), (656, 508)],
              [(24, 545), (160, 540), (300, 552), (460, 544), (656, 547)]]
    if style == "pencil":
        b.append(hatch(key, ground, -42, 4.6, 52, "#a07c4c", 1.1, .7))
    else:
        deep = spline(strata[1], 6)
        b.append(f'<clipPath id="{key}-g"><path d="{P(ground, True)}"/></clipPath><g clip-path="url(#{key}-g)">'
                 + wash(deep + [(656, 590), (24, 590)], "#a9875d", 53, .4, 2, False) + "</g>")
    for i, s in enumerate(strata):
        b.append(pen(spline(s, 4), 1.2, 160 + i, "#7a5d3c", 14, .7))
    b.append(stipple(ground, 170, 54, "#6e5132", 1.4, .6))
    sand = spline([(262, 523), (300, 520), (336, 508), (372, 498), (410, 480), (446, 466), (490, 447), (530, 434), (556, 428)], 4)
    belly = spline([(262, 523), (330, 541), (400, 521), (470, 486), (556, 428)], 4)[::-1]
    bar = sand + belly
    b += [fill(bar, "#e8cf8c"), stipple(bar, 150, 55, "#87672a", 1.5, .8)]
    if style == "pencil":
        b.append(hatch(key, bar, 38, 3.4, 56, "#c69a3e", 1, .6))
    rnd = random.Random(57)
    for i in range(26):  # gravel: coarser low down, finer up the slope
        x = 268 + i * 8.5 + rnd.uniform(-3, 3)
        y = min(bed, key=lambda p: abs(p[0] - x))[1] + rnd.uniform(3, 9)
        r = max(1.4, 5.5 - i * .17) * rnd.uniform(.7, 1.2)
        stone = [(x + r * math.cos(t / 7 * 6.283) * 1.3, y + r * .75 * math.sin(t / 7 * 6.283)) for t in range(8)]
        b.append(fill(stone, "#c2a86c") + line(stone, "#6a5230", .9, .9))
    edge = (INK, 2.1) if style != "paint" else ("#6b5438", 1.3)
    b += [pen(surface, edge[1], 170, edge[0], 2), pen(water_top, 1.6, 171, "#2b6d93", 3)]
    b.append(pen(rough(cut, 4, 1.8, 8), 3.6, 172, "#5b3820", 6))
    # overhang: roots hanging from the turf, and a fallen block at the foot of the bank
    roots = "".join(f"M{x} 418q{dx} 9 {dx * .4:.0f} {ln}" for x, dx, ln in ((163, 5, 20), (169, -3, 13), (155, 4, 15)))
    b.append(f'<path d="{roots}" stroke="#5b3820" stroke-width="1.2" fill="none" stroke-linecap="round"/>')
    block = [(186, 506), (197, 497), (209, 503), (207, 515), (193, 517)]
    b.append(fill(block, "#b8976a") + line(block + block[:1], INK, 1.1))
    for i, x in enumerate((30, 48, 66, 96, 118, 140, 604, 626, 646)):
        gy = min(surface, key=lambda p: abs(p[0] - x))[1]
        b.append(f'<path d="M{x - 4} {gy - 9:.0f}l4 9M{x} {gy - 13:.0f}v13M{x + 5} {gy - 8:.0f}l-4 8" stroke="#5f7d46" stroke-width="1.4" fill="none" stroke-linecap="round"/>')
    flow = spline([(420, 452), (372, 442), (314, 440), (264, 443)], 3)
    back = spline([(270, 508), (316, 505), (356, 494), (394, 478)], 3)
    for i, f in enumerate((flow, back)):
        (x0, y0), (x1, y1) = f[-4], f[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        b.append(pen(f, 2.4, 180 + i, "#1c5a80", 8))
        b.append(pen([(x1 + 11 * math.cos(ang + 2.6), y1 + 11 * math.sin(ang + 2.6)), (x1, y1),
                      (x1 + 11 * math.cos(ang - 2.6), y1 + 11 * math.sin(ang - 2.6))], 2.4, 185 + i, "#1c5a80", 1))
    spot = [(228 + 31 * math.cos(t / 11 * 6.283), 466 + 18 * math.sin(t / 11 * 6.283)) for t in range(11)]
    b += [wash(spot, "#3f88ad", 58, .35, 2, False), text(228, 472, "fast", "s", "middle"), text(462, 449, "slow", "s", "middle"),
          text(38, 398, "A  outer bank"), text(642, 398, "inner bank  A′", "", "end"),
          text(36, 490, "steep, undercut", "s halo"), text(642, 476, "gentle slope of", "s halo", "end"),
          text(642, 494, "sand and gravel", "s halo", "end")]
    return b


# ---------------------------------------------------------------- volcano
def volcano(out, ttf):
    key = "sv"
    flank_l = [(40, 474), (96, 462), (150, 434), (204, 390), (246, 336), (282, 270), (306, 222), (320, 190)]
    flank_r = [(362, 196), (376, 224), (398, 276), (436, 342), (486, 402), (548, 446), (600, 464), (642, 474)]
    crater = [(320, 190), (329, 206), (343, 212), (353, 203), (362, 196)]
    L, R = rough(spline(flank_l, 4), 3, 2.2, 12), rough(spline(flank_r, 4), 9, 2.4, 10)
    top = L + rough(spline(crater, 3), 5, 1.5, 6)[1:] + R[1:]
    cone = top + [(642, 478), (340, 482), (40, 478)]
    b = []
    sky = [(30, 84), (340, 76), (652, 86), (648, 300), (652, 470), (30, 470)]
    b.append(wash(sky, "#cfe0e8", 1, .35, 5, False))
    # ground: folded country rock under the cone
    ground = spline([(24, 477), (200, 475), (340, 480), (500, 474), (656, 478)], 6) + [(656, 590), (340, 594), (24, 589)]
    b += [fill(ground, "#c9ae84"), f'<clipPath id="{key}-g"><path d="{P(ground, True)}"/></clipPath><g clip-path="url(#{key}-g)">'
          + wash([(10, 540), (150, 530), (300, 550), (460, 536), (670, 548), (670, 610), (10, 610)], "#8d7054", 2, .6, 3, False) + "</g>"]
    for i, (y, a) in enumerate(((498, 5), (520, 8), (544, 6), (568, 5))):
        s = spline([(24, y), (150, y - a), (290, y + a), (420, y - a * .6), (560, y + a), (656, y - 2)], 5)
        b.append(pen(s, 1.4, 20 + i, "#6f5337", 20, .75))
    b += [stipple(ground, 240, 3, "#5f462c", 1.5, .55), fill(cone, "#b59f89")]
    # lava and ash sheets: each was once the surface, thickens and pinches out, and differs on the two sides
    rnd = random.Random(12)
    b.append(f'<clipPath id="{key}-c"><path d="{P(cone, True)}"/></clipPath><g clip-path="url(#{key}-c)">')
    for i in range(9):
        depth = 7 + i * 30
        for side, flank in ((-1, flank_l), (1, flank_r[::-1])):
            old = [(x + (340 - x) * i * .012, y + depth * (1 - .72 * abs(340 - x) / 300) * (.6 + .4 * min(1, abs(340 - x) / 90))) for x, y in flank]
            old.append((340, 192 + depth * .62 + rnd.uniform(-4, 6)))
            s = rough(spline(old, 4), 200 + i * 2 + side, 2.6, 16)
            start, end = rnd.randint(0, len(s) // 6), len(s) - rnd.randint(0, len(s) // 14)
            s = s[start:end]
            lava = (i + (side > 0)) % 2 == 0
            th = rnd.uniform(9, 15) if lava else rnd.uniform(6, 12)
            nrm = normals(s)
            thick = [th * math.sin(math.pi * (j + 1) / (len(s) + 1)) ** .45 for j in range(len(s))]
            sheet = off(s, nrm, [t / 2 for t in thick]) + off(s, nrm, [-t / 2 for t in thick])[::-1]
            b.append(fill(sheet, "#7d6152" if lava else "#d8c7ac", .92))
            b.append(pen(off(s, nrm, [t / 2 for t in thick]), 1.1, 300 + i * 2 + side, "#43332a", 10, .8))
            if not lava:
                b.append(stipple(sheet, len(s) // 2, 400 + i * 2 + side, "#6e5947", 1.7, .85))
    b.append("</g>")
    # gullies down the slopes
    for i, (x, y, dx, dy) in enumerate(((292, 258, -26, 52), (268, 306, -34, 48), (196, 398, -40, 30), (384, 258, 22, 52),
                                        (452, 372, 30, 32), (500, 416, 38, 24), (150, 436, -36, 18))):
        b.append(pen(spline([(x, y), (x + dx * .4, y + dy * .55), (x + dx, y + dy)], 4), 1.7, 500 + i, "#43332a", 7, .6))
    b.append(pen(top, 2.6, 30, INK, 3))
    # magma chamber and feeder system
    chamber = [(240, 552), (262, 532), (300, 524), (332, 528), (358, 520), (398, 528), (432, 546), (424, 566), (390, 576),
               (344, 572), (296, 579), (256, 570)]
    heart = [(270, 552), (300, 540), (344, 546), (390, 540), (406, 554), (374, 563), (330, 558), (290, 565)]
    loop = rough(spline(chamber + chamber[:1], 4), 31, 2.4, 10)
    b += [fill(loop, "#d9531f"), wash(heart, "#f6a23c", 32, .75, 3, False), wash([(310, 552), (348, 546), (374, 554), (334, 560)], "#ffd469", 33, .8, 2, False),
          pen(loop, 1.8, 34, "#7c2a10", 2)]

    def pipe(path, w0, w1, seed):
        s = rough(spline(path, 3), seed, 2, 14)
        nrm, wn = normals(s), noise(seed + 2, 24)
        w = [(w0 + (w1 - w0) * j / (len(s) - 1)) / 2 * (1 + .25 * wn(j * 3)) for j in range(len(s))]
        a, c = off(s, nrm, w), off(s, nrm, [-v for v in w])
        return fill(a + c[::-1], "#e4622a") + pen(a, 1.3, seed, "#7c2a10", 3) + pen(c, 1.3, seed + 1, "#7c2a10", 3) + line(s, "#f8ad4a", max(1.5, w1 * .35))

    b += [pipe([(338, 532), (344, 470), (336, 404), (343, 330), (338, 262), (341, 212)], 17, 10, 40),
          pipe([(339, 372), (306, 356), (276, 342), (252, 322), (243, 306)], 8, 5, 44)]
    # parasitic cone sitting on the flank
    para = rough(spline([(194, 398), (214, 372), (228, 340), (238, 308), (244, 315), (252, 307), (270, 320), (290, 326), (300, 330)], 3), 47, 1.4, 7)
    b += [fill(para + [(262, 352), (226, 378)], "#b59f89"), hatch(key, para + [(262, 352), (226, 378)], 60, 4, 48, "#6e5947", 1.1, .6),
          pipe([(262, 336), (252, 328), (245, 312)], 7, 5, 50), pen(para, 2.2, 49, INK, 4),
          wash([(238, 313), (245, 308), (252, 312), (245, 318)], "#e4622a", 51, .9, 1, False)]
    # lava tongue: lobed, thickening towards its front
    run = rough(spline([(357, 199), (370, 219), (382, 250), (398, 281), (414, 309), (436, 344), (458, 373), (484, 400), (512, 424)], 3), 60, 1.6, 12)
    nrm, ln = normals(run), noise(61, 13)
    w = [max(1.5, (3 + 6 * j / len(run)) * (1 + .6 * ln(j * 3))) for j in range(len(run))]
    tongue = off(run, nrm, w) + [(run[-1][0] + 8, run[-1][1] + 8), (run[-1][0] - 1, run[-1][1] + 7)] + off(run, nrm, [-v * .25 for v in w])[::-1]
    b += [fill(tongue, "#d9531f"), line(run, "#f8ad4a", 2.4), pen(tongue + tongue[:1], 1.4, 62, "#7c2a10", 2)]
    # ash plume: billows drifting downwind, shaded underneath
    puffs = [(340, 182, 11), (336, 166, 16), (350, 149, 20), (328, 137, 19), (352, 122, 24), (380, 113, 27), (412, 106, 25),
             (442, 110, 21), (398, 130, 18), (466, 116, 14), (370, 135, 15)]
    loops = []
    for i, (x, y, r) in enumerate(puffs):
        ring = []
        for t in range(14):
            rr = r * (1 + (.16 if t % 2 else -.05))
            ring.append((x + rr * math.cos(t / 14 * 6.283), y + rr * math.sin(t / 14 * 6.283)))
        loops.append(spline(ring + ring[:1], 3))
    b += [line(loop, "#5c544d", 3.4) for loop in loops]
    b += [fill(loop, "#ded8d0") for loop in loops]
    for i, ((x, y, r), loop) in enumerate(zip(puffs, loops)):
        b.append(wash([(x - r * .7, y + r * .25), (x, y + r * .1), (x + r * .75, y + r * .3), (x + r * .3, y + r * .8), (x - r * .4, y + r * .75)], "#928880", 600 + i, .25, 2, False))
        start = int(len(loop) * (.52 + .02 * (i % 4)))
        b.append(pen(loop[start:start + len(loop) * 3 // 10], 1.2, 620 + i, "#7a7067", 6, .8))
    for i, (x, y) in enumerate(((438, 146), (456, 160), (472, 178), (428, 168), (486, 148), (500, 170), (446, 186))):
        b.append(stipple([(x - 12, y - 14), (x + 12, y - 10), (x + 8, y + 14), (x - 10, y + 10)], 7, 700 + i, "#5c544d", 2, .7))
    b += [leader((236, 118), (314, 128), 71), text(226, 124, "Ash plume", "halo", "end"),
          leader((474, 203), (352, 206), 72), text(482, 209, "Crater", "halo"),
          leader((512, 298), (418, 312), 73), text(520, 304, "Lava flow", "halo"),
          leader((478, 378), (344, 398), 74), text(486, 384, "Conduit", "halo"),
          leader((168, 262), (234, 318), 75), text(160, 258, "Parasitic cone", "halo", "end"),
          text(160, 278, "fed by a side vent", "s halo", "end"),
          leader((512, 552), (428, 550), 76), text(520, 558, "Magma chamber", "halo"),
          leader((132, 378), (214, 408), 77), text(36, 356, "layers of lava", "s halo"), text(36, 374, "and tephra (ash)", "s halo"),
          text(24, 620, "Steep sides build up from repeated explosive and effusive eruptions of sticky (viscous) magma.", "s")]
    page(out, ttf, "stratovolcano-ink.svg", key, "Stratovolcano", "Cut through the middle. Not to scale.", b, 638)


if __name__ == "__main__":
    out, ttf = Path(sys.argv[1]), sys.argv[2]
    out.mkdir(parents=True, exist_ok=True)
    for style in ("ink", "pencil", "paint"):
        meander(out, ttf, style)
    volcano(out, ttf)
