#!/usr/bin/env python3
"""Draws posts/making-a-transistor/lattice.svg: an n-channel MOSFET, switched on, as a silicon lattice.

The picture is the device from the post's "From Diode to MOSFET" section
drawn atom by atom on the flat square grid that textbooks use for silicon,
where every atom shares its 4 valence electrons with 4 neighbours:

  - Si: each pale dot is a silicon atom (its 4 bonds are left out).
  - P (5 valence electrons) sits in the two n+ wells, source and drain.
    Four electrons bond and the fifth is free, so the phosphorus is a fixed
    + ion and a free electron (small dark dot) moves somewhere nearby.
  - B (3 valence electrons) sits in the p body. One of its 4 bonds is short
    an electron, so the boron is a fixed - ion and a hole (small ring, on a
    bond) moves somewhere nearby.
  - Depletion region (grey band): where the n+ wells meet the p body,
    electrons and holes have met and recombined, leaving only the fixed ions.
    Charge balance (N_D * x_n = N_A * x_p) puts most of the band on the
    lightly doped p side and only a sliver inside the heavily doped wells.
  - Gate: the dark bar on its thin oxide. With the gate above threshold its
    field drives the holes back from the surface (more depletion) and pulls
    a row of electrons up against the oxide: the inversion layer, an n-type
    channel joining source and drain.

Away from the depletion band every region is neutral: one free electron per
donor ion and one hole per acceptor ion. Ions, electrons and holes are placed
at random with a fixed seed, kept a little apart so no two marks touch (real
dopants are much further apart than this anyway). Real densities differ by
orders of magnitude and run from about one dopant per thousand silicon atoms
to one per millions; here the n+ wells are just drawn four times denser than
the body, and the densities, widths and well shape are illustrative, not to
scale. None of them is labelled.

Run `python transistor_lattice.py` to redraw.
"""
import math
import random

OUT = 'posts/making-a-transistor/lattice.svg'

W, H = 870, 282
STEP = 14                                    # px between atoms
COLS, ROWS = 62, 15                          # lattice sites, row 0 is the surface
X0 = (W - (COLS - 1) * STEP) / 2
Y0 = 52                                      # y of the surface row

WELL_W, WELL_D, WELL_R = 15.5, 6.5, 4.5      # n+ well width, depth, rounded corner (lattice units)
N_DONOR, N_ACCEPT = 0.20, 0.05               # share of sites that are P (wells) or B (body); illustrative
X_P = 2.6                                    # depletion width on the p side (lattice units)
X_N = X_P * N_ACCEPT / N_DONOR               # N_D x_n = N_A x_p
X_GATE = 3.2                                 # depletion depth under the inverted gate
SEED = 7

INK, MID, LINE, FAINT = '#2b2b2b', '#5e5e5e', '#cbcbcb', '#efefef'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def well_sdf(x, y):
    """Signed distance (lattice units) to the nearer n+ well: negative inside.

    Each well is a box running off the side of the die and above the surface,
    with its inner bottom corner rounded, as a diffused well is."""
    xm = min(x, COLS - 1 - x)                # mirror the drain onto the source
    dx, dy = xm - (WELL_W - WELL_R), y - (WELL_D - WELL_R)
    out = math.hypot(max(dx, 0), max(dy, 0))
    return out + min(max(dx, dy), 0) - WELL_R


def region(x, y):
    """'n', 'n-dep', 'p-dep' or 'p' for a point in lattice units."""
    d = well_sdf(x, y)
    if d < 0:
        return 'n-dep' if d > -X_N else 'n'
    if d < X_P:
        return 'p-dep'
    if y < X_GATE and WELL_W <= x <= COLS - 1 - WELL_W:
        return 'p-dep'
    return 'p'


def px(x, y):
    return X0 + x * STEP, Y0 + y * STEP


def spread(rng, candidates, k, gap):
    """k of the candidates at random, none closer than gap to another (lattice units)."""
    pool, picked = candidates[:], []
    rng.shuffle(pool)
    for p in pool:
        if len(picked) == k:
            break
        if all(math.dist(p, q) >= gap for q in picked):
            picked.append(p)
    return picked


def main():
    rng = random.Random(SEED)
    sites = [(c, r) for r in range(ROWS) for c in range(COLS)]
    n_sites = [s for s in sites if region(*s).startswith('n')]
    p_sites = [s for s in sites if region(*s).startswith('p')]
    donors = spread(rng, n_sites, round(N_DONOR * len(n_sites)), 1.5)
    acceptors = spread(rng, p_sites, round(N_ACCEPT * len(p_sites)), 1.5)
    dopant = set(donors) | set(acceptors)

    # one free electron per neutral donor, in the gaps between atoms of the neutral wells
    gaps = [(c + .5, r + .5) for c in range(COLS - 1) for r in range(ROWS - 1) if region(c + .5, r + .5) == 'n']
    electrons = spread(rng, gaps, sum(region(*d) == 'n' for d in donors), 1.4)
    # one hole per neutral acceptor, on a bond of the neutral body between two silicon atoms
    bonds = [(c + .5, r) for c in range(COLS - 1) for r in range(ROWS)] + \
            [(c, r + .5) for c in range(COLS) for r in range(ROWS - 1)]
    ends = lambda b: [(math.floor(b[0]), math.floor(b[1])), (math.ceil(b[0]), math.ceil(b[1]))]
    bonds = [b for b in bonds if all(region(*e) == 'p' and e not in dopant for e in ends(b))]
    holes = spread(rng, bonds, sum(region(*a) == 'p' for a in acceptors), 2)
    # inversion layer: electrons packed along the surface under the gate, from well edge to well edge
    channel = [(x / 2, 0.5) for x in range(round(2 * WELL_W), round(2 * (COLS - 1 - WELL_W)) + 1)]

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">']

    # depletion band, one square per lattice cell
    band = []
    for c, r in sites:
        if region(c, r).endswith('dep'):
            x, y = px(c, r)
            band.append(f'M{x - STEP / 2:.1f} {y - STEP / 2:.1f}h{STEP}v{STEP}h-{STEP}z')
    out.append(f'<path fill="{FAINT}" d="{"".join(band)}"/>')

    xb, yb = px(COLS - 1, ROWS - 1)

    # silicon atoms
    si = ''.join(f'M{px(c, r)[0] - 1.8:.1f} {px(c, r)[1]:.1f}a1.8 1.8 0 1 0 3.6 0a1.8 1.8 0 1 0 -3.6 0'
                 for c, r in sites if (c, r) not in dopant)
    out.append(f'<path fill="{LINE}" d="{si}"/>')

    # ions: P+ as a plus, B- as a minus
    ions = []
    for c, r in donors + acceptors:
        x, y = px(c, r)
        ions.append(f'M{x - 4:.1f} {y:.1f}h8')
        if (c, r) in donors:
            ions.append(f'M{x:.1f} {y - 4:.1f}v8')
    out.append(f'<path stroke="{INK}" stroke-width="2" stroke-linecap="round" d="{"".join(ions)}"/>')

    # holes and free electrons
    for x, y in holes:
        cx, cy = px(x, y)
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.6" fill="#fff" stroke="{MID}" stroke-width="1.3"/>')
    dots = ''.join(f'M{px(x, y)[0] - 2.2:.1f} {px(x, y)[1]:.1f}a2.2 2.2 0 1 0 4.4 0a2.2 2.2 0 1 0 -4.4 0'
                   for x, y in electrons + channel)
    out.append(f'<path fill="{MID}" d="{dots}"/>')

    # gate oxide and gate, overlapping the wells a little
    gx0, gx1 = px(WELL_W - 1.5, 0)[0], px(COLS - WELL_W + 0.5, 0)[0]
    oy = Y0 - STEP / 2 - 6
    out.append(f'<rect x="{gx0:.1f}" y="{oy:.1f}" width="{gx1 - gx0:.1f}" height="6" fill="{LINE}"/>')
    out.append(f'<rect x="{gx0:.1f}" y="{oy - 20:.1f}" width="{gx1 - gx0:.1f}" height="20" fill="{INK}"/>')

    def label(text, x, y, ink=MID, anchor='middle'):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="12" font-weight="600" fill="{ink}">{text}</text>')

    label('gate', (gx0 + gx1) / 2, oy - 6, '#fff')
    label('source n+', px((WELL_W - 1.5) / 2, 0)[0], oy - 6)
    label('drain n+', px(COLS - 1 - (WELL_W - 1.5) / 2, 0)[0], oy - 6)
    label('p body', W / 2, yb + 26)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {len(donors)} P, {len(acceptors)} B, {len(electrons)} free electrons, '
          f'{len(holes)} holes, {len(channel)} in the channel')


if __name__ == '__main__':
    main()
