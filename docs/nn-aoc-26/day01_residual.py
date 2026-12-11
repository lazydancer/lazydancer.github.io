#!/usr/bin/env python3
"""AoC 2026 day 1, part 1: the same network again, rebuilt as residual blocks.

There is one residual stream of 2V + 3 slots: V counts, V scratch slots for
the max tree, and 3 answer slots. Every block reads the stream, runs one ReLU
layer, and adds its result back:

    x = x + W_out @ relu(W_in @ x + b)

Anything a block doesn't write passes through the skip connection unchanged,
so nothing is carried by hand. Each of the three rounds has:

  copy   scratch_j += relu(c_j - scratch_j) - relu(scratch_j - c_j)
         (sets the scratch to the current counts, even when they are negative)
  tree   one block per level, in place: slot_b += relu(slot_a - slot_b),
         so slot_b becomes max(a, b); after 7 levels one slot holds the peak
  step   winner_j = relu(c_j - peak + 1) - relu(c_j - peak), and the same
         block writes c_j -= BIG * winner_j (knock out) and
         id_r += sum_j j * winner_j (read the ID)

Then an output head: log of the three IDs, summed with weights 1, 1, 1, then exp.
"""
import math
import sys

EXAMPLE = [57, 57, 55, 57, 76, 78, 57, 45, 43, 78, 43, 76, 43, 78, 57, 45, 57, 76, 43, 43, 76]


class Block:
    """One residual block: hidden units read the stream, then write back into it."""

    def __init__(self, width):
        self.width, self.W_in, self.b, self.writes = width, [], [], []

    def unit(self, reads, bias=0.0):
        row = [0.0] * self.width
        for slot, w in reads.items():
            row[slot] += w
        self.W_in.append(row)
        self.b.append(bias)
        return len(self.W_in) - 1

    def write(self, slot, unit, weight):
        self.writes.append((slot, unit, weight))

    def done(self):
        W_out = [[0.0] * len(self.W_in) for _ in range(self.width)]
        for slot, unit, w in self.writes:
            W_out[slot][unit] += w
        return self.W_in, self.b, W_out


def build(n_items, size):
    big = float(n_items + 1)
    width = 2 * size + 3
    C = list(range(size))
    S = list(range(size, 2 * size))
    IDS = [2 * size, 2 * size + 1, 2 * size + 2]
    blocks, step_blocks = [], []

    for r in range(3):
        B = Block(width)                                   # copy the counts into the scratch slots
        for c, s in zip(C, S):
            up, down = B.unit({c: 1.0, s: -1.0}), B.unit({s: 1.0, c: -1.0})
            B.write(s, up, 1.0)
            B.write(s, down, -1.0)
        blocks.append(B.done())

        slots = S                                          # the max tree, in place
        while len(slots) > 1:
            B = Block(width)
            for a, b in zip(slots[0::2], slots[1::2]):
                B.write(b, B.unit({a: 1.0, b: -1.0}), 1.0)
            slots = slots[1::2] + ([slots[-1]] if len(slots) % 2 else [])
            blocks.append(B.done())
        peak = slots[0]

        B = Block(width)                                   # step, knock out and read, in one block
        for j, c in enumerate(C):
            p, q = B.unit({c: 1.0, peak: -1.0}, 1.0), B.unit({c: 1.0, peak: -1.0})
            for unit, sign in ((p, 1.0), (q, -1.0)):
                B.write(c, unit, -big * sign)
                B.write(IDS[r], unit, j * sign)
        step_blocks.append(len(blocks))
        blocks.append(B.done())

    head = [([[1.0 if s == i else 0.0 for s in range(width)] for i in IDS], [0.0] * 3, 'log'),
            ([[1.0, 1.0, 1.0]], [0.0], 'exp')]
    return blocks, head, step_blocks


def forward(blocks, head, x):
    hidden = []
    for W_in, b, W_out in blocks:
        h = [max(0.0, sum(w * v for w, v in zip(row, x)) + bias) for row, bias in zip(W_in, b)]
        x = [v + sum(w * u for w, u in zip(row, h)) for v, row in zip(x, W_out)]
        hidden.append(h)
    for W, b, act in head:
        f = math.log if act == 'log' else math.exp
        x = [f(sum(w * v for w, v in zip(row, x)) + bias) for row, bias in zip(W, b)]
    return x, hidden


def solve(ids):
    size = max(ids) + 1
    X = [[1.0 if j == i else 0.0 for j in range(size)] for i in ids]
    counts = [sum(row[j] for row in X) for j in range(size)]
    blocks, head, step_blocks = build(len(ids), size)
    out, hidden = forward(blocks, head, counts + [0.0] * (size + 3))
    for k in step_blocks:                                  # the tie guard reads the step units
        h = hidden[k]
        if sum(h[0::2]) - sum(h[1::2]) != 1:
            raise ValueError('two IDs tie for a top-three place; the puzzle does not say how to break it')
    return round(out[0]), blocks, head


def stats(blocks, head):
    dense = sum(len(Wi) * len(Wi[0]) + len(b) + len(Wo) * len(Wo[0]) for Wi, b, Wo in blocks)
    dense += sum(len(W) * len(W[0]) + len(b) for W, b, _ in head)
    nonzero = sum(sum(1 for row in Wi for w in row if w) + sum(1 for x in b if x) +
                  sum(1 for row in Wo for w in row if w) for Wi, b, Wo in blocks)
    nonzero += sum(sum(1 for row in W for w in row if w) for W, b, _ in head)
    return len(blocks), dense, nonzero


if __name__ == '__main__':
    ids = EXAMPLE if len(sys.argv) < 2 else [int(t) for t in open(sys.argv[1]).read().split()]
    answer, blocks, head = solve(ids)
    print('answer:', answer)
    print('blocks, parameters, non-zero weights:', stats(blocks, head))
