"""Builds the model and textures for the Dragon Slayer. Run: python build_slayer.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, blur, export, follow, grid, join, paint_all, smooth, turned  # noqa: E402

OUT = os.path.join(HERE, "output")
BLADE, GRIP, POMMEL = 152.0, 33.0, 9.5
STEEL = np.array([.44, .445, .46])
UV = {}

# ---------- blade ----------

W, TIP, BEVEL, THICK, STEP = 12.0, 14.7, 4.4, 1.12, .20
SLOPE = np.hypot(W, TIP)
# Old battle damage along the edges: side, height, depth and width.
NICKS = [(1, 21.0, .26, .8), (1, 47.5, .52, 1.3), (1, 50.2, .20, .5), (1, 83.0, .34, .9), (1, 118.5, .44, 1.2), (-1, 33.0, .36, 1.0), (-1, 64.0, .22, .6), (-1, 92.5, .56, 1.5), (-1, 95.6, .24, .6), (-1, 127.0, .30, .8)]


def outline(inset, count=66):
    """One side of the blade's outline from the base to the point, moved inwards by a distance."""
    corner = BLADE - TIP + inset * (TIP / W - SLOPE / W)
    top = BLADE - inset * SLOPE / W
    z = np.linspace(0, 1, count)
    z = np.unique(np.concatenate([z] + [np.array([h - w / 2, h, h + w / 2]) / (BLADE - TIP) for _, h, _, w in NICKS]))
    side = np.stack([np.full(len(z), W - inset), z * corner], 1)
    k = np.linspace(0, 1, 9)[1:, None]
    return np.concatenate([side, side[-1] * (1 - k) + np.array([0, top]) * k])


def blade_spot(x, z, half):
    return UV["blade_a" if half == 0 else "blade_b"](z, x + W)


def blade():
    faces = []
    for way in (1, -1):
        rim, low, high = outline(0), outline(BEVEL), outline(BEVEL + STEP)
        bite = np.zeros(len(rim))
        for side, h, d, _ in NICKS:
            if side == way:
                bite[np.abs(rim[:, 1] - h) < 1e-6] = d
        rim[:, 0] -= bite
        y = .05 + (THICK - .05) * bite / BEVEL
        rings = [np.stack([r[:, 0] * way, np.full(len(r), h) if np.ndim(h) == 0 else h, r[:, 1]], 1) for r, h in ((rim, y), (low, THICK), (high, THICK + .15))]
        middle = rings[2] * [0, 1, 1]
        faces.append(np.stack(rings + [middle], 1))
    parts = []
    cut = np.abs(faces[0][:, 0, 2] - BLADE / 2).argmin()
    for P in faces:
        for half, rows in ((0, slice(0, cut + 1)), (1, slice(cut, None))):
            Q = P[rows]
            spot = blade_spot(Q[..., 0], Q[..., 2], half)
            for up in (1, -1):
                parts.append(grid(Q * [1, up, 1], spot, Q * [1, 0, 1] - [0, up, 0]))
            edge = Q[:, 0]
            both = np.stack([edge, edge * [1, -1, 1]], 1)
            parts.append(grid(both, np.stack([spot[:, 0]] * 2, 1), both * [.5, 0, 1]))
    # The square end of the slab beside the handle.
    xs = np.concatenate([faces[1][0, :, 0], faces[0][0, ::-1, 0][1:]])
    ys = np.concatenate([faces[1][0, :, 1], faces[0][0, ::-1, 1][1:]])
    P = np.stack([np.stack([xs, k * ys, 0 * xs], 1) for k in (1, -1)])
    parts.append(grid(P, UV["iron"]((xs + W) / 24 * 15 + .5, np.array([[2.0], [4.0]]) + 0 * xs), P + [0, 0, 1]))
    P, uv, T = join(parts)
    return P - [0, 0, BLADE / 2], uv, T


def paint_blade():
    c = Canvas(BLADE, 2 * W, 52)
    s, x = c.s, c.t - W
    d = np.minimum(W - np.abs(x), ((BLADE - s) * W - np.abs(x) * TIP) / SLOPE)
    steel = smooth(BEVEL + .03, BEVEL - .03, d)
    cloud, fine, grit = c.clouds(9), c.noise(.045), c.noise(.10)
    flow = c.noise(26, .10) * .6 + c.noise(9, .05) * .4
    # Raw black iron: hammered, scaly and full of fine speckles.
    small, large = c.specks(.16), c.specks(.42)
    pits = np.maximum(smooth(.75, 1.35, small + .45 * cloud), smooth(1.0, 1.5, large + .3 * cloud))
    dents = c.specks(2.6) + .55 * c.specks(1.1)
    speck = smooth(.35, 1.2, c.specks(.07) + .4 * cloud)
    black = np.array([.031, .032, .036]) * (1 + .26 * cloud + .16 * flow + .16 * grit)[..., None]
    c.paint(black, rough=.50 + .05 * cloud + .04 * fine, metal=1)
    c.paint([.115, .118, .128], rough=.38, mask=.50 * speck)
    c.paint([.050, .036, .028], rough=.66, metal=.7, mask=.40 * smooth(.35, 1.0, c.clouds(5)) * (1 - steel))
    c.height += .016 * dents - .010 * pits + .0016 * grit + .0012 * fine
    cuts = c.scratches(110, 11, .008, .15, 1.6) + c.scratches(420, 3.0, .004, 0, 6.3)
    c.paint([.19, .19, .20], rough=.32, mask=np.clip(cuts, 0, 1) * .55)
    # The ground edges are bright, with marks from the grindstone running across them.
    grind = c.noise(.022, 3.5) * .55 + c.noise(.06, 5) * .45
    haze = c.clouds(5)
    bright = STEEL * (1 + .10 * haze + .11 * grind)[..., None]
    c.height = c.height * (1 - steel) + steel * (.0011 * grind + .0022 * c.noise(1.1))
    c.paint(bright, rough=.27 + .05 * haze + .05 * grind, metal=1, mask=steel)
    soot = smooth(BEVEL - 1.0 - .9 * c.clouds(6), BEVEL + .3, d) * steel
    c.paint([.105, .105, .112], rough=.42, mask=.62 * soot)
    marks = c.scratches(300, 3.4, .0030, 1.57, 1.5)
    c.tint(1 + .20 * marks * steel)
    keen = smooth(.42, .10, d + .10 * c.noise(.5))
    c.paint([.60, .605, .62], rough=.19, mask=.75 * keen)
    for side, h, deep, wide in NICKS:
        near = np.exp(-((s - h) / (wide * .55)) ** 2 - ((x - side * (W - deep * .8)) / (deep * 1.3)) ** 2)
        c.paint([.17, .17, .18], rough=.45, mask=.6 * near)
    # The step where the black slab meets the ground steel is rubbed bright.
    lip = np.exp(-((d - BEVEL - STEP - .03) / .055) ** 2) * (.55 + .45 * smooth(-.5, .4, c.noise(1.6)))
    c.paint([.30, .305, .32], rough=.28, mask=.72 * lip)
    c.shade *= 1 - .45 * np.exp(-((d - BEVEL + .03) / .07) ** 2)
    c.cavities(.12, 1.6)
    # Shadow gathers around the horseshoe.
    around = np.hypot(x, s)
    c.shade *= 1 - .50 * smooth(10.2, 8.5, around)
    return c


# ---------- guard ----------

BIG, HALF, DEEP, LEG = 7.75, .88, 2.36, 1.75


def sweep(path, side, section, uv_name, across):
    """Pushes an outline along a path. The outline is given as sideways and upwards distances."""
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    sec = np.concatenate([section, section[:1]])
    round_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(sec, axis=0).T))])
    P = np.stack([path[:, None, 0] + side[:, None, 0] * sec[:, 0], np.broadcast_to(sec[:, 1], (len(path), len(sec))), path[:, None, 1] + side[:, None, 1] * sec[:, 0]], -1)
    middle = np.stack([path[:, 0], 0 * path[:, 0], path[:, 1]], 1)[:, None]
    middle = middle + (P - middle) * [0, .7, 0]
    return P, grid(P, UV[uv_name](.1 + run[:, None], .1 + round_[None] / round_[-1] * across), middle)


def rim():
    a = np.linspace(np.pi, 0, 33)
    arc = np.stack([np.cos(a), np.sin(a)], 1)
    legs = np.array([[-1, -LEG / BIG], [-1, -LEG * .55 / BIG], [-1, -.35 / BIG]])
    path = np.concatenate([legs, arc, legs[::-1] * [-1, 1]]) * BIG
    side = np.concatenate([[[-1, 0]] * 3, arc, [[1, 0]] * 3])
    h, y = HALF, DEEP
    section = np.array([(h, y - .30), (h - .24, y), (-h + .24, y), (-h, y - .30), (-h, -y + .30), (-h + .24, -y), (h - .24, -y), (h, -y + .30)])
    P, body = sweep(path, side, section, "rim", 12.6)
    parts = [body]
    for row, away in ((P[0], 1), (P[-1], 1)):
        mid = row[:-1].mean(0)
        fan = np.stack([row, np.broadcast_to(mid, row.shape) + (row - mid) * .02])
        parts.append(grid(fan, UV["iron"](2 + fan[..., 0] * .5 - mid[0] * .5, 3 + fan[..., 1]), fan + [0, 0, away]))
    # Rivets around the horseshoe on both sides.
    for q in np.radians([12, 38, 64, 90, 116, 142, 168]):
        for way in (1, -1):
            parts.append(dome((np.cos(q) * BIG, way * (DEEP - .03), np.sin(q) * BIG), way, .34, .24))
    return parts


def dome(at, way, r, high, sides=10):
    a, q = np.linspace(0, 2 * np.pi, sides + 1), np.linspace(0, np.pi / 2, 4)
    P = np.array([[(at[0] + r * np.cos(k) * np.cos(t), at[1] + way * high * np.sin(k), at[2] + r * np.cos(k) * np.sin(t)) for t in a] for k in q])
    return grid(P, UV["stud"](.5 + (P[..., 0] - at[0]) / r * .42, .5 + (P[..., 2] - at[2]) / r * .42), np.array(at) - [0, way, 0])


def half_disc(r, top, deep, soft):
    """A solid half round plate with softened edges, going right through the blade."""
    a = np.linspace(np.pi, 0, 29)
    edge = np.concatenate([[(-r, top)], np.stack([np.cos(a), np.sin(a)], 1) * r, [(r, top)], np.stack([np.linspace(r, -r, 9)[1:], np.full(8, top)], 1)])
    mid = np.array([0, r * .35])
    parts = []

    def ring(k):
        return mid + (edge - mid) * k
    inner = 1 - soft / r
    for way in (1, -1):
        P = np.stack([np.stack([q[:, 0], np.full(len(q), way * y), q[:, 1]], 1) for q, y in ((ring(.01), deep), (ring(.5), deep), (ring(inner), deep), (edge, deep - soft * .8))])
        parts.append(grid(P, UV["plate"](P[..., 0] + 7.5, P[..., 2] + 1.8), P - [0, way, 0]))
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    y = deep - soft * .8
    P = np.stack([np.stack([edge[:, 0], np.full(len(edge), k * y), edge[:, 1]], 1) for k in (1, -1)])
    parts.append(grid(P, UV["iron"](.3 + run / run[-1] * 16, np.array([[1.0], [1 + 2 * y]]) + 0 * run), P * [0, 1, 0] + [mid[0], 0, mid[1]]))
    return parts


def wire(points, r, sides=7):
    """A closed loop of round bar. Points are x, y, z."""
    p = np.asarray(points, float)
    p = np.concatenate([p, p[:1]])
    d = np.roll(p[:-1], -1, 0) - np.roll(p[:-1], 1, 0)
    d = np.concatenate([d, d[:1]])
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    up = np.broadcast_to([0, 1.0, 0], d.shape)
    out = np.cross(d, up)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    lift = np.cross(out, d)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    P = p[:, None] + out[:, None] * np.cos(a)[None, :, None] * r + lift[:, None] * np.sin(a)[None, :, None] * r
    k = np.linspace(.5, 9, len(p))
    return grid(P, UV["bar"](k[:, None], .1 + a[None] / (2 * np.pi) * 1.2), p[:, None])


def buckle(way):
    """The ring and link on the face of the plate."""
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    y = 2.36
    ring = np.stack([1.05 * np.cos(a), np.full(20, y + .02), 1.10 + 1.05 * np.sin(a)], 1)
    lean, w, l = np.radians(13), .60, 1.35
    corner = np.linspace(0, np.pi / 2, 4)
    r = .28
    pts = np.concatenate([np.stack([cx + r * np.cos(corner + t), cz + r * np.sin(corner + t)], 1) for cx, cz, t in ((w - r, l - r, 0), (-w + r, l - r, np.pi / 2), (-w + r, -l + r, np.pi), (w - r, -l + r, np.pi * 1.5))])
    x, z = pts[:, 0], pts[:, 1] + l + .02
    link = np.stack([x * np.cos(lean) + z * np.sin(lean), y + .16 - .20 * smooth(.2, 1.2, z), 1.05 + z * np.cos(lean) - x * np.sin(lean)], 1)
    parts = [wire(q * [way, way, 1], t) for q, t in ((ring, .19), (link, .16))]
    return parts + [dome((0, way * 2.18, 1.10), way, .52, .36, 14)]


def guard():
    parts = rim() + half_disc(7.0, -.55, 1.80, .12) + half_disc(6.05, -1.25, 2.20, .22) + buckle(1) + buckle(-1)
    parts.append(turned([(-3.35, 1.70), (-3.35, 2.26), (-3.22, 2.40), (-2.72, 2.44), (-2.60, 2.36), (-2.50, 2.20), (-2.0, 2.14), (-1.75, 2.22), (-1.20, 2.40)], lambda t, s: UV["iron"](.3 + t, .4 + s), 28))
    return join(parts)


def iron(c, streak=0.0, size=1.0):
    """Blackened iron with silver showing where it has been rubbed. The streak is the direction of the brushing."""
    long, thin = .55 * size, .05 * size
    brush = c.noise(long, thin) if streak == 0 else c.noise(thin, long)
    cloud, fine, spot = c.clouds(2.4), c.noise(.05), c.specks(.22 * size)
    rub = smooth(.15, 1.15, .55 * brush + .75 * spot + .45 * cloud)
    c.paint(np.array([.040, .041, .046]) * (1 + .3 * cloud + .15 * fine)[..., None], rough=.50 + .05 * cloud, metal=1)
    c.paint([.19, .193, .205], rough=.36, mask=.60 * rub)
    c.height += .011 * c.specks(.9) + .006 * spot + .0016 * brush + .0012 * fine
    c.scratches(int(3 * c.wide * c.tall ** .5), 1.2, .004, 0, 6.3)


def worn(c, size=.12, strength=1.8):
    """Rubs the raised edges bright and leaves grime in the dips."""
    high = c.cavities(size, strength)
    c.paint([.46, .465, .48], rough=.25, mask=np.clip(high * 1.2, 0, .85))
    c.paint([.012, .0115, .012], rough=.7, mask=np.clip((1 - c.shade) * 1.1, 0, .85))


def edge_light(c, d, wide=.06, strength=.8):
    """A bright rubbed line where the distance is zero."""
    c.paint([.50, .505, .52], rough=.24, mask=strength * np.exp(-(d / wide) ** 2) * (.6 + .4 * smooth(-.5, .4, c.noise(.8))))


def paint_rim():
    long = np.pi * BIG + 2 * LEG + .3
    c = Canvas(long, 12.8, 50, wrap=True)
    iron(c)
    t = (c.t - .1) / 12.6
    h, y = HALF, DEEP
    sec = np.array([(h, y - .30), (h - .24, y), (-h + .24, y), (-h, y - .30), (-h, -y + .30), (-h + .24, -y), (h - .24, -y), (h, -y + .30), (h, y - .30)])
    at = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(sec, axis=0).T))])
    for q in at[:-1] / at[-1]:
        edge_light(c, np.minimum(np.abs(t - q), 1 - np.abs(t - q)) * 12.6, .055, .75)
    # Shadow rings under the rivets.
    for q in np.radians([12, 38, 64, 90, 116, 142, 168]):
        along = .1 + LEG + (np.pi - q) * BIG
        for a, b in ((1, 2), (5, 6)):
            r = np.hypot(c.s - along, (t - (at[a] + at[b]) / 2 / at[-1]) * 12.6)
            c.shade *= 1 - .6 * np.exp(-((r - .36) / .09) ** 2)
            c.height -= .02 * np.exp(-((r - .42) / .05) ** 2)
    worn(c)
    return c


def paint_plate():
    c = Canvas(15, 10.6, 60)
    iron(c)
    x, z = c.s - 7.5, c.t - 1.8
    r = np.where(z > 0, np.hypot(x, z), np.abs(x))
    gap = smooth(6.05, 6.12, r)
    c.paint([.020, .020, .023], rough=.6, mask=.75 * gap)
    c.height += .05 * np.exp(-((r - 6.50) / .07) ** 2)
    edge_light(c, r - 6.50, .05, .55)
    c.shade *= 1 - .7 * np.exp(-((r - 6.16) / .12) ** 2) - .6 * np.exp(-((r - 6.90) / .12) ** 2)
    edge_light(c, r - 5.83, .07, .8)
    edge_light(c, (z + 1.03) * 1.0 + 9 * (r > 6), .07, .8)
    # Rubbed shadows under the ring and the link.
    for m in (1, -1):
        c.shade *= 1 - .16 * np.exp(-((np.hypot(x, z - 1.10) - 1.05) / .24) ** 2)
        lean = np.radians(13) * m
        u, v = x * np.cos(lean) - (z - 1.05) * np.sin(lean), x * np.sin(lean) + (z - 1.05) * np.cos(lean)
        q = np.maximum(np.abs(u) - .60, np.abs(v - 1.37) - 1.35)
        c.shade *= 1 - .20 * np.exp(-(q / .22) ** 2)
    worn(c)
    return c


def paint_iron():
    c = Canvas(17, 6, 50)
    iron(c, 1)
    worn(c)
    return c


def paint_bar():
    c = Canvas(9.5, 1.4, 60, wrap=True)
    iron(c)
    c.tint(1.25)
    edge_light(c, c.t - .4, .16, .75)
    return c


def paint_stud():
    c = Canvas(1, 1, 80)
    iron(c, 0, .5)
    r = np.hypot(c.s - .5, c.t - .5)
    c.tint(1.5 - .7 * smooth(.15, .42, r))
    c.height += .012 * c.noise(.18)
    c.shade *= 1 - .5 * smooth(.32, .42, r)
    return c


# ---------- grip ----------

AROUND, PITCH = 11.4, 2.35


def wrap_step(z, turn):
    """How far the overlapping strips stand out. Each strip sits on top of the one below it."""
    k = (z / PITCH + turn) % 1
    loose = .5 + .5 * np.sin(np.floor(z / PITCH + turn) * 2.4)
    return .035 + (.105 + .05 * loose) * smooth(0, .07, k) * (1 - .80 * k)


def grip():
    zs = np.linspace(-GRIP / 2, GRIP / 2, 113)
    a = np.linspace(0, 2 * np.pi, 21)
    swell = 1 + .05 * np.cos(zs / GRIP * 2 * np.pi)
    r = wrap_step(zs[:, None], a[None] / (2 * np.pi))
    P = np.stack(np.broadcast_arrays((1.80 * swell[:, None] + r) * np.cos(a), (1.62 * swell[:, None] + r) * np.sin(a), zs[:, None]), -1)
    parts = [grid(P, UV["grip"](.1 + zs[:, None] + GRIP / 2, a[None] / (2 * np.pi) * AROUND), P * [0, 0, 1])]
    return join(parts + rag())


def paint_grip():
    c = Canvas(GRIP + .2, AROUND, 48, wrap=True)
    z, turn = c.s - .1 - GRIP / 2, c.t / AROUND
    k = (z / PITCH + turn) % 1
    linen(c, .35)
    c.height += .10 * smooth(0, .035 + .02 * c.noise(.35), k) * (1 - k)
    # Creases that run along with the strip and pull tight at its edge.
    pull = c.noise(.34, 2.6) * .6 + c.noise(.16, 1.5) * .4
    c.height += .030 * pull * smooth(0, .15, k) + .012 * c.specks(.5)
    c.shade *= 1 - .62 * np.exp(-((k - .985) / .045) ** 2) - .40 * smooth(.80, 1, k)
    fray = smooth(.4, 1.0, c.noise(.05, .22)) * np.exp(-((k - .03) / .035) ** 2)
    c.paint([.50, .41, .27], rough=.9, mask=.7 * fray)
    # Two darker patches where the hands go.
    hands = np.exp(-((z - 8.5) / 5.2) ** 2) + .8 * np.exp(-((z + 5.5) / 5.0) ** 2)
    dirt = np.clip(hands * smooth(-.7, .8, c.clouds(2.6)), 0, 1)
    c.paint([.105, .068, .040], rough=.70, mask=.72 * dirt)
    c.paint([.12, .085, .052], rough=.85, mask=.45 * smooth(-.1, .9, c.clouds(1.4)))
    c.paint([.075, .020, .013], rough=.75, mask=.45 * smooth(.75, 1.15, c.clouds(2.2)))
    c.cavities(.10, 1.4)
    c.tint(.45 + .55 * c.shade)
    c.shade *= .5 + .5 * smooth(0, .6, c.s) * smooth(c.wide, c.wide - .6, c.s)
    return c


def linen(c, lean=0.0):
    """Old coarse cloth."""
    cloud, fine = c.clouds(3), c.noise(.05)
    u, v = c.s + lean * .2 * c.t, c.t
    weave = np.sin(2 * np.pi * u / .115) * np.sign(np.sin(2 * np.pi * v / .23)) * .5 + np.sin(2 * np.pi * v / .115) * .5
    c.paint(np.array([.335, .250, .150]) * (1 + .16 * cloud + .07 * weave + .07 * fine)[..., None], rough=.88, metal=0)
    c.height += .0042 * weave + .0026 * fine
    c.paint([.17, .115, .065], rough=.85, mask=.40 * smooth(.25, 1.0, c.clouds(2)))


def cloth(path, across, wide, long, folds, seed, tears):
    """A loose torn end of the wrapping, narrow at the knot and spread out at the bottom."""
    rows, cols = 17, 33
    k, v = np.linspace(0, 1, rows), np.linspace(-1, 1, cols)
    line = follow(path, 60)
    luck = np.random.default_rng(seed)
    ragged = 1 - .05 * luck.random(cols) - .06 * np.sin(v * 5 + seed)
    for at, deep in tears:
        ragged -= deep * np.clip(1 - np.abs(v - at) / .16, 0, 1) ** 1.3
    reach = k[:, None] * ragged[None]
    spot = np.stack([np.interp(reach, np.linspace(0, 1, 60), line[:, i]) for i in range(3)], -1)
    way = np.gradient(line, axis=0)
    way = np.stack([np.interp(reach, np.linspace(0, 1, 60), way[:, i]) for i in range(3)], -1)
    way /= np.linalg.norm(way, axis=-1, keepdims=True)
    face = np.cross(np.broadcast_to(across, way.shape), way)
    face /= np.linalg.norm(face, axis=-1, keepdims=True)
    half = .45 + (wide / 2 - .45) * smooth(-.05, .95, reach) ** 1.1
    bend = np.sin(v[None] * np.pi * folds + 1.3 * reach + seed) + .35 * np.sin(v[None] * np.pi * folds * 2.3 + 2 * seed)
    P = spot + np.asarray(across) * (half * v[None] * (1 - .06 * np.abs(bend)))[..., None] + face * (bend * (.20 + .34 * reach) * wide / 6)[..., None]
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    uv = UV["cloth"](4.0 + 3.7 * v[None] * (.35 + .65 * reach), .2 + reach * long)
    return [grid(P + n * .045, uv, P - n), grid(P - n * .045, uv, P + n)]


def rag():
    """The knot beside the pommel with two torn ends hanging from it."""
    low = -GRIP / 2
    parts = []
    a = np.linspace(0, 2 * np.pi, 21)
    b = np.linspace(0, 2 * np.pi, 9)
    for z, r, tilt in ((low + 1.05, .36, .16), (low + 1.62, .33, -.20)):
        q = np.stack([(1.98 + r * .55 * np.cos(b)[None]) * np.cos(a)[:, None], (1.82 + r * .55 * np.cos(b)[None]) * np.sin(a)[:, None], z + r * np.sin(b)[None] + tilt * np.cos(a)[:, None]], -1)
        mid = np.stack([1.98 * np.cos(a), 1.82 * np.sin(a), z + tilt * np.cos(a)], 1)[:, None]
        parts.append(grid(q, UV["cloth"](.3 + a[:, None] * 1.1, 1.0 + b[None] * .35), mid))
    d = np.array([np.cos(.62), np.sin(.62), 0])
    side = np.array([-d[1], d[0], 0])
    knot = d * 2.42 + [0, 0, low + 1.25]
    p, t = np.linspace(-np.pi / 2, np.pi / 2, 8), np.linspace(0, 2 * np.pi, 15)
    lump = 1 + .10 * np.sin(3 * t)[None] * np.cos(p)[:, None]
    q = knot + (d * (.62 * np.cos(p)[:, None] * np.cos(t) * lump)[..., None] + side * (.80 * np.cos(p)[:, None] * np.sin(t) * lump)[..., None] + np.array([0, 0, 1]) * (.78 * np.sin(p)[:, None] + 0 * t)[..., None])
    parts.append(grid(q, UV["cloth"](1 + t[None] * .9, 1 + (p[:, None] + 1.6) * .8), knot))
    z = np.array([0, 0, 1.0])
    parts += cloth([knot + d * .15, knot + d * 1.0 - z * .9, knot + d * 1.75 - z * 4.0, knot + d * 2.0 - z * 8.6, knot + d * 2.9 - z * 13.2], side, 9.4, 15, 2.1, 3, ((-.55, .20), (.06, .10), (.60, .30)))
    turn = d * np.cos(.9) + side * np.sin(.9)
    over = -d * np.sin(.9) + side * np.cos(.9)
    parts += cloth([knot + side * .3, knot + turn * .9 - z * .6 + side * .3, knot + turn * 1.7 - z * 4.6, knot + turn * 1.5 - z * 10.5, knot + turn * 2.3 - z * 17.5], over, 5.0, 17.5, 1.4, 5, ((-.25, .22), (.50, .10)))
    return parts


def paint_cloth():
    c = Canvas(8, 18, 48)
    linen(c)
    drape = c.noise(.9, 7) * .6 + c.noise(.4, 3) * .4
    c.height += .020 * drape
    c.tint(1 + .16 * drape)
    end = smooth(9, 17, c.t)
    c.paint([.115, .080, .050], rough=.9, mask=.55 * end * smooth(-.4, .8, c.clouds(2.4)))
    # A few old stains and moth holes.
    c.paint([.085, .022, .014], rough=.8, mask=.55 * smooth(.62, 1.05, c.clouds(3.2)) * smooth(6, 9, c.t))
    holes = smooth(1.05, 1.18, c.noise(.32)) * end
    c.paint([.02, .014, .010], mask=.8 * holes)
    c.cavities(.15, 1.0)
    c.tint(.6 + .4 * c.shade)
    return c


# ---------- pommel ----------

FACETS = [(-4.75, .02), (-4.75, 2.10), (-3.55, 3.12), (-3.30, 3.18), (1.60, 2.46), (2.45, 2.38), (2.62, 2.20), (2.80, 2.36), (3.55, 2.36), (3.72, 2.20), (4.75, 2.05), (4.75, 1.2)]
RUN = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(FACETS), axis=0).T))])
GIRTH = 2 * np.pi * 3.18


def pommel():
    return turned(FACETS, lambda t, s: UV["pommel"](.1 + s, t), 8, np.pi / 8)


def paint_pommel():
    c = Canvas(RUN[-1] + .2, GIRTH, 48, wrap=True)
    iron(c)
    s, k = c.s - .1, (c.t / GIRTH * 8 + .5) % 1 - .5
    r = np.interp(s, RUN, [q[1] for q in FACETS])
    # Heavy hammer marks, a rubbed ridge between the faces and a cut line inside each face.
    c.height += .020 * c.noise(1.3) + .012 * c.noise(.6)
    ridge = np.abs(k) * r * 2 * np.pi / 8
    c.height -= .05 * np.exp(-(ridge / .10) ** 2)
    body = smooth(RUN[3] + .35, RUN[3] + .45, s) * smooth(RUN[4] - .25, RUN[4] - .35, s)
    inner = np.abs(ridge - .34)
    c.height -= .022 * np.exp(-(inner / .035) ** 2) * body
    for q in (RUN[3] + .40, RUN[4] - .30):
        c.height -= .022 * np.exp(-((s - q) / .035) ** 2) * (ridge > .34)
    worn(c, .12, 1.5)
    edge_light(c, ridge, .075, .85)
    for q in (1, 2, 3, 4, 7, 8):
        edge_light(c, s - RUN[q], .06, .75)
    # A square peened end where the tang comes through.
    x, y = np.cos(c.t / GIRTH * 2 * np.pi) * r, np.sin(c.t / GIRTH * 2 * np.pi) * r
    peen = np.maximum(np.abs(x), np.abs(y))
    low = s < RUN[1]
    c.paint([.34, .345, .36], rough=.32, mask=low * smooth(.66, .60, peen))
    c.shade *= 1 - .6 * low * np.exp(-((peen - .66) / .07) ** 2)
    return c


def textures():
    third = [("grip", paint_grip), ("rim", paint_rim), ("pommel", paint_pommel)]
    fourth = [("plate", paint_plate), ("cloth", paint_cloth), ("iron", paint_iron), ("bar", paint_bar), ("stud", paint_stud)]
    done = paint_all([("blade", paint_blade)] + third + fourth)
    atlas = Atlas(4096, 4096)
    UV["blade_a"] = atlas.place(done["blade"], 8, 8, 0, BLADE / 2 + 2.3)
    UV["blade_b"] = atlas.place(done["blade"], 8, 1268, BLADE / 2 - 2.3, BLADE)
    for row, y in ((third, 2530), (fourth, 3216)):
        x = 8
        for name, *_ in row:
            UV[name] = atlas.place(done[name], x, y)
            x += done[name].room + 14
    os.makedirs(OUT, exist_ok=True)
    return atlas


PLACE = {"pommel": -2.6 - GRIP - POMMEL / 2 + .4, "grip": -2.6 - GRIP / 2, "guard": 0.0, "blade": BLADE / 2}

if __name__ == "__main__":
    textures().save(OUT, "ce_dragon_slayer")
    export(OUT, "ce_dragon_slayer", "Dragon Slayer", {"pommel": pommel, "grip": grip, "guard": guard, "blade": blade}, PLACE)
