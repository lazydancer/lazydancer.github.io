#!/usr/bin/env python3
"""Draws posts/studio/call-tree.svg: every function in Studio and the calls between them.

It reads src/studio.hs from the studio repo. Each top-level function is a dot,
and each call from one to another is a line down from caller to callee. Rows
go by the longest chain of calls from main. The second row keeps the order main
calls them in, and the rows below share its columns, placed so that the fewest
lines cross. Functions whose type ends in IO are filled; pure ones are
rings. Dots are sized by the number of lines in the function's body.

    python studio_calls.py path/to/studio/src/studio.hs
"""
import itertools
import math
import re
import sys

OUT = 'posts/studio/call-tree.svg'
W, H = 870, 300
LEFT, RIGHT = 20, 90                         # room for the last label on the right
ROW_Y = [24, 108, 192, 276]                  # one row per step down from main
INK, MID, PALE, LINE = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#cbcbcb'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def load(path):
    """Top-level definitions: name -> (is IO, body lines, names it calls), in source order."""
    with open(path, encoding='utf-8') as f:
        lines = [re.sub(r'--.*', '', l).rstrip() for l in f]
    sigs = {}
    for l in lines:
        m = re.match(r'([a-z]\w*)\s*::(.*)', l)
        if m:
            sigs[m[1]] = m[2].split('->')[-1].strip().startswith('IO')
    bodies, current = {}, None
    for l in lines:
        if not l:
            continue
        m = re.match(r'([a-z]\w*)\b(?!\s*::)', l)
        if m and m[1] in sigs:
            current = m[1]
            bodies.setdefault(current, [])
        elif not l[0].isspace():
            current = None                   # imports, data declarations, signatures
            continue
        if current:
            bodies[current].append(re.sub(r'"[^"]*"', '', l))
    defs = {}
    for name, body in bodies.items():
        words = re.findall(r"[A-Za-z_][\w']*", ' '.join(body))
        calls = [n for n in dict.fromkeys(words) if n in bodies and n != name]    # in order of first use
        defs[name] = (sigs[name], len(body), calls)
    return defs


def main(path):
    defs = load(path)
    depth = {'main': 0}                      # longest chain of calls from main
    for _ in defs:
        for f, (_, _, calls) in defs.items():
            if f in depth:
                for g in calls:
                    depth[g] = max(depth.get(g, 0), depth[f] + 1)
    rows = [[f for f in defs if depth.get(f) == d] for d in range(max(depth.values()) + 1)]
    rows[1] = defs['main'][2]                # the order main runs them in
    edges = [(f, g) for f, (_, _, calls) in defs.items() if f in depth for g in calls]

    # main sits in the middle; every row below it shares one grid of columns, one per call main makes
    cols = len(rows[1])
    col_x = [LEFT + (W - LEFT - RIGHT) * (i + 0.5) / cols for i in range(cols)]
    fixed = {'main': (col_x[0] + col_x[-1]) / 2, **{f: col_x[i] for i, f in enumerate(rows[1])}}

    def place(choice):
        x = dict(fixed)
        for row, picked in zip(rows[2:], choice):
            x.update({f: col_x[c] for f, c in zip(row, picked)})
        return x

    gutters = [c - 26 for c in col_x[1:]]   # clear of the dot to the right and the label to the left

    def route(x, a, b):
        """Where the line from a to b passes each row: a line that skips a row goes through the
        gutter nearest its straight path, so it misses that row's dots and labels."""
        da, db = depth[a], depth[b]
        mids = [min(gutters, key=lambda g: abs(g - (x[a] + (x[b] - x[a]) * (d - da) / (db - da))))
                for d in range(da + 1, db)]
        return [x[a], *mids, x[b]]

    def cost(x):
        """Lines that cross between each pair of rows, then the total sideways run of the lines."""
        crossed = 0
        for d in range(len(rows) - 1):
            segs = [route(x, a, b)[d - depth[a]:d - depth[a] + 2] for a, b in edges if depth[a] <= d < depth[b]]
            crossed += sum((p[0] - q[0]) * (p[1] - q[1]) < -1e-9 for i, p in enumerate(segs) for q in segs[i + 1:])
        return crossed, sum(abs(x[a] - x[b]) for a, b in edges)

    # try every way of putting the lower rows into the columns; keep the one that crosses least
    best = min(itertools.product(*(itertools.permutations(range(cols), len(r)) for r in rows[2:])),
               key=lambda choice: cost(place(choice)))
    x = place(best)
    y = {f: ROW_Y[depth[f]] for f in x}
    r = {f: 2.6 + 1.05 * math.sqrt(defs[f][1]) for f in x}

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']
    d = []
    for a, b in edges:
        xs = route(x, a, b)
        ys = [y[a] + r[a], *ROW_Y[depth[a] + 1:depth[b]], y[b] - r[b]]
        d.append(f'M{xs[0]:.1f} {ys[0]:.1f}')
        for x0, y0, x1, y1 in zip(xs, ys, xs[1:], ys[1:]):
            mid = (y0 + y1) / 2
            d.append(f'C{x0:.1f} {mid:.1f} {x1:.1f} {mid:.1f} {x1:.1f} {y1:.1f}')
    out.append(f'<path stroke="{LINE}" stroke-width="1" d="{"".join(d)}"/>')
    for f in x:
        if defs[f][0]:
            out.append(f'<circle cx="{x[f]:.1f}" cy="{y[f]}" r="{r[f]:.1f}" fill="{INK}"/>')
        else:
            out.append(f'<circle cx="{x[f]:.1f}" cy="{y[f]}" r="{r[f] - 0.8:.1f}" fill="#fff" '
                       f'stroke="{PALE}" stroke-width="1.6"/>')
    for f in x:
        io = defs[f][0]
        out.append(f'<text x="{x[f] + r[f] + 6:.1f}" y="{y[f] + 4:.1f}" font-family="{FONT}" '
                   f'font-size="{12 if f == "main" else 11}" font-weight="{600 if f == "main" else 500}" '
                   f'fill="{INK if f == "main" else MID if io else PALE}">{f}</text>')

    with open(OUT, 'w') as fh:
        fh.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {len(x)} functions ({sum(defs[f][0] for f in x)} IO), {len(edges)} calls, '
          f'{cost(x)[0]} crossings')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
