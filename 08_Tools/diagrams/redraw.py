#!/usr/bin/env python3
"""Draw our own figures in the soft-paint style (paint.py). Deterministic, no model calls.

  python3 08_Tools/diagrams/redraw.py && python3 08_Tools/diagrams/links.py build

Nature drawings take their shape from hand-placed curves. Charts keep exact data points; only paper, pen and colour
change. Label strings are the contract with visuals/links/*.json (region.svg_text): change both together.
"""
import math
import random
import re
from pathlib import Path

from paint import (INK, P, arrowhead, block, box, fill, leader, line, noise, normals, off, pen, rough, save,
                   spline, stipple, text, wash)

DRAW = Path(__file__).resolve().parents[2] / "03_Atlas_Core/visuals/diagrams"
WATER_D, RED = "#1f6690", "#b4432e"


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


def land_marks(c):
    rnd = random.Random(8)
    keep_clear = [(262, 150, 428, 215), (236, 325, 520, 352), (480, 318, 640, 350), (130, 90, 215, 215)]
    spots = [(48, 105), (72, 122), (40, 132), (96, 100), (52, 318), (84, 330), (112, 312), (142, 336), (70, 346),
             (556, 262), (532, 282), (574, 292), (504, 258), (612, 96), (640, 108), (288, 98), (312, 110), (338, 94),
             (176, 312), (204, 334), (496, 306), (618, 316), (366, 106), (100, 292)]
    clear = lambda x, y, d: (min(math.hypot(x - px, y - py) for px, py in c) >= d  # noqa: E731
                             and not any(a < x < e and b < y < f for a, b, e, f in keep_clear))
    out = []
    for x, y in spots:
        if not clear(x, y, 38):
            continue
        r = rnd.uniform(9, 14)
        crown = [(x + (r + rnd.uniform(-2, 2.5)) * math.cos(t / 9 * 6.283), y + (r * .82 + rnd.uniform(-2, 2)) * math.sin(t / 9 * 6.283)) for t in range(9)]
        shade = [(px + 3.5, py + 4) for px, py in spline(crown + crown[:1], 3)]
        out += [fill(shade, "#6f7f52", .22), wash(crown, "#8aa35c", int(x + y), .55, 1.2, False)]
    for _ in range(46):  # grass tufts
        x, y = rnd.uniform(30, 650), rnd.uniform(84, 345)
        if clear(x, y, 52):
            out.append(tuft(x, y))
    return out


def tuft(x, y):
    return (f'<path d="M{x - 4:.0f} {y - 3:.0f}l3 6M{x:.0f} {y - 6:.0f}v9M{x + 4:.0f} {y - 3:.0f}l-3 6" stroke="#77864f" '
            'stroke-width="1" fill="none" stroke-linecap="round" stroke-opacity=".75"/>')


def meander():
    c, nrm, k, half, left, right, bars, cuts, scrolls, thal = meander_geometry()
    water = left + right[::-1]
    frame = rough(spline([(26, 76), (340, 74), (654, 77), (656, 210), (653, 354), (340, 357), (26, 353), (24, 210), (26, 76)], 6), 3, 1.4, 30)
    b = [f'<clipPath id="md-p"><path d="{P(frame, True)}"/></clipPath><g clip-path="url(#md-p)">', fill(frame, "#e4e6c4", .85)]
    for i, (x, y, rx) in enumerate(((110, 120, 90), (580, 300, 100), (300, 110, 80), (120, 330, 110))):
        blob = [(x + rx * math.cos(t / 10 * 6.283), y + rx * .5 * math.sin(t / 10 * 6.283)) for t in range(10)]
        b.append(wash(blob, "#c3cf94", 60 + i, .22, 7, False))
    b += [pen(s, 2.2, i + 70, "#c3ae6a", 14, .95) for i, s in enumerate(scrolls)]
    b += land_marks(c)
    b += [fill(water, "#a7cfdf"), line(rough(c, 91, 5, 40), "#7fb2cc", 15, .45)]
    for i, d in enumerate((-.45, .1, .5)):  # short flow strokes
        flow = off(c, nrm, [h * d for h in half])
        b += [pen(flow[j:j + 11], 1.5, i * 50 + j, "#f4fbfd", 4, .9) for j in range(12 + i * 9, len(c) - 12, 34)]
    for i, bar in enumerate(bars):
        b += [fill(bar, "#e8cf8c"), wash(bar, "#dcbb6a", 30 + i, .35, 1.5, False),
              stipple(bar, max(20, len(bar) * 2), i + 5, "#8a6a2c", 1.5, .75)]
    b += [pen(edge, 1.1, 100 + i, "#55808f", 2) for i, edge in enumerate((left, right))]
    for i, (bank, crest, ramp) in enumerate(cuts):
        b += [fill(bank + crest[::-1], "#a9764c", .75), pen(bank, 3.4, 140 + i, "#5b3820", 8)]
    b.append(line(thal, "#17557c", 2.3, 1, ' stroke-dasharray="9 7"'))
    for j in (len(c) * 36 // 100, len(c) * 62 // 100):
        b.append(arrowhead(thal[j + 2], thal[j - 2], "#17557c", 11, 2.6, j))
    b += ["</g>", line(frame, "#8d8270", 1.1, .7)]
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
    b += section()
    b += [text(24, 600, "Water near the bed moves from the outer to the inner bank, carrying sediment with it,", "s"),
          text(24, 620, "so the bend grows outwards and slowly migrates.", "s")]
    save(DRAW / "meander.svg", "fg-meander", "River meander", "Seen from above, and cut across at A–A′. Not to scale.",
         "Plan view of a meandering river with a cut bank on each outer bend, a point bar on each inner bend and the "
         "thalweg swinging between them; below, an asymmetric cross-section, deep at the outer bank.", b, 638)


def section():
    key = "md"
    ground_l = spline([(24, 416), (70, 411), (112, 414), (150, 410), (168, 414)], 4)
    cut = spline([(168, 414), (170, 424), (160, 434), (163, 446), (180, 458), (184, 476), (192, 496), (210, 512), (236, 521)], 3)
    bed = spline([(236, 521), (268, 525), (300, 520), (336, 508), (372, 498), (410, 480), (446, 466), (490, 447), (530, 434), (572, 424), (612, 417), (656, 411)], 4)
    surface = ground_l[:-1] + rough(cut, 4, 1.8, 8) + rough(bed, 6, 1.3, 12)
    ground = surface + [(656, 566), (500, 570), (330, 566), (150, 571), (24, 567)]
    water_top = spline([(166, 431), (240, 428), (320, 432), (400, 429), (480, 431), (546, 429)], 5)
    under = [p for p in surface if p[1] >= 429 and 150 < p[0] < 552]
    b = [fill(water_top + under[::-1], "#a7cfdf")]
    b += [fill(ground, "#c9ae84")]
    strata = [[(24, 466), (90, 462), (150, 470), (184, 478)], [(24, 512), (110, 518), (196, 510), (250, 538), (360, 536), (470, 520), (656, 508)],
              [(24, 545), (160, 540), (300, 552), (460, 544), (656, 547)]]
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
    rnd = random.Random(57)
    for i in range(26):  # gravel: coarser low down, finer up the slope
        x = 268 + i * 8.5 + rnd.uniform(-3, 3)
        y = min(bed, key=lambda p: abs(p[0] - x))[1] + rnd.uniform(3, 9)
        r = max(1.4, 5.5 - i * .17) * rnd.uniform(.7, 1.2)
        stone = [(x + r * math.cos(t / 7 * 6.283) * 1.3, y + r * .75 * math.sin(t / 7 * 6.283)) for t in range(8)]
        b.append(fill(stone, "#c2a86c") + line(stone, "#6a5230", .9, .9))
    b += [pen(surface, 1.3, 170, "#6b5438", 2), pen(water_top, 1.6, 171, "#2b6d93", 3)]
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


def stratovolcano():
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
            b.append(pen(off(s, nrm, [t / 2 for t in thick]), 1.1, 300 + i * 2 + side, "#8a7362", 10, .6))
            if not lava:
                b.append(stipple(sheet, len(s) // 2, 400 + i * 2 + side, "#6e5947", 1.7, .85))
    b.append("</g>")
    # gullies down the slopes
    for i, (x, y, dx, dy) in enumerate(((292, 258, -26, 52), (268, 306, -34, 48), (196, 398, -40, 30), (384, 258, 22, 52),
                                        (452, 372, 30, 32), (500, 416, 38, 24), (150, 436, -36, 18))):
        b.append(pen(spline([(x, y), (x + dx * .4, y + dy * .55), (x + dx, y + dy)], 4), 1.4, 500 + i, "#6f5a4a", 7, .5))
    b.append(pen(top, 1.5, 30, "#6b5438", 3))
    # magma chamber and feeder system
    chamber = [(240, 552), (262, 532), (300, 524), (332, 528), (358, 520), (398, 528), (432, 546), (424, 566), (390, 576),
               (344, 572), (296, 579), (256, 570)]
    heart = [(270, 552), (300, 540), (344, 546), (390, 540), (406, 554), (374, 563), (330, 558), (290, 565)]
    loop = rough(spline(chamber + chamber[:1], 4), 31, 2.4, 10)
    b += [fill(loop, "#d9531f"), wash(heart, "#f6a23c", 32, .75, 3, False), wash([(310, 552), (348, 546), (374, 554), (334, 560)], "#ffd469", 33, .8, 2, False),
          pen(loop, 1.1, 34, "#7c2a10", 2)]

    def pipe(path, w0, w1, seed):
        s = rough(spline(path, 3), seed, 2, 14)
        nrm, wn = normals(s), noise(seed + 2, 24)
        w = [(w0 + (w1 - w0) * j / (len(s) - 1)) / 2 * (1 + .25 * wn(j * 3)) for j in range(len(s))]
        a, c = off(s, nrm, w), off(s, nrm, [-v for v in w])
        return fill(a + c[::-1], "#e4622a") + pen(a, .9, seed, "#7c2a10", 3) + pen(c, .9, seed + 1, "#7c2a10", 3) + line(s, "#f8ad4a", max(1.5, w1 * .35))

    b += [pipe([(338, 532), (344, 470), (336, 404), (343, 330), (338, 262), (341, 212)], 17, 10, 40),
          pipe([(339, 372), (306, 356), (276, 342), (252, 322), (243, 306)], 8, 5, 44)]
    # parasitic cone sitting on the flank
    para = rough(spline([(194, 398), (214, 372), (228, 340), (238, 308), (244, 315), (252, 307), (270, 320), (290, 326), (300, 330)], 3), 47, 1.4, 7)
    b += [fill(para + [(262, 352), (226, 378)], "#b59f89"), stipple(para + [(262, 352), (226, 378)], 60, 48, "#6e5947", 1.7, .8),
          pipe([(262, 336), (252, 328), (245, 312)], 7, 5, 50), pen(para, 1.3, 49, "#6b5438", 4),
          wash([(238, 313), (245, 308), (252, 312), (245, 318)], "#e4622a", 51, .9, 1, False)]
    # lava tongue: lobed, thickening towards its front
    run = rough(spline([(357, 199), (370, 219), (382, 250), (398, 281), (414, 309), (436, 344), (458, 373), (484, 400), (512, 424)], 3), 60, 1.6, 12)
    nrm, ln = normals(run), noise(61, 13)
    w = [max(1.5, (3 + 6 * j / len(run)) * (1 + .6 * ln(j * 3))) for j in range(len(run))]
    tongue = off(run, nrm, w) + [(run[-1][0] + 8, run[-1][1] + 8), (run[-1][0] - 1, run[-1][1] + 7)] + off(run, nrm, [-v * .25 for v in w])[::-1]
    b += [fill(tongue, "#d9531f"), line(run, "#f8ad4a", 2.4), pen(tongue + tongue[:1], .9, 62, "#7c2a10", 2)]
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
    b += [line(loop, "#8a8178", 2.2) for loop in loops]
    b += [fill(loop, "#ded8d0") for loop in loops]
    for i, ((x, y, r), loop) in enumerate(zip(puffs, loops)):
        b.append(wash([(x - r * .7, y + r * .25), (x, y + r * .1), (x + r * .75, y + r * .3), (x + r * .3, y + r * .8), (x - r * .4, y + r * .75)], "#928880", 600 + i, .25, 2, False))
        start = int(len(loop) * (.52 + .02 * (i % 4)))
        b.append(pen(loop[start:start + len(loop) * 3 // 10], 1, 620 + i, "#958b82", 6, .8))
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
    save(DRAW / "stratovolcano.svg", "fg-volcano", "Stratovolcano", "Cut through the middle. Not to scale.",
         "A steep cone of alternating lava and tephra layers over a magma chamber, with a central conduit, summit crater, "
         "ash plume, lava flow and a parasitic cone fed by a side vent.", b, 638)


# ---------------------------------------------------------------- charts: exact data, painted surface
RULE, PANEL = "#8d8270", "#efe6d2"


def stroke(pts, w=1.4, colour=INK, seed=1):
    """A pen line through exact points; straight segments are only resampled, never moved."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 4))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    return pen(out + [pts[-1]], w, seed, colour, 2)


def dashed(a, b, colour=RULE):
    return line([a, b], colour, 1.4, 1, ' stroke-dasharray="4 5"')


def dot(x, y, colour=RED):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" fill="{colour}"/>'


def note(y, s):
    return text(24, y, s, "s")


def arrow_axes(x0, y0, x1, y1):
    return [stroke([(x0, y1), (x0, y0)], 1.8, RULE, 3), stroke([(x0, y0), (x1, y0)], 1.8, RULE, 4),
            arrowhead((x1 + 1, y0), (x0, y0), RULE, 10, 1.8, 5), arrowhead((x0, y1 - 1), (x0, y0), RULE, 10, 1.8, 7)]


def ylabel(x, y, s):
    return f'<text class="s" x="{x}" y="{y}" text-anchor="middle" transform="rotate(-90 {x} {y})">{s}</text>'


def prebisch_singer():
    trend = [(x, 150 + (x - 88) * .24) for x in range(88, 617, 8)]
    swing = [(x, 150 + (x - 88) * .24 - 30 * math.sin((x - 88) / 132 * 2 * math.pi)) for x in range(88, 617, 4)]
    b = arrow_axes(64, 330, 640, 96)
    b += [text(352, 356, "Time, over many decades", "s", "middle"), ylabel(40, 213, "Primary prices ÷ manufacture prices"),
          pen(swing, 2, 2, "#d9978a", 2), pen(trend, 3.8, 3, RED, 2),
          leader((452, 148), (430, trend[43][1] - 2), 4), text(460, 140, "Long-run trend: falling", "h"),
          text(460, 158, "booms and slumps come and go", "s"),
          text(88, 316, "Sketch of the idea. No real price data.", "s")]
    for x, head, colour, lines in ((24, "Demand", "#e8cf8c", ("As incomes rise, spending on food and", "raw materials grows more slowly than", "spending on manufactures.")),
                                   (352, "Productivity gains", "#b9d6df", ("Makers of manufactures keep them as", "higher wages and profits; primary", "producers pass them on as lower prices."))):
        b += [block(box(x, 380, 304, 108), colour, x, .38), text(x + 14, 405, head, "h")]
        b += [text(x + 14, 429 + 20 * n, row, "s") for n, row in enumerate(lines)]
    b.append(text(24, 514, "A hypothesis: how strong and steady the fall has been is still debated.", "s"))
    save(DRAW / "prebisch-singer.svg", "fg-prebisch", "Prebisch–Singer hypothesis", "The terms of trade of primary-product exporters worsen over time",
         "Schematic line falling over time, with short cycles around it, for the price of primary commodities relative to "
         "manufactures; two causes are given: slow demand growth and unequal sharing of productivity gains. No real data.", b, 532)


def concentric():
    cx, cy = 236, 300
    b = []
    rings = [(206, "#c9d6ae"), (168, "#ecd9a2"), (128, "#e3bd95"), (86, "#d39f90"), (44, "#b4523c")]
    for i, (r, colour) in enumerate(rings):
        ring = [(cx + r * math.cos(t / 120 * 6.2832), cy + r * math.sin(t / 120 * 6.2832)) for t in range(120)]
        edge = rough(ring + ring[:1], 20 + i, 1.8, 24)
        b += [fill(edge, "#fbf6ea"), fill(edge, colour, .78), fill(rough(ring, 40 + i, 3.5, 34), colour, .25), line(edge, colour, 2.2, .9)]
    names = ["Commuter zone", "Better residences", "Working-class homes", "Zone in transition", "Central business district"]
    extra = ["5 · travel in to the centre", "4 · middle-class suburbs", "3 · near the factories",
             "2 · mixed use, poorer housing", "1 · shops and offices"]
    for i, (name, sub, radius) in enumerate(zip(names, extra, [187, 148, 107, 65, 0])):
        ly, ang = 134 + i * 80, math.radians([-48, -30, -12, 6, 0][i])
        px, py = (cx + radius * math.cos(ang), cy + radius * math.sin(ang)) if radius else (cx + 14, cy + 14)
        b += [leader((462, ly - 5), (px, py), 60 + i), text(470, ly, name, "h halo"), text(470, ly + 19, sub, "s halo")]
    b.append(note(544, "An idealised model from 1920s Chicago. Real cities are bent by transport, relief and planning."))
    save(DRAW / "concentric-zone-model.svg", "fg-burgess", "Concentric zone model", "Burgess, 1925. Land use in rings outward from the centre.",
         "Five rings: central business district, zone in transition, working-class homes, better residences, commuter zone.", b, 562)


def eased(points):
    """Points on a curve with a flat tangent at every control point (the cubic with handles at mid-x)."""
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        m = (x0 + x1) / 2
        for i in range(28):
            t, u = i / 28, 1 - i / 28
            out.append((u ** 3 * x0 + 3 * u * u * t * m + 3 * u * t * t * m + t ** 3 * x1,
                        u ** 3 * y0 + 3 * u * u * t * y0 + 3 * u * t * t * y1 + t ** 3 * y1))
    return out + [points[-1]]


def demographic():
    xs = [70, 182, 294, 406, 518, 630]
    b = []
    for i in range(5):
        b += [block(box(xs[i] + 2, 78, 108, 304), "#e9dec4" if i % 2 == 0 else "#f3ecda", 70 + i, .6, 1.4, 0),
              text(xs[i] + 56, 98, f"Stage {i + 1}", "h", "middle")]
    birth = eased([(70, 150), (182, 150), (294, 154), (406, 312), (518, 326), (630, 338)])
    death = eased([(70, 160), (182, 162), (294, 292), (406, 328), (518, 332), (630, 326)])
    b += [fill(birth + death[::-1], "#8fbcd0", .42), pen(birth, 3.4, 81, RED, 2), pen(death, 3.4, 82, WATER_D, 2)]
    b += arrow_axes(70, 384, 644, 70)
    b += [ylabel(36, 230, "Births and deaths per 1,000 people"), text(350, 410, "Time", "s", "middle"),
          text(78, 138, "Birth rate", "h halo"), text(78, 186, "Death rate", "h halo"),
          leader((430, 222), (338, 240), 83), text(438, 222, "Population growth", "h halo"), text(438, 240, "fastest", "s halo")]
    for i, (a, c) in enumerate((("both high,", "little growth"), ("deaths fall", "first"), ("births fall", "later"),
                                ("both low,", "little growth"), ("births below", "deaths (some)"))):
        b += [text(xs[i] + 56, 434, a, "s", "middle"), text(xs[i] + 56, 451, c, "s", "middle")]
    b.append(note(484, "Shaded gap = natural increase (births minus deaths). Stage 5 is a later addition that not all accept."))
    save(DRAW / "demographic-transition-model.svg", "fg-dtm", "Demographic transition model", "Schematic, not real data",
         "Death rate falls in stage 2 while the birth rate stays high; the birth rate falls in stage 3; both are low in stage 4; "
         "in a proposed stage 5 births fall below deaths.", b, 502)


def bar(x, y, width, height, colour, seed):
    """Both ends stay exactly at the data; only the long edges waver."""
    n = noise(seed, 14)
    xs = [x + width * i / 12 for i in range(13)]
    shape = [(px, y + .8 * n(px)) for px in xs] + [(px, y + height + .8 * n(px + 99)) for px in xs[::-1]]
    return fill(shape, colour, .9) + line(shape + shape[:1], "#6b5438", .7, .55)


def pyramid():
    ages = ["0–4", "5–9", "10–14", "15–19", "20–24", "25–29", "30–34", "35–39", "40–44", "45–49", "50–54",
            "55–59", "60–64", "65–69", "70–74", "75–79", "80+"]
    share = [round(v * .72) for v in (196, 186, 175, 163, 150, 137, 124, 111, 98, 86, 74, 62, 51, 40, 30, 21, 15)]
    b = [text(250, 88, "Males", "h", "end"), text(322, 88, "Females", "h")]
    for i, (age, w) in enumerate(zip(ages, share)):
        y, dep = 440 - i * 20, i < 3 or i >= 13
        b += [bar(256 - w, y, w, 18, "#4d87a6" if dep else "#b5d2dc", 100 + i),
              bar(316, y, round(w * .97), 18, "#c4705a" if dep else "#e9c0ad", 130 + i), text(286, y + 13, age, "s", "middle")]
    for y0, y1, label, sub in ((120, 198, "Old-age dependents", "65 and over"), (202, 398, "Working-age population", "15–64"),
                               (402, 458, "Youth dependents", "0–14")):
        m = (y0 + y1) / 2
        b += [stroke([(470, y0), (477, y0 + 3), (477, y1 - 3), (470, y1)], 1.6, RULE, y0), text(486, m, label, "h"), text(486, m + 18, sub, "s")]
    b += [text(286, 482, "Age group (years)", "s", "middle"),
          note(512, "A wide base means many births; steep narrowing upwards means high death rates or fast growth.")]
    save(DRAW / "population-pyramid.svg", "fg-pyramid", "Population pyramid", "An illustrative young, growing population. Not a real country.",
         "Bars by five-year age group, widest at the youngest ages. Ages 0 to 14 and 65 and over are the dependants.", b, 530)


def lewis():
    b = arrow_axes(72, 392, 644, 78)
    for i, shift in enumerate((0, 135, 270)):
        b += [stroke([(96 + shift, 112), (330 + shift, 362)], 2.8, WATER_D if not i else "#6f9db8", 140 + i), text(334 + shift, 378, f"D{i + 1}", "s")]
    flat = [(x, 278) for x in range(72, 421, 4)]
    rise = [(u ** 3 * 420 + 3 * u * u * t * 478 + 3 * u * t * t * 540 + t ** 3 * 600,
             u ** 3 * 278 + 3 * u * u * t * 276 + 3 * u * t * t * 226 + t ** 3 * 104) for t, u in ((i / 50, 1 - i / 50) for i in range(1, 51))]
    b += [pen(flat + rise, 3.6, 143, RED, 2), dashed((420, 278), (420, 392)), dot(420, 278),
          leader((448, 236), (424, 272), 144), text(454, 230, "Lewis turning point", "h halo", "end"),
          text(80, 266, "Labour supply", "h halo"), text(108, 108, "Labour demand", "h halo"),
          text(80, 302, "surplus labour: wage stays flat", "s halo"),
          ylabel(40, 235, "Wage and marginal product"), text(358, 416, "Workers in the modern sector", "s", "middle"),
          note(452, "Reinvested profits shift labour demand outwards (D1, D2, D3). Once the rural surplus is used up,"),
          note(470, "hiring more workers pushes the wage up.")]
    save(DRAW / "dual-sector-model.svg", "fg-lewis", "Lewis dual-sector model", "Schematic, not to scale",
         "Labour supply is flat while surplus rural labour lasts and rises after the Lewis turning point.", b, 488)


def solow():
    x = lambda k: 72 + k * 55  # noqa: E731
    y = lambda v: 392 - v * 66  # noqa: E731
    ks = [i / 20 for i in range(201)]
    out = lambda k: 1.45 * math.sqrt(k)  # noqa: E731
    s, cost = .45, .24
    star = (s * 1.45 / cost) ** 2
    b = arrow_axes(72, 392, 644, 78)
    b += [pen([(x(k), y(out(k))) for k in ks], 3.4, 150, WATER_D, 2), pen([(x(k), y(s * out(k))) for k in ks], 3.4, 151, RED, 2),
          stroke([(x(0), y(0)), (x(10), y(cost * 10))], 2.4, INK, 152), dashed((x(star), 392), (x(star), y(cost * star))),
          dot(x(star), y(cost * star)),
          text(636, round(y(out(10))) - 10, "Output f(k)", "h halo", "end"),
          text(636, round(y(s * out(10))) + 30, "Investment s·f(k)", "h halo", "end"),
          text(636, round(y(cost * 10)) - 12, "Break-even investment (n+δ)k", "h halo", "end"),
          text(round(x(star)), 412, "Steady state k*", "h", "middle"),
          text(x(star) - 120, 370, "k grows →", "s", "middle"), text(x(star) + 100, 370, "← k shrinks", "s", "middle"),
          ylabel(40, 235, "Output and investment per worker"), text(190, 434, "Capital per worker (k)", "s", "middle"),
          note(464, "Basic version without technological progress: s = saving rate, n = labour-force growth, δ = depreciation.")]
    save(DRAW / "solow-swan-model.svg", "fg-solow", "Solow–Swan model: the steady state", "Schematic, not to scale",
         "Investment meets break-even investment at the steady-state capital per worker.", b, 482)


def kuznets():
    pts = [(104 + i * 5, 372 - 250 * max(0.0, math.sin(math.pi * i / 104)) ** 1.3) for i in range(105)]
    b = arrow_axes(72, 392, 644, 78)
    b += [fill(pts + [(624, 392), (104, 392)], "#e9c0ad", .3), dashed((364, 392), (364, 122)), pen(pts, 3.8, 160, RED, 2),
          text(364, 106, "Turning point", "h", "middle"), leader((150, 184), pts[24], 161), text(92, 176, "Kuznets curve", "h halo"),
          text(214, 416, "inequality rises", "s", "middle"), text(510, 416, "inequality falls", "s", "middle"),
          text(358, 438, "Income per person", "s", "middle"), ylabel(40, 235, "Inequality (for example, Gini coefficient)"),
          note(470, "A hypothesis, and the evidence is mixed. A separate “environmental” version puts pollution on this axis.")]
    save(DRAW / "kuznets-curve.svg", "fg-kuznets", "Kuznets curve", "The proposed inverted U. Schematic.",
         "Inequality first rises and then falls as income per person grows.", b, 488)


def lorenz():
    x = lambda p: 96 + p * 330  # noqa: E731
    y = lambda p: 420 - p * 330  # noqa: E731
    arc = [(x(i / 60), y((i / 60) ** 2.4)) for i in range(61)]
    b = [fill(arc, "#a7cfdf", .85), fill(arc + [(x(1), y(0))], "#e8dcc0", .8),
         stroke([(96, 90), (96, 420), (426, 420)], 1.8, RULE, 170), stroke([(96, 420), (426, 90)], 2.2, INK, 171), pen(arc, 3.8, 172, RED, 2),
         text(88, 95, "100", "s", "end"), text(88, 424, "0", "s", "end"), text(426, 440, "100", "s", "middle"),
         text(261, 462, "Share of people, poorest first (%)", "s", "middle"), ylabel(46, 255, "Share of total income (%)"),
         text(285, 272, "A", "t", "middle"), text(372, 374, "B", "t", "middle"),
         leader((448, 108), (408, 108), 173), text(456, 113, "Line of equality", "h"),
         leader((448, 230), (x(.82), y(.82 ** 2.4)), 174), text(456, 235, "Lorenz curve", "h"),
         text(456, 320, "Gini coefficient = A / (A + B)", "h"), text(456, 342, "0 = equal, 1 = one has all", "s"),
         note(494, "The further the curve sags below the line, the more unequal the incomes.")]
    save(DRAW / "lorenz-curve.svg", "fg-lorenz", "Lorenz curve", "Schematic example",
         "The Lorenz curve sags below the line of equality; the Gini coefficient is A divided by A plus B.", b, 512)


def world_map():
    """Restyle the map that dev_diagrams.py drew: the country shapes and classes are kept exactly."""
    old = (DRAW / "world-system-map.svg").read_text(encoding="utf-8")
    land = re.findall(r'<path d="[^"]*" fill="#[0-9a-f]{6}" stroke="#fff" stroke-width="\.5"/>', old)
    ys = [float(v) for p in land for v in re.findall(r"[ML ]-?[\d.]+[ ,](-?[\d.]+)", p)]
    top, bottom = (max(min(ys), 72), max(ys)) if ys else (72, 372)
    b = [block(box(20, top - 6, 640, bottom - top + 12), "#cfe0e4", 180, .55, 2.5, .5), "".join(land)]
    for x, colour, label in ((24, "#2a6f97", "Core countries"), (196, "#d99a2b", "Semi-periphery countries"),
                             (444, "#c4503a", "Periphery countries")):
        b += [block(box(x, 389, 14, 14), colour, x, .95, .8, .8), text(x + 22, 401, label, "h")]
    b += [note(432, "Grey: not named as an example. The authors call the boundaries approximate and also describe"),
          note(450, "most of Africa as periphery. The picture is of about 2000.")]
    save(DRAW / "world-system-map.svg", "fg-world", "Core, semi-periphery and periphery",
         "Examples named by Chase-Dunn, Kawano and Brewer (2000)",
         "World map colouring the countries the authors name as core, semi-periphery and periphery.", b, 468)


if __name__ == "__main__":
    for draw in (meander, stratovolcano, prebisch_singer, concentric, demographic, pyramid, lewis, solow, kuznets, lorenz, world_map):
        draw()
