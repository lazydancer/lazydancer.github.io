#!/usr/bin/env python3
"""Draws posts/advent-of-code-2021/shader.svg: Day 1 of 2021 as a GPU dispatch.

James solved 2021 Day 1 with two WGSL compute shaders driven from Rust with
wgpu 0.11 (github.com/lazydancer/advent-of-code, 2021/day01/src). The picture
is the shape of that program, not of a CPU loop:

  middle row   the input storage buffer, one cell per number
               (`var<storage, read> v_indices`, binding 0)
  top half     shader.wgsl, part 1: one lane per invocation. Invocation i
               reads data[i] and data[i - 1u] and writes 1 to output[i] if
               data[i] is larger. Lane 0 returns 0 without reading.
  bottom half  shader_part2.wgsl, part 2: invocation i reads data[i], data[i-1],
               data[i-2] and data[i-3] and sums two sliding windows,
               group_b = i + (i-1) + (i-2) against group_a = (i-1) + (i-2) + (i-3).
               The two shared reads cancel, so the dark legs are the pair that
               decides it (i and i-3) and the pale legs are the shared middle.
               Lanes 0-2 return 0 (`index <= 2u`) without reading.
  outer rows   the output storage buffer (binding 1), dark where the lane
               wrote 1. main.rs maps it back and sums it on the CPU.

One lane in each half is drawn dark, with rings round the buffer cells it
reads (2 for part 1, 4 for part 2). 50 lanes are drawn; the real dispatch has
one per input line.

Every lane is its own workgroup: the shaders say `workgroup_size(1)` and
main.rs calls `cpass.dispatch(numbers.len() as u32, 1, 1)`, one workgroup per
number, and no lane waits on another.

The numbers in the buffer are invented: a seeded random walk standing in for
the puzzle input, which is not reproduced here. Its cells are shaded by value
and the output cells follow from it by the shaders' rules, so the pattern of
dark output cells is illustrative only. No value is labelled.

Run `python3 aoc2021_shader.py` to redraw.
"""
import random

OUT = 'posts/advent-of-code-2021/shader.svg'

N = 50                        # lanes drawn, a window onto the real dispatch
W, H = 870, 272
PITCH = 15
X0 = 96                       # leaves room on the left for the row labels
CY = 118                      # middle of the input buffer row
CELL = 9
OUT1_Y, OUT2_Y = 20, H - 20   # centres of the two output rows
FORK1 = CY - 36               # where a part 1 lane splits into its two reads
FORK2 = CY + 58               # where a part 2 lane splits into its four reads
HI1, HI2 = 14, 33             # the lanes drawn darker, one per part (moved to the next lane that wrote 1)

INKS = ['#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#cbcbcb', '#dedede', '#efefef']
INK, MID, PALE, LINE, SOFT, EDGE, FAINT = INKS
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def walk(n, seed=2021):
    """Illustrative stand-in for the input: a mostly-deepening random walk."""
    rng = random.Random(seed)
    v, out = 100, []
    for _ in range(n):
        v += rng.choice([-9, -6, -3, -1, 2, 4, 7, 10])
        out.append(v)
    return out


def part1(data, i):           # shader.wgsl, increase()
    if i == 0:
        return None
    return 1 if data[i] > data[i - 1] else 0


def part2(data, i):           # shader_part2.wgsl, increase()
    if i <= 2:
        return None
    group_a = data[i - 1] + data[i - 2] + data[i - 3]
    group_b = data[i] + data[i - 1] + data[i - 2]
    return 1 if group_b > group_a else 0


def x(i):
    return X0 + i * PITCH


def leg(xa, ya, xb, yb):
    """An S-curve from the fork point down (or up) to a buffer cell."""
    m = (ya + yb) / 2
    if xa == xb:
        return f'M{xa:.1f} {ya:.1f}L{xb:.1f} {yb:.1f}'
    return f'M{xa:.1f} {ya:.1f}C{xa:.1f} {m:.1f} {xb:.1f} {m:.1f} {xb:.1f} {yb:.1f}'


def main():
    data = walk(N)
    global HI1, HI2
    HI1 = next(i for i in range(HI1, N) if part1(data, i) == 1)
    HI2 = next(i for i in range(HI2, N) if part2(data, i) == 1)
    lo, hi = min(data), max(data)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']

    top, bot = CY - CELL / 2 - 2, CY + CELL / 2 + 2      # where legs meet the buffer
    groups = {k: [] for k in ('lane', 'dark', 'pale', 'idle', 'hi', 'hipale')}

    # part 1, upwards: lane i from output[i] to its fork, then legs to i and i-1
    for i in range(N):
        r = part1(data, i)
        if r is None:
            groups['idle'].append(f'M{x(i):.1f} {OUT1_Y + 7}L{x(i):.1f} {FORK1}')
            continue
        key = 'hi' if i == HI1 else 'dark'
        groups['hi' if i == HI1 else 'lane'].append(f'M{x(i):.1f} {OUT1_Y + 7}L{x(i):.1f} {FORK1}')
        groups[key].append(leg(x(i), FORK1, x(i), top))
        groups[key].append(leg(x(i), FORK1, x(i - 1), top))

    # part 2, downwards: lane i from output[i] to its fork, then legs to i, i-1, i-2, i-3
    for i in range(N):
        r = part2(data, i)
        if r is None:
            groups['idle'].append(f'M{x(i):.1f} {OUT2_Y - 7}L{x(i):.1f} {FORK2}')
            continue
        lit = i == HI2
        groups['hi' if lit else 'lane'].append(f'M{x(i):.1f} {OUT2_Y - 7}L{x(i):.1f} {FORK2}')
        for k in (1, 2):
            groups['hipale' if lit else 'pale'].append(leg(x(i), FORK2, x(i - k), bot))
        for k in (0, 3):
            groups['hi' if lit else 'dark'].append(leg(x(i), FORK2, x(i - k), bot))

    style = {
        'pale': f'stroke="{EDGE}" stroke-width="0.8"',
        'lane': f'stroke="{SOFT}" stroke-width="1"',
        'dark': f'stroke="{PALE}" stroke-width="1"',
        'idle': f'stroke="{SOFT}" stroke-width="1" stroke-dasharray="2 3"',
        'hipale': f'stroke="{PALE}" stroke-width="1.2"',
        'hi': f'stroke="{INK}" stroke-width="1.5"',
    }
    for k in ('pale', 'lane', 'idle', 'dark', 'hipale', 'hi'):
        if groups[k]:
            out.append(f'<path {style[k]} d="{"".join(groups[k])}"/>')

    # the input buffer, shaded by the (invented) value
    shades = [FAINT, EDGE, SOFT, LINE, PALE]
    for i, v in enumerate(data):
        ink = shades[min(len(shades) - 1, int((v - lo) / (hi - lo + 1) * len(shades)))]
        out.append(f'<rect x="{x(i) - CELL / 2:.1f}" y="{CY - CELL / 2:.1f}" width="{CELL}" height="{CELL}" '
                   f'rx="1.5" fill="{ink}"/>')

    # a ring round the cells the two dark lanes read
    for i in [HI1 - 1, HI1] + list(range(HI2 - 3, HI2 + 1)):
        out.append(f'<rect x="{x(i) - CELL / 2 - 1.5:.1f}" y="{CY - CELL / 2 - 1.5:.1f}" width="{CELL + 3}" '
                   f'height="{CELL + 3}" rx="2.5" stroke="{INK}" stroke-width="1.2"/>')

    # the two output buffers: dark where the lane wrote 1
    for y, rule in ((OUT1_Y, part1), (OUT2_Y, part2)):
        for i in range(N):
            r = rule(data, i)
            box = f'x="{x(i) - CELL / 2 + 0.5:.1f}" y="{y - CELL / 2 + 0.5:.1f}" width="{CELL - 1}" height="{CELL - 1}" rx="1.5"'
            if r == 1:
                out.append(f'<rect {box} fill="{INK}"/>')
            else:
                out.append(f'<rect {box} fill="#ffffff" stroke="{LINE if r == 0 else EDGE}" stroke-width="1"/>')

    def label(text, lx, ly, anchor='middle', ink=MID, weight=500):
        out.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="11" font-weight="{weight}" fill="{ink}">{text}</text>')

    lx = X0 - 14
    label('part 1', lx, OUT1_Y + 4, 'end', INK, 600)
    label('i−1', lx, (FORK1 + top) / 2 + 4, 'end', PALE)
    label('input', lx, CY + 4, 'end', INK, 600)
    label('i−3', lx, (FORK2 + bot) / 2 + 4, 'end', PALE)
    label('part 2', lx, OUT2_Y + 4, 'end', INK, 600)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {N} lanes per part')


if __name__ == '__main__':
    main()
