"""Builds Ragnar's axe and its pictures. Run: python build_axe.py [--quick]"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from forge import Atlas, Canvas, blur, export, follow, grid, join, paint_all, smooth, through

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
UV = {}
HANDLE = 120.0
EYE = HANDLE - 5.0                     # the middle of the head on the finished axe
GRIP = (5.5, 40.0)
WRAP = (EYE - 36.0, EYE - 5.6)
AROUND = 10.6
LEFT, LOW = 23.0, 19.2                 # the corner of the painted blade

# ---------- blade outline: sideways and up from the middle of the head ----------
TOP = follow([(-2.2, 3.9), (-5.0, 3.35), (-8.5, 3.1), (-12.3, 4.0), (-15.9, 6.2), (-19.1, 9.5)], 200)
BEARD = follow([(-2.2, -4.3), (-5.2, -4.3), (-7.9, -4.9), (-10.5, -6.6), (-12.7, -9.6), (-14.5, -13.4), (-16.7, -18.4)], 200)
EDGE = follow([(-19.1, 9.5), (-21.2, 4.9), (-22.2, -.4), (-22.1, -6.2), (-20.6, -12.2), (-16.7, -18.4)], 400)
THICK = lambda e: through(e, [0, .06, 1.7, 1.95, 6, 10, 14, 17, 19.5, 22.5], [.02, .05, .30, .335, .42, .55, .85, 1.35, 1.95, 2.0])


def edge_place(x, z):
    """How far each spot is from the cutting edge, and how far along it."""
    p = np.stack([np.ravel(x), np.ravel(z)], 1)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(EDGE, axis=0).T))])
    far, along = np.empty(len(p)), np.empty(len(p))
    for i in range(0, len(p), 20000):
        d = ((p[i:i + 20000, None] - EDGE[None, ::4]) ** 2).sum(-1)
        k = d.argmin(1)
        far[i:i + 20000], along[i:i + 20000] = np.sqrt(d[np.arange(len(k)), k]), run[::4][k]
    return far.reshape(np.shape(x)), along.reshape(np.shape(x)), run[-1]


# ---------- painting ----------

def groove(d, w):
    return np.exp(-(d / w) ** 2)


def braid(s, t, period, reach, thick, strands=3):
    out = np.zeros(np.broadcast(s, t).shape)
    for i in range(strands):
        p = 2 * np.pi * (s / period + i / strands)
        slope = reach * np.cos(p) * 2 * np.pi / period
        d = np.abs(t - reach * np.sin(p)) / np.sqrt(1 + slope ** 2) / thick
        out = np.maximum(out, np.sqrt(np.clip(1 - d ** 2, 0, 1)) * (.70 + .30 * np.cos(2 * p + np.pi / 6)))
    return out


def forged(c, dark):
    """Steel straight from the forge: bright metal showing between patches of black scale. dark runs from 0 to 1."""
    big, mid, fine = c.clouds(3.0), c.clouds(.9), c.specks(.13)
    spots = .55 * big + .75 * mid + .55 * fine
    scale = smooth(.35, .75, spots * .55 + dark * 1.35 - .55 + .12 * c.specks(.05))
    steel = np.array([.30, .31, .325])
    c.paint(steel * (1 + .12 * mid + .08 * fine)[..., None], rough=.36 + .06 * mid, metal=1)
    c.paint([.016, .016, .019], rough=.60, metal=.30, mask=scale * .95)
    c.paint([.12, .07, .04], rough=.7, metal=.4, mask=.35 * scale * smooth(.3, 1.1, c.clouds(1.8)))
    c.height += (-.022 * scale + .012 * mid + .004 * fine) * smooth(0, .3, dark)
    return scale


def paint_blade():
    c = Canvas(LEFT + 4, LOW + 10.2, 44)
    x, z = c.s - LEFT, 10.2 - c.t
    small = (slice(None, None, 3), slice(None, None, 3))
    from PIL import Image
    grow = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((c.w, c.h), Image.BICUBIC), float)
    e, l, long = edge_place(x[small], z[small])
    e, l = grow(e), grow(l)
    dark = smooth(4.4, 10.5, e + .9 * c.clouds(4))
    forged(c, dark)
    # The polished part, with fine lines from the grinding.
    shine = smooth(7.6, 4.2, e + .7 * c.clouds(3))
    lines = c.noise(.05, 2.4)
    c.paint(np.array([.46, .48, .505]) * (1 + .05 * lines + .05 * c.clouds(5))[..., None], rough=.25 + .03 * lines, metal=1, mask=.88 * shine)
    c.height += .0012 * lines * shine
    # Etched knotwork that follows the edge.
    mid = 5.35
    ends = smooth(2.6, 3.0, l) * smooth(long - 2.6, long - 3.0, l)
    band = smooth(.74, .66, np.abs(e - mid)) * ends
    weave = braid(l, e - mid, 3.6, .47, .118)
    etched = band * (1 - smooth(.12, .40, weave))
    c.height -= .022 * etched
    c.paint([.012, .012, .015], rough=.65, metal=.2, mask=.92 * etched)
    for q in (-.92, .92):
        line = groove(e - mid - q, .055) * smooth(2.1, 2.4, l) * smooth(long - 2.1, long - 2.4, l)
        c.height -= .02 * line
        c.paint([.02, .02, .024], rough=.6, metal=.3, mask=.9 * line)
    # The sharpened strip.
    hone = smooth(1.86, 1.76, e)
    across = c.noise(.9, .05)
    c.paint(np.array([.62, .64, .66]) * (1 + .05 * across)[..., None], rough=.20 + .03 * across, metal=1, mask=hone)
    c.height += .0015 * across * hone - .012 * groove(e - 1.84, .05)
    c.paint([.80, .82, .84], rough=.14, metal=1, mask=smooth(.30, .12, e))
    m = c.scratches(160, 2.4, .004)
    c.paint([.60, .62, .64], rough=.3, mask=.4 * m * (1 - dark))
    for _ in range(9):
        k = np.random.default_rng(_ + 40).random(3)
        spot = groove(l - 2 - k[0] * (long - 4), .10 + .10 * k[1]) * smooth(.28 + .2 * k[2], 0, e)
        c.height -= .03 * spot
    c.cavities(.25, 1.6)
    # Soot gathers near the socket.
    c.shade *= 1 - .45 * smooth(-7, -2.5, x)
    return c


def paint_socket():
    c = Canvas(19.2, 9.6, 40, wrap=False)
    forged(c, np.full(c.s.shape, .86))
    c.height += .02 * c.clouds(1.4)
    ends = np.minimum(c.t - .3, 9.3 - c.t)
    for q in (.55, .95):
        c.height -= .04 * groove(ends - q, .07)
    c.paint([.40, .41, .43], rough=.3, metal=1, mask=.7 * smooth(.16, .04, ends) * smooth(-.6, .3, c.noise(.6)))
    for k in FACETS:
        c.paint([.38, .39, .41], rough=.3, metal=1, mask=.65 * groove(c.s - .1 - k, .10) * smooth(-.5, .4, c.noise(.8)))
    c.cavities(.25, 1.5)
    return c


RUNES = {  # each rune is a set of straight cuts on a grid one unit high
    "R": (.50, [(.05, 0, .05, 1), (.05, .02, .42, .24), (.42, .24, .08, .48), (.08, .48, .46, 1)]),
    "A": (.44, [(.22, 0, .22, 1), (.02, .36, .42, .62)]),
    "K": (.46, [(.05, 0, .05, 1), (.05, .56, .42, .08)]),
    "N": (.44, [(.22, 0, .22, 1), (.02, .62, .42, .36)]),
    "Y": (.52, [(.26, 0, .26, 1), (.02, 1, .26, .55), (.50, 1, .26, .55)]),
}


def paint_wood(runes=False):
    c = Canvas(41.6, AROUND, 31.2, wrap=True)
    cloud = c.clouds(5)
    # Deep ribs along the grain, brushed out after scorching.
    warp = c.t + .30 * c.noise(14, 1.6) + .10 * c.noise(5, .7)
    rib = .5 + .5 * np.sin(2 * np.pi * warp / (AROUND / 24))
    rib = rib ** .7 * (.72 + .28 * smooth(-.8, .4, c.noise(8, .35)))
    grain = c.noise(6, .06)
    c.height = .060 * rib + .010 * grain
    burn = np.clip(1 - rib + .30 * grain + .35 * cloud, 0, 1.3)
    c.paint(np.array([.150, .052, .022]) * (1 + .20 * grain + .15 * cloud)[..., None], rough=.48, metal=0)
    c.paint([.020, .010, .007], rough=.62, mask=np.clip(.92 * smooth(.25, .95, burn), 0, 1))
    c.paint([.29, .115, .048], rough=.42, mask=.42 * smooth(.80, 1.0, rib) * smooth(-.2, .8, c.noise(5, .5)))
    c.paint([.018, .010, .008], rough=.6, mask=.72 * smooth(.05, .95, c.clouds(9)))
    if runes:
        def draw(p):
            for lane in (AROUND * .25, AROUND * .75):
                x = 9.5
                for ch in "RAKNAY":
                    wide, cuts = RUNES[ch]
                    for a, b, d, e in cuts:
                        # Letters read from the butt towards the head.
                        p.line([(x + a * 2.1, lane - 1.05 + b * 2.1), (x + d * 2.1, lane - 1.05 + e * 2.1)], .27)
                    x += (wide + .42) * 2.1
        m = c.mask(draw)
        flat = np.clip(blur(m, .16 * c.scale) * 2.2, 0, 1)
        c.height = c.height * (1 - .7 * flat) - .11 * m
        c.paint([.012, .007, .006], rough=.7, mask=.45 * flat)
        c.paint([.008, .005, .004], rough=.8, mask=m)
    c.scratches(60, 3, .012, 0, .5)
    c.cavities(.16, 1.3)
    return c


def paint_grip():
    c = Canvas(GRIP[1] - GRIP[0] + .8, AROUND, 22.4, wrap=True)
    lay = (c.s + c.t * .42) / 2.65
    lay = (c.s + (c.t / AROUND) * 2.67) / 2.67
    q = lay % 1
    pick = np.floor(lay)
    tone = np.sin(pick * 12.9898) * 43758.5453 % 1
    c.height = .13 * q + .05 * smooth(0, .06, q) - .10 * groove(np.minimum(q, 1 - q), .025) + .010 * c.clouds(1.2) + .006 * c.specks(.12)
    c.paint(np.array([.024, .022, .022]) * (.8 + .5 * tone + .22 * c.clouds(3))[..., None], rough=.50 + .06 * c.clouds(2), metal=0)
    c.paint([.075, .062, .055], rough=.42, mask=.55 * smooth(.80, .98, q) * smooth(-.4, .5, c.noise(1.2)))
    c.scratches(60, 1.6, .01)
    c.cavities(.2, 1.4)
    return c


def paint_strap():
    """Brown leather lashing with a stitched edge."""
    c = Canvas(32, 1.5, 24.5)
    c.height = .06 * np.sqrt(np.clip(1 - ((c.t - .75) / .80) ** 2, 0, 1)) + .010 * c.clouds(.8) + .006 * c.specks(.12)
    c.paint(np.array([.060, .028, .017]) * (1 + .35 * c.clouds(3) + .1 * c.specks(.1))[..., None], rough=.50, metal=0)
    edge = np.minimum(c.t, 1.5 - c.t)
    c.paint([.17, .085, .050], rough=.46, mask=.5 * smooth(.26, .10, edge) * smooth(-.4, .5, c.noise(1.0, .3)))
    c.paint([.012, .007, .005], rough=.6, mask=.7 * groove(edge - .30, .045))
    c.scratches(50, 1.0, .01)
    c.cavities(.15, 1.4)
    return c


def paint_iron():
    c = Canvas(11, 5.2, 40, wrap=False)
    forged(c, np.full(c.s.shape, .72))
    for q in (.62, 2.6):
        c.height -= .045 * groove(c.t - q, .08)
    c.cavities(.25, 1.5)
    return c


def paint_end():
    """The end of the haft, seen from above, with the wedge that holds the head on."""
    c = Canvas(4.4, 4.4, 40)
    x, y = c.s - 2.2, c.t - 2.2
    ring = .5 + .5 * np.sin(2 * np.pi * (np.hypot(x * .9, y * 1.2 + 3.5) / .19 + .3 * c.noise(1.2)))
    c.height = .02 * ring
    c.paint(np.array([.13, .055, .026]) * (.65 + .45 * ring + .15 * c.clouds(1))[..., None], rough=.6, metal=0)
    w = smooth(.17, .13, np.abs(y + .06 * np.sin(x * 2))) * smooth(1.45, 1.38, np.abs(x))
    c.paint([.20, .20, .21], rough=.42, metal=1, mask=w)
    c.height += .05 * w - .05 * groove(np.abs(y) - .19, .05) * smooth(1.6, 1.4, np.abs(x))
    c.cavities(.2, 1.5)
    return c


# ---------- shapes ----------

SOCKET = np.array([(-2.9, -1.35), (-2.1, -2.35), (1.5, -2.35), (3.35, -1.0), (3.35, 1.0), (1.5, 2.35), (-2.1, 2.35), (-2.9, 1.35), (-2.9, -1.35)])
FACETS = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(SOCKET, axis=0).T))])


def ring_part(rings, uv):
    """A bar with a fixed outline: pairs of height and size."""
    P = np.array([[(x * k, y * k, z) for x, y in SOCKET] for z, k in rings])
    run = np.concatenate([[0], np.cumsum([np.hypot(a[0] - b[0], 2.6 * (a[1] - b[1])) for a, b in zip(rings[1:], rings)])])
    return grid(P, uv(run[:, None], FACETS[None]), P * [0, 0, 1])


def oval(profile, uv, sides=14, squash=.78):
    """The oval haft from pairs of height and half width."""
    a = np.linspace(0, 2 * np.pi, sides + 1)
    p = np.asarray(profile, float)
    P = np.stack(np.broadcast_arrays(p[:, 1:] * np.cos(a), p[:, 1:] * squash * np.sin(a), p[:, :1]), -1)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    return grid(P, uv(p[:, :1], run[:, None], a[None] / (2 * np.pi)), P * [0, 0, 1])


def width(z):
    """Half the width of the haft: a little swell at the butt and under the head."""
    return through(z, [0, 4, 12, 30, 60, 90, 104, HANDLE], [2.05, 2.0, 1.72, 1.66, 1.70, 1.80, 1.84, 1.78])


def blade():
    """The bearded blade: rows run from the socket out to the edge."""
    n, m = 22, 21
    k = np.linspace(0, 1, m)
    reach = [0, .07, .15, .24, .34, .45, .56, .67, .77, .86]
    run = lambda c, q: np.stack([np.interp(q, np.linspace(0, 1, len(c)), c[:, i]) for i in (0, 1)], -1)
    rows = []
    rim = run(EDGE, k)
    straight = EDGE[0] + (EDGE[-1] - EDGE[0]) * k[:, None]
    for q in reach:
        a, b = run(TOP, q), run(BEARD, q)
        rows.append(a + (b - a) * k[:, None] + (rim - straight) * q ** 1.6)
    inside = np.array(rows)
    # The last rows sit at fixed distances from the edge, so the sharpened strip has an even width.
    d = np.gradient(rim, axis=0)
    side = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
    side *= np.sign((side * (np.array([0, 0]) - rim)).sum(1, keepdims=True))
    fade = np.minimum(1, np.minimum(k, 1 - k) * 9)[:, None]
    strips = []
    for w in (2.1, 1.7, .06, 0):
        s = rim + side * w
        s[0], s[-1] = run(TOP, 1 - w / 21.5), run(BEARD, 1 - w / 23.0)
        s[1:-1] = s[1:-1] * fade[1:-1] + (rim + side * w)[1:-1] * (1 - fade[1:-1])
        strips.append(s)
    flat = np.concatenate([inside, np.array(strips)])
    far, _, _ = edge_place(flat[..., 0], flat[..., 1])
    far[-4:] = np.array([2.1, 1.7, .06, 0])[:, None]
    half = THICK(far)
    # Bevels along the back and the beard, so the plate does not look cut from card.
    parts = []
    face = lambda y: np.stack([flat[..., 0], y, flat[..., 1]], -1)
    trim = np.ones(m)
    trim[[0, -1]] = .72
    Y = half * trim[None]
    uv = UV["blade"](flat[..., 0] + LEFT, 10.2 - flat[..., 1])
    for s in (1, -1):
        P = face(s * Y)
        parts.append(grid(P, uv, P * [1, 0, 1]))
    for c, inward in ((0, 1), (-1, -1)):
        line = flat[:, c]
        P = np.stack([np.c_[line[:, 0], s * Y[:, c], line[:, 1]] for s in (1, 0, -1)])
        P[1, :, 2] += .28 * inward * smooth(0, .25, Y[:, c])
        shift = np.stack([line + [0, -.05 * inward], line + [0, -.30 * inward], line + [0, -.05 * inward]])
        parts.append(grid(P, UV["blade"](shift[..., 0] + LEFT, 10.2 - shift[..., 1]), P * [1, 0, 1] - [0, 0, 2 * inward]))
    return parts


def ribbon(path, face, wide, thick, start=0.0):
    """A flat strap along a path. face is the way it looks at each point."""
    p, f = np.asarray(path, float), np.asarray(face, float)
    f = f / np.linalg.norm(f, axis=1, keepdims=True)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.cross(d, f)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    run = start + np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    P = np.stack([p - side * wide / 2 - f * .08, p - side * wide / 2 * .92 + f * thick, p + side * wide / 2 * .92 + f * thick, p + side * wide / 2 - f * .08])
    t = np.array([.02, .10, 1.40, 1.48])[:, None]
    return grid(P, UV["strap"](run[None] % 60, t), p[None] - f[None])


def head():
    parts = blade()
    parts.append(ring_part([(-4.6, .40), (-4.75, .94), (-4.45, 1.0), (3.95, 1.0), (4.25, .94), (4.15, .40)], lambda s, t: UV["socket"](t + .1, s * .97 + .05)))
    # Two straps lashed in a cross over the socket.
    for m in (1, -1):
        z = lambda v: v * m - .15
        top = 3.45 if m > 0 else 4.15
        side = [(-4.6, 0, top * m), (-4.6, .95, top * m), (-4.55, 1.36, z(3.0)), (-3.9, 1.55, z(2.6)), (-2.95, 1.78, z(2.0)), (-2.0, 2.38, z(1.4)), (.0, 2.42, z(.15)), (1.5, 2.42, z(-.8)), (2.5, 1.72, z(-1.5)), (3.36, .95, z(-2.1)), (3.40, 0, z(-2.3))]
        way = [(0, 0, m), (0, .35, m), (-.1, 1, .25 * m), (-.2, 1, 0), (-.5, 1, 0), (-.3, 1, 0), (0, 1, 0), (.3, 1, 0), (.7, .7, 0), (1, .45, 0), (1, 0, 0)]
        path = side + [(x, -y, h) for x, y, h in side[-2::-1]]
        look = way + [(x, -y, h) for x, y, h in way[-2::-1]]
        lift = .06 if m > 0 else .20
        P = np.array(path) + np.array(look) / np.linalg.norm(look, axis=1, keepdims=True) * lift
        parts.append(ribbon(P, look, 1.15, .13, 1 if m > 0 else 3))
    return join(parts)


def handle():
    bare = lambda which, z0: (lambda z, s, a: UV[which](z - z0 + .2, a * AROUND))
    w = lambda *zs: [(z, float(width(z))) for z in zs]
    parts = [oval(w(3.0, GRIP[0] + .1), bare("wood", 0)),
             oval(w(GRIP[1] - .1, 50, 60, 70, 79), bare("runes", 40)),
             oval(w(79, 92, 104, 112, HANDLE - .3) + [(HANDLE, 1.62)], lambda z, s, a: UV["wood"](z - 79 + .2, a * AROUND))]
    g = np.linspace(GRIP[0], GRIP[1], 9)
    parts.append(oval([(GRIP[0], 1.6)] + [(z, float(width(z)) + .22) for z in g] + [(GRIP[1], 1.6)], lambda z, s, a: UV["grip"](np.clip(z - GRIP[0] + .3, .1, 99), a * AROUND)))
    # An iron shoe on the butt.
    shoe = [(0, .9), (0, 1.70), (.25, 2.05), (.6, 2.17), (3.1, 2.12), (3.35, 1.98), (3.35, 1.7)]
    parts.append(oval(shoe, lambda z, s, a: UV["iron"](a * 10.6 + .2, s * .9 + .1)))
    a = np.linspace(0, 2 * np.pi, 15)[:-1]
    for z, r, up, which in ((HANDLE, 1.62, 1, "end"), (0, .9, -1, "iron")):
        P = np.r_[np.c_[r * np.cos(a), r * .78 * np.sin(a), np.full(14, z)], [[0, 0, z]]]
        T = np.array([(i, (i + 1) % 14, 14) for i in range(14)])
        parts.append((P, UV[which](P[:, 0] + 2.2, P[:, 1] + 2.2), T if up > 0 else T[:, ::-1]))
    # Two straps wound opposite ways, so they cross on both sides.
    z0, z1 = WRAP
    turns = 5
    k = np.linspace(0, 1, int(turns * 12) + 1)
    for m, lift in ((1, .05), (-1, .17)):
        ang = m * 2 * np.pi * turns * k + np.pi / 2
        z = z1 + (z0 - z1) * k
        r = width(z) + lift
        path = np.c_[r * np.cos(ang), r * .78 * np.sin(ang) + .04 * np.sign(np.sin(ang)), z]
        parts.append(ribbon(path, np.c_[np.cos(ang) * .78, np.sin(ang), 0 * z], 1.05, .13))
    # The last turn that ties them off, and a stud.
    for z in (z0 - .1, z1 + .1):
        ang = np.linspace(0, 2 * np.pi, 15)
        r = width(z) + .24
        parts.append(ribbon(np.c_[r * np.cos(ang), r * .8 * np.sin(ang), np.full(15, z)], np.c_[np.cos(ang) * .8, np.sin(ang), 0 * ang], 1.05, .13, 2))
    for s in (1, -1):
        q = np.linspace(0, 2 * np.pi, 9)
        base = width(z0) * .8 + .40
        P = np.array([[(r * np.cos(t), s * (base + h), z0 - .1 + r * np.sin(t)) for t in q] for r, h in ((.36, -.12), (.30, .10), (.02, .20))])
        parts.append(grid(P, UV["iron"](5 + P[..., 0], 4.3 + P[..., 2] - z0 + .1), np.array([0, s * (base - .5), z0 - .1])))
    P, uv, T = join(parts)
    return P - [0, 0, HANDLE / 2], uv, T


def textures():
    done = paint_all([("blade", paint_blade), ("wood", paint_wood), ("runes", paint_wood, True), ("grip", paint_grip), ("socket", paint_socket), ("strap", paint_strap), ("iron", paint_iron), ("end", paint_end)])
    atlas = Atlas(2048, 2048)
    for name, x, y in (("blade", 8, 8), ("wood", 8, 1304), ("runes", 8, 1666), ("socket", 1236, 8), ("grip", 1236, 404), ("strap", 1236, 672), ("iron", 1236, 722), ("end", 1690, 722)):
        UV[name] = atlas.place(done[name], x, y)
    os.makedirs(OUT, exist_ok=True)
    return atlas


PLACE = {"handle": HANDLE / 2, "head": EYE + .55}

if __name__ == "__main__":
    textures().save(OUT, "ce_ragnar_axe")
    export(OUT, "ce_ragnar_axe", "Ragnar's axe", {"handle": handle, "head": head}, PLACE)
