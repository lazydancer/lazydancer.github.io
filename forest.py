#!/usr/bin/env python3
"""Draws forest.svg: a small engraved wood that grows out of the finch in the header.

The finch's perch is joined to a tree at the left edge of the page and carries
on into leafy twigs. Beyond the tree the wood opens onto a transmission line
and a few wind turbines. Ink is darkest at the bird and pales and thins with
distance, so the drawing dissolves into the page.

Coordinates are CSS pixels from the top-left of the page, where the finch image
sits at (45, 45) and is 64px square. Run `python forest.py` to redraw; change
SEED for a different wood.
"""
import math
import random
import sys

W, H = 1200, 800
SEED = 41
BIRD = (77, 77)                                  # centre of the finch
PERCH_IN, PERCH_OUT = (50, 91.5), (104, 103.5)   # the two ends of its twig
TONES = ['#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#cbcbcb', '#dedede']
REACH = [150, 330, 540, 760, 980]                # distances at which the ink steps paler

rng = random.Random(SEED)
U = rng.uniform


def tone(x, y, back=0):
    d = math.hypot(x - BIRD[0], y - BIRD[1])
    return min(len(TONES) - 1, sum(d > r for r in REACH) + back)


def noise():
    r = random.Random(rng.random())
    tbl = [r.uniform(-1, 1) for _ in range(64)]

    def n(x):
        i = math.floor(x)
        f = x - i
        f = f * f * (3 - 2 * f)
        return tbl[i & 63] * (1 - f) + tbl[(i + 1) & 63] * f
    return n


def rel(pts, start=None):
    """Relative coordinates at double scale, in whole numbers (half-pixel precision)."""
    px, py = start or (round(pts[0][0] * 2), round(pts[0][1] * 2))
    out = []
    for x, y in pts if start else pts[1:]:
        dx, dy = round(x * 2) - px, round(y * 2) - py
        px, py = px + dx, py + dy
        out += [str(dx), str(dy)]
    return ' '.join(out).replace(' -', '-'), (px, py)


def line(pts, close=False):
    body, _ = rel(pts)
    return f'M{round(pts[0][0] * 2)} {round(pts[0][1] * 2)}l{body}' + ('z' if close else '')


class Drawing:
    def __init__(self):
        self.layers = {}

    def add(self, z, kind, t, d, sw=1.0):
        self.layers.setdefault((z, -t, kind, sw), []).append(d)

    def stroke(self, pts, t, sw=0.9, z=0):
        if len(pts) > 1:
            self.add(z, 'stroke', t, line(pts), sw)

    def faded(self, pts, sw=0.8, back=0, z=0):
        """A long stroke, cut into runs of one tone so it pales as it leaves the bird."""
        i = 0
        while i < len(pts) - 1:
            t = tone(*pts[i], back)
            j = i + 1
            while j < len(pts) - 1 and tone(*pts[j], back) == t:
                j += 1
            self.stroke(pts[i:j + 1], t, sw, z)
            i = j

    def fill(self, pts, t, z=2):
        self.add(z, 'fill', t, line(pts, True))

    def leaf(self, x, y, a, ln, back=0):
        t = tone(x, y, back)
        if rng.random() < 0.13 * t:               # foliage thins as it pales
            return
        w = ln * U(0.29, 0.37)
        ca, sa = math.cos(a), math.sin(a)

        def p(s, o):
            return (x + ln * s * ca - w * o * sa, y + ln * s * sa + w * o * ca)
        x0, y0 = round(x * 2), round(y * 2)
        (ax, ay), (tx, ty), (bx, by) = ((round(px * 2) - x0, round(py * 2) - y0)
                                        for px, py in (p(0.42, 1.15), p(1, 0), p(0.42, -1.15)))
        d = f'M{x0} {y0}q{ax} {ay} {tx} {ty}q{bx - tx} {by - ty} {-tx} {-ty}z'.replace(' -', '-')
        if t < 3 and rng.random() < (0.45, 0.3, 0.14)[t]:
            self.add(3, 'fill', t, d)             # a leaf in shadow
        else:
            self.add(4, 'leaf', t, d, 0.8)
            self.stroke([p(0.08, 0), p(0.88, 0)], t, 0.6, z=5)

    def save(self, path):
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W * 2} {H * 2}" width="{W}" height="{H}" '
               'fill="none" stroke-linecap="round" stroke-linejoin="round">']
        for (z, t, kind, sw), ds in sorted(self.layers.items()):
            ink, w = TONES[-t], f'{sw * 2:g}'
            attr = {'stroke': f'stroke="{ink}" stroke-width="{w}"', 'fill': f'fill="{ink}"',
                    'leaf': f'fill="#fff" stroke="{ink}" stroke-width="{w}"'}[kind]
            out.append(f'<path {attr} d="{"".join(ds)}"/>')
        with open(path, 'w') as f:
            f.write(''.join(out) + '</svg>\n')


def twig(g, x, y, ang, length, thick, curl=0.0, leaf=13.0, bare=3, back=0, depth=0):
    """A tapering twig with alternate leaves, forking as it goes."""
    seg = 7.0
    n = max(3, int(length / seg))
    pts = []
    a = ang
    for _ in range(n + 1):
        pts.append((x, y, a))
        a += curl + U(-0.1, 0.1) + 0.01 * math.cos(a)      # a little sag
        x += seg * math.cos(a)
        y += seg * math.sin(a)

    def edge(i, side):
        px, py, pa = pts[i]
        w = max(0.35, thick * (1 - i / n) ** 0.8) / 2
        return (px - side * math.sin(pa) * w, py + side * math.cos(pa) * w)
    i = 0
    while i < n:                                  # body, cut into runs of one tone
        t = tone(*pts[i][:2], back)
        j = i + 1
        while j < n and tone(*pts[j][:2], back) == t:
            j += 1
        g.fill([edge(k, 1) for k in range(i, j + 1)] + [edge(k, -1) for k in range(j, i - 1, -1)], t)
        i = j
    side = rng.choice([-1, 1])
    for i in range(bare, n + 1):
        s = i / n
        px, py, pa = pts[i]
        side = -side
        la = pa + side * U(0.5, 1.0) if i < n else pa + U(-0.2, 0.2)
        g.leaf(px, py, la, leaf * U(0.75, 1.25) * (1 - 0.12 * depth), back)
        if depth < 2 and 0.15 < s < 0.85 and rng.random() < (0.3, 0.16)[depth]:
            twig(g, px, py, pa + rng.choice([-1, 1]) * U(0.45, 0.9), length * (1 - s) * U(0.5, 0.85) + 16,
                 max(0.7, thick * (1 - s) * 0.7), curl, leaf, 2, back, depth + 1)


def home_tree(g):
    """The finch's tree: a trunk down the left edge, fraying out as it goes."""
    nz = noise()

    def cx(y):
        return -5 + 4 * nz(y / 170.0)

    def keep(y):                                  # the trunk dissolves below the bird
        return rng.random() < 1 - max(0.0, (y - 240) / 500.0) ** 0.8
    r = 23
    y = -8.0
    while y < 740:                                # outline, in broken lengths
        y2 = y + U(30, 90)
        if keep(y) and not 70 < (y + y2) / 2 < 90:
            g.stroke([(cx(v) + r, v) for v in (y, (y + y2) / 2, y2)], tone(18, (y + y2) / 2), 1.1, z=1)
        y = y2 + U(0, 6) + max(0.0, y - 300) * 0.06
    for u in (0.84, 0.7, 0.52, 0.3, 0.05, -0.25):  # furrows in the bark
        y = U(-8, 30)
        while y < 720:
            y2 = y + U(18, 80)
            ph = U(0, 50)
            if keep(y + 60):
                g.stroke([(cx(v) + r * (u + 0.05 * nz(v / 30.0 + ph)), v) for v in (y, (y + y2) / 2, y2)],
                         tone(10, (y + y2) / 2), 0.75, z=1)
            y = y2 + U(6, 30) * (1.6 - u)
    for _ in range(70):                           # short ticks round the trunk
        y = U(-5, 560)
        u = U(0.1, 0.92)
        if keep(y + 120):
            g.stroke([(cx(y) + r * u, y), (cx(y) + r * (u + U(0.08, 0.2)), y + U(-1.5, 0.5))], tone(10, y), 0.75, z=1)

    # the limb that carries the finch's twig
    a = (cx(79) + r - 1, 79.0)
    b = PERCH_IN
    top = [(a[0], a[1] - 5), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 4.6), (b[0] + 1, b[1] - 2.4)]
    bot = [(a[0], a[1] + 6), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 3.6), (b[0] + 1, b[1] + 2.6)]
    g.add(1, 'leaf', 0, line(top + bot[::-1], True), 0.9)
    g.stroke(bot, 0, 1.5, z=1)
    for f in (0.2, 0.45, 0.7):
        x, yb = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        g.stroke([(x, yb + 3.6 - f), (x + 5, yb + 1.2)], 0, 0.75, z=1)
    return cx, r


def far_trunk(g, x, r, y_end):
    nz = noise()
    lean = U(-0.02, 0.02)

    def cx(y):
        return x + lean * y + r * 0.5 * nz(y / 180.0)
    for off in (-r, r, U(-0.4, 0.6) * r):
        y = U(-6, 20) if off in (-r, r) else U(0, 120)
        while y < y_end:
            y2 = min(y_end, y + U(40, 120))
            ym = (y + y2) / 2
            if rng.random() < 1.15 - (ym / y_end) ** 1.5:       # frays toward its foot
                g.stroke([(cx(y) + off, y), (cx(ym) + off, ym), (cx(y2) + off, y2)], tone(x, ym, 2), 0.8)
            y = y2 + U(3, 16) + (U(40, 140) if abs(off) != r else 0)


def far_spruce(g, x0, base, height):
    top = base - height
    half = height * U(0.17, 0.22)
    g.stroke([(x0, top - 5), (x0, base)], tone(x0, (top + base) / 2, 2), 0.8)
    y = top + 5
    while y < base - height * 0.12:
        f = (y - top) / height
        for side in (-1, 1):
            if rng.random() < 0.15:
                continue
            ln = half * (0.05 + f ** 0.85) * U(0.6, 1.1)
            droop = U(0.25, 0.5)
            zig = []
            s = 0.0
            while s <= 1:
                bx = x0 + side * ln * s
                by = y + ln * droop * s ** 1.6 - ln * 0.12 * max(0.0, s - 0.7) / 0.3
                nl = (2 + 0.13 * ln * math.sin(math.pi * min(1.0, s * 1.15)) ** 0.8) * U(0.6, 1.4)
                zig += [(bx, by), (bx + side * nl * 0.3, by + nl)]
                s += 4.2 * U(0.7, 1.4) / ln
            g.stroke(zig, tone(x0 + side * ln / 2, y, 2), 0.8)
        y += (7 + 16 * f) * U(0.7, 1.3)


def pylon(g, x, top, h, draw=True):
    """A lattice transmission tower. Returns where its earth wire and six conductors hang."""
    t = tone(x, top + h * 0.3)

    def half(y):
        f = (y - top) / h
        return h * (0.02 + 0.03 * f) if f < 0.5 else h * (0.035 + 0.1 * ((f - 0.5) / 0.5) ** 1.5)

    def s(pts, sw=0.8):
        if draw:
            g.stroke(pts, t, sw)
    ys = [top + h * f for f in (0.05, 0.11, 0.165, 0.22, 0.275, 0.33, 0.39, 0.47, 0.57, 0.69, 0.83, 1.0)]
    for side in (-1, 1):
        s([(x + side * half(y), y) for y in ys], 0.9)                               # legs
        s([(x + side * half(y) * (1 if i % 2 else -1), y) for i, y in enumerate(ys)], 0.6)   # bracing
    s([(x - half(ys[0]), ys[0]), (x, top), (x + half(ys[0]), ys[0])], 0.9)
    s([(x - half(ys[-1]) - h * 0.012, ys[-1]), (x + half(ys[-1]) + h * 0.012, ys[-1])], 0.9)
    hang = [(x, top)]
    for f, reach in ((0.11, 0.19), (0.22, 0.25), (0.33, 0.19)):
        y = top + h * f
        for side in (-1, 1):
            tip = (x + side * h * reach, y + h * 0.012)
            s([(x + side * half(y - h * 0.04), y - h * 0.04), tip, (x + side * half(y + h * 0.02), y + h * 0.02)])
            s([(x + side * half(y), y - h * 0.012), (x + side * h * reach * 0.55, y + h * 0.014)], 0.6)
            drop = (tip[0], tip[1] + h * 0.045)
            s([tip, drop], 1.5)                                                     # insulator string
            hang.append(drop)
    return hang


def conductors(g, a, b, sag):
    for (ax, ay), (bx, by) in zip(a, b):
        pts = [(ax + (bx - ax) * i / 10, ay + (by - ay) * i / 10 + sag * 4 * (i / 10) * (1 - i / 10)) for i in range(11)]
        g.faded([p for p in pts if p[1] > -6], 0.6, back=1)


def turbine(g, x, hub, base, blade, turn):
    t = tone(x, hub)
    for side in (-1, 1):
        g.stroke([(x + side * blade * 0.05, base), (x + side * blade * 0.024, hub)], t, 0.8)
    for k in range(3):
        a = turn + k * math.tau / 3
        ca, sa = math.cos(a), math.sin(a)
        g.add(1, 'leaf', t, line([(x + blade * (f * ca - o * sa), hub + blade * (f * sa + o * ca))
                                  for f, o in ((0.03, -0.035), (0.2, 0.08), (1, 0.01), (0.32, -0.03))], True), 0.8)
    g.fill([(x + blade * 0.055 * math.cos(k * math.tau / 6), hub + blade * 0.055 * math.sin(k * math.tau / 6))
            for k in range(6)], t)


def build():
    g = Drawing()
    # a pale wood standing behind, thinning out to the right
    for x, r, end in ((132, 5, 640), (212, 3.5, 560), (296, 6, 600), (352, 3, 470), (548, 4, 420), (604, 3, 330)):
        far_trunk(g, x + U(-8, 8), r, end)
    for x, base, h in ((250, 520, 340), (322, 610, 270)):
        far_spruce(g, x, base, h)

    # past the trees: a transmission line striding off toward wind turbines
    towers = [(430, 14, 240), (695, 34, 142), (872, 62, 84)]
    hangs = [pylon(g, *tw) for tw in towers]
    conductors(g, pylon(g, 150, -250, 440, draw=False), hangs[0], 26)     # arrives from a tower out of frame
    conductors(g, hangs[0], hangs[1], 17)
    conductors(g, hangs[1], hangs[2], 9)
    for x, hub, base, blade, turn in ((1012, 66, 150, 34, 0.5), (1094, 86, 150, 25, 1.9), (1152, 98, 150, 18, 1.1)):
        turbine(g, x, hub, base, blade, turn)

    cx, r = home_tree(g)
    # the finch's own twig carries on past its feet and breaks into leaf
    twig(g, *PERCH_OUT, 0.2, 200, 2.4, curl=-0.036, leaf=12, bare=2)
    # other limbs of the same tree, above the bird and down the margin
    twig(g, cx(26) + r - 2, 26, -0.3, 150, 5, curl=0.012, leaf=13, bare=5)
    for y, a, ln, th in ((208, 0.45, 150, 4.2), (362, 0.62, 115, 3), (505, 0.5, 85, 2.2), (625, 0.7, 55, 1.6)):
        twig(g, cx(y) + r - 2, y, a, ln, th, curl=0.004, leaf=13, bare=4)
    # boughs hanging in along the top, smaller the further they are from the bird
    for x, a, ln, th in ((215, 1.15, 118, 3.2), (352, 1.3, 104, 2.8), (512, 1.0, 88, 2.4), (628, 1.3, 64, 1.8)):
        twig(g, x, -6, a, ln, th, leaf=12.5, bare=3)
    return g


if __name__ == '__main__':
    build().save(sys.argv[1] if len(sys.argv) > 1 else 'forest.svg')
