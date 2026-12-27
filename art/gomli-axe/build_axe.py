"""Builds the model and textures for Gomli's axe. Run: python build_axe.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, export, fill, grid, join, paint_all, smooth, through, turn_round  # noqa: E402

OUT = os.path.join(HERE, "output")
UV = {}
# The head is drawn on a plan. This turns plan positions into centimetres from its middle, at the bottom of the head.
K, MID, LOW = .0567, 399, 632
TALL = (LOW - 95) * K
HANDLE = 96.0


def at(x, y):
    return (np.asarray(x, float) - MID) * K, (LOW - np.asarray(y, float)) * K


# ---------- blades ----------

FACE, EDGE = .40, .52
SIDE = 20.0
ARC_Y, ARC_X = [155, 260, 350, 400, 470, 550, 660], [637, 668, 685, 688, 684, 667, 637]
RIM_Y, RIM_X = [82, 130, 180, 290, 400, 510, 620, 690, 740], [661, 681, 698, 724, 733, 727, 703, 683, 664]
NICKS = [(232, 3.2, 5), (357, 5.0, 7), (455, 2.4, 4), (571, 4.4, 7)]
HOLES = [[(503, 245), (541, 245), (578, 245), (541, 316)], [(541, 372), (578, 448), (541, 448), (497, 448)]]


def blade_uv(x, z):
    return UV["blade"](z + 6.5, np.abs(x) - 2.6)


def wall(loop, half, inward=False):
    """The thin side of a plate, following a closed outline."""
    p = np.array(loop + loop[:1], float)
    x, z = at(p[:, 0], p[:, 1])
    run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
    parts = []
    mx, mz = x[:-1].mean(), z[:-1].mean()
    for i in range(len(x) - 1):
        P = np.array([[(x[j], y, z[j]) for j in (i, i + 1)] for y in (half, -half)])
        d = np.array([z[i + 1] - z[i], 0, x[i] - x[i + 1]])
        d /= np.linalg.norm(d)
        # The outline runs clockwise on the plan, so outwards is always on the same side.
        uv = UV["iron"](.2 + np.array([[run[i], run[i + 1]]] * 2) * 14 / run[-1], np.array([[.4] * 2, [.4 + 2 * half] * 2]))
        parts.append(grid(P, uv, P + d * (-1 if inward else 1)))
    return parts


def blade():
    rows = np.unique(np.concatenate([np.linspace(82, 155, 4), np.linspace(155, 660, 27), np.linspace(660, 740, 5)] + [np.array([y - w, y, y + w]) for y, _, w in NICKS]))
    inner = np.where((rows >= 155) & (rows <= 660), through(rows, ARC_Y, ARC_X), 637)
    outer = through(rows, RIM_Y, RIM_X)
    bite = np.zeros(len(rows))
    for y, deep, _ in NICKS:
        bite[np.abs(rows - y) < 1e-6] = deep
    top = [(455, 208), (462, 208), (487, 155), (541, 155)]
    left = top + [(541, 245), (503, 245), (541, 316), (541, 372), (497, 448), (541, 448), (541, 537), (492, 537), (468, 483), (455, 483)]
    curve = [(x, y) for x, y in zip(inner, rows) if 155 <= y <= 660]
    right = [(541, 155)] + curve + [(636, 580), (607, 537), (541, 537), (541, 448), (578, 448), (541, 372), (541, 316), (578, 245), (541, 245)]
    parts = []
    for up in (1, -1):
        for loop in (left, right):
            x, z = at(*np.array(loop, float).T)
            T = fill(np.stack([x, z], 1))
            P = np.stack([x, np.full(len(x), up * FACE), z], 1)
            n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
            parts.append((P, blade_uv(x, z), T if n[:, 1].sum() * up > 0 else T[:, ::-1]))
        # The edge: a small step up from the plate, then a long slope down to the cutting edge.
        depth = np.clip(bite, 0, None)
        xs = np.stack([inner, inner + 1.5, outer - depth], 1)
        ys = np.stack([np.full(len(rows), FACE), np.full(len(rows), EDGE), .035 + .45 * depth / (outer - inner)], 1)
        x, z = at(xs, rows[:, None] + 0 * xs)
        P = np.stack([x, up * ys, z], -1)
        parts.append(grid(P, blade_uv(x, z), P - [0, up, 0]))
    x, z = at(outer - bite, rows)
    y = .035 + .45 * bite / (outer - inner)
    P = np.stack([np.stack([x, k * y, z], 1) for k in (1, -1)], 1)
    uv = blade_uv(x, z)
    parts.append(grid(P, np.stack([uv, uv], 1), P - [1, 0, 0]))
    # The back and the ends of the two horns.
    for sel, end in ((rows <= 155, 0), (rows >= 660, -1)):
        x, z = at(inner[sel], rows[sel])
        P = np.stack([np.stack([x, 0 * x + k * EDGE, z], 1) for k in (1, -1)], 1)
        parts.append(grid(P, UV["iron"](.3 + np.abs(z - z[0])[:, None] * [1, 1], .4 + np.array([[0, 1.04]]) + 0 * z[:, None]), P + [1, 0, 0]))
        x, z = at(np.array([inner[end], inner[end] + 1.5, outer[end]]), rows[end])
        y = np.array([FACE, EDGE, .035])
        P = np.stack([np.stack([x, k * y, 0 * x + z], 1) for k in (1, -1)], 1)
        parts.append(grid(P, UV["iron"](.3 + (x - x[0])[:, None] * [1, 1], .6 + y[:, None] * [1, -1]), P + [0, 0, -1 if end == 0 else 1]))
    parts += wall(top + [(637, 155)], FACE)[1:4] + wall([(637, 660), (636, 580), (607, 537), (492, 537), (468, 483), (455, 483)], FACE)[:-1]
    for h in HOLES:
        parts += wall(h, FACE, True)
    return parts


# The parts of the plan that the metal of one blade covers, for painting.
def blade_shapes(c):
    y, x = LOW - (c.s - 6.5) / K, MID + (c.t + 2.6) / K
    inner = np.where((y >= 155) & (y <= 660), through(y, ARC_Y, ARC_X), 637)
    outer = through(y, RIM_Y, RIM_X)
    return x, y, (x - inner) * K, (outer - x) * K


def spot(c, x, y):
    """A plan position on the blade's painting."""
    return (LOW - y) * K + 6.5, (x - MID) * K - 2.6


def paint_blade():
    c = Canvas(37.8, 16.7, 44)
    x, y, past, left = blade_shapes(c)
    band = smooth(-.02, .05, past)
    cloud, fine, grit = c.clouds(5), c.noise(.05), c.specks(.10)
    blot = c.clouds(2.2)
    # Bronze over old steel, rubbed through to black in a wide stripe.
    bronze = np.array([.200, .142, .078]) * (1 + .22 * cloud + .10 * fine + .10 * grit)[..., None]
    c.paint(bronze, rough=.44 + .05 * cloud, metal=1)
    speck = smooth(.2, 1.1, c.specks(.13) + .5 * blot)
    c.paint([.055, .042, .030], rough=.58, mask=.42 * speck)
    c.paint([.34, .25, .145], rough=.34, mask=.40 * smooth(.3, 1.1, c.specks(.20) - .4 * blot))
    dark = smooth(596, 622, x + 20 * cloud + 9 * blot) * (1 - band)
    c.paint(np.array([.020, .021, .025]) * (1 + .2 * grit)[..., None], rough=.40, mask=.93 * dark)
    c.paint([.050, .044, .040], rough=.5, mask=.55 * smooth(.15, .8, c.clouds(3.4)) * smooth(26, 0, np.minimum(np.abs(y - 200), np.abs(y - 500)) - 10) * (1 - band))
    c.height += .006 * c.specks(2.2) + .0016 * grit + .0012 * c.noise(.4)
    # The sharpened band, with grinding marks across it.
    grind = c.noise(2.6, .05) * .5 + c.noise(.05, 2.2) * .5
    c.paint(np.array([.27, .215, .145]) * (1 + .18 * cloud + .16 * grind)[..., None], rough=.33 + .05 * grind, metal=1, mask=band)
    c.paint([.060, .052, .046], rough=.45, mask=.70 * band * smooth(.25, .9, c.clouds(4.5) + .15 * c.specks(.3)))
    c.height += .0022 * grind * band
    keen = smooth(.55, .08, left + .16 * c.noise(.7))
    c.paint([.56, .53, .47], rough=.20, mask=.85 * keen * band)
    for ny, deep, wide in NICKS:
        c.paint([.13, .11, .09], rough=.45, mask=.6 * np.exp(-((y - ny) / (wide * .8)) ** 2) * smooth(.8, .1, left))
    marks = c.scratches(260, 3.5, .005, 0, 6.3)
    c.paint([.36, .30, .21], rough=.3, mask=.45 * marks)
    line = np.exp(-((past - .02) / .045) ** 2)
    c.shade *= 1 - .75 * np.exp(-((past + .07) / .07) ** 2)
    c.paint([.50, .42, .29], rough=.26, mask=.75 * line * smooth(-.8, .2, c.noise(1.2)))
    # Every edge of the plate and its holes is rubbed bright, with grime where the socket plate sits on it.
    plate = [(455, 208), (462, 208), (487, 155), (637, 155)], [(637, 660), (636, 580), (607, 537), (492, 537), (468, 483), (455, 483)]
    rims = c.mask(lambda p: [p.line([spot(c, *q) for q in line_], .17) for line_ in list(plate) + [h + h[:1] for h in HOLES]])
    c.paint([.48, .38, .24], rough=.28, mask=.75 * rims * smooth(-.9, .3, c.noise(.9)))
    c.shade *= 1 - .65 * smooth(503, 491, x) * smooth(198, 212, y) * smooth(493, 481, y)
    c.cavities(.10, 1.6)
    return c


# ---------- socket ----------

ROUND = 1.78


def column():
    """The square carved socket down the middle, with a stepped end on top."""
    s, b = ROUND, .26
    corner = np.array([(s, -s + b), (s, s - b), (s - b, s), (-s + b, s), (-s, s - b), (-s, -s + b), (-s + b, -s), (s - b, -s), (s, -s + b)])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(corner, axis=0).T))])
    half = run[-1] / 2
    t = np.where(run <= half + 1e-6, run, run - half)
    z = lambda y: (LOW - y) * K
    rings = [(z(632), 1.04), (z(629), 1.12), (z(620), 1.12), (z(617), 1.0), (z(157), 1.0), (z(154), .90), (z(149), .90), (z(147), 1.01), (z(139), 1.01), (z(137), .93), (z(134), .93), (z(132), 1.0), (z(124), 1.0), (z(122), .92), (z(108), .92), (z(95), .74)]
    parts = []
    for k in range(8):
        P = np.array([[(corner[j, 0] * r, corner[j, 1] * r, h) for j in (k, k + 1)] for h, r in rings])
        a = run[k] % half if run[k] < half - 1e-6 or k >= 4 else 0
        uv = UV["column"](.1 + P[..., 2], .1 + a + np.array([[0, run[k + 1] - run[k]]]))
        parts.append(grid(P, uv, P * [0, 0, 1]))
    for h, r, up in ((TALL, .74, 1), (0, 1.04, -1)):
        P = np.array([[(x * r * q, y * r * q, h) for x, y in corner] for q in (1, .01)])
        parts.append(grid(P, UV["cap"](2 + P[..., 0], 2 + P[..., 1]), P - [0, 0, up]))
    return parts


def side_plate():
    (x0, x1), (z1, z0) = at([429, 492], 0)[0], at(0, [210, 483])[1]
    parts, y, b = [], 1.28, .16
    for up in (1, -1):
        P = np.array([[(x, up * (y if inside else y - b), z) for x, inside in ((x0, 1), (x1 - b, 1), (x1, 0))] for z in (z0 + b, z1 - b)])
        lip = lambda z, h: np.array([[(x, up * (y - b if (x == x1 or q) else y), h if q else z) for x in (x0, x1 - b, x1)] for q in (0, 1)])
        uv = lambda P: UV["side"](.1 + P[..., 2] - z0, .1 + P[..., 0] - x0)
        parts.append(grid(P, uv(P), P - [0, up, 0]))
        for z, h, w in ((z0 + b, z0, -1), (z1 - b, z1, 1)):
            Q = lip(z, h)
            parts.append(grid(Q, uv(Q), Q - [0, up, .5 * w]))
    P = np.array([[(x1, k * (y - b), z) for z in (z0, z0 + b, z1 - b, z1)] for k in (1, -1)])
    parts.append(grid(P, UV["iron"](.3 + (P[..., 2] - z0) * .9, .3 + P[..., 1] * .6 + .8), P - [1, 0, 0]))
    for z, w in ((z0, -1), (z1, 1)):
        P = np.array([[(x, k * (y - b), z) for x in (x0, x1)] for k in (1, -1)])
        parts.append(grid(P, UV["iron"](3 + P[..., 0], .3 + P[..., 1] * .6 + .8), P - [0, 0, w]))
    return parts


def head():
    one = blade() + side_plate()
    P, uv, T = join(column() + one + [turn_round(p) for p in one])
    return P - [0, 0, TALL / 2], uv, T


def old_bronze(c, dark=1.0):
    cloud, fine, spot_ = c.clouds(2.4), c.noise(.05), c.specks(.16)
    c.paint(np.array([.215, .150, .078]) * dark * (1 + .20 * cloud + .10 * fine)[..., None], rough=.42 + .05 * cloud, metal=1)
    c.paint([.065, .048, .031], rough=.6, mask=.45 * smooth(.2, 1.1, spot_ + .5 * cloud))
    c.height += .006 * c.specks(.7) + .003 * spot_ + .001 * fine


def carve(c, lines, area, deep=.075):
    """Leaves raised lines standing in a sunken dark area."""
    cut = np.clip(area - lines, 0, 1)
    c.height -= deep * cut
    c.paint([.026, .019, .013], rough=.72, mask=.88 * cut)


def rubbed(c, size=.10, strength=2.0):
    high = c.cavities(size, strength)
    c.paint([.52, .39, .215], rough=.25, mask=np.clip(high * 1.3, 0, .85))
    c.paint([.014, .011, .008], rough=.75, mask=np.clip((1 - c.shade) * 1.0, 0, .8))


def box(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]


def coil(x, y, w, h, gap, flip=False):
    """A square spiral that winds inwards."""
    a, b, c, d = x, y, x + w, y + h
    p = [(a, d), (a, b), (c, b), (c, d), (a + gap, d), (a + gap, b + gap), (c - gap, b + gap), (c - gap, d - gap), (a + 2 * gap, d - gap)]
    if w > 6.4 * gap:
        p.append((a + 2 * gap, b + 2 * gap))
        p.append((c - 2 * gap, b + 2 * gap))
    return [(a + c - q, r) for q, r in p] if flip else p


def paint_column():
    around = 4 * (2 * ROUND - .52 + .26 * 2 ** .5)
    c = Canvas(TALL + .2, around / 2 + .2, 44)
    old_bronze(c)
    step = (619 - 163) * K / 10
    flat = 2 * ROUND - .52
    areas, lines = [], []
    for lane in (.1, .1 + around / 4):
        for i in range(10):
            s0, t0, w, h = .1 + (LOW - 619) * K + i * step + .14, lane + .24, step - .28, flat - .48
            areas.append(box(s0 + .13, t0 + .13, w - .26, h - .26))
            i2, t2, w2, h2 = s0 + .42, t0 + .42, w - .84, h - .84
            if i % 2:
                lines.append(coil(i2, t2, w2, h2, .40, i % 4 == 1))
            else:
                lines += [box(i2, t2, w2, h2), [(i2, t2), (i2 + w2, t2 + h2)], [(i2 + w2, t2), (i2, t2 + h2)]]
    area = c.mask(lambda p: [p.polygon(a) for a in areas])
    carve(c, c.mask(lambda p: [p.line(q, .17) for q in lines]), area)
    for i in range(11):
        c.height -= .05 * np.exp(-((c.s - .1 - (LOW - 619) * K - i * step) / .035) ** 2)
    # A small framed square on each side of the stepped end.
    for lane in (.1, .1 + around / 4):
        c.height -= .045 * c.mask(lambda p: p.line(box(.1 + (LOW - 119) * K, lane + .55, .52, flat - 1.1), .10))
    rubbed(c)
    ends = np.minimum(np.abs((c.t - .1) % (around / 4)), np.abs((c.t - .1) % (around / 4) - flat))
    c.paint([.50, .385, .215], rough=.27, mask=.7 * np.exp(-(ends / .06) ** 2) * smooth(-.8, .2, c.noise(.9)))
    return c


def paint_side():
    wide, tall = (483 - 210) * K, (492 - 429) * K
    c = Canvas(wide + .2, tall + .2, 44)
    old_bronze(c, .95)
    areas, lines = [], []
    low = 1.75
    t0, h = .42, tall - .62
    small = (h - .16) / 2
    # The bottom row holds two little spirals and each row above it is split into two triangles.
    for i in range(2):
        areas.append(box(.34, t0 + i * (small + .16), low - .62, small))
        lines.append(coil(.34 + .24, t0 + i * (small + .16) + .24, low - 1.10, small - .48, .30, i == 1))
    step = (wide - low - .10) / 3
    for i in range(3):
        a, b, w = low + i * step + .10, t0, step - .24
        for tri in ([(0, 0), (1, 0), (0, 1)], [(1, 1), (0, 1), (1, 0)]):
            q = np.array(tri, float)
            mid = q.mean(0)
            shape = lambda k: [(a + (mid + (p - mid) * k)[0] * w, b + (mid + (p - mid) * k)[1] * h) for p in q]
            areas.append(shape(.90))
            outer, inner, least = shape(.70), shape(.40), shape(.12)
            lines += [outer + outer[:1], [outer[0], inner[1]], inner + [inner[0]], least + least[:1]]
    area = c.mask(lambda p: [p.polygon(x) for x in areas])
    carve(c, c.mask(lambda p: [p.line(q, .15) for q in lines]), area)
    for i in range(3):
        c.height -= .05 * np.exp(-((c.s - low - i * step - .0) / .035) ** 2)
    rubbed(c)
    d = np.minimum(np.minimum(c.s - .1, c.wide - .1 - c.s), c.tall - .1 - c.t)
    c.paint([.50, .385, .215], rough=.27, mask=.75 * np.exp(-((d - .16) / .06) ** 2) * smooth(-.8, .2, c.noise(.9)))
    c.shade *= .45 + .55 * smooth(.05, .45, c.t)
    return c


def paint_iron():
    c = Canvas(16, 1.9, 44)
    old_bronze(c, .8)
    c.scratches(60, 2, .004, 0, .5)
    rubbed(c, .12, 1.2)
    return c


def paint_cap():
    c = Canvas(4, 4, 44)
    old_bronze(c)
    r = np.maximum(np.abs(c.s - 2), np.abs(c.t - 2))
    for q in (.42, .80):
        c.height -= .05 * np.exp(-((r - q) / .05) ** 2)
    rubbed(c)
    return c


# ---------- handle ----------

AROUND = 11.4
CAP, WOOD0, WOOD1 = 3.4, 80.0, 95.6
SHAPE = np.array([(1, -.44), (1, .44), (.50, .93), (-.50, .93), (-1, .44), (-1, -.44), (-.50, -.93), (.50, -.93), (1, -.44)])


def tube(profile, uv):
    """An eight sided bar from pairs of height and size."""
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(SHAPE, axis=0).T))])
    run = run / run[-1]
    P = np.array([[(x * r, y * r, h) for x, y in SHAPE] for h, r in profile])
    return grid(P, uv(P[..., 2], run[None] * AROUND), P * [0, 0, 1])


def handle():
    grip = np.linspace(CAP - .1, WOOD0 + .1, 17)
    parts = [tube([(h, 1.72 + .10 * np.sin((h - CAP) / (WOOD0 - CAP) * np.pi)) for h in grip], lambda z, t: UV["leather"](z - CAP + .2, t)),
             tube([(WOOD0 - .2, 1.62), (WOOD1, 1.62)], lambda z, t: UV["wood"](z - WOOD0 + .3, t))]
    for rings, start in (([(CAP - .35, 1.6), (CAP - .35, 1.86), (CAP - .22, 1.93), (CAP + .55, 1.93), (CAP + .68, 1.84), (CAP + .68, 1.6)], 0),
                         ([(WOOD0 - .85, 1.6), (WOOD0 - .85, 1.88), (WOOD0 - .7, 1.98), (WOOD0 + .55, 1.98), (WOOD0 + .7, 1.88), (WOOD0 + .7, 1.55)], 0),
                         ([(0, .02), (0, 1.35), (.35, 1.78), (.55, 1.84), (2.2, 1.84), (2.4, 1.74), (2.6, 1.74), (CAP - .2, 1.84)], 1)):
        z0 = rings[0][0]
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(rings), axis=0).T))])
        parts.append(tube(rings, lambda z, t, run=run, a=(3.2 if start else .1): UV["ring"](a + run[:, None], t)))
    P, uv, T = join(parts)
    return P - [0, 0, HANDLE / 2], uv, T


def paint_leather():
    c = Canvas(WOOD0 - CAP + .4, AROUND, 26, wrap=True)
    cloud, fine = c.clouds(3), c.noise(.07)
    # Flat strips woven over and under each other on the slant.
    p = AROUND / 14
    u, v = (c.s + c.t) / p, (c.s - c.t) / p
    a, b = u % 1 - .5, v % 1 - .5
    over = (np.floor(u) + np.floor(v)) % 2 == 0
    across, along = np.where(over, a, b), np.where(over, b, a)
    strip = np.sqrt(np.clip(1 - (across / .52) ** 2, 0, 1)) * (.55 + .45 * np.cos(np.pi * along))
    c.height += .085 * strip + .004 * fine + .008 * c.specks(.35)
    tone = np.where(over, 1.0, .82)
    c.paint(np.array([.058, .024, .017]) * (tone * (1 + .25 * cloud + .10 * fine))[..., None], rough=.52 + .06 * cloud, metal=0)
    c.paint([.150, .038, .024], rough=.45, mask=.62 * strip * smooth(-.4, .9, c.clouds(5)))
    c.paint([.20, .105, .062], rough=.42, mask=.42 * smooth(.72, .98, strip) * smooth(-.2, .8, c.noise(1.5)))
    # Darker and smoother where the hands go.
    hands = np.exp(-((c.s - 14) / 8) ** 2) + np.exp(-((c.s - 55) / 9) ** 2)
    c.paint([.026, .013, .010], rough=.36, mask=.45 * hands * smooth(-.8, .5, cloud))
    c.cavities(.16, 1.5)
    c.tint(.35 + .65 * c.shade)
    c.shade *= .4 + .6 * smooth(0, 1.2, c.s) * smooth(c.wide, c.wide - 1.2, c.s)
    return c


def paint_wood():
    c = Canvas(WOOD1 - WOOD0 + .8, AROUND, 44, wrap=True)
    cloud = c.clouds(5)
    grain = c.noise(7, .09) * .6 + c.noise(3, .05) * .4 + .5 * np.sin(2 * np.pi * (c.t / .75 + .35 * c.noise(6, 1.6)))
    c.paint(np.array([.092, .026, .014]) * (1 + .24 * grain + .18 * cloud)[..., None], rough=.33 + .05 * grain, metal=0)
    c.paint([.026, .010, .007], rough=.45, mask=.6 * smooth(.35, 1.2, grain + .3 * cloud))
    c.height += .004 * grain
    m = c.scratches(70, 3, .006, 0, .8)
    c.paint([.27, .11, .06], rough=.5, mask=.45 * m)
    c.cavities(.1, 1.2)
    c.shade *= .4 + .6 * smooth(.6, 1.8, c.s) * smooth(c.wide - .2, c.wide - 1.6, c.s)
    return c


def paint_ring():
    c = Canvas(7.6, AROUND, 44, wrap=True)
    old_bronze(c, 1.1)
    # A plain engraved line on the collars and a zigzag on the cap at the bottom.
    for q in (.72, 1.75):
        c.height -= .035 * np.exp(-((c.s - q) / .05) ** 2)
    n = 16
    zig = np.abs((c.t / AROUND * n) % 1 - .5) * 2
    c.height -= .05 * np.exp(-((c.s - 5.35 - zig * .95) / .07) ** 2) * (c.s > 5) * (c.s < 6.7)
    for q in (5.10, 6.60):
        c.height -= .04 * np.exp(-((c.s - q) / .045) ** 2)
    rubbed(c)
    return c


def textures():
    done = paint_all([("blade", paint_blade), ("leather", paint_leather), ("wood", paint_wood), ("ring", paint_ring), ("column", paint_column), ("side", paint_side), ("iron", paint_iron), ("cap", paint_cap)])
    atlas = Atlas(2048, 2048)
    for name, x, y in (("blade", 8, 8), ("leather", 8, 756), ("wood", 8, 1088), ("ring", 738, 1088), ("cap", 1082, 1088), ("iron", 1082, 1278), ("column", 8, 1602), ("side", 1082, 1376)):
        UV[name] = atlas.place(done[name], x, y)
    os.makedirs(OUT, exist_ok=True)
    return atlas


PLACE = {"handle": HANDLE / 2, "head": HANDLE - 1.2 + TALL / 2}

if __name__ == "__main__":
    textures().save(OUT, "ce_gomli_axe")
    export(OUT, "ce_gomli_axe", "Gomli's axe", {"handle": handle, "head": head}, PLACE)
