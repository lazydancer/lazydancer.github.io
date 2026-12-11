#!/usr/bin/env python3
"""Draws posts/advent-of-code-2018/metal.svg: the Day 19 program at three levels.

Three strips, one cell per instruction, read from James's own files in his
advent-of-code repo:
  - Elfcode: the 36 lines listed in the comment block at the end of
    2018/Day 19/elf.c (the "#ip 3" program).
  - C: the 36 labelled statements L00-L35 in 2018/Day 19/elf.c, one per
    Elfcode line, so this strip sits straight under the first.
  - x86-64: the 46 instructions in 2018/Day 19/asmb/fib.asm from the "L00"
    line down to "end:". Each belongs to the Elfcode line named in its
    "; Lnn:" comment (or to the one before, if it has no such comment). The
    register setup above it and the print/exit code after "end:" are left out.
The grey wedges join each C statement to the machine instructions it became.
The arcs underneath are fib.asm's jumps (jmp, je, jg), drawn from the jump to
its label; dark arcs go backwards and make the loops, pale ones go forwards,
and the open box on the right is "end:".

Cells are shaded by what the instruction does, from the opcode or mnemonic
alone: set/mov palest, add/mul next, compare (eq/gt, ==/>, cmp/setcc/movzx)
darker, and jumps darkest. Elfcode has no jump instruction (a jump is any
write to the ip register), so its strip has no dark cells. No operand,
register or constant is drawn.

    python3 aoc2018_metal.py path/to/advent-of-code
"""
import os
import re
import sys

OUT = 'posts/advent-of-code-2018/metal.svg'
W, H = 870, 304
LEFT, RIGHT = 92, 826                 # the strips run between these
END_X = 846                           # the "end:" box
ROW_H, GAP = 22, 2.4
ELF_Y, C_Y, ASM_Y = 20, 50, 122
INK, MID, PALE, LIGHT, LINE, FRAME, WASH = ('#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0',
                                            '#cbcbcb', '#dedede', '#efefef')
SHADE = {'set': FRAME, 'arith': LIGHT, 'compare': MID, 'jump': INK}
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


def read(root, path):
    with open(os.path.join(root, path), encoding='utf-8') as f:
        return f.read()


def elfcode(src):
    """Opcode kind of each line in elf.c's '#ip 3' comment block."""
    block = src[src.index('#ip'):]
    ops = [m.group(2) for m in re.finditer(r'^(\d+) (\w+) \d+ \d+ \d+\s*$', block, re.M)]
    kind = {'add': 'arith', 'mul': 'arith', 'set': 'set', 'eqr': 'compare', 'gtr': 'compare'}
    return [kind[op[:3]] for op in ops]


def c_lines(src):
    """Kind of each labelled C statement L00..L35."""
    out = []
    for m in re.finditer(r'^\s*L(\d+):\s*(.*?)\s*(?://.*)?$', src, re.M):
        assert int(m.group(1)) == len(out)
        s = m.group(2)
        if 'goto' in s:
            out.append('jump')
        elif '==' in s or '>' in s:
            out.append('compare')
        elif '+' in s or '*' in s:
            out.append('arith')
        else:
            out.append('set')
    return out


def assembly(src):
    """(elfcode line, kind, jump target label or None) per instruction, and label -> index."""
    lines = src.splitlines()
    start = next(i for i, l in enumerate(lines) if re.search(r';\s*L00:', l))
    instrs, labels, cur = [], {}, None
    for l in lines[start:]:
        if l.startswith('end:'):
            labels['end'] = len(instrs)
            break
        m = re.match(r'^\s*(?:(l\d+):)?\s*([a-z]+)\s+([^;]*?)\s*(?:;(.*))?$', l)
        if not m:
            continue
        label, mnem, args, comment = m.groups()
        if label:
            labels[label] = len(instrs)
        ref = re.search(r'L(\d+):', comment or '')
        if ref:
            cur = int(ref.group(1))
        if mnem.startswith('j'):
            kind, target = 'jump', args.strip()
        elif mnem == 'cmp' or mnem.startswith('set') or mnem == 'movzx':
            kind, target = 'compare', None
        elif mnem in ('add', 'sub', 'imul'):
            kind, target = 'arith', None
        else:
            kind, target = 'set', None
        instrs.append((cur, kind, target))
    return instrs, labels


def main(root):
    elf = elfcode(read(root, '2018/Day 19/elf.c'))
    c = c_lines(read(root, '2018/Day 19/elf.c'))
    asm, labels = assembly(read(root, '2018/Day 19/asmb/fib.asm'))
    assert len(elf) == len(c) == 36 and asm[-1][0] == 35

    def cells(n):
        pitch = (RIGHT - LEFT) / n
        return [(LEFT + i * pitch + GAP / 2, pitch - GAP) for i in range(n)]

    ec, ac = cells(len(elf)), cells(len(asm))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'fill="none" stroke-linecap="round" stroke-linejoin="round">']

    # wedges: C statement -> its machine instructions
    span = {}
    for i, (line, _, _) in enumerate(asm):
        span.setdefault(line, [i, i])[1] = i
    cb = C_Y + ROW_H
    for line, (a0, a1) in span.items():
        x0, w = ec[line]
        ax0, ax1 = ac[a0][0], ac[a1][0] + ac[a1][1]
        out.append(f'<path fill="{WASH}" d="M{x0:.1f} {cb}H{x0 + w:.1f}L{ax1:.1f} {ASM_Y}'
                   f'H{ax0:.1f}Z"/>')

    def strip(y, xs, kinds):
        for (x, w), k in zip(xs, kinds):
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{ROW_H}" rx="2" '
                       f'fill="{SHADE[k]}"/>')

    strip(ELF_Y, ec, elf)
    strip(C_Y, ec, c)
    strip(ASM_Y, ac, [k for _, k, _ in asm])

    # the jumps, as arcs under the machine strip
    y0 = ASM_Y + ROW_H + 3
    centre = [x + w / 2 for x, w in ac]
    ex = END_X
    out.append(f'<rect x="{ex - 6:.1f}" y="{ASM_Y + 0.6}" width="12" height="{ROW_H - 1.2}" rx="2" '
               f'stroke="{PALE}" stroke-width="1.2"/>')
    pitch = (RIGHT - LEFT) / len(asm)
    arcs = []
    for i, (_, _, target) in enumerate(asm):
        if target is None:
            continue
        j = labels[target]
        x1, x2 = centre[i], (ex if target == 'end' else centre[j])
        back = j <= i
        depth = 10 + 2.85 * abs(x2 - x1) / pitch
        arcs.append((back, x1, x2, depth))
    arcs.sort()                                  # pale forward arcs first, dark loops on top
    heads = set()
    for back, x1, x2, depth in arcs:
        ink, sw = (INK, 1.4) if back else (PALE, 1.15)
        cy = y0 + depth * 4 / 3
        out.append(f'<path stroke="{ink}" stroke-width="{sw}" '
                   f'd="M{x1:.1f} {y0}C{x1:.1f} {cy:.1f} {x2:.1f} {cy:.1f} {x2:.1f} {y0 + 5.5}"/>')
        if (x2, back) not in heads:
            heads.add((x2, back))
            out.append(f'<path fill="{ink}" d="M{x2:.1f} {y0}l3.2 6.5h-6.4z"/>')

    def label(text, x, y, anchor='start', size=12, weight=600, ink=INK):
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{ink}">{text}</text>')

    for name, y, n in (('Elfcode', ELF_Y, len(elf)), ('C', C_Y, len(c)), ('x86-64', ASM_Y, len(asm))):
        label(name, 14, y + ROW_H / 2 + 4.2)
        label(str(n), LEFT - 10, y + ROW_H / 2 + 4.2, 'end', 11, 500, PALE)

    with open(OUT, 'w') as f:
        f.write(''.join(out) + '</svg>\n')
    print(f'{OUT}: {len(elf)} Elfcode, {len(c)} C, {len(asm)} x86-64, {len(arcs)} jumps '
          f'({sum(a[0] for a in arcs)} back), deepest arc to y {y0 + max(a[3] for a in arcs):.0f}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
