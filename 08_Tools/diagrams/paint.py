#!/usr/bin/env python3
"""Soft-paint drawing marks for our own figures (the style the owner picked, 2027-01-02). Standard library only.

How a form is drawn:
  1. place a few points by hand; spline() runs a Catmull-Rom curve through them
  2. off()/normals() work out widths and sides from that curve, so the science follows the geometry
  3. rough() nudges an edge in and out with seeded noise (same seed, same drawing)
  4. wash() lays two see-through layers with different edges and a darker dried rim
  5. pen() is a thin stroke that swells, thins and tapers; stipple() dots sand and ash
  6. save() adds the paper, printed labels with a paper halo, and styles scoped to the figure's class
For charts, call pen() and fill() on the exact data points and do not rough() them.
"""
import math
import random

INK, GREY, PAPER = "#2f2a24", "#6a6156", "#fbf6ea"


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


def text(x, y, s, cls="", anchor=""):
    a = (f' class="{cls}"' if cls else "") + (f' text-anchor="{anchor}"' if anchor else "")
    return f'<text x="{x:g}" y="{y:g}"{a}>{s}</text>'


def leader(a, b, seed):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    r = random.Random(seed)
    pts = spline([a, (mx + r.uniform(-4, 4), my + r.uniform(-4, 4)), b], 4)
    return pen(pts, 1.5, seed, taper=4) + f'<circle cx="{b[0]:.1f}" cy="{b[1]:.1f}" r="2.8" fill="{INK}"/>'


def curve(*pts, step=4.0, seed=None, amp=1.4, scale=18):
    """spline() through pts, roughened when a seed is given."""
    s = spline(list(pts), step)
    return s if seed is None else rough(s, seed, amp, scale)


def patch(pts, seed, amp=1.2):
    """A closed, slightly uneven outline through straight sides (for panels, swatches, bands)."""
    loop = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 6))
        loop += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    return rough(loop + loop[:1], seed, amp, 26)


def arrowhead(tip, before, colour=INK, size=10, w=2.2, seed=1):
    ang = math.atan2(tip[1] - before[1], tip[0] - before[0])
    a, b = [(tip[0] + size * math.cos(ang + t), tip[1] + size * math.sin(ang + t)) for t in (2.6, -2.6)]
    return pen(spline([a, tip], 2), w, seed, colour, 3) + pen(spline([b, tip], 2), w, seed + 1, colour, 3)


def save(path, key, title, sub, desc, body, height):
    style = (f'<style>.{key} text{{font-family:-apple-system,"SF Pro Text","Helvetica Neue",Arial,sans-serif;font-size:15px;fill:{INK}}}'
             f".{key} .s{{fill:{GREY};font-size:13px}}.{key} .t{{font-size:20px;font-weight:650;letter-spacing:-.01em}}"
             f".{key} .h{{font-weight:600}}.{key} .halo{{paint-order:stroke;stroke:{PAPER};stroke-width:4px;stroke-linejoin:round}}</style>")
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" class="{key}" viewBox="0 0 680 {height}" role="img" aria-label="{title}">'
        f"<title>{title}</title><desc>{desc}</desc>{style}\n"
        f'<rect width="680" height="{height}" rx="16" fill="{PAPER}"/>' + text(24, 34, title, "t") + text(24, 55, sub, "s")
        + "\n" + "".join(body) + "</svg>\n", encoding="utf-8")


def block(pts, colour, seed, op=.8, amp=1.2, rim=.45):
    """A painted panel with straight sides: wash() would round its corners."""
    a, b = patch(pts, seed, amp), patch(pts, seed + 7, amp * 1.7)
    return fill(a, colour, op) + fill(b, colour, op * .35) + (line(a, colour, 1.6, rim) if rim else "")


def box(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
