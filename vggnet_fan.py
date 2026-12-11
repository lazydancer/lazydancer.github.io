#!/usr/bin/env python3
"""Draws posts/vggnet/fan.svg: the VGG from the post as a fan of feature maps.

Each arc of squares is one layer's output, from the input at the hub to the
ten classes on the rim. One square stands for 8 channels, so a layer of 64
channels is 8 squares, and a square's side is the layer's map size (32, 16, 8,
4, 2 or 1 pixels across) at 0.75 px per pixel, never under 1 px. A layer's
squares are spread evenly over the half circle, so each time the channels
double every square splits into two further out, and each pooling shrinks the
squares without adding any. Convolutions are dark, max pools pale, the final
mean palest; the input (3 channels, under 8) is the one grey square at the hub.

The layers are the VGG from MIT 6.5940's lab 1, which looks to be the
"neural-network optimisation course" the post mentions (the post doesn't name
it):

  cfg = [64, 128, 'M', 256, 256, 'M', 512, 512, 'M', 512, 512, 'M']

each conv 3x3 with padding 1, no bias, then BatchNorm and ReLU; then the mean
over the 2x2 map, and Linear(512, 10). The post doesn't print the config, so
it is checked two ways. The headings in the post's screenshot of the hooked
activations read conv 64, conv 128, pool, conv 256, conv 256, pool, conv 512,
conv 512, pool, conv 512, conv 512, pool, 512, 10, and their tiles halve in
size at each pool. And the config gives the post's own totals: 9,228,362
parameters ("9.23 million") and 605,754,368 MACs ("about 606 million"), which
main() recomputes and prints.

The rim is CIFAR-10's ten classes in their label order, airplane to truck.
Frog is filled and deer half-filled because the post says the head "hedges a
bit (frog versus deer)"; the post gives no scores, so none are drawn.

Run `python vggnet_fan.py` to redraw.
"""
import math

OUT = 'posts/vggnet/fan.svg'

CFG = [64, 128, 'M', 256, 256, 'M', 512, 512, 'M', 512, 512, 'M']   # lab 1 VGG backbone
SIDE, IN_CH = 32, 3                                                 # CIFAR-10 input, 3x32x32
CLASSES = ['airplane', 'automobile', 'bird', 'cat', 'deer',
           'dog', 'frog', 'horse', 'ship', 'truck']                  # CIFAR-10 label order
PER_TILE = 8                                                        # channels per square

W, H = 870, 326
CX, CY = W / 2, 300                      # hub, on the baseline
PX = 0.75                                # drawn px per feature-map pixel
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"
INK, MID, PALE, LINE, EDGE = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#dedede'


def layers():
    """(kind, channels, map side) for every output the forward pass makes, input first."""
    out = [('input', IN_CH, SIDE)]
    ch, side = IN_CH, SIDE
    for v in CFG:
        if v == 'M':
            side //= 2
            out.append(('pool', ch, side))
        else:
            ch = v
            out.append(('conv', ch, side))
    out.append(('mean', ch, 1))
    return out


def totals():
    """Parameters and MACs of the lab 1 VGG, to check against the post's 9.23M and 606M."""
    params = macs = 0
    ch, side = IN_CH, SIDE
    for v in CFG:
        if v == 'M':
            side //= 2
            continue
        w = ch * v * 9
        params += w + 2 * v                  # conv weights, BatchNorm weight and bias
        macs += w * side * side
        ch = v
    params += ch * len(CLASSES) + len(CLASSES)
    macs += ch * len(CLASSES)
    return params, macs


def main():
    params, macs = totals()
    assert round(params / 1e6, 2) == 9.23 and round(macs / 1e6) == 606, (params, macs)

    # Radii: each layer far enough out for its squares to fit round the half
    # circle, and clear of the layer inside it.
    rings, r, prev = [], 0.0, 0.0
    for kind, ch, side in layers():
        s = max(side * PX, 1.0)
        n = max(1, ch // PER_TILE)
        gap = 3 if s > 10 else 2
        if kind == 'input':
            r = 0.0
        else:
            r = max(r + (prev + s) / 2 + gap, n * (s + gap) / math.pi)
        rings.append((kind, ch, side, s, n, r))
        prev = s

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'fill="none">']

    def square(r, a, s, fill):
        x, y = CX + r * math.cos(a), CY - r * math.sin(a)
        rot = -math.degrees(a)
        out.append(f'<rect x="{x - s / 2:.1f}" y="{y - s / 2:.1f}" width="{s:g}" height="{s:g}" '
                   f'fill="{fill}" transform="rotate({rot:.1f} {x:.1f} {y:.1f})"/>')

    for kind, ch, side, s, n, r in rings:
        if kind == 'input':
            square(s / 2, math.pi / 2, s, MID)        # sits on the baseline
            continue
        fill = INK if kind == 'conv' else LINE if kind == 'pool' else PALE
        for i in range(n):
            square(r, math.pi * (1 - (i + 0.5) / n), s, fill)

    # The ten classes on the rim, left to right in label order.
    rc = rings[-1][5] + 22
    dot = 4
    ends = {}
    for i, name in enumerate(CLASSES):
        a = math.pi * (1 - (i + 0.5) / len(CLASSES))
        x, y = CX + rc * math.cos(a), CY - rc * math.sin(a)
        if name == 'frog':
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{dot}" fill="{INK}"/>')
        elif name == 'deer':
            out.append(f'<clipPath id="half"><circle cx="{x:.1f}" cy="{y:.1f}" r="{dot}"/></clipPath>')
            out.append(f'<rect x="{x - dot:.1f}" y="{y:.1f}" width="{2 * dot}" height="{dot}" '
                       f'fill="{INK}" clip-path="url(#half)"/>')
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{dot}" stroke="{INK}" stroke-width="1.2"/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{dot}" stroke="{LINE}" stroke-width="1.2"/>')
        ends[name] = (a, x, y)

    def label(text, x, y, anchor='middle', size=11, weight=500, ink=MID):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    for name in ('frog', 'deer'):
        a, x, y = ends[name]
        lx, ly = CX + (rc + 14) * math.cos(a), CY - (rc + 14) * math.sin(a)
        label(name, lx, ly + 4, 'start' if math.cos(a) > 0.2 else 'middle', 12, 600, INK)

    # Channel counts under the left half, at the first layer of each width.
    seen = set()
    for kind, ch, side, s, n, r in rings:
        if kind == 'conv' and ch not in seen:
            seen.add(ch)
            label(str(ch), CX - r, CY + 18)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {params:,} params, {macs:,} MACs, {sum(x[4] for x in rings)} squares, '
          f'rim radius {rc:.0f}')


if __name__ == '__main__':
    main()
