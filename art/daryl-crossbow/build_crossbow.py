"""Builds Daryl's crossbow and its pictures. X is sideways, Y is up and Z points where it shoots. Run: python build_crossbow.py [--quick]"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from forge import Atlas, Canvas, blur, export, fill, follow, grid, join, paint_all, smooth, through

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
UV, SPOT = {}, {}
AXLE = np.array([31.0, 50.0])          # where the wheels turn: sideways and forward
WHEEL, OFF = 3.55, np.array([-.55, -.25])
STRING_Z, STRING_Y = AXLE[1] + OFF[1] - WHEEL - .05, 2.25
BACK = -29.0                           # the back end of the wood

# The stock from back to front: place, bottom, top and half width.
BODY = np.array([(-29, -1.1, 2.9, 1.55), (-23, -.9, 3.05, 1.7), (-16, -1.1, 2.9, 1.7), (-10, -2.0, 2.45, 1.65), (-5, -3.1, 2.05, 1.65), (0, -3.4, 1.85, 1.7), (6, -3.5, 1.7, 1.9), (12, -3.6, 1.6, 2.25),
                 (20, -3.8, 1.6, 2.4), (27.5, -3.7, 1.6, 2.35), (31, -3.3, 1.6, 2.15), (42, -3.2, 1.6, 2.15), (46, -3.7, 1.6, 2.4), (55, -3.7, 1.6, 2.4), (59.5, -3.5, 1.55, 2.3), (60.2, -3.1, 1.4, 2.0)], float)
body = lambda z: np.stack([through(z, BODY[:, 0], BODY[:, k]) for k in (1, 2, 3)], -1)


# ---------- painting ----------

def groove(d, w):
    return np.exp(-(d / w) ** 2)


def walnut(c, dark=1.0):
    """Oiled dark wood with long grain, handled for years."""
    warp = c.t + .55 * c.noise(16, 3.5) + .10 * c.noise(5, 1)
    grain = .5 + .5 * np.sin(2 * np.pi * (warp / .62 + .8 * c.noise(24, 2.2)))
    pores = smooth(.55, 1.2, c.noise(1.3, .045))
    cloud = c.clouds(6)
    c.paint(np.array([.088, .036, .017]) * dark * (1 + .15 * cloud + .10 * c.noise(5, .1))[..., None], rough=.40 + .05 * cloud, metal=0)
    c.paint(np.array([.024, .010, .006]) * dark, rough=.46, mask=.62 * grain ** 2.2)
    c.paint([.018, .009, .006], rough=.6, mask=.55 * pores)
    c.height += -.006 * pores + .004 * grain
    m = c.scratches(110, 3.5, .014, 0, 1.2)
    c.paint([.17, .085, .045], rough=.5, mask=.45 * m)
    return cloud


def iron(c, dark=.35):
    """Blackened iron, rubbed bright on the high spots."""
    cloud, fine = c.clouds(2.6), c.specks(.14)
    c.paint(np.array([.105, .105, .112]) * (1 + .18 * cloud + .10 * fine)[..., None], rough=.44 + .07 * cloud, metal=.95)
    c.paint([.020, .019, .020], rough=.62, metal=.4, mask=np.clip(dark + .55 * smooth(.1, .9, cloud + .5 * fine), 0, 1) * .8)
    c.paint([.11, .050, .024], rough=.75, metal=.2, mask=.30 * smooth(.5, 1.3, c.clouds(1.6)))
    c.height += .010 * c.clouds(1.0) + .003 * fine


def rubbed(c, size=.12, strength=1.8, amount=.8):
    proud = c.cavities(size, strength)
    c.paint([.40, .40, .415], rough=.27, metal=1, mask=amount * smooth(.10, .55, proud) * smooth(-.8, .3, c.noise(.8)))


def paint_body():
    c = Canvas(90, 16.4, 22.6, wrap=True)
    walnut(c)
    z = c.s - .4 + BACK
    # Side seams of the shape: worn edges along the top corners.
    for t in (4.0, 12.4):
        c.paint([.19, .092, .046], rough=.34, mask=.45 * groove(c.t - t, .35) * smooth(-.6, .5, c.noise(3, .5)))
    # Tally notches cut by the thumb, and a carved line where the wood swells.
    for i in range(7):
        a = groove(z - 6.1 - i * .62, .085) * smooth(.95, .75, np.abs(c.t - 3.1))
        c.height -= .09 * a
        c.paint([.015, .008, .006], rough=.7, mask=.85 * a)
    for q in (-17.5, -17.0, 45.0, 45.45):
        c.height -= .05 * groove(z - q, .07)
        c.paint([.018, .010, .007], rough=.65, mask=.7 * groove(z - q, .08))
    c.cavities(.22, 1.5)
    return c


def paint_bar():
    c = Canvas(40, 10.4, 26, wrap=True)
    walnut(c, .92)
    c.cavities(.22, 1.4)
    return c


def feathers(c, x0, x1, base, flip=1):
    """An outstretched wing: three rows of long feathers sweeping back. Returns height and outline."""
    h, inside = np.zeros_like(c.s), np.zeros(c.s.shape, bool)
    # Rows from the back: long flight feathers, then shorter ones, then small ones along the arm.
    for count, reach, thick, lift in ((15, 1.0, .33, 0), (13, .62, .30, .04), (11, .34, .27, .08)):
        for i in range(count):
            k = i / (count - 1)
            root = np.array([x0 + (x1 - x0) * (.02 + .52 * k), base + .75 - 1.15 * np.sin(np.pi * (.10 + .55 * k))])
            angle = np.radians(82 - 72 * k ** .9)
            long = (2.3 + 3.3 * k ** 1.2) * reach + .25
            d = np.array([np.cos(angle), np.sin(angle)])
            q = ((c.s - root[0]) * d[0] + (c.t - root[1]) * d[1]) / long
            side = -(c.s - root[0]) * d[1] + (c.t - root[1]) * d[0] + .22 * long * .5 * (q ** 2)
            wide = thick * np.sqrt(np.clip(1 - (np.clip(q, 0, 1.0) * 2 - 1) ** 8, 0, 1)) * (1 - .35 * q)
            on = (q > 0) & (q < 1) & (np.abs(side) < wide)
            g = .055 + lift + .035 * (1 - np.abs(side) / np.maximum(wide, .01)) - .030 * groove(side, .035) + .012 * np.sin((q * long + np.abs(side) * 1.4) * 2 * np.pi / .16)
            h = np.where(on, g, h)
            inside |= on
    return h, inside


def paint_plate():
    """The iron side plate with a wing on it."""
    c = Canvas(14.4, 5.2, 48)
    iron(c, .30)
    d = np.minimum(np.minimum(c.s - .2, 14.2 - c.s), np.minimum(c.t - .2, 5.0 - c.t))
    c.height += .05 * groove(d - .16, .10) - .05 * groove(d - .36, .06)
    h, on = feathers(c, 1.6, 12.6, 1.75)
    c.height += h
    c.paint([.33, .31, .28], rough=.32, metal=1, mask=.80 * on)
    c.paint([.012, .012, .013], rough=.7, metal=.3, mask=.75 * np.clip(blur(on.astype(float), 5 * c.scale / 48) * 2 - on * 2, 0, 1))
    for x, y in ((.95, .85), (13.45, .85), (.95, 4.35), (13.45, 4.35)):
        r = np.hypot(c.s - x, c.t - y)
        c.height += .13 * np.sqrt(np.clip(1 - (r / .34) ** 2, 0, 1)) - .04 * groove(r - .42, .06)
    rubbed(c)
    return c


def paint_iron():
    c = Canvas(16, 9, 44)
    iron(c)
    c.scratches(130, 2, .008)
    rubbed(c, .15, 1.5, .5)
    return c


def paint_rail():
    """The groove the bolt slides along, polished by use."""
    c = Canvas(48, 3.4, 40)
    iron(c, .25)
    mid = c.t - 1.7
    c.paint([.36, .355, .35], rough=.25, metal=1, mask=.85 * groove(np.abs(mid) - .42, .18) * smooth(-1.2, .2, c.noise(5, .3)))
    c.height -= .16 * smooth(.40, .10, np.abs(mid))
    c.paint([.055, .052, .050], rough=.4, metal=.9, mask=.7 * smooth(.30, .05, np.abs(mid)))
    for x in np.arange(3, 48, 7.0):
        r = np.hypot(c.s - x, np.abs(mid) - .72)
        c.height += .05 * smooth(.14, .10, r)
    rubbed(c)
    return c


def paint_limb():
    """Layers of ash and horn glued together, bound with cord at intervals."""
    c = Canvas(34, 5.0, 38, wrap=True)
    layer = (c.t % 2.5) / 2.5
    walnut(c, .62)
    pale = smooth(.42, .46, layer) * smooth(.62, .58, layer)
    c.paint(np.array([.225, .140, .070]) * (1 + .12 * c.noise(6, .12))[..., None], rough=.36, mask=.75 * pale)
    for q in (.43, .61):
        c.height -= .03 * groove(layer - q, .012)
        c.paint([.015, .009, .006], rough=.6, mask=.8 * groove(layer - q, .012))
    for start, long in ((5.2, 2.2), (13.0, 1.3), (20.0, 1.3), (26.6, 2.6)):
        on = smooth(-.03, .03, c.s - start) * smooth(.03, -.03, c.s - start - long)
        lay = ((c.s - start) / .17 + c.t / 5.0) % 1
        cord = np.sqrt(np.clip(1 - ((lay - .5) / .52) ** 2, 0, 1))
        c.height = c.height * (1 - on) + on * (.10 + .06 * cord)
        c.paint(np.array([.105, .068, .040]) * (.5 + .6 * cord + .12 * c.noise(1))[..., None], rough=.62, metal=0, mask=on)
    c.cavities(.15, 1.5)
    return c


def paint_wheel():
    """The flat side of a wheel, and room for its hub."""
    c = Canvas(8.4, 8.4, 56)
    iron(c, .2)
    x, y = c.s - 4.2, c.t - 4.2
    r = np.hypot(x, y)
    c.height += .05 * groove(r - 3.30, .10) - .05 * groove(r - 3.08, .06) + .05 * groove(r - 2.72, .09)
    a = np.arctan2(y, x)
    dots = np.hypot((((a / (2 * np.pi) * 24) % 1) - .5) * 2 * np.pi * 2.93 / 24, r - 2.92)
    c.height += .035 * smooth(.09, .05, dots)
    # The hub is brass.
    hub = np.hypot(x - OFF[0] * -1, y - OFF[1] * -1)
    c.paint([.46, .285, .085], rough=.33, metal=1, mask=.92 * smooth(1.12, 1.06, hub))
    c.height += .05 * groove(hub - .95, .10) - .04 * groove(hub - .62, .07)
    rubbed(c)
    return c


def paint_fitting():
    """Small iron and brass parts that move with the bow arms. The left half is iron, the right is brass."""
    c = Canvas(12, 5, 40)
    iron(c, .25)
    brass = smooth(5.95, 6.05, c.s)
    c.paint(np.array([.44, .270, .080]) * (1 + .15 * c.clouds(2))[..., None], rough=.36, metal=1, mask=.95 * brass)
    c.paint([.10, .050, .018], rough=.55, metal=.6, mask=.5 * brass * smooth(.2, 1, c.clouds(1.5)))
    rubbed(c, .15, 1.4, .4)
    return c


def paint_string():
    c = Canvas(16, 1.6, 40, wrap=True)
    twist = (c.s / .42 + c.t / .8) % 1
    c.height = .06 * np.sqrt(np.clip(1 - ((twist - .5) / .52) ** 2, 0, 1)) + .008 * c.noise(1, .08)
    c.paint(np.array([.30, .215, .125]) * (.62 + .45 * np.sin(np.pi * twist) + .08 * c.noise(1.5))[..., None], rough=.62, metal=0)
    # The middle is bound with dark thread where it pushes the bolt.
    on = smooth(12, 12.05, c.s)
    thread = (c.s / .12) % 1
    c.height = c.height * (1 - on) + on * .04 * np.sin(np.pi * thread)
    c.paint(np.array([.045, .024, .015]) * (.6 + .6 * np.sin(np.pi * thread))[..., None], rough=.55, mask=on)
    c.cavities(.10, 1.4)
    return c


def paint_leather():
    c = Canvas(12.6, 17.2, 27, wrap=True)
    lay = c.s / 1.9 + c.t / 17.2
    q = lay % 1
    tone = np.sin(np.floor(lay) * 12.9898) * 43758.5453 % 1
    c.height = .11 * q - .09 * groove(np.minimum(q, 1 - q), .03) + .012 * c.clouds(1) + .006 * c.specks(.12)
    c.paint(np.array([.052, .027, .017]) * (.75 + .5 * tone + .2 * c.clouds(3))[..., None], rough=.50, metal=0)
    c.paint([.150, .085, .052], rough=.42, mask=.5 * smooth(.78, .98, q) * smooth(-.4, .5, c.noise(1.2)))
    c.scratches(50, 1.4, .01)
    c.cavities(.2, 1.4)
    return c


def paint_bolt():
    """Shaft on the left, feather on the right."""
    c = Canvas(34, 2.2, 38)
    shaft = c.s < 25
    c.paint(np.array([.235, .140, .070]) * (1 + .15 * c.noise(5, .08))[..., None], rough=.45, metal=0)
    for q in (.9, 9.2):
        on = groove(c.s - q, .45) > .4
        c.paint([.060, .020, .014], rough=.5, mask=.9 * on)
    c.paint([.13, .13, .14], rough=.36, metal=1, mask=smooth(20.9, 21.0, c.s) * shaft)
    u, v = c.s - 25.4, c.t - .1
    vein = np.sin(2 * np.pi * (u * 1.0 + v * .9) / .15)
    c.paint(np.array([.50, .47, .42]) * (1 + .08 * vein)[..., None], rough=.6, metal=0, mask=1.0 * ~shaft)
    c.paint([.075, .055, .042], rough=.6, mask=.9 * ~shaft * smooth(.35, .75, np.sin(2 * np.pi * (u + .5 * v) / 2.6) + .3 * c.noise(.6)))
    c.height = .010 * np.where(shaft, 0, vein)
    return c


# ---------- shapes ----------

def cap(P, uv, facing):
    """Closes the end of a bar. P is a ring of points."""
    P = P[:-1] if np.allclose(P[0], P[-1]) else P
    mid = P.mean(0)
    n = len(P)
    Q = np.r_[P, mid[None]]
    T = np.array([(i, (i + 1) % n, n) for i in range(n)])
    if np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]).sum(0) @ np.asarray(facing, float) < 0:
        T = T[:, ::-1]
    return Q, uv(Q), T


def outline(low, high, half, corner=.38):
    """A box shape with softened corners, from the middle of the bottom all the way round."""
    c = np.minimum(corner * 2 * half, (high - low) * .30)
    k = .30 * c
    right = [(0, low), (half - c, low), (half - k, low + k), (half, low + c), (half, high - c * .8), (half - k * .8, high - k * .7), (half - c * .8, high), (0, high)]
    return np.array(right + [(-x, y) for x, y in right[-2::-1]])


def flat_uv(name, a, b, at, k=1.0):
    """Paints a part straight from one side. a and b are the directions that run across the picture."""
    return lambda P: UV[name](at[0] + (P @ np.asarray(a, float)) * k, at[1] + (P @ np.asarray(b, float)) * k)


def stock():
    z = np.array([-29, -26, -23, -19.5, -16, -13, -10, -7.5, -5, -2.5, 0, 3, 6, 9, 12, 16, 20, 24, 27.5, 31, 36, 42, 46, 50, 55, 58, 59.5, 60.2])
    S = [outline(*body(q)) for q in z]
    P = np.array([np.c_[o, np.full(len(o), q)] for o, q in zip(S, z)])
    run = np.array([np.concatenate([[0], np.cumsum(np.hypot(*np.diff(o, axis=0).T))]) for o in S])
    t = run / run[:, -1:] * 16.4
    parts = [grid(P, UV["body"](z[:, None] - BACK + .4, t), P * [0, 0, 1] - [0, .8, 0])]
    parts.append(cap(P[-1], flat_uv("iron", (1, 0, 0), (0, 1, 0), (3, 5)), (0, 0, 1)))
    # Leather where the left hand holds it.
    q = np.array([30.6, 30.8, 33, 36, 39, 42.2, 42.4])
    S = []
    for i, v in enumerate(q):
        lo, hi, half = body(v)
        g = .03 if i in (0, len(q) - 1) else .17
        S.append(np.c_[outline(lo - g, hi + .02, half + g), np.full(15, v)])
    P = np.array(S)
    parts.append(grid(P, UV["leather"](q[:, None] - 30.6 + .3, run[0][None] / run[0][-1] * 17.2), P * [0, 0, 1] - [0, .8, 0]))
    # The lower bar of the open butt, with the grip at its front.
    path = follow([(3.6, -1.4), (.6, -4.4), (-2.6, -7.2), (-7, -8.7), (-13, -8.9), (-20, -8.6), (-29, -8.7)], 17)
    size = through(np.linspace(0, 1, 17), [0, .16, .32, .5, .75, 1], [1.45, 1.62, 1.55, 1.30, 1.35, 1.75])
    parts.append(bar(np.c_[np.zeros(17), path[:, 1], path[:, 0]], size, "bar", 10, .92, 10.4))
    return parts


def bar(path, radius, name, sides=8, squash=1.0, tall=None, start=.3, ends=(False, False), across=(1, 0, 0), k=1.0):
    """A round bar along a path. across is the direction that squash works on."""
    p = np.asarray(path, float)
    radius = np.broadcast_to(radius, len(p))
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.broadcast_to(across, d.shape) - d * (d @ np.asarray(across, float))[:, None]
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(d, side)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    P = p[:, None] + radius[:, None, None] * (squash * np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * up[:, None])
    run = start + k * np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    tall = tall or SPOT[name][1]
    out = [grid(P, UV[name](run[:, None], a[None] / (2 * np.pi) * tall), p[:, None])]
    for on, i, way in ((ends[0], 0, -1), (ends[1], -1, 1)):
        if on:
            s = run[i]
            q, _, T = cap(P[i], lambda Q: np.zeros((len(Q), 2)), d[i] * way)
            out.append((q, UV[name](np.full(len(q), s - way * .1), np.r_[a[:-1] / (2 * np.pi) * tall, tall / 2]), T))
    return join(out)


def box(lo, hi, name="iron", at=(8, 4.5), bevel=.16, k=1.0):
    """A block with softened edges."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    b = min(bevel, *(h * .45))
    parts = []
    for ax in range(3):
        for s in (1, -1):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            # Every face is a flat middle; the strips between faces are added below.
            P = np.zeros((2, 2, 3))
            for i, p in enumerate((-1, 1)):
                for j, q in enumerate((-1, 1)):
                    P[i, j, ax], P[i, j, u], P[i, j, v] = s * h[ax], p * (h[u] - b), q * (h[v] - b)
            parts.append((P + c, ax, c - 0))
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for p in (-1, 1):
            for q in (-1, 1):
                P = np.zeros((2, 2, 3))
                for i, e in enumerate((-1, 1)):
                    P[i, :, ax] = e * (h[ax] - b)
                P[:, 0, u], P[:, 0, v] = p * h[u], q * (h[v] - b)
                P[:, 1, u], P[:, 1, v] = p * (h[u] - b), q * h[v]
                parts.append((P + c, u, c))
    out = []
    for P, ax, mid in parts:
        uv = UV[name](at[0] + (P[..., (ax + 1) % 3] - c[(ax + 1) % 3]) * k, at[1] + (P[..., (ax + 2) % 3] - c[(ax + 2) % 3]) * k)
        out.append(grid(P, uv, mid))
    for sx in (1, -1):
        for sy in (1, -1):
            for sz in (1, -1):
                s = np.array([sx, sy, sz])
                P = np.array([c + s * (h - b * (1 - np.eye(3)[i])) for i in range(3)])
                n = np.cross(P[1] - P[0], P[2] - P[0])
                out.append((P, UV[name](np.full(3, at[0]) + [0, .1, 0], np.full(3, at[1]) + [0, 0, .1]), np.array([[0, 1, 2]] if n @ s > 0 else [[0, 2, 1]])))
    return join(out)


def prism(points, x0, x1, bevel=.18):
    """A thick plate cut to an outline of forward and up points."""
    o = np.array(points, float)
    d = np.roll(o, -1, 0) - np.roll(o, 1, 0)
    side = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
    side *= np.sign(np.einsum("ij,ij->", side, o - o.mean(0)))
    lo, hi = min(x0, x1), max(x0, x1)
    loop = lambda k, x: np.c_[np.full(len(o) + 1, x), (o - side * k)[np.r_[np.arange(len(o)), 0]][:, ::-1]]
    P = np.array([loop(bevel, lo), loop(0, lo + bevel), loop(0, hi - bevel), loop(bevel, hi)])
    uv = lambda P: UV["iron"](8 + P[..., 2] - 58 + .5 * (P[..., 0] - lo), 4.5 + P[..., 1] * .8)
    mid = np.r_[(lo + hi) / 2, o.mean(0)[::-1]]
    parts = [grid(P, uv(P), mid)]
    T = fill(o - side * bevel)
    for i, way in ((0, -1), (-1, 1)):
        Q = P[i, :-1]
        n = np.cross(Q[T[0, 1]] - Q[T[0, 0]], Q[T[0, 2]] - Q[T[0, 0]])[0]
        parts.append((Q, uv(Q), T if n * way > 0 else T[:, ::-1]))
    return join(parts)


def ironwork():
    parts = []
    # The butt plate, gently hollowed to sit on the shoulder.
    y = np.linspace(-11.4, 3.5, 7)
    dip = .55 * np.sin(np.linspace(0, np.pi, 7))
    ring = lambda k, z: np.array([np.r_[(x * k, yy, z + d)] for yy, d, x in zip(y, dip, [1.1, 1.75, 1.9, 1.85, 1.85, 1.8, 1.1])])
    for z0, z1, k0, k1 in ((-28.8, -29.0, .93, 1), (-29.0, -30.4, 1, 1), (-30.4, -30.7, 1, .88)):
        loops = [np.r_[ring(k, z), (ring(k, z) * [-1, 1, 1])[::-1], ring(k, z)[:1]] for k, z in ((k0, z0), (k1, z1))]
        P = np.array(loops)
        parts.append(grid(P, UV["iron"](P[..., 2] + 31.5 + np.abs(P[..., 0]), 4.5 + P[..., 1] * .28), P * [0, 1, 1] * [0, .8, 1] + [0, -.8, 0]))
    for z, k, way in ((-28.8, .93, 1), (-30.7, .88, -1)):
        a = ring(k, z)
        P = np.stack([a, a * [-1, 1, 1]])
        parts.append(grid(P, UV["iron"](8 + P[..., 0], 4.5 + P[..., 1] * .28), P - [0, 0, way]))
    # The groove for the bolt and the lock that holds the string.
    z = np.array([12.6, 13.0, 21, 30, 40, 50, 59.4, 60.6])
    edge = np.array([(-1.15, 1.35), (-1.12, 1.70), (-.95, 1.84), (0, 1.84), (.95, 1.84), (1.12, 1.70), (1.15, 1.35)])
    P = np.array([np.c_[edge * [1, 1] - [0, .3 if i in (0,) else 0], np.full(7, q)] for i, q in enumerate(z)])
    parts.append(grid(P, UV["rail"](z[:, None] - 12.5, 1.7 + np.array([-1.62, -1.35, -1.0, 0, 1.0, 1.35, 1.62])[None]), P * [0, 0, 1]))
    parts.append(cap(P[-1], flat_uv("iron", (1, 0, 0), (0, 1, 0), (3, 3)), (0, 0, 1)))
    a = np.linspace(-.15, 1.15, 8) * np.pi
    for x0, x1 in ((-1.05, -.38), (.38, 1.05)):
        P = np.array([np.c_[np.full(8, x), 1.55 + 1.12 * np.sin(a), 21.6 + 1.25 * np.cos(a)] for x in (x0, x1)])
        parts.append(grid(P, UV["fitting"](8 + P[..., 0], 2.5 + (P[..., 2] - 21.6)), np.array([0, 1.55, 21.6]) + [[[x0, 0, 0]], [[x1, 0, 0]]]))
        for i, way in ((0, -1), (1, 1)):
            parts.append(cap(P[i], flat_uv("fitting", (0, 0, 1), (0, 1, 0), (9.5 - 21.6, 1.0)), (way, 0, 0)))
    # A small notched sight behind the lock.
    parts += [box((-.95, 1.6, 9.4), (-.28, 3.0, 9.9), bevel=.08), box((.28, 1.6, 9.4), (.95, 3.0, 9.9), bevel=.08), box((-.95, 1.5, 8.6), (.95, 2.1, 10.8), bevel=.1)]
    # Side plates with the wing. The wing points back on both sides.
    for s in (1, -1):
        zz, yy = np.array([13.2, 13.35, 27.05, 27.2]), np.array([-3.05, -2.9, 1.1, 1.25])
        P = np.array([[(s * (2.38 if i in (0, 3) or j in (0, 3) else 2.62), h, q) for j, h in enumerate(yy)] for i, q in enumerate(zz)])
        parts.append(grid(P, UV["plate"](14.2 - (P[..., 2] - 13.2), 5.0 - (P[..., 1] + 3.05) * 1.116), np.array([0, 0, 0]) + P * [0, 1, 1]))
    # Trigger and its guard.
    guard = follow([(0, -3.4, 13.4), (0, -5.0, 13.6), (0, -6.8, 12.0), (0, -7.0, 8.6), (0, -6.3, 5.6), (0, -5.1, 3.4), (0, -4.2, 2.6)], 15)
    parts.append(bar(guard, .34, "iron", 6, 1.6, 2.6, 1))
    parts.append(bar(follow([(0, -3.0, 9.6), (0, -4.3, 9.9), (0, -5.4, 9.2), (0, -6.0, 8.2)], 7), [.42, .40, .38, .36, .33, .28, .2], "fitting", 6, 1.2, 2.2, 7, (False, True)))
    # The front block that carries the bow arms, open in the middle for the bolt.
    for s in (1, -1):
        parts.append(prism([(54.2, -3.4), (55.6, 1.0), (56.6, 3.6), (57.8, 4.3), (61.4, 4.3), (62.2, 3.6), (62.2, 2.2), (60.9, .85), (62.2, -.5), (62.2, -3.4), (61.0, -4.3), (55.4, -4.3)], s * 2.05, s * 3.35))
        for y in (3.0, -1.3):
            # Pockets that grip the root of each arm, with a brass bolt through them.
            shape = np.array([(-1, -.6), (-.6, -1), (.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6), (-1, -.6)])
            rows = [np.c_[np.full(9, s * x), y + shape[:, 1] * h, z + shape[:, 0] * w] for x, z, h, w in ((3.0, 59.6, 1.22, 1.75), (4.6, 59.8, 1.22, 1.75), (5.0, 59.9, 1.12, 1.55), (7.0, 60.25, 1.05, 1.35), (7.6, 60.35, 1.14, 1.42), (8.0, 60.4, 1.14, 1.42), (8.15, 60.42, .9, 1.1))]
            P = np.array(rows)
            parts.append(grid(P, UV["iron"](4 + np.abs(P[..., 0]), 4.5 + np.linspace(-3.2, 3.2, 9)[None]), P * [1, 0, 0] + np.array([[[0, y, q[0, 2] + shape[0, 0] * -0 ]] for q in rows]) * [0, 1, 0] + [0, 0, 60]))
            up = 1 if y > 0 else -1
            parts.append(bar([(s * 5.9, y + up * 1.0, 60.05), (s * 5.9, y + up * 1.32, 60.05), (s * 5.9, y + up * 1.45, 60.05)], [.62, .62, .42], "fitting", 6, 1, 2.4, 7, (False, True), (1, 0, 0)))
        parts.append(bar([(s * 3.2, .85, 57.9), (s * 3.55, .85, 57.9), (s * 3.7, .85, 57.9)], [.75, .75, .5], "fitting", 6, 1, 2.4, 7, (False, True), (0, 1, 0)))
        # The slot the cables pass through.
        a, b = sorted((s * 2.0, s * 2.62))
        parts.append(box((a, .05, 48.6), (b, 1.45, 53.0), at=(8, 4), bevel=.12))
    parts.append(box((-3.3, -4.7, 54.8), (3.3, -3.3, 61.8), at=(8, 4.5), bevel=.35))
    # Foot loop.
    half = [(3.6, -2.6, 61.0), (4.0, -2.7, 63.0), (6.2, -2.9, 67.0), (7.6, -3.0, 70.8), (7.0, -3.0, 72.6), (4.5, -3.0, 73.0)]
    loop = follow(half + [(0, -3.0, 73.1)] + [(-x, y, z) for x, y, z in half[::-1]], 27)
    parts.append(bar(loop, .52, "iron", 7, 1.0, 3.2, 1, across=(0, 1, 0), k=.24))
    return parts


def bow():
    """The two bow arms with their wheels, the string and the crossed cables."""
    parts = []
    xz = follow([(4.9, 59.7), (9, 60.5), (14.5, 60.5), (20.5, 58.8), (26, 55.2), (30, 51.4), (31.9, 49.1)], 17)
    for s in (1, -1):
        for y in (3.05, -1.35):
            # The arms spread around the wheel, one above and one below.
            lift = y + (-.12 if y > 0 else .55) * smooth(18, 30, xz[:, 0])
            p = np.c_[s * xz[:, 0], lift, xz[:, 1]]
            d = np.gradient(xz, axis=0)
            d /= np.linalg.norm(d, axis=1, keepdims=True)
            n = np.c_[s * d[:, 1], 0 * d[:, 0], -d[:, 0]]
            k = np.linspace(0, 1, 17)
            thick, tall = through(k, [0, .3, .8, 1], [.80, .72, .52, .46]), through(k, [0, .5, .9, 1], [.78, .66, .56, .50])
            shape = np.array([(-1, -.7), (-.7, -1), (.7, -1), (1, -.7), (1, .7), (.7, 1), (-.7, 1), (-1, .7), (-1, -.7)])
            P = p[:, None] + n[:, None] * (shape[None, :, :1] * thick[:, None, None]) + np.array([0, 1, 0]) * (shape[None, :, 1:] * tall[:, None, None])
            run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(xz, axis=0).T))])
            peri = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(shape, axis=0).T))])
            parts.append(grid(P, UV["limb"](run[:, None] * .98 + .2, peri[None] / peri[-1] * 5.0), p[:, None]))
            out = np.array([s * d[-1, 0], 0, d[-1, 1]])
            parts.append(cap(P[-1], flat_uv("limb", (0, 1, 0), (0, 0, 1), (33 - lift[-1], 2.5 - xz[-1, 1])), out))
            # An iron cap on the tip.
            m = slice(-4, None)
            Q = p[m][:, None] + n[m][:, None] * (shape[None, :, :1] * (thick[m] + .10)[:, None, None]) + np.array([0, 1, 0]) * (shape[None, :, 1:] * (tall[m] + .10)[:, None, None])
            Q[-1] += out * .15
            parts.append(grid(Q, UV["fitting"](run[m][:, None] - run[-4] + .4, peri[None] / peri[-1] * 4.6 + .2), p[m][:, None]))
            parts.append(cap(Q[-1], flat_uv("fitting", (0, 1, 0), (0, 0, 1), (3 - lift[-1], 2.5 - xz[-1, 1])), out))
        parts.append(wheel(s))
    # The pins the wheels turn on.
        x, z = s * AXLE[0], AXLE[1]
        parts.append(bar([(x, -1.75, z), (x, -1.6, z), (x, 3.75, z), (x, 3.9, z)], [.30, .42, .42, .30], "fitting", 8, 1, 2.6, 7, (True, True), (1, 0, 0), .8))
    # String: dead straight from wheel to wheel. The bound middle is thicker.
    end = AXLE[0] + OFF[0]
    x = np.r_[np.linspace(-end, -3.2, 9), np.linspace(-2.8, 2.8, 5), np.linspace(3.2, end, 9)]
    size = np.where(np.abs(x) < 3, .27, .20)
    p = np.c_[x, np.full(len(x), STRING_Y), np.full(len(x), STRING_Z)]
    one = bar(p, size, "string", 6, 1, 1.6, 0, (True, True), (0, 1, 0))
    u = np.where(np.abs(one[0][:, 0]) < 2.95, 12.4 + (one[0][:, 0] + 2.95) * .5, .3 + np.abs(one[0][:, 0] / end) * 11)
    _, v = SPOT["string"][2](one[1])
    parts.append((one[0], UV["string"](u, v), one[2]))
    # Cables: each runs from the front of one wheel to the pin of the other, so they cross in the middle.
    for s, y in ((1, .95), (-1, .62)):
        a, b = np.array([s * (end - .4), y, AXLE[1] + OFF[1] + WHEEL - .25]), np.array([-s * (AXLE[0] - .2), y, AXLE[1] - .9])
        q = a + (b - a) * np.linspace(0, 1, 8)[:, None]
        parts.append(bar(q, .14, "string", 5, 1, 1.6, .3, (False, False), (0, 1, 0), .17))
    return parts


def wheel(s):
    """A spoked iron wheel, hung a little off its middle so it pulls like a cam."""
    c = np.array([s * (AXLE[0] + OFF[0]), 0, AXLE[1] + OFF[1]])
    hub = np.array([s * AXLE[0], 0, AXLE[1]])
    a = np.linspace(0, 2 * np.pi, 25)
    parts = []
    flat = lambda P: UV["wheel"](4.2 + (P[..., 0] - c[0]) * s, 4.2 + (P[..., 2] - c[2]))
    at = lambda r, y: np.stack([c[0] + r * np.cos(a), np.full(25, y), c[2] + r * np.sin(a)], -1)
    # The rim with two grooves: the upper one for the string, the lower one for the cable.
    rim = [(2.55, 2.62), (3.62, 2.62), (3.42, 2.42), (3.42, 2.08), (3.70, 1.88), (3.70, 1.42), (3.30, 1.16), (3.30, .74), (3.62, .50), (2.55, .50), (2.55, 2.62)]
    P = np.array([at(r, y) for r, y in rim])
    mid = np.array([at(3.05, 1.55)])
    uv = flat(np.array([at(min(r, 3.6) - (.25 if 0 < i < 9 and i not in (1, 8) else 0), y) for i, (r, y) in enumerate(rim)]))
    parts.append(grid(P, uv, mid))
    # Spokes from the pin to the rim.
    for i in range(5):
        t = 2 * np.pi * i / 5 + .5
        far = c + np.array([np.cos(t) * 2.8, 1.55, np.sin(t) * 2.8])
        near = hub + [0, 1.55, 0]
        d = (far - near) / np.linalg.norm(far - near)
        side = np.cross(d, [0, 1, 0])
        w = np.array([[.42, .55], [.30, .42]])
        P = np.array([[e + side * x * b + np.array([0, y * h, 0]) for x, y in ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))] for e, (b, h) in zip((near, far), w)])
        parts.append(grid(P, flat(P), np.array([[near], [far]])))
    h = np.linspace(0, 2 * np.pi, 13)
    P = np.array([np.c_[hub[0] + r * np.cos(h), np.full(13, y), hub[2] + r * np.sin(h)] for y, r in ((.35, .001), (.35, .95), (.5, 1.08), (2.6, 1.08), (2.75, .95), (2.75, .001))])
    parts.append(grid(P, flat(P), hub + [0, 1.55, 0]))
    return join(parts)


def bolts():
    """Three spare bolts slung under the right bow arm, their points in a leather boot."""
    parts = []
    for i, z in enumerate((52.4, 55.0, 57.6)):
        y, x0, x1 = -5.6 - .12 * i, 2.6, -24.5 + .9 * i
        parts.append(bar([(x0, y, z), (-6, y, z), (-16, y, z), (x1, y, z)], .34, "bolt", 6, 1, 2.2, .4, (False, True), (0, 1, 0), .74))
        for t in (np.pi / 2, np.pi * 7 / 6, np.pi * 11 / 6):
            d = np.array([0, np.sin(t), np.cos(t)])
            shape = [(x1 + 1.2, .25), (x1 + 1.0, 1.05), (x1 + 2.4, 1.15), (x1 + 6.6, .55), (x1 + 7.4, .25)]
            P = np.array([np.array([x, y, z]) + d * r for x, r in shape])
            uv = UV["bolt"](25.6 + (P[:, 0] - x1 - 1.0) * 1.15, .15 + (np.array([r for _, r in shape]) - .25) * 2.0)
            n = np.cross([1, 0, 0], d) * .03
            T = fill(np.array(shape))
            up = np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]]) @ n > 0
            parts += [(P + n, uv, T if up else T[:, ::-1]), (P - n, uv, T[:, ::-1] if up else T)]
    # The boot and the clip that hold them.
    x = np.array([3.9, 3.6, .5, -3.0, -3.2])
    S = np.array([np.c_[np.full(15, q), outline(-6.75 + g, -4.45 - g, 4.15 - g, .16)[:, 1], 55.0 + outline(-6.75, -4.45, 4.15 - g, .16)[:, 0]] for q, g in zip(x, (.45, .05, 0, 0, .3))])
    run = np.linspace(0, 1, 15) * 17.2
    parts.append(grid(S, UV["leather"](4.4 - x[:, None], run[None]), S * [1, 0, 0] + [0, -5.6, 55.0]))
    parts.append(cap(S[0], flat_uv("leather", (0, 1, 0), (0, 0, 1), (10, 8 - 55)), (1, 0, 0)))
    parts.append(cap(S[-1], flat_uv("leather", (0, 1, 0), (0, 0, 1), (10, 8 - 55)), (-1, 0, 0)))
    parts.append(box((-14.4, -6.6, 51.2), (-13.4, -5.0, 58.7), bevel=.18, at=(8, 4.5)))
    parts.append(bar([(-13.9, -5.2, 57.4), (-9.5, -4.4, 58.4), (-4.4, -3.5, 59.2)], .36, "iron", 6, 1.0, 2.4, 1))
    return parts


def crossbow():
    return join(stock() + ironwork() + bow() + bolts())


# ---------- how it bends ----------

def bending(P, UVs):
    """Tells the game what bends. Blue is how much a spot follows the bow, green is how far the string pulls it back."""
    name = np.full(len(P), "", dtype=object)
    for k, (box_, _, _) in SPOT.items():
        x0, y0, x1, y1 = box_
        name[(UVs[:, 0] >= x0) & (UVs[:, 0] <= x1) & (UVs[:, 1] >= y0) & (UVs[:, 1] <= y1)] = k
    x = np.abs(P[:, 0])
    moves = np.isin(name, ("limb", "wheel", "string")) | ((name == "fitting") & (x > 20))
    blue = np.where(moves, np.where(name == "limb", smooth(5, 9, x), 1.0), 0)
    # The string stays straight between the wheel and the hand that draws it.
    line = (name == "string") & (P[:, 1] > 1.8)
    p, L, pull = np.clip(x / 35, 0, 1), 35.0, 25.0
    bow_ = lambda q: q * pull / 2 * (q + .5) / 1.4 * .7
    end = (AXLE[0] + OFF[0]) / L
    want = pull + (bow_(end) - pull) * np.minimum(p / end, 1)
    green = np.where(line, np.clip((want - bow_(p)) / np.maximum((1 - p) * pull, .01), 0, 1), 0)
    # The cables stay straight too, from the middle out to the wheels.
    cable = (name == "string") & (P[:, 1] <= 1.8)
    green = np.where(cable, np.clip((bow_(end) * np.minimum(p / end, 1) - bow_(p)) / np.maximum((1 - p) * pull, .01), 0, 1), green)
    return np.stack([0 * blue, green, blue], 1)


def textures():
    done = paint_all([(n, globals()["paint_" + n]) for n in ("body", "bar", "plate", "iron", "rail", "limb", "wheel", "fitting", "string", "leather", "bolt")])
    atlas = Atlas(2048, 2048)
    for name, x, y in (("body", 4, 4), ("rail", 8, 384), ("bar", 8, 530), ("limb", 8, 812), ("bolt", 8, 1014), ("iron", 8, 1110), ("wheel", 724, 1110), ("plate", 1060, 530), ("leather", 1310, 790), ("string", 1310, 1266), ("fitting", 1310, 1342)):
        c = done[name]
        at = atlas.place(c, x, y)
        UV[name] = at
        SPOT[name] = ((np.ceil(x * SCALE) / atlas.w, np.ceil(y * SCALE) / atlas.h, (np.ceil(x * SCALE) + c.w) / atlas.w, (np.ceil(y * SCALE) + c.h) / atlas.h), c.tall,
                      lambda uv, x=x, y=y, c=c: ((uv[:, 0] * atlas.w - np.ceil(x * SCALE)) / c.scale, (uv[:, 1] * atlas.h - np.ceil(y * SCALE)) / c.scale))
    os.makedirs(OUT, exist_ok=True)
    return atlas


SCALE = .5 if "--quick" in sys.argv else 1.0

if __name__ == "__main__":
    textures().save(OUT, "ce_daryl_crossbow")
    export(OUT, "ce_daryl_crossbow", "Daryl's crossbow", {"crossbow": crossbow}, {"crossbow": 0}, bending)
