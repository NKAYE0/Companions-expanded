"""Builds the model and textures for the Valyrian Steel Arakh. Run: python build_arakh.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, blur, export, follow, grid, join, paint_all, ripple, smooth, through, turned  # noqa: E402

OUT = os.path.join(HERE, "output")
BLADE, HANDLE = 76.4, 45.2
BRONZE, STEEL = np.array([.42, .235, .095]), np.array([.40, .41, .43])
UV = {}

# ---------- blade ----------

# The two edges of the blade, from the handle to the point. The outside curve is the cutting edge.
TANG_OUT = [(-2.77, -38.2), (-2.95, -33), (-3.10, -28), (-3.25, -23.6), (-3.62, -21.0), (-4.75, -19.5), (-6.9, -18.2), (-8.95, -16.93)]
TANG_IN = [(2.05, -38.2), (1.95, -33), (1.84, -28), (1.70, -23.6), (1.72, -20.6), (2.10, -18.0), (2.70, -16.2), (3.55, -14.55)]
ARC_OUT = [(-8.95, -16.93), (-12.77, -13.61), (-16.45, -8.42), (-18.95, -3.4), (-20.94, 3.14), (-21.84, 10.4), (-21.5, 16.54), (-20.3, 22.2), (-17.9, 28.1), (-14.47, 32.7), (-9.77, 36.15), (-4.4, 38.0), (.2, 38.15), (2.25, 37.5)]
ARC_IN = [(3.55, -14.55), (-1.61, -13.95), (-6.2, -11.5), (-10.2, -7.7), (-13.3, -1.4), (-15.4, 5.3), (-16.0, 11.14), (-15.65, 17.22), (-14.1, 23.2), (-11.6, 28.0), (-7.9, 32.1), (-3.7, 35.0), (-.2, 36.45), (2.25, 37.5)]
WIDE = 7.0


def outline():
    """Matching points on both edges, with the distance along the blade."""
    rows = []
    for a, b, n in ((TANG_OUT, TANG_IN, 22), (ARC_OUT, ARC_IN, 62)):
        k = np.linspace(0, 1, n)
        fine = np.linspace(0, len(a) - 1, 400)
        A, B = follow(a, 60 * len(a)), follow(b, 60 * len(b))

        def at(curve, points):
            # Finds where each guide point falls on its rounded curve, so the pairs stay opposite each other.
            spot = [np.linalg.norm(curve - p, axis=1).argmin() for p in np.asarray(points, float)]
            spot[0], spot[-1] = 0, len(curve) - 1
            place = through(k * (len(points) - 1), np.arange(len(points)), spot)
            return np.stack([np.interp(place, np.arange(len(curve)), curve[:, i]) for i in (0, 1)], 1)
        rows.append((at(A, a), at(B, b)))
    O = np.concatenate([rows[0][0], rows[1][0][1:]])
    I = np.concatenate([rows[0][1], rows[1][1][1:]])
    mid = (O + I) / 2
    mid[:22] = (O[:22] + I[:22]) / 2
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(O * .6 + I * .4, axis=0), axis=1))])
    return O, I, run


O, I, RUN = outline()
LONG, CORNER = RUN[-1], RUN[21]
ACROSS = np.linalg.norm(O - I, axis=1)


def sharp(s):
    """0 on the plain bar by the handle, 1 where the blade is sharpened."""
    return smooth(CORNER - 5.5, CORNER + 3.0, s)


def bevels(s):
    """Where the outer and inner slopes end, as a share of the way across."""
    k = sharp(s)
    return .035 + .30 * k + .06 * smooth(LONG - 25, LONG, s), .965 - .185 * k


HALF = LONG / 2


def blade_uv(s, v, half):
    return UV["blade_a" if half == 0 else "blade_b"](s, v * WIDE)


def blade():
    parts = []
    cut = np.abs(RUN - HALF).argmin()
    for half, rows in ((0, range(0, cut + 1)), (1, range(cut, len(RUN)))):
        P, spot = [], []
        for i in rows:
            s, w = RUN[i], ACROSS[i]
            a, b = (float(x) for x in bevels(s))
            k = float(sharp(s))
            t = (.40 - .10 * s / LONG) * min(1, w / 2.6)
            edge = .24 * (1 - k)
            v = np.array([0, 0, a * .5, a, a + (b - a) * .25, (a + b) / 2, b - (b - a) * .25, b, (1 + b) / 2, 1, 1])
            y = np.array([0, edge, (t + edge) / 2, t, t - .045 * k, t - .065 * k, t - .045 * k, t, (t + edge) / 2, edge, 0])
            q = O[i] + (I[i] - O[i]) * v[:, None]
            P.append(np.stack([q[:, 0], y, q[:, 1]], 1))
            spot.append(blade_uv(np.full(len(v), s), v, half))
        P, spot = np.array(P), np.array(spot)
        middle = P * [1, 0, 1]
        for way in (1, -1):
            parts.append(grid(P * [1, way, 1], spot, middle - np.array([0, way, 0])))
    a = parts[0][0][:11]
    ring = np.concatenate([a, a[::-1] * [1, -1, 1]])
    parts.append(grid(np.stack([ring, ring * [0, 0, 1] + [-.36, 0, 0]]), np.broadcast_to(UV["blade_a"](.2, 3.5), (2, 22, 2)), [0, 0, 0]))
    return join(parts)


def paint_blade():
    c = Canvas(LONG, WIDE, 82)
    s, v = c.s, c.t / WIDE
    a, b = bevels(s)
    w = np.interp(s, RUN, ACROSS)
    outer, inner = smooth(.006, -.006, v - a), smooth(-.006, .006, v - b)
    flat = 1 - np.clip(outer + inner, 0, 1)
    grain = ripple(c, 1.25, .82)
    cloud, brushed = c.clouds(6), c.noise(1.4, .013) * .6 + c.noise(.5, .012) * .4
    dark, light = np.array([.062, .063, .071]), np.array([.27, .28, .305])
    mix = grain[..., None]
    c.paint((dark * (1 - mix) + light * mix) * (1 + .08 * cloud)[..., None], rough=.42 - .15 * grain + .03 * cloud, metal=1)
    c.height += .0060 * blur(grain, 1) + .0006 * c.noise(.05)
    # The sharpened slopes are polished: the grain is still there, but only just.
    slope = np.clip(outer + inner, 0, 1) * sharp(s)
    polish = STEEL * 1.16 * (1 + .10 * (grain - .5) + .03 * brushed)[..., None]
    c.paint(polish, rough=.235 + .05 * (1 - grain) + .02 * brushed, mask=slope * .86)
    c.height -= .0048 * blur(grain, 1) * slope
    lip = np.exp(-((v - a) * w / .035) ** 2) + np.exp(-((v - b) * w / .035) ** 2)
    c.tint(1 + .45 * np.clip(lip, 0, 1) * sharp(s))
    rim = smooth(.16, .03, np.minimum(v, 1 - v) * w) * sharp(s)
    c.tint(1 + .30 * rim)
    c.rough -= .05 * rim

    # The bar beside the handle carries a braid in bronze, the way a rider's hair counts his victories.
    first, last = 5.2, CORNER - 2.6
    x = (v - .5) * w
    window = smooth(first, first + .08, s) * smooth(last, last - .08, s)
    size = 1.12 * smooth(first - .6, first + 1.6, s) * smooth(last + .5, last - 2.2, s)
    field = window * smooth(size + .34, size + .28, np.abs(x))
    c.height -= .030 * field
    c.paint([.020, .019, .021], rough=.6, mask=field * .85)
    top, tone = np.full(c.s.shape, -9.0), np.zeros(c.s.shape)
    for i in range(3):
        phase = 2 * np.pi * (s / 5.4 + i / 3)
        mid, depth = np.sin(phase) * size * .60, np.cos(2 * phase)
        q = (x - mid) / (.36 * size / 1.12 + 1e-6)
        inside = np.abs(q) < 1
        hairs = np.abs(np.sin(np.pi * (q * 2.5 + .35 * np.sin(phase))))
        rise = np.sqrt(np.clip(1 - q ** 2, 0, 1)) * .055 + .024 * depth + .013 * hairs
        better = inside & (rise > top)
        top, tone = np.where(better, rise, top), np.where(better, .22 + .30 * np.sqrt(np.clip(1 - q ** 2, 0, 1)) + .48 * hairs, tone)
    strand = (top > -5) * window * (size > .15)
    c.height += np.where(strand > .5, top * .8 + .012, 0) * window
    c.paint(BRONZE * 1.3 * tone[..., None], rough=.30, metal=1, mask=strand)
    line = np.exp(-((np.abs(x) - size - .44) / .035) ** 2) * window
    c.height -= .022 * line
    c.paint([.03, .03, .032], rough=.6, mask=line * .8)
    marks = c.scratches(360, 2.6, .0030, 0, 6.3)
    c.tint(1 + .12 * marks * slope)
    c.cavities(.08, 2.0)
    c.shade *= 1 - .55 * smooth(1.2, 0, s)
    return c


# ---------- handle ----------

TOP = HANDLE / 2
SHIFT = -.36  # the bar of the blade sits slightly to one side


def shaft(z):
    """Half width, half thickness and sideways shift of the handle at a height."""
    zs = [-12.6, -9.5, -5, 0, 5, 9.0, 13, 17.4, 20, 22.6]
    return through(z, zs, [1.92, 1.72, 1.66, 1.76, 1.70, 1.72, 1.80, 1.98, 2.45, 2.92]), through(z, zs, [1.60, 1.45, 1.38, 1.46, 1.42, 1.44, 1.46, 1.40, 1.22, 1.08]), SHIFT * smooth(12, 22, z)


def tube(zs, extra, name, turns=1.0, sides=28, across=10.4, low=None):
    """A length of handle. The extra amount is how far it stands out from the plain shaft."""
    zs = np.asarray(zs, float)
    rx, ry, cx = shaft(zs)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    e = np.asarray(extra, float)
    P = np.stack(np.broadcast_arrays(cx[:, None] + np.cos(a) * (rx + e)[:, None], np.sin(a) * (ry + e)[:, None], zs[:, None]), -1)
    run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(zs), np.diff(e)))])
    start = 0 if low is None else 0
    return grid(P, UV[name](start + run[:, None], a[None] / (2 * np.pi) * across), np.stack(np.broadcast_arrays(cx[:, None], 0, zs[:, None]), -1) * np.ones_like(P))


WRAP, WOOD = (-9.4, 8.9), (9.7, 17.3)


def ring(z, r, thick, name="bronze", steps=7):
    """A rounded metal ring around the handle."""
    q = np.linspace(-np.pi / 2, np.pi / 2, steps)
    return tube(np.concatenate([[z - thick], z + np.sin(q) * thick, [z + thick]]), np.concatenate([[-.2], np.cos(q) * r, [-.2]]), name)


def dome(centre, facing, radius, high, name, spot, sides=10, steps=4):
    d = np.asarray(facing, float) / np.linalg.norm(facing)
    u = np.cross(d, [0, 0, 1.0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    a, q = np.linspace(0, 2 * np.pi, sides + 1), np.linspace(-.25, np.pi / 2, steps + 1)
    P = np.array([[np.asarray(centre) + (u * np.cos(t) + w * np.sin(t)) * radius * np.cos(k) + d * high * np.sin(k) for t in a] for k in q])
    spots = np.array([[UV[name](spot[0] + spot[2] * np.cos(k) * np.cos(t), spot[1] + spot[2] * np.cos(k) * np.sin(t)) for t in a] for k in q])
    return grid(P, spots, np.asarray(centre) - d)


# The stallion's head. The neck rises from the collar and the head turns back towards the cutting side.
NECK = follow([(0, -11.6), (.55, -13.4), (1.05, -15.4), (1.15, -17.5), (.45, -19.6), (-.5, -20.7)], 30)
SKULL, NOSE = np.array([.55, -20.05]), np.array([-5.0, -16.3])


def neck():
    n = len(NECK)
    k = np.linspace(0, 1, n)
    go = np.gradient(NECK, axis=0)
    go /= np.linalg.norm(go, axis=1, keepdims=True)
    side = np.stack([-go[:, 1], go[:, 0]], 1)
    side *= np.sign(side[:, :1] + 1e-9)
    deep = through(k, [0, .3, .6, .85, .97, 1], [1.95, 2.12, 2.02, 1.55, .85, .05])
    wide = through(k, [0, .3, .6, .85, .97, 1], [1.62, 1.42, 1.22, 1.02, .60, .05])
    a = np.linspace(0, 2 * np.pi, 27)
    c, s = np.cos(a), np.sin(a)
    # The throat side is fuller and the crest is narrower, like a real neck.
    P = np.stack([NECK[:, None, 0] + side[:, None, 0] * c * deep[:, None], s * wide[:, None] * (1 - .16 * c), NECK[:, None, 1] + side[:, None, 1] * c * deep[:, None]], -1)
    return grid(P, UV["neck"](k[:, None] * 10.6, a[None] / (2 * np.pi) * 9.4), np.stack([NECK[:, 0], np.zeros(n), NECK[:, 1]], 1)[:, None])


HEAD_LONG = float(np.linalg.norm(NOSE - SKULL))
HEAD = [(0, .02, .02, .02), (.025, .55, .62, .45), (.08, .92, 1.22, .82), (.17, 1.14, 1.72, 1.12), (.28, 1.20, 1.86, 1.25), (.38, 1.16, 1.70, 1.22), (.48, 1.04, 1.25, 1.02), (.60, .90, .92, .80), (.72, .84, .80, .72), (.82, .90, .86, .82), (.90, .88, .90, .84), (.96, .66, .74, .64), (.99, .34, .40, .34), (1, .02, .02, .02)]


def head_frame():
    go = (NOSE - SKULL) / HEAD_LONG
    up = np.array([-go[1], go[0]])
    return go, up * np.sign(-up[1])  # the forehead faces away from the grip


def head():
    go, up = head_frame()
    q = np.unique(np.concatenate([np.linspace(0, 1, 27), [.012, .025, .05, .975, .99]]))
    table = np.array(HEAD)
    top, jaw, wide = (through(q, table[:, 0], table[:, i]) for i in (1, 2, 3))
    a = np.linspace(0, 2 * np.pi, 33)
    c, s = np.cos(a), np.sin(a)
    height = np.where(c[None] > 0, top[:, None], jaw[:, None]) * np.sign(c) * np.abs(c) ** .92
    breadth = np.sign(s) * np.abs(s) ** .86 * wide[:, None] * (1 - .10 * np.clip(-c, 0, 1))
    # A dish in the face below the eyes.
    height = height - (np.clip(c, 0, 1) ** 4)[None] * .12 * np.exp(-((q[:, None] - .62) / .13) ** 2)
    base = SKULL + go * (q * HEAD_LONG)[:, None]
    P = np.stack([base[:, None, 0] + up[0] * height, breadth, base[:, None, 1] + up[1] * height], -1)
    return grid(P, UV["head"](q[:, None] * HEAD_LONG, a[None] / (2 * np.pi) * 7.2), np.stack([base[:, 0], np.zeros(len(q)), base[:, 1]], 1)[:, None])


def ears():
    go, up = head_frame()
    parts = []
    for way in (1, -1):
        root = SKULL + go * .62 + up * .82
        k = np.linspace(0, 1, 8)
        a = np.linspace(0, 2 * np.pi, 11)
        r = np.array([.34, .46, .49, .45, .36, .24, .12, .005])
        mid = root + np.outer(k * 1.75, up) + np.outer(-.28 * np.sin(np.pi * k), go)
        P = np.stack([mid[:, None, 0] + go[0] * np.cos(a) * r[:, None] * .62, way * (.52 + .20 * k[:, None] - .10 * k[:, None] ** 2) + np.sin(a) * r[:, None], mid[:, None, 1] + go[1] * np.cos(a) * r[:, None] * .62], -1)
        inside = np.stack([mid[:, 0], way * (.52 + .20 * k), mid[:, 1]], 1)[:, None]
        parts.append(grid(P, UV["ear"](.1 + k[:, None] * 1.7, .1 + a[None] / (2 * np.pi) * 1.8), inside))
    return join(parts)


LOCKS = 9


def mane():
    """A crest of separate flowing locks along the back of the neck, ending in a forelock."""
    go, up = head_frame()
    line = np.concatenate([NECK[:-3], [SKULL + up * .55 + go * .3]])
    line = follow(line[::3], 80)
    run = np.linspace(0, 1, 80)
    d = np.gradient(line, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.stack([-d[:, 1], d[:, 0]], 1)
    side *= np.sign(side[:, :1] + 1e-9)
    deep = through(run, [0, .3, .6, .82, .95, 1], [1.78, 1.98, 1.90, 1.52, 1.15, .95])
    parts = []
    for i in range(LOCKS):
        at = .06 + .90 * i / (LOCKS - 1)
        root = np.array([np.interp(at, run, (line + side * (deep[:, None] - .30))[:, j]) for j in (0, 1)])
        out = np.array([np.interp(at, run, side[:, j]) for j in (0, 1)])
        back = -np.array([np.interp(at, run, d[:, j]) for j in (0, 1)])
        big = .80 + .35 * np.sin(np.pi * min(1, at + .1)) + .1 * (i % 2)
        path = follow([root - back * .5, root + out * .55 * big + back * .1, root + out * 1.02 * big + back * .80 * big, root + out * .92 * big + back * 1.75 * big, root + out * 1.12 * big + back * 2.35 * big], 13)
        go2 = np.gradient(path, axis=0)
        go2 /= np.linalg.norm(go2, axis=1, keepdims=True)
        over = np.stack([-go2[:, 1], go2[:, 0]], 1)
        k = np.linspace(0, 1, 13)
        thick = through(k, [0, .25, .6, .9, 1], [.62, .66, .46, .15, .01]) * big
        wide = through(k, [0, .25, .6, .9, 1], [.56, .52, .36, .12, .01])
        a = np.linspace(0, 2 * np.pi, 11)
        P = np.stack([path[:, None, 0] + over[:, None, 0] * np.cos(a) * thick[:, None], np.sin(a) * wide[:, None] + .07 * (-1) ** i, path[:, None, 1] + over[:, None, 1] * np.cos(a) * thick[:, None]], -1)
        parts.append(grid(P, UV["mane"](.05 + k[:, None] * 3.4, .05 + a[None] / (2 * np.pi) * 2.6), np.stack([path[:, 0], np.full(13, .07 * (-1) ** i), path[:, 1]], 1)[:, None]))
    return join(parts)


def eyes():
    go, up = head_frame()
    q = .335
    base = SKULL + go * q * HEAD_LONG + up * .56
    return [dome((base[0], way * 1.03, base[1]), (go[0] * .25 + up[0] * .30, way, go[1] * .25 + up[1] * .30), .235, .21, "ruby", (.5, .5, .33), 12, 5) for way in (1, -1)]


def tongues():
    """Pointed plates that clasp the blade on both sides, each held by two rivets."""
    parts = []
    z = np.concatenate([np.linspace(TOP - 1.4, TOP + 2.7, 6), TOP + 2.7 + np.array([.5, 1.0, 1.45, 1.8, 2.0])])
    w = np.where(z < TOP + 2.7, 1.30, 1.30 * np.clip(1 - (np.clip(z - TOP - 2.7, 0, 2) / 2.0) ** 1.5, 0, 1))
    w = w - .20 * np.exp(-((z - TOP - 2.55) / .22) ** 2)
    v = np.array([-1, -1, -.86, 0, .86, 1, 1])
    y = np.array([.30, .60, .70, .76, .70, .60, .30])
    lift = smooth(TOP + .9, TOP - .6, z)
    P = np.stack(np.broadcast_arrays(SHIFT + v[None] * w[:, None], y[None] + .42 * lift[:, None] * (y[None] > .4), z[:, None]), -1)
    spot = UV["tongue"](.1 + (z - z[0])[:, None], 1.5 + v[None] * w[:, None])
    for way in (1, -1):
        parts.append(grid(P * [1, way, 1], spot, P * [0, 0, 1] + [SHIFT, 0, 0]))
        for at, r in ((TOP + .95, .27), (TOP + 3.15, .23)):
            parts.append(dome((SHIFT, way * .72, at), (0, way, 0), r, r * .75, "rivet", (.5, .5, .42), 12, 4))
    return parts


def handle():
    parts = []
    # The socket that holds the blade, with a rolled lip at each end.
    zs = np.array([17.3, 17.3, 17.42, 17.62, 17.82, 17.95, 18.05, 18.9, 19.8, 20.7, 21.5, 21.62, 21.75, 21.98, 22.25, 22.48, 22.6])
    ex = np.array([-.3, .10, .24, .30, .24, .12, .10, .10, .10, .10, .10, .12, .24, .31, .30, .20, .05])
    parts.append(tube(zs, ex, "socket", across=13.0))
    rx, ry, cx = (float(k) for k in shaft(TOP))
    a = np.linspace(0, 2 * np.pi, 29)
    P = np.array([[(cx + np.cos(t) * (rx + .05) * k, np.sin(t) * (ry + .05) * k, TOP) for t in a] for k in (1, .02)])
    parts.append(grid(P, np.array([[UV["bronze"](2 + np.cos(t) * k * 1.5, 1.5 + np.sin(t) * k) for t in a] for k in (1, .02)]), [0, 0, 0]))
    parts += tongues()
    parts.append(tube(np.linspace(WOOD[0] - .1, WOOD[1] + .1, 12), .06 * np.sin(np.linspace(0, np.pi, 12)), "wood"))
    parts += [ring(9.02, .22, .16), ring(9.33, .34, .20, "rope"), ring(9.64, .22, .16)]
    zs = np.linspace(WRAP[0], WRAP[1], 24)
    parts.append(tube(zs, .07 + .02 * np.sin(zs * 1.1), "wrap"))
    # The collar under the stallion.
    parts += [ring(-9.55, .24, .18), ring(-9.90, .32, .17, "rope")]
    zs = np.array([-11.95, -11.95, -11.8, -11.6, -11.4, -11.25, -10.9, -10.5, -10.2, -10.1])
    parts.append(tube(zs, [-.4, .16, .30, .34, .26, .12, .06, .06, .10, -.2], "collar"))
    parts += [neck(), head(), ears(), mane()] + eyes()
    return join(parts)


# ---------- painting the handle ----------

def cast(c, colour=BRONZE, dents=1.0):
    """Old bronze: cloudy, a little pitted and worn."""
    cloud, fine = c.clouds(1.8), c.noise(.05)
    c.paint(colour * (1 + .13 * cloud + .04 * fine)[..., None], rough=.33 + .06 * cloud + .02 * fine, metal=1)
    c.height += dents * (.004 * c.noise(.6) + .0014 * c.noise(.18)) + .0004 * fine
    c.scratches(int(9 * c.wide * c.tall ** .5), .9, .003, 0, 6.3)


def patina(c, size, strength, dirt=(.030, .021, .014)):
    """Darkens the dips and brightens the high spots."""
    high = c.cavities(size, strength)
    low = np.clip(1 - c.shade, 0, 1)
    c.paint(dirt, rough=.62, mask=np.clip(low * 1.3, 0, .92))
    c.metal -= .4 * low
    c.tint(1 + .35 * high)
    c.rough = np.clip(c.rough - .08 * high, .12, 1)


def paint_socket():
    c = Canvas(6.2, 13.0, 78, wrap=True)
    cast(c)
    s, t = c.s, c.t / 13.0
    lo, hi = 1.32, 4.72
    field = smooth(lo, lo + .04, s) * smooth(hi, hi - .04, s)
    # A band of running points between two grooves, with a small sun in each gap.
    count, k = 14, None
    k = (t * count) % 1 - .5
    x = (s - lo) / (hi - lo)
    tooth = smooth(-.03, .03, (1 - x) * .98 - np.abs(k) * 2)
    line = np.exp(-(((1 - x) * .98 - np.abs(k) * 2) / .07) ** 2)
    c.height += field * (.030 * tooth - .040 * line)
    inner = smooth(-.03, .03, (1 - x) * .62 - .10 - np.abs(k) * 2)
    c.height -= field * .030 * inner
    k2 = (t * count + .5) % 1 - .5
    r = np.hypot(k2 * 13.0 / count, s - (hi - .62))
    ang = np.arctan2(s - (hi - .62), k2 * 13 / count)
    c.height += .045 * field * np.sqrt(np.clip(1 - (r / .15) ** 2, 0, 1)) + .022 * field * smooth(.02, -.02, r - .21 - .09 * np.cos(ang * 8)) * (r > .17)
    for q in (lo - .02, hi + .02):
        c.height -= .035 * np.exp(-((s - q) / .035) ** 2)
    patina(c, .10, 2.3)
    return c


def paint_wood():
    c = Canvas(WOOD[1] - WOOD[0] + .4, 10.4, 82, wrap=True)
    s, t = c.s, c.t / 10.4
    grain = c.noise(2.4, .05) * .6 + c.noise(5, .16) * .5
    c.paint(np.array([.020, .013, .010]) * (1 + .5 * grain)[..., None], rough=.30 + .05 * grain, metal=0)
    # Deep twisting flutes with a bronze wire laid in every groove.
    turn = (t * 9 + s / c.wide * 1.4) % 1 - .5
    c.height += .095 * np.sqrt(np.clip(1 - (turn / .5) ** 2, 0, 1)) + .0022 * grain
    d = (.5 - np.abs(turn)) * 10.4 / 9 / 1.25
    wire = np.sqrt(np.clip(1 - (d / .105) ** 2, 0, 1))
    twist = np.abs(np.sin((s * 6.5 + np.sign(turn) * d * 6) * np.pi))
    c.height = np.maximum(c.height, np.where(d < .105, .018 + .062 * wire + .010 * twist, -1))
    c.paint(BRONZE * 1.45 * (.45 + .55 * wire * (.6 + .4 * twist))[..., None], rough=.30, metal=1, mask=smooth(.108, .095, d))
    top = np.clip(1 - np.abs(turn) * 2, 0, 1)
    c.paint([.060, .034, .022], rough=.26, mask=.35 * top * smooth(-.3, .9, c.noise(1.2)))
    c.cavities(.10, 2.0)
    c.shade *= .45 + .55 * smooth(0, .35, s) * smooth(c.wide, c.wide - .35, s)
    return c


def paint_wrap():
    c = Canvas(WRAP[1] - WRAP[0] + .5, 10.4, 80, wrap=True)
    s, t = c.s, c.t / 10.4
    # Flat strips plaited over and under each other, sloping both ways round the grip.
    count, pitch = 8, 1.42
    a, b = s / pitch + t * count, s / pitch - t * count
    fa, fb = (a % 1 - .5) * 2, (b % 1 - .5) * 2
    first = ((np.floor(a) + np.floor(b)) % 2 == 0)

    def strip(f, along):
        body = np.clip(1 - np.abs(f / .93) ** 5, 0, 1) ** .5
        return body * (.75 + .25 * np.cos(np.pi * along * .98))
    ha, hb = strip(fa, fb), strip(fb, fa)
    h = np.where(first, ha, hb)
    h = np.where(h < .06, .35 * np.maximum(ha, hb) * .5, h)
    f, along = np.where(first, fa, fb), np.where(first, b, a)
    pores, cloud = c.noise(.05), c.clouds(1.6)
    red = np.array([.098, .011, .009])
    c.paint(red * (1 + .20 * cloud + .10 * pores)[..., None], rough=.50 + .05 * cloud, metal=0)
    c.height += .085 * h + .0020 * pores + .004 * c.noise(.16)
    stitch = (np.abs(np.abs(f) - .70) < .055) & ((along * 7) % 1 < .62)
    c.height += np.where(stitch, .010, 0) - .012 * np.exp(-((np.abs(f) - .70) / .09) ** 2) * (h > .3)
    c.paint([.26, .13, .06], rough=.6, mask=stitch * .85 * (h > .3))
    worn = smooth(.86, 1.0, h) * smooth(-.4, .8, cloud + .5 * c.noise(.3))
    c.paint([.18, .036, .024], rough=.40, mask=.50 * worn)
    c.tint(.30 + .70 * smooth(.10, .62, h))
    c.cavities(.10, 2.2)
    c.shade *= .45 + .55 * smooth(0, .4, s) * smooth(c.wide, c.wide - .5, s)
    return c


def paint_ring(rope):
    c = Canvas(3.0 if not rope else 1.6, 10.4 if rope else 10.6, 70, wrap=True)
    cast(c, BRONZE * 1.1)
    if rope:
        k = (c.t / 10.4 * 34 + c.s * 1.1) % 1 - .5
        c.height += .085 * np.sqrt(np.clip(1 - (k / .5) ** 2, 0, 1))
    patina(c, .09, 1.7)
    return c


def paint_collar():
    c = Canvas(3.4, 10.4, 82, wrap=True)
    cast(c)
    s, t = c.s, c.t / 10.4
    # Little hanging bells, like the ones a Dothraki rider ties in his braid.
    k = ((t * 13) % 1 - .5) * 10.4 / 13
    y = s - 1.93
    body = np.clip(1 - (k / .25) ** 2 - (y / .27) ** 2, 0, 1)
    c.height += .085 * np.sqrt(body)
    c.height -= .045 * np.exp(-((y + .02) / .030) ** 2) * (np.abs(k) < .22) + .05 * np.exp(-(k / .025) ** 2) * (y < -.02) * (y > -.25)
    c.height += .05 * np.sqrt(np.clip(1 - (np.hypot(k, y - .32) / .075) ** 2, 0, 1))
    for q in (1.45, 2.42):
        c.height -= .03 * np.exp(-((s - q) / .03) ** 2)
    patina(c, .09, 2.0)
    return c


def paint_neck():
    c = Canvas(10.6, 9.4, 84, wrap=True)
    cast(c, BRONZE * .95, .7)
    s, t = c.s, c.t / 9.4
    crest = np.minimum(t, 1 - t) * 2  # 0 along the mane, 1 at the throat
    # Long strands of mane swept down onto the neck, fading into smooth muscle.
    sweep = s * .9 + crest * 5.2 + .22 * c.noise(1.8)
    strands = .5 + .5 * np.sin(2 * np.pi * (sweep * 1.15 + .25 * np.sin(crest * 7)))
    fine = .5 + .5 * np.sin(2 * np.pi * sweep * 5.0)
    edge = .30 + .12 * np.sin(2 * np.pi * sweep * 1.15) + .05 * c.noise(.8)
    hair = smooth(edge + .03, edge - .03, crest)
    c.height += hair * (.055 * strands ** .7 + .012 * fine + .035)
    muscle = np.exp(-((crest - .62 - .05 * np.sin(s * .6)) / .05) ** 2) * smooth(1, 3, s) * smooth(10, 7, s)
    c.height -= .022 * muscle
    red = np.array([.140, .009, .008])
    c.paint(red * (.45 + .75 * strands + .15 * fine)[..., None], rough=.30, metal=.35, mask=hair * .92)
    # The rein lies along the neck.
    strap = smooth(.035, .025, np.abs(crest - .78 + .012 * s))
    c.height += .035 * strap
    patina(c, .10, 2.1)
    return c


def paint_head():
    c = Canvas(HEAD_LONG, 7.2, 120, wrap=True)
    cast(c, BRONZE * .98, .6)
    q, t = c.s / HEAD_LONG, c.t / 7.2
    d = np.minimum(t, 1 - t) * 2  # 0 along the top of the face, 1 under the jaw

    def spot(a, b, ra, rb, lean=0.0):
        x, y = (q - a), (d - b)
        return ((x + lean * y) / ra) ** 2 + (y / rb) ** 2
    # Eye socket with heavy lids.
    e = spot(.335, .335, .062, .075, .25)
    c.height += .11 * np.exp(-((np.sqrt(e) - 1.10) / .26) ** 2) - .06 * np.exp(-e * 1.4)
    c.height += .055 * np.exp(-spot(.30, .235, .10, .035, .8)) - .035 * np.exp(-spot(.335, .195, .10, .020, .8))
    # Cheek, the bone below the eye and the veins on the face.
    c.height -= .055 * np.exp(-((np.sqrt(spot(.215, .66, .20, .27)) - 1) / .085) ** 2) * smooth(.25, .5, d + q * .5)
    c.height += .050 * np.exp(-((d - .47 - .18 * (q - .45)) / .045) ** 2) * smooth(.40, .48, q) * smooth(.74, .60, q)
    for k in range(3):
        c.height += .016 * np.exp(-((d - .60 + .06 * k - .05 * np.sin(q * 24 + k * 2)) / .012) ** 2) * smooth(.44, .5, q) * smooth(.70, .62, q)
    # Flared nostril and the line of the mouth.
    n = spot(.885, .43, .038, .080, -.35)
    c.height += .10 * np.exp(-((np.sqrt(n) - 1.20) / .30) ** 2) - .14 * np.exp(-n * 1.1)
    mouth = np.abs(d - .735 + .5 * (q - .86) ** 2 * 8)
    c.height -= .085 * np.exp(-(mouth / .018) ** 2) * smooth(.76, .79, q)
    c.height += .030 * np.exp(-((mouth - .06) / .035) ** 2) * smooth(.78, .84, q)
    c.height -= .02 * np.exp(-((q - .955) / .010) ** 2) * (d < .4)
    # Bridle: a band over the nose, one across the brow and a strap down the cheek.
    band = np.maximum(smooth(.022, .017, np.abs(q - .665 - .03 * d)), smooth(.021, .016, np.abs(q - .185 + .02 * d)) * (d < .60))
    cheek = smooth(.040, .032, np.abs(d - .555 + .10 * np.cos((q - .42) * 5) * .4)) * smooth(.18, .19, q) * smooth(.675, .665, q)
    leather = np.maximum(band, cheek)
    c.height = c.height + .055 * leather + .012 * leather * np.sin(2 * np.pi * (q * 60 + d * 24))
    for a, b in ((.68, .52), (.18, .54)):
        r = np.hypot((q - a) * HEAD_LONG, (d - b) * 3.6)
        ang = np.arctan2((d - b) * 3.6, (q - a) * HEAD_LONG)
        c.height += .07 * np.sqrt(np.clip(1 - (r / .30) ** 2, 0, 1)) + .02 * np.cos(ang * 8) * (r < .28) * (r > .10)
        c.paint(BRONZE * 1.6, mask=(r < .30) * .7)
    # The forelock falls between the ears.
    lock = smooth(.17, .13, d + .20 * q) * smooth(.43, .36, q + .35 * d + .03 * np.sin(d * 90))
    hairs = .5 + .5 * np.sin(2 * np.pi * (d * 22 + 1.0 * np.sin(q * 11)))
    c.height += lock * (.05 + .045 * hairs)
    c.paint(np.array([.140, .009, .008]) * (.45 + .8 * hairs)[..., None], rough=.30, metal=.35, mask=lock * .92)
    patina(c, .11, 1.7)
    c.paint([.012, .010, .009], rough=.7, mask=np.clip(np.exp(-n * 1.3) * 1.2, 0, .95))
    return c


def paint_ear():
    c = Canvas(1.9, 2.0, 100, wrap=True)
    cast(c, BRONZE * .98, .5)
    k = np.abs(c.t / 2.0 - .5) * 2  # 0 at the opening
    side = np.abs(((c.t / 2.0) % 1) - .0)
    front = np.exp(-((np.minimum(side, 1 - side) - 0) / .17) ** 2)
    c.height -= .12 * front * smooth(1.75, 1.2, c.s)
    c.height += .012 * np.sin(2 * np.pi * (k * 12 + c.s)) * front
    patina(c, .16, 1.6)
    return c


def paint_mane():
    c = Canvas(3.5, 2.7, 100, wrap=True)
    s, t = c.s, c.t / 2.7
    k = t * 7 + .5 * np.sin(s * 1.6)
    strand = np.abs(np.sin(np.pi * k)) ** .6
    fine = .5 + .5 * np.sin(2 * np.pi * (t * 34 + .9 * np.sin(s * 1.6)))
    c.height += .060 * strand + .010 * fine
    red = np.array([.155, .010, .009])
    c.paint(red * (.40 + .75 * strand + .15 * fine)[..., None], rough=.28 + .05 * c.noise(.5), metal=.35)
    c.paint(BRONZE * 1.2, rough=.32, metal=1, mask=.55 * smooth(.90, 1.0, strand) * smooth(-.2, .8, c.noise(.7)))
    c.cavities(.08, 1.9)
    c.tint(.5 + .5 * c.shade)
    return c


def paint_tongue():
    c = Canvas(6.4, 3.0, 84)
    cast(c)
    z, x = c.s - .1 + TOP - 1.4, np.abs(c.t - 1.5)
    w = np.where(z < TOP + 2.7, 1.30, 1.30 * np.clip(1 - (np.clip(z - TOP - 2.7, 0, 2) / 2.0) ** 1.5, 0, 1)) - .20 * np.exp(-((z - TOP - 2.55) / .22) ** 2)
    c.height -= .035 * np.exp(-((w - x - .22) / .035) ** 2)
    for at, r in ((TOP + .95, .27), (TOP + 3.15, .23)):
        d = np.hypot(z - at, x)
        c.height -= .03 * np.exp(-((d - r - .08) / .035) ** 2)
        c.shade *= 1 - .5 * np.exp(-((d - r) / .06) ** 2)
    # A flame between the rivets.
    y = z - TOP - 1.95
    flame = np.abs(x - .30 * np.cos(y * 2.2) * smooth(.75, -.3, y)) - .05
    c.height -= .04 * np.exp(-(flame / .035) ** 2) * (np.abs(y) < .72)
    patina(c, .10, 2.3)
    return c


def paint_small(kind):
    c = Canvas(1, 1, 90)
    r = np.hypot(c.s - .5, c.t - .5)
    if kind == "ruby":
        c.paint(np.array([.20, .005, .006]) * (1 + .3 * c.clouds(.4))[..., None], rough=.05, metal=0)
        c.paint([.004, .002, .002], rough=.05, mask=smooth(.13, .10, np.hypot((c.s - .5) * 1.0, (c.t - .5) * 2.2)))
        c.shade *= .4 + .6 * smooth(.40, .25, r)
    else:
        cast(c, BRONZE * 1.25)
        c.height += .02 * c.noise(.15) - .03 * np.exp(-((r - .30) / .03) ** 2)
        patina(c, .10, 2)
    return c


def textures():
    first = [("socket", paint_socket), ("wood", paint_wood), ("wrap", paint_wrap), ("neck", paint_neck)]
    second = [("head", paint_head), ("collar", paint_collar), ("bronze", paint_ring, False), ("rope", paint_ring, True), ("mane", paint_mane),
              ("ear", paint_ear), ("tongue", paint_tongue), ("ruby", paint_small, "ruby"), ("rivet", paint_small, "rivet")]
    done = paint_all([("blade", paint_blade)] + first + second)
    atlas = Atlas(4096, 4096)
    UV["blade_a"] = atlas.place(done["blade"], 8, 8, 0, HALF + 1.2)
    UV["blade_b"] = atlas.place(done["blade"], 8, 630, HALF - 1.2, LONG)
    for row, y in ((first, 1250), (second, 2300)):
        x = 8
        for name, *_ in row:
            UV[name] = atlas.place(done[name], x, y)
            x += done[name].room + 20
    os.makedirs(OUT, exist_ok=True)
    return atlas


PLACE = {"handle": 0.0, "blade": TOP + BLADE / 2}

if __name__ == "__main__":
    textures().save(OUT, "ce_valyrian_arakh")
    export(OUT, "ce_valyrian_arakh", "Valyrian Steel Arakh", {"handle": handle, "blade": blade}, PLACE)
