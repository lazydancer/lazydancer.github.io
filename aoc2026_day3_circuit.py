#!/usr/bin/env python3
"""Draws posts/nn-aoc-26/day3_kernels.svg, in the same ink as days 1 and 2.

The convolution's weights for a 7 x 7 map: one kernel per square shape (a, b),
with a + b from 1 to 6 down the rows. A kernel is weight 1 on four corners and
0 everywhere else; the first kernel in each row is the upright square (part 1),
the rest are tilted (part 2 adds them). The real 141 x 141 map has 140 rows and
9,870 kernels.

Everything comes from the real network: the script imports
2026/day_03/day03_network.py from James's advent-of-code repo and draws the
taps of weights(7).

    python3 aoc2026_day3_circuit.py path/to/advent-of-code
"""
import importlib.util
import os
import sys

OUT = 'posts/nn-aoc-26/day3_kernels.svg'
W = 870
INK, MID, PALE, WIRE = '#2b2b2b', '#5e5e5e', '#b0b0b0', '#efefef'
TILT = '#8f8f8f'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"

KERNEL_SIZE = 7                             # the puzzle's 7 x 7 examples
CELL = 10                                   # px per kernel cell


def load(repo):
    path = os.path.join(repo, '2026', 'day_03', 'day03_network.py')
    spec = importlib.util.spec_from_file_location('day03_network', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text(out, s, x, y, anchor='start', size=12, weight=500, ink=MID):
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
               f'font-size="{size}" font-weight="{weight}" fill="{ink}">{s}</text>')


def shape(taps):
    """(a, b) back from a kernel's taps: the second corner is (b, a)."""
    return taps[1][1], taps[1][0]


def kernels_svg(net):
    kernels, bias, readout = net.weights(KERNEL_SIZE)
    assert all(b == -3.0 for b in bias)
    LEFT, TOP, GAP, ROW_GAP = 210, 24, 16, 16                       # rows centred: the widest is 500 px
    out, y = [], TOP
    rows = {}
    for taps, part_1 in zip(kernels, readout[0]):
        a, b = shape(taps)
        rows.setdefault(a + b, []).append((taps, a, b, part_1))

    for s, row in sorted(rows.items()):
        side = (s + 1) * CELL
        text(out, f'a + b = {s}', LEFT - 22, y + side / 2 + 4, 'end', 12, 500, MID)
        x = LEFT
        for taps, a, b, part_1 in row:
            ink = INK if part_1 else TILT
            ox = x + b * CELL                                       # kernel column 0 sits b cells in
            grid = ''.join(f'M{x} {y + i * CELL}h{side}M{x + i * CELL} {y}v{side}' for i in range(s + 2))
            out.append(f'<path stroke="{WIRE}" stroke-width="0.8" fill="none" d="{grid}"/>')
            corners = [(ox + dx * CELL + CELL / 2, y + dy * CELL + CELL / 2) for dy, dx, w in taps if w]
            pts = ' '.join(f'{cx:.1f},{cy:.1f}' for cx, cy in corners)
            out.append(f'<polygon points="{pts}" fill="none" stroke="{ink}" stroke-width="0.8"/>')
            for cx, cy in corners:
                out.append(f'<rect x="{cx - CELL / 2 + 1:.1f}" y="{cy - CELL / 2 + 1:.1f}" '
                           f'width="{CELL - 2}" height="{CELL - 2}" fill="{ink}"/>')
            x += side + GAP
        y += side + ROW_GAP

    y += 8
    out.append(f'<rect x="{LEFT}" y="{y - 9}" width="{CELL - 2}" height="{CELL - 2}" fill="{INK}"/>')
    text(out, 'upright: part 1', LEFT + 16, y, ink=INK)
    out.append(f'<rect x="{LEFT + 150}" y="{y - 9}" width="{CELL - 2}" height="{CELL - 2}" fill="{TILT}"/>')
    text(out, 'tilted: part 2 adds these', LEFT + 166, y)
    text(out, 'each kernel: weight 1 on the four corners, bias −3, ReLU, sum-pool',
         LEFT, y + 22, size=12, weight=400)
    H = round(y + 36)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            + ''.join(out) + '</svg>\n'), H, len(kernels)


def main(repo):
    net = load(repo)
    svg, h, count = kernels_svg(net)
    with open(OUT, 'w') as f:
        f.write(svg)
    print(f'{OUT}: {W}x{h}, {count} kernels')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
