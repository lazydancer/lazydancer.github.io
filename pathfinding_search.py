#!/usr/bin/env python3
"""Draws posts/pathfinding/search.svg: four searches over the same board, side by side.

Each panel is the 30 x 30 board from lazydancer/path-finding's pathfinding.py:
a bracket-shaped wall open towards the start, with the start at (1, 15) on the
left and the end at (29, 15) on the right. The panels show where breadth-first,
depth-first, best-first and A* had got to when each one found the end. Pale
cells are untouched, slightly darker ones are still waiting in the queue,
mid grey ones were taken off the queue and expanded, the grey bar is the wall,
and the dark line is the path each search returned, from the start square to
the end square. The number under each panel is how many cells that search
expanded before it stopped.

The searches are ports of the classes in the repo's solvers.py (BreathFirst,
DepthFirst, BestFirst and AStar), kept step for step with the original,
including its quirks:
  - breadth-first marks a cell visited when it is queued and stops as soon as
    the end turns up as a neighbour;
  - the others stop when the end is a neighbour of the cell being expanded;
  - depth-first and best-first shuffle each cell's neighbours with Python's
    random module, so their panels depend on the seed (SEED below, stated
    here because it is the one made-up input);
  - A* charges 1.3 per step against the Manhattan-distance heuristic, as the
    repo does, rather than the move_cost in the post's code.
Only numpy is dropped: the board state is rebuilt the way _updateState draws it.

The board, the wall and the step rules are the repo's own; the counts are what
these ports produce on it with SEED. Run `python pathfinding_search.py` to
redraw.
"""
import random

OUT = 'posts/pathfinding/search.svg'
SEED = 1

# pathfinding.py, __main__
SIZE = (30, 30)
WALLS = [(10, 10), (11, 10), (12, 10), (13, 10), (14, 10), (15, 10), (16, 10), (17, 10),
         (17, 11), (17, 12), (17, 13), (17, 14), (17, 15), (17, 16), (17, 17), (17, 18),
         (17, 19), (17, 20), (16, 20), (15, 20), (14, 20), (13, 20), (12, 20), (11, 20),
         (10, 20)]
START = (1, 15)
END = (29, 15)
WALLSET = set(WALLS)


def in_bounds(p):
    return 0 <= p[0] < SIZE[0] and 0 <= p[1] < SIZE[1]


def neighbours(p, visited, shuffle):
    """solvers.py _add_neighbours: right, up, left, down, filtered, maybe shuffled."""
    x, y = p
    out = [q for q in [(x + 1, y), (x, y - 1), (x - 1, y), (x, y + 1)]
           if in_bounds(q) and q not in visited and q not in WALLSET]
    if shuffle:
        random.shuffle(out)
    return out


def manhattan(p):
    return abs(END[0] - p[0]) + abs(END[1] - p[1])


def breadth_first():
    """solvers.py BreathFirst._calculation, looped until solution_path is set."""
    visited, expanded = set(), set()
    queue, next_queue, path = [(START, [START])], [], []
    while not path:
        if not queue:
            queue, next_queue = next_queue, []
        vertex, vpath = queue.pop(0)
        visited.add(vertex)
        expanded.add(vertex)
        for node in neighbours(vertex, visited, False):
            if node == END:
                path = vpath + [END]
            else:
                visited.add(node)
                next_queue.append((node, vpath + [node]))
    return expanded, {v for v, _ in queue + next_queue}, path


def stack_search(key, shuffle, step):
    """DepthFirst / BestFirst / AStar._calculation: pop, expand, stop at the end.

    key orders the stack (None keeps it as a plain stack); step is the cost
    added per move for A*, None for the searches that carry no cost.
    """
    visited = set()
    stack = [(START, [START], 0)]
    path = []
    while not path:
        if key:
            stack = sorted(stack, key=key, reverse=True)
        vertex, vpath, weight = stack.pop()
        if vertex in visited:
            continue
        visited.add(vertex)
        for node in neighbours(vertex, visited, shuffle):
            if node == END:
                path = vpath + [END]  # the repo keeps vpath; the end is added for the drawing
            else:
                stack.append((node, vpath + [node], weight + (step or 0)))
    return visited, {s[0] for s in stack} - visited, path


def run():
    random.seed(SEED)
    return [
        ('Breadth-first', breadth_first()),
        ('Depth-first', stack_search(None, True, None)),
        ('Best-first', stack_search(lambda s: manhattan(s[0]), True, None)),
        ('A*', stack_search(lambda s: s[2] + manhattan(s[0]), False, 1.3)),
    ]


# drawing
INK = {'empty': '#efefef', 'queued': '#dedede', 'expanded': '#b0b0b0',
       'wall': '#8c8c8c', 'path': '#2b2b2b'}
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"
PITCH = 6.5          # px per cell
CELL = 10            # cell pitch in the scaled path units
SQ = 8               # drawn square in path units, leaving a gap
PATH_W = 4           # path line width in path units
GAP = (870 - 4 * SIZE[0] * PITCH) / 3
TOP = 8
LABEL_Y = TOP + SIZE[1] * PITCH + 21
HEIGHT = 240


def cells_path(cells):
    """One path of small squares, each a relative move from the last one's corner."""
    d, cx, cy = [], 0, 0
    for x, y in sorted(cells, key=lambda c: (c[1], c[0])):
        nx, ny = x * CELL, y * CELL
        d.append(f'm{nx - cx} {ny - cy}' if d else f'M{nx} {ny}')
        d.append(f'h{SQ}v{SQ}h-{SQ}z')
        cx, cy = nx, ny
    return ''.join(d)


def line(cells):
    """An unbroken line through the cells' centres, in order."""
    c = SQ / 2
    return 'M' + 'L'.join(f'{x * CELL + c} {y * CELL + c}' for x, y in cells)


def panel(i, name, result):
    expanded, queued, path = result
    every = {(x, y) for x in range(SIZE[0]) for y in range(SIZE[1])}
    pathset = set(path)
    layers = [
        ('empty', every - expanded - queued - pathset - WALLSET),
        ('queued', queued - pathset - WALLSET),
        ('expanded', (expanded | pathset) - {START, END}),
        ('path', {START, END}),
    ]
    x0 = round(i * (SIZE[0] * PITCH + GAP), 2)
    out = [f'<g transform="translate({x0} {TOP}) scale({PITCH / CELL})">']
    for tone, cells in layers:
        if cells:
            out.append(f'<path fill="{INK[tone]}" d="{cells_path(cells)}"/>')
    out.append(f'<path fill="none" stroke="{INK["wall"]}" stroke-width="{SQ}" '
               f'stroke-linecap="square" d="{line(WALLS)}"/>')
    out.append(f'<path fill="none" stroke="{INK["path"]}" stroke-width="{PATH_W}" '
               f'stroke-linejoin="round" stroke-linecap="round" d="{line(path)}"/>')
    out.append('</g>')
    right = round(x0 + SIZE[0] * PITCH - (CELL - SQ) * PITCH / CELL, 2)
    common = f'font-family="{FONT}" font-size="12" y="{LABEL_Y}"'
    out.append(f'<text x="{x0}" {common} font-weight="600" fill="#2b2b2b">{name}</text>')
    out.append(f'<text x="{right}" {common} font-weight="500" fill="#8c8c8c" '
               f'text-anchor="end">{len(expanded)} cells</text>')
    return ''.join(out)


def main():
    results = run()
    for name, (expanded, queued, path) in results:
        print(f'{name:14} expanded {len(expanded):4}  queued {len(queued):3}  path {len(path) - 1} moves')
    body = ''.join(panel(i, n, r) for i, (n, r) in enumerate(results))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 870 {HEIGHT}" '
           f'width="870" height="{HEIGHT}">{body}</svg>\n')
    with open(OUT, 'w') as f:
        f.write(svg)
    print(f'wrote {OUT}, {len(svg)} bytes, 870x{HEIGHT}')


if __name__ == '__main__':
    main()
