#!/usr/bin/env python3
"""Draws posts/idk-logo-animation/paths.svg: every move the idk logo animation makes.

The animation works on a 13 x 5 grid. It starts with 21 blocks spread out on
every other cell (7 columns by 3 rows) and ends with the same 21 blocks forming
the logo, which is logo.svg's 9 x 5 pixel path shifted two columns in. Twelve
of the start cells are already logo pixels, so those blocks never move (dark
squares on the lattice). The other nine walk to their places one cell per frame,
one block at a time; each line is one block's route, from a hollow square where
it starts to the dark square where it lands, and each white dot on a line is a
frame where that block stood. Lines that share a corridor are drawn side by
side, like lanes, so they can be told apart.

Where the numbers come from:
  LOGO   parsed from posts/idk-logo-animation/logo.svg at run time
  MOVES  read off posts/idk-logo-animation/first.gif: its 45 frames are
         390 x 150 pixels, 30 px a cell, and each frame after the first
         differs from the one before by exactly one block moving one cell.
         These are those 44 moves, in order, as (from, to) cells. The script
         replays them on the lattice and checks the result is the logo.
  third.gif and second.gif play the same 44 moves at 3 frames a move
  (133 frames), so the route is the same in every version.

The lane offsets and inks are drawing choices, not data.

Run `python logo_paths.py` to redraw.
"""
import re

LOGO_SVG = 'posts/idk-logo-animation/logo.svg'
OUT = 'posts/idk-logo-animation/paths.svg'

COLS, ROWS = 13, 5
SHIFT = 2                     # the logo sits two columns in on the 13-wide grid

MOVES = [                     # (from, to) as (column, row), frame by frame from first.gif
    ((0, 4), (1, 4)), ((1, 4), (1, 3)), ((1, 3), (2, 3)),
    ((4, 2), (4, 3)),
    ((4, 0), (4, 1)), ((4, 1), (5, 1)), ((5, 1), (5, 2)), ((5, 2), (5, 3)), ((5, 3), (5, 4)),
    ((0, 2), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (2, 1)), ((2, 1), (3, 1)), ((3, 1), (4, 1)),
    ((4, 1), (5, 1)), ((5, 1), (5, 2)), ((5, 2), (5, 3)), ((5, 3), (6, 3)),
    ((0, 0), (0, 1)), ((0, 1), (1, 1)), ((1, 1), (2, 1)), ((2, 1), (3, 1)), ((3, 1), (4, 1)),
    ((4, 1), (5, 1)), ((5, 1), (5, 2)),
    ((10, 0), (10, 1)), ((10, 1), (9, 1)), ((9, 1), (8, 1)), ((8, 1), (7, 1)), ((7, 1), (6, 1)),
    ((12, 0), (12, 1)), ((12, 1), (11, 1)), ((11, 1), (10, 1)), ((10, 1), (9, 1)), ((9, 1), (8, 1)),
    ((12, 2), (12, 3)), ((12, 3), (11, 3)), ((11, 3), (10, 3)), ((10, 3), (9, 3)), ((9, 3), (8, 3)),
    ((12, 4), (12, 3)), ((12, 3), (11, 3)), ((11, 3), (10, 3)), ((10, 3), (9, 3)),
]

# lane offset (x, y) per moving block, keyed by its start cell; a drawing choice
LANES = {
    (0, 4): (0, 0), (4, 2): (0, 0),
    (4, 0): (1, -1), (0, 0): (0, 0), (0, 2): (-1, 1),
    (10, 0): (0, -0.5), (12, 0): (0, 0.5),
    (12, 2): (0, -0.5), (12, 4): (0, 0.5),
}

INK, MID, GREY, PALE = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"
W, H = 870, 330
P = 60                        # cell pitch
X0, Y0 = (W - COLS * P) / 2, 8
BLOCK = 30
LANE = 8
LINE = 4.5


def logo_cells():
    d = re.search(r'\bd="([^"]+)"', open(LOGO_SVG).read()).group(1)
    cells, x, y = set(), 0, 0
    for cmd, a, b in re.findall(r'([Mmh])\s*(-?\d+)\s*(-?\d+)?', d):
        a = int(a)
        if cmd == 'M':
            x, y = a, int(b)
        elif cmd == 'm':
            x, y = x + a, y + int(b)
        else:                                   # h: a run of pixels
            cells |= {(x + i + SHIFT, y) for i in range(a)}
            x += a
    return cells


def routes():
    """Replay MOVES, following each block from its start cell."""
    where = {(c, r): (c, r) for c in range(0, COLS, 2) for r in range(0, ROWS, 2)}   # start -> now
    path = {s: [s] for s in where}
    for a, b in MOVES:
        s = next(k for k, v in where.items() if v == a)
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 and b not in where.values()
        where[s] = b
        path[s].append(b)
    return where, path


def centre(c, r):
    return X0 + (c + 0.5) * P, Y0 + (r + 0.5) * P


def main():
    logo = logo_cells()
    where, path = routes()
    assert set(where.values()) == logo, 'the moves do not end on logo.svg'
    moving = {s: p for s, p in path.items() if len(p) > 1}

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" fill="none">']

    for s, p in moving.items():
        ox, oy = LANES[s]
        pts = [centre(*c) for c in p]
        pts = [(x + ox * LANE, y + oy * LANE) for x, y in pts]
        out.append('<polyline points="' + ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts) +
                   f'" stroke="{GREY}" stroke-width="{LINE}" stroke-linejoin="round" stroke-linecap="round"/>')
        for x, y in pts[1:-1]:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.7" fill="#fff"/>')

    h = BLOCK / 2
    for s in moving:
        x, y = centre(*s)
        out.append(f'<rect x="{x - h + 0.75:.1f}" y="{y - h + 0.75:.1f}" width="{BLOCK - 1.5}" height="{BLOCK - 1.5}" '
                   f'fill="#fff" stroke="{PALE}" stroke-width="1.5"/>')
    for c, r in sorted(logo):
        x, y = centre(c, r)
        out.append(f'<rect x="{x - h:.1f}" y="{y - h:.1f}" width="{BLOCK}" height="{BLOCK}" fill="{INK}"/>')

    def label(text, x, y, anchor):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="12" font-weight="500" fill="{MID}">{text}</text>')

    base = Y0 + ROWS * P + 16
    label(f'{len(where)} blocks', centre(0, 0)[0] - h, base, 'start')
    label(f'{len(MOVES)} moves', centre(COLS - 1, 0)[0] + h, base, 'end')

    out.append('</svg>\n')
    with open(OUT, 'w') as f:
        f.write('\n'.join(out))
    print(f'{OUT}: {len(where)} blocks, {len(moving)} moving, {len(MOVES)} moves')


if __name__ == '__main__':
    main()
