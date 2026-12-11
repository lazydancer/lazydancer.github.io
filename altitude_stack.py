#!/usr/bin/env python3
"""Draws posts/altitude/stack.svg: Altitude's Redux loop inside its Electron window.

Everything is read from the Altitude source:
  - React: one dot per file in src/containers (filled, each one calls connect)
    and src/components (rings, plain components that dispatch nothing).
  - actions: one dot per action type. The types come from the action creators
    in src/actions/index.js plus any {type: '...'} dispatched inline.
  - reducers: one node per reducer named in combineReducers in
    src/reducers/index.js, with a line from each action type its switch has a
    case for.
  - store: the one createStore in src/index.js, fed by all reducers, and a
    line back round to the components.
A line from a container to an action means its mapDispatchToProps dispatches
that action. Containers are put in whatever order crosses the fewest lines.
The frame is the BrowserWindow that public/electron.js opens.

    python altitude_stack.py path/to/altitude
"""
import itertools
import os
import re
import sys

OUT = 'posts/altitude/stack.svg'
W, H = 870, 308
X = {'react': 150, 'actions': 360, 'reducers': 560, 'store': 730}
COL_TOP = 108                                # first dot of each column
STEP, GROUP_GAP = 13, 9
LOOP_Y = 282                                 # the return line along the bottom
INK, MID, PALE, LIGHT, LINE, FRAME = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#cbcbcb', '#dedede'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def read(root, path):
    with open(os.path.join(root, path), encoding='utf-8') as f:
        return f.read()


def js_files(root, folder):
    names = sorted(n[:-3] for n in os.listdir(os.path.join(root, folder))
                   if n.endswith('.js') and not n.endswith('.spec.js'))
    return {n: read(root, f'{folder}/{n}.js') for n in names}


def load(root):
    creators = dict(re.findall(r"export const (\w+) = .*?type: '(\w+)'", read(root, 'src/actions/index.js'), re.S))
    combined = re.search(r'combineReducers\(\{(.*?)\}\)', read(root, 'src/reducers/index.js'), re.S).group(1)
    reducers = {}                            # reducer -> action types it handles, in case order
    for name in re.findall(r'\w+', combined):
        reducers[name] = re.findall(r"case '(\w+)'", read(root, f'src/reducers/{name}.js'))
    containers = js_files(root, 'src/containers')
    components = js_files(root, 'src/components')
    dispatches = {}                          # container -> action types it dispatches
    for name, src in containers.items():
        assert 'connect(' in src, name
        types = {creators[c] for c in re.findall(r'dispatch\((\w+)\(', src) if c in creators}
        types |= set(re.findall(r"dispatch\(\{\s*type:\s*'(\w+)'", src))
        dispatches[name] = types
    plain = [n for n, src in components.items() if 'dispatch' not in src and 'connect(' not in src]
    assert read(root, 'src/index.js').count('createStore(') == 1
    assert 'new BrowserWindow(' in read(root, 'public/electron.js')
    return reducers, dispatches, plain


def main(root):
    reducers, dispatches, plain = load(root)
    actions = [t for ts in reducers.values() for t in ts]          # grouped by the reducer that handles them
    assert set(actions) == set().union(*dispatches.values()), 'every action dispatched and handled'

    ay, ry, y = {}, {}, COL_TOP
    for r, ts in reducers.items():
        start = y
        for t in ts:
            ay[t] = y
            y += STEP
        ry[r] = (start + y - STEP) / 2
        y += GROUP_GAP
    store_y = sum(ry.values()) / len(ry)

    def place(order):
        return {c: COL_TOP + i * STEP for i, c in enumerate(order)}

    def crossings(order):
        cy = place(order)
        edges = [(cy[c], ay[t]) for c in order for t in dispatches[c]]
        return sum((a[0] - b[0]) * (a[1] - b[1]) < 0 for i, a in enumerate(edges) for b in edges[i + 1:])

    # 8! orders is small enough to try them all
    best = min(itertools.permutations(dispatches), key=crossings)
    cy = place(best)
    py = {p: COL_TOP + (len(best) + i) * STEP + GROUP_GAP for i, p in enumerate(plain)}
    react_bottom = max(py.values())

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']
    # the Electron window
    out.append(f'<rect x="8" y="8" width="{W - 16}" height="{H - 16}" rx="6" stroke="{LIGHT}" stroke-width="1.2"/>')
    out.append(f'<path stroke="{FRAME}" stroke-width="1.2" d="M8.6 34H{W - 8.6}"/>')

    def curve(x0, y0, x1, y1):
        m = (x0 + x1) / 2
        return f'M{x0:.1f} {y0:.1f}C{m:.1f} {y0:.1f} {m:.1f} {y1:.1f} {x1:.1f} {y1:.1f}'

    links = [curve(X['react'], cy[c], X['actions'], ay[t]) for c in best for t in sorted(dispatches[c])]
    links += [curve(X['actions'], ay[t], X['reducers'], ry[r]) for r, ts in reducers.items() for t in ts]
    links += [curve(X['reducers'], ry[r], X['store'], store_y) for r in reducers]
    out.append(f'<path stroke="{LINE}" stroke-width="0.9" d="{"".join(links)}"/>')

    # the loop back: store down, along the bottom, and up into the components
    sx, rx, rad = X['store'], X['react'], 14
    back = (f'M{sx + 9} {store_y:.1f}H{sx + 40 - rad}Q{sx + 40} {store_y:.1f} {sx + 40} {store_y + rad:.1f}'
            f'V{LOOP_Y - rad}Q{sx + 40} {LOOP_Y} {sx + 40 - rad} {LOOP_Y}'
            f'H{rx - 40 + rad}Q{rx - 40} {LOOP_Y} {rx - 40} {LOOP_Y - rad}'
            f'V{COL_TOP + rad}Q{rx - 40} {COL_TOP} {rx - 40 + rad} {COL_TOP}H{rx - 10}')
    out.append(f'<path stroke="{PALE}" stroke-width="1.4" d="{back}"/>')
    out.append(f'<path stroke="{PALE}" stroke-width="1.4" d="M{rx - 16} {COL_TOP - 4}L{rx - 10} {COL_TOP}L{rx - 16} {COL_TOP + 4}"/>')

    for c in best:
        out.append(f'<circle cx="{rx}" cy="{cy[c]}" r="3.6" fill="{INK}"/>')
    for p in plain:
        out.append(f'<circle cx="{rx}" cy="{py[p]}" r="3" fill="#fff" stroke="{PALE}" stroke-width="1.2"/>')
    for t in actions:
        out.append(f'<circle cx="{X["actions"]}" cy="{ay[t]}" r="3.6" fill="{MID}"/>')
    for r in reducers:
        out.append(f'<circle cx="{X["reducers"]}" cy="{ry[r]:.1f}" r="6.5" fill="{INK}"/>')
    out.append(f'<circle cx="{sx}" cy="{store_y:.1f}" r="9" fill="{INK}"/>')

    def label(text, x, y, anchor='middle', size=11, weight=500, ink=MID):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    label('Electron', 22, 25.5, 'start', 12, 600, MID)
    label('React', rx, 66, size=13, weight=600, ink=INK)
    label('Redux', (X['actions'] + sx) / 2, 66, size=13, weight=600, ink=INK)
    out.append(f'<path stroke="{LINE}" stroke-width="1" d="M{X["actions"] - 30} 74H{sx + 30}"/>')
    label(f'{len(best) + len(plain)} components', rx, 89)
    label(f'{len(actions)} actions', X['actions'], 89)
    label(f'{len(reducers)} reducers', X['reducers'], 89)
    label('store', sx, 89)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {len(best)} containers + {len(plain)} components, {len(actions)} actions, '
          f'reducers {list(reducers)}, {sum(map(len, dispatches.values()))} dispatch lines, '
          f'{crossings(best)} crossings; react bottom {react_bottom}')
    for c in best:
        print(f'  {c}: {sorted(dispatches[c])}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
