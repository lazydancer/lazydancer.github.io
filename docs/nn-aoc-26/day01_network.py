#!/usr/bin/env python3
"""Advent of Code 2026, day 1, part 1, solved by a neural network with hand-set weights.

Puzzle: count how often each container ID appears, take the three most
frequent IDs, and multiply them.

The rule for this challenge: the answer has to come out of a network's forward
pass. Ordinary code only parses the numbers and runs the layers. Every layer is
a standard one (one-hot embedding, sum pooling, linear, ReLU, log, exp) and no
weight is learned. Comparisons are built from ReLU alone:

    max(a, b) = b + relu(a - b)
    step(x)   = relu(x + 1) - relu(x)    1 when x >= 0, else 0, for whole numbers

The network, layer by layer:
    1. one-hot embed each ID into a vector of size V (the largest ID + 1)
    2. sum-pool over the list: a histogram of counts per ID
    3. three times: max-reduce the histogram (a tree of ReLU max units), take
       step(count - max) as a one-hot "winner", read its ID with a linear layer
       whose weights are 0, 1, 2, ... V-1, then subtract BIG * winner so the
       next round can't pick it again
    4. log each of the three IDs, sum them with a linear layer, then exp

Usage: python3 day01_network.py [input.txt]    (no file: runs the puzzle's example)
"""
import math
import sys

EXAMPLE = [57, 57, 55, 57, 76, 78, 57, 45, 43, 78, 43, 76, 43, 78, 57, 45, 57, 76, 43, 43, 76]
EXAMPLE_ANSWER = 186276


def relu(v):
    return [max(0.0, x) for x in v]


def linear(weights, bias, v):
    """y = W v + b, with W given as a list of rows."""
    return [sum(w * x for w, x in zip(row, v)) + b for row, b in zip(weights, bias)]


def one_hot(ids, size):
    """Embedding layer: each ID becomes a row with a single 1."""
    return [[1.0 if j == i else 0.0 for j in range(size)] for i in ids]


def sum_pool(rows):
    return [sum(col) for col in zip(*rows)]


def max_reduce(v):
    """A tree of ReLU max units: max(a, b) = b + relu(a - b), halving each level."""
    while len(v) > 1:
        if len(v) % 2:
            v = v + [v[-1]]
        a, b = v[0::2], v[1::2]
        v = [y + r for y, r in zip(b, relu([x - y for x, y in zip(a, b)]))]
    return v[0]


def step(v):
    """1 where x >= 0, else 0, for whole-number inputs, from two ReLUs."""
    return [p - q for p, q in zip(relu([x + 1 for x in v]), relu(v))]


def network(ids):
    size = max(ids) + 1
    big = len(ids) + 1                                      # more than any count
    read_id = [[float(j) for j in range(size)]]             # linear layer: one-hot -> ID value

    counts = sum_pool(one_hot(ids, size))                   # layers 1-2: the histogram
    top = []
    for _ in range(3):                                      # layer 3, three rounds
        peak = max_reduce(counts)
        winner = step([c - peak for c in counts])
        if sum(winner) != 1:
            raise ValueError('two IDs tie for a top-three place; the puzzle does not say how to break it')
        top.append(linear(read_id, [0.0], winner)[0])
        counts = [c - big * w for c, w in zip(counts, winner)]

    logs = [math.log(x) for x in top]                       # layer 4: multiply as a sum of logs
    total = linear([[1.0, 1.0, 1.0]], [0.0], logs)[0]
    return top, math.exp(total)


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            ids = [int(tok) for tok in f.read().split()]
    else:
        ids = EXAMPLE
    top, product = network(ids)
    answer = round(product)
    print(f'top three IDs: {[int(t) for t in top]}, answer: {answer}')
    if product > 2 ** 53:
        print('warning: the product is past exact float range; check it with integer maths')
    if ids is EXAMPLE:
        assert answer == EXAMPLE_ANSWER, answer
        print(f'matches the example answer {EXAMPLE_ANSWER}')


if __name__ == '__main__':
    main()
