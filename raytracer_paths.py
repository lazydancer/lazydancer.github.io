#!/usr/bin/env python3
"""Draws posts/simulating-light/paths.svg: camera rays bouncing through a slice of the scene.

The scene, camera and ray rules are a port of lazydancer/rust-raytracer
(src/main.rs, camera.rs, hittable.rs, material.rs), cut down to one flat plane:
the plane through the camera at (0, 1, 1) and the centres of the two small
spheres, (0, 0, -1) and (1.5, 0, -1.4). Both spheres lie on it as full circles
of radius 0.5; the ground sphere (radius 100) and the metal box cross it as a
line and a quadrilateral, which are drawn from the same intersections.

Each line starts at the camera. Its first leg is the camera's own get_ray for
a pixel the plane passes through in the 700 x 393 image (every 4th one, one
sample, pixel centres); after that it follows ray_color: the closest hit past
t = 0.001 over every object in main.rs's list, then Material::scatter. The red
sphere and the ground are Lambertian (normal + random_in_unit_sphere), the
green sphere is Metal with fuzziness 0.1 and the box is Metal with fuzziness
0.8 (reflect plus fuzz, absorbed if it leaves below the surface), up to
max_depth = 50. A ray that hits nothing leaves the picture. Legs from the
camera to a first hit are pale, legs between two hits dark, and the last leg
of a ray that escapes palest.

What the slice changes: random_in_unit_sphere becomes the same rejection
sampling in the unit disc of the plane, and each normal is the 3D normal from
hittable.rs pushed into the plane and rescaled to length 1, so every ray stays
in the plane. That includes the box's normals, which hittable.rs gives as
(0, 0, 1) for every rectangle, so a fuzzy reflection off a box wall can carry
on through it; the lines inside the box are that, not a drawing error. The gap
at the box's foot is real too: main.rs gives the box no bottom face. The
overhead light (the XZRect at y = 5) does
not cross this plane, so no line ends on it. The random numbers come from a
seeded generator, so the exact paths are one draw, not the render's.

The picture is laid out with world up (projected into the plane) pointing up,
so the ground is the curve along the bottom (the radius-100 sphere's cut, a
circle of radius about 45) and the camera sits above the scene. On the labels, "lambertian" and the two "metal" fuzziness values are the
materials main.rs gives those objects.

Run `python raytracer_paths.py` to redraw.
"""
import math
import random

OUT = 'posts/simulating-light/paths.svg'
W, H = 870, 324
SCALE = 84                        # px per scene unit
CAM_X, CAM_Y = 372, 18            # where the camera sits in the picture
STRIDE = 4                        # draw every 4th pixel along the slice
SEED = 7

INK, MID, PALE, LIGHT, LINE, FRAME = '#2b2b2b', '#5e5e5e', '#8c8c8c', '#b0b0b0', '#cbcbcb', '#dedede'
FONT = "Inter, 'Helvetica Neue', Arial, sans-serif"


# --- vec3.rs ---------------------------------------------------------------
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a): return mul(a, 1 / math.sqrt(dot(a, a)))


# --- main.rs: the world --------------------------------------------------------
LAMB_RED = ('lambertian', None)
LAMB_GREY = ('lambertian', None)
METAL_GREEN = ('metal', 0.1)
METAL_BOX = ('metal', 0.8)

SPHERES = [  # center, radius, material, emits
    ((0.0, 0.0, -1.0), 0.5, LAMB_RED, False),
    ((1.5, 0.0, -1.4), 0.5, METAL_GREEN, False),
    ((0.0, -100.5, -1.0), 100.0, LAMB_GREY, False),
]
RECTS = [  # axis held fixed, k, (lo, hi) on the other two axes in xyz order, material, emits
    ('y', 5.0, (-1.0, 1.0), (-1.0, 1.0), LAMB_GREY, True),       # the light, XZRect
    ('z', -1.5, (-2.0, -1.0), (-0.5, 0.5), METAL_BOX, False),     # box XYRect
    ('z', -0.5, (-2.0, -1.0), (-0.5, 0.5), METAL_BOX, False),     # box XYRect
    ('x', -1.0, (-0.5, 0.5), (-1.5, -0.5), METAL_BOX, False),     # box YZRect
    ('x', -2.0, (-0.5, 0.5), (-1.5, -0.5), METAL_BOX, False),     # box YZRect
    ('y', 0.5, (-2.0, -1.0), (-1.5, -0.5), METAL_BOX, False),     # box top, XZRect
]
AXIS = {'x': 0, 'y': 1, 'z': 2}


# --- camera.rs -----------------------------------------------------------------
LOOKFROM = (0.0, 1.0, 1.0)
LOOKAT = (-0.2, 0.0, -1.0)
IMAGE_W = 700
IMAGE_H = int(IMAGE_W / (16 / 9))
h = math.tan(1.1 / 2)
vw, vh = 16 / 9 * 2 * h, 2 * h
cw = unit(sub(LOOKFROM, LOOKAT))
cu = unit(cross((0.0, 1.0, 0.0), cw))
cv = cross(cw, cu)
HORIZ, VERT = mul(cu, vw), mul(cv, vh)
LLC = sub(sub(sub(LOOKFROM, mul(HORIZ, 0.5)), mul(VERT, 0.5)), cw)


def get_ray(s, t):
    return LOOKFROM, sub(add(add(LLC, mul(HORIZ, s)), mul(VERT, t)), LOOKFROM)


# --- the slice -------------------------------------------------------------------
N = unit(cross(sub(SPHERES[0][0], LOOKFROM), sub(SPHERES[1][0], LOOKFROM)))
AX_UP = unit(sub((0.0, 1.0, 0.0), mul(N, N[1])))                # world up, in the plane
AX_SIDE = cross(AX_UP, N)
if dot(sub(SPHERES[1][0], LOOKFROM), AX_SIDE) < 0:           # green sphere to the right
    AX_SIDE = mul(AX_SIDE, -1)


def in_plane(v):
    return sub(v, mul(N, dot(v, N)))


def to_px(p):
    d = sub(p, LOOKFROM)
    return CAM_X + SCALE * dot(d, AX_SIDE), CAM_Y - SCALE * dot(d, AX_UP)


# --- hittable.rs ------------------------------------------------------------------
def hit_sphere(c, r, orig, d, tmin, tmax):
    oc = sub(orig, c)
    a, b, cc = dot(d, d), dot(oc, d), dot(oc, oc) - r * r
    disc = b * b - a * cc
    if disc <= 0:
        return None
    for t in ((-b - math.sqrt(disc)) / a, (-b + math.sqrt(disc)) / a):
        if tmin < t < tmax:
            p = add(orig, mul(d, t))
            return t, p, mul(sub(p, c), 1 / r)
    return None


def hit_rect(axis, k, r1, r2, orig, d, tmin, tmax):
    i = AXIS[axis]
    if d[i] == 0:
        return None
    t = (k - orig[i]) / d[i]
    if t < tmin or t > tmax:
        return None
    j1, j2 = [n for n in range(3) if n != i]
    a, b = orig[j1] + t * d[j1], orig[j2] + t * d[j2]
    if a < r1[0] or a > r1[1] or b < r2[0] or b > r2[1]:
        return None
    return t, add(orig, mul(d, t)), (0.0, 0.0, 1.0)      # hittable.rs uses (0, 0, 1) for every rect


def world_hit(orig, d, tmin=0.001, tmax=math.inf):
    best = None
    for c, r, mat, emit in SPHERES:
        h_ = hit_sphere(c, r, orig, d, tmin, tmax)
        if h_:
            tmax, best = h_[0], (*h_, mat, emit)
    for axis, k, r1, r2, mat, emit in RECTS:
        h_ = hit_rect(axis, k, r1, r2, orig, d, tmin, tmax)
        if h_:
            tmax, best = h_[0], (*h_, mat, emit)
    return best


# --- material.rs, in the plane ------------------------------------------------------
def random_in_unit_disc(rng):
    while True:
        x, y = rng.random() * 2 - 1, rng.random() * 2 - 1
        if x * x + y * y < 1:
            return add(mul(AX_SIDE, x), mul(AX_UP, y))


def scatter(mat, d, normal, rng):
    kind, fuzz = mat
    if kind == 'lambertian':
        return add(normal, random_in_unit_disc(rng)), True
    v = unit(d)
    reflected = sub(v, mul(normal, 2 * dot(v, normal)))
    out = add(reflected, mul(random_in_unit_disc(rng), fuzz))
    return out, dot(out, normal) > 0


def trace(orig, d, rng, depth=50):
    """ray_color, keeping the path instead of the colour. Returns points and how it ended."""
    pts = [orig]
    while depth > 0:
        h_ = world_hit(orig, d)
        if h_ is None:
            pts.append(add(orig, mul(unit(d), 30)))
            return pts, 'escaped'
        t, p, normal, mat, emit = h_
        pts.append(p)
        if emit:
            return pts, 'light'
        normal = unit(in_plane(normal))
        d, bounce = scatter(mat, d, normal, rng)
        if not bounce:
            return pts, 'absorbed'
        orig, depth = p, depth - 1
    return pts, 'depth'


def camera_rays():
    """Pixel centres along the line where the plane crosses the image."""
    base, ns, nt = dot(sub(LLC, LOOKFROM), N), dot(HORIZ, N), dot(VERT, N)
    rays = []
    for i in range(0, IMAGE_W, STRIDE):
        s = (i + 0.5) / (IMAGE_W - 1)
        t = -(base + s * ns) / nt
        if 0 <= t <= 1:
            rays.append(get_ray(s, t))
    return rays


# --- cross-sections for drawing -----------------------------------------------------
def rect_slice(axis, k, r1, r2):
    """The segment where a rectangle meets the plane, or None."""
    i = AXIS[axis]
    j1, j2 = [n for n in range(3) if n != i]
    corners = []
    for a, b in ((r1[0], r2[0]), (r1[1], r2[0]), (r1[1], r2[1]), (r1[0], r2[1])):
        p = [0.0, 0.0, 0.0]
        p[i], p[j1], p[j2] = k, a, b
        corners.append(tuple(p))
    pts = []
    for p, q in zip(corners, corners[1:] + corners[:1]):
        sp, sq = dot(sub(p, LOOKFROM), N), dot(sub(q, LOOKFROM), N)
        if sp * sq < 0:
            pts.append(add(p, mul(sub(q, p), sp / (sp - sq))))
    return pts if len(pts) == 2 else None


def fmt(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def main():
    rng = random.Random(SEED)
    paths = [trace(o, d, rng) for o, d in camera_rays()]

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'fill="none" stroke-linecap="round" stroke-linejoin="round">',
           f'<defs><clipPath id="f"><rect width="{W}" height="{H}"/></clipPath></defs>',
           '<g clip-path="url(#f)">']

    # the camera's first legs palest, legs between two hits darkest, legs that leave the scene light
    legs = {'camera': [], 'between': [], 'out': []}
    for pts, how in paths:
        px = [to_px(p) for p in pts]
        for n, (a, b) in enumerate(zip(px, px[1:])):
            kind = 'out' if (how == 'escaped' and n == len(px) - 2) else 'camera' if n == 0 else 'between'
            legs[kind].append(f'M{fmt(a[0])} {fmt(a[1])}L{fmt(b[0])} {fmt(b[1])}')
    for kind, ink, wdt in (('out', FRAME, 0.45), ('camera', LINE, 0.5), ('between', MID, 0.6)):
        out.append(f'<path stroke="{ink}" stroke-width="{wdt}" d="{"".join(legs[kind])}"/>')

    # ground: the part of the radius-100 sphere's circle that is in frame
    gc, gr = SPHERES[2][0], SPHERES[2][1]
    centre = sub(gc, mul(N, dot(sub(gc, LOOKFROM), N)))
    rr = math.sqrt(gr * gr - dot(sub(gc, centre), sub(gc, centre)))
    cx, cy = to_px(centre)
    a0 = math.atan2(CAM_Y - cy, CAM_X - cx)
    pts = []
    for k in range(-60, 61):
        a = a0 + k * 0.003
        pts.append(f'{fmt(cx + rr * SCALE * math.cos(a))} {fmt(cy + rr * SCALE * math.sin(a))}')
    out.append(f'<path stroke="{INK}" stroke-width="1.4" d="M{"L".join(pts)}"/>')

    # box
    segs = [rect_slice(*r[:4]) for r in RECTS[1:]]
    d = ''.join(f'M{fmt(to_px(s[0])[0])} {fmt(to_px(s[0])[1])}L{fmt(to_px(s[1])[0])} {fmt(to_px(s[1])[1])}'
                for s in segs if s)
    out.append(f'<path stroke="{INK}" stroke-width="1.4" d="{d}"/>')

    # spheres
    for c, r, _, _ in SPHERES[:2]:
        x, y = to_px(c)
        out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r * SCALE)}" fill="#fff" stroke="{INK}" stroke-width="1.4"/>')
    out.append('</g>')

    x, y = to_px(LOOKFROM)
    out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="4" fill="{INK}"/>')
    labels = [(x + 12, y + 4, 'start', 'camera')]
    for c, r, (kind, fuzz), _ in SPHERES[:2]:
        lx, ly = to_px(c)
        labels.append((lx, ly + 4, 'middle', kind if fuzz is None else f'metal {fuzz:g}'))
    box = [to_px(p) for s_ in segs if s_ for p in s_]
    labels.append((min(p[0] for p in box) - 10, sum(p[1] for p in box) / len(box) + 4, 'end',
                   f'metal {RECTS[1][4][1]:g}'))
    for lx, ly, anchor, text in labels:
        out.append(f'<text x="{fmt(lx)}" y="{fmt(ly)}" text-anchor="{anchor}" font-family="{FONT}" font-size="12" '
                   f'font-weight="600" fill="{MID}" stroke="#fff" stroke-width="4" paint-order="stroke">{text}</text>')
    out.append('</svg>')
    with open(OUT, 'w') as f:
        f.write('\n'.join(out) + '\n')

if __name__ == '__main__':
    main()
