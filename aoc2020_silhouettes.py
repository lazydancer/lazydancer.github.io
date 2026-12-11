#!/usr/bin/env python3
"""Draws posts/advent-of-code-2020/silhouettes.svg: the nine 2020 solutions as code silhouettes.

Each column is one day's source file from the advent-of-code repo, drawn line by
line from the top: one thin bar per source line, starting at the line's indent
and as long as the line, with blank lines left as gaps. Days 1-5 are Rust
(2020/day_0N/src/main.rs) and days 6-9 are Python (2020/day_0N/main.py), which is
where the year stopped. Code is mid grey and comments (// and /* */ in Rust, # in
Python, including the commented-out first draft at the top of day 6) are pale.
Every { and } outside strings and comments gets a dark dot at its position, so
Rust's opening braces at line ends and its staircases of closing braces show up,
and the Python columns have none.

Every shape comes from the source text: the line count, each line's indent and
length, and the character positions of the braces. Tabs (the Python files are
tab-indented) are expanded to 4 columns, the same width as a Rust indent level.
One character is drawn 0.74px wide and one line 2px tall. No puzzle input is read.

Run `python3 aoc2020_silhouettes.py path/to/advent-of-code` to redraw, where the
path is a checkout of github.com/lazydancer/advent-of-code.
"""
import os
import sys

OUT = 'posts/advent-of-code-2020/silhouettes.svg'

DAYS = [(d, 'rust', f'2020/day_0{d}/src/main.rs') for d in range(1, 6)] + \
       [(d, 'python', f'2020/day_0{d}/main.py') for d in range(6, 10)]

W = 870
MARGIN = 14
SWITCH_GAP = 22         # extra space between day 5 and day 6
CW = 0.74               # px per character
PITCH = 2.0             # px per source line
BAR = 1.4               # bar thickness
TOP = 58                # y of the first source line

INK, MID, CODE, PALE, RULE = '#2b2b2b', '#8c8c8c', '#8c8c8c', '#cbcbcb', '#dedede'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def scan(text, lang):
    """Split each line into (start, end, kind) runs, kind 'code' or 'comment',
    and list the columns of braces in code. Strings are tracked so that braces
    in format strings and a # inside quotes are not counted."""
    out = []
    in_block = False
    for raw in text.expandtabs(4).rstrip('\n').split('\n'):
        line = raw.rstrip()
        kinds = []
        braces = []
        quote = None
        i = 0
        while i < len(line):
            c = line[i]
            if in_block:
                kinds.append('comment')
                if line.startswith('*/', i):
                    kinds.append('comment')
                    in_block = False
                    i += 2
                    continue
            elif quote:
                kinds.append('code')
                if c == '\\':
                    kinds.append('code')
                    i += 2
                    continue
                if c == quote:
                    quote = None
            elif lang == 'rust' and line.startswith('/*', i):
                in_block = True
                kinds += ['comment', 'comment']
                i += 2
                continue
            elif (lang == 'rust' and line.startswith('//', i)) or (lang == 'python' and c == '#'):
                kinds += ['comment'] * (len(line) - i)
                break
            else:
                kinds.append('code')
                if c == '"' or (lang == 'python' and c == "'"):
                    quote = c
                elif c in '{}':
                    braces.append(i)
            i += 1
        kinds = kinds[:len(line)]
        # runs of one kind, from the first non-space character
        runs = []
        start = len(line) - len(line.lstrip())
        for j in range(start + 1, len(line) + 1):
            if j == len(line) or kinds[j] != kinds[start]:
                runs.append((start, j, kinds[start]))
                start = j
        out.append((runs, braces, not line.strip()))
    return out


def fmt(v):
    s = f'{v:.2f}'.rstrip('0').rstrip('.')
    return s if s != '-0' else '0'


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    repo = sys.argv[1]

    files = []
    for day, lang, path in DAYS:
        with open(os.path.join(repo, path)) as f:
            lines = scan(f.read(), lang)
        while lines and lines[-1][2]:
            lines.pop()
        while lines and lines[0][2]:
            lines.pop(0)
        files.append((day, lang, lines))

    pitch_x = (W - 2 * MARGIN - SWITCH_GAP) / 9
    xs = [MARGIN + i * pitch_x + (SWITCH_GAP if i >= 5 else 0) for i in range(9)]
    longest = max(len(f[2]) for f in files)
    H = round(TOP + longest * PITCH + 12)

    paths = {'code': [], 'comment': []}
    dots = []
    for (day, lang, lines), x0 in zip(files, xs):
        for n, (runs, braces, _) in enumerate(lines):
            y = TOP + n * PITCH
            for a, b, kind in runs:
                paths[kind].append(f'M{fmt(x0 + a * CW)} {fmt(y)}h{fmt((b - a) * CW)}')
            for col in braces:
                dots.append((x0 + (col + 0.5) * CW, y))

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">']
    # language headers over their columns
    for name, a, b in (('Rust', xs[0], xs[4] + pitch_x - 10), ('Python', xs[5], xs[8] + pitch_x - 10)):
        svg.append(f'<path stroke="{RULE}" stroke-width="1" d="M{fmt(a)} 26.5H{fmt(b)}"/>')
        svg.append(f'<text x="{fmt(a)}" y="18" font-family="{FONT}" font-size="12" font-weight="600" fill="{INK}">{name}</text>')
    for (day, lang, lines), x0 in zip(files, xs):
        svg.append(f'<text x="{fmt(x0)}" y="45" font-family="{FONT}" font-size="11" font-weight="500" fill="{MID}">{day}</text>')
    svg.append(f'<path stroke="{PALE}" stroke-width="{BAR}" d="{"".join(paths["comment"])}"/>')
    svg.append(f'<path stroke="{CODE}" stroke-width="{BAR}" d="{"".join(paths["code"])}"/>')
    svg.append(f'<g fill="{INK}">' + ''.join(
        f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="1.05"/>' for x, y in dots) + '</g>')
    svg.append('</svg>')

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        f.write(''.join(svg) + '\n')
    print(f'wrote {OUT} ({W}x{H}), {sum(len(f[2]) for f in files)} lines, {len(dots)} braces')


if __name__ == '__main__':
    main()
