#!/usr/bin/env python3
"""Draws posts/advent-of-code-2024/stopwatches.svg: 2024's 25 days as 25 stopwatches.

Each dial is one day, read like the minute register on a stopwatch: one turn
is 60 minutes, clockwise from twelve. The solve time is drawn as a spiral that
steps inward a little with every lap, so a day that took over an hour winds
round more than once. Part 1 is the dark stretch, part 2 carries on from where
it stopped in a lighter grey, and the hand points at where the clock stopped.
Days 1 to 13 are the top row and 14 to 25 the bottom.

Every time comes from the time.txt files in James's repo
github.com/lazydancer/advent-of-code, folder 2024/DD/time.txt, copied below
as they are. Each file is a total line, then "Part 1" and "Part 2" lines.
The parts are separate durations, not split times: on 17 of the 19 days that
have all three lines, part 1 plus part 2 equals the total to within ten
seconds. Where the files are irregular:
  - Days 1 and 2 have only a total, so those spirals are one mid grey, unsplit.
  - Day 8 says total 27:18 but part 1 29:00 and part 2 8:18, which cannot all
    be right, so it is drawn like days 1 and 2: the total only, unsplit,
    rather than guessing which number is wrong.
  - Day 9 labels both lines "Part 1"; the second is read as part 2.
  - Day 16 marks part 2 "(incomplete)" and rounds the total to 2:00:00. The
    two parts are drawn as given and the spiral ends in an open ring instead
    of a hand, since the clock stopped before the answer.
  - Days 24 and 25 have only a part 1 time (25 has only one puzzle).
  - Days 21 and 22 have no time.txt, so their dials are dashed and empty.
The two labels are the fastest and slowest timed totals: day 1 and day 15.

Run `python3 aoc2024_stopwatches.py` to redraw.
"""
import math
import re

OUT = 'posts/advent-of-code-2024/stopwatches.svg'

# 2024/DD/time.txt, verbatim (newlines as written in each file)
TIMES = {
    1: '00:13:12',
    2: '00:19:18',
    3: '00:22:16\nPart 1: 00:07:13\nPart 2: 00:15:02',
    4: '00:48:48\nPart 1 00:42:46\nPart 2 00:06:02',
    5: '00:39:54\nPart 1 00:23:26\nPart 2 00:16:28',
    6: '01:17:15\nPart 1 01:09:00\nPart 2 00:08:15',
    7: '00:22:50\nPart 1 00:19:45\nPart 2 00:03:04',
    8: '00:27:18\nPart 1: 00:29:00\nPart 2: 00:08:18',
    9: '00:54:07\nPart 1: 00:27:58\nPart 1: 00:26:08\n',
    10: '00:28:58\nPart 1: 00:26:17\nPart 2: 00:02:31',
    11: '01:46:47\nPart 1: 00:20:47\nPart 2: 01:26:00',
    12: '01:28:42\nPart 1: 00:34:27\nPart 2: 00:54:15',
    13: '01:19:22\nPart 1: 00:32:07\nPart 2: 00:47:15',
    14: '01:17:21\nPart 1: 00:30:55\nPart 2: 00:46:26',
    15: '02:13:05\nPart 1: 00:47:49\nPart 2: 01:25:16',
    16: '02:00:00\nPart 1: 1:06:32\nPart 2: 0:54:56 (incomplete)',
    17: '01:23:45\nPart 1: 00:37:02\nPart 2: 00:46:43',
    18: '00:33:10\nPart 1: 00:22:31\nPart 2: 00:10:38',
    19: '00:54:16\nPart 1: 00:47:01\nPart 2: 00:07:15',
    20: '01:14:07\nPart 1: 00:33:03\nPart 2: 00:41:03',
    23: '00:16:59\nPart 1: 00:12:47\nPart 2: 00:04:12',
    24: '\nPart 1: 00:25:36',
    25: '\nPart 1: 00:20:03',
}

FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"
W, H = 870, 240
COLS = 13            # days 1-13 on top, 14-25 below
PITCH = 66           # dial spacing
R = 24               # first lap radius
LAP = 5              # inward step per 60 minutes
ROW_Y = (64, 170)


def secs(hms):
    h, m, s = (int(x) for x in hms.split(':'))
    return h * 3600 + m * 60 + s


def parse(text):
    """Returns (total, [part seconds], part-2-incomplete) from a time.txt."""
    lines = text.split('\n')
    total = secs(lines[0]) if lines[0].strip() else None
    parts = [secs(m) for m in re.findall(r'Part \d:? (\d+:\d\d:\d\d)', text)]
    return total, parts, 'incomplete' in text


def segments(day):
    """[(start_s, end_s, ink)] for one day, after the fixes in the docstring."""
    total, parts, _ = parse(TIMES[day])
    if not parts or day == 8:                  # day 8's parts contradict its total: draw the total only
        return [(0, total, '#8c8c8c')]
    out, t = [], 0
    for p, ink in zip(parts, ('#2b2b2b', '#b0b0b0')):
        out.append((t, t + p, ink))
        t += p
    return out


def point(cx, cy, t):
    """Where t seconds sits on the spiral: clockwise from twelve, inward each lap."""
    a = 2 * math.pi * t / 3600
    r = R - LAP * t / 3600
    return cx + r * math.sin(a), cy - r * math.cos(a)


def spiral(cx, cy, t0, t1):
    n = max(2, int((t1 - t0) / 30))
    pts = [point(cx, cy, t0 + (t1 - t0) * i / n) for i in range(n + 1)]
    return 'M' + ' '.join(f'{x:.1f} {y:.1f}' for x, y in pts)


def centre(day):
    row = 0 if day <= COLS else 1
    col = day - 1 - row * COLS
    n = COLS if row == 0 else 25 - COLS
    x0 = W / 2 - (n - 1) * PITCH / 2
    return x0 + col * PITCH, ROW_Y[row]


def label(x, y, s, ink='#5e5e5e'):
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" fill="{ink}" '
            f'stroke="none" font-size="12" font-weight="600">{s}</text>')


def fmt(t):
    h, m, s = t // 3600, t % 3600 // 60, t % 60
    return f'{h}:{m:02}:{s:02}' if h else f'{m}:{s:02}'


def main():
    body = []
    totals = {}
    for day in range(1, 26):
        cx, cy = centre(day)
        # the dial: a pale face ring and twelve five-minute ticks
        body.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{R + 5}" stroke="#dedede" stroke-width="1"'
                    + (' stroke-dasharray="2 3"' if day not in TIMES else '') + '/>')
        if day not in TIMES:
            continue
        ticks = []
        for k in range(12):
            a = 2 * math.pi * k / 12
            r0 = R + 5 - (4 if k % 3 == 0 else 2)
            ticks.append(f'M{cx + r0 * math.sin(a):.1f} {cy - r0 * math.cos(a):.1f}'
                         f'L{cx + (R + 5) * math.sin(a):.1f} {cy - (R + 5) * math.cos(a):.1f}')
        body.append(f'<path stroke="#cbcbcb" stroke-width="1" d="{"".join(ticks)}"/>')

        segs = segments(day)
        for t0, t1, ink in segs:
            body.append(f'<path stroke="{ink}" stroke-width="3.5" d="{spiral(cx, cy, t0, t1)}"/>')
        end = segs[-1][1]
        ex, ey = point(cx, cy, end)
        if parse(TIMES[day])[2]:
            body.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="3" fill="white" stroke="#2b2b2b" stroke-width="1.2"/>')
        else:
            body.append(f'<path stroke="#2b2b2b" stroke-width="1.2" d="M{cx:.1f} {cy:.1f}L{ex:.1f} {ey:.1f}"/>')
        body.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.8" fill="#2b2b2b" stroke="none"/>')
        if len(segs) > 1 or parse(TIMES[day])[0]:
            totals[day] = end

    full = {d: t for d, t in totals.items() if d not in (24, 25)}
    fast = min(full, key=full.get)
    slow = max(full, key=full.get)
    for day in (fast, slow):
        cx, cy = centre(day)
        body.append(label(cx, cy + R + 20, fmt(full[day])))
    a, b = centre(21), centre(22)
    body.append(label((a[0] + b[0]) / 2, a[1] + R + 20, 'no time', '#8c8c8c'))

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'fill="none" stroke-linecap="butt" stroke-linejoin="round" font-family="{FONT}">'
           + ''.join(body) + '</svg>\n')
    with open(OUT, 'w') as f:
        f.write(svg)
    print(OUT, len(svg), 'bytes', 'fastest day', fast, 'slowest day', slow)


if __name__ == '__main__':
    main()
