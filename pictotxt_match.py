#!/usr/bin/env python3
"""Draws posts/pictures-to-text/match.svg: a strip of the finch, cut into cells, over the characters it becomes.

pictotxt cuts a greyscale image into cells the size of one character (8 x 16 px,
from DroidSansMono at 13px), and swaps each cell for whichever of its 95
characters (letters, digits, punctuation and space) has the smallest summed
squared difference from it, pixel by pixel. The same rule runs here on the
README's input, examples/step1.png, a Matplotlib plot of the finch, cropped to
inside the plot's frame. The last three of its 13 rows of cells are drawn:
the image's pixels along the top, and the bitmap of the character chosen for
each cell underneath. Greys are rounded to the nearest of the site's inks.

Pillow cannot be used here, so the 95 character bitmaps are embedded below.
They were rendered as src/pictotxt.py renders them, with Pillow 12.3 and the
repo's fonts/DroidSansMono/DroidSansMono.ttf (getbbox('j') standing in for
getsize('j'), which newer Pillow has dropped):

    img = Image.new('L', (8, 16), color=255)
    ImageDraw.Draw(img).text((0, 0), char, font=font, fill=0)

The finch is read straight from a checkout of the pictotxt repo:

    python pictotxt_match.py path/to/pictotxt
"""
import base64
import string
import struct
import sys
import zlib

OUT = 'posts/pictures-to-text/match.svg'
CHARS = string.ascii_letters + string.digits + string.punctuation + ' '     # src/pictotxt.py
CW, CH = 8, 16                               # one character cell, in image pixels
CROP = (34, 11, 251, 228)                    # inside the plot's frame in step1.png
SHOW = range(10, 13)                         # the rows of cells drawn
W, H = 870, 344
S, GAP = 3, 2                                # px per image pixel, px between cells
TOP, BETWEEN = 10, 28
INKS = [(43, '#2b2b2b'), (94, '#5e5e5e'), (140, '#8c8c8c'), (176, '#b0b0b0'),
        (203, '#cbcbcb'), (222, '#dedede'), (239, None), (255, None)]     # None: left as the cell's ground
GROUND = '#efefef'
INK = '#2b2b2b'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"

# 95 bitmaps of 8 x 16 grey bytes, in CHARS order, zlib-compressed
GLYPHS = '''
eNrVmnlYlFUXwF8QARkGEBgGEGQQURCQTQhRU8RUIMVERAJcItRE8PGhL0gQy0pIKlPMJbUsBS23VAJT00rN3BLFBUMy
RPZYZFhnmDnfufe+mpYbM6N93/1jfvPeZc57t3POPXcAupm+9TESzegEKD4lv9V3M8ubvhjgeIi7p1kqtAu2AISnQqPW
L3DKJBUgS2w55d1U6Hbirv6NxTwz+pq+2o4Mba71Xor8HmCTO/Iivpsl8hDABg/ki7drPbFcuNuJ1tdY2ugqFGUBbLU+
qagoBRj5Ecu238M4/GO+mu1Z5Z+FAMpVTgLLVaqJ2uL9T1YGGQ1+Exka2fZHf2+Q90AZy7yhiqsF+Jw84zgsx/KJ0e0V
rqT+eCP3td6a637LXGvLBR0AseHShhGLQaZzGd/LCco4ASZLfL7O6sVNqVf+fhKg7Q2J4YAtqkja399wsAIp2QD1CIXW
FfLpY8OZixMfuEIeQ82kulDnXtoeFfBaHJTp4/wP3Qow8ADugUSoEt4AuGXj7LYJ6+17XsZ6oSMwwPkvtK0CuNhT/p19
PXSutAdlSl/LPqGXHi6nR9FDmGUvDLyFHFHTGjQHuR9g/XDkBZz/51i9B7H7aeniB+Wedjacw74teCLOHmBo4Biu0lAP
+/EBmbtcJbrZ7GtgNxmwFqDzpuKqyTGAcit9m/cfJTxqyUMpeylcBlFvy16K6cLnzMlxZJVG9TH6gJbPLxHlsXpHzYpY
u42S2m53/oizQTL7NkMtRjoaGA6I1djyz47v57nNdDJkD2jxDm4xL82eBjMzwfPn7FiIzQbvYw+jxl6g57Zntf4fnGoj
LWxS5bio4tuqRyxBvXcb4IAYTgix7BLXWc41ARSIAYJea6sZgXavPlpkk9ypOfk9cuyY/ZskZfbvKG//Lj3Y/nHZzP7d
tZ9qakW0P9SeEPvj+Bj748bbnzTvh9uz7qYdERttDVAz7TBPbpX+gTTpYvku8EhqTP9PMhN6YZ9TpslkP7YArLXfwWZ3
+1CLDPYqF/p9BnD4FjT6rkctaiUQz5OpIbB5JuPeQCp+pImuWJxJdmIgvyP/xtU8d9s0AHkz+cvGVhs1uP6KHr7PNiH1
fwV4B+mZrChxQP4yWOCxTnP7b7+tEqCsZ3WXJRqHzAkAr88FcN8FcNlMdsWc9Nfn23TqHqx5xe08YaO1uwan37Qa3KLh
4NgxB297OsPyRSkfHIh3r395986ZSza/WuBy8w//kGsb3rIBGOQGRe7BqAdCQGGUrjn3y2kN+l6hAIW9r+3uS/yiVR7i
46Skw4xNfGKIwzYyUFZ1J01/hwoR+iZv+co0Jf+ANa7xMt1qZX80chmTAD6YDOCGOrjBuLbIiqz/WSsWvUlqnh026Dfa
xP951vS5L/BDCbk2ZJZ2Cp1OqvQC8WKxWC+Nfi2yKaETPCCfQBH0Hs1NDVMS7HGV0sdBQmyQqEaPlbaTKI+NFN8mnJ8V
TjqisCzJCUJ+7wJNApyHOA7TpyA3Oy6VrgqEfFuiK3WqZ8ynXc9WVXoJx2mZB11FNsnLI4YjsVt5YsrayDmknOPG1dPy
ujSHdlpexxWR5/oU0zZSbuB/Qo3+/xBgaDjkNHynm1J8a2sjuMyjuVXcGTYHXBXlLe48fw5axPilbmZJ9WEcse2eegLv
ajX63+u5nYSN5euN1rP+rzGTUVZxZykVWocpb3IXKTMsu0q4+uuZvbaS9sKAAjW6P4MOMHKeVCpFOzpjAZ+/4J7yDL5c
dk/+nfp8e1VTFmnfBzkKf68Vyav3uyTlUXx5xwPKA9Xc8euddG1XoJox3lZ1/CfoMl9Lcy9xlZQnuC4I5IzhBlcD7QeN
QS7Kxa1ijD6AVX7NF0jFEitd21mg+vzjfB41fgRJIqyWSvMfXk/llGrAcUa7ybeQd1hO95gqwNfbrd4U6J3sFpu1fgPp
D3Ulka4KqHPTNwu7oYbsCPRhD4qvE16z+IE8Nw4g59uIN8e+TsvFIqriImaVGR9h9ddLpKzdmDmMZUbfqT7+YSpyEtt/
qWR9hKgsvoBD32m6Vl2BOA7ApV9dQeBgaBhiX1cwxVGaP79PXUFY1JH0HMJPMsaWEp6fOBAIu8xCKWF0BlL19Y/xpSJc
xxaOHZTWC9dSGlcMlBMKYPZmxlIXRojOZLxsywiT1Vj/N4INes/tAIVr0LVC9yQ4ro1nr8OGrWvssew2d3m5F6mkfXQt
/3xCuwLgkGGrwi2kpNAjCdsH9eo9V434mx2n1SeuEbm3o3AwnmPt0NfYKmH8YhCh7LxrOqmnbZfWSeopWLv9cB+fbv+P
8P0/y/rfq431P5H2X+sFdkLItWiiVHiOaGFGM7TjsfLdOR2b+DbkpvYLzinIzwGSQwjll5yySDmnvVJJylslXwItz7Vs
plT6JrH6x3peUbn/14JNDJzxN7yTKivy0Ob35n2JBJd8etpRrnOyfo/175h7HH9U6Q9Nm2+0Xg+NgcYA0542826rLH4L
1e9ciVwqHb9YKlWqrIdVTGcF1MmRn9F7NM/pkoMf11VB/KFv8PzvEVF22QvH49oLRpaxTSrLn05DN4NW54twtH/rUSM3
Rx38/gsYV0M/Yygq4iN9oUof94fC6uy6idT/Tw8m/j/87Ctiq0wSoUb/RXTl5AQNpdto+bzpNLydmLU0AYJjIWzXtgm1
4QHK53494/nFqrmnrBubxNFX9iwyB7D0g2ZH3BxDp2OMPExl+ReFGGPNs2uB5GBolaCj32a/O5l2qMDKgrqebWZjaM1F
UZJ9iGKL2q/t0E8ajS738ymQ447jdl7/sqryl/rikvvT9FDnwA3o40fieIsaTpsSdzZmrs8aGhAy9VU8vfV3kq3/LgVa
M2nYbJqX49RK8LuIutzyoR/S3LSx9NxzzJKOSmPf7aSFciu/f1R+gY6ZQgsS2Fw8vOGqGM24Iy6E1BiQa13DzekFzdxN
jMkOALk2ewYnLE97GeDd4Q3FVvhdFmckWqaOAm6bTM/vtX7elPsS9/Pn+W947nlCqpZ+HiWwJdc3b+e0FxmeYnm+n1Hc
FhZSRkZTpPi1EWS6N9AwjCuz+Vq6eC8SoLJ4xQYPIzt0v5VpZ7rOGPC61ymXunkr7Ymk8Tq2zL1UXhy4jpX/ZxpU75FC
Ub9PoDqwt6FjhlKdEVAGsjDdCj/Kyw40bNfpdXAXYXIC7EAeG9RGGY+91dcWlNLQGx/e26HO9dMaHfxF3MPp89nzbD5q
P9VYaEfCYG2tylOiL1newijeNr0GsK1B+YsZ3g3GioRuOep0/1Sg0KQc4IrF1hYZbvSZ/D2AJNnBIhr9XJ3wlrYxKSzu
tc0fwBnX/CbUSFmelXXeK3F7plhbJslVll5DrtX07fn+sbN3szGL3X40lqJLkke5sz+bZn92A3layKzutPlq+T/1Yb1F
C3D840PaagbgfW8UbuYwlFA46MzOYWjXWsKdDFE1Qlis4qb7ajyDYBz6S4zHeyztapyQgMsl0ET0ilR1+Q3TTK3J/psZ
1X6BnD/MML68FPVLL1Rpn/kBjE1SVnr5oDYMMPeMfYm1mYjj3qlsX0HOIftNzab+odYIDI1nHJfCOIXFmWAWH9RZwN+C
p+3628mFX5Xj3lRH+m/coWUC6lte3NSPZOhX5/nBM0ynXoB1JH6ZmQHhP8HPAm0DASfAiwWHxipXsj4cIA9N/CQ9HUFP
PUETrEyDqRhyhLlfwSB0hWHk5U4L1QQnUzemIVxfl4QKF0Ym5Z5Dv3biByx/dd9AStjQx44NdPKr5l+zdim4T3ZWJa8a
gvow3kLHerH8r9/rZtrk4XsJFn4EoqavYioc2sGicXvMvE8ANnsM2efI3N5YFl0vcdru4f0Lnr62OJV+HwRXXBXOpYeD
IPxr2OPheVzl4S/2E7oQszM1XplOAqlR6ZCF4V84L0pzK0NuFumVg8OefabFScHlWnUJ0aCY4D8Osu3Km5dwy6Az1tQq
+pTdXjUWgBd/exjER/ZmfgzPNDUNoyEnZQDbdxsHs1sW5n2BTJtdjFdyLMbYqcVflHuxQBWs82DumWJEJq9R/D/tjvWb
O4u1h8lJ/A2g8a+8ApjHrxFPxrw+/DPvcLzC3LU649NMbyTQ35s3vevJJLN4djPEbcaP+p6j/EO97KGr9IDI8Vw5eZ0l
AcsR1X5VRyYqnsU8HLzIR+A/v4cdArLtff6RTzzRYvhX06vOjG5s3utMmp6mtPPEzSbWuBET/A8kpfus+6h6ktswvzPX
hz37MEV63Ja5NWHLWaDEmHV7YQJzUkzYmWNFqKY79mL6/VS3XnfTNF4PRCQ9up6Eeap12iz8mj9BbcnfUf/23JjRZ3G4
owZ/S9Sf4Xh2t3c9YnA+q3Vm9OhzfPAy6qmtrg7ilwp8HvqscXnBvPb5xmVmOVuVayXJbMVVOwwjG2+dJAnv4fa6TCdm
sWP8Bc0IftfZ0CIG5ew8J2+ewiv8DDauuRJqat4YcYu+j879Qd7KMJoNV8QX1bJ+s53tg0pBOWq9EvLc5btpKCVh2yv7
vnUbGLl90fOXzK8XTMhP8CvWa102ZfWql46m9EuM8flzNf8nrFbXHCWQ/0lURg908T2iwgts0BaYUQ7jn9Ul/3tPmO7o
j2YT/o+FvH65q2/u6J+7+uiOfoJc3zv6S3X3C64IBHeuNvU0wXt+7wmTC4tgF4xn3RlTGEP+anphBFz1xAPfDOxs+A6o
7ItqoND1mTgC6qQ+LA15fM0yU/7W7KRH27/6yh1zLLfT5dSvHu77ww2NO3b9PpqeDxdw/sy/qBk3597yv+rn9vuTeahz
xNufRO7f/amnxcecwiR89K64B3+JYMz/mc+Ep++cGhp4uGTP0YOYV6L0vnK+/tUeNGqRbJehEe8m1mTMkY4PoWOFbKu7
+Yfw/5r+C9z5tuA=
'''


def glyphs():
    data = zlib.decompress(base64.b64decode(''.join(GLYPHS.split())))
    n = CW * CH
    return {c: data[i * n:(i + 1) * n] for i, c in enumerate(CHARS)}


def read_png(path):
    """A greyscale copy of an 8-bit, non-interlaced PNG, as Pillow's convert('L') makes it."""
    with open(path, 'rb') as f:
        data = f.read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', 'not a PNG'
    pos, idat = 8, b''
    while pos < len(data):
        size, kind = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + size]
        if kind == b'IHDR':
            w, h, depth, colour, _, _, interlace = struct.unpack('>IIBBBBB', body)
            assert depth == 8 and interlace == 0 and colour in (0, 2, 4, 6), 'unsupported PNG'
        elif kind == b'IDAT':
            idat += body
        pos += size + 12
    bpp = {0: 1, 2: 3, 4: 2, 6: 4}[colour]
    raw, stride = zlib.decompress(idat), w * bpp
    rows, prev = [], bytearray(stride)
    for y in range(h):
        kind, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b, c = prev[i], prev[i - bpp] if i >= bpp else 0
            if kind == 1:
                line[i] = (line[i] + a) & 255
            elif kind == 2:
                line[i] = (line[i] + b) & 255
            elif kind == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif kind == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    if colour in (0, 4):                         # grey, alpha ignored as convert('L') ignores it
        return [list(r[::bpp]) for r in rows]
    return [[(r[i] * 19595 + r[i + 1] * 38470 + r[i + 2] * 7471 + 0x8000) >> 16 for i in range(0, stride, bpp)]
            for r in rows]


def match(cell, glyph):
    """The character whose bitmap is closest, by summed squared difference; the first wins a tie."""
    return min(glyph, key=lambda c: sum((a - b) ** 2 for a, b in zip(glyph[c], cell)))


def tone(v):
    return min(INKS, key=lambda ink: abs(ink[0] - v))[1]


def main(repo):
    image = read_png(f'{repo}/examples/step1.png')
    x0, y0, x1, y1 = CROP
    image = [row[x0:x1] for row in image[y0:y1]]
    cols, rows = len(image[0]) // CW, len(image) // CH       # the remainder is dropped, as slice_image does
    glyph = glyphs()
    cells = [[[image[r * CH + j][c * CW + i] for j in range(CH) for i in range(CW)] for c in range(cols)]
             for r in range(rows)]
    text = [[match(cell, glyph) for cell in row] for row in cells]

    step = CW * S + GAP
    left = W - cols * step + GAP
    band = len(SHOW) * (CH * S + GAP) - GAP
    ground, runs = [], {}                        # cell squares; ink -> one stroke per run of pixels

    def draw(top, bitmaps):
        for k, r in enumerate(SHOW):
            for c in range(cols):
                x, y = left + c * step, top + k * (CH * S + GAP)
                ground.append(f'M{x} {y}h{CW * S}v{CH * S}h{-CW * S}z')
                px = bitmaps(r, c)
                for j in range(CH):
                    i = 0
                    while i < CW:
                        ink, n = tone(px[j * CW + i]), 1
                        while i + n < CW and tone(px[j * CW + i + n]) == ink:
                            n += 1
                        if ink:
                            runs.setdefault(ink, []).append(f'M{x + i * S} {y + j * S + S / 2:g}h{n * S}')
                        i += n

    draw(TOP, lambda r, c: cells[r][c])
    draw(TOP + band + BETWEEN, lambda r, c: glyph[text[r][c]])

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">']
    out.append(f'<path fill="{GROUND}" d="{"".join(ground)}"/>')
    for ink, ds in runs.items():
        out.append(f'<path stroke="{ink}" stroke-width="{S}" d="{"".join(ds)}"/>')

    def label(text, y):
        out.append(f'<text x="{left - 14}" y="{y:.1f}" text-anchor="end" font-family="{FONT}" '
                   f'font-size="13" font-weight="600" fill="{INK}">{text}</text>')

    label(f'{CW} × {CH} px cells', TOP + band / 2 + 4.5)
    label(f'closest of {len(CHARS)} characters', TOP + 2 * band + BETWEEN - band / 2 + 4.5)

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(''.join(out) + '</svg>\n')
    print('\n'.join(''.join(row).rstrip() for row in text))
    print(f'{OUT}: {cols} x {rows} cells, rows {SHOW.start}-{SHOW.stop - 1} drawn')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
