#!/usr/bin/env python3
"""Draws posts/advent-of-code-2019/intcode.svg: the Intcode machine running each 2019 Intcode day.

One ring per day that ran the Intcode computer: Day 2, Day 5, Day 7 and Day 9.
Each ring is that day's program memory, address 0 at the top and addresses
running clockwise, so a ring's area is in proportion to the program's length.
The thin pale circle is every cell. Each instruction the machine actually
executed sits on the rim as a short band covering its own cells (the opcode
and its parameters), thicker the more often it ran per machine started that
day (so Day 7's 1200 amplifiers count as 1200 runs), and inked by kind:

  add, multiply      #2b2b2b     less than, equals   #5e5e5e
  jumps, halt        #8c8c8c     input, output, relative base   #b0b0b0

The lines inside are the jumps the machine took, from the jumping instruction
to where it landed (any step that did not fall through to the next
instruction), looping inward further the more often it was taken per
machine. The pale hairlines were each taken once per machine at most: Day
5's and Day 9's self-tests skipping ahead, and Day 7's ten phase settings,
each branching from one shared jump to its own amplifier code. The dark plume in Day 9 is the six jumps
of sensor mode's recursive loop, each taken thousands of times per run.

The machine is James's own Intcode computer from
github.com/lazydancer/advent-of-code, 2019/Day-09/intcode.py, the stateful
class he built up over Days 2, 5, 7 and 9. Its instruction table, parameter
modes, relative base, memory beyond the program and pause-on-output are
ported below as directly as a short stdlib script allows, with one hook added
to record each step. (Its unused get() refers to an undefined name; it is left
out.) The runs are what each day's solution asks of it:

  Day 2  the 1202 run (noun 12, verb 2)
  Day 5  the diagnostic program with input 1, then input 5
  Day 7  every phase permutation, the chain for part 1 and the feedback loop
         for part 2, five machines each, with the class's pause-on-output
         carrying the feedback
  Day 9  BOOST in test mode (1) and sensor mode (2)

Day 7 part 2 was unfinished in the 2019 post; it runs here because the Day 9
class is the stateful amplifier the post planned. The four inks follow the
opcode families, not the days, and the labels give the number of opcodes the
machine knew by each day (counting halt), from the day's own solution.

The puzzle inputs are not in this script and cannot be read back from the
picture: it shows only where instructions sit and where jumps land. Run it
with a checkout of the repo:

  python3 aoc2019_intcode.py path/to/advent-of-code
"""
import itertools
import math
import os
import sys

OUT = 'posts/advent-of-code-2019/intcode.svg'
W, H = 870, 300
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"
INK, MID, SOFT, PALE, FAINT = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#dedede'

# opcode -> (parameter count, ink); 2019/Day-09/intcode.py's Instruction subclasses
OPS = {1: (3, INK), 2: (3, INK), 3: (1, PALE), 4: (1, PALE), 5: (2, SOFT), 6: (2, SOFT),
       7: (3, MID), 8: (3, MID), 9: (1, PALE), 99: (0, SOFT)}

# opcodes each day's own solution handled: Day 2 adds, multiplies and halts; Day 5
# (and Day 7's copy) adds input, output, jumps and compares; Day 9 adds the relative base
KNOWN = {'02': 3, '05': 9, '07': 9, '09': 10}


class IntCode:
    """2019/Day-09/intcode.py's IntCode, with on_step called before each instruction."""

    def __init__(self, program, inputs=(), on_step=None):
        self.program = program[:]
        self.inputs = list(inputs)[::-1]
        self.relative_base = 0
        self.memory = {}
        self.output = None
        self.halted = False
        self.pc = 0
        self.on_step = on_step

    def read(self, address):
        return self.program[address] if address < len(self.program) else self.memory.get(address, 0)

    def set(self, address, value):
        target = self.program if address < len(self.program) else self.memory
        target[address] = value

    def _parse_arguments(self, argument_num):
        modes = str(self.program[self.pc]).zfill(5)[:3][::-1]
        arguments = []
        for i in range(argument_num):
            value = self.program[self.pc + i + 1] + (self.relative_base if modes[i] == '2' else 0)
            arguments.append((value, value) if modes[i] == '1' else (self.read(value), value))
        return arguments

    def step(self):
        code = self.program[self.pc] % 100
        n = OPS[code][0]
        a = self._parse_arguments(n)
        nxt = self.pc + n + 1
        if code == 1:
            self.set(a[2][1], a[0][0] + a[1][0])
        elif code == 2:
            self.set(a[2][1], a[0][0] * a[1][0])
        elif code == 3:
            self.set(a[0][1], self.inputs.pop())
        elif code == 4:
            self.output = a[0][0]
        elif code == 5:
            nxt = a[1][0] if a[0][0] != 0 else nxt
        elif code == 6:
            nxt = a[1][0] if a[0][0] == 0 else nxt
        elif code == 7:
            self.set(a[2][1], int(a[0][0] < a[1][0]))
        elif code == 8:
            self.set(a[2][1], int(a[0][0] == a[1][0]))
        elif code == 9:
            self.relative_base += a[0][0]
        else:
            self.halted = True
            nxt = None
        if self.on_step:
            self.on_step(self.pc, code, nxt)
        self.pc = nxt

    def run(self):
        self.output = None
        while not self.halted and self.output is None:
            self.step()
        return self.output

    def execute(self):
        last_output = None
        while not self.halted:
            output = self.run()
            if not self.halted:
                last_output = output
        return last_output

    def input(self, value):
        self.inputs = [value] + self.inputs


class Recorder:
    """Counts how often each instruction ran and each jump was taken, over a day's machines."""

    def __init__(self):
        self.ran, self.jumps, self.machines = {}, {}, 0

    def machine(self, program, inputs=()):
        self.machines += 1
        return IntCode(program, inputs, self)

    def __call__(self, pc, code, nxt):
        self.ran[pc] = (code, self.ran.get(pc, (code, 0))[1] + 1)
        if nxt is not None and nxt != pc + OPS[code][0] + 1:
            self.jumps[(pc, nxt)] = self.jumps.get((pc, nxt), 0) + 1


def load(root, day):
    with open(os.path.join(root, '2019', f'Day-{day}', 'input.txt')) as f:
        return [int(x) for x in f.read().split(',')]


def record(root):
    days = []

    rec = Recorder()
    code = load(root, '02')
    code[1:3] = [12, 2]
    rec.machine(code).execute()
    days.append(('02', len(code), rec))

    rec = Recorder()
    code = load(root, '05')
    for value in (1, 5):
        rec.machine(code, [value]).execute()
    days.append(('05', len(code), rec))

    rec = Recorder()
    code = load(root, '07')
    for phases in itertools.permutations(range(5)):
        signal = 0
        for p in phases:
            signal = rec.machine(code, [p, signal]).run()
    for phases in itertools.permutations(range(5, 10)):
        amps, signal = [rec.machine(code, [p]) for p in phases], 0
        while not amps[-1].halted:
            for amp in amps:
                amp.input(signal)
                out = amp.run()
                signal = signal if out is None else out
    days.append(('07', len(code), rec))

    rec = Recorder()
    code = load(root, '09')
    for value in (1, 2):
        rec.machine(code, [value]).execute()
    days.append(('09', len(code), rec))
    return days


def draw(days):
    R_MAX, CY = 112, 136
    longest = max(n for _, n, _ in days)
    radii = [R_MAX * math.sqrt(n / longest) for _, n, _ in days]
    gap = (W - 2 * sum(radii)) / (len(days) + 1)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'fill="none" stroke-linecap="butt">']
    x = gap
    for (day, n, rec), r in zip(days, radii):
        cx = x + r
        x += 2 * r + gap

        def at(address, radius):
            t = 2 * math.pi * address / n
            return cx + radius * math.sin(t), CY - radius * math.cos(t)

        out.append(f'<circle cx="{cx:.1f}" cy="{CY}" r="{r:.1f}" stroke="{FAINT}" stroke-width="1"/>')

        # jumps, rarest first so the busy ones sit on top
        inner = r - 7
        for (a, b), k in sorted(rec.jumps.items(), key=lambda j: j[1]):
            k /= rec.machines
            (x0, y0), (x1, y1) = at(a + 0.5, inner), at(b + 0.5, inner)
            # a loop dropping inward from both ends; the busier the jump, the deeper it reaches
            reach = 1 - (0.3 + 0.6 * min(1, max(0, math.log10(k)) / 4))
            (c0x, c0y), (c1x, c1y) = at(a + 0.5, inner * reach), at(b + 0.5, inner * reach)
            ink, width = (PALE, 0.7) if k < 1000 else (INK, 1.6)
            out.append(f'<path stroke="{ink}" stroke-width="{width}" d="M{x0:.1f} {y0:.1f}'
                       f'C{c0x:.1f} {c0y:.1f} {c1x:.1f} {c1y:.1f} {x1:.1f} {y1:.1f}"/>')

        # one band per executed instruction, over its own cells
        for pc, (code, k) in sorted(rec.ran.items()):
            cells = OPS[code][0] + 1
            width = 2.5 + 0.8 * max(0, math.log10(k / rec.machines))
            t0 = 2 * math.pi * (pc + 0.15) / n
            t1 = 2 * math.pi * (pc + cells - 0.15) / n
            if code == 99 or (t1 - t0) * r < 1.2:              # halt has no parameters: a dot
                (px, py) = at(pc + cells / 2, r)
                out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{width / 2 + 0.6:.1f}" fill="{OPS[code][1]}"/>')
                continue
            (x0, y0), (x1, y1) = at(pc + 0.15, r), at(pc + cells - 0.15, r)
            out.append(f'<path stroke="{OPS[code][1]}" stroke-width="{width:.1f}" '
                       f'd="M{x0:.1f} {y0:.1f}A{r:.1f} {r:.1f} 0 0 1 {x1:.1f} {y1:.1f}"/>')

        out.append(f'<text x="{cx:.1f}" y="{CY + R_MAX + 28}" text-anchor="middle" font-family="{FONT}" '
                   f'font-size="13" font-weight="600" fill="{INK}">Day {int(day)}</text>')
        out.append(f'<text x="{cx:.1f}" y="{CY + R_MAX + 44}" text-anchor="middle" font-family="{FONT}" '
                   f'font-size="11" font-weight="500" fill="{SOFT}">{KNOWN[day]} opcodes</text>')

    with open(OUT, 'w') as f:
        f.write('\n'.join(out) + '\n</svg>\n')


def main():
    if len(sys.argv) != 2:
        sys.exit('usage: python3 aoc2019_intcode.py path/to/advent-of-code')
    days = record(sys.argv[1])
    draw(days)
    for day, n, rec in days:
        print(f'Day {day}: {len(rec.ran)} instructions ran, {len(rec.jumps)} distinct jumps')


if __name__ == '__main__':
    main()
