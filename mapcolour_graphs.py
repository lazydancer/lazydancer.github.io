#!/usr/bin/env python3
"""Draws posts/map-colouring/county-graphs.svg: England's counties as a graph, coloured twice.

Each dot is one of the 47 ceremonial counties in the post's own map,
posts/map-colouring/English_ceremonial_counties_1998.svg, placed at the
centroid of its largest outline. Two dots are joined when their outlines run
along each other: every segment of a county's outline (curves flattened to 8
segments each) whose midpoint lies within 1.5 px of another county's outline
counts towards a shared border, and any shared length at all makes an edge. That
gives 109 borders. At 1.5 px the two shortest real borders in the file
(Lincolnshire-Northamptonshire and East Sussex-Surrey) are found, and the first
false one (Cambridgeshire-Rutland, at 3 px) is not. Borders that run down an
estuary in the file (Kent-Essex, Lincolnshire-Norfolk, the Humber) count, and
the Isle of Wight touches nothing.

Left is "pick the most connected", right is saturation (DSATUR). Both are
ported from James's course solvers in lazydancer/Discrete-Optimization,
week_3/coloring:
  solve_most_connected.py  sort by degree, highest first, and give each county
                           the lowest colour its neighbours don't use, opening
                           a new colour when they use them all. Ported as
                           is; it gives the same colours as the original
                           (once its None.__ne__ filter, which newer Pythons
                           reject, is swapped for a plain None check).
  solve_dsatur.py          strategy_saturation_largest_first: start at the
                           highest degree, then always take the county with the
                           most distinct colours next to it, ties by degree.
                           The ordering is ported as is, without networkx. The
                           repo's greedy_color then tries colours in a random
                           order from a fixed budget and restarts on failure;
                           this uses the lowest free colour instead, as the
                           post describes.
Ties go to the county that comes first in the SVG. Most connected needs a
fifth colour, for one county (Bedfordshire), drawn as the ringed dot;
DSATUR manages with four. Each colour is one grey, the same in both.

Run `python mapcolour_graphs.py` to redraw.
"""
import collections
import math
import re

SRC = 'posts/map-colouring/English_ceremonial_counties_1998.svg'
OUT = 'posts/map-colouring/county-graphs.svg'
EPS = 1.5                                    # px between outlines that still counts as one border
CURVE_STEPS = 8                              # segments per Bezier curve when flattening

W, H = 870, 356
GRAPH_H = 296                                # px from the northernmost to the southernmost dot
CENTRES = [265, 605]                         # x of each graph's middle
TOP = 14
R = 5.5                                      # dot radius
FILLS = ['#2b2b2b', '#8c8c8c', '#cbcbcb', '#ffffff']    # colour 0..3
INK, MID, PALE, EDGE = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#cbcbcb'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"

TOKEN = re.compile(r'[MmLlCcZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')


def outlines(d):
    """An SVG path's subpaths as lists of points (only M, L, C and Z occur in the map)."""
    toks, i = TOKEN.findall(d), 0
    rings, cur, cmd = [], [], None
    x = y = sx = sy = 0.0

    def num():
        nonlocal i
        i += 1
        return float(toks[i - 1])

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
            if cmd in 'Zz':
                rings.append(cur)
                cur, (x, y) = [], (sx, sy)
                continue
        rel = cmd.islower()
        if cmd in 'Mm':
            dx, dy = num(), num()
            x, y = (x + dx, y + dy) if rel else (dx, dy)
            if cur:
                rings.append(cur)
            cur, (sx, sy) = [(x, y)], (x, y)
            cmd = 'l' if rel else 'L'                # later pairs are line-tos
        elif cmd in 'Ll':
            dx, dy = num(), num()
            x, y = (x + dx, y + dy) if rel else (dx, dy)
            cur.append((x, y))
        elif cmd in 'Cc':
            p = [num() for _ in range(6)]
            if rel:
                p = [p[k] + (x if k % 2 == 0 else y) for k in range(6)]
            for k in range(1, CURVE_STEPS + 1):
                u = k / CURVE_STEPS
                v = 1 - u
                cur.append((v ** 3 * x + 3 * v * v * u * p[0] + 3 * v * u * u * p[2] + u ** 3 * p[4],
                            v ** 3 * y + 3 * v * v * u * p[1] + 3 * v * u * u * p[3] + u ** 3 * p[5]))
            x, y = p[4], p[5]
    if cur:
        rings.append(cur)
    return [r for r in rings if len(r) > 2]


def area_centroid(ring):
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        c = x1 * y2 - x2 * y1
        a, cx, cy = a + c, cx + (x1 + x2) * c, cy + (y1 + y2) * c
    return a / 2, (cx / (3 * a) if a else 0), (cy / (3 * a) if a else 0)


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    t = 0 if ll == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def load():
    svg = open(SRC, encoding='utf-8').read()
    counties = {}
    for m in re.finditer(r'<path\b([^>]*)>', svg):
        attrs = m.group(1)
        if 'stroke:#646464;stroke-width:1' not in attrs:      # county fills; skips coast, lines, Ireland
            continue
        name = re.search(r'\bid="([^"]*)"', attrs).group(1)
        counties[name] = outlines(re.search(r'\sd="([^"]*)"', attrs).group(1))

    # centroid of each county's largest piece
    pos = {}
    for name, rings in counties.items():
        _, cx, cy = max((area_centroid(r) for r in rings), key=lambda t: abs(t[0]))
        pos[name] = (cx, cy)

    # shared border length, through a 10 px grid of segments
    cell = 10
    segs = {n: [(a, b) for r in rings for a, b in zip(r, r[1:] + r[:1])] for n, rings in counties.items()}
    grid = collections.defaultdict(list)
    for n, ss in segs.items():
        for a, b in ss:
            for gx in range(int(min(a[0], b[0]) // cell) - 1, int(max(a[0], b[0]) // cell) + 2):
                for gy in range(int(min(a[1], b[1]) // cell) - 1, int(max(a[1], b[1]) // cell) + 2):
                    grid[gx, gy].append((n, a, b))
    shared = collections.Counter()
    for n, ss in segs.items():
        for a, b in ss:
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            near = {m for m, c, d in grid[int(mid[0] // cell), int(mid[1] // cell)]
                    if m != n and seg_dist(mid, c, d) < EPS}
            for m in near:
                shared[n, m] += math.dist(a, b)
    names = list(counties)
    edges = {tuple(sorted((names.index(n), names.index(m)))) for (n, m) in shared if shared.get((m, n))}
    return names, [pos[n] for n in names], sorted(edges)


def most_connected(adj):
    """solve_most_connected.py: degree order, lowest free colour, new colour when none is free."""
    colour, colours = {}, 0
    for u in sorted(adj, key=lambda v: len(adj[v]), reverse=True):
        free = set(range(colours)) - {colour[v] for v in adj[u] if v in colour}
        c = min(free) if free else colours
        if c == colours:
            colours += 1
        colour[u] = c
    return colour


def dsatur(adj):
    """solve_dsatur.py's strategy_saturation_largest_first, with the lowest free colour."""
    colour, distinct = {}, {v: set() for v in adj}
    for i in range(len(adj)):
        if i == 0:
            u = max(adj, key=lambda v: len(adj[v]))
        else:
            saturation = {v: len(c) for v, c in distinct.items() if v not in colour}
            u = max(saturation, key=lambda v: (saturation[v], len(adj[v])))
        taken = {colour[v] for v in adj[u] if v in colour}
        c = 0
        while c in taken:
            c += 1
        colour[u] = c
        for v in adj[u]:
            distinct[v].add(c)
    return colour


def main():
    names, pos, edges = load()
    adj = {i: set() for i in range(len(names))}
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    runs = [('most connected', most_connected(adj)), ('DSATUR', dsatur(adj))]
    for _, colour in runs:
        assert all(colour[a] != colour[b] for a, b in edges)

    xs, ys = [p[0] for p in pos], [p[1] for p in pos]
    s = GRAPH_H / (max(ys) - min(ys))
    mx = (min(xs) + max(xs)) / 2

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round">']

    def label(text, x, y, size=12, weight=500, ink=MID, anchor='middle', halo=False):
        ring = ' stroke="#ffffff" stroke-width="4" stroke-linejoin="round" paint-order="stroke"' if halo else ''
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}"{ring}>{text}</text>')

    fifth = []
    for cx0, (name, colour) in zip(CENTRES, runs):
        pt = [(cx0 + (x - mx) * s, TOP + (y - min(ys)) * s) for x, y in pos]
        d = ''.join(f'M{pt[a][0]:.1f} {pt[a][1]:.1f}L{pt[b][0]:.1f} {pt[b][1]:.1f}' for a, b in edges)
        out.append(f'<path stroke="{EDGE}" stroke-width="1" d="{d}"/>')
        for i, (x, y) in enumerate(pt):
            c = colour[i]
            if c < len(FILLS):
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R}" fill="{FILLS[c]}" '
                           f'stroke="{INK}" stroke-width="1"/>')
            else:                                                     # a fifth colour
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R + 4.5}" stroke="{INK}" stroke-width="1.2"/>')
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R}" fill="#ffffff" stroke="{INK}" stroke-width="1"/>')
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.8" fill="{INK}"/>')
                fifth.append((names[i], x, y))
        k = max(colour.values()) + 1
        label(name, cx0, TOP + GRAPH_H + 28, 13, 600, INK)
        label(f'{k} colours', cx0, TOP + GRAPH_H + 44, 12, 500, MID)
        print(f'{name}: {k} colours')

    for name, x, y in fifth:                                          # labelled last, over the edges
        label(name, x + R + 8, y + 7, 11, 500, MID, 'start', halo=True)

    with open(OUT, 'w') as f:
        f.write('\n'.join(out) + '\n</svg>\n')
    print(f'{OUT}: {len(names)} counties, {len(edges)} borders')


if __name__ == '__main__':
    main()
