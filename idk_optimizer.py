#!/usr/bin/env python3
"""Draws posts/idk/optimizer.svg: one double chest before and after idk's inventory optimizer.

The optimizer below is a line-for-line port of the pure parts of idk's
back/src/inventory/optimize.ts and helper.ts (the A* search, its cost function,
move generation and apply_moves), run with the same limit of 100 expansions.
It is fed a made-up chest of scattered part-stacks, since the real database is
not to hand. Each slot fills from the bottom by how full its stack is, with one
grey per item type.

Run `python idk_optimizer.py` to redraw.
"""
import copy

OUT = 'posts/idk/optimizer.svg'
INVENTORY = 1


def is_shulker(it):
    return it['item']['name'].endswith('shulker_box')


def loc_eq(a, b):
    return (a['chest_type'] == b['chest_type'] and a['chest'] == b['chest'] and a['slot'] == b['slot']
            and a['shulker_slot'] == b['shulker_slot'])


def find_shulker_contents(inv, sl):
    return [x for x in inv if x['location']['chest'] == sl['chest'] and x['location']['slot'] == sl['slot']
            and x['location']['shulker_slot'] is not None]


def get_full_shulkers(inv):
    out = []
    for x in inv:
        if is_shulker(x):
            c = find_shulker_contents(inv, x['location'])
            if (len(c) == 27 and all(s['count'] == c[0]['item']['stack_size'] for s in c)
                    and all(s['item']['id'] == c[0]['item']['id'] for s in c)):
                out.append(x)
    return out


def get_non_full_shulkers(inv, _item):          # the item argument is unused in idk too
    out = []
    for x in inv:
        if is_shulker(x):
            c = find_shulker_contents(inv, x['location'])
            if len(c) == 0 or (len(c) < 27 and all(s['item']['id'] == c[0]['item']['id'] for s in c)):
                out.append({'location': x['location']})
    return out


def get_open_slots(inv, chest_count):
    out = []
    for ci in range(chest_count):
        for si in range(54):
            if not any(x['location']['chest'] == ci and x['location']['slot'] == si for x in inv):
                out.append({'chest_type': INVENTORY, 'chest': ci, 'slot': si, 'shulker_slot': None})
    return out


def apply_moves(chest_type, inv, moves):
    new = copy.deepcopy(inv)
    for m in moves:
        fi = next((i for i, x in enumerate(new) if loc_eq(x['location'], m['from'])), -1)
        if fi != -1:
            new[fi]['count'] -= m['count']
            if new[fi]['count'] <= 0:
                new.pop(fi)
        ti = next((i for i, x in enumerate(new) if loc_eq(x['location'], m['to'])), -1)
        if ti != -1:
            new[ti]['count'] += m['count']
        elif m['to']['chest_type'] == chest_type:
            new.append({'item': m['item'], 'location': dict(m['to']), 'count': m['count']})
    return new


def key(inv):
    return tuple(sorted((x['item']['id'], x['location']['chest_type'], x['location']['chest'], x['location']['slot'],
                         -1 if x['location']['shulker_slot'] is None else x['location']['shulker_slot'], x['count'])
                        for x in inv))


def inventory_cost(inv):
    occupied = len(inv)
    occupied -= 0.5 * sum(1 for x in inv if x['location']['shulker_slot'] is not None)
    occupied -= len(get_full_shulkers(inv)) * 27
    return occupied


def neighbours(lst):
    out = []
    items = [x for x in lst if not is_shulker(x)]
    for item in items:
        dests = [d for d in lst if d['item']['id'] == item['item']['id'] and d['count'] < d['item']['stack_size']
                 and item['count'] != item['item']['stack_size']]
        dests = [d for d in dests if d is not item]
        for d in dests:
            out.append({'item': item['item'], 'from': item['location'], 'to': d['location'],
                        'count': min(item['count'], d['item']['stack_size'] - d['count'])})
        for sh in get_non_full_shulkers(lst, item['item']):
            contents = find_shulker_contents(lst, sh['location'])
            if not contents:
                out.append({'item': item['item'], 'from': item['location'],
                            'to': {**sh['location'], 'shulker_slot': 0}, 'count': item['count']})
                continue
            for i in range(27):
                if not any(c['location']['shulker_slot'] == i for c in contents):
                    out.append({'item': item['item'], 'from': item['location'],
                                'to': {**contents[0]['location'], 'shulker_slot': i}, 'count': item['count']})
                    break
        if item['location']['shulker_slot'] is not None:
            max_chest = max(x['location']['chest'] for x in lst)
            slots = get_open_slots(lst, max_chest)
            if slots:
                out.append({'item': item['item'], 'from': item['location'], 'to': slots[0], 'count': item['count']})
    return out


def pick(nodes):
    """Array.reduce((a, b) => a.f < b.f ? a : b): on a tie the later node wins."""
    best = nodes[0]
    for n in nodes[1:]:
        if not best['f'] < n['f']:
            best = n
    return best


def a_star(inv, limit, log=None):
    h = inventory_cost(inv)
    start = {'inv': inv, 'key': key(inv), 'g': 0, 'h': h, 'f': h, 'parent': None, 'move': None}
    open_set, closed, closed_keys = [start], [], set()
    moves = 0
    while open_set:
        cur = pick(open_set)
        if log is not None:
            log.append((moves, cur['f'], cur['g'], cur['h']))
        if moves > limit:
            node, path = pick(closed), []
            while node['parent']:
                path.insert(0, node['move'])
                node = node['parent']
            return path
        open_set.remove(cur)
        closed.append(cur)
        closed_keys.add(cur['key'])
        for mv in neighbours(cur['inv']):
            nxt = apply_moves(INVENTORY, cur['inv'], [mv])
            k = key(nxt)
            if k in closed_keys:
                continue
            cost = inventory_cost(nxt)
            g = cur['g'] + 0.5
            node = {'inv': nxt, 'key': k, 'g': g, 'h': cost, 'f': g + cost, 'parent': cur, 'move': mv}
            ex = next((n for n in open_set if n['key'] == k), None)
            if ex is None:
                open_set.append(node)
            elif g < ex['g']:
                ex.update(g=g, f=node['f'], parent=cur, move=mv)
        moves += 1
    return []


# a double chest of scattered part-stacks: (item, stack size, count, slot)
ITEMS = {'cobblestone': 1, 'oak_log': 2, 'iron_ingot': 3, 'ender_pearl': 4}
STACK = {'cobblestone': 64, 'oak_log': 64, 'iron_ingot': 64, 'ender_pearl': 16}
CHEST = [('cobblestone', 23, 0), ('oak_log', 18, 2), ('iron_ingot', 5, 3), ('cobblestone', 41, 7),
         ('ender_pearl', 3, 9), ('oak_log', 40, 14), ('cobblestone', 12, 18), ('iron_ingot', 22, 20),
         ('ender_pearl', 8, 23), ('cobblestone', 64, 27), ('oak_log', 9, 30), ('iron_ingot', 13, 33),
         ('cobblestone', 30, 38), ('ender_pearl', 11, 41), ('cobblestone', 7, 47)]
TONE = {'cobblestone': '#8c8c8c', 'oak_log': '#5e5e5e', 'iron_ingot': '#cbcbcb', 'ender_pearl': '#2b2b2b'}
INK, MID, EMPTY = '#2b2b2b', '#5e5e5e', '#efefef'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"

W, H = 870, 290
CELL, GAP = 34, 4
COLS, ROWS = 9, 6
PANEL = COLS * CELL + (COLS - 1) * GAP
TOP = 16


def main():
    inv = [{'item': {'id': ITEMS[n], 'name': n, 'stack_size': STACK[n]},
            'location': {'chest_type': INVENTORY, 'chest': 0, 'slot': s, 'shulker_slot': None}, 'count': c}
           for n, c, s in CHEST]
    moves = a_star(inv, 100)
    after = apply_moves(INVENTORY, inv, moves)

    left = (W - 2 * PANEL - 140) / 2
    lefts = (left, left + PANEL + 140)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']

    def cell(left, slot):
        return left + (slot % COLS) * (CELL + GAP), TOP + (slot // COLS) * (CELL + GAP)

    def chest(left, items):
        filled = {x['location']['slot']: x for x in items}
        for slot in range(COLS * ROWS):
            x, y = cell(left, slot)
            out.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{EMPTY}"/>')
            if slot in filled:
                it = filled[slot]
                h = CELL * it['count'] / it['item']['stack_size']
                tone = TONE[it['item']['name']]
                out.append(f'<rect x="{x}" y="{y + CELL - h:.1f}" width="{CELL}" height="{h:.1f}" fill="{tone}"/>')

    chest(lefts[0], inv)
    chest(lefts[1], after)

    # an arrow between the two chests
    mid_y = TOP + (ROWS * (CELL + GAP) - GAP) / 2
    a0, a1 = lefts[0] + PANEL + 40, lefts[1] - 40
    out.append(f'<path stroke="{MID}" stroke-width="1.4" d="M{a0} {mid_y}H{a1}M{a1 - 7} {mid_y - 6}L{a1} {mid_y}L{a1 - 7} {mid_y + 6}"/>')

    def label(text, x, y, size=13, weight=600, ink=INK):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    base = TOP + ROWS * (CELL + GAP) - GAP + 30
    label(f'{len(inv)} stacks', lefts[0] + PANEL / 2, base)
    label(f'{len(after)} stacks', lefts[1] + PANEL / 2, base)
    label(f'{len(moves)} moves', (a0 + a1) / 2, mid_y - 12, 12, 500, MID)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {len(inv)} stacks -> {len(after)} in {len(moves)} moves, '
          f'cost {inventory_cost(inv)} -> {inventory_cost(after)}')


if __name__ == '__main__':
    main()
