#!/usr/bin/env python3
"""Draws posts/advent-of-code-2025/pipes.svg: the 2025 Gleam solutions as pipelines.

One row per day (2025/day_01 to day_03 in github.com/lazydancer/advent-of-code).
Each row reads left to right as the data goes through the code: the puzzle
input comes in as one line (a String), and every column is one call in a
`|>` chain or the one fold or sum it ends in. Where main hands the same parsed
list to part one and part two, the row splits into two copies.

A list is drawn as a bundle of thin lines and a single value as one line, and
each call is drawn by what it does to the shape of its data:

  string.split, list.range, to_graphemes   one line fans out into a bundle
  list.map, string.trim                    every line passes a dot
  list.filter, filter_map                  some lines stop at a ring
  list.sort                                lines cross
  list.flat_map                            every line forks in two
  set.from_list                            pairs of lines join
  list.fold, int.sum, set.fold             the bundle meets in one point

The calls come from these chains in src/day_0N.gleam:

  day 1  parse_moves: split, filter, map; then count_landings and
         count_crossings each fold the moves.
  day 2  parse_ranges: trim, split, map, sort. Both parts call
         calculate_search_limit (the ranges down to one Int), then
         part one: range, map, filter, int.sum;
         part two: range, flat_map(generate_repeats), set.from_list, set.fold.
         generate_repeats hangs under flat_map: range, map, map(int.parse),
         filter_map.
  day 3  parse_batteries: split, filter, map(trim); then solve maps
         maximize_joltage and solve_part2 maps max_k_digit_number, each
         ending in int.sum.

How many lines a bundle has is only a drawing convention (five or six for a
list); it is not data and nothing is labelled with it. No puzzle input or
example is used.

The rings at the right end are the tests in test/day_0N_test.gleam, on the
function they call:
  day 1  2 tests, each with should.equal (filled, with a tick)
  day 2  6 tests of generate_repeats, each with should.equal
  day 3  2 tests that run solve and solve_part2 and echo the answer without
         asserting it (open rings)
The hello_world_test in the day 2 and day 3 test files tests no solution code
and is left out. Nothing in day 2's main path is tested, so its two answers
have no ring.

    python3 aoc2025_pipes.py                        # draw from the chains above
    python3 aoc2025_pipes.py path/to/advent-of-code # also check them against the repo
"""
import os
import re
import sys

OUT = 'posts/advent-of-code-2025/pipes.svg'
W, H = 870, 332
XS, XE = 58, 650                  # input start, answer column
GAP = 4.6                         # between the lines of a bundle
STAGE_W = 26                      # width of one call's glyph
BRANCH = 21                       # half the distance between part one and part two
INK, MID, PALE, LIGHT, LINE, FRAME = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#cbcbcb', '#dedede'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"

# (kind, argument). fan: lines out; drop: indices kept; sort: new order; merge: groups joined
SPLIT6 = ('fan', 6)
DAYS = [
    {'name': '01', 'y': 50,
     'parse': [SPLIT6, ('drop', [0, 1, 2, 3, 4]), ('node', None)],
     'parts': [[('fold', None)], [('fold', None)]],
     'tests': [('count_landings', 1, True), ('count_crossings', 1, True)]},
    {'name': '02', 'y': 150,
     'parse': [('node', None), ('fan', 5), ('node', None), ('sort', [2, 0, 4, 1, 3])],
     'parts': [[('fold', None), ('fan', 6), ('node', None), ('drop', [1, 4]), ('fold', None)],
               [('fold', None), ('fan', 4), ('double', None), ('merge', [[0], [1, 3], [2], [4, 6], [5], [7]]),
                ('fold', None)]],
     'tests': [None, None],
     'sub': {'under': (1, 2), 'stages': [('fan', 4), ('node', None), ('node', None), ('drop', [0, 1, 2])],
             'test': ('generate_repeats', 6, True)}},
    {'name': '03', 'y': 286,
     'parse': [SPLIT6, ('drop', [0, 1, 2, 3, 4]), ('node', None)],
     'parts': [[('node', None), ('fold', None)], [('node', None), ('fold', None)]],
     'tests': [('solve', 1, False), ('solve_part2', 1, False)]},
]

# what each row's glyphs stand for, in source order, to check against the repo
CHAINS = {
    '01': ['string.split', 'list.filter', 'list.map', 'list.fold', 'list.fold'],
    '02': ['string.trim', 'string.split', 'list.map', 'list.sort', 'list.range', 'list.map', 'list.filter',
           'int.sum', 'list.range', 'list.flat_map(generate_repeats', 'set.from_list', 'set.fold',
           'list.range', 'list.map', 'list.map(int.parse)', 'list.filter_map'],
    '03': ['string.split', 'list.filter', 'list.map', 'list.map(maximize_joltage)', 'int.sum',
           'list.map', 'int.sum'],
}
TESTS = {'01': (2, 2), '02': (6, 6), '03': (2, 0)}   # tests on solution code, of which assert


def check(root):
    for day, chain in CHAINS.items():
        base = os.path.join(root, '2025', f'day_{day}')
        with open(os.path.join(base, 'src', f'day_{day}.gleam'), encoding='utf-8') as f:
            src = f.read()
        at = 0
        for call in chain:
            at = src.index(call, at) + len(call)
        with open(os.path.join(base, 'test', f'day_{day}_test.gleam'), encoding='utf-8') as f:
            tests = re.split(r'\npub fn ', f.read())[1:]
        tests = [t for t in tests if t.split('(')[0].endswith('_test') and 'hello_world' not in t]
        assert (len(tests), sum('should.equal' in t for t in tests)) == TESTS[day], day


def bundle(cy, n):
    return [cy + (i - (n - 1) / 2) * GAP for i in range(n)]


def curve(x0, y0, x1, y1):
    if abs(y0 - y1) < 0.01:
        return f'M{x0:.1f} {y0:.1f}H{x1:.1f}'
    m = (x0 + x1) / 2
    return f'M{x0:.1f} {y0:.1f}C{m:.1f} {y0:.1f} {m:.1f} {y1:.1f} {x1:.1f} {y1:.1f}'


class Pen:
    def __init__(self):
        self.lines, self.dots, self.stops, self.joins = [], [], [], []

    def run(self, x, ys, cy, stages, xs):
        """Draw stages at the centres xs, starting from lines ys at x. Returns the end x and lines."""
        for (kind, arg), sx in zip(stages, xs):
            a, b = sx - STAGE_W / 2, sx + STAGE_W / 2
            self.lines += [f'M{x:.1f} {y:.1f}H{a:.1f}' for y in ys]
            n = len(ys)
            if kind == 'fan':
                out = bundle(cy, arg)
                self.lines += [curve(a, ys[0], b, y) for y in out]
            elif kind == 'node':
                out = ys
                self.lines += [f'M{a:.1f} {y:.1f}H{b:.1f}' for y in ys]
                self.dots += [(sx, y) for y in ys]
            elif kind == 'drop':
                out = bundle(cy, len(arg))
                for i, y in enumerate(ys):
                    if i in arg:
                        self.lines.append(curve(a, y, b, out[arg.index(i)]))
                    else:
                        self.lines.append(f'M{a:.1f} {y:.1f}H{sx - 2:.1f}')
                        self.stops.append((sx, y))
            elif kind == 'sort':
                out = bundle(cy, n)
                self.lines += [curve(a, y, b, out[arg[i]]) for i, y in enumerate(ys)]
            elif kind == 'double':
                out = bundle(cy, 2 * n)
                self.lines += [curve(a, y, b, out[2 * i + k]) for i, y in enumerate(ys) for k in (0, 1)]
            elif kind == 'merge':
                out = bundle(cy, len(arg))
                self.lines += [curve(a, ys[i], b, out[j]) for j, g in enumerate(arg) for i in g]
            elif kind == 'fold':
                out = [cy]
                self.lines += [curve(a, y, b, cy) for y in ys]
                self.joins.append((b, cy))
            x, ys = b, out
        return x, ys


def stage_xs(x0, x1, count):
    """count centres after x0, the last at x1."""
    step = (x1 - x0) / count
    return [x0 + step * (i + 1) for i in range(count)]


def main():
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']
    pen = Pen()
    answers, rings, labels, calls, ends = [], [], [], [], []

    def label(text, x, y, anchor='start', size=11, weight=500, ink=MID):
        labels.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                      f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    def tests(x, y, name, count, asserted):
        for k in range(count):
            rings.append((x + k * 14, y, asserted))
        label(name, x + (count - 1) * 14 + 12, y + 4)

    for day in DAYS:
        cy = day['y']
        label(day['name'], 22, cy + 4.5, size=13, weight=600, ink=INK)
        cols = len(day['parse']) + 1 + max(len(p) for p in day['parts'])
        xs = stage_xs(XS, XE - STAGE_W / 2, cols)   # the last fold meets at XE
        pen.dots.append((XS, cy))
        x, ys = pen.run(XS, [cy], cy, day['parse'], xs)
        fork = xs[len(day['parse'])]
        a, b = fork - STAGE_W / 2, fork + STAGE_W / 2 + 8
        pen.lines += [f'M{x:.1f} {y:.1f}H{a:.1f}' for y in ys]
        rest = xs[len(day['parse']) + 1:]
        for p, (stages, test) in enumerate(zip(day['parts'], day['tests'])):
            by = cy + (-BRANCH if p == 0 else BRANCH)
            moved = [y - cy + by for y in ys]
            pen.lines += [curve(a, y, b, m) for y, m in zip(ys, moved)]
            sxs = rest[len(rest) - len(stages):]
            ex, eys = pen.run(b, moved, by, stages, sxs)
            assert abs(ex - XE) < 0.01 and len(eys) == 1
            answers.append((XE, by))
            if test:
                tests(XE + 20, by, *test)
            sub = day.get('sub')
            if sub and sub['under'][0] == p:
                fx = sxs[sub['under'][1]]
                sy = by + 50
                sx0 = fx + 22
                sxs2 = stage_xs(sx0, XE - 22, len(sub['stages']))
                calls.append(f'M{fx:.1f} {by + 2.5 * GAP * 2 + 2:.1f}V{sy - 6:.1f}Q{fx:.1f} {sy:.1f} {fx + 6:.1f} {sy:.1f}'
                             f'H{sx0:.1f}')
                sx, sys_ = pen.run(sx0, [sy], sy, sub['stages'], sxs2)
                pen.lines += [f'M{sx:.1f} {y:.1f}H{XE:.1f}' for y in sys_]
                ends.append(f'M{XE + 2:.1f} {sys_[0] - 2:.1f}V{sys_[-1] + 2:.1f}')   # a list comes back
                tests(XE + 20, sy, *sub['test'])

    out.append(f'<path stroke="{LINE}" stroke-width="0.9" d="{"".join(pen.lines)}"/>')
    out.append(f'<path stroke="{PALE}" stroke-width="1" stroke-dasharray="2 3" d="{"".join(calls)}"/>')
    for x, y in pen.dots:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.7" fill="{MID}"/>')
    for x, y in pen.stops:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.6" fill="#fff" stroke="{PALE}" stroke-width="0.9"/>')
    for x, y in pen.joins:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="{MID}"/>')
    out.append(f'<path stroke="{MID}" stroke-width="1.4" d="{"".join(ends)}"/>')
    for ans in answers:
        out.append(f'<circle cx="{ans[0]:.1f}" cy="{ans[1]:.1f}" r="3.6" fill="{INK}"/>')
    for x, y, asserted in rings:
        out.append(f'<path stroke="{FRAME}" stroke-width="1" d="M{x - 16:.1f} {y:.1f}H{x - 5:.1f}"/>' if x <= XE + 20 else '')
        if asserted:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{INK}"/>'
                       f'<path stroke="#fff" stroke-width="1.4" d="M{x - 2.3:.1f} {y + 0.1:.1f}L{x - 0.6:.1f} {y + 1.8:.1f}'
                       f'L{x + 2.4:.1f} {y - 1.6:.1f}"/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#fff" stroke="{PALE}" stroke-width="1.2"/>')
    out += labels
    out.append('</svg>')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(o for o in out if o) + '\n')


if __name__ == '__main__':
    if len(sys.argv) > 1:
        check(sys.argv[1])
    main()
