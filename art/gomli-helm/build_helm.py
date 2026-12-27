"""Builds the model and textures for Gomli's helmet. Run: python build_helm.py

Sizes are in centimetres from the middle of the head at the bottom of the brow band. The wearer faces +Y.
"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import QUICK, Atlas, Canvas, blur, export, fill, grid, join, normals, paint_all, smooth, weld_corners  # noqa: E402

OUT = os.path.join(HERE, "output")
UV = {}
# Where the helmet sits on the game's head, and how much higher the front is than the back.
CENTRE, TILT = np.array([0, 4.6, 170.2]), .07
A, B = 10.7, 12.3
STEEL, GOLD, SILVER = np.array([.100, .098, .096]), np.array([.470, .300, .090]), np.array([.46, .465, .47])


def place(P):
    P = np.asarray(P, float)
    return P + np.stack([0 * P[..., 0], 0 * P[..., 0], TILT * P[..., 1]], -1)


def ring(phi, out=0.0):
    """A spot on the brow line. 0 is the front."""
    n = np.stack([np.sin(phi) / A, np.cos(phi) / B], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.stack([A * np.sin(phi), B * np.cos(phi)], -1) + n * np.asarray(out)[..., None]


FINE = np.linspace(0, np.pi, 2001)
ARC = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring(FINE), axis=0), axis=1))])
HALF = ARC[-1]


# ---------- brow band ----------

BAND = np.array([(-.10, 0), (.10, .06), (.20, .36), (.20, 4.98), (.46, 5.22), (.46, 5.54), (.28, 5.72), (-.12, 5.66)])
BAND_RUN = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(BAND, axis=0).T))])


def band():
    parts = []
    run = np.linspace(0, HALF, 33)
    phi = np.interp(run, ARC, FINE)
    for side in (1, -1):
        P = np.stack([np.concatenate([ring(phi, np.full(33, o)) * [side, 1], np.full((33, 1), h)], 1) for o, h in BAND])
        parts.append(grid(place(P), UV["band"](.1 + run[None], .1 + BAND_RUN[:, None]), place(P * [0, 0, 1])))
        Q = np.stack([np.concatenate([ring(phi, np.full(33, o)) * [side, 1], np.full((33, 1), h)], 1) for o, h in ((-.10, 0), (-.50, .2), (-.50, 5.4), (-.12, 5.66))])
        parts.append(grid(place(Q), UV["lining"](.2 + run[None] * .6, np.array([[.2], [.6], [5.8], [6.2]])), place(Q + (Q * [1, 1, 0]))))
    return parts


def dents(c, size=.16, deep=.02):
    """The small chiselled marks that fill the background of the metalwork."""
    d = c.noise(size, size * 2.6)
    e = c.noise(size * 2.6, size)
    c.height += deep * np.maximum(smooth(.2, .9, d), smooth(.2, .9, e))


def steel(c, tone=1.0):
    cloud, fine = c.clouds(2.6), c.noise(.05)
    c.paint(STEEL * tone * (1 + .22 * cloud + .10 * fine)[..., None], rough=.42 + .06 * cloud, metal=1)
    c.paint([.045, .038, .032], rough=.6, mask=.45 * smooth(.2, 1.1, c.specks(.20) + .5 * cloud))
    c.height += .006 * c.specks(.6) + .0012 * fine


def inlay(c, area, lines, deep=.085):
    """Sinks an area, fills it with dark chiselled marks and leaves raised gold lines standing in it."""
    cut = np.clip(area - lines, 0, 1)
    c.height -= deep * cut
    d = np.maximum(smooth(.2, 1.0, c.noise(.08, .24)), smooth(.2, 1.0, c.noise(.24, .08)))
    c.height += .022 * d * cut
    c.paint(np.array([.034, .031, .028])[None, None] * (1 + 1.3 * d)[..., None], rough=.58, mask=.92 * cut)
    old = c.clouds(1.8)
    c.paint(GOLD * (1 + .20 * old + .10 * c.noise(.08))[..., None], rough=.30 + .05 * old, metal=1, mask=lines)
    c.paint([.16, .12, .07], rough=.48, mask=.55 * lines * smooth(.35, 1.0, c.specks(.22) + .45 * old))
    c.height += .012 * lines * c.noise(.3)


def finish(c, size=.10, strength=1.9):
    high = c.cavities(size, strength)
    c.colour = c.colour * (1 + .55 * high)[..., None]
    c.rough = c.rough - .10 * high
    c.paint([.012, .010, .008], rough=.78, mask=np.clip((1 - c.shade) * .95, 0, .8))


def bright(c, d, wide=.07, strength=.8):
    """A polished silver edge where the distance is zero."""
    c.paint(SILVER, rough=.24, metal=1, mask=strength * np.exp(-(d / wide) ** 2) * (.55 + .45 * smooth(-.6, .3, c.noise(.8))))


def knot(cx, cy, wide, tall):
    """Two crossing strands that make a pair of notched loops."""
    right = [(0, 0), (.28, 1), (.70, 1), (.96, .48), (.56, 0), (.96, -.48), (.70, -1), (.28, -1), (0, 0)]
    f = lambda pts, m=1: [(cx + m * x * wide, cy + y * tall) for x, y in pts]
    over = f([(-.28, -1), (.28, 1)])
    return f(right), f(right, -1), over


def strands(c, places, width):
    """Paints the knots so that one strand passes over the other."""
    sets = [knot(*p) for p in places]
    under = c.mask(lambda p: [p.line(q, width) for a, b, _ in sets for q in (a, b)])
    gap = c.mask(lambda p: [p.line(o, width * 1.75) for *_, o in sets])
    over = c.mask(lambda p: [p.line(o, width) for *_, o in sets])
    return np.maximum(under * (1 - gap), over)


def octagon(cx, cy, w, h, cut):
    p = [(-w + cut, -h), (w - cut, -h), (w, -h + cut), (w, h - cut), (w - cut, h), (-w + cut, h), (-w, h - cut), (-w, -h + cut)]
    return [(cx + x, cy + y) for x, y in p + p[:1]]


def paint_band():
    c = Canvas(HALF + .2, BAND_RUN[-1] + .2, 44)
    steel(c, 1.2)
    v = c.t - .1
    low, high = BAND_RUN[2], BAND_RUN[3]
    mid, tall = (low + high) / 2 + .1, (high - low) / 2
    step = HALF / 4
    spots = [.1 + step * (i + .5) for i in range(4)]
    w = step / 2
    area = c.mask(lambda p: [p.polygon(octagon(x, mid, w - .30, tall - .24, 1.05)) for x in spots])
    frame = c.mask(lambda p: [p.line(octagon(x, mid, w - .66, tall - .60, .98), .30) for x in spots])
    # The frame is pinched at the middle of its long sides.
    knots = strands(c, [(x, mid, w - 1.12, tall - 1.18) for x in spots], .50)
    keep = c.mask(lambda p: [p.line([(x + a, mid - 3), (x + a, mid + 3)], .16) for x in spots for a in (0,)])
    # Dark corners between the panels, with a small gold wedge in each.
    wedge = c.mask(lambda p: [p.polygon([(x, mid + s * (tall - .20)), (x - .62, mid + s * (tall - .20)), (x, mid + s * (tall - 1.0)), (x + .62, mid + s * (tall - .20))]) for x in [.1 + step * i for i in range(5)] for s in (1, -1)])
    inlay(c, np.maximum(area, wedge), np.maximum(frame * (1 - keep), knots))
    c.height -= .04 * c.mask(lambda p: [p.line([(x, mid - tall + .9), (x, mid + tall - .9)], .09) for x in [.1 + step * i for i in range(5)]])
    finish(c)
    for q in (BAND_RUN[1], BAND_RUN[2], BAND_RUN[4], BAND_RUN[5]):
        bright(c, v - q, .10, .85)
    rim = smooth(high + .05, high + .2, v)
    c.paint(SILVER * .62, rough=.34, mask=.55 * rim)
    c.shade *= 1 - .45 * np.exp(-((v - high) / .12) ** 2)
    # Nicks filed into the bottom edge below every join.
    nick = c.mask(lambda p: [p.polygon([(x - .32, 0), (x + .32, 0), (x, .1 + low + .22)]) for x in [.1 + step * i / 2 for i in range(9)]])
    c.height -= .06 * nick
    c.paint([.03, .028, .026], rough=.6, mask=.75 * nick)
    c.scratches(70, 1.6, .005, 0, 6.3)
    return c


# ---------- dome and ribs ----------

BASE = 5.2
DA, DB, DH = 9.6, 11.1, 7.0
WIDE = 1.30
# Each rib's outline: distance from the middle and height above the dome's base.
RIBS = {"side": np.array([(10.62, -.5), (10.42, 2.5), (5.2, 7.35), (0, 8.0)]), "front": np.array([(12.22, -.5), (11.85, 3.3), (7.0, 7.35), (0, 8.0)])}


def dome():
    parts = []
    k = np.linspace(0, np.pi / 2, 10)
    a = np.linspace(0, 2 * np.pi, 49)
    for shrink, name in ((0, "leather"), (.45, "inside")):
        P = np.array([[((DA - shrink) * np.cos(q) * np.sin(t), (DB - shrink) * np.cos(q) * np.cos(t), BASE - .25 + (DH - shrink) * np.sin(q)) for t in a] for q in k])
        # The hem reaches out to the band, so there is no gap between them.
        hem = np.array([[((A - .30) * np.sin(t), (B - .30) * np.cos(t), BASE - .75 - shrink) for t in a]])
        P = np.concatenate([hem, P])
        if shrink:
            spot = UV["lining"](.3 + np.concatenate([[0], .8 + k * 4])[:, None] + 0 * a, .3 + np.abs((a[None] / np.pi) % 2 - 1) * 10)
            parts.append(grid(place(P), spot, place(P * 2 - [0, 0, BASE])))
        else:
            far = np.concatenate([[1], .96 * (1 - k / (np.pi / 2))])
            spot = UV["leather"](12 + 11.8 * far[:, None] * np.sin(a), 12 + 11.8 * far[:, None] * np.cos(a))
            parts.append(grid(place(P), spot, place([0, 0, BASE])))
    return parts


def rib_path(kind):
    """The rib's outline with extra points along each straight, and the distance along it."""
    p = RIBS[kind]
    pts = np.concatenate([p[i] + (p[i + 1] - p[i]) * np.linspace(0, 1, n, endpoint=False)[:, None] for i, n in enumerate((3, 6, 4))] + [p[-1:]])
    return pts, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])


def rib(kind, way):
    """One rib. The way is the direction it runs in from the top."""
    a, b = (DA, DB) if kind == "side" else (DB, DA)
    along, across = (np.array([way, 0, 0]), np.array([0, 1, 0])) if kind == "side" else (np.array([0, way, 0]), np.array([1, 0, 0]))
    pts, run = rib_path(kind)
    turn = np.gradient(pts, axis=0)
    out = np.stack([-turn[:, 1], turn[:, 0]], 1)
    out *= np.sign((out * pts).sum(1))[:, None]
    # At the corners the outward direction is halfway between the two straights.
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    spot = lambda q, w: place(along * q[..., :1] + across * np.asarray(w)[..., None] + np.array([0, 0, 1]) * (q[..., 1:] + BASE))
    parts = []
    strip = np.stack([spot(pts + out * h, np.full(len(pts), w)) for w, h in ((-WIDE, 0), (-WIDE + .18, .16), (WIDE - .18, .16), (WIDE, 0))], 1)
    v = np.array([[.1, .35, 2 * WIDE - .15, 2 * WIDE + .1]])
    parts.append(grid(strip, UV["strip_" + kind](.1 + run[:, None], v), np.broadcast_to(spot(pts - out * 2, np.zeros(len(pts)))[:, None], strip.shape)))
    k = np.sqrt((1 - (WIDE / b) ** 2) / ((pts[:, 0] / a) ** 2 + (pts[:, 1] / DH) ** 2))
    foot = np.minimum(k * .965, .985)[:, None]
    for w in (WIDE, -WIDE):
        flat = np.stack([pts, pts * (1 + foot) / 2, pts * foot], 1)
        P = spot(flat, np.full(flat.shape[:2], w))
        parts.append(grid(P, UV["web_" + kind](flat[..., 0] + .3, 8.6 - flat[..., 1]), P - across * w))
        # A twisted cord hides the join between the metal and the leather.
        t = np.linspace(0, 2 * np.pi, 6)
        ang = np.linspace(.03, np.pi / 2 - .16, 13)
        flat_k = np.sqrt(1 - ((WIDE + .12) / b) ** 2)
        line = np.stack([a * np.cos(ang) * flat_k, DH * np.sin(ang) * flat_k - .25], 1)
        n = np.stack([np.cos(ang) / a, np.sin(ang) / DH], 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        q = line[:, None] + n[:, None] * .20 * np.cos(t)[None, :, None]
        side = np.sign(w) * (WIDE + .12) + .20 * np.sin(t)[None] + 0 * line[:, :1]
        length = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        parts.append(grid(spot(q, side), UV["cord"](.1 + length[:, None], .05 + t[None] / (2 * np.pi) * 1.25), np.broadcast_to(spot(line, np.full(13, np.sign(w) * (WIDE + .12)))[:, None], q.shape[:2] + (3,))))
    return parts


def cap():
    a = np.linspace(0, 2 * np.pi, 9) + np.pi / 8
    rows = [(2.30, 7.75), (2.55, 7.95), (2.55, 8.35), (2.35, 8.52), (.01, 8.52)]
    P = np.array([[(r * np.cos(t), r * np.sin(t), h + BASE) for t in a] for r, h in rows])
    return [grid(place(P), UV["cap"](2.9 + P[..., 0] * [[1.1]] * 5, 2.9 + P[..., 1] * [[1.1]] * 5), place([0, 0, BASE + 7.6]))]


def petals(cx, cy, size, angle, spread=.95, lengths=(1, .82, .82)):
    """A three-petalled leaf made from thin diamond outlines."""
    out = []
    for turn, l in zip((0, spread, -spread), lengths):
        q = np.array([(0, .06), (.20, .48), (0, 1), (-.20, .48), (0, .06)]) * size * l
        g = angle + turn
        out.append([(cx + x * np.cos(g) + y * np.sin(g), cy - (-x * np.sin(g) + y * np.cos(g))) for x, y in q])
    return out


def paint_web(kind):
    p = RIBS[kind]
    c = Canvas(p[0, 0] + .7, 9.4, 40)
    steel(c)
    line = [(x + .3, 8.6 - y) for x, y in p]
    area = c.mask(lambda q: q.polygon(line + [(.3, 9.4), (line[0][0], 9.4)]))
    edge = c.mask(lambda q: q.line(line, 1.0))
    inner = np.clip(area - edge, 0, 1)
    middle = np.array([.3, 9.4])
    shrink = lambda k: [tuple(middle + (np.array(q) - middle) * k) for q in line[:3]]
    gold = [shrink(.905)]
    corner = np.array(line[1])
    low = (corner - middle) / np.linalg.norm(corner - middle)
    at = corner - low * 1.75
    leaf = petals(at[0], at[1], 1.12, np.arctan2(low[0], -low[1]), .95)
    room = smooth(1.15, 1.35, np.hypot(c.s - at[0] - low[0] * .55, c.t - at[1] - low[1] * .55))
    inlay(c, inner, np.maximum(c.mask(lambda q: [q.line(g, .16) for g in gold]) * room, c.mask(lambda q: [q.line(g, .14) for g in leaf])))
    finish(c)
    d = c.mask(lambda q: q.line(line, .34))
    c.paint(SILVER, rough=.26, mask=.7 * d)
    # Shadow where the metal meets the leather.
    a = DA if kind == "side" else DB
    q = np.sqrt(((c.s - .3) / a) ** 2 + (np.clip(8.6 - c.t, 0, None) / DH) ** 2)
    c.shade *= .45 + .55 * smooth(1.0, 1.16, q)
    return c


def paint_strip(kind):
    pts, run = rib_path(kind)
    c = Canvas(run[-1] + .2, 2 * WIDE + .2, 44)
    steel(c, 1.25)
    mid = c.tall / 2
    cut = [run[0] + .7, run[3], run[9], run[-1] - 2.0]
    areas, lines, knots = [], [], []
    for a, b in zip(cut, cut[1:]):
        n = max(1, round((b - a) / 4.2))
        for i in range(n):
            x0, x1 = .1 + a + (b - a) * i / n + .22, .1 + a + (b - a) * (i + 1) / n - .22
            if x1 - x0 < 1.0:
                continue
            areas.append([(x0, .52), (x1, .52), (x1, c.tall - .52), (x0, c.tall - .52)])
            if x1 - x0 > 2.6:
                knots.append(((x0 + x1) / 2, mid, (x1 - x0) / 2 - .26, .52))
            else:
                r = min((x1 - x0) / 2, .85)
                for q in (.24, .56):
                    if r - q > .1:
                        lines.append([((x0 + x1) / 2 + s * (r - q), mid + t * (.85 - q)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
    area = c.mask(lambda p: [p.polygon(a) for a in areas])
    gold = np.maximum(c.mask(lambda p: [p.line(q, .17) for q in lines]), strands(c, knots, .25))
    inlay(c, area, gold, .07)
    finish(c)
    c.paint(SILVER * .75, rough=.30, mask=.45 * (1 - area) * smooth(-.6, .8, c.clouds(1.5)))
    for q in (.30, c.tall - .30):
        bright(c, c.t - q, .11, .9)
    c.scratches(40, 1.4, .005, 0, 6.3)
    return c


def paint_cap():
    c = Canvas(5.8, 5.8, 44)
    steel(c, 1.3)
    x, y = c.s - 2.9, c.t - 2.9
    r = np.max([np.abs(x * np.cos(t) + y * np.sin(t)) for t in np.arange(4) * np.pi / 4], 0)
    area = smooth(2.05, 1.98, r)
    lines = np.maximum(np.exp(-((r - 1.72) / .09) ** 4), c.mask(lambda p: [p.line([(2.9 + 1.25 * np.sin(k), 2.9 + 1.25 * np.cos(k)), (2.9 + .42 * np.sin(k + .39), 2.9 + .42 * np.cos(k + .39)), (2.9 + 1.25 * np.sin(k + .785), 2.9 + 1.25 * np.cos(k + .785))], .15) for k in np.arange(8) * np.pi / 4]))
    inlay(c, area, lines)
    finish(c)
    bright(c, r - 2.45, .14, .9)
    return c


def paint_leather():
    c = Canvas(24, 24, 28)
    hide(c, np.array([.060, .032, .021]))
    r = np.hypot(c.s - 12, c.t - 12) / 11.8
    c.paint([.115, .070, .047], rough=.40, mask=.45 * smooth(.62, .15, r + .18 * c.clouds(4)))
    c.shade *= 1 - .55 * smooth(.86, .99, r)
    for x in (c.s - 12, c.t - 12):
        c.shade *= 1 - .40 * np.exp(-((np.abs(x) - 1.7) / .55) ** 2)
    return c


def hide(c, tone, wear=1.0):
    """Dark, oiled old leather with fine cracks."""
    cloud, fine, mid = c.clouds(4), c.noise(.09), c.specks(.35)
    crack = np.exp(-(c.noise(.55, .35) / .09) ** 2) * smooth(-.2, .7, c.noise(2))
    c.paint(tone * (1 + .28 * cloud + .10 * mid + .06 * fine)[..., None], rough=.47 + .07 * cloud, metal=0)
    c.paint(tone * 2.1 + .008, rough=.42, mask=.32 * wear * smooth(.2, 1.1, c.clouds(2) + .4 * mid))
    c.height += .006 * mid + .003 * fine - .012 * crack
    c.tint(1 - .40 * crack)
    m = c.scratches(int(c.wide * 5), 1.5, .006, 0, 6.3)
    c.paint(tone * 2.8, rough=.55, mask=.4 * m)


def paint_cord():
    c = Canvas(15.5, 1.35, 44, wrap=True)
    twist = np.sin(2 * np.pi * (c.s / .42 + c.t / 1.35))
    c.paint(np.array([.085, .050, .030]) * (1 + .15 * c.noise(.1))[..., None], rough=.62, metal=0)
    c.height += .05 * np.sqrt(np.clip(.5 + .5 * twist, 0, 1))
    c.cavities(.08, 2.2)
    c.tint(.4 + .6 * c.shade)
    return c


def paint_lining():
    c = Canvas(24, 13, 20)
    hide(c, np.array([.070, .042, .028]), .5)
    c.shade *= .75
    return c


# ---------- nose plate ----------

NOSE = np.array([(1.15, 6.75), (1.38, 6.1), (3.05, -.55), (1.45, -2.45)])
NOSE_Y, NOSE_DEEP = B + .12, .78


def inset(p, d):
    """Moves every side of a closed outline inwards."""
    n = len(p)
    area = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(n))
    out = []
    for i in range(n):
        a, b, e = p[i - 1], p[i], p[(i + 1) % n]
        u, v = (b - a) / np.linalg.norm(b - a), (e - b) / np.linalg.norm(e - b)
        s = np.sign(area)
        nu, nv = s * np.array([-u[1], u[0]]), s * np.array([-v[1], v[0]])
        out.append(b + (nu + nv) * d / (1 + nu @ nv))
    return np.array(out)


def nose():
    p = np.concatenate([NOSE, NOSE[::-1] * [-1, 1]])
    lift = lambda q, y: place(np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1))
    flat = lambda q: UV["nose"](q[:, 0] + 3.3, 7.0 - q[:, 1])
    small = inset(p, .34)
    parts = []
    close = lambda q: np.concatenate([q, q[:1]])
    rings = [(p, NOSE_Y - .35), (p, NOSE_Y + NOSE_DEEP - .34), (small, NOSE_Y + NOSE_DEEP)]
    P = np.stack([lift(close(q), y) for q, y in rings[1:]])
    parts.append(grid(P, np.stack([flat(close(q)) for q, _ in rings[1:]]), lift(close(p * .3 + [0, .7]), NOSE_Y - 1)))
    P = np.stack([lift(close(q), y) for q, y in rings[:2]])
    length = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(close(p), axis=0).T))])
    parts.append(grid(P, UV["iron"](.2 + length[None] * .6, np.array([[.3], [1.1]])), P * [0, 1, 0] + [0, 0, 2]))
    T = fill(small)
    for q, y, way in ((small, NOSE_Y + NOSE_DEEP, 1), (p, NOSE_Y - .35, -1)):
        V = lift(q, y)
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])[:, 1].sum()
        spot = flat(q) if way == 1 else UV["iron"](2 + q[:, 0] * .3, 1 + q[:, 1] * .08)
        parts.append((V, spot, T if n * way > 0 else T[:, ::-1]))
    return parts


def paint_nose():
    c = Canvas(6.6, 10.0, 48)
    steel(c, 1.35)
    p = np.concatenate([NOSE, NOSE[::-1] * [-1, 1]])
    to = lambda q: [(x + 3.3, 7.0 - y) for x, y in q]
    area = c.mask(lambda q: q.polygon(to(inset(p, .62))))
    def leaf(x, y, long, wide, lean):
        """A pointed petal drawn as an outline with a smaller one inside it."""
        d, s = np.array([np.sin(lean), -np.cos(lean)]), np.array([np.cos(lean), np.sin(lean)])
        o = np.array([x, y])
        full = [tuple(o + d * long * a + s * wide * b) for a, b in ((0, 0), (.30, .42), (.52, .5), (1, 0), (.52, -.5), (.30, -.42), (0, 0))]
        return full
    big = [leaf(3.3, 4.75, 3.15, 1.15, 0)] + [leaf(3.3 + m * .06, 5.15, 1.62, .85, m * .72) for m in (1, -1)] + [leaf(3.3 + m * .08, 5.45, 1.35, .62, m * 1.55) for m in (1, -1)]
    lines = c.mask(lambda q: [q.line(g, .20) for g in big] + [q.line([(3.3, 4.6), (3.3, 5.7)], .24), q.line([(3.3, 2.75), (3.3, 3.75)], .12)])
    # Rays that spread out below the leaf.
    rays = c.mask(lambda q: [q.polygon([(3.3 + a * .16, 6.05 + abs(a) * .12), (3.3 + a * .74 - .27, 9.4), (3.3 + a * .74 + .27, 9.4)]) for a in (-3, -2, -1, 0, 1, 2, 3)]) * area
    inlay(c, area, lines, .11)
    c.height = c.height * (1 - rays) + (blur(c.height, 12) + .06) * rays
    c.paint(SILVER * .8, rough=.32, mask=.85 * rays)
    finish(c)
    flat = np.array(to(p))
    d = np.min([segment(c, a, b) for a, b in zip(flat, np.roll(flat, -1, 0))], 0)
    c.paint(SILVER, rough=.28, mask=.55 * (1 - area) * smooth(-.8, .6, c.clouds(1.4)))
    bright(c, d - .34, .08, .9)
    bright(c, d, .06, .7)
    c.scratches(40, 1.2, .005, 0, 6.3)
    return c


# ---------- cheek guards ----------

# The front and back edge of the plate at each corner, as distance forwards and distance below the band.
BACK = np.array([(-1.0, -.5), (-1.0, 2.2), (3.4, 7.6), (6.5, 11.2), (8.3, 13.0)])
FRONT = np.array([(6.7, -.5), (6.9, 3.4), (9.3, 5.9), (11.9, 8.6), (11.8, 12.1)])


def cheek_x(y, down):
    """How far out from the middle the plate is, following the side of the face."""
    return 10.75 - .034 * np.clip(y, 0, None) ** 1.9 + .06 * np.clip(down, 0, None)


def cheek():
    parts = []
    u = np.concatenate([np.linspace(i, i + 1, n, endpoint=False) for i, n in enumerate((2, 3, 3, 2))] + [[4]])
    u = np.sort(np.concatenate([u, [.10, 3.86]]))
    line = lambda E, k: np.stack([np.interp(k, np.arange(5), E[:, i]) for i in range(2)], -1)
    F, K = line(FRONT, u), line(BACK, u)
    v = np.array([0, .045, .28, .52, .76, .955, 1])
    q = K[:, None] + (F - K)[:, None] * v[None, :, None]
    lift = np.full(q.shape[:2], .32)
    lift[:, [0, -1]] = 0
    lift[[0, -1]] = 0
    base = cheek_x(q[..., 0], q[..., 1])
    gy, gd = .001, .001
    n = np.stack([np.ones_like(base), -(cheek_x(q[..., 0] + gy, q[..., 1]) - base) / gy, (cheek_x(q[..., 0], q[..., 1] + gd) - base) / gd], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    P0 = np.stack([base, q[..., 0], -q[..., 1]], -1)
    top, under = P0 + n * lift[..., None], P0 - n * .10
    # Settles the fold so the surface stays smooth from the band down.
    flat = UV["cheek"](q[..., 0] + 1.4, q[..., 1] + .9)
    for side in (1, -1):
        m = np.array([side, 1, 1])
        parts.append(grid(place(top * m), flat, place(under * m) - [side * 1.0, 0, 0]))
        parts.append(grid(place(under * m), UV["lining"](q[..., 0] + 2, q[..., 1] * .8 + 1), place(top * m) + [side * 1.0, 0, 0]))
        loop = [(i, 0) for i in range(len(u))] + [(len(u) - 1, j) for j in range(1, 7)] + [(i, 6) for i in range(len(u) - 2, -1, -1)] + [(0, j) for j in range(5, -1, -1)]
        i, j = np.array(loop).T
        E = np.stack([top[i, j], under[i, j]], 0) * m
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E[0], axis=0), axis=1))])
        mid = np.array([side * 9.8, 5.2, -6.2])
        for a, b in ((0, len(u) - 1), (len(u) - 1, len(u) + 5), (len(u) + 5, 2 * len(u) + 4), (2 * len(u) + 4, len(loop) - 1)):
            S = E[:, a:b + 1]
            inward = np.broadcast_to(P0[len(u) // 2, 3] * m, S.shape) if b - a < 7 else np.broadcast_to((P0[:, 3] * m)[i[a:b + 1]], S.shape)
            parts.append(grid(place(S), UV["iron"](.2 + (run[a:b + 1] - run[a])[None] * .8, np.array([[.3], [.75]])), place(inward)))
    return parts


def paint_cheek():
    c = Canvas(14.8, 14.6, 44)
    steel(c, 1.15)
    to = lambda q: [(y + 1.4, d + .9) for y, d in q]
    outline = np.concatenate([BACK, FRONT[::-1]])
    # The upper panel sits just under the band and the long lower panel swings forward along the jaw.
    upper = np.array([(-.75, .15), (6.45, .15), (6.62, 3.15), (5.2, 3.75), (.6, 3.75), (-.75, 2.05)])
    lower = np.concatenate([[(1.05, 4.35), (5.6, 4.35), (6.75, 3.80)], FRONT[2:] + [[-.02, .05], [-.42, .15], [-.38, -.40]], [BACK[4] + [.05, -.42]]])
    area = c.mask(lambda p: [p.polygon(to(inset(upper, .12))), p.polygon(to(inset(lower, .30)))])
    lines = [to(np.concatenate([q, q[:1]])) for q in (inset(upper, .50),)]
    # The lower border is a stepped line that doubles back on itself.
    border = inset(lower, .72)
    second = inset(lower, 1.18)
    lines += [to(np.concatenate([q, q[:1]])) for q in (border,)]
    ties = []
    for a, b, e, f in zip(border, np.roll(border, -1, 0), second, np.roll(second, -1, 0)):
        long = np.linalg.norm(b - a)
        if long > 2.4 and (a + b)[0] / 2 > 7.8:
            # Small square hooks along the front and bottom of the border.
            u, n = (b - a) / long, (e - a) - (b - a) / long * ((e - a) @ (b - a)) / long
            for x in np.arange(.62, long - .9, 1.25):
                ties.append(to([a + u * (x + q) + n * m for q, m in ((0, 0), (0, 1), (.62, 1), (.62, .55))]))
    # A long pointed shield in the middle, holding zigzags at the top and rays at the bottom.
    axis = np.array([.64, .77])
    side = np.array([-axis[1], axis[0]])
    at = lambda l, w: np.array([4.85, 5.0]) + axis * l * 1.04 + side * w
    shield = [at(*q) for q in ((.35, 0), (1.05, -1.0), (5.2, -1.30), (6.35, -.55), (6.35, .60), (5.2, 1.22), (1.05, .95), (.35, 0))]
    zig = [[at(1.40, .50), at(1.40, -.50), at(2.05, 0), at(1.40, .50)], [at(3.35, -.66), at(2.15, -.62), at(2.85, 0), at(2.15, .58), at(3.35, .62)], [at(3.72, -.42), at(3.18, 0), at(3.72, .40)]]
    rays = [[at(3.85, 0), at(5.85, -.22), at(5.85, .24), at(3.85, 0)], [at(4.10, -.24), at(5.60, -.58), at(5.15, -.88), at(4.10, -.24)], [at(4.10, .24), at(5.60, .60), at(5.15, .84), at(4.10, .24)]]
    thin = c.mask(lambda p: [p.line(q, .21) for q in lines + ties] + [p.line(to(q), .24) for q in [shield] + zig] + [p.line(to(q), .15) for q in rays])
    fill_ = c.mask(lambda p: [p.polygon(to(q)) for q in rays])
    knots = strands(c, [(2.95 + 1.4, 1.90 + .9, 2.45, .84)], .40)
    inlay(c, area, np.maximum.reduce([thin, knots, fill_]))
    finish(c)
    c.paint(SILVER * .8, rough=.30, mask=.45 * (1 - area) * smooth(-.7, .7, c.clouds(1.6)))
    flat = np.array(to(outline))
    close = np.min([segment(c, a, b) for a, b in zip(flat, np.roll(flat, -1, 0))], 0)
    bright(c, close, .13, .95)
    c.shade *= .5 + .5 * smooth(.35, 1.2, c.t)
    c.scratches(80, 2.0, .005, 0, 6.3)
    return c


def segment(c, a, b):
    """The distance of every spot from a straight line between two points."""
    d = b - a
    k = np.clip(((c.s - a[0]) * d[0] + (c.t - a[1]) * d[1]) / (d @ d), 0, 1)
    return np.hypot(c.s - a[0] - k * d[0], c.t - a[1] - k * d[1])


def paint_iron():
    c = Canvas(18, 2, 40)
    steel(c, 1.4)
    c.scratches(60, 2, .004, 0, .5)
    finish(c, .12, 1.2)
    return c


# ---------- neck guard ----------

START, STRIPS, ROWS, DROP = np.radians(60), 5, 8, 12.0
LAME = (DROP - 1.6) / ROWS


def neck_line(phi, down):
    """The neck guard's shape: tucked under the band and flaring out over the shoulders."""
    spread = -.55 + (.35 + 1.5 * smooth(np.radians(70), np.radians(130), phi)) * (np.clip(down, 0, None) / DROP) ** 1.6
    q = ring(phi, spread)
    return np.stack([q[..., 0], q[..., 1], -down], -1)


def neck_run():
    phi = np.linspace(START, np.pi, 500)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring(phi, np.full(500, 0.0)), axis=0), axis=1))])
    return phi, run


def neck():
    fine, long = neck_run()
    run = np.linspace(0, long[-1], STRIPS * 4 + 1)
    phi = np.interp(run, long, fine)
    downs, lifts = [-1.2, 0], [0, 0]
    for r in range(ROWS):
        downs += [r * LAME + .02, (r + 1) * LAME - .02]
        lifts += [.06, .30]
    downs += [ROWS * LAME, DROP - .1, DROP]
    lifts += [.05, .05, 0]
    downs, lifts = np.array(downs), np.array(lifts)
    D, H = np.meshgrid(downs, phi, indexing="ij")
    P = neck_line(H, D)
    n = np.concatenate([ring(H, np.ones_like(H)) - ring(H), 0 * H[..., None]], -1)
    top, under = P + n * lifts[:, None, None], P - n * .28
    parts = []
    for side in (1, -1):
        m = np.array([side, 1, 1])
        parts.append(grid(place(top * m), UV["neck"](.1 + run[None], .1 + np.clip(D, 0, None)), place(top * m * [.5, .5, 1])))
        inner = under[[0, 6, 12, len(downs) - 1]]
        parts.append(grid(place(inner * m), UV["lining"](.2 + run[None] * .9, .2 + np.clip(D[[0, 6, 12, len(downs) - 1]], 0, None)), place(inner * m * [2, 2, 1])))
        S = np.stack([top[-1], under[-1]]) * m
        parts.append(grid(place(S), UV["lining"](.2 + run[None] * .9, np.array([[12.2], [12.5]])), place(S + [0, 0, 1])))
        S = np.stack([top[:, 0], under[:, 0]]) * m
        parts.append(grid(place(S), UV["lining"](np.array([[.2], [.5]]), .3 + np.clip(downs, 0, None)[None]), place(np.stack([P[:, 2], P[:, 2]]) * m)))
    return parts


def paint_neck():
    long = neck_run()[1][-1]
    c = Canvas(long + .2, DROP + .2, 40)
    hide(c, np.array([.066, .034, .021]))
    s, t = (c.s - .1) / long * STRIPS, c.t - .1
    x = s % 1 - .5
    wide = long / STRIPS
    # Overlapping leather plates with a jagged lower edge that dips in the middle.
    teeth = np.abs((x * 6) % 1 - .5) * 2
    edge = .30 * (1 - 2 * np.abs(x)) + .16 * teeth
    q = (t - edge + .24) / LAME
    row, k = np.floor(q), q % 1
    on = smooth(.46, .445, np.abs(x)) * (row >= 0) * (row < ROWS)
    shade = np.random.default_rng(5).random((ROWS + 3, STRIPS + 1))
    luck = shade[np.clip(row, 0, ROWS + 2).astype(int), np.clip(np.floor(s), 0, STRIPS).astype(int)]
    c.tint(1 + on * (.55 * luck - .15))
    c.paint([.150, .083, .050], rough=.45, mask=.40 * on * luck * smooth(-.4, .8, c.clouds(1.6)))
    c.height += on * (.05 + .10 * k)
    c.paint([.190, .115, .072], rough=.42, mask=.55 * on * smooth(.80, .97, k))
    c.shade *= 1 - .72 * on * np.exp(-(k / .16) ** 2)
    c.height -= .05 * on * np.exp(-(x / .012) ** 2)
    # Lacing down the gaps between the strips.
    gap = (np.abs(x) - .5) * wide
    lace = np.exp(-((gap + .0) / .20) ** 4) * smooth(.1, .5, np.abs(np.sin(np.pi * (t / .62 + np.sign(x) * gap * .8)))) * (t < ROWS * LAME)
    c.shade *= 1 - .6 * np.exp(-(gap / .30) ** 2) * (t < ROWS * LAME)
    c.height += .07 * lace
    c.paint([.030, .018, .013], rough=.6, mask=.9 * lace)
    # A plain strip along the bottom with a tooled line and stitches.
    hem = smooth(ROWS * LAME + .15, ROWS * LAME + .3, t)
    for d in (DROP - .30, ROWS * LAME + .48):
        c.height -= .04 * np.exp(-((t - d) / .05) ** 2) * hem
    zig = np.abs((c.s / .8) % 1 - .5) * 2
    c.height -= .035 * np.exp(-((t - ROWS * LAME - .66 - .42 * zig) / .05) ** 2) * hem
    c.cavities(.12, 1.7)
    c.tint(.35 + .65 * c.shade)
    c.shade *= .35 + .65 * smooth(0, 1.4, t)
    return c


# ---------- putting it together ----------

def shell():
    return join(band() + dome() + rib("side", 1) + rib("side", -1) + rib("front", 1) + rib("front", -1) + cap() + nose())


def guards():
    return join(cheek() + neck())


def textures():
    done = paint_all([("band", paint_band), ("cheek", paint_cheek), ("neck", paint_neck), ("leather", paint_leather), ("nose", paint_nose), ("web_side", paint_web, "side"), ("web_front", paint_web, "front"),
                      ("strip_side", paint_strip, "side"), ("strip_front", paint_strip, "front"), ("cap", paint_cap), ("cord", paint_cord), ("lining", paint_lining), ("iron", paint_iron)])
    atlas = Atlas(2048, 2048)
    # Packs the surfaces in rows, tallest first, using the free space beside shorter ones.
    corners = [(8, 8)]
    size = {n: (c.room + 12, int(round(c.tall * c.scale / QUICK)) + 12) for n, c in done.items()}
    taken = []
    for name in sorted(size, key=lambda n: -size[n][0] * size[n][1]):
        w, h = size[name]
        free = lambda x, y: x + w <= 2046 and y + h <= 2046 and all(x + w <= a or a + c <= x or y + h <= b or b + d <= y for a, b, c, d in taken)
        x, y = min((q for q in corners if free(*q)), key=lambda q: (q[1] + h, q[0]))
        taken.append((x, y, w, h))
        corners += [(x + w, y), (x, y + h), (x + w, 8), (8, y + h)] + [(x + w, b + d) for _, b, _, d in taken]
        UV[name] = atlas.place(done[name], x, y)
    os.makedirs(OUT, exist_ok=True)
    return atlas


def save_worn(name, parts):
    """The copy that goes in the game: in metres, on the head and moving with it."""
    P, uv, T = join(parts)
    T, N = normals(P, T)
    P, uv, N, T = weld_corners(P, uv, T, N)
    W = np.zeros((len(P), 28))
    W[:, 13] = 1
    np.savez_compressed(os.path.join(OUT, name + ".npz"), P=(P + CENTRE) / 100, N=N, UV=uv, T=T, W=W)


if __name__ == "__main__":
    textures().save(OUT, "ce_gomli_helm")
    export(OUT, "ce_gomli_helm", "Gomli's helmet", {"shell": shell, "guards": guards}, {"shell": 0, "guards": 0})
    save_worn("ce_gomli_helm", [shell(), guards()])
