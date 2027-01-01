"""Builds Hartsong, a yew bow with antler tips, and its pictures. X points at the archer, Z is up. Run: python build_hartsong.py [--quick]"""
import importlib.util
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, blur, export, follow, grid, join, normals, paint_all, smooth, through, weld_corners  # noqa: E402

FILE = "ce_hartsong"
OUT = os.path.join(HERE, "output")
UV = {}

# The upper half of the bow: place towards the archer and height.
LINE = np.array([(0, -7), (0, 0), (.1, 6), (1.0, 12), (3.6, 19), (7.6, 26), (12.0, 33), (16.0, 40), (18.6, 46.5), (19.2, 52), (17.9, 57), (15.2, 61.2), (11.6, 64.2)], float)
PATH = follow(LINE, 700)
PATH = np.concatenate([[[0, 0]], PATH[PATH[:, 1] > .05]])
RUN = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(PATH, axis=0), axis=1))])
at_height = lambda z: float(np.interp(z, PATH[:np.argmax(PATH[:, 1]) + 1, 1], RUN[:np.argmax(PATH[:, 1]) + 1]))
GRIP, BAND, JOIN, END = at_height(6.6), at_height(8.3), at_height(43.5), RUN[-1]
NOCK = at_height(53.0)
# Along the bow: thickness towards the archer and half width.
DEEP = lambda s: through(s, [0, 4, GRIP, BAND, 14, 24, 36, JOIN, NOCK, END - 5, END - 1, END], [1.66, 1.78, 1.62, 1.66, 1.58, 1.24, .98, .90, .86, .66, .36, .04])
WIDE = lambda s: through(s, [0, 4, GRIP, BAND, 14, 24, 36, JOIN, NOCK, END - 5, END - 1, END], [1.28, 1.36, 1.25, 1.35, 1.95, 1.85, 1.50, 1.12, .82, .58, .30, .04])
LIMB, ROUND = JOIN - BAND, 9.6     # size of the painted limb
HORN, HROUND = END - JOIN, 5.6
GROUND = 9.8

YEW, SAP = np.array([.115, .038, .016]), np.array([.47, .29, .135])
HORN_PALE, HORN_DARK = np.array([.56, .47, .34]), np.array([.19, .115, .060])
COPPER, GREEN = np.array([.60, .245, .115]), np.array([.022, .070, .030])


def groove(d, w):
    return np.exp(-(d / w) ** 2)


# ---------- shapes ----------

def spot(s):
    """Middle of the bow at a distance along it, its direction and the way that faces the archer."""
    s = np.asarray(s, float)
    at = lambda q: np.stack([np.interp(q, RUN, PATH[:, 0]), 0 * q, np.interp(q, RUN, PATH[:, 1])], -1)
    d = at(np.minimum(s + .15, END)) - at(np.maximum(s - .15, 0))
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return at(s), d, np.stack([d[..., 2], 0 * s, -d[..., 0]], -1)


def rings(mid, toward, side, deep, wide, sides, power=1.0):
    """Ovals round a line. They start on the side that faces the archer."""
    q = np.linspace(0, 2 * np.pi, sides + 1)
    c, n = np.cos(q), np.sin(q)
    c, n = np.sign(c) * np.abs(c) ** power, np.sign(n) * np.abs(n) ** power
    return mid[:, None] + toward[:, None] * (deep[:, None] * c)[..., None] + side * (wide[:, None] * n)[..., None], q / (2 * np.pi)


def bow_part(s, name, along, tall, sides, grow=0.0, power=1.0):
    s = np.asarray(s, float)
    mid, _, toward = spot(s)
    P, t = rings(mid, toward, np.array([0, 1.0, 0]), DEEP(s) + grow, WIDE(s) + grow, sides, power)
    return grid(P, UV[name](np.asarray(along, float)[:, None], t[None] * tall), mid[:, None])


def band(a, b, sides, proud=.20, x=0.0):
    """A copper band with a rounded edge and a raised middle line."""
    m = (a + b) / 2
    s = np.array([a, a, a + .12, m - .22, m - .12, m + .12, m + .22, b - .12, b, b])
    g = np.array([-.10, .5, .9, .9, 1.35, 1.35, .9, .9, .5, -.10]) * proud
    return bow_part(s, "copper", .2 + x + (s - a), 8.6, sides, g)


def horn_branch(start, points, thick, sides, steps, name="tine"):
    """A small point of antler that grows out of the tip."""
    p = follow(np.array(points, float), 60)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    s = np.linspace(0, 1, steps) ** .85 * run[-1]
    C = np.stack([np.interp(s, run, p[:, k]) for k in range(3)], 1)
    d = np.gradient(C, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.cross(d, [0, 1.0, 0])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, d)
    r = thick * (1 - (s / run[-1]) ** 1.5) ** .8 + .03
    r[0] *= 1.35     # spreads where it joins
    q = np.linspace(0, 2 * np.pi, sides + 1)
    P = C[:, None] + side[:, None] * (r[:, None] * np.cos(q))[..., None] + up[:, None] * (r[:, None] * np.sin(q))[..., None]
    return grid(P, UV[name](.1 + s[:, None], q[None] / (2 * np.pi) * 3.2), C[:, None])


def half(level):
    """The upper half, from the middle of the grip to the tip."""
    sides, steps = ((20, 1.0), (12, .55), (8, .28), (5, .14))[level]
    n = lambda k, least=3: max(least, int(round(k * steps)))
    parts = []
    s = np.linspace(BAND - .3, JOIN + .3, n(40, 6))
    parts.append(bow_part(s, "limb", np.clip(s - BAND, 0, LIMB), ROUND, sides, 0, .86))
    s = np.concatenate([np.linspace(JOIN - .2, NOCK - 1.1, n(10, 2)), NOCK + np.array([-.55, -.28, 0, .28, .55]) if level < 2 else [NOCK], np.linspace(NOCK + 1.1, END, n(17, 4))])
    notch = np.where(np.abs(s - NOCK) < .3, -.16, 0) * (level < 2)
    parts.append(bow_part(s, "horn", np.clip(s - JOIN, 0, HORN), HROUND, sides, notch))
    parts.append(band(GRIP - .15, BAND + .25, sides))
    parts.append(band(JOIN - .9, JOIN + .9, sides, .17, 2.6))
    # The tip forks like an antler: one long point forward and one short one further down.
    mid, d, toward = spot(np.array([NOCK + 4.4, NOCK + 8.2]))
    for (c, a, o), long, thick in zip(zip(mid, d, toward), (6.0, 3.6), (.55, .42)):
        if level == 3 and long < 3:
            continue
        tip = [c, c - o * long * .38 + a * long * .10, c - o * long * .74 + a * long * .42, c - o * long * .92 + a * long * .86]
        parts.append(horn_branch(c, tip, thick, max(4, sides // 2), n(9, 3)))
    return parts


def grip(level):
    """The leather grip, made in one piece so there is no line across the middle."""
    sides, steps = ((20, 23), (12, 11), (8, 5), (5, 3))[level]
    s = np.linspace(-GRIP, GRIP, steps)
    mid, _, toward = spot(np.abs(s))
    flip = np.where(s < 0, -1, 1)[:, None] * [0, 0, 1] + [1, 1, 0]
    P, t = rings(mid * flip, toward * flip, np.array([0, 1.0, 0]), DEEP(np.abs(s)) + .16, WIDE(np.abs(s)) + .16, sides)
    return grid(P, UV["grip"](GRIP + .1 + s[:, None], t[None] * GROUND), (mid * flip)[:, None])


def rest(level):
    """A nub of antler above the hand that the arrow lies on."""
    if level > 1:
        return []
    c = spot(np.array([BAND + 1.0]))[0][0]
    return [horn_branch(c, [c + [0, -1.1, -.2], c + [0, -1.9, -.1], c + [0, -2.4, .25], c + [0, -2.7, .7]], .42, 8, 7)]


def string(level):
    """The string has points only at its ends and its middle, so it stays straight when it is drawn."""
    mid, _, toward = spot(np.array([NOCK]))
    x, z = mid[0, 0] + DEEP(NOCK) - .10, mid[0, 2]
    sides = (6, 5, 4, 3)[level]
    parts = []
    q = np.linspace(0, 2 * np.pi, sides + 1)
    ring = lambda h, r: np.stack([x + r * np.cos(q), r * np.sin(q), np.full(sides + 1, h)], -1)
    for sign in (1, -1):
        P = np.array([ring(0, .13), ring(sign * z, .11)])
        parts.append(grid(P, UV["string"](np.array([[.2], [19.8]]), q[None] / 7), np.array([[[x, 0, 0]], [[x, 0, sign * z]]])))
        if level < 2:
            # The loop round the nock.
            a = np.linspace(0, 2 * np.pi, 13)
            s = np.array([NOCK])
            m, d, t = (v[0] for v in spot(s))
            m, d, t = m * [1, 1, sign], d * [1, 1, sign], t * [1, 1, sign]
            C = m + t * ((DEEP(NOCK) - .04) * np.cos(a))[:, None] + np.array([0, 1.0, 0]) * ((WIDE(NOCK) - .04) * np.sin(a))[:, None]
            o = (C - m) / np.linalg.norm(C - m, axis=1, keepdims=True)
            b = np.linspace(0, 2 * np.pi, 6)
            P = C[:, None] + o[:, None] * (.13 * np.cos(b))[None, :, None] + d * (.13 * np.sin(b))[None, :, None]
            parts.append(grid(P, UV["string"](1 + a[:, None], b[None] / 7), C[:, None]))
    return parts


def bow(level=0):
    top = half(level)
    low = []
    for P, uv, T in top:
        low.append((P * [1, 1, -1], uv, T[:, ::-1]))
    return join(top + low + [grip(level)] + rest(level) + string(level))


def pull(P, uv):
    """Marks the middle of the string, which the hand draws back."""
    u0, v0 = UV["string"](0, 0)
    u1, v1 = UV["string"](20, 1)
    on = (uv[:, 0] >= u0 - 1e-6) & (uv[:, 0] <= u1 + 1e-6) & (uv[:, 1] >= v0 - 1e-6) & (uv[:, 1] <= v1 + 1e-6) & (np.abs(P[:, 2]) < .01)
    return np.stack([np.ones(len(P)), on.astype(float), np.zeros(len(P))], 1)


# ---------- pictures ----------

def leaf(s, t, x, y, angle, long):
    """An oak leaf with round lobes. Gives its height and its veins."""
    a = np.radians(angle)
    u, v = ((s - x) * np.cos(a) + (t - y) * np.sin(a)) / long, (-(s - x) * np.sin(a) + (t - y) * np.cos(a)) / long
    k = np.clip(u, 0, 1)
    edge = .30 * np.sin(np.pi * k ** .80) ** .7 * (.70 + .30 * np.cos(2 * np.pi * (k * 3.4 + .42)))
    inside = smooth(0, .035, edge - np.abs(v)) * smooth(0, .03, u) * smooth(1, .97, u)
    vein = groove(v, .018) * smooth(-.18, -.1, u) * smooth(1, .9, u)
    ribs = groove(((u - np.abs(v) * .9) * 3.4 + .1) % 1 - .5, .055) * inside * .7
    stalk = groove(v, .022) * smooth(-.22, -.18, u) * smooth(.06, 0, u)
    return inside, np.maximum(vein * inside, ribs), stalk


def paint_limb():
    c = Canvas(LIMB, ROUND, 46, wrap=True)
    around = np.abs(c.t / ROUND - .5) * 2      # 1 faces the archer, 0 faces the target
    warp = c.t + .45 * c.noise(15, 2.6) + .08 * c.noise(4, .8)
    grain = .5 + .5 * np.sin(2 * np.pi * (warp / .46 + .7 * c.noise(22, 1.8)))
    cloud = c.clouds(6)
    # Dark heartwood towards the archer and pale sapwood on the back, as in a real yew bow.
    sap = smooth(.36, .27, around + .035 * c.noise(7, 1.2))
    base = YEW * (1 - sap[..., None]) + SAP * sap[..., None]
    c.paint(base * (1 + .16 * cloud + .08 * c.noise(4, .08))[..., None], rough=.36 + .05 * cloud, metal=0)
    c.tint(1 - (.50 * (1 - sap) + .22 * sap) * grain ** 2.0)
    pores = smooth(.6, 1.2, c.noise(1.1, .04))
    c.tint(1 - .35 * pores)
    c.height += .004 * grain - .005 * pores
    # A few small knots.
    for x, y in ((21, 1.1), (30, 8.3), (12.5, 8.7)):
        r = np.hypot((c.s - x) / 1.7, c.t - y)
        c.tint(1 - .65 * groove(r, .13) - .30 * groove(r - .26, .05))
    # Oak leaves carved on both sides of the wide part, on one winding stem.
    for side in (.25, .75):
        y0 = ROUND * side
        way = 1 if side < .5 else -1
        wave = y0 + way * .34 * np.sin(c.s * 2 * np.pi / 6.4)
        stem = groove(c.t - wave, .075) * smooth(.7, 1.1, c.s) * smooth(17.6, 17.0, c.s)
        carved, lines = stem.copy(), 0 * c.s
        for i, x in enumerate(np.arange(1.2, 16.5, 1.62)):
            out = way * (1 if i % 2 else -1)
            long = 1.75 * (1 - .028 * i)
            y = y0 + way * .34 * np.sin(x * 2 * np.pi / 6.4)
            inside, vein, stalk = leaf(c.s, c.t, x + .28, y + out * .10, out * 38, long)
            carved = np.maximum(carved, np.maximum(inside, .7 * stalk))
            lines = np.maximum(lines, vein)
        soft = blur(carved, .05 * c.scale, True)
        c.height += .085 * soft - .040 * lines
        c.paint(COPPER * .9, rough=.34, metal=1, mask=.88 * np.clip(carved, 0, 1) * smooth(-1.4, -.3, c.noise(.8)))
        c.tint(1 - .55 * lines)
        edge = np.clip(blur(carved, .10 * c.scale, True) * 2 - carved * 2, 0, 1)
        c.tint(1 - .55 * edge)
    # Green thread bound round the limb in three places.
    for x in (20.2, 27.0, 33.4):
        on = smooth(.72, .66, np.abs(c.s - x))
        turn = np.abs(np.sin((c.s + c.t * .012) * np.pi / .13))
        c.paint(GREEN * 1.5 * (.55 + .6 * turn[..., None]), rough=.75, metal=0, mask=on)
        c.height += on * (.05 + .03 * turn)
        c.shade *= 1 - .45 * groove(np.abs(c.s - x) - .80, .10)
    for x in (0, LIMB):
        c.shade *= 1 - .6 * groove(c.s - x, .5)
    marks = c.scratches(70, 2.6, .006, 0, .8)
    c.tint(1 + .35 * marks)
    c.cavities(.16, 1.5)
    return c


def antler(c, toward_tip):
    """Antler: grooved and brown near the wood, worn smooth and pale at the points."""
    run = .5 + .5 * np.sin(2 * np.pi * (c.t / .40 + .55 * c.noise(5, 1.0) + .18 * c.noise(1.6, .5)))
    cloud = c.clouds(3)
    worn = smooth(.25, .95, toward_tip + .10 * cloud)
    c.paint(HORN_PALE * (1 + .09 * cloud)[..., None], rough=.42 - .12 * worn, metal=0)
    c.paint(HORN_DARK, rough=.62, mask=np.clip((.80 * run ** 2.2 + .22) * (1 - worn) + .10 * run * worn, 0, 1))
    beads = smooth(.35, 1.0, c.specks(.22)) * (1 - worn)
    c.height += .055 * (1 - run) * (1 - .85 * worn) + .035 * beads
    c.paint(HORN_PALE * 1.05, mask=.35 * beads)
    c.cavities(.14, 1.5)


def paint_horn():
    c = Canvas(HORN, HROUND, 46, wrap=True)
    antler(c, c.s / HORN)
    # Rings cut beside the nock.
    for d in (-1.15, -.85, .85, 1.15):
        k = groove(c.s - (NOCK - JOIN) - d, .05)
        c.height -= .04 * k
        c.tint(1 - .6 * k)
    c.shade *= 1 - .6 * groove(c.s, .6)
    return c


def paint_tine():
    c = Canvas(8.2, 3.2, 46, wrap=True)
    antler(c, .30 + c.s / 7.5)
    return c


def paint_copper():
    c = Canvas(5.4, 8.6, 30, wrap=True)
    cloud = c.clouds(1.8)
    c.paint(COPPER * (1 + .14 * cloud)[..., None], rough=.30 + .06 * cloud, metal=1)
    # Small beads round the middle and green tarnish in the corners.
    for m in (1.25, 3.7):
        bead = np.hypot(c.s - m, ((c.t / 8.6 * 24) % 1 - .5) * 8.6 / 24)
        c.height += .05 * np.sqrt(np.clip(1 - (bead / .13) ** 2, 0, 1))
        for d in (-.42, .42):
            c.height -= .035 * groove(c.s - m - d, .045)
    c.height += .002 * c.noise(.07)
    c.scratches(70, 1.2, .004)
    low = blur(c.height, .12 * c.scale, True) - c.height
    c.paint([.050, .165, .120], rough=.72, metal=.1, mask=.75 * smooth(.006, .030, low + .010 * c.noise(.6)))
    c.cavities(.10, 1.3)
    return c


def paint_grip():
    """Green leather laced up the side that faces the archer, worn where the hand goes."""
    c = Canvas(2 * GRIP + .2, GROUND, 46, wrap=True)
    cloud = c.clouds(2.6)
    hide = c.specks(.10)
    c.paint(GREEN * (1 + .28 * cloud + .10 * hide)[..., None], rough=.58 + .05 * cloud, metal=0)
    c.height += .007 * hide + .012 * c.noise(.8, .5)
    mid = GRIP + .1
    worn = groove(c.s - mid, 3.6) * smooth(-.6, .9, cloud)
    c.paint([.075, .125, .050], rough=.42, mask=.50 * worn)
    d = np.minimum(c.t, GROUND - c.t)
    # The seam, with a cord crossing over it.
    c.height -= .07 * groove(d, .07)
    c.tint(1 - .75 * groove(d, .06))
    signed = np.where(c.t < GROUND / 2, c.t, c.t - GROUND)
    for way in (1, -1):
        k = ((c.s - mid) / 1.25 + .5 * (way < 0)) % 1 - .5
        line = np.abs(k * 1.25 - way * signed * .80)
        on = smooth(.115, .085, line) * smooth(.72, .66, np.abs(signed))
        c.height = c.height * (1 - on) + on * (.06 + .05 * np.sqrt(np.clip(1 - (line / .12) ** 2, 0, 1)) + .012 * np.sin((signed * way + k) * 40))
        c.paint([.33, .225, .115], rough=.72, mask=on)
    holes = np.hypot(((c.s - mid) / .625) % 1 * .625 - .3125, np.abs(signed) - .72)
    c.tint(1 - .7 * smooth(.10, .05, holes))
    for x in (0, 2 * GRIP + .2):
        c.shade *= 1 - .6 * groove(c.s - x, .45)
    c.cavities(.14, 1.6)
    return c


def paint_string():
    c = Canvas(20, 1, 30, wrap=True)
    twist = np.sin((c.s * 2.6 + c.t * 2) * 2 * np.pi)
    c.paint([.34, .27, .17], rough=.7, metal=0)
    c.tint(1 + .25 * twist)
    # Waxed green thread where the arrow sits.
    c.paint(GREEN * 1.4, rough=.55, mask=smooth(1.2, 1.0, c.s))
    c.height += .01 * twist
    return c


def main():
    os.makedirs(OUT, exist_ok=True)
    done = paint_all([(n, globals()["paint_" + n]) for n in ("limb", "horn", "tine", "copper", "grip", "string")])
    atlas = Atlas(2048, 1024)
    for name, x, y in (("limb", 8, 8), ("horn", 8, 468), ("grip", 1180, 468), ("copper", 8, 744), ("tine", 190, 744), ("string", 575, 744)):
        UV[name] = atlas.place(done[name], x, y)
    atlas.save(OUT, FILE)
    export(OUT, FILE, "Hartsong", {"bow": bow}, {"bow": 0}, pull)
    # The same shape with fewer sides and steps, for when it is far away.
    spec = importlib.util.spec_from_file_location("sword_fbx", os.path.join(os.path.dirname(HERE), "the-blade-reforged", "build_fbx.py"))
    fbx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fbx)
    levels = {}
    for k in range(4):
        P, uv, T = bow(k)
        T, N = normals(P, T, 40)
        P, uv, N, T = weld_corners(P, uv, T, N)
        levels[FILE + (f".lod{k}" if k else "")] = {"v": P / 100, "vt": np.stack([uv[:, 0], 1 - uv[:, 1]], 1), "vn": N, "f": T, "vc": pull(P, uv)}
    fbx.write_fbx(os.path.join(OUT, FILE + ".fbx"), levels, FILE)
    print({k: (len(v["f"]), int(v["vc"][:, 1].sum())) for k, v in levels.items()})


if __name__ == "__main__":
    main()
