#!/usr/bin/env python3
"""Draws posts/arrows/xor-ticks.svg: an arrow XOR gate settling, one tick at a time.

The update rule below is a port of Arrows' src/logic/src/board.rs and block.rs:
every tick each block looks at what its four neighbours output towards it; a
plain arrow or a split turns on if any of them is on, an invert arrow turns on
if none is, and all the changes are applied together at the end of the tick.
As in board.rs, after the first tick only the blocks that a changed block
points into are looked at again. Empty blocks (erasing) are left out of the
port, since nothing here is erased. The gate is the 'xor' section of src/draft/section.py, fed by one block
on each input: an invert arrow with nothing behind it, which is always on, for
A = 1, and a plain arrow, which never turns on, for B = 0. Ticks 0 to 9 run
left to right, top row then bottom, and the board stops changing after tick 9.
Each block is a square, dark when on, marked with one chevron for an arrow, two
for an invert arrow and two facing apart for a split. The output (the far right
cell of the middle row) flicks on at ticks 4 and 5 before the second half of
the gate catches up, and is on for good at tick 9.

Run `python arrows_ticks.py` to redraw.
"""
UP, RIGHT, DOWN, LEFT = (0, -1), (1, 0), (0, 1), (-1, 0)
DIRECTIONS = [UP, RIGHT, DOWN, LEFT]                       # the order get_inputs() uses


def opposite(d):
    return (-d[0], -d[1])


def neighbour(pos, d):
    return (pos[0] + d[0], pos[1] + d[1])


# block codes from src/bridge_rust_side/src/lib.rs (python_block_to_rust)
CODES = {0: ('arrow', LEFT), 1: ('arrow', UP), 2: ('arrow', RIGHT), 3: ('arrow', DOWN),
         4: ('not', LEFT), 5: ('not', UP), 6: ('not', RIGHT), 7: ('not', DOWN),
         8: ('split', LEFT), 9: ('split', UP), 10: ('split', RIGHT), 11: ('split', DOWN)}


class Block:
    def __init__(self, kind, direction):
        self.kind, self.direction, self.active = kind, direction, False

    def output(self, d):
        """Block::output: on towards where it points; a split also backwards."""
        if d == self.direction or (self.kind == 'split' and d == opposite(self.direction)):
            return self.active
        return False

    def calc(self, inputs):
        any_on = any(inputs)
        return not any_on if self.kind == 'not' else any_on

    def influences(self):
        return [self.direction, opposite(self.direction)] if self.kind == 'split' else [self.direction]


class Board:
    def __init__(self):
        self.blocks, self.modified = {}, []

    def set(self, block, pos):
        self.blocks[pos] = block
        self.modified.append(pos)
        self.modified.extend(neighbour(pos, d) for d in DIRECTIONS)

    def get_input(self, pos, d):
        b = self.blocks.get(neighbour(pos, d))
        return b.output(opposite(d)) if b else False

    def step(self):
        """Board::step: work every change out on the old board, then apply them all."""
        modified_staged, toggle_staged = [], []
        for pos in sorted(set(self.modified)):
            if pos not in self.blocks:
                continue
            block = self.blocks[pos]
            if block.active != block.calc([self.get_input(pos, d) for d in DIRECTIONS]):
                toggle_staged.append(pos)
                modified_staged.extend(neighbour(pos, d) for d in block.influences())
        for pos in toggle_staged:
            self.blocks[pos].active = not self.blocks[pos].active
        self.modified = modified_staged
        return len(toggle_staged)


# s['xor'] in src/draft/section.py: (x, y) -> block code
XOR = {(1, 0): 2, (2, 0): 3, (0, 1): 2, (1, 1): 11, (2, 1): 6, (3, 1): 3, (1, 2): 6, (2, 2): 11,
       (3, 2): 2, (4, 2): 2, (0, 3): 2, (1, 3): 11, (2, 3): 6, (3, 3): 1, (1, 4): 2, (2, 4): 1}
INPUTS = {(-1, 1): 6, (-1, 3): 2}                          # A = 1 (lone invert arrow), B = 0 (lone arrow)

INK, MID, OFF_MARK, OFF = '#2b2b2b', '#5e5e5e', '#cbcbcb', '#efefef'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"

W, H = 870, 316
CELL, GAP = 20, 3
COLS, ROWS = 6, 5                                         # x from -1 to 4, y from 0 to 4
PANEL_W, PANEL_H = COLS * (CELL + GAP) - GAP, ROWS * (CELL + GAP) - GAP
PER_ROW = 5
MARGIN = 14
PANEL_GAP = (W - 2 * MARGIN - PER_ROW * PANEL_W) / (PER_ROW - 1)
TOP, ROW_STEP = 8, PANEL_H + 46


def run():
    board = Board()
    for pos, code in {**XOR, **INPUTS}.items():
        board.set(Block(*CODES[code]), pos)
    frames = [{p: b.active for p, b in board.blocks.items()}]
    while board.step():
        frames.append({p: b.active for p, b in board.blocks.items()})
    return board, frames


def chevron(cx, cy, d, back=0.0, size=4.0):
    """A chevron pointing along d, its tip `back` px behind the cell centre plus `size`."""
    px, py = -d[1], d[0]                                   # perpendicular
    tx, ty = cx + d[0] * (size - back), cy + d[1] * (size - back)
    bx, by = tx - d[0] * size, ty - d[1] * size
    return f'M{bx + px * size:.1f} {by + py * size:.1f}L{tx:.1f} {ty:.1f}L{bx - px * size:.1f} {by - py * size:.1f}'


def marks(block, cx, cy):
    d = block.direction
    if block.kind == 'arrow':
        return chevron(cx, cy, d, back=2)
    if block.kind == 'not':
        return chevron(cx, cy, d, back=0) + chevron(cx, cy, d, back=4.5)
    return chevron(cx, cy, d, back=-2.5, size=3.5) + chevron(cx, cy, opposite(d), back=-2.5, size=3.5)


def main():
    board, frames = run()
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']

    for t, frame in enumerate(frames):
        left = MARGIN + (t % PER_ROW) * (PANEL_W + PANEL_GAP)
        top = TOP + (t // PER_ROW) * ROW_STEP
        on_d, off_d = [], []
        for (x, y), active in sorted(frame.items()):
            cx0, cy0 = left + (x + 1) * (CELL + GAP), top + y * (CELL + GAP)
            out.append(f'<rect x="{cx0:.1f}" y="{cy0}" width="{CELL}" height="{CELL}" rx="2" '
                       f'fill="{INK if active else OFF}"/>')
            (on_d if active else off_d).append(marks(board.blocks[(x, y)], cx0 + CELL / 2, cy0 + CELL / 2))
        if off_d:
            out.append(f'<path stroke="{OFF_MARK}" stroke-width="1.5" d="{"".join(off_d)}"/>')
        if on_d:
            out.append(f'<path stroke="#ffffff" stroke-width="1.5" d="{"".join(on_d)}"/>')
        out.append(f'<text x="{left + PANEL_W / 2:.1f}" y="{top + PANEL_H + 26}" text-anchor="middle" '
                   f'font-family="{FONT}" font-size="12" font-weight="500" fill="{MID}">tick {t}</text>')

    with open('posts/arrows/xor-ticks.svg', 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    output = ''.join('1' if fr[(4, 2)] else '0' for fr in frames)
    print(f'posts/arrows/xor-ticks.svg: {len(frames)} frames, output by tick {output}')


if __name__ == '__main__':
    main()
