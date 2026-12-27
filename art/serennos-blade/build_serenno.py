"""Builds the model and textures for The Count's Blade, a curved-hilt duelling sword, and its scabbard. Run: python build_serenno.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, export, follow, grid, join, paint_all, smooth  # noqa: E402
from katana import oval  # noqa: E402

# Along the sword is "s", with 0 at the middle of the hand. The end of the hilt bends towards the knuckles (minus x).
SEAT, BLADE = 9.7, 96.5
TIP = SEAT + BLADE
END = -14.9
TURN = np.radians(54)
FLAT = .90              # the hilt is slightly narrower from the side
GRIP = (-5.25, 4.80)    # the part covered in leather
RIBS = (-11.9, -7.1)
AROUND = 10.0
UV = {}

STEEL, NICKEL, BRASS = ((.60, .61, .63), .15, 1), ((.60, .57, .51), .34, 1), ((.74, .50, .19), .25, 1)
LEATHER = ((.017, .016, .016), .55, 0)

# The outline of the hilt: place along it and half width.
OUTLINE = np.array([(END, 2.12), (-14.80, 2.24), (-14.52, 2.24), (-14.40, 2.10), (-14.15, 1.76), (-13.75, 1.60), (-13.30, 1.54), (-13.24, 1.64), (-12.98, 1.64),
                    (-12.92, 1.52), (-12.4, 1.45), (-9.5, 1.41), (-6.75, 1.45), (-6.68, 1.62), (-6.55, 1.74), (-6.35, 1.74), (-6.22, 1.62), (-6.10, 1.52), (-5.98, 1.62),
                    (-5.85, 1.68), (-5.60, 1.68), (-5.45, 1.60), (-5.38, 1.46), (-5.25, 1.36), (-2.6, 1.42), (0.3, 1.50), (2.8, 1.45), (4.80, 1.38), (4.88, 1.52), (5.02, 1.62),
                    (6.05, 1.68), (6.15, 1.60), (6.20, 1.50), (6.34, 1.50), (6.40, 1.64), (6.52, 1.70), (6.70, 1.70), (6.82, 1.62), (6.90, 1.55), (8.45, 1.55), (8.75, 1.62), (9.00, 1.78), (9.15, 1.98), (9.28, 2.25)])


def lean(s):
    """How far the hilt has turned at each place."""
    q = np.clip((1.8 - np.asarray(s, float)) / (1.8 + 13.2), 0, 1)
    return TURN * q * q * (3 - 2 * q)


_s = np.linspace(-30, 120, 15001)
_x = np.concatenate([[0], np.cumsum(np.sin(lean((_s[1:] + _s[:-1]) / 2)) * np.diff(_s))])
_z = np.concatenate([[0], np.cumsum(np.cos(lean((_s[1:] + _s[:-1]) / 2)) * np.diff(_s))])
_x, _z = _x - np.interp(0, _s, _x), _z - np.interp(0, _s, _z)


def bend(P):
    P = np.asarray(P, float)
    s, q = P[..., 2], lean(P[..., 2])
    return np.stack([np.interp(s, _s, _x) + P[..., 0] * np.cos(q), P[..., 1], np.interp(s, _s, _z) - P[..., 0] * np.sin(q)], -1)


# ---------- the hilt surface, shared by the shape and the picture ----------

def bands(s, turn):
    """The two slanting steel bands over the leather and the strip along the inside of the curve."""
    middle = .20 * np.pi + (s - GRIP[0]) / (GRIP[1] - GRIP[0]) * np.pi
    d = ((turn - middle + np.pi / 2) % np.pi - np.pi / 2) * 1.40 * .92
    inside = ((turn - np.pi + np.pi) % (2 * np.pi) - np.pi) * 1.42
    on = smooth(GRIP[0] - .02, GRIP[0], s) * smooth(GRIP[1] + .02, GRIP[1], s)
    slant = smooth(.50, .44, np.abs(d)) * on
    strip = smooth(.52, .46, np.abs(inside)) * smooth(GRIP[1] + .02, GRIP[1], s)
    return d, inside, slant, strip


def hilt():
    s = np.unique(np.round(np.concatenate([OUTLINE[:, 0], np.linspace(-12.4, -6.75, 13), np.linspace(GRIP[0], GRIP[1], 26)]), 3))
    r = np.interp(s, OUTLINE[:, 0], OUTLINE[:, 1])
    ring, _ = oval(1, FLAT, 36)
    turn = np.linspace(0, 2 * np.pi, 37)
    S, A = np.broadcast_to(s[:, None], (len(s), 37)), np.broadcast_to(turn[None], (len(s), 37))
    real = np.arctan2(ring[:, 1], ring[:, 0])[None] % (2 * np.pi)
    real = np.where(np.arange(37) == 36, 2 * np.pi, real)
    _, _, slant, strip = bands(S, np.broadcast_to(real, S.shape))
    lift = np.maximum(slant, strip) * .09 * (S > GRIP[0] - .01) * (S < GRIP[1] + .01) + strip * .05 * (S < -6.8) * (S > -12.9)
    R = r[:, None] + lift
    P = np.stack([ring[None, :, 0] * R, ring[None, :, 1] * FLAT * R, S], -1)
    spots = UV["hilt"](S - END + .1, np.broadcast_to(real, S.shape) / (2 * np.pi) * AROUND)
    parts = [grid(P, spots, P * [0, 0, 1])]
    # The flat end.
    rings = np.array([OUTLINE[0, 1], 1.7, 1.62, .8, .02])
    deep = np.array([0, .02, .10, .10, .10])
    P = np.stack([ring[None, :, 0] * rings[:, None], ring[None, :, 1] * FLAT * rings[:, None], np.broadcast_to(END + deep[:, None], (5, 37))], -1)
    parts.append(grid(P, UV["cap"](2.4 + P[..., 0], 2.4 + P[..., 1]), P * [1, 1, 0]))
    return parts


def claw():
    """The curved steel talon that follows on from the strip."""
    # A strap that leaves the hilt, a small barb, then a crescent that hooks back to a point.
    strap = [(-1.25, -12.9), (-1.80, -13.5), (-2.55, -14.0), (-3.55, -14.35)], [(-1.05, -13.0), (-1.25, -13.9), (-1.60, -14.75), (-2.15, -15.35)]
    hook = follow([(-3.55, -14.35), (-3.62, -15.4), (-3.85, -16.7), (-3.80, -18.2), (-3.35, -19.8), (-2.55, -21.2), (-1.85, -22.1)], 13)[1:]
    hollow = follow([(-2.15, -15.35), (-2.55, -16.0), (-2.80, -16.9), (-2.78, -18.0), (-2.50, -19.2), (-2.10, -20.6), (-1.82, -22.1)], 13)[1:]
    outer, inner = np.concatenate([strap[0], hook]), np.concatenate([strap[1], hollow])
    thick = np.concatenate([[.26, .27, .28, .29], .28 * np.linspace(1, 0, 12) ** .55 + .015])
    rows, spots = [], []
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((outer + inner) / 2, axis=0), axis=1))])
    for o, i, t, q in zip(outer, inner, thick, run):
        a, b = o + (i - o) * .38, o + (i - o) * .80
        w = np.linalg.norm(o - i)
        rows.append([(o[0], 0, o[1]), (a[0], t, a[1]), (b[0], t, b[1]), (i[0], t * .45, i[1]), (i[0], -t * .45, i[1]), (b[0], -t, b[1]), (a[0], -t, a[1]), (o[0], 0, o[1])])
        spots.append(UV["claw"](.1 + q, .1 + w * np.array([0, .38, .80, 1, 1, .80, .38, 0])))
    P = np.array(rows)
    return grid(P, np.array(spots), P[:, 1:3].mean(1, keepdims=True) * [1, 0, 1])


FLUTES = 22
CUP = np.array([(9.76, .25), (9.72, 1.15), (9.66, 1.75), (9.45, 2.55), (9.05, 3.40), (8.50, 4.12), (7.85, 4.62), (7.40, 4.80), (7.36, 4.92), (7.08, 4.98), (6.98, 4.90)])


def cup():
    """The fluted cup that covers the hand."""
    n = FLUTES * 4
    q = np.linspace(0, 2 * np.pi, n + 1)
    lobes = np.abs(np.sin(q * FLUTES / 2)) ** .7
    parts = []
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(CUP, axis=0).T))])
    depth = np.array([0, 0, .03, .10, .16, .18, .14, .03, 0, 0, 0])
    r = CUP[:, 1:2] - depth[:, None] * (1 - lobes[None])
    P = np.stack([r * np.cos(q), r * np.sin(q) * .86, np.broadcast_to(CUP[:, :1], r.shape)], -1)
    parts.append(grid(P, UV["cup"](.1 + run[:, None], q[None] / (2 * np.pi) * 18), [0, 0, 7.0]))
    # The inside.
    q = np.linspace(0, 2 * np.pi, 45)
    inside = np.array([(6.98, 4.90), (7.10, 4.72), (7.95, 4.40), (8.75, 3.55), (9.30, 1.40)])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(inside, axis=0).T))])
    P = np.stack([inside[:, 1:2] * np.cos(q), inside[:, 1:2] * np.sin(q) * .86, np.broadcast_to(inside[:, :1], (5, 45))], -1)
    p, uv, T = grid(P, UV["cup"](8.2 + run[:, None], q[None] / (2 * np.pi) * 18), [0, 0, 7.0])
    parts.append((p, uv, T[:, ::-1]))
    return parts


def rod(path, radius, name, sides=12, square=1.0):
    """A bar that follows a path in the flat of the blade."""
    path, radius = np.asarray(path, float), np.asarray(radius, float)
    way = np.gradient(path, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    q = np.linspace(0, 2 * np.pi, sides + 1)
    out = np.stack([way[:, 1], -way[:, 0]], 1)
    P = np.array([[(p[0] + o[0] * np.cos(a) * r, np.sin(a) * r * square, p[1] + o[1] * np.cos(a) * r) for a in q] for p, o, r in zip(path, out, radius)])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    mid = np.stack([path[:, 0], path[:, 0] * 0, path[:, 1]], 1)[:, None]
    return grid(P, UV[name](.1 + run[:, None], q[None] / (2 * np.pi) * 3), mid)


def arms():
    """The two swept arms, which grow out of the collar and pass clear of the cup: one guards the knuckles, one points along the blade."""
    knuckles = [(-1.2, 5.50), (-3.0, 5.46), (-4.8, 5.10), (-6.2, 4.15), (-7.1, 2.60), (-7.65, .80), (-8.1, -.90)]
    forward = [(1.2, 5.50), (3.0, 5.54), (5.0, 5.92), (6.9, 6.75), (8.4, 7.90), (9.3, 9.10), (9.85, 10.30)]
    parts = []
    for points in (knuckles, forward):
        path = follow(points, 19)
        q = np.linspace(0, 1, 19)
        size = .35 - .06 * np.sin(np.pi * q) + .20 * smooth(.82, .97, q) + .16 * smooth(.17, .05, q)
        step = path[-1] - path[-2]
        step /= np.linalg.norm(step)
        path = np.concatenate([path, [path[-1] + step * .10, path[-1] + step * .12]])
        size = np.concatenate([size, [size[-1] * .78, .01]])
        parts.append(rod(path, size, "arm", 12, .82))
    return parts


def stones():
    """A dark red stone in a brass setting on both faces of the collar."""
    parts = []
    q = np.linspace(0, 2 * np.pi, 19)
    for side in (1, -1):
        y0 = 1.63 * FLAT - .06
        rows = [(.47, 0), (.47, .13), (.42, .19), (.36, .19), (.33, .15), (.30, .22), (.20, .29), (.10, .325), (.005, .335)]
        P = np.array([[(r * np.cos(a), side * (y0 + h), 5.53 + r * np.sin(a)) for a in q] for r, h in rows])
        spots = np.array([UV["stone"](.6 + r * np.cos(q), .6 + r * np.sin(q)) for r, h in rows])
        spots[0] = UV["stone"](.6 + .53 * np.cos(q), .6 + .53 * np.sin(q))
        parts.append(grid(P, spots, [0, 0, 5.53]))
    return parts


def handle():
    P, uv, T = join(hilt() + [claw()] + cup() + arms() + stones())
    return bend(P), uv, T


# ---------- the blade ----------

RICASSO = 4.6


def width(a):
    """Half the width of the blade."""
    q = np.asarray(a, float) - SEAT
    w = np.interp(q, [0, RICASSO - .5, RICASSO + .5, 60, BLADE - 5, BLADE - 1.8, BLADE - .6, BLADE], [.80, .80, 1.10, .82, .60, .43, .20, .012])
    return w


def groove(a):
    q = np.asarray(a, float) - SEAT
    return smooth(1.2, 2.2, q) * smooth(36, 30, q)


def blade():
    a = SEAT + np.concatenate([[-.35, .6, 1.2, 2.2, RICASSO - .5, RICASSO, RICASSO + .5, 9], np.linspace(14, 30, 5), [33, 36], np.linspace(42, BLADE - 5, 9), [BLADE - 3.2, BLADE - 1.8, BLADE - 1.1, BLADE - .6, BLADE - .2, BLADE]])
    rows, spots = [], []
    for at in a:
        w, d = float(width(at)), float(groove(at))
        q = at - SEAT
        t = np.interp(q, [0, RICASSO, 60, BLADE - 5, BLADE], [.33, .31, .23, .17, .008])
        flat = float(smooth(RICASSO + .5, RICASSO - .5, q))
        x = np.array([1.0, .62, .30, .22, 0]) * w
        y = np.array([.55 * flat * t + .012, t * (.42 + .58 * flat), t * (.78 + .22 * flat), t * (.86 + .14 * flat) - .10 * d, t - .16 * d])
        half = np.concatenate([np.stack([x, y], 1), np.stack([-x[:-1], y[:-1]], 1)[::-1]])
        ring = np.concatenate([half, half[::-1] * [1, -1], half[:1]])
        rows.append(np.column_stack([ring, np.full(len(ring), at)]))
        spots.append(np.column_stack([np.full(len(ring), q + .4), ring[:, 0] + 1.2]))
    P, S = np.array(rows), np.array(spots)
    cut = int(np.abs(a - SEAT - BLADE / 2).argmin())
    parts = []
    for name, part in (("blade_a", slice(0, cut + 1)), ("blade_b", slice(cut, None))):
        parts.append(grid(P[part], UV[name](S[part][..., 0], S[part][..., 1]), P[part] * [0, 0, 1]))
    P, uv, T = join(parts)
    return bend(P) - [0, 0, HALF], uv, T


# ---------- the scabbard ----------

SHEATH = (1.42, .78)
SHEATH_AROUND = oval(*SHEATH, 200)[1]
MOUTH, SHOE = 5.2, 9.5
SHEATH_LONG = BLADE + .9


def scabbard():
    start = SEAT + .25
    ends = SHEATH_LONG
    # Place along it, scale of the width and extra thickness.
    rows = [(0, 1, .10), (.10, 1, .14), (.45, 1, .14), (.55, 1, .08), (MOUTH - .35, 1, .08), (MOUTH - .25, 1, .13), (MOUTH, 1, .11), (MOUTH + .03, 1, 0)]
    rows += [(q, 1 - .36 * q / ends, 0) for q in np.linspace(MOUTH + 6, ends - SHOE - .03, 8)]
    rows += [(q, 1 - .36 * q / ends, e) for q, e in ((ends - SHOE, .10), (ends - SHOE + .25, .12), (ends - SHOE + .35, .07), (ends - 4, .07), (ends - 1.6, .06))]
    rows += [(ends - 1.0, .56, .02), (ends - .75, .30, 0), (ends - .65, .24, 0), (ends - .45, .30, 0), (ends - .2, .28, 0), (ends - .04, .16, 0), (ends, .01, 0)]
    ring, _ = oval(*SHEATH, 20)
    P, spots = [], []
    fold = np.minimum(np.linspace(0, 1, 21), np.linspace(1, 0, 21)) * SHEATH_AROUND
    for q, k, e in rows:
        rx, ry = (SHEATH[0] * k + e), (SHEATH[1] * (k ** .55 if k > .57 else k * 1.5) + e)
        P.append(np.stack([ring[:, 0] * rx, ring[:, 1] * ry, np.full(21, start + q)], 1))
        spots.append(UV["sheath"](.1 + np.full(21, q), .1 + fold))
    P = np.array(P)
    parts = [grid(P, np.array(spots), P * [0, 0, 1])]
    # The dark opening.
    inner = np.array([(SHEATH[0] + .10, SHEATH[1] + .10, 0), (1.18, .44, 0), (1.18, .44, 4), (.02, .02, 4)])
    Q = np.array([np.stack([ring[:, 0] * a, ring[:, 1] * b, np.full(21, start + z)], 1) for a, b, z in inner])
    p, uv, T = grid(Q[:2], UV["sheath"](np.full((2, 21), .16), .1 + np.broadcast_to(fold, (2, 21))), [0, 0, start + 3])
    parts.append((p, uv, T))
    p, uv, T = grid(Q[1:], UV["dark"](np.full((3, 21), .5), np.full((3, 21), .5)), [0, 0, start + 2])
    parts.append((p, uv, T[:, ::-1]))
    P, uv, T = join(parts)
    return bend(P) - [0, 0, HALF], uv, T


# ---------- painting ----------

def metal(c, look, mask=1.0):
    colour, rough, shine = look
    c.paint(np.array(colour) * (1 + .05 * c.clouds(2.5) + .02 * c.noise(.05))[..., None], rough=rough + .025 * c.clouds(1.6), metal=shine, mask=mask)


def paint_hilt():
    c = Canvas(-END + 9.3 + .3, AROUND, 104, wrap=True)
    s, turn = c.s + END - .1, c.t / AROUND * 2 * np.pi
    d, inside, slant, strip = bands(s, turn)
    metal(c, STEEL)
    leather = smooth(GRIP[0] - .04, GRIP[0] + .02, s) * smooth(GRIP[1] + .04, GRIP[1] - .02, s) * (1 - np.maximum(slant, strip))
    # Fine cross-cut squares pressed into the leather.
    size = .235
    p, q = (c.s + c.t * .88) / size, (c.s - c.t * .88) / size
    peak = np.minimum(1 - np.abs((p % 1) - .5) * 2, 1 - np.abs((q % 1) - .5) * 2)
    metal(c, LEATHER, leather)
    c.tint(1 + leather * (1.1 * smooth(.35, .95, peak) - .25))
    c.rough -= .16 * leather * smooth(.5, 1, peak)
    c.height += leather * .030 * smooth(0, .7, peak)
    c.height += .035 * np.maximum(slant, strip) * smooth(GRIP[0] - .5, GRIP[0], s)
    # A groove down the middle of each slanting band, and thin lines along the inner strip.
    c.height -= .030 * np.exp(-(d / .045) ** 2) * slant
    c.height -= .018 * np.exp(-((np.abs(inside) - .33) / .028) ** 2) * strip * smooth(-13, -12.8, s)
    # The raised ribs on both sides of the curve.
    side = np.minimum(np.abs(turn - .5 * np.pi), np.abs(turn - 1.5 * np.pi)) * 1.42
    toward = np.where(turn < np.pi, turn - .5 * np.pi, 1.5 * np.pi - turn) * 1.42
    pitch = (RIBS[1] - RIBS[0]) / 9
    at = ((s - RIBS[0]) / pitch) % 1 - .5
    field = (s > RIBS[0]) & (s < RIBS[1])
    along = np.clip(np.abs(toward - .12) - .52, 0, None)
    body = np.sqrt(np.clip(1 - ((at * pitch) ** 2 + along ** 2) / .175 ** 2, 0, 1)) * field
    c.height += .085 * body
    hollow = smooth(.86, .78, np.abs(toward - .12)) * smooth(RIBS[0] - .12, RIBS[0] - .02, s) * smooth(RIBS[1] + .12, RIBS[1] + .02, s) * (body <= 0)
    c.height -= .03 * hollow
    c.tint(1 - .55 * hollow)
    c.rough += .16 * hollow
    # The paler collar below the cup.
    metal(c, NICKEL, smooth(4.84, 4.90, s) * smooth(6.17, 6.12, s))
    # Brass: one thin ring and a pointed leaf on the outside of the curve.
    metal(c, BRASS, smooth(-13.27, -13.24, s) * smooth(-12.95, -12.98, s))
    metal(c, BRASS, smooth(6.17, 6.21, s) * smooth(6.38, 6.34, s))
    back = np.minimum(turn, 2 * np.pi - turn) * 1.45
    long = (s + 10.9) / 1.95
    leaf = smooth(0, .05, .62 * np.clip(1 - np.abs(long) ** 1.6, 0, 1) - back)
    vein = np.exp(-(back / .03) ** 2) + np.exp(-(((s * 2.6 + back * 2.2) % 1 - .5) / .09) ** 2) * .6
    metal(c, BRASS, leaf)
    c.height += leaf * (.045 - .016 * vein)
    # Lines cut round the plain rings.
    for x in (-14.66, -6.45, 6.61, 5.12, 5.95):
        c.height -= .012 * np.exp(-((s - x) / .022) ** 2)
    c.cavities(.07, 1.9)
    marks = c.scratches(260, 1.4, .0014, 0, 6.3)
    c.rough += .05 * marks * (1 - leather)
    c.shade *= 1 - .45 * smooth(7.0, 9.2, s)
    return c


def paint_cap():
    c = Canvas(4.8, 4.8, 110)
    metal(c, STEEL)
    x, y = c.s - 2.4, (c.t - 2.4) / FLAT
    r, a = np.hypot(x, y), np.arctan2(y, x)
    # An eight-pointed star inside two rings.
    fold = np.abs(((a / (2 * np.pi) * 8) % 1) - .5) * 2
    star = smooth(-.03, .03, .46 + .86 * fold ** 2.2 - r) * (r > .30)
    field = smooth(1.56, 1.52, r)
    c.height -= .035 * field * (1 - star)
    metal(c, ((.045, .043, .042), .55, .8), field * (1 - star) * .92)
    c.height += .03 * smooth(.32, .28, r)
    metal(c, BRASS, smooth(.32, .29, r))
    for q in (1.40, 1.86):
        c.height -= .014 * np.exp(-((r - q) / .025) ** 2)
    c.cavities(.06, 1.8)
    c.scratches(60, 1.2, .0014, 0, 6.3)
    return c


def paint_cup():
    c = Canvas(13.4, 18, 66, wrap=True)
    metal(c, STEEL)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(CUP, axis=0).T))])
    s = c.s - .1
    valley = 1 - np.abs(np.sin(c.t / 18 * np.pi * FLUTES)) ** .7
    on = smooth(1.35, 2.3, s) * smooth(run[7] + .05, run[7] - .45, s)
    c.shade *= 1 - .60 * valley ** 1.6 * on
    c.tint(1 - .45 * valley ** 2.2 * on)
    c.height -= .05 * valley ** 2 * on
    for x in (run[7] + .02, run[9] - .06):
        c.height -= .018 * np.exp(-((s - x) / .03) ** 2)
    inside = smooth(8.0, 8.15, c.s)
    c.rough += .13 * inside
    c.tint(1 - .25 * inside * smooth(8.3, 9.3, c.s))
    c.shade *= 1 - .55 * inside * smooth(8.9, 12.4, c.s)
    c.cavities(.10, 1.2)
    c.rough += .05 * c.scratches(260, 1.5, .0014, 0, 6.3)
    return c


def paint_plain(kind, wide, tall, px):
    c = Canvas(wide, tall, px, wrap=kind == "arm")
    metal(c, STEEL)
    if kind == "arm":
        # A few turned lines before the flared ends.
        for x in (9.0, 9.25, 1.9):
            c.height -= .02 * np.exp(-((c.s - x) / .04) ** 2)
    if kind == "claw":
        c.tint(1 + .12 * smooth(.35, .1, c.t))
    c.cavities(.08, 1.5)
    c.rough += .05 * c.scratches(90, 1.4, .0014, 0, 6.3)
    if kind == "dark":
        c.paint([.004, .004, .004], rough=.9, metal=0)
    return c


def paint_stone():
    c = Canvas(1.2, 1.2, 110)
    r = np.hypot(c.s - .6, c.t - .6)
    metal(c, BRASS)
    a = np.arctan2(c.t - .6, c.s - .6)
    c.height += .02 * np.cos(a * 20) * smooth(.36, .39, r) * smooth(.47, .43, r)
    glow = smooth(.30, .05, np.hypot(c.s - .66, c.t - .50))
    c.paint(np.stack([.15 + .32 * glow, .003 + .012 * glow, .006 + .012 * glow], -1), rough=.05, metal=0, mask=smooth(.34, .32, r))
    c.shade *= 1 - .6 * np.exp(-((r - .335) / .025) ** 2)
    return c


def paint_blade():
    c = Canvas(BLADE + .8, 2.4, 3960 / (BLADE / 2 + 1.6))
    at, v = c.s - .4 + SEAT, c.t - 1.2
    w = width(at)
    q = np.abs(v) / np.maximum(w, .02)
    brushed = .6 * c.noise(2.4, .016) + .4 * c.noise(.8, .014)
    c.paint(np.array([.56, .57, .59]) * (1 + .05 * brushed + .05 * c.clouds(5))[..., None], rough=.17 + .025 * brushed + .02 * c.clouds(4), metal=1)
    d = groove(at)
    inside = smooth(.29, .25, q) * d
    c.tint(1 - .32 * inside)
    c.rough += .08 * inside
    c.shade *= 1 - .30 * inside * smooth(.05, .25, q)
    plain = smooth(RICASSO + .6, RICASSO + .1, at - SEAT)
    c.tint(1 + .22 * np.exp(-((q - .62) * w / .02) ** 2) * (1 - plain))
    c.tint(1 + .30 * np.exp(-(v / .022) ** 2) * (1 - d))
    c.tint(1 + .20 * smooth(.88, 1.0, q) * (1 - plain))
    # A slim engraved vine either side of the groove, just above the plain part.
    x = at - SEAT
    span = smooth(RICASSO + 1, RICASSO + 1.8, x) * smooth(22, 17, x)
    vine = .47 + .10 * np.sin(x * 2.6)
    cut = np.exp(-((q - vine) * w / .020) ** 2)
    curl = np.hypot(((x * 2.6 / np.pi) % 1 - .5) * np.pi / 2.6, (q - .47 + .055 * np.sign(np.sin(x * 2.6))) * w)
    cut = np.maximum(cut, np.exp(-((curl - .075) / .016) ** 2)) * span
    c.height -= .012 * cut
    c.tint(1 - .55 * cut)
    c.rough += .15 * cut
    marks = c.scratches(260, 2.6, .0014, 0, .4)
    c.tint(1 + .08 * marks)
    c.shade *= .55 + .45 * smooth(0, 1.2, x)
    return c


def paint_sheath():
    c = Canvas(SHEATH_LONG + .2, SHEATH_AROUND / 2 + .2, 3960 / (SHEATH_LONG + .3))
    x = c.s - .1
    c.paint(np.array([.021, .017, .016]) * (1 + .22 * c.clouds(3) + .14 * c.noise(.25))[..., None], rough=.42 + .06 * c.clouds(2), metal=0)
    c.height += .004 * c.noise(.12) + .003 * c.noise(.4)
    rub = smooth(.5, 1.5, c.clouds(3))
    c.paint([.050, .031, .023], rough=.5, mask=rub * .5)
    ends = np.maximum(smooth(MOUTH + .05, MOUTH, x), smooth(SHEATH_LONG - SHOE - .05, SHEATH_LONG - SHOE, x))
    metal(c, STEEL, ends)
    for p in (.5, MOUTH - .3, SHEATH_LONG - SHOE + .3, SHEATH_LONG - 1.2):
        c.height -= .02 * np.exp(-((x - p) / .05) ** 2)
    c.shade *= 1 - .5 * (np.exp(-((x - MOUTH - .12) / .12) ** 2) + np.exp(-((x - SHEATH_LONG + SHOE + .12) / .12) ** 2))
    c.cavities(.10, 1.3)
    c.scratches(200, 2, .0014, 0, 1.2)
    return c


HALF = float(bend(np.array([0, 0, SEAT]))[2] + bend(np.array([0, 0, TIP]))[2]) / 2

if __name__ == "__main__":
    out = os.path.join(HERE, "output")
    os.makedirs(out, exist_ok=True)
    done = paint_all([("hilt", paint_hilt), ("cap", paint_cap), ("cup", paint_cup), ("arm", paint_plain, "arm", 12.4, 3, 70), ("claw", paint_plain, "claw", 11.5, 2.3, 90),
                      ("dark", paint_plain, "dark", 1, 1, 60), ("stone", paint_stone), ("blade", paint_blade), ("sheath", paint_sheath)])
    atlas = Atlas(4096, 2048)
    px, tall = 3960 / (BLADE / 2 + 1.6), 2.4 * 3960 / (BLADE / 2 + 1.6)
    UV["blade_a"] = atlas.place(done["blade"], 8, 8, 0, BLADE / 2 + 1.5)
    UV["blade_b"] = atlas.place(done["blade"], 8, 20 + tall, BLADE / 2 - .8)
    y = 32 + 2 * tall
    UV["sheath"] = atlas.place(done["sheath"], 8, y)
    y += done["sheath"].tall * 3960 / (SHEATH_LONG + .3) + 14
    UV["hilt"] = atlas.place(done["hilt"], 8, y)
    x = 8 + done["hilt"].wide * 104 + 16
    UV["cup"] = atlas.place(done["cup"], x, y)
    x += done["cup"].wide * 66 + 16
    UV["cap"], UV["stone"] = atlas.place(done["cap"], x, y), atlas.place(done["stone"], x, y + 545)
    x, y = 8, y + AROUND * 104 + 14
    for n, k in (("arm", 70), ("claw", 90), ("dark", 60)):
        UV[n] = atlas.place(done[n], x, y)
        x += done[n].wide * k + 16
    atlas.save(out, "ce_serenno_blade")
    top = float(bend(np.array([0, 0, SEAT]))[2])
    export(out, "ce_serenno_blade", "The Count's Blade", {"handle": handle, "blade": blade, "scabbard": scabbard}, {"handle": 0.0, "blade": HALF, "scabbard": HALF})
    print(f"blade starts {top:.1f}, reach {2 * HALF - top:.1f}")
