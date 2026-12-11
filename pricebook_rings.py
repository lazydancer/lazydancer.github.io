#!/usr/bin/env python3
"""Draws posts/pricebook-asmp/rings.svg: a week of one item's shop rows, drawn as tree rings.

Each ring is one shop sign and each arc on it one row in the server's shops
table, from first_seen_at to removed_at, with time running clockwise. A sign
that changes gets its row closed and a new one started, so the ring breaks
there and nothing is ever deleted. Current rows (removed_at IS NULL) are dark,
closed ones pale, and "out of stock" rows palest, since the history query only
counts 'sell'. Signs found later sit further out. The eight spokes are the
end-of-day moments that /v1/item/history samples, and the dot on each is the
row that set that day's lowest price.

The server code is reused as directly as stdlib Python allows: the shops table
and the history query are pricebook-asmp-server's own SQL (lib/schema.js and
lib/shops.js), run in sqlite3 with only 'now' pinned to a fixed time, and the
scans go through a port of syncChunkShops. The scans are made up, since the
live database is not to hand: a seeded random market of shop signs in a few
chunks, changing price, selling out and closing over nine days, with each
chunk scanned every few hours. So the picture is an illustration of the
mechanism; none of its counts or prices are real.

Run `python pricebook_rings.py` to redraw.
"""
import datetime
import math
import random
import sqlite3

OUT = 'posts/pricebook-asmp/rings.svg'

# lib/schema.js, the scans and shops tables
SCHEMA = '''
CREATE TABLE scans (
  id INTEGER PRIMARY KEY AUTOINCREMENT, sender_id TEXT NOT NULL, dimension TEXT NOT NULL,
  chunk_x INTEGER NOT NULL, chunk_z INTEGER NOT NULL, scanned_at INTEGER NOT NULL);
CREATE TABLE shops (
  id INTEGER PRIMARY KEY AUTOINCREMENT, dimension TEXT NOT NULL,
  pos_x INTEGER NOT NULL, pos_y INTEGER NOT NULL, pos_z INTEGER NOT NULL,
  owner TEXT NOT NULL, item TEXT NOT NULL, price REAL NOT NULL, amount INTEGER NOT NULL,
  action TEXT NOT NULL, first_seen_at INTEGER NOT NULL, first_seen_scan_id INTEGER NOT NULL REFERENCES scans(id),
  last_seen_at INTEGER NOT NULL, last_seen_scan_id INTEGER NOT NULL REFERENCES scans(id), removed_at INTEGER);
'''

# lib/shops.js getItemHistoryStmt, with strftime(..., 'now', ...) pinned to @now
HISTORY = '''
WITH RECURSIVE dates(day_timestamp, is_today) AS (
  SELECT CAST(strftime('%s', @now, 'unixepoch', 'start of day', '+1 day', '-1 second') AS INTEGER) * 1000, 1
  UNION ALL
  SELECT day_timestamp - 86400000, 0
  FROM dates
  WHERE day_timestamp > CAST(strftime('%s', @now, 'unixepoch', 'start of day', '-6 days') AS INTEGER) * 1000
)
SELECT
  strftime('%Y-%m-%d', day_timestamp / 1000, 'unixepoch') as date,
  day_timestamp,
  MIN(s.price) as lowestPrice,
  SUM(s.amount) as stock,
  COUNT(DISTINCT s.id) as shops
FROM dates d
LEFT JOIN shops s ON
  LOWER(s.item) = LOWER(@item)
  AND s.action = 'sell'
  AND s.first_seen_at <= d.day_timestamp
  AND (s.removed_at IS NULL OR s.removed_at > d.day_timestamp)
GROUP BY d.day_timestamp
ORDER BY d.day_timestamp DESC
'''

ITEM = 'sample item'
NOW = '2025-10-16 23:00'
HOUR = 3600 * 1000
DAY = 24 * HOUR
SEED, SIGNS, CHUNKS = 16, 46, [(12, -40), (13, -40), (12, -41), (30, 8), (-5, 22)]

W, H = 870, 346
CX, CY = 435, 516                            # centre of the rings, below the frame
R0, R1 = 332, 500                            # inner and outer ring
SWEEP = math.radians(55)                     # each side of straight up
INK, MID, PALE, FAINT, SPOKE = '#2b2b2b', '#5e5e5e', '#b0b0b0', '#dedede', '#8c8c8c'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def ms(text):
    return int(datetime.datetime.fromisoformat(text).replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)


def sync_chunk_shops(db, dimension, chunk_x, chunk_z, shops, scan_id, scanned_at):
    """lib/shops.js syncChunkShops: extend unchanged rows, close changed or missing ones, insert new states."""
    existing = {(r[1], r[2], r[3], r[4]): r for r in db.execute(
        'SELECT id, dimension, pos_x, pos_y, pos_z, owner, item, price, amount, action FROM shops '
        'WHERE dimension = ? AND pos_x BETWEEN (? * 16) AND (? * 16 + 15) '
        'AND pos_z BETWEEN (? * 16) AND (? * 16 + 15) AND removed_at IS NULL',
        (dimension, chunk_x, chunk_x, chunk_z, chunk_z))}
    seen = set()
    for s in shops:
        key = (s['dimension'], s['x'], s['y'], s['z'])
        seen.add(key)
        old = existing.get(key)
        state = (s['owner'], s['item'], s['price'], s['amount'], s['action'])
        if old and tuple(old[5:]) == state:
            db.execute('UPDATE shops SET last_seen_at = ?, last_seen_scan_id = ? WHERE id = ?',
                       (scanned_at, scan_id, old[0]))
            continue
        if old:
            db.execute('UPDATE shops SET removed_at = ? WHERE id = ?', (scanned_at, old[0]))
        db.execute('INSERT INTO shops (dimension, pos_x, pos_y, pos_z, owner, item, price, amount, action, '
                   'first_seen_at, first_seen_scan_id, last_seen_at, last_seen_scan_id, removed_at) '
                   'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)',
                   (*key, *state, scanned_at, scan_id, scanned_at, scan_id))
    for key, old in existing.items():
        if key not in seen:
            db.execute('UPDATE shops SET removed_at = ? WHERE id = ?', (scanned_at, old[0]))


def market(rng, start, end):
    """Made-up signs: for each, its chunk, position and a list of (time, state or None for gone)."""
    signs = []
    for n in range(SIGNS):
        cx, cz = rng.choice(CHUNKS)
        pos = (cx * 16 + rng.randrange(16), 64 + rng.randrange(6), cz * 16 + rng.randrange(16))
        born = start if rng.random() < 0.6 else rng.uniform(start, end - DAY)
        price, amount = rng.choice([8, 10, 12, 16, 20]) * rng.uniform(0.8, 1.25), rng.randrange(4, 64)
        events = [(born, ('sell', round(price, 1), amount))]
        t = born
        while True:
            t += rng.expovariate(1 / (1.8 * DAY))
            if t >= end:
                break
            if rng.random() < 0.12:                      # the owner takes the sign down
                events.append((t, None))
                break
            action = 'out of stock' if events[-1][1][0] == 'sell' and rng.random() < 0.25 else 'sell'
            price *= rng.uniform(0.8, 1.2)
            events.append((t, (action, round(price, 1), rng.randrange(1, 64))))
        signs.append(((cx, cz), pos, f'owner {n % 13}', events))
    return signs


def build():
    rng = random.Random(SEED)
    now = ms(NOW)
    start, end = now - 9 * DAY, now
    signs = market(rng, start - DAY, end)
    db = sqlite3.connect(':memory:')
    db.executescript(SCHEMA)
    scans = []                                   # each chunk is loaded every 2 to 10 hours
    for c in CHUNKS:
        t = start - DAY + rng.uniform(0, 6 * HOUR)
        while t < end:
            scans.append((t, c))
            t += rng.uniform(2, 10) * HOUR
    for at, chunk in sorted(scans):
        at = int(at)
        scan_id = db.execute('INSERT INTO scans (sender_id, dimension, chunk_x, chunk_z, scanned_at) '
                             'VALUES (?, ?, ?, ?, ?)', ('sample', 'overworld', *chunk, at)).lastrowid
        shops = []
        for c, (x, y, z), owner, events in signs:
            state = None
            for t, s in events:
                if t <= at:
                    state = s
            if c == chunk and state:
                shops.append({'dimension': 'overworld', 'x': x, 'y': y, 'z': z, 'owner': owner, 'item': ITEM,
                              'price': state[1], 'amount': state[2], 'action': state[0]})
        sync_chunk_shops(db, 'overworld', *chunk, shops, scan_id, at)
    history = db.execute(HISTORY, {'now': now // 1000, 'item': ITEM}).fetchall()[::-1]
    rows = db.execute('SELECT id, pos_x, pos_y, pos_z, price, action, first_seen_at, removed_at '
                      'FROM shops ORDER BY id').fetchall()
    return rows, history, start


def main():
    rows, history, t0 = build()
    t1 = history[-1][1] + 2 * HOUR
    first = {}
    for _, x, y, z, _, _, seen, _ in rows:
        first.setdefault((x, y, z), seen)
    lanes = sorted(first, key=lambda k: (first[k], k))           # oldest signs innermost
    step = (R1 - R0) / (len(lanes) - 1)
    radius = {k: R0 + i * step for i, k in enumerate(lanes)}

    def angle(t):
        return -SWEEP + 2 * SWEEP * (min(max(t, t0), t1) - t0) / (t1 - t0)

    def point(r, a):
        return CX + r * math.sin(a), CY - r * math.cos(a)

    def arc(r, a, b):
        (x0, y0), (x1, y1) = point(r, a), point(r, b)
        return f'M{x0:.1f} {y0:.1f}A{r:.1f} {r:.1f} 0 0 1 {x1:.1f} {y1:.1f}'

    gap = 2.2                                                       # px left open at each break
    groups = {FAINT: [], PALE: [], MID: []}
    for _, x, y, z, _, action, seen, gone in rows:
        r = radius[(x, y, z)]
        a = angle(seen) + (gap / r if seen > t0 else 0)
        b = angle(gone) - gap / r if gone is not None else angle(t1)
        if b <= a:
            continue
        ink = FAINT if action != 'sell' else MID if gone is None else PALE
        groups[ink].append(arc(r, a, b))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="butt" stroke-linejoin="round">']
    for ink, d in groups.items():
        out.append(f'<path stroke="{ink}" stroke-width="2" d="{"".join(d)}"/>')

    spokes, dots = [], []
    for _, t, low, _, _ in history:
        a = angle(t)
        (x0, y0), (x1, y1) = point(R0 - 10, a), point(R1 + 6, a)
        spokes.append(f'M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}')
        alive = [r for r in rows if r[5] == 'sell' and r[6] <= t and (r[7] is None or r[7] > t) and r[4] == low]
        if alive:
            dots.append(point(min(radius[r[1:4]] for r in alive), a))
    out.append(f'<path stroke="{SPOKE}" stroke-width="1" stroke-linecap="round" d="{"".join(spokes)}"/>')
    for x, y in dots:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="{INK}" stroke="#fff" stroke-width="1.6"/>')

    def label(text, t, anchor):
        x, y = point(R0 - 24, angle(t))
        out.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="12" font-weight="600" fill="{MID}">{text}</text>')

    label('7 days ago', history[0][1], 'middle')
    label('today', history[-1][1], 'middle')

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {len(rows)} rows on {len(lanes)} signs, lowest '
          + ' '.join(f'{low:g}' for _, _, low, _, _ in history))


if __name__ == '__main__':
    main()
