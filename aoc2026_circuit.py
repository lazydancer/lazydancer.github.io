#!/usr/bin/env python3
"""Draws posts/nn-aoc-26/circuit.svg: the residual network for AoC 2026 day 1 as a circuit.

The residual stream's slots are horizontal wires: 79 counts, 79 scratch slots
and 3 answer slots. Each of the 27 residual blocks is a column. A block puts a
pale tick on every wire its W_in reads and a dark tick on every wire its W_out
writes, so you can see:
  - each round's copy block, linking every count to its scratch slot
  - the max tree's seven blocks, each touching half as many scratch wires as
    the one before, until one slot holds the peak
  - the step block, reading every count and the peak, then writing every
    count (the knock-out) and one answer wire
  - three rounds of that, then the output head reading the three answers

Everything is read from the real weights: the script imports
2026/day_01/day01_residual.py from James's advent-of-code repo, builds the
network for the puzzle example's size (21 IDs, the largest 78), and marks the
non-zero rows and columns of each block's matrices.

    python3 aoc2026_circuit.py path/to/advent-of-code
"""
import importlib.util
import os
import sys

OUT = 'posts/nn-aoc-26/circuit.svg'
N_ITEMS, SIZE = 21, 79                      # the puzzle example: 21 IDs, largest 78
W = 870
LEFT, RIGHT, TOP = 104, 22, 26
PITCH = 1.7                                 # px between count and scratch wires
ANSWER_PITCH = 7                            # px between the three answer wires
GAP = 12                                    # px between the groups of wires
TICK = 7                                    # tick width
INK, MID, PALE, WIRE = '#2b2b2b', '#5e5e5e', '#b0b0b0', '#efefef'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def load(repo):
    path = os.path.join(repo, '2026', 'day_01', 'day01_residual.py')
    spec = importlib.util.spec_from_file_location('day01_residual', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(repo):
    net = load(repo)
    blocks, head, step_blocks = net.build(N_ITEMS, SIZE)
    width = 2 * SIZE + 3

    def wire_y(slot):
        if slot < SIZE:
            return TOP + slot * PITCH
        if slot < 2 * SIZE:
            return TOP + SIZE * PITCH + GAP + (slot - SIZE) * PITCH
        return TOP + 2 * SIZE * PITCH + 2 * GAP + (slot - 2 * SIZE) * ANSWER_PITCH

    columns = len(blocks) + 1                                   # the blocks, then the output head
    step = (W - LEFT - RIGHT - TICK) / (columns - 1)
    xs = [LEFT + i * step for i in range(columns)]
    bottom = wire_y(width - 1)
    H = round(bottom + 44)

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">']

    # the wires of the residual stream
    d = ''.join(f'M{LEFT - 8} {wire_y(s):.2f}H{W - RIGHT}' for s in range(width))
    out.append(f'<path stroke="{WIRE}" stroke-width="0.6" d="{d}"/>')

    def ticks(x, slots, ink, height):
        d = ''.join(f'M{x:.1f} {wire_y(s):.2f}h{TICK}' for s in sorted(slots))
        out.append(f'<path stroke="{ink}" stroke-width="{height}" d="{d}"/>')

    for x, (W_in, b, W_out) in zip(xs, blocks):
        reads = {j for row in W_in for j, w in enumerate(row) if w}
        writes = {i for i, row in enumerate(W_out) if any(row)}
        touched = reads | writes
        top, low = wire_y(min(touched)), wire_y(max(touched))
        out.append(f'<path stroke="{PALE}" stroke-width="0.6" d="M{x + TICK / 2:.1f} {top:.2f}V{low:.2f}"/>')
        ticks(x, reads - writes, PALE, 1.2)
        ticks(x, writes, INK, 1.2)

    # the output head reads the three answer slots: log, sum, exp
    W_log = head[0][0]
    reads = {j for row in W_log for j, w in enumerate(row) if w}
    x = xs[-1]
    out.append(f'<path stroke="{PALE}" stroke-width="0.6" d="M{x + TICK / 2:.1f} {wire_y(min(reads)):.2f}V{wire_y(max(reads)):.2f}"/>')
    ticks(x, reads, PALE, 1.2)
    ox, oy = x + TICK / 2, wire_y(max(reads)) + 16
    out.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="3.2" fill="{INK}"/>')
    out.append(f'<path stroke="{PALE}" stroke-width="0.6" d="M{ox:.1f} {wire_y(max(reads)):.2f}V{oy - 3.2:.1f}"/>')

    def label(text, x, y, anchor='end', size=12, weight=500, ink=MID):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    mid = lambda a, b: (wire_y(a) + wire_y(b)) / 2 + 4
    label(f'{SIZE} counts', LEFT - 16, mid(0, SIZE - 1))
    label(f'{SIZE} scratch', LEFT - 16, mid(SIZE, 2 * SIZE - 1))
    label('3 answers', LEFT - 16, mid(2 * SIZE, 2 * SIZE + 2))

    # one label per round, centred under its nine blocks
    per_round = len(blocks) // 3
    for r in range(3):
        a, z = xs[r * per_round], xs[r * per_round + per_round - 1] + TICK
        label(f'round {r + 1}', (a + z) / 2, H - 10, 'middle', 12, 500, MID)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {W}x{H}, {len(blocks)} blocks, {width} wires, step blocks at {step_blocks}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
