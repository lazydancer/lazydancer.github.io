#!/usr/bin/env python3
"""Draws posts/rocket-or-tower/network.svg and network-eiffel.svg: a picture going through ResNet34.

Two versions: the CN Tower, which the first model barely got wrong, and the
Eiffel Tower, which it got right. On the left is the picture from attempt one,
cut out of result.png and shrunk to a small grid of greys, each drawn in the
nearest of the page's inks. Each column of dots after it is one layer's output, one dot per 32
channels:

  stem    7x7 conv, 64 channels                      2 dots
  stage 1 3 basic blocks,  64 channels               2 dots each
  stage 2 4 basic blocks, 128 channels               4 dots each
  stage 3 6 basic blocks, 256 channels               8 dots each
  stage 4 3 basic blocks, 512 channels              16 dots each
  pool    average and max pooling side by side, 1024  32 dots
  head    a 512 layer, then the 2 classes           16 dots, then 2

The body is ResNet34 as He et al. (2015) and torchvision build it. The pool and
head are fast.ai's default for a pretrained model (AdaptiveConcatPool2d, then
Linear 1024 -> 512 -> 2), which is the same in fastai 0.7 and 1.0; the post
doesn't show the head, so it comes from the library defaults rather than from
the post. Every channel in a layer feeds every channel in the next, so
neighbouring columns are joined all to all. Each arc is the skip connection
round one basic block. The two outputs fill from the bottom by the picture's
scores.

Run `python rocket_network.py` to redraw.
"""

# posts/rocket-or-tower/result.png: the CN Tower picture (bottom row, first) at x 41-178, y 262-415,
# made grey and shrunk with
#   magick result.png -background white -flatten -crop 138x154+41+262 +repage -colorspace gray -resize 16x18! txt:-
PICTURE = [
    '48484848475362474848484848484848', '49494949485C74494A4A4A4A494A4949',
    '4C4C4C4C4C5C6F4C4D4D4D4D4D4D4C4D', '4F4F50504F606D505151515151515151',
    '53545454546777545556555555555555', '5859595959859C5E5A5A5A5A5A5A5A5A',
    '5D5D5D5E607E84645E5F5F5F5F5F5F5E', '63636364646E77656565656565656564',
    '6869696A697D8B6B6B6B6C6B6B6B6A6A', '6E6F7070708492727272727272717171',
    '77777878788C997A7A7A7A7A79797978', '8080818181939D848484838383828281',
    '898A8A8B8C9AA38E8E8E8D8D8D8C8C8B', '9495969797A2A8999A9A999998989796',
    '9FA0A2A3A5AAB0AF9A919FA2A4A2A2A2', 'B7B7B5A7809CAD997552709DA8A2AAAE',
    'D3D0D6C88798A75E4C4556A09CA4AEB9', 'E9E8E7E1DBC9AB8A755586A48A8EA9B6',
]
# result.png: the number above the CN Tower is 0.47704163, near 1 being tower-like (from the post)
CN_TOWER_SCORE = 0.47704163

# result.png: the Eiffel Tower picture (bottom row, third) at x 403-556, y 264-413, made grey and shrunk with
#   magick result.png -background white -flatten -crop 154x150+403+264 +repage -colorspace gray -resize 16x16! txt:-
EIFFEL = [
    '808F8E848F9185797771645E60636061', '8795968B90908A716E70696867686F6F',
    '879A9E9394938C766D6B686769737A79', '90A49D999C968E776D69656871757C86',
    'ADB5A5A4A9A0907267707174777D8A98', 'AEBBB4B2B7B0966D687B808B95A2ABB4',
    'B2B7B6BAC4B1977279A4AFB8BCBFC2C4', 'BEBEC2CECDBBB97483CBD0CECAC8C8C4',
    'CDD3DADCD4D3BC5A5FC5D5D1CECAC7C0', 'DBDDDCD8D5D7BA6A63B6D4CECAC8C3BB',
    'D8D6D4D4D3CF98948893D3D1CCC9C5C4', 'D1D3D3D2D5B9767F7A6EBFD9D6D4D2C8',
    '7E8BBAD1D49B726C696E9DD3CDC89866', '51385280946561ABAA61709085824A30',
    '4A35404D50486EA3A96D5B56594E4B43', '7A78797F848687858285868280797C72',
]
# result.png: the number above the Eiffel Tower is 0.94684
EIFFEL_SCORE = 0.94684

VERSIONS = [
    ('posts/rocket-or-tower/network.svg', 'CN Tower', PICTURE, CN_TOWER_SCORE),
    ('posts/rocket-or-tower/network-eiffel.svg', 'Eiffel Tower', EIFFEL, EIFFEL_SCORE),
]

STAGES = [(3, 64), (4, 128), (6, 256), (3, 512)]       # ResNet34: blocks and channels per stage
STEM, POOL, HIDDEN, CLASSES = 64, 1024, 512, 2          # fast.ai's head: concat pool, 512, 2 classes
PER_DOT = 32                                            # channels per dot

W, H = 870, 276
CY = 138                                     # the middle line everything is centred on
PITCH = 6                                    # px between dots in a column
CELL = 6                                     # px per picture cell, gap included
X0, X1 = 128, 766                            # first and last layer columns
OUT_GAP = 44                                 # px between the two output nodes
INKS = ['#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#cbcbcb', '#dedede', '#efefef', '#ffffff']
INK, MID, PALE, LINE, EDGE = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#dedede'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def nearest_ink(level):
    return min(INKS, key=lambda c: abs(int(c[1:3], 16) - level))


def draw(OUT, name, PICTURE, TOWER_SCORE):
    # the layers, as (dots, stage) with stage None outside the four stages
    layers = [(STEM // PER_DOT, None)]
    for s, (blocks, ch) in enumerate(STAGES):
        layers += [(ch // PER_DOT, s)] * blocks
    layers += [(POOL // PER_DOT, None), (HIDDEN // PER_DOT, None), (CLASSES, None)]
    step = (X1 - X0) / (len(layers) - 1)
    cols = []
    for i, (n, _) in enumerate(layers):
        pitch = OUT_GAP if i == len(layers) - 1 else PITCH
        cols.append([(X0 + i * step, CY + (j - (n - 1) / 2) * pitch) for j in range(n)])

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="round" stroke-linejoin="round">']

    # the picture
    rows, wide = len(PICTURE), len(PICTURE[0]) // 2
    gx, gy = 0, CY - rows * CELL / 2
    for r, row in enumerate(PICTURE):
        for c in range(wide):
            ink = nearest_ink(int(row[2 * c:2 * c + 2], 16))
            out.append(f'<rect x="{gx + c * CELL}" y="{gy + r * CELL:.1f}" width="{CELL - 1}" '
                       f'height="{CELL - 1}" fill="{ink}"/>')

    # all-to-all edges between neighbouring columns, and from the picture's right edge into the stem
    d = []
    right = gx + wide * CELL + 4
    for r in range(rows):
        for x, y in cols[0]:
            d.append(f'M{right} {gy + (r + 0.5) * CELL:.1f}L{x:.1f} {y:.1f}')
    for a, b in zip(cols, cols[1:]):
        for xa, ya in a:
            for xb, yb in b:
                d.append(f'M{xa:.0f} {ya:.0f}L{xb:.0f} {yb:.0f}')            # whole px keeps the file small
    out.append(f'<path stroke="{EDGE}" stroke-width="0.5" d="{"".join(d)}"/>')

    # a skip arc over every basic block, from the block's input column to its output column
    d = []
    for i in range(1, 1 + sum(b for b, _ in STAGES)):
        (xa, ya), (xb, yb) = cols[i - 1][0], cols[i][0]
        top = min(ya, yb) - 16
        d.append(f'M{xa:.1f} {ya - 6:.1f}Q{(xa + xb) / 2:.1f} {top:.1f} {xb:.1f} {yb - 6:.1f}')
    out.append(f'<path stroke="{PALE}" stroke-width="1" d="{"".join(d)}"/>')

    for col in cols[:-1]:
        for x, y in col:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2" fill="{MID}"/>')

    # the two outputs, each filled from the bottom by its score
    R = 9
    scores = [1 - TOWER_SCORE, TOWER_SCORE]                  # rocket, tower
    for k, ((x, y), p) in enumerate(zip(cols[-1], scores)):
        out.append(f'<clipPath id="o{k}"><circle cx="{x:.1f}" cy="{y:.1f}" r="{R}"/></clipPath>')
        out.append(f'<rect x="{x - R:.1f}" y="{y + R - 2 * R * p:.1f}" width="{2 * R}" height="{2 * R * p:.1f}" '
                   f'fill="{INK}" clip-path="url(#o{k})"/>')
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R}" stroke="{INK}" stroke-width="1.2"/>')

    def label(text, x, y, anchor='middle', size=11, weight=500, ink=MID):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    label(name, gx + wide * CELL / 2, gy + rows * CELL + 22, size=12, weight=600, ink=INK)
    first = 1
    for blocks, ch in STAGES:
        group = cols[first:first + blocks]
        xs = [c[0][0] for c in group]
        label(str(ch), (xs[0] + xs[-1]) / 2, group[0][-1][1] + 22)
        first += blocks
    for (x, y), name, p in zip(cols[-1], ['rocket', 'tower'], scores):
        label(name, x + R + 10, y + 1, 'start', 13, 600, INK)
        label(f'{p:.3f}', x + R + 10, y + 15, 'start')

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {len(layers)} layer columns, {sum(len(c) for c in cols)} dots')


if __name__ == '__main__':
    for version in VERSIONS:
        draw(*version)
