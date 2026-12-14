#!/usr/bin/env python3
"""Draws posts/nn-aoc-26/day2_circuit.svg: both AoC 2026 day 2 networks as circuits.

Same ink as the day 1 circuit. Each hidden unit is a horizontal wire, and each
input channel is a column that puts a dark tick on every wire it feeds. Two
more columns give the bias (bars to the left are negative) and the readout
weight (bars to the right are positive, to the left negative), and the readout
ends in one output dot.

  part 1  36 pair units, one per (earlier letter, later letter). The earlier
          letter's channels feed blocks of six wires and the later letter's
          feed every sixth wire, so each wire is fed by exactly one of each:
          with bias -1 it is an AND gate. The readout bars are the 6 x 6
          distance table, a sawtooth from 1 to 6.
  part 2  11 units on the six colour counts: N, then each running total P_k
          twice. The count columns make a staircase (red feeds only N, orange
          feeds everything). The biases 0, -1 and the readout -1, +1 turn each
          pair into a step; N reads out with +6.

Everything is read from the real weights: the script imports
2026/day_02/day02_network.py from James's advent-of-code repo and draws the
non-zero entries of weights() and weights_2().

    python3 aoc2026_day2_circuit.py path/to/advent-of-code
"""
import importlib.util
import os
import sys

OUT = 'posts/nn-aoc-26/day2_circuit.svg'
W = 870
LEFT = 160                                  # first column; wire labels sit to its left
PITCH = 6                                   # px between wires
TICK = 7                                    # tick width
BAR = 10                                    # px of bar per unit of weight
COL = 34                                    # px between channel columns
INK, MID, PALE, WIRE = '#2b2b2b', '#5e5e5e', '#b0b0b0', '#efefef'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"
COLOURS = 'roygbv'


def load(repo):
    path = os.path.join(repo, '2026', 'day_02', 'day02_network.py')
    spec = importlib.util.spec_from_file_location('day02_network', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(repo):
    net = load(repo)
    kernel, bias_1, distance = net.weights()
    hidden_w, bias_2, out_w = net.weights_2()

    # columns, shared by both panels so the bias and readout columns line up
    earlier = [LEFT + i * COL for i in range(6)]
    later = [earlier[-1] + 2 * COL + i * COL for i in range(6)]
    bias_x = later[-1] + 3 * COL
    read_x = bias_x + 2 * COL
    bus_x = read_x + 6 * BAR + 20
    dot_x = bus_x + 22

    out = []

    def path(d, ink, width):
        out.append(f'<path stroke="{ink}" stroke-width="{width}" d="{d}"/>')

    def label(text, x, y, anchor='end', size=12, weight=500, ink=MID):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    def panel(top, units, channels, bias, readout, title, wires_label, groups):
        """channels: list of (x, column of weights); bias, readout: one weight per unit."""
        wy = [top + i * PITCH for i in range(units)]
        low = wy[-1]
        path(''.join(f'M{LEFT - 8} {y}H{bus_x}' for y in wy), WIRE, 0.6)

        for x, col in channels:                                 # input channels feeding units
            fed = [wy[i] for i, w in enumerate(col) if w]
            path(f'M{x + TICK / 2:.1f} {fed[0]}V{fed[-1]}', PALE, 0.6)
            path(''.join(f'M{x} {y}h{TICK}' for y in fed), INK, 1.2)

        for x, ws in ((bias_x, bias), (read_x, readout)):       # signed bars
            path(f'M{x} {wy[0] - 3}V{low + 3}', PALE, 0.6)
            path(''.join(f'M{x} {y}h{w * BAR:.1f}' for y, w in zip(wy, ws) if w), INK, 1.6)

        path(f'M{bus_x} {wy[0]}V{low}', PALE, 0.6)              # everything sums into one output
        mid = (wy[0] + low) / 2
        path(f'M{bus_x} {mid:.1f}H{dot_x - 3.2:.1f}', PALE, 0.6)
        out.append(f'<circle cx="{dot_x}" cy="{mid:.1f}" r="3.2" fill="{INK}"/>')

        label(title, LEFT - 22, mid - 3, ink=INK)
        label(wires_label, LEFT - 22, mid + 12)
        for x, letter in groups['letters']:
            label(letter, x + TICK / 2, low + 18, 'middle', 11, 400)
        for text, a, z in groups['names']:
            label(text, (a + z) / 2, low + 36, 'middle')
        return low + 36

    top_1 = 30
    channels_1 = [(x, [taps[0][a] for taps in kernel]) for a, x in enumerate(earlier)]
    channels_1 += [(x, [taps[1][b] for taps in kernel]) for b, x in enumerate(later)]
    end_1 = panel(top_1, len(kernel), channels_1, bias_1, distance[0], 'part 1', '36 pair units', {
        'letters': list(zip(earlier, COLOURS)) + list(zip(later, COLOURS)),
        'names': [('earlier letter', earlier[0], earlier[-1] + TICK),
                  ('later letter', later[0], later[-1] + TICK),
                  ('bias', bias_x - BAR, bias_x), ('distance', read_x, read_x + 6 * BAR)],
    })

    top_2 = end_1 + 46
    channels_2 = [(x, [row[c] for row in hidden_w]) for c, x in enumerate(earlier)]
    end_2 = panel(top_2, len(hidden_w), channels_2, bias_2, out_w[0], 'part 2', '11 units', {
        'letters': list(zip(earlier, COLOURS)),
        'names': [('colour counts', earlier[0], earlier[-1] + TICK),
                  ('bias', bias_x - BAR, bias_x), ('6N − steps', read_x - BAR, read_x + 6 * BAR)],
    })

    H = round(end_2 + 14)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
           + ''.join(out) + '</svg>\n')
    with open(OUT, 'w') as f:
        f.write(svg)
    print(f'{OUT}: {W}x{H}, {len(kernel)} + {len(hidden_w)} units')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
