"""Builds the model and textures for the Sword of Kings and its scabbard. Run: python build_sword_of_kings.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, blur, export, grid, join, paint_all, smooth, turn_round  # noqa: E402

FILE = "ce_sword_of_kings"
# Along the sword is z, with 0 at the middle of the grip.
GRIP = 13.8
GUARD = 1.55
SEAT = GRIP / 2 + GUARD - .05
BLADE = 74.0
HALF = SEAT + BLADE / 2
GOLD, STEEL = np.array([.53, .405, .20]), np.array([.60, .605, .62])
DIRT = (.045, .030, .014)
UV = {}


def ring(rx, ry, count, power=.62):
    """The front half of a flattened oval, from the left end to the right end."""
    q = np.linspace(-np.pi / 2, np.pi / 2, count)
    return np.stack([rx * np.sin(q), ry * np.cos(q) ** power], 1)


def arc(line):
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    return s - s[-1] / 2


def stone(parts, at, face, r, kind, up=(0, 0, 1.0), high=1.0):
    """A faceted stone in a raised round setting, on the front and again on the back."""
    n = np.asarray(face, float) / np.linalg.norm(face)
    u = np.cross(up, n)
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    q = np.linspace(0, 2 * np.pi, 13)
    disc = lambda rows, q: np.array([[at + n * h * high + (u * np.cos(a) + v * np.sin(a)) * k * r for a in q] for k, h in rows])
    spot = lambda rows, q, name, k0: np.array([[UV[name](.6 + k * k0 * np.cos(a), .6 + k * k0 * np.sin(a)) for a in q] for k, h in rows])
    set_ = [(1.0, -.08), (.97, .075), (.84, .11), (.70, .085), (.68, .03)]
    gem = [(.68, .03), (.64, .10), (.36, .19), (0, .19)]
    for rows, name, k0, turn in ((set_, "setting", .55, q), (gem, kind, .70, np.linspace(0, 2 * np.pi, 9) + .39)):
        p = grid(disc(rows, turn), spot(rows, turn, name, k0), at - n * .4)
        parts += [p, turn_round(p)]


# ---------- guard ----------

SIDE = 5.25, 1.62


def guard():
    line = ring(*SIDE, 27)
    s = arc(line)
    z0 = GRIP / 2 - .02
    rows = [(0, .10), (.07, 0), (GUARD - .07, 0), (GUARD, .10)]
    P = np.array([np.column_stack([line * (1 - np.array([e / SIDE[0], e / SIDE[1]])), np.full(27, z0 + h)]) for h, e in rows])
    front = grid(P, UV["guard"](6.4 + s[None], .1 + np.array([h for h, _ in rows])[:, None]), [0, 0, z0 + GUARD / 2])
    parts = [front, turn_round(front)]
    # The flat faces towards the hand and the blade.
    for k in (0, -1):
        G = np.array([P[k], P[k] * [.55, .55, 1], P[k] * [.02, .02, 1]])
        cap = grid(G, UV["plate"](5.5 + G[..., 0], 1.8 + G[..., 1]), [0, 0, z0 + GUARD / 2])
        parts += [cap, turn_round(cap)]
    for x in STONES:
        i = np.interp(x, s, line[:, 0])
        y = np.interp(x, s, line[:, 1])
        d = np.array([np.interp(x + .05, s, line[:, 1]) - np.interp(x - .05, s, line[:, 1]), np.interp(x + .05, s, line[:, 0]) - np.interp(x - .05, s, line[:, 0])])
        stone(parts, np.array([i, y, z0 + GUARD / 2]), (-d[0], d[1], 0), .45, "amber")
    return parts


STONES = [-4.15, -2.49, -.83, .83, 2.49, 4.15]


def brass(c, wear=1.0, colour=GOLD):
    """Old gilded bronze: soft clouds, tiny dents and light scratches."""
    cloud, fine = c.clouds(2.5), c.noise(.05)
    c.paint(colour * (1 + .09 * cloud + .03 * fine)[..., None], rough=.30 + .05 * cloud + .02 * fine, metal=1)
    c.height += .0022 * c.noise(.6) + .0004 * fine
    m = c.scratches(int(10 * c.wide * c.tall ** .5 * wear), 1.1, .0020, 0, 6.3)
    c.tint(1 + .10 * m)


def patina(c, size, strength, amount=1.0):
    """Darkens the dips and brightens the high spots."""
    high = c.cavities(size, strength)
    low = 1 - c.shade
    c.paint(DIRT, rough=.66, mask=np.clip(low * 1.35 * amount, 0, .94))
    c.metal -= .4 * np.clip(low, 0, 1)
    c.tint(1 + .22 * high)
    c.rough = np.clip(c.rough - .08 * high, .12, 1)


def curl(pen, x, y, r, way=1, up=1, width=.050):
    """One small wire scroll."""
    t = np.linspace(0, 1, 26)
    a = np.pi * (.5 + 1.75 * t)
    k = r * (1 - .62 * t)
    pen.stroke(np.stack([x + way * np.cos(a) * k, y + up * np.sin(a) * k], 1), width, width * .8)


def scrolls(pen, x0, x1, y, r, up):
    n = max(1, int(round((x1 - x0) / (r * 2.35))))
    for i in range(n):
        curl(pen, x0 + (i + .5) * (x1 - x0) / n, y, r, 1 if i % 2 else -1, up, .036)


def collar_ring(c, x, y, r):
    """A dark groove round each setting."""
    d = np.hypot(c.s - x, c.t - y)
    c.height -= .030 * np.exp(-((d - r * 1.06) / .045) ** 2)


def paint_guard():
    c = Canvas(12.8, GUARD + .2, 120)
    brass(c)
    s, t = c.s - 6.4, c.t - .1

    def art(pen):
        for y, up in ((.24, 1), (GUARD - .24 + .0, -1)):
            scrolls(pen, 6.4 - 5.0, 6.4 + 5.0, .1 + y, .135, up)
        for side in (-1, 1):
            for y in (.54, 1.01):
                curl(pen, 6.4 + side * 5.05, .1 + y, .20, side, 1 if y > .7 else -1, .055)
            pen.line([(6.4 + side * 5.45, .2), (6.4 + side * 5.45, GUARD)], .05)
            pen.line([(6.4 + side * 5.62, .2), (6.4 + side * 5.62, GUARD)], .05)
    m = c.mask(art)
    field = smooth(.05, .10, t) * smooth(GUARD - .05, GUARD - .10, t)
    c.height -= .028 * field
    c.height += .055 * np.sqrt(blur(m, 1)) * field
    for x in STONES:
        collar_ring(c, 6.4 + x, .1 + GUARD / 2, .45)
    patina(c, .09, 2.6)
    return c


def paint_plate():
    c = Canvas(11, 3.6, 90)
    brass(c)
    k = np.hypot((c.s - 5.5) / SIDE[0], (c.t - 1.8) / SIDE[1])
    for q in (.88, .80):
        c.height -= .02 * np.exp(-((k - q) / .012) ** 2)
    patina(c, .12, 1.8)
    c.shade *= .45 + .55 * smooth(.35, .75, k)
    return c


# ---------- grip ----------

AROUND = 10.0
FRINGE, PLAIN, BAND = .80, 1.18, 1.024
JEWELS = [FRINGE + PLAIN / 2 + i * (PLAIN + BAND) for i in range(6)]
BANDS = [FRINGE + PLAIN + i * (PLAIN + BAND) for i in range(5)]
TURN = np.linspace(0, 1, 33)


def section(turn):
    """The grip is nearly flat in front and behind, with rounded sides."""
    q = turn * 2 * np.pi
    c, s = np.cos(q), np.sin(q)
    r = (np.abs(c) ** 2.7 + np.abs(s) ** 2.7) ** (-1 / 2.7)
    return np.stack([c * r * 1.72, s * r * 1.32], -1)


_ring = section(np.linspace(0, 1, 721))
_run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(_ring, axis=0).T))])
_run = _run / _run[-1]


def swell(s):
    """Raised bands with gently hollowed plain parts between them."""
    out = np.zeros_like(np.asarray(s, float))
    for a in BANDS:
        out = out + smooth(a - .05, a + .05, s) * smooth(a + BAND + .05, a + BAND - .05, s)
    dip = np.zeros_like(out)
    for j in JEWELS:
        dip = np.maximum(dip, np.clip(1 - ((s - j) / (PLAIN / 2)) ** 2, 0, 1))
    return out * .055 - .035 * dip


def grip():
    s = np.unique(np.round(np.concatenate([[0, FRINGE, GRIP - FRINGE, GRIP]] + [[a - .05, a + .05, a + BAND / 2, a + BAND - .05, a + BAND + .05] for a in BANDS] + [[j - .3, j, j + .3] for j in JEWELS]), 3))
    base = section(TURN)
    k = 1 + (swell(s) / 1.5)[:, None, None]
    end = .055 * np.exp(-(np.minimum(s, GRIP - s) / .4) ** 2)[:, None, None]
    P = np.concatenate([base[None] * (k + end), np.broadcast_to((s - GRIP / 2)[:, None, None], (len(s), 33, 1))], -1)
    parts = [grid(P, UV["grip"](s[:, None], np.interp(TURN, np.linspace(0, 1, 721), _run)[None] * AROUND), P * [0, 0, 1])]
    for j in JEWELS:
        stone(parts, np.array([0, 1.32 * (1 + swell(np.array([j]))[0] / 1.5) - .01, j - GRIP / 2]), (0, 1, 0), .40, "ruby")
    return parts


def bricks(along, across, long, tall, gap=.30):
    """Rows of short raised bars, each row shifted by half a bar."""
    row = np.floor(along / tall)
    x = across / long + .5 * (row % 2)
    dx, dy = np.abs((x % 1) - .5) * long, np.abs((along / tall) % 1 - .5) * tall
    w, h = long * (1 - gap) / 2, tall * .56 / 2
    d = np.maximum(dx - w + h, 0) ** 2 + dy ** 2
    return np.sqrt(np.clip(1 - d / h ** 2, 0, 1))


def paint_grip():
    c = Canvas(GRIP, AROUND, 118, wrap=True)
    s, t = c.s, c.t
    brass(c)
    raised = np.zeros_like(s)
    for a in BANDS:
        on = smooth(a - .01, a + .03, s) * smooth(a + BAND + .01, a + BAND - .03, s)
        # Five rows of bars, with round beads through the middle row.
        tall = BAND / 5
        b = bricks(s - a, t, AROUND / 24, tall)
        mid = np.abs(s - a - BAND / 2) < tall / 2
        bead = np.sqrt(np.clip(1 - (((t / (AROUND / 40)) % 1 - .5) * (AROUND / 40)) ** 2 / .075 ** 2 - (s - a - BAND / 2) ** 2 / .075 ** 2, 0, 1))
        b = np.where(mid, bead, b)
        c.height += on * (.070 * b - .030)
        raised = np.maximum(raised, on)
        for q in (a - .02, a + BAND + .02):
            c.height -= .035 * np.exp(-((s - q) / .035) ** 2)
    # Little tongues hang from both ends of the grip.
    for edge, way in ((0, 1), (GRIP, -1)):
        d = (s - edge) * way
        x = (t / (AROUND / 46)) % 1 - .5
        tongue = smooth(.36, .24, np.abs(x)) * smooth(FRINGE - .02, FRINGE - .12, d + 1.6 * x ** 2 * .3)
        slot = smooth(.17, .10, np.abs(x)) * smooth(FRINGE - .16, FRINGE - .24, d) * smooth(.14, .2, d)
        c.height += .050 * tongue * (1 - slot) - .02 * smooth(FRINGE + .02, FRINGE - .04, d)
    for j in JEWELS:
        for side in (.25, .75):
            collar_ring(c, j, side * AROUND, .40)
    patina(c, .09, 2.5)
    # The plain parts are polished by the hand in front and stay dark at the sides.
    front = np.minimum(np.abs(t / AROUND - .25), np.abs(t / AROUND - .75))
    plain = 1 - raised
    c.rough = c.rough - .07 * plain * smooth(.16, .05, front)
    c.paint(DIRT, rough=.42, mask=.62 * smooth(.125, .19, front) * smooth(-1.2, .5, c.clouds(2)))
    c.shade *= .5 + .5 * smooth(0, .25, s) * smooth(GRIP, GRIP - .25, s)
    return c


# ---------- pommel ----------

DOME = [(0, 3.98, 1.62, .10), (.08, 4.05, 1.68, 0), (1.52, 4.02, 1.66, 0), (1.60, 3.96, 1.62, 0), (1.95, 3.86, 1.58, 0), (2.5, 3.60, 1.50, 0), (3.1, 3.18, 1.38, 0), (3.7, 2.60, 1.22, 0), (4.25, 1.92, 1.04, 0), (4.62, 1.40, .90, 0), (4.80, 1.12, .78, 0)]


def dome_run():
    h, x = np.array([d[0] for d in DOME]), np.array([d[2] for d in DOME])
    return np.concatenate([[0], np.cumsum(np.hypot(np.diff(h), np.diff(x)))])


POMMEL_WIDE = 10.8


def pommel():
    n = 33
    low = -GRIP / 2 + .05
    run = dome_run()
    P, S = [], []
    for h, rx, ry, e in DOME:
        line = ring(rx - e, ry - e, n, .66)
        P.append(np.column_stack([line, np.full(n, low - h)]))
        S.append(arc(line))
    P, S = np.array(P), np.array(S)
    front = grid(P, UV["pommel"](POMMEL_WIDE / 2 + S, .1 + run[:, None]), [0, 0, low - 2])
    parts = [front, turn_round(front)]
    for k in (0, -1):
        G = np.array([P[k], P[k] * [.5, .5, 1], P[k] * [.02, .02, 1]])
        cap = grid(G, UV["plate"](5.5 + G[..., 0], 1.8 + G[..., 1]), [0, 0, low - 2.4])
        parts += [cap, turn_round(cap)]
    line = ring(4.03, 1.67, 201, .66)
    s = arc(line)
    for x in RUBIES:
        i = np.searchsorted(s, x)
        d = line[i + 3] - line[i - 3]
        stone(parts, np.array([line[i, 0], line[i, 1], low - .80]), (-d[1], d[0], 0), .43, "ruby")
    a, b = np.array([0, 1.22, low - 3.7]), np.array([0, 1.04, low - 4.25])
    way = np.array([0, b[2] - a[2], a[1] - b[1]])
    stone(parts, a * .35 + b * .65, (0, -way[1], -way[2]), .36, "clear")
    return parts


RUBIES = [-3.35, -2.01, -.67, .67, 2.01, 3.35]


def paint_pommel():
    run = dome_run()
    c = Canvas(POMMEL_WIDE, run[-1] + .2, 122)
    brass(c)
    s, t = c.s - POMMEL_WIDE / 2, c.t - .1
    top = run[-1]
    band = smooth(.10, .16, t) * smooth(1.52, 1.46, t)

    def art(pen):
        for y, up in ((.24, 1), (1.38, -1)):
            scrolls(pen, POMMEL_WIDE / 2 - 4.6, POMMEL_WIDE / 2 + 4.6, .1 + y, .125, up)
        for side in (-1, 1):
            for y in (.58, 1.02):
                curl(pen, POMMEL_WIDE / 2 + side * 4.25, .1 + y, .19, side, 1 if y > .8 else -1, .055)
        for y, up in ((top - 1.92, -1), (top - 1.56, 1)):
            curl(pen, POMMEL_WIDE / 2, .1 + y, .16, 1, up, .060)
            curl(pen, POMMEL_WIDE / 2, .1 + y, .16, -1, up, .060)
    m = c.mask(art)
    c.height -= .030 * band
    c.height += .055 * np.sqrt(blur(m, 1))
    for x in RUBIES:
        collar_ring(c, POMMEL_WIDE / 2 + x, .1 + .80, .43)
    # Above the band: a plain plate in the middle and woven panels split by slanting bars.
    up = smooth(1.60, 1.66, t)
    half = .98 - .13 * (t - 1.6) / (top - 1.6)
    plate = smooth(half + .02, half - .02, np.abs(s)) * up
    lean = np.abs(s) - half - (t - 1.6) * -.52
    bar = np.zeros_like(s)
    for k in (.55, 1.95, 3.35):
        for w in (0, .20):
            bar = np.maximum(bar, np.exp(-((lean - k - w - (t - 1.6) * .25) / .050) ** 2))
    b = bricks(t - 1.6, s, .46, .215)
    weave = up * (1 - plate) * (1 - np.clip(bar * 1.4, 0, 1))
    c.height += weave * (.062 * b - .030) + up * (1 - plate) * .045 * bar
    c.height += .030 * plate
    c.height -= .040 * np.exp(-((np.abs(s) - half - .04) / .035) ** 2) * up
    c.height -= .040 * np.exp(-((t - 1.58) / .035) ** 2)
    d = np.hypot(s, t - (top - .82))
    c.height -= .03 * np.exp(-((d - .40) / .045) ** 2)
    patina(c, .09, 2.5)
    c.rough -= .05 * plate
    return c


# ---------- stones ----------

def paint_setting():
    c = Canvas(1.2, 1.2, 120)
    brass(c, .3)
    x, y = c.s - .6, c.t - .6
    r, a = np.hypot(x, y) / .55, np.arctan2(y, x)
    bead = np.sqrt(np.clip(1 - (((a * 22 / 2 / np.pi) % 1 - .5) / .5) ** 2 - ((r - .84) / .11) ** 2, 0, 1))
    c.height += .030 * bead
    patina(c, .06, 2.0)
    c.shade *= 1 - .6 * smooth(.74, .66, r)
    return c


def paint_gem(kind):
    c = Canvas(1.2, 1.2, 120)
    deep, glow = {"ruby": ([.055, .001, .004], [.46, .008, .020]), "amber": ([.13, .050, .004], [.78, .46, .075]), "clear": ([.42, .43, .42], [.86, .88, .86])}[kind]
    x, y = c.s - .6, c.t - .6
    r, a = np.hypot(x, y) / .50, np.arctan2(y, x)
    # Light and dark wedges, like the facets under a cut stone.
    wedge = .5 + .5 * np.cos(a * 8 + 1.2 * np.sin(a * 3)) * smooth(.06, .5, r)
    lit = np.clip(.02 + .62 * wedge + .50 * smooth(.7, 0, np.hypot(x - .10, y + .12) / .5), 0, 1)[..., None]
    c.paint(np.array(deep) * (1 - lit) + np.array(glow) * lit, rough=.07, metal=.45)
    c.shade *= .55 + .45 * smooth(1.0, .75, r)
    return c


# ---------- blade ----------

ROW = 2.95
CUT = BLADE / 2
TIP = 7.0
PANEL = .47
ROUND = 6.2     # where the groove starts
FADE = BLADE - 5.4


def width(q):
    k = np.clip((q - (BLADE - TIP)) / TIP, 0, 1)
    return (2.72 - .50 * np.clip(q, 0, BLADE - TIP) / (BLADE - TIP)) * np.clip(1 - k ** 1.7, 0, 1) ** .95


def thick(q):
    return (.31 - .09 * q / BLADE) * (1 - .55 * smooth(BLADE - TIP, BLADE, q))


def panel(q):
    """Half the width of the raised middle. It sweeps out to the corners at the guard and closes to a point near the tip."""
    base = PANEL + (.985 - PANEL) * (1 - smooth(-3.4, 5.6, q)) / (1 - smooth(-3.4, 5.6, 0))
    return width(q) * base * np.sqrt(np.clip(1 - np.clip((q - (BLADE - 9)) / 7.2, 0, 1) ** 1.6, 0, 1))


def groove(q):
    start = np.sqrt(np.clip(1 - (1 - np.clip((q - ROUND) / 1.5, 0, 1)) ** 2, 0, 1))
    return PANEL * width(np.minimum(q, BLADE - 9)) * .80 * start * np.clip(1 - np.clip((q - (FADE - 5)) / 5, 0, 1) ** 1.8, 0, 1) * (q > ROUND)


def blade():
    zs = np.concatenate([[-.2, 0, .8, 1.7, 2.7, 3.8, 5.0], ROUND + 1.5 * (1 - np.cos(np.linspace(0, np.pi / 2, 9))), np.linspace(9, CUT, 7), np.linspace(CUT, BLADE - 10.4, 6)[1:], BLADE - np.array([9.6, 9, 8.2, 7.6, 7, 6.2, 5.4, 4.6, 3.8, 3.1, 2.5, 2.0, 1.8, 1.3, .8, .4, .15, 0])])
    parts = []
    for part, name in ((zs[zs <= CUT + 1e-6], "blade_a"), (zs[zs >= CUT - 1e-6], "blade_b")):
        rows = []
        for q in part:
            at = max(q, 0)
            w, t, b, g = (max(float(f(at)), 0) for f in (width, thick, panel, groove))
            t *= min(1, w / .5 + .04)
            b = max(min(b, w * .985), w * .004)
            low = t if b > .06 * w else t
            g = min(g, b * .84)
            deep = .165 * min(1, g / 1.0) ** 1.3
            half = [(w, 0), (b + (w - b) * .45, t * .56), (b, low), ((b + g) / 2, t), (g + .03 * min(1, g), t)]
            half += [(g * k, t - deep * (1 - k ** 2) ** .75) for k in (.94, .76, .48)]
            rows.append([(-x, y, q) for x, y in half] + [(0, t - deep, q)] + [(x, y, q) for x, y in half[::-1]])
        P = np.array(rows)
        front = grid(P + [0, 0, SEAT], UV[name](np.maximum(P[..., 2], 0), ROW - P[..., 0]), P * [0, 0, 1] + [0, 0, SEAT])
        parts += [front, turn_round(front)]
    P, uv, T = join(parts)
    return P - [0, 0, HALF], uv, T


# The runes, copied from the photograph and read with the hilt on the right. Each is its width and its strokes.
RUNES = {
    "S": (.46, [[(0, 0), (.02, .60), (.44, .38), (.46, 1)]]),
    "H": (.62, [[(0, 0), (0, 1)], [(.62, 0), (.62, 1)], [(0, .22), (.62, .52)], [(0, .48), (.62, .78)]]),
    "A": (.46, [[(0, 0), (0, 1)], [(0, .02), (.44, .30)], [(0, .34), (.44, .62)]]),
    "R": (.52, [[(0, 1), (0, 0), (.44, .24), (.02, .50), (.52, 1)]]),
    "D": (.66, [[(0, 0), (0, 1)], [(.66, 0), (.66, 1)], [(0, .05), (.66, .95)], [(0, .95), (.66, .05)]]),
    "F": (.50, [[(0, 0), (0, 1)], [(0, .42), (.36, .02)], [(0, .70), (.50, .16)]]),
    "K": (.46, [[(0, 0), (0, 1)], [(0, .36), (.44, .62), (.46, 1)]]),
    "I": (.04, [[(.02, 0), (.02, 1)]]),
    "N": (.50, [[(.25, 0), (.25, 1)], [(.02, .34), (.50, .62)]]),
    "G": (.62, [[(0, 0), (.62, 1)], [(.62, 0), (0, 1)]]),
}


def paint_blade():
    c = Canvas(BLADE, 2 * ROW, 104)
    q, x = c.s, ROW - c.t
    w = np.maximum(width(q), .05)
    k, side = np.abs(x) / w, np.abs(x) - panel(q)
    brushed = c.noise(1.8, .012) * .6 + c.noise(.6, .011) * .4
    cloud = c.clouds(7)
    c.paint(STEEL * (1 + .045 * cloud + .030 * brushed)[..., None], rough=.17 + .03 * cloud + .02 * brushed, metal=1)
    c.height += .0004 * brushed
    g = groove(q)
    inside = smooth(-.02, .02, g - np.abs(x)) * (g > .02)
    c.tint(1 - .15 * inside)
    c.rough += .05 * inside
    bevel = smooth(-.01, .01, side)
    c.tint(1 + .08 * bevel)
    c.tint(1 + .14 * smooth(.95, .99, k))
    # A dark line is cut along the edge of the middle, all the way to the point.
    line = np.exp(-(side / (.038 + .030 * smooth(9, 2, q))) ** 2) * smooth(BLADE - 1.7, BLADE - 2.0, q)
    c.height -= .006 * line
    c.paint([.012, .011, .010], rough=.60, metal=0, mask=.96 * np.clip(line * 1.3, 0, 1))

    size, gap = .98, .52
    words = ".SHARD.AF.KINGS."
    long = sum(.0 if ch == "." else RUNES[ch][0] * size for ch in words) + gap * (len(words) - 1)

    def runes(pen):
        # The words start further down the blade and end near the hilt.
        s = 11.5 + long
        for ch in words:
            if ch == ".":
                pen.dot(s, ROW, .070)
            else:
                wide, strokes = RUNES[ch]
                for p in strokes:
                    pts = [(s - a * size, ROW + size / 2 - b * size) for a, b in p]
                    pen.line(pts, .115)
                    for x, y in pts:
                        pen.dot(x, y, .0575)
                s -= wide * size
            s -= gap
    m = c.mask(runes)
    c.height -= .014 * blur(m, 1)
    c.paint([.012, .011, .010], rough=.62, metal=0, mask=m * np.clip(.94 + .08 * c.noise(.8), .8, 1))
    c.shade *= 1 - .6 * m - .4 * np.clip(line, 0, 1)
    marks = c.scratches(360, 2.8, .0026, 0, 6.3)
    c.tint(1 + .08 * marks)
    c.shade *= .55 + .45 * smooth(0, 1.0, q)
    c.cavities(.10, 1.0)
    return c


# ---------- scabbard ----------

LONG, WIDE, DEEP = BLADE + 1.4, 3.22, .98
THROAT, CHAPE = 5.2, 9.0
ACROSS = 7.0
SIDES = 23


def sheath(q, extra=0.0):
    k = np.clip((q - (LONG - 6.0)) / 6.0, 0, 1)
    f = max((1 - .15 * min(q, LONG - 6) / (LONG - 6)) * (1 - k ** 2.2) ** .60, .004)
    a = np.linspace(-np.pi / 2, np.pi / 2, SIDES)
    return np.stack([np.sin(a) * (WIDE * f + extra), np.cos(a) ** .9 * (DEEP * min(1, f ** .55) + extra)], 1)


def scabbard():
    up = SEAT - .02
    v = np.linspace(0, ACROSS, SIDES)
    parts = []

    def shell(rows, name, start=0.0):
        P = np.array([np.column_stack([sheath(q, e), np.full(SIDES, up + q)]) for q, e in rows])
        f = grid(P, UV[name](np.array([q for q, _ in rows])[:, None] - start, v[None]), P * [0, 0, 1])
        parts.extend([f, turn_round(f)])
    body = np.linspace(THROAT - .1, LONG - CHAPE + .1, 13)
    shell([(q, 0) for q in body if q < CUT] + [(CUT, 0)], "sheath_a")
    shell([(CUT, 0)] + [(q, 0) for q in body if q > CUT], "sheath_b")
    shell([(0, .04), (.08, .14), (.42, .14), (.50, .09), (THROAT - .55, .09), (THROAT - .45, .15), (THROAT - .08, .15), (THROAT, .02)], "throat")
    end = LONG - CHAPE
    shell([(end, .02), (end + .08, .15), (end + .45, .15), (end + .55, .09)] + [(LONG - 6 * (1 - k), .09) for k in np.linspace(-.3, 1, 13)], "chape", end)
    # The dark opening.
    a, b = np.column_stack([sheath(0, .04), np.full(SIDES, up)]), np.column_stack([sheath(0, -.30), np.full(SIDES, up)])
    lip = grid(np.array([a, b]), np.broadcast_to(UV["throat"](.2, 3.0), (2, SIDES, 2)), [0, 0, up + 3])
    p, uv, T = grid(np.array([b, b + [0, 0, 5], b * [.02, .02, 1] + [0, 0, 5]]), np.broadcast_to(UV["dark"](.5, .5), (3, SIDES, 2)), [0, 0, up + 2])
    hole = (p, uv, T[:, ::-1])
    parts.extend([lip, turn_round(lip), hole, turn_round(hole)])
    P, uv, T = join(parts)
    return P - [0, 0, HALF], uv, T


def paint_sheath():
    c = Canvas(LONG, ACROSS, 100)
    q, x = c.s, c.t - ACROSS / 2
    c.paint(np.array([.060, .026, .014]) * (1 + .24 * c.clouds(4) + .10 * c.noise(.06))[..., None], rough=.50 + .07 * c.clouds(2.5), metal=0)
    c.height += .0045 * c.noise(.11) + .0016 * c.noise(.05) + .006 * c.noise(.5)
    # Two knotted cords pressed into the leather run down the front.
    a = 2 * np.pi * q / 3.4
    best = np.zeros_like(q)
    for i in range(3):
        y = np.sin(a + i * 2 * np.pi / 3) * .92
        slope = np.cos(a + i * 2 * np.pi / 3) * .92 * 2 * np.pi / 3.4
        d = np.abs(x - y) / np.sqrt(1 + slope ** 2)
        over = .62 + .38 * np.sin(2 * a + i * 4 * np.pi / 3 + .6)
        best = np.maximum(best, np.sqrt(np.clip(1 - (d / .20) ** 2, 0, 1)) * over)
    field = smooth(1.32, 1.24, np.abs(x)) * smooth(THROAT + .8, THROAT + .9, q) * smooth(LONG - CHAPE - .8, LONG - CHAPE - .9, q)
    c.height += field * (.075 * best - .045)
    c.tint(1 - .45 * field * (1 - smooth(0, .4, best)))
    c.paint([.135, .066, .032], rough=.44, mask=.50 * field * smooth(.55, .95, best))
    for r in (1.42, 1.58):
        c.height -= .020 * np.exp(-((np.abs(x) - r) / .035) ** 2)
    edge = ACROSS / 2 - np.abs(x)
    c.paint([.120, .062, .034], rough=.60, mask=.5 * smooth(.6, 0, edge) * smooth(-.4, .8, c.noise(.9)))
    for a in (THROAT, LONG - CHAPE):
        c.shade *= 1 - .55 * np.exp(-((q - a) / .25) ** 2)
    c.scratches(200, 2.2, .0040, 0, 2.6)
    c.cavities(.10, 1.6)
    return c


def paint_fitting(long, chape):
    c = Canvas(long + .1, ACROSS, 72 if chape else 100)
    brass(c)
    q, x = c.s, c.t - ACROSS / 2
    a, b = (.70, 1.75) if chape else (.72, long - .77)
    on = smooth(a, a + .05, q) * smooth(b, b - .05, q)
    c.height += on * (.065 * bricks(q - a, c.t, ACROSS / 16, .21) - .035)
    if chape:
        def art(pen):
            for x, r in ((2.75, .56), (4.15, .50), (5.40, .42)):
                for side in (-1, 1):
                    curl(pen, x, ACROSS / 2 + side * (r + .10), r, 1, side, .095)
            pen.line([(2.1, ACROSS / 2), (6.3, ACROSS / 2)], .07)
        c.height += .055 * np.sqrt(blur(c.mask(art), 1))
    for k in (.45, .60, b + .1, b + .22):
        c.height -= .03 * np.exp(-((q - k) / .035) ** 2)
    patina(c, .09, 2.4)
    return c


def paint_dark():
    c = Canvas(1, 1, 60)
    c.paint([.004, .004, .004], rough=.9, metal=0)
    return c


if __name__ == "__main__":
    out = os.path.join(HERE, "output")
    os.makedirs(out, exist_ok=True)
    done = paint_all([("blade", paint_blade), ("sheath", paint_sheath), ("grip", paint_grip), ("pommel", paint_pommel), ("guard", paint_guard), ("plate", paint_plate), ("throat", paint_fitting, THROAT, False), ("chape", paint_fitting, CHAPE, True),
                      ("setting", paint_setting), ("ruby", paint_gem, "ruby"), ("amber", paint_gem, "amber"), ("clear", paint_gem, "clear"), ("dark", paint_dark)])
    atlas = Atlas(4096, 4096)
    size = lambda n: (done[n].room, int(round(done[n].tall * done[n].room / done[n].wide)))
    y = 8
    for n, name in (("blade", "blade"), ("sheath", "sheath")):
        for half in "ab":
            UV[f"{name}_{half}"] = atlas.place(done[n], 8, y, 0 if half == "a" else CUT - .3, CUT + .3 if half == "a" else None)
            y += size(n)[1] + 14
    for n, x, down in (("grip", 8, 0), ("guard", 8, 1190), ("pommel", 1652, 0), ("chape", 1652, 888), ("plate", 2986, 0), ("setting", 2986, 340), ("ruby", 3146, 340), ("amber", 3306, 340), ("clear", 3466, 340), ("dark", 3640, 340), ("throat", 2986, 500)):
        UV[n] = atlas.place(done[n], x, y + down)
    atlas.save(out, FILE)
    export(out, FILE, "The Sword of Kings", {"handle": lambda: join(pommel() + grip() + guard()), "blade": blade, "scabbard": scabbard}, {"handle": 0.0, "blade": HALF, "scabbard": HALF})
    print(f"blade starts {SEAT:.1f}, reach {SEAT + BLADE:.1f}")
