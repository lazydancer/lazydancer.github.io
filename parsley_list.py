#!/usr/bin/env python3
"""Draws posts/parsley-for-style/shopping-list.svg: five recipes merging into one shopping list.

It reads database.sqlite3 from the Parsley-for-Style repo and follows the app's
home page (plan/views.py): take the first five recipes, merge their ingredients
by component as combine() does, and group what is left by department as
groupbyDepartment() does, which drops anything outside its eight departments.
Recipes are the dots along the top, shopping-list items the dots along the
bottom, and each ingredient line in a recipe is a line between the two. Items
that several recipes share are drawn larger and darker. The recipes are put in
whichever order crosses the fewest lines.

    python parsley_list.py path/to/Parsley-for-Style/database.sqlite3
"""
import itertools
import sqlite3
import sys

OUT = 'posts/parsley-for-style/shopping-list.svg'
DEPARTMENTS = ["Produce", "Deli", "Bakery", "Dairy", "Meat", "Frozen", "Grocery", "Spices"]   # views.py
W, H = 870, 250
LEFT, RIGHT = 96, 14                         # room for the row labels on the left
TOP_Y, BOTTOM_Y = 34, 186
INK, MID, PALE, LINE = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#c4c4c4'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def load(path):
    db = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    recipes = [r for r, in db.execute('SELECT id FROM plan_recipe ORDER BY id LIMIT 5')]
    rows = db.execute(
        'SELECT i.recipe_id, c.id, c.name, c.department FROM plan_ingredient i '
        'JOIN plan_component c ON c.id = i.component_id '
        f'WHERE i.recipe_id IN ({",".join("?" * len(recipes))})', recipes).fetchall()
    return recipes, rows


def main(path):
    recipes, rows = load(path)
    items = {}                                   # component -> (department, name, recipes using it)
    for recipe, comp, name, dept in rows:
        items.setdefault(comp, (dept, name, set()))[2].add(recipe)
    listed = {c: v for c, v in items.items() if v[0] in DEPARTMENTS}

    span = W - LEFT - RIGHT

    def layout(order):
        """Recipes in this order along the top; the list by department along the bottom, each
        department's items sorted under the recipes that use them."""
        rx = {r: LEFT + span * (i + 0.5) / len(order) for i, r in enumerate(order)}
        groups = [(d, sorted((c for c, v in listed.items() if v[0] == d),
                             key=lambda c: (sum(rx[r] for r in listed[c][2]) / len(listed[c][2]), listed[c][1])))
                  for d in DEPARTMENTS]
        groups = [(d, cs) for d, cs in groups if cs]
        gap = 1.6                                # space between departments, in item widths
        step = span / (len(listed) + gap * (len(groups) - 1))
        ix, spans, x = {}, [], LEFT + step / 2
        for d, cs in groups:
            start = x
            for c in cs:
                ix[c] = x
                x += step
            spans.append((d, start, x - step))
            x += gap * step
        return rx, ix, spans

    def crossings(order):
        rx, ix, _ = layout(order)
        edges = [(rx[r], ix[c]) for c, v in listed.items() for r in v[2]]
        return sum((a[0] - b[0]) * (a[1] - b[1]) < 0 for i, a in enumerate(edges) for b in edges[i + 1:])

    best = min(itertools.permutations(recipes), key=crossings)    # the order with the fewest crossings
    rx, ix, spans = layout(best)

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']
    lines = []
    for c, (_, _, rs) in listed.items():
        for r in rs:
            x0, x1 = rx[r], ix[c]
            mid = (TOP_Y + BOTTOM_Y) / 2
            lines.append(f'M{x0:.1f} {TOP_Y}C{x0:.1f} {mid:.1f} {x1:.1f} {mid:.1f} {x1:.1f} {BOTTOM_Y}')
    out.append(f'<path stroke="{LINE}" stroke-width="0.9" d="{"".join(lines)}"/>')
    for r, x in rx.items():
        out.append(f'<circle cx="{x:.1f}" cy="{TOP_Y}" r="7" fill="{INK}"/>')
    for c, (_, _, rs) in listed.items():
        n = len(rs)
        out.append(f'<circle cx="{ix[c]:.1f}" cy="{BOTTOM_Y}" r="{2.6 + 1.3 * (n - 1):g}" '
                   f'fill="{INK if n > 1 else PALE}"/>')

    def label(text, x, y, anchor='middle', size=11, weight=500, ink=MID):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    label(f'{len(recipes)} recipes', 0, TOP_Y + 4.5, 'start', 13, 600, INK)
    label(f'{len(listed)} to buy', 0, BOTTOM_Y + 4.5, 'start', 13, 600, INK)
    for d, a, b in spans:
        label(d.lower(), (a + b) / 2, BOTTOM_Y + 30)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {len(rows)} ingredient lines, {len(items)} combined, {len(listed)} on the list')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
