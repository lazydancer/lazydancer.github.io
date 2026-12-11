#!/usr/bin/env python3
"""Draws posts/advent-of-code/calendar.svg: every December in lazydancer/advent-of-code.

One row per year from 2018 to 2025 and one column per puzzle day. Each solved
day is a square whose area is the number of lines of solution code in that
day's folder, so a long day is a big square and a one-liner a small one. A day
written in more than one language is split into upright strips, one per
language, each as wide as its share of the lines. The inks are the languages:

  Python  #2b2b2b     Gleam  #5e5e5e     Rust  #8c8c8c
  C       #b0b0b0     x86-64 assembly and WGSL shaders  #cbcbcb

A pale dot is a day with no folder in the repo. 2022 and 2023 have no folder
at all. 2025 has twelve slots, not twenty-five, because Advent of Code ran for
twelve days that year.

Every number comes from github.com/lazydancer/advent-of-code (branch main,
last commit 2025-12-07). "Lines" is len(text.splitlines()) of each source
file under YEAR/DAY/: *.py, *.rs, *.gleam, *.c, *.asm and *.wgsl. Inputs,
puzzle text, Cargo/Gleam manifests, tests, time.txt files and compiled
binaries are left out. So is 2018/Day 19/asmb/stars.asm, which is a
hello-world style practice program that prints stars rather than a part of
the day's solution; fib.asm beside it is the Elfcode program from the post,
hand-translated to assembly, and does count. The table below is that count,
embedded so the script runs offline.

Run `python3 aoc_calendar.py` to redraw from the table, or
`python3 aoc_calendar.py path/to/advent-of-code` to recount a local clone
first (it prints the recounted table, then draws from it).
"""
import os
import re
import sys

OUT = 'posts/advent-of-code/calendar.svg'

# (year, day): {language: lines}, counted from lazydancer/advent-of-code.
SOLVED = {
    (2018, 1): {'py': 27}, (2018, 2): {'py': 43}, (2018, 3): {'py': 48},
    (2018, 4): {'py': 46}, (2018, 5): {'py': 32}, (2018, 6): {'py': 83},
    (2018, 7): {'py': 94}, (2018, 8): {'py': 49}, (2018, 9): {'py': 19},
    (2018, 10): {'py': 51}, (2018, 11): {'py': 42}, (2018, 12): {'py': 44},
    (2018, 13): {'py': 196}, (2018, 14): {'py': 26}, (2018, 15): {'py': 156},
    (2018, 16): {'py': 148}, (2018, 17): {'py': 212}, (2018, 18): {'py': 64},
    (2018, 19): {'py': 110, 'c': 101, 'asm': 84}, (2018, 20): {'py': 33},
    (2018, 21): {'py': 60}, (2018, 22): {'py': 78}, (2018, 23): {'py': 152},
    (2018, 24): {'py': 169}, (2018, 25): {'py': 41},
    (2019, 1): {'py': 25}, (2019, 2): {'py': 59}, (2019, 3): {'rs': 47},
    (2019, 4): {'rs': 52}, (2019, 5): {'py': 100}, (2019, 6): {'py': 52},
    (2019, 7): {'py': 46}, (2019, 8): {'py': 34}, (2019, 9): {'py': 132},
    (2019, 10): {'py': 163},
    (2020, 1): {'rs': 42}, (2020, 2): {'rs': 116}, (2020, 3): {'rs': 85},
    (2020, 4): {'rs': 144}, (2020, 5): {'rs': 69}, (2020, 6): {'py': 68},
    (2020, 7): {'py': 82}, (2020, 8): {'py': 75}, (2020, 9): {'py': 50},
    (2021, 1): {'rs': 175, 'wgsl': 57}, (2021, 2): {'rs': 31}, (2021, 3): {'rs': 56},
    (2021, 4): {'rs': 50}, (2021, 5): {'rs': 40}, (2021, 6): {'rs': 44},
    (2021, 7): {'rs': 18}, (2021, 8): {'rs': 47}, (2021, 9): {'rs': 63},
    (2021, 10): {'rs': 29}, (2021, 11): {'rs': 34},
    (2024, 1): {'py': 46}, (2024, 2): {'py': 33}, (2024, 3): {'py': 61},
    (2024, 4): {'py': 68}, (2024, 5): {'py': 65}, (2024, 6): {'py': 92},
    (2024, 7): {'py': 88}, (2024, 8): {'py': 73}, (2024, 9): {'py': 81},
    (2024, 10): {'py': 37}, (2024, 11): {'py': 70}, (2024, 12): {'py': 74},
    (2024, 13): {'py': 83}, (2024, 14): {'py': 66}, (2024, 15): {'py': 232},
    (2024, 16): {'py': 93}, (2024, 17): {'py': 92}, (2024, 18): {'py': 50},
    (2024, 19): {'py': 59}, (2024, 20): {'py': 167}, (2024, 21): {'py': 150},
    (2024, 22): {'py': 49}, (2024, 23): {'py': 33}, (2024, 24): {'py': 42},
    (2024, 25): {'py': 43},
    (2025, 1): {'gleam': 86}, (2025, 2): {'gleam': 109}, (2025, 3): {'gleam': 97},
}

YEARS = range(2018, 2026)
DAYS = {2025: 12}            # puzzle days that year; 25 otherwise
EXT = {'.py': 'py', '.rs': 'rs', '.gleam': 'gleam', '.c': 'c', '.asm': 'asm', '.wgsl': 'wgsl'}
ORDER = ['py', 'gleam', 'rs', 'c', 'asm', 'wgsl']
INK = {'py': '#2b2b2b', 'gleam': '#5e5e5e', 'rs': '#8c8c8c', 'c': '#b0b0b0',
       'asm': '#cbcbcb', 'wgsl': '#cbcbcb'}
NAME = {'py': 'Python', 'gleam': 'Gleam', 'rs': 'Rust'}
SKIP = {os.path.join('2018', 'Day 19', 'asmb', 'stars.asm')}

FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"
W, H = 870, 296
X0, PITCH = 76, 28           # centre of day 1, column pitch
Y0, ROW = 50, 31             # centre of the 2018 row, row pitch
SIDE = 26                    # side of the largest day's square


def recount(root):
    solved = {}
    for year in YEARS:
        ydir = os.path.join(root, str(year))
        if not os.path.isdir(ydir):
            continue
        for day_dir in os.listdir(ydir):
            m = re.search(r'(\d+)$', day_dir)
            if not m:
                continue
            day = int(m.group(1))
            langs = {}
            for dirpath, dirnames, files in os.walk(os.path.join(ydir, day_dir)):
                dirnames[:] = [d for d in dirnames if d not in ('test', '__pycache__', 'target')]
                for f in files:
                    lang = EXT.get(os.path.splitext(f)[1])
                    path = os.path.join(dirpath, f)
                    if not lang or os.path.relpath(path, root) in SKIP:
                        continue
                    with open(path, encoding='utf-8', errors='replace') as fh:
                        langs[lang] = langs.get(lang, 0) + len(fh.read().splitlines())
            if langs:
                solved[(year, day)] = langs
    for key in sorted(solved):
        print(key, solved[key])
    return solved


def svg(solved):
    biggest = max(sum(v.values()) for v in solved.values())
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
           f'width="{W}" height="{H}">',
           f'<g font-family="{FONT}" font-size="12" font-weight="500" fill="#8c8c8c">']
    for day in (1, 12, 25):
        out.append(f'<text x="{X0 + (day - 1) * PITCH}" y="{Y0 - ROW / 2 - 6:.0f}" '
                   f'text-anchor="middle">{day}</text>')
    for r, year in enumerate(YEARS):
        y = Y0 + r * ROW
        days = [d for d in range(1, DAYS.get(year, 25) + 1) if (year, d) in solved]
        out.append(f'<text x="{X0 - 22}" y="{y + 4}" text-anchor="end" '
                   f'fill="{"#5e5e5e" if days else "#b0b0b0"}">{year}</text>')
        langs = {}
        for d in days:
            for k, v in solved[(year, d)].items():
                langs[k] = langs.get(k, 0) + v
        names = [NAME[k] for k in sorted(langs, key=lambda k: -langs[k]) if k in NAME]
        if names:
            out.append(f'<text x="{X0 + 24 * PITCH + 26}" y="{y + 4}">{", ".join(names)}</text>')
    out.append('</g>')

    out.append('<g fill="#dedede">')
    for r, year in enumerate(YEARS):
        for d in range(1, DAYS.get(year, 25) + 1):
            if (year, d) not in solved:
                out.append(f'<circle cx="{X0 + (d - 1) * PITCH}" cy="{Y0 + r * ROW}" r="1.6"/>')
    out.append('</g>')

    for r, year in enumerate(YEARS):
        for d in range(1, 26):
            langs = solved.get((year, d))
            if not langs:
                continue
            total = sum(langs.values())
            s = SIDE * (total / biggest) ** 0.5
            x, y = X0 + (d - 1) * PITCH - s / 2, Y0 + r * ROW - s / 2
            for k in sorted(langs, key=ORDER.index):
                w = s * langs[k] / total
                out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{s:.2f}" '
                           f'fill="{INK[k]}"/>')
                x += w
    out.append('</svg>')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    solved = recount(sys.argv[1]) if len(sys.argv) > 1 else SOLVED
    with open(OUT, 'w') as f:
        f.write(svg(solved))
    print('wrote', OUT)
