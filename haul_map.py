#!/usr/bin/env python3
"""Draws posts/haul/route-map.svg: the Jita to Amarr trip, two ways.

The map covers the 15 regions haul plans across, seen from above. Systems are
dots (filled for high-sec, rings for low-sec) joined by their stargates, and
the ink pales with distance from the two routes so the map fades into the page.
The quick route cuts through low-sec at Ahbazon; the safe one stays in
high-sec the whole way. Both are found here by fewest jumps, the same way the
in-game autopilot does it.

It reads the EVE static data CSVs that haul's backend uses
(mapDenormalize.csv and mapJumps.csv):

    python haul_map.py path/to/haul/backend/data
"""
import collections
import csv
import math
import sys

OUT = 'posts/haul/route-map.svg'
W, H = 870, 400
PAD = 70                                     # space round the routes, in px
REGIONS = {
    10000002, 10000016, 10000030, 10000033, 10000032, 10000042, 10000064, 10000037,
    10000043, 10000036, 10000052, 10000067, 10000068, 10000001, 10000020,
}
TONES = ['#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#cbcbcb', '#dedede']
REACH = [30, 70, 120]                        # px from a route at which the ink steps paler
EDGE = [50, 20]                              # px from the frame edge at which it steps paler again
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def load(data):
    systems, gate_system = {}, {}
    with open(f'{data}/mapDenormalize.csv', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if row['groupID'] == '5' and int(row['regionID']) in REGIONS:
                systems[int(row['itemID'])] = {
                    'name': row['itemName'],
                    'pos': (float(row['x']), -float(row['z'])),    # from above, north up
                    'sec': float(row['security']),
                }
            elif row['groupID'] == '10':
                gate_system[int(row['itemID'])] = int(row['solarSystemID'])
    gates = collections.defaultdict(set)
    with open(f'{data}/mapJumps.csv', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            a = gate_system.get(int(row['stargateID']))
            b = gate_system.get(int(row['destinationID']))
            if a in systems and b in systems:
                gates[a].add(b)
    return systems, gates


def security(s):
    """Security status as the game shows it, to one place."""
    return 0.1 if 0 < s['sec'] < 0.05 else round(s['sec'], 1)


def route(gates, a, b, allowed):
    prev = {a: None}
    queue = collections.deque([a])
    while queue:
        u = queue.popleft()
        for v in sorted(gates[u]):
            if v not in prev and allowed(v):
                prev[v] = u
                queue.append(v)
    path = [b]
    while prev[path[-1]] is not None:
        path.append(prev[path[-1]])
    return path[::-1]


def fmt(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def path_d(pts):
    return 'M' + 'L'.join(f'{fmt(x)} {fmt(y)}' for x, y in pts)


def dist_to_segment(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def main(data):
    systems, gates = load(data)
    by_name = {s['name']: k for k, s in systems.items()}
    jita, amarr = by_name['Jita'], by_name['Amarr']
    quick = route(gates, jita, amarr, lambda v: True)
    safe = route(gates, jita, amarr, lambda v: security(systems[v]) >= 0.5)

    # turn the map so the trip runs left to right, then fit both routes in the frame
    (jx, jy), (ax, ay) = systems[jita]['pos'], systems[amarr]['pos']
    turn = -math.atan2(ay - jy, ax - jx)
    c, s = math.cos(turn), math.sin(turn)
    raw = {k: (v['pos'][0] * c - v['pos'][1] * s, v['pos'][0] * s + v['pos'][1] * c) for k, v in systems.items()}
    on_route = [raw[k] for k in quick + safe]
    x0, x1 = min(p[0] for p in on_route), max(p[0] for p in on_route)
    y0, y1 = min(p[1] for p in on_route), max(p[1] for p in on_route)
    scale = min((W - 2 * PAD) / (x1 - x0), (H - 2 * PAD) / (y1 - y0))
    ox = (W - scale * (x1 - x0)) / 2 - scale * x0
    oy = (H - scale * (y1 - y0)) / 2 - scale * y0
    pos = {k: (ox + scale * x, oy + scale * y) for k, (x, y) in raw.items()}

    legs = [(pos[a], pos[b]) for r in (quick, safe) for a, b in zip(r, r[1:])]

    def tone(p, base=3):
        """Ink for the background map: paler with distance from the routes and near the frame edge."""
        d = min(dist_to_segment(p, a, b) for a, b in legs)
        edge = min(p[0], W - p[0], p[1], H - p[1])
        t = base + sum(d > r for r in REACH) + sum(edge < e for e in EDGE)
        return t if t < len(TONES) else None

    def inside(p, margin=0):
        return -margin <= p[0] <= W + margin and -margin <= p[1] <= H + margin

    strokes = collections.defaultdict(list)       # (width, tone, dash) -> path pieces
    dots = collections.defaultdict(list)          # (kind, tone) -> path pieces
    on_map = {k for k, p in pos.items() if inside(p, 4) and tone(p) is not None}
    route_legs = {frozenset(l) for r in (quick, safe) for l in zip(r, r[1:])}
    for a in on_map:
        for b in gates[a]:
            if a < b and b in on_map and frozenset((a, b)) not in route_legs:
                mid = ((pos[a][0] + pos[b][0]) / 2, (pos[a][1] + pos[b][1]) / 2)
                t = tone(mid, 4)
                if t is not None:
                    strokes[(0.6, t, '')].append(path_d([pos[a], pos[b]]))
    for k in on_map - set(quick) - set(safe):
        high = security(systems[k]) >= 0.5
        dots[('fill' if high else 'ring', tone(pos[k]))].append(pos[k])

    # the safe route, then the quick one over it; low-sec legs of the quick route are dashed
    strokes[(1.6, 2, '')].append(path_d([pos[k] for k in safe]))
    run = [quick[0]]
    for a, b in zip(quick, quick[1:]):
        low = min(security(systems[a]), security(systems[b])) < 0.5
        if low:
            if len(run) > 1:
                strokes[(2.2, 0, '')].append(path_d([pos[k] for k in run]))
            strokes[(2.2, 0, '4 4')].append(path_d([pos[a], pos[b]]))
            run = [b]
        else:
            run.append(b)
    if len(run) > 1:
        strokes[(2.2, 0, '')].append(path_d([pos[k] for k in run]))
    for k in set(safe) - set(quick):
        dots[('fill', 2)].append(pos[k])
    for k in quick:
        dots[('fill' if security(systems[k]) >= 0.5 else 'ring', 0)].append(pos[k])

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']
    for (w, t, dash), ds in sorted(strokes.items(), key=lambda i: (i[0][0], -i[0][1])):
        extra = f' stroke-dasharray="{dash}" stroke-linecap="butt"' if dash else ''
        out.append(f'<path stroke="{TONES[t]}" stroke-width="{w:g}"{extra} d="{"".join(ds)}"/>')
    for (kind, t), ps in sorted(dots.items(), key=lambda i: -i[0][1]):
        r = 2.6 if t == 0 else 2 if t == 2 else 1.6
        circles = ''.join(f'M{fmt(x - r)} {fmt(y)}a{r:g} {r:g} 0 1 0 {2 * r:g} 0a{r:g} {r:g} 0 1 0 {-2 * r:g} 0'
                          for x, y in ps)
        attr = f'fill="{TONES[t]}"' if kind == 'fill' else f'fill="#fff" stroke="{TONES[t]}" stroke-width="1.2"'
        out.append(f'<path {attr} d="{circles}"/>')

    # Jita and Amarr get a larger mark; then the labels, with a white halo
    for k in (jita, amarr):
        x, y = pos[k]
        out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="5" fill="#2b2b2b" stroke="#fff" stroke-width="2"/>')

    def label(text, x, y, anchor='middle', size=14, weight=600, ink=TONES[0]):
        out.append(f'<text x="{fmt(x)}" y="{fmt(y)}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}" stroke="#fff" stroke-width="4" '
                   f'paint-order="stroke">{text}</text>')

    jx, jy = pos[jita]
    ax, ay = pos[amarr]
    label('Jita', jx - 12, jy + 5, 'end', 15)
    label('Amarr', ax + 12, ay + 5, 'start', 15)
    hx, hy = pos[by_name['Ahbazon']]
    label('Ahbazon', hx, hy + 20, size=13)
    label(f'low-sec {security(systems[by_name["Ahbazon"]])}', hx, hy + 35, size=11, weight=400, ink=TONES[1])

    low = max(safe, key=lambda k: pos[k][1])      # the safe route's furthest point from the quick one
    sx, sy = pos[low]
    label(f'{len(safe) - 1} jumps, high-sec all the way', sx, sy + 22, size=12, weight=500, ink=TONES[1])
    a, b = pos[quick[quick.index(by_name['Ahbazon']) - 1]], (hx, hy)
    label(f'{len(quick) - 1} jumps', (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 12, size=12, weight=500)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: quick {len(quick) - 1} jumps, safe {len(safe) - 1} jumps')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
