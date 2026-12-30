"""Builds the model and textures for the red dragon katana and its scabbard. Run sculpt.py first, then: python build_red_death.py [--quick]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import katana  # noqa: E402
from forge import Atlas, Canvas, blur, export, follow, grid, join, paint_all, rng, smooth  # noqa: E402
from katana import UV, bend, finish, oval, settings, sizes, tube, width, wrap_field  # noqa: E402
from patterns import scales  # noqa: E402

FILE = "ce_red_death"
katana.BACK, katana.RIDGE = .09, .67
BACK, RIDGE = katana.BACK, katana.RIDGE
NECK = -5.5          # where the sculpted head ends, behind the mouth
CLAW_TOP, CLAW_END = .62, -3.2

K = settings(
    handle=32.0, blade=89.5, radius=190.0, lean=.155, hand=5.5,
    wide=3.45, wide_tip=3.1, thick=.38, point=5.4, groove=False, spread=.1, gloss=.20,
    grip=(1.95, 1.42), pitch=1.30, gap=1.36, cover=.30, collar=2.6, collar_metal=((.80, .53, .18), .25, 1), fancy=1,
    guard="", guard_size=7.7, guard_thick=.5, fuchi=1.0, cap=1.8, sheath=(2.10, 1.26))
K.claw = -K.handle / 2 - CLAW_END                       # where the claw's own zero sits
K.wrap_low, K.fuchi_low = K.claw + CLAW_TOP + .55, K.seat + NECK - .62
K.start, K.end = K.seat + .06, K.tip + 1.5              # the scabbard
K.mouth, K.foot = 5.6, 7.4
K.half_round = K.sheath_around / 2

GOLD, OLD_GOLD = np.array([.83, .54, .17]), np.array([.30, .155, .045])
RED, BRIGHT, NIGHT = np.array([.225, .006, .010]), np.array([.50, .026, .016]), np.array([.030, .003, .004])
SILVER = np.array([.86, .85, .83])


def sculpted(name):
    return np.load(os.path.join(HERE, "output", f"sculpt_{name}.npz"))


# ---------- drawing dragons on flat surfaces ----------

def serpent(c, path, r):
    """For every spot: how far along the body it is, how far to the side, and the body's half width there. Path runs from the neck to the tail."""
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    way = np.gradient(path, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    u, d, wide = np.zeros(c.s.shape), np.full(c.s.shape, 99.0), np.full(c.s.shape, .01)
    step = 160
    for x in range(0, c.w, step):
        box = (slice(None), slice(x, x + step))
        s, t = c.s[box], c.t[box]
        near = np.flatnonzero((path[:, 0] > s.min() - 1.6) & (path[:, 0] < s.max() + 1.6))
        if not len(near):
            continue
        best, which = np.full(s.shape, 1e9), np.zeros(s.shape, int)
        for i in near:
            q = (s - path[i, 0]) ** 2 + (t - path[i, 1]) ** 2
            less = q < best
            best = np.where(less, q, best)
            which[less] = i
        off = np.stack([s - path[which, 0], t - path[which, 1]], -1)
        side = off[..., 0] * way[which, 1] - off[..., 1] * way[which, 0]
        along = (off * way[which]).sum(-1)
        ok = np.abs(along) < .25
        u[box], d[box], wide[box] = run[which] + along, np.where(ok, side, 99), r(run[which] / run[-1])
    return u, -d, wide, run[-1]


def stamp(c, data, at, facing, size, up=1):
    """Places the side view of the sculpted head with its neck at a spot. Returns its height, material and outline."""
    low, step = data["side_low"][:2], data["side_low"][2]
    f = np.array([np.cos(facing), np.sin(facing)])
    above = np.array([f[1], -f[0]]) * up
    p = np.stack([c.s - at[0], c.t - at[1]], -1) / size
    z, x = p @ f + NECK + .15, p @ above
    a, b = (x - low[0]) / step, (z - low[1]) / step
    D, Kd = data["side_depth"], data["side_kind"]
    ok = (a > 1) & (b > 1) & (a < D.shape[0] - 2) & (b < D.shape[1] - 2)
    a, b = np.where(ok, a, 1), np.where(ok, b, 1)
    i, j = a.astype(int), b.astype(int)
    u, v = a - i, b - j
    there = (Kd != 255).astype(float)
    mix = lambda M: M[i, j] * (1 - u) * (1 - v) + M[i + 1, j] * u * (1 - v) + M[i, j + 1] * (1 - u) * v + M[i + 1, j + 1] * u * v
    solid = mix(there) * ok
    return mix(D) * ok, np.where(ok, Kd[np.round(a).astype(int), np.round(b).astype(int)], 255), solid


class Relief:
    """A raised picture: height, and which material each spot has."""

    def __init__(self, c):
        self.c, self.h, self.kind = c, np.zeros(c.s.shape), np.zeros(c.s.shape, int)

    def put(self, h, kind, where):
        up = where & (h > self.h)
        self.h = np.where(up, h, self.h)
        self.kind = np.where(up, kind, self.kind)

    def limb(self, points, thick, top, kind, base=0.0):
        """A raised tapering stroke."""
        c = self.c
        q = follow(points, 26)
        r = np.interp(np.linspace(0, 1, 26), np.linspace(0, 1, len(thick)), thick)
        m = max(thick) + .1
        x0, x1 = (np.clip([q[:, 0].min() - m, q[:, 0].max() + m], 0, c.wide) * c.scale).astype(int)
        y0, y1 = (np.clip([q[:, 1].min() - m, q[:, 1].max() + m], 0, c.tall) * c.scale).astype(int)
        box = (slice(y0, y1 + 1), slice(x0, x1 + 1))
        s, t = c.s[box], c.t[box]
        if not s.size:
            return
        best = np.zeros(s.shape)
        for i in range(25):
            a, b = q[i], q[i + 1]
            e = b - a
            k = np.clip(((s - a[0]) * e[0] + (t - a[1]) * e[1]) / (e @ e + 1e-9), 0, 1)
            w = r[i] + (r[i + 1] - r[i]) * k
            f = 1 - ((s - a[0] - k * e[0]) ** 2 + (t - a[1] - k * e[1]) ** 2) / (w * w + 1e-9)
            best = np.maximum(best, np.sqrt(np.clip(f, 0, 1)) * np.minimum(w / max(thick), 1) ** .6)
        up = best > .02
        h = base + top * best
        over = up & (h > self.h[box])
        self.h[box] = np.where(over, h, self.h[box])
        self.kind[box] = np.where(over, kind, self.kind[box])


def cloud(pen, x, y, r, line, turn, way, tails=2):
    """One curling cloud with trailing wisps. It hides whatever was drawn under it."""
    q = lambda a, l: (x + l * np.cos(a), y + l * np.sin(a))
    for i in range(tails):
        a = turn + (i - (tails - 1) / 2) * .9
        l = r * (2.3 + .5 * np.sin(i * 7 + x * 5))
        p = [(x + way * r * .5 * np.cos(a), y + r * .5 * np.sin(a)), (x + way * l * .5, y + r * .75 * np.sin(a) + r * .20), (x + way * l * .8, y + r * .9 * np.sin(a) - r * .12), (x + way * l, y + r * 1.0 * np.sin(a) + r * .10)]
        pen.stroke(follow(p, 14), line * 1.05, line * .45)
    n = 6
    lobes = [(*q(turn + 2 * np.pi * i / n, r * .60), r * (.44 + .07 * np.sin(i * 2.4 + x * 3))) for i in range(n)]
    for a, b, l in lobes:
        pen.dot(a, b, l + line * 1.3, 0)
    for a, b, l in lobes:
        pen.dot(a, b, l)
    for a, b, l in lobes:
        pen.dot(a, b, max(l - line, .01))
    for a, b, l in lobes:
        pen.dot(a, b, max(l - line, .01), 0)
    pen.dot(x, y, r * .5, 0)
    th = np.linspace(0, 2 * np.pi * 1.45, 30)
    l = r * (.66 - .60 * th / th[-1])
    pen.stroke([(x + b * np.cos(turn + 2.6 + a * way), y + b * np.sin(turn + 2.6 + a * way)) for a, b in zip(th, l)], line * .85, line * 1.1)


def scatter(low, high, room, big, small, tries, seed, avoid=None):
    """Places for clouds of mixed sizes that only just touch."""
    r = np.random.default_rng(seed)
    out = []
    for i in range(tries):
        size = big + (small - big) * (i / tries) ** .5
        x, y = r.uniform(low[0], high[0]), r.uniform(low[1], high[1])
        if avoid and avoid(x, y) < size * .7:
            continue
        if all((x - a) ** 2 + (y - b) ** 2 > (room * (size + l)) ** 2 for a, b, l, *_ in out):
            out.append((x, y, size, r.uniform(0, 6.3), r.choice([-1, 1])))
    return out


# ---------- the blade ----------

def blade_path(k):
    """The engraved dragon climbs the blade, head towards the point. Listed from neck to tail, in picture places."""
    s = np.linspace(k.blade * .735, k.collar + 4.5, 900)
    run = (s[0] - s) / 9.6
    swing = .44 * smooth(0, .35, run) * smooth(6.6, 5.2, run)
    return np.stack([s, .15 + 1.27 + swing * np.sin(2 * np.pi * run)], 1)


def paint_blade(k):
    c = Canvas(k.blade + .5, k.wide + .4, k.px)
    a, v = c.s + k.seat - .3, c.t - .15
    w = np.maximum(width(k, a), .01)
    e, q, turn = w - v, v / w, k.tip - k.point
    flat = smooth(RIDGE + .004, RIDGE - .004, q)
    brushed = .6 * c.noise(2.2, .014) + .4 * c.noise(.7, .012)
    # Folded steel stained red: dark wavy layers under the engraving, a bright red edge below the ridge.
    flow = 1.5 * c.noise(7.0, 1.1) + .8 * c.noise(2.6, .6) + .25 * c.noise(.9, .3) + .5 * c.t
    layers = .5 + .5 * np.sin(2 * np.pi * flow * 2.6)
    hair = .5 + .5 * np.sin(2 * np.pi * flow * 9)
    dark = np.array([.085, .004, .006]) * (.75 + .75 * layers + .18 * hair)[..., None]
    c.paint(dark, rough=.30 - .07 * layers, metal=1)
    glow = np.array([.36, .010, .010]) * (.86 + .22 * layers + .08 * brushed)[..., None]
    c.paint(glow, rough=k.gloss + .03 * hair, mask=1 - flat)
    wave = .43 + .13 * np.sin(2 * np.pi * a / 4.6 + .8 * np.sin(a / 5.7)) + .07 * np.sin(2 * np.pi * a / 1.9 + 1) + .03 * c.noise(.5, 9)
    wave = wave * np.clip(w / k.wide_tip, .3, 1)
    mist = smooth(-.10, .14, wave - e + .03 * c.noise(.12)) * (1 - flat)
    c.paint(np.array([.66, .085, .040]) * (1 + .06 * brushed)[..., None], rough=k.gloss + .06, mask=mist * .85)
    c.tint(1 + .45 * np.exp(-((wave - e) / .030) ** 2) * (1 - flat))
    c.paint([.86, .62, .54], rough=.18, mask=smooth(.075, .01, e) * .9)
    # The point is polished apart from the rest.
    line = np.exp(-((a - turn - .02) / .022) ** 2) * (q > RIDGE)
    c.tint(1 + .35 * line)
    c.height += .004 * smooth(-.03, .03, a - turn) * (q > RIDGE) + .0004 * brushed
    # The engraved panel, framed by a thin line.
    top, low = BACK * w + .07, RIDGE * w - .09
    begin, finish_ = k.seat + k.collar + .35, k.tip - 3.6 + 1.9 * (1 - q / RIDGE)
    room = np.minimum(np.minimum(v - top, low - v), np.minimum(a - begin, finish_ - a) * .8)
    frame = smooth(.0, .012, room) * smooth(.052, .040, room)
    panel = smooth(.085, .10, room)
    path = blade_path(k)
    apart = lambda x, y: np.sqrt(((path - [x, y]) ** 2).sum(1).min()) - .36
    spots = scatter((k.collar + .5, .45), (k.blade - 2.6, 2.45), .92, .50, .23, 5200, 4)
    art = c.mask(lambda pen: [cloud(pen, x, y, r, .054, t, f) for x, y, r, t, f in sorted(spots, key=lambda q: -apart(q[0], q[1]))])
    u, d, r, long = serpent(c, path, lambda f: .385 * (1 - f) ** .5 + .015)
    data = sculpted("head")
    d = -d
    size = .205
    at = path[0] - [.22, 0]
    face, kinds, solid = stamp(c, data, at, 0.0, size)
    # The dragon hides the clouds behind it.
    fin = .19 * (1 - ((u / .46) % 1)) ** .8 * smooth(.99, .85, u / long) + .02
    reach = np.where(d < 0, -d - r - fin, d - r)
    near = blur(np.maximum(solid, 0), .05 * c.scale)
    art *= .82 * smooth(.09, .13, reach) * smooth(.16, .03, near)
    on = (np.abs(d) < r)
    lines = smooth(.045, .030, np.abs(np.abs(d) - r + .012))
    belly = r * .42
    lines = np.maximum(lines, smooth(.030, .018, np.abs(d - belly)) * on)
    ribs = smooth(.34, .44, np.abs(((u + .25 * d) / .23) % 1 - .5)) * (d > belly) * on
    h = scales(d + .1, -u, .235, .25)
    gx, gy = np.gradient(h, axis=1) * c.scale, np.gradient(h, axis=0) * c.scale
    rim = smooth(6.5, 13.0, np.hypot(gx, gy)) * on * (d < belly - .02) * smooth(.10, .16, r)
    teeth = (d < -r) & (-d < r + fin)
    # The body is lightly frosted so it stands out from the clouds.
    lines = np.maximum.reduce([lines, ribs * .9, rim, teeth * 1.0, on * (.40 + .25 * smooth(0, 1, h) * (d < belly))])
    # Head: silver planes with dark lines where one shape meets the next.
    fine = blur(face, 1.0)
    edge = np.hypot(np.gradient(fine, axis=1), np.gradient(fine, axis=0)) * c.scale * size
    tone = smooth(1.15, .25, edge) * smooth(.45, .75, solid)
    tone = np.where(kinds == 3, 0, tone)
    lines = np.where(solid > .3, tone, lines)
    art = np.maximum(art, lines)
    # Small clawed feet.
    feet = Relief(c)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for at_u, side in ((5.0, 1), (12.2, -1), (31.0, 1), (38.0, -1)):
        i = np.searchsorted(run, at_u)
        p = path[i]
        go = np.array([.55, side * .62])
        feet.limb([p + [0, side * .2], p + go * [.5, .9], p + go * [1.25, .95]], (.17, .12, .08), 1, 1)
        for z in (-.5, 0, .5):
            feet.limb([p + go * [1.25, .95], p + go * [1.25, .95] + [.20, z * .30], p + go * [1.25, .95] + [.36, z * .42 + side * .05]], (.055, .045, .01), 1, 1)
    foot = smooth(.05, .30, feet.h)
    art = np.where((foot > .02) & (np.abs(d) > r) & (solid < .3), np.maximum(foot * .95, 0), art)
    art = art * panel
    art = np.maximum(art, frame)
    wear = 1 - .16 * smooth(.5, 1.2, c.noise(1.1))
    c.paint(SILVER * (.92 + .10 * brushed)[..., None], rough=.27, metal=1, mask=np.clip(art * wear, 0, 1))
    c.height -= .0060 * blur(np.clip(art, 0, 1), 1)
    shadow = np.clip(blur(art, .03 * c.scale) - art, 0, 1)
    c.shade *= 1 - .55 * shadow
    # Ridge and spine catch the light.
    c.tint(1 + .55 * np.exp(-((q - RIDGE) * w / .020) ** 2))
    c.tint(1 + .25 * np.exp(-((q - BACK) * w / .020) ** 2))
    marks = c.scratches(40, 2.2, .0004, 0, .5)
    c.rough += .04 * marks
    c.shade *= 1 - .5 * smooth(k.seat + k.collar + .5, k.seat + k.collar, a)
    return c


# ---------- the scabbard ----------

def sheath_path(k):
    """The dragon on the scabbard runs from near the mouth to the foot."""
    s0, s1 = k.mouth + 6.0, k.end - k.start - k.foot - 4.2
    s = np.linspace(s0, s1, 1500)
    run = (s - s0) / 13.6
    swing = 1.12 * smooth(-.05, .55, run) * smooth(4.98, 4.0, run)
    return np.stack([s, 2.78 + .18 * smooth(.4, 0, run) + swing * np.sin(2 * np.pi * run - .15)], 1)


def paint_sheath(k):
    c = Canvas(k.end - k.start, k.half_round + .2, k.sheath_px)
    s, t = c.s, c.t - .1
    path = sheath_path(k)
    # Black lacquer over grained leather, with clouds pressed into it.
    pebble = np.clip(c.specks(.075), -1, 1) * .6 + np.clip(c.specks(.13), -1, 1) * .5
    c.paint(np.array([.014, .012, .013]) * (1 + .20 * c.clouds(4))[..., None], rough=.42 + .05 * c.clouds(2), metal=.0)
    c.height += .0045 * pebble
    apart = lambda x, y: np.sqrt(((path - [x, y]) ** 2).sum(1).min()) - .7
    spots = scatter((k.mouth - .5, .1), (c.wide - k.foot + .5, k.half_round), .95, .92, .42, 4200, 9)
    ink = c.mask(lambda pen: [cloud(pen, x, y, r, .115, a, f) for x, y, r, a, f in sorted(spots, key=lambda q: -apart(q[0], q[1]))])
    soft_ink = blur(ink, .022 * c.scale)
    # The dragon.
    u, d, r, long = serpent(c, path, lambda f: .82 * np.clip(1 - f, 0, 1) ** .55 + .02)
    R = Relief(c)
    f = u / long
    dome = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
    belly = d > .40 * r
    h = scales(d * 1.05, -u, .34, .36)
    slab = 1 - ((u + .30 * d) / .36) % 1
    body = (.05 + .30 * dome) * (r / .86) ** .8 + np.where(belly, .045 * slab, .062 * h) * smooth(.06, .25, r)
    fin = (.46 * (1 - ((u - .55 * (-d - r)) / .62) % 1) ** .75) * smooth(.97, .85, f) + .02
    out = np.clip((-d - r) / fin, 0, 1)
    R.put(.15 * (1 - .75 * out) * (r / .86) ** .5 + .03 * np.sin(u * 20) * (1 - out), 2, (d < -r * .92) & (-d < r + fin))
    R.put(body, 1, np.abs(d) < r)
    R.kind = np.where((R.kind == 1) & belly, 4, R.kind)
    for turn, side, big in ((.86, 1, 1.0), (1.36, -1, .95), (2.86, 1, .95), (3.36, -1, .88)):
        i = np.searchsorted((path[:, 0] - path[0, 0]) / 13.6, turn)
        # Each leg starts on the body and reaches forward into the open space beside it.
        p, g = path[i], big
        P = lambda x, y: (p[0] - x * g, p[1] + side * y * g)
        R.limb([P(-.3, .1), P(.35, .75), P(.10, 1.45)], (.52 * g, .46 * g, .30 * g), .33, 1)
        R.limb([P(.10, 1.40), P(.75, 1.72), P(1.45, 1.55)], (.29 * g, .22 * g, .24 * g), .30, 1)
        for j, (x, y) in enumerate(((1.15, -.42), (1.30, .02), (1.10, .44), (-.55, .50))):
            a, b, e = P(1.45, 1.55), P(1.45 + x * .55, 1.55 + y * 1.0), P(1.45 + x * .92, 1.55 + y * 1.15)
            R.limb([a, b, e], (.17 * g, .15 * g, .13 * g), .27, 1)
            R.limb([e, P(1.45 + x * 1.30, 1.55 + y * 1.10 + .05), P(1.45 + x * 1.62, 1.55 + y * .85 + .16)], (.12 * g, .08 * g, .012), .24, 2)
        # Flames stream back from the shoulder.
        for x, y, l in ((-.7, .55, 2.3), (-.5, .95, 2.0), (-.2, 1.30, 1.6)):
            R.limb([P(x + .5, y - .1), P(x - l * .4, y + .32), P(x - l * .72, y + .05), P(x - l, y + .34)], (.20 * g, .17 * g, .10 * g, .012), .19, 2)
    # Flames at the end of the tail.
    e = path[-1]
    for y, l in ((-1.05, 1.9), (-.55, 2.7), (0, 3.2), (.55, 2.7), (1.05, 1.9)):
        R.limb([e + [-.8, 0], e + [l * .35, y * .75], e + [l * .7, y * .85 + .12], e + [l, y * 1.5]], (.16, .24, .15, .012), .20, 2)
    size = .43
    face, kinds, solid = stamp(c, sculpted("head"), path[0], np.pi, size, -1)
    on = solid > .5
    tall = .06 + face * size * .42
    R.h = np.where(on, tall, R.h)
    R.kind = np.where(on, np.select([kinds == 0, kinds == 1, kinds == 2, kinds == 3, kinds == 4], [1, 2, 3, 5, 6], 1), R.kind)
    solid_all = (R.h > .001).astype(float)
    halo = blur(solid_all, .07 * c.scale)
    clear = smooth(.22, .02, halo)
    raised = soft_ink * clear
    c.height += .044 * raised
    c.rough -= .20 * raised
    c.tint(1 + 1.6 * raised)
    c.height = c.height * (1 - solid_all) + R.h * solid_all
    clean = blur(R.h, .012 * c.scale)
    peak = np.clip((clean - blur(clean, .07 * c.scale)) * 26, -1, 1)
    grime = np.clip(.45 + peak * .9, 0, 1)
    red = NIGHT + (RED - NIGHT) * smooth(.05, .55, grime)[..., None] + (BRIGHT - RED) * smooth(.62, 1.0, grime)[..., None]
    for kind_, colour, rough, metal in ((1, red, .24, .75), (4, red * [.62, .6, .6], .30, .75), (2, OLD_GOLD + (GOLD - OLD_GOLD) * smooth(.15, .75, grime)[..., None], .27, 1),
                                       (3, np.array([.74, .66, .50]), .35, 0), (5, np.array([1.0, .52, .06]), .15, .6), (6, np.array([.02, .003, .003]), .5, 0)):
        c.paint(colour, rough=rough, metal=metal, mask=blur((R.kind == kind_).astype(float) * (solid_all > 0), 1))
    c.shade *= 1 - .60 * np.clip(halo * 1.6, 0, 1) * (1 - solid_all)
    c.cavities(.10, 1.5)
    marks = c.scratches(70, 1.6, .0014, 0, 1.2)
    c.rough += .05 * marks
    c.shade *= .55 + .45 * smooth(k.mouth - .1, k.mouth + .35, s) * smooth(c.wide - k.foot + .1, c.wide - k.foot - .35, s)
    c.push = blur(R.h, .10 * c.scale)
    return c


def fret(x, y, unit):
    """A square key pattern seven units tall. Returns 1 on the line."""
    rows = ["11111111", "1......1", "1.1111.1", "1.1..1.1", "1.11.1.1", "1....1.1", "111111.1"]
    grid_ = np.array([[ch == "1" for ch in r] for r in rows], float)
    i, j = np.floor(y / unit).astype(int), np.floor(x / unit).astype(int) % 8
    return np.where((i >= 0) & (i < 7), grid_[np.clip(i, 0, 6), j], 0.0)


def gold(c, stand, rough=.26):
    """Old gold: bright where it is rubbed, brown in the hollows."""
    cloud_ = c.clouds(1.6)
    peak = np.clip((c.height - blur(c.height, .06 * c.scale)) * 34, -1, 1)
    k = np.clip(.62 + .5 * peak + .10 * cloud_, 0, 1)[..., None]
    c.paint(OLD_GOLD + (GOLD - OLD_GOLD) * k, rough=rough + .06 * cloud_ + .14 * (1 - k[..., 0]), metal=1, mask=stand)


def paint_fitting(k, kind):
    """The carved ends of the scabbard: red scrollwork over black, with gold borders and a band of beads."""
    long = k.mouth if kind == "mouth" else k.foot
    c = Canvas(long + 1.6, k.half_round + .2, k.fit_px)
    s, t = c.s, c.t - .1
    x = s if kind == "mouth" else long - s          # distance from the outer end
    if kind == "foot":
        x = np.abs(x)
    c.paint(np.array([.012, .008, .009]), rough=.38, metal=.2)
    inner = long - .34
    lip, band = .34, 1.36
    field = smooth(band + .22, band + .28, x) * smooth(inner - .10, inner - .16, x)
    spots = scatter((0, 0), (c.wide, k.half_round), .86, .92 if kind == "mouth" else 1.0, .40, 1500, 21 if kind == "mouth" else 22)
    ink = c.mask(lambda pen: [cloud(pen, a, b, r, .19, q, f, 3) for a, b, r, q, f in spots])
    carve = blur(ink, .030 * c.scale) * field
    c.height += .085 * np.sqrt(np.clip(carve, 0, 1))
    bead_zone = smooth(lip + .02, lip + .05, x) * smooth(band - .02, band - .05, x)
    # Beads packed like fish skin.
    size = .235
    row = np.floor(t / (size * .87))
    bx, by = (x / size + .5 * (row % 2)) % 1 - .5, (t / (size * .87)) % 1 - .5
    bead = np.sqrt(np.clip(1 - (bx ** 2 + by ** 2) / .21, 0, 1)) * bead_zone
    c.height += .070 * bead
    peak = np.clip((c.height - blur(c.height, .07 * c.scale)) * 22, -1, 1)
    grime = np.clip(.5 + .8 * peak, 0, 1)
    red = NIGHT + (RED * 1.05 - NIGHT) * smooth(.15, .60, grime)[..., None] + (BRIGHT - RED) * smooth(.70, 1.0, grime)[..., None]
    c.paint(red, rough=.19, metal=.72, mask=np.maximum(smooth(.25, .6, carve), smooth(.1, .4, bead)))
    rim = np.maximum.reduce([smooth(lip, lip - .04, x), smooth(.15, .11, np.abs(x - band - .10)), smooth(inner - .04, inner, x)])
    c.height = c.height * (1 - rim) + rim * (.085 + .010 * np.sin(2 * np.pi * t / .16) * smooth(.06, .02, np.abs(x - band - .10)))
    gold(c, rim)
    c.cavities(.09, 1.7)
    c.scratches(26, .8, .0022, 0, 6.3)
    return c


def shell(rows, name, k, sides=32, shift=None):
    """A length of scabbard whose front and back share one picture. Rows are place, two half widths and place in the picture."""
    ring, around = oval(*k.sheath, sides)
    fold = np.minimum(np.linspace(0, 1, sides + 1), np.linspace(1, 0, sides + 1)) * around + .1
    rows = np.asarray(rows, float)
    P = np.stack([ring[None, :, 0] * rows[:, 1:2], ring[None, :, 1] * rows[:, 2:3], np.broadcast_to(rows[:, :1], (len(rows), sides + 1))], -1)
    spots = UV[name](rows[:, 3:4], fold[None])
    if shift is not None:
        way = P * [1 / k.sheath[0] ** 2, 1 / k.sheath[1] ** 2, 0]
        way /= np.linalg.norm(way, axis=2, keepdims=True)
        P = P + way * shift(rows[:, 3:4], fold[None])[..., None]
    P[..., 2] += slant(k, P)
    middle = P.mean(1, keepdims=True) * [0, 0, 1]
    return grid(P, spots, middle)


def slant(k, P):
    """The foot is cut at an angle: the back runs on and the edge side is shorter."""
    x = P[..., 0] / k.sheath[0]
    return smooth(k.end - 5.2, k.end - .4, P[..., 2]) * (1.35 * x - .35 * np.clip(-x, 0, 1) ** 2)


def scabbard(k, height):
    rx, ry = k.sheath
    long = k.end - k.start
    parts = []
    body = np.linspace(k.mouth - .1, long - k.foot + .1, 128)

    def lift(s, t):
        c = height
        i = np.clip((np.broadcast_to(t, np.broadcast(s, t).shape) * c.scale).astype(int), 0, c.h - 1)
        j = np.clip((np.broadcast_to(s, i.shape) * c.scale).astype(int), 0, c.w - 1)
        return c.push[i, j] * .85
    thin = lambda s: 1 - .07 * np.clip(s / long, 0, 1)
    cut = np.abs(body - long / 2).argmin()
    for name, some in (("sheath_a", body[:cut + 1]), ("sheath_b", body[cut:])):
        parts.append(shell([(k.start + s, rx * thin(s), ry * thin(s), s) for s in some], name, k, 40, lift))
    g = .11
    m = k.mouth
    parts.append(shell([(k.start, rx + .02, ry + .02, .0), (k.start + .05, rx + g, ry + g, .05), (k.start + .34, rx + g, ry + g, .34), (k.start + 1.4, rx + g, ry + g, 1.4), (k.start + m * .7, rx + g, ry + g, m * .7),
                        (k.start + m - .04, rx + g, ry + g, m - .04), (k.start + m, rx * thin(m) - .02, ry * thin(m) - .02, m + .14)], "mouth", k))
    base, w = k.end - k.foot, thin(long)
    rows = [(base, rx * w - .02, ry * w - .02, 0), (base + .03, rx * w + g, ry * w + g, .04)]
    rows += [(base + s, rx * w + g, ry * w + g, s) for s in (.34, 1.5, 2.8, 3.8, 4.6, 5.3, 5.9, 6.4, 6.8)]
    for s, cut, on in ((7.05, .03, 7.05), (7.22, .10, 7.22), (7.33, .21, 7.36), (7.38, .36, 7.52), (7.40, .70, 7.86), (7.40, 1.20, 8.36)):
        rows.append((base + s, max(rx * w + g - cut, .02), max(ry * w + g - cut, .02), on))
    rows.append((base + 7.40, .02, .005, 8.6))
    parts.append(shell(rows, "foot", k))
    # The slot the blade goes into.
    inner = (k.wide / 2 + .14, .50)
    parts.append(tube([(k.start, inner[0], inner[1], 0), (k.start, rx + .03, ry + .03, 0)], "dark", .8, k.sheath, 32, .05))
    P, spots, T = tube([(k.start, inner[0], inner[1], 0), (k.start + 4, inner[0], inner[1], 0), (k.start + 4, .02, .02, 0)], "dark", .8, k.sheath, 32, .05)
    parts.append((P, np.clip(spots, 0, 1), T[:, ::-1]))
    return finish(k, parts, sum(sizes(k)) / 2)


# ---------- the handle ----------

def paint_grip(k):
    """Black silk crossed over red dragon scales, with a gold ornament under the wrap on each side."""
    c = Canvas(k.fuchi_low - k.wrap_low + .3, k.around, k.grip_px, wrap=True)
    a = c.s + k.wrap_low - .1
    f = wrap_field(k, a, c.t)
    h, u, d = f["height"], f["u"], f["d"]
    n = 28
    skin = scales(c.t, a, k.around / n * .92, k.around / n)
    c.height += .055 * skin
    peak = np.clip((c.height - blur(c.height, .05 * c.scale, True)) * 40, -1, 1)
    tone = np.clip(.5 + .7 * peak, 0, 1)
    c.paint(NIGHT + (RED * 1.25 - NIGHT) * smooth(.1, .6, tone)[..., None] + (BRIGHT - RED) * smooth(.75, 1, tone)[..., None], rough=.22, metal=.7)
    for face, at in ((.25, k.wrap_low + k.pitch * 4.5), (.75, k.fuchi_low - k.pitch * 4.5)):
        # A small coiled dragon in gold.
        p, r = a - at, c.t - face * k.around
        coil = np.abs(r - .20 * np.sin(p * 3.4)) - (.17 - .05 * np.abs(p) / 2)
        body = smooth(.02, -.12, coil) * smooth(1.95, 1.70, np.abs(p))
        head_ = smooth(1.0, .6, np.hypot((p - 1.75) / .42, (r + .06) / .30))
        fins = smooth(.02, -.04, coil - .13 * (np.abs(np.sin(p * 9)))) * smooth(1.8, 1.5, np.abs(p))
        m = np.maximum.reduce([body, head_, fins])
        c.height = c.height * (1 - m) + (.05 + .085 * np.sqrt(np.maximum(body, head_)) + .012 * np.sin(p * 26 + 5 * np.abs(r))) * m
        gold(c, m, .24)
    on = 1 - f["bare"]
    lane = d * 2
    tilt = np.abs((lane % 1) - .5) * 2
    stitch = .5 + .5 * np.cos(2 * np.pi * (u * f["way"] / .12 + tilt * .8))
    seam = np.exp(-(((lane + .5) % 1 - .5) / .16) ** 2)
    fold = np.sqrt(np.clip(1 - np.abs(d) ** 3, 0, 1))
    c.height = c.height * (1 - on) + on * (h + .018 * stitch - .014 * seam)
    tone = .70 + .34 * stitch - .20 * seam + .09 * c.noise(.9)
    c.paint(np.array([.013, .010, .011]) * (tone * (.55 + .45 * fold))[..., None], rough=.60 + .08 * stitch, metal=0, mask=on)
    worn = smooth(.4, 1.3, c.clouds(2.2)) * smooth(.13, .17, h)
    c.paint(np.array([.038, .029, .028]), rough=.70, mask=on * worn * .4)
    c.shade *= 1 - .50 * smooth(.0, .5, blur(on, .10 * c.scale, True)) * f["bare"]
    c.shade *= 1 - .45 * smooth(.80, 1.0, np.abs(d)) * on
    c.cavities(.09, 1.4)
    c.shade *= .5 + .5 * smooth(0, .3, c.s) * smooth(c.wide, c.wide - .3, c.s)
    return c


def paint_band(k):
    """The gold collars at both ends of the grip, with a square key pattern."""
    around = 11.2
    c = Canvas(1.9, around, 95, wrap=True)
    unit = around / (8 * 16)
    line = fret(c.t, c.s - .95 + 3.5 * unit, unit)
    c.height += .035 * blur(line, .010 * c.scale, True)
    c.height += .035 * smooth(.36, .40, np.abs(c.s - .95)) * smooth(.50, .46, np.abs(c.s - .95))
    gold(c, 1.0)
    c.paint(np.array([.045, .006, .006]), rough=.45, metal=.4, mask=(1 - smooth(.3, .7, blur(line, 1, True))) * smooth(.37, .35, np.abs(c.s - .95)) * .85)
    c.cavities(.06, 1.8)
    return c


def paint_collar(k):
    """The gold sleeve at the foot of the blade."""
    c = Canvas(k.collar + .6, k.wide + .5, 95)
    x, t = c.s, c.t - .1
    mid = k.wide / 2 + .05
    field = smooth(.20, .24, x) * smooth(k.collar - .16, k.collar - .20, x)
    ink = c.mask(lambda pen: [cloud(pen, a, b, r, .085, q, f) for a, b, r, q, f in scatter((.2, .1), (k.collar, k.wide), .9, .62, .34, 500, 5)])
    c.height += .030 * np.sqrt(np.clip(blur(ink, .02 * c.scale), 0, 1)) * field + .02 * (1 - field)
    gold(c, 1.0, .24)
    c.cavities(.06, 2.0)
    return c


def paint_dark(k):
    c = Canvas(1, 1, 60)
    c.paint([.006, .003, .003], rough=.85, metal=0)
    c.shade *= .4
    return c


def paint_sculpt(k, name):
    """Colours for the sculpted head and claw, from the shadows and raised spots read off the clay."""
    q = sculpted(name)
    side = int(q["side"])
    c = Canvas(side, side, 1)
    every = max(1, round(side / c.w))
    pick = lambda n: np.asarray(q[n], float)[every // 2::every, every // 2::every][:c.h, :c.w]
    open_, proud, kinds, spot = pick("open"), pick("proud"), pick("kinds"), pick("spot")
    c.lean = pick("normal")
    c.lean[~pick("used").astype(bool)] = [0, 0, 1]
    x, y, z = np.moveaxis(spot, -1, 0)
    grain = c.noise(6) * .5 + c.noise(14) * .5
    lit = np.clip(open_, 0, 1)
    # Black sits in the hollows, red on the flats and bright red where hands rub it.
    k0 = smooth(.22, .72, lit + .35 * proud)
    red = NIGHT * .6 + (RED - NIGHT * .6) * k0[..., None]
    high = smooth(.0, .32, proud + .06 * grain) * smooth(.45, .8, lit)
    red = red + (BRIGHT - RED) * (high * .85)[..., None]
    total = kinds.sum(-1, keepdims=True) + 1e-9
    kinds = kinds / total
    c.paint(red, rough=.21 + .10 * (1 - k0) + .02 * grain, metal=.72)
    g = np.clip(.15 + .75 * lit + .7 * proud + .08 * grain, 0, 1)
    metal_gold = OLD_GOLD * .75 + (GOLD - OLD_GOLD * .75) * smooth(.2, .85, g)[..., None]
    if name == "head":
        # Horns darken towards the root.
        root = smooth(3.0, 4.6, x - .15 * z) * (x > 3)
        metal_gold = np.where((x > 3)[..., None], metal_gold * (.45 + .55 * root[..., None]), metal_gold)
    c.paint(metal_gold, rough=.27 + .10 * (1 - g), metal=1, mask=kinds[..., 1])
    c.paint(np.array([.78, .70, .55]) * (.35 + .65 * smooth(.2, .8, lit))[..., None], rough=.28, metal=0, mask=kinds[..., 2])
    if name == "head":
        far = np.hypot(x - 2.62, z - .55)
        iris = np.array([1.0, .56, .05]) * smooth(.46, .12, far)[..., None] + np.array([.75, .08, .01]) * smooth(.10, .40, far)[..., None]
        pupil = smooth(.085, .055, np.abs(z - .60) + .13 * np.abs(x - 2.62) ** 1.5)
        c.paint(iris * (1 - pupil)[..., None] + .004, rough=.08, metal=.35, mask=kinds[..., 3])
    c.paint(np.array([.055, .006, .007]) * (.4 + .6 * lit)[..., None], rough=.42, metal=.2, mask=kinds[..., 4])
    if name == "claw":
        # The jewel looks lit from within.
        swirl = c.noise(60) * .5 + c.noise(25) * .3
        deep = smooth(-3.2, -.9, z + .35 * swirl)
        c.paint(np.array([.95, .035, .030]) * (1 - deep)[..., None] + np.array([.22, .002, .010]) * deep[..., None], rough=.05, metal=.25, mask=kinds[..., 5])
    c.shade = np.clip(.12 + 1.0 * lit, 0, 1)
    c.shade = c.shade * (1 - kinds[..., 5]) + kinds[..., 5] * (.5 + .5 * lit)
    return c


def sculpt_part(name, at):
    """The light sculpted model and its mirrored other half."""
    q = sculpted(name)
    P, T, uv = q["P"], q["T"], q["uv"]
    side = float(q["side"])
    spots = UV[name](uv[..., 0].ravel() * side, uv[..., 1].ravel() * side)
    P = P[T.ravel()] + [0, 0, at]
    n = len(P)
    T = np.arange(n).reshape(-1, 3)
    return np.concatenate([P, P * [1, -1, 1]]), np.concatenate([spots, spots]), np.concatenate([T, T[:, ::-1] + n])


def handle(k):
    rx, ry = k.grip
    head, claw = sculpt_part("head", k.seat), sculpt_part("claw", k.claw)
    rows = np.linspace(k.wrap_low - .1, k.fuchi_low + .1, int(round((k.fuchi_low - k.wrap_low) / k.pitch)) * 2 + 1)
    sides = 24
    t = np.linspace(0, 1, sides + 1) * k.around
    lift = wrap_field(k, np.broadcast_to(rows[:, None], (len(rows), sides + 1)), np.broadcast_to(t[None], (len(rows), sides + 1)))["height"] * .75
    f = (rows - rows[0]) / (rows[-1] - rows[0])
    waist = 1 + .055 * (2 * f - 1) ** 2 - .02
    parts = [head, claw, tube(np.stack([rows, rx * waist, ry * waist, rows * 0], 1), "wrap", k.around, k.grip, sides, 0, lift)]
    for low, high in ((k.claw + CLAW_TOP - .14, k.wrap_low + .12), (k.fuchi_low - .12, k.seat + NECK + .14)):
        X, Y, m = 2.30, 1.76, (low + high) / 2
        n = (high - low) / 2
        parts.append(tube([(low, X - .5, Y - .5, 0), (low, X - .10, Y - .10, 0), (low + .10, X, Y, 0), (high - .10, X, Y, 0), (high, X - .10, Y - .10, 0), (high, X - .5, Y - .5, 0)], "band", 11.2, k.grip, 32, .95 - n - .54))
    P, uv, T = finish(k, parts)
    round_ = np.zeros(len(P), bool)
    round_[:len(head[0]) + len(claw[0])] = True
    return P, uv, T, round_


# ---------- everything together ----------

def main():
    k = K
    k.half = k.seat + k.blade / 2
    k.px, k.sheath_px, k.grip_px, k.fit_px = min(4000 / (k.blade / 2 + 1.5), 92), 4070 / ((k.end - k.start) / 2 + 1), 76, 92
    done = paint_all([("sheath", paint_sheath, k), ("blade", paint_blade, k), ("wrap", paint_grip, k), ("head", paint_sculpt, k, "head"), ("mouth", paint_fitting, k, "mouth"), ("foot", paint_fitting, k, "foot"),
                      ("claw", paint_sculpt, k, "claw"), ("band", paint_band, k), ("collar", paint_collar, k), ("dark", paint_dark, k)], 5)
    atlas = Atlas(4096, 4096)
    mid, tall = k.blade / 2 + .3, done["blade"].tall * k.px
    UV["blade_a"] = atlas.place(done["blade"], 8, 8, 0, mid + 1)
    UV["blade_b"] = atlas.place(done["blade"], 8, 20 + tall, mid - 1)
    y = 34 + 2 * tall
    s, tall = done["sheath"], done["sheath"].tall * k.sheath_px
    cut = s.wide / 2
    UV["sheath_a"], UV["sheath_b"] = atlas.place(s, 8, y, 0, cut + 1), atlas.place(s, 8, y + tall + 12, cut - 1)
    y += 2 * tall + 26
    UV["head"] = atlas.place(done["head"], 8, y)
    x = 8 + done["head"].room + 14
    UV["wrap"] = atlas.place(done["wrap"], x, y)
    UV["band"] = atlas.place(done["band"], x + done["wrap"].room + 14, y)
    y += done["wrap"].tall * k.grip_px + 14
    UV["mouth"] = atlas.place(done["mouth"], x, y)
    UV["foot"] = atlas.place(done["foot"], x + done["mouth"].room + 14, y)
    y += done["foot"].tall * k.fit_px + 14
    UV["claw"] = atlas.place(done["claw"], x, y)
    UV["collar"] = atlas.place(done["collar"], x + done["claw"].room + 14, y)
    UV["dark"] = atlas.place(done["dark"], x + done["claw"].room + 340, y)
    folder = os.path.join(HERE, "output")
    atlas.save(folder, FILE)
    low, high = sizes(k)
    place = {"handle": 0.0, "blade": (low + high) / 2, "scabbard": (low + high) / 2}
    export(folder, FILE, "Red Death", {"handle": lambda: handle(k), "blade": lambda: katana.blade(k), "scabbard": lambda: scabbard(k, s)}, place)
    print(f"handle piece length {2 * low:.1f}, blade piece length {high - low:.1f}, reach from the middle of the handle {high:.1f}")


if __name__ == "__main__":
    main()
