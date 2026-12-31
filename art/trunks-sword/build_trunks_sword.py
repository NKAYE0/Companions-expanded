"""Builds the model and textures for Trunks' sword and its red scabbard. Run: python build_trunks_sword.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, blur, export, grid, join, paint_all, smooth, through, turn_round  # noqa: E402

FILE = "ce_trunks_sword"
# Along the sword is z, with 0 at the middle of the grip.
GRIP = 18.0
GUARD = GRIP / 2 + .95      # middle of the crossguard
COLLAR = (GUARD + .80, GUARD + 2.55)
SEAT = COLLAR[1]
BLADE = 90.0
HALF = SEAT + BLADE / 2     # middle of the blade
GREEN, RED, GREY = np.array([.105, .200, .050]), np.array([.150, .012, .016]), np.array([.205, .205, .212])
OLIVE = np.array([.076, .104, .027])
STEEL = np.array([.58, .59, .61])
UV = {}


# ---------- grip ----------

PITCH, AROUND = 1.72, 10.4


def wrap(s, turn):
    """How high the wound strip stands: soft and full, tucked under the next turn."""
    f = (s / PITCH + turn) % 1
    return .150 * np.clip(1 - np.abs(2 * f - 1) ** 2.6, 0, 1) ** .8 + .060 * f


def grip_radius(s):
    return 1.42 + .26 * smooth(0, GRIP, s) + .07 * np.sin(np.pi * s / GRIP)


def grip():
    s, t = np.linspace(0, GRIP, 85), np.linspace(0, 1, 29)
    S, T = np.meshgrid(s, t, indexing="ij")
    r = grip_radius(S) + wrap(S, T)
    q = T * 2 * np.pi
    P = np.stack([np.cos(q) * r, np.sin(q) * r * .82, S - GRIP / 2], -1)
    return [grid(P, UV["grip"](S, T * AROUND), P * [0, 0, 1])]


def paint_grip():
    c = Canvas(GRIP, AROUND, 90, wrap=True)
    s, t = c.s, c.t / AROUND
    f = (s / PITCH + t) % 1
    c.paint(GREEN * (1 + .20 * c.clouds(2.2) + .10 * c.noise(.05))[..., None], rough=.70 + .05 * c.clouds(1.2), metal=0)
    # Creases that follow the strip as it is pulled tight.
    pull = c.noise(.16, 2.4) * .6 + c.noise(.40, 3.0)
    c.height += .012 * pull * smooth(.02, .2, f) * smooth(1, .85, f) + .0018 * c.noise(.05) + .004 * c.noise(.14)
    fold = np.exp(-(c.noise(.30, 1.8) / .07) ** 2) * smooth(.1, .9, c.noise(1.5))
    c.height -= .012 * fold
    gap = np.exp(-(np.minimum(f, 1 - f) / .055) ** 2)
    c.height -= .05 * gap
    c.shade *= 1 - .62 * gap
    c.tint(1 - .55 * gap)
    # Hands have worn the high parts paler and the middle a little darker.
    top = np.exp(-((f - .55) / .20) ** 2)
    c.tint(1 + .30 * top * smooth(-.4, .8, c.clouds(1.4)))
    c.paint([.050, .060, .026], rough=.55, mask=.34 * smooth(.1, 1.1, c.clouds(3) + .5 * np.sin(np.pi * s / GRIP) - .2))
    c.cavities(.10, 1.6)
    c.shade *= .5 + .5 * smooth(0, .5, s) * smooth(GRIP, GRIP - .5, s)
    return c


# ---------- metal fittings ----------

def lathe(rows, name, sides=32, squash=.86, along=0.0):
    """A round, slightly flattened part from its outline: pairs of height and radius."""
    rows = np.asarray(rows, float)
    q = np.linspace(0, 2 * np.pi, sides + 1)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(rows, axis=0).T))])
    P = np.stack([rows[:, 1:] * np.cos(q), rows[:, 1:] * np.sin(q) * squash, np.repeat(rows[:, :1], sides + 1, 1)], -1)
    return grid(P, UV[name](along + run[:, None], .1 + q[None] / (2 * np.pi) * 15.2), [0, 0, rows[:, 0].mean()])


def pommel():
    # A mushroom shape: a flared neck, a crisp rim and a low dome.
    e = -GRIP / 2
    rows = [(e + .25, 0), (e + .25, 1.52), (e + .02, 1.60), (e - .22, 1.58), (e - .42, 1.64), (e - .80, 1.90), (e - 1.18, 2.24), (e - 1.40, 2.44), (e - 1.48, 2.49), (e - 1.60, 2.49), (e - 1.68, 2.43)]
    rows += [(e - 1.68 - 1.42 * np.sin(a), 2.43 * np.cos(a)) for a in np.linspace(.16, np.pi / 2, 9)]
    rows[-1] = (rows[-1][0], .004)
    return [lathe(rows, "pommel", along=.1)]


def guard_line():
    """The crossguard: straight in the middle, with both ends bent towards the blade."""
    bend, angle, reach = 5.9, np.radians(36), 4.9
    d = np.array([0, 1.4, 2.9, 4.4, 5.3, 5.62, 5.80, 6.00, 6.18, 6.5, 7.6, 8.9, bend + reach - .62, bend + reach - .26, bend + reach - .06, bend + reach])
    a = angle * smooth(bend - .30, bend + .30, d)
    fine = np.linspace(0, d[-1], 4000)
    af = angle * smooth(bend - .30, bend + .30, fine)
    x = np.interp(d, fine, np.concatenate([[0], np.cumsum(np.cos(af[1:]) * np.diff(fine))]))
    z = np.interp(d, fine, np.concatenate([[0], np.cumsum(np.sin(af[1:]) * np.diff(fine))]))
    tall = np.interp(d, [0, 5.2, 5.9, 10.2, 10.8], [.90, .94, 1.02, .74, .68])
    deep = np.interp(d, [0, 2.9, 5.9, 10.8], [1.42, 1.24, 1.02, .70])
    end = np.interp(d, [d[-4], d[-3], d[-2], d[-1]], [1, .86, .52, .02])
    s = np.concatenate([-d[:0:-1], d])
    flip = lambda v, k=1: np.concatenate([k * v[:0:-1], v])
    return s, flip(x, -1), flip(z), flip(a, -1), flip(tall * end), flip(deep * end)


def guard():
    s, x, z, a, tall, deep = guard_line()
    # The bar has wide bevels, so it catches the light along its edges.
    ring = np.array([(1, .46), (.62, 1), (-.62, 1), (-1, .46), (-1, -.46), (-.62, -1), (.62, -1), (1, -.46), (1, .46)])
    up, y = ring[None, :, 1] * tall[:, None], ring[None, :, 0] * deep[:, None]
    P = np.stack([x[:, None] - np.sin(a)[:, None] * up, y, GUARD + z[:, None] + np.cos(a)[:, None] * up], -1)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(ring * [1.3, .85], axis=0).T))])
    mid = np.stack([x, 0 * x, GUARD + z], 1)[:, None]
    parts = [grid(P, UV["guard"](11.2 + s[:, None], .1 + run[None]), mid)]
    # The plain block between the guard and the blade.
    w, d, c = 2.92, 1.02, .30
    o = np.array([(w, d - c), (w - c, d), (0, d + .06), (-w + c, d), (-w, d - c), (-w, -d + c), (-w + c, -d), (0, -d - .06), (w - c, -d), (w, -d + c), (w, d - c)])
    rows = [(COLLAR[0] - .4, 1.0), (COLLAR[1] - .16, 1.0), (COLLAR[1], .95), (COLLAR[1], .02)]
    Q = np.array([np.column_stack([o * k, np.full(len(o), h)]) for h, k in rows])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(o, axis=0).T))])
    along = np.array([.1, 1.9, 2.05, 3.2])[:, None]
    parts.append(grid(Q, UV["collar"](along, .1 + run[None]), [0, 0, sum(COLLAR) / 2]))
    return parts


def metal(c, colour, rough, marks, mask=1.0):
    """Cast grey steel: slightly mottled, satin and lightly scratched."""
    cloud, fine = c.clouds(2.0), c.noise(.045)
    c.paint(colour * (1 + .10 * cloud + .05 * fine)[..., None], rough=rough + .05 * cloud + .02 * fine, metal=1, mask=mask)
    c.height += .0011 * fine + .0030 * c.noise(.35)
    m = c.scratches(marks, 1.6, .0022, 0, 6.3)
    c.tint(1 + .16 * m)


def paint_metal(kind, wide, tall, px, marks):
    c = Canvas(wide, tall, px, wrap=kind == "pommel")
    metal(c, GREY * (1.0 if kind != "collar" else 1.15), .40, marks)
    if kind == "guard":
        s = c.s - 11.2
        # Worn bright along every bevel and at the tips.
        ring = np.array([0, 1.02, 1.02 + 1.61, 2 * 1.02 + 1.61, 2 * 1.02 + 1.61 + .78])
        edges = np.concatenate([ring, ring + ring[-1]])
        for e in edges:
            k = np.exp(-((c.t - .1 - e) / .05) ** 2) * smooth(-.7, .6, c.noise(.8) + .3)
            c.tint(1 + .55 * k)
            c.rough -= .10 * k
        c.tint(1 + .25 * smooth(9.4, 10.8, np.abs(s)))
        c.shade *= .55 + .45 * smooth(2.2, 3.6, np.abs(s) + 2.6 * (np.abs(c.t - c.tall / 2) > 0))
    if kind == "pommel":
        # Bright on the rim, grimy where it meets the grip.
        rim = np.exp(-((c.s - 4.15) / .10) ** 2)
        c.tint(1 + .5 * rim)
        c.rough -= .08 * rim
        c.paint([.05, .05, .045], rough=.6, mask=.55 * smooth(2.6, 1.7, c.s))
    c.cavities(.10, 1.4)
    return c


# ---------- blade ----------

TIP = 11.5
ROW = 2.8
CUT = BLADE / 2


def width(q):
    k = np.clip((q - (BLADE - TIP)) / TIP, 0, 1)
    return (2.62 - .52 * np.clip(q, 0, BLADE - TIP) / (BLADE - TIP)) * np.clip(1 - k ** 1.55, 0, 1) ** .96


def thick(q):
    return (.36 - .10 * q / BLADE) * (1 - .72 * smooth(BLADE - TIP, BLADE, q) ** 1.4)


def blade():
    zs = np.concatenate([[-.3, 0], np.linspace(4, CUT, 6), np.linspace(CUT, BLADE - TIP, 7)[1:], BLADE - TIP * (1 - np.linspace(0, 1, 15)[1:] ** .82)])
    parts = []
    for part, name in ((zs[zs <= CUT + 1e-6], "blade_a"), (zs[zs >= CUT - 1e-6], "blade_b")):
        rows = []
        for q in part:
            w, t = float(width(max(q, 0))), float(thick(max(q, 0)))
            t *= min(1, w / .55 + .05)
            # A raised ridge down the middle, hollow faces and a sharpened edge.
            half = [(w, 0), (w * .84, t * .30), (w * .45, t * .56), (min(.075, w * .3), t), ]
            rows.append([(-x, y, q) for x, y in half] + [(x, y, q) for x, y in half[::-1]])
        P = np.array(rows)
        uv = UV[name](np.maximum(P[..., 2], 0), ROW - P[..., 0])
        front = grid(P + [0, 0, SEAT], uv, P * [0, 0, 1] + [0, 0, SEAT])
        parts += [front, turn_round(front)]
    P, uv, T = join(parts)
    return P - [0, 0, HALF], uv, T


def paint_blade():
    c = Canvas(BLADE, 2 * ROW, 80)
    q, x = c.s, ROW - c.t
    w = np.maximum(width(q), .05)
    k = np.abs(x) / w
    brushed = c.noise(1.8, .013) * .6 + c.noise(.6, .012) * .4
    cloud = c.clouds(8)
    c.paint(STEEL * (1 + .05 * cloud + .035 * brushed)[..., None], rough=.20 + .03 * cloud + .02 * brushed, metal=1)
    c.height += .0004 * brushed
    # The hollow faces are a touch darker, the ridge and the sharp edges shine.
    face = smooth(.10, .16, np.abs(x)) * smooth(.86, .80, k)
    c.tint(1 - .20 * face)
    c.rough += .06 * face
    ridge = np.exp(-(x / .075) ** 2)
    c.tint(1 + .30 * ridge)
    edge = smooth(.83, .87, k)
    c.tint(1 + .18 * edge)
    c.rough -= .05 * edge
    # Small nicks from many fights.
    nick = np.exp(-((1 - k) * w / .05) ** 2) * smooth(.75, 1.2, c.noise(.22, 2.0))
    c.tint(1 - .45 * nick)
    marks = c.scratches(520, 3.0, .0028, .35, 1.4)
    c.tint(1 + .10 * marks)
    c.rough += .05 * marks
    c.shade *= .55 + .45 * smooth(0, 1.4, q)
    c.cavities(.10, 1.1)
    return c


# ---------- scabbard ----------

LONG, WIDE, DEEP = BLADE + 2.2, 3.32, 1.12
POINT = 11.5
THROAT = 3.4
LOOPS = ((9.0, 12.4), (38.0, 41.4))   # the green straps, measured from the mouth
SIDES = 25


def sheath_width(q):
    k = np.clip((q - (LONG - POINT)) / POINT, 0, 1)
    return (1 - .13 * np.clip(q / (LONG - POINT), 0, 1)) * np.clip(1 - k ** 1.45, 0, 1) ** .95


def sheath_ring(k, extra=0.0):
    """Outline of the scabbard: two softly curved faces that meet at seams along the edges."""
    q = np.linspace(-np.pi / 2, np.pi / 2, SIDES)
    x = np.sin(q)
    y = np.cos(q) ** 1.15
    rx, ry = WIDE * k + extra, DEEP * min(1.0, k ** .6) + extra
    front = np.stack([x * rx, y * ry + .10 * min(1, k * 3)], 1)
    back = (front * [1, -1])[::-1]
    return np.concatenate([front, back[:]])


ACROSS = 7.6


def scabbard():
    rows = [(0, 0, .10, "steel"), (.12, 0, .16, "steel"), (THROAT - .35, 0, .14, "steel"), (THROAT - .22, 0, .20, "steel"), (THROAT - .04, 0, .18, "steel"), (THROAT, 0, .0, "steel")]
    q = [THROAT]
    for a, b in LOOPS:
        q += [a, b]
    q = np.unique(np.concatenate([q, np.linspace(THROAT, LONG - POINT, 13), LONG - POINT * (1 - np.linspace(0, 1, 13) ** .85)]))
    half = np.linspace(0, ACROSS, SIDES)
    v = np.concatenate([half, half[::-1]])
    base = lambda at, e: np.column_stack([sheath_ring(max(float(sheath_width(at)), .004), e), np.full(2 * SIDES, at)])
    parts = []

    def shell(P, name, along, across=None):
        P = np.array(P)
        P[..., 2] += SEAT - .1
        # The two faces are separate strips, so the seams stay crisp.
        for side in (slice(0, SIDES), slice(SIDES, None)):
            uv = UV[name](np.asarray(along)[:, None], (v if across is None else across)[None, side])
            parts.append(grid(P[:, side], uv, P[:, side] * [0, 0, 1]))
        ends = [P[:, SIDES - 1:SIDES + 1], P[:, [-1, 0]]]
        for e in ends:
            uv = UV[name](np.asarray(along)[:, None], np.array([[.06, .16]]))
            parts.append(grid(e, uv, P.mean(1, keepdims=True)))
    shell([base(a, e) for a, _, e, _ in rows], "throat", [.1 + r[0] for r in rows], v / ACROSS * 7.4 + .1)
    first = q[q <= CUT - 1e-6].tolist() + [CUT]
    second = [CUT] + q[q > CUT + 1e-6].tolist()
    shell([base(a, 0) for a in first], "sheath_a", first)
    shell([base(a, 0) for a in second], "sheath_b", second)
    # Two green straps wound round the scabbard.
    for a, b in LOOPS:
        m = [(a, -.05), (a, .17), (a + .12, .24), (b - .12, .24), (b, .17), (b, -.05)]
        shell([base(at, e) for at, e in m], "loop", [.1, .3, .42, 3.3, 3.42, 3.62], v / ACROSS * 7.4 + .1)
        # A square steel slider on the front of each strap.
        w, h, r, t = 1.55, (b - a) / 2 + .42, .30, .20
        z0, y0 = (a + b) / 2 + SEAT - .1, DEEP + .36
        for turned in (False, True):
            piece = []
            for x1, x2, z1, z2 in ((-w, w, -h, -h + 2 * r), (-w, w, h - 2 * r, h), (-w, -w + 2 * r, -h + 2 * r, h - 2 * r), (w - 2 * r, w, -h + 2 * r, h - 2 * r), (-.22, .22, -h + 2 * r, h - 2 * r)):
                o = np.array([(x1, z1), (x2, z1), (x2, z2), (x1, z2), (x1, z1)])
                c = o[:-1].mean(0)
                lay = [(1, -.42), (1, t * .4), (None, t), (0, t)]
                G = []
                for k, y in lay:
                    p = c + (o - c) * (1 - .09 / np.maximum(np.abs(o - c), .09)) if k is None else c + (o - c) * k
                    drop = DEEP * (1 - np.cos(np.arcsin(np.clip(p[:, 0] / WIDE, -1, 1))) ** 1.15)
                    G.append(np.column_stack([p[:, 0], y0 + y - drop, z0 + p[:, 1]]))
                G = np.array(G)
                piece.append(grid(G, UV["slider"](2.0 + G[..., 0], 2.6 + G[..., 2] - z0), [c[0], y0 - .3, z0 + c[1]]))
            piece = join(piece)
            parts.append(turn_round(piece) if turned else piece)
    # The dark opening.
    ring = lambda k, e, at: np.column_stack([sheath_ring(k, e), np.full(2 * SIDES, at + SEAT - .1)])
    lip = np.array([ring(1, .10, 0), ring(.90, -.32, 0)])
    lip, hole = np.concatenate([lip, lip[:, :1]], 1), np.array([ring(.90, -.32, 0), ring(.88, -.34, 5), ring(.88, -.34, 5) * [.02, .02, 1]])
    hole = np.concatenate([hole, hole[:, :1]], 1)
    parts.append(grid(lip, np.broadcast_to(UV["throat"](.14, 3.0), (*lip.shape[:2], 2)), [0, 0, SEAT + 3]))
    p, uv, T = grid(hole, np.broadcast_to(UV["dark"](.5, .5), (*hole.shape[:2], 2)), [0, 0, SEAT + 2])
    parts.append((p, uv, T[:, ::-1]))
    P, uv, T = join(parts)
    return P - [0, 0, HALF], uv, T


def paint_sheath():
    c = Canvas(LONG, ACROSS, 82)
    q, t = c.s, c.t
    k = np.maximum(sheath_width(q), .02)
    x = (t / ACROSS - .5) * 2
    side = (1 - np.abs(x)) * ACROSS / 2 * k     # distance from the seam
    c.paint(RED * (1 + .20 * c.clouds(5) + .08 * c.noise(.05))[..., None], rough=.46 + .06 * c.clouds(2.5), metal=0)
    c.height += .0040 * c.noise(.10) + .0016 * c.noise(.045) + .006 * c.noise(.6)
    crack = np.exp(-(c.noise(.28, .20) / .07) ** 2) * smooth(.1, 1.0, c.noise(2.2))
    c.height -= .006 * crack
    c.tint(1 - .30 * crack)
    # A sewn seam runs along both edges and round the point.
    for d, deep in ((.52, .020), (.34, .008)):
        c.height -= deep * np.exp(-((side - d) / .045) ** 2)
    on = smooth(.30, .22, np.abs((q / .46) % 1 - .5))
    thread = np.exp(-((side - .52) / .040) ** 4) * on
    c.height += .024 * thread
    c.paint([.26, .060, .045], rough=.75, mask=.85 * thread)
    c.height += .020 * smooth(.50, .20, side)
    # Rubbed paler at the edges and the point, darker by the metal and the straps.
    rub = smooth(.35, 0, side) * smooth(-.5, .8, c.noise(1.1)) + .8 * smooth(LONG - 5, LONG - .5, q) * smooth(-.3, .8, c.noise(.7))
    c.paint([.31, .055, .045], rough=.60, mask=.60 * np.clip(rub, 0, 1))
    c.paint([.075, .010, .012], rough=.55, mask=.45 * smooth(.2, 1.3, c.clouds(4)))
    for a in (THROAT, *[v for p in LOOPS for v in p]):
        c.shade *= 1 - .55 * np.exp(-((q - a) / .28) ** 2)
        c.tint(1 - .35 * np.exp(-((q - a) / .35) ** 2))
    m = c.scratches(260, 2.6, .0040, 0, 2.6)
    c.paint([.30, .08, .07], rough=.62, mask=.40 * m)
    c.cavities(.10, 1.5)
    return c


def paint_loop():
    c = Canvas(3.8, 7.6, 82)
    a, b = c.s, c.t
    # Woven webbing: slanted ribs with a rolled edge.
    rib = np.sin((a * 5.2 + np.abs((b * 1.7) % 1 - .5) * 1.8) * 2 * np.pi)
    c.paint(OLIVE * (1 + .16 * c.clouds(1.5) + .16 * rib + .10 * c.noise(.05))[..., None], rough=.88, metal=0)
    c.height += .012 * rib + .004 * c.noise(.05)
    edge = np.minimum(a - .3, 3.42 - a)
    for d in (.30,):
        c.height -= .02 * np.exp(-((edge - d) / .05) ** 2)
        s = np.exp(-((edge - d) / .035) ** 4) * smooth(.30, .2, np.abs((b / .30) % 1 - .5))
        c.paint([.20, .23, .09], mask=.8 * s)
        c.height += .02 * s
    c.paint([.035, .040, .016], mask=.40 * smooth(.2, 1.2, c.clouds(1.6)))
    c.cavities(.08, 1.4)
    return c


def paint_dark():
    c = Canvas(1, 1, 60)
    c.paint([.004, .004, .004], rough=.9, metal=0)
    return c


def handle():
    return join(pommel() + grip() + guard())


if __name__ == "__main__":
    out = os.path.join(HERE, "output")
    os.makedirs(out, exist_ok=True)
    PX = {"blade": 80, "sheath": 82, "grip": 90, "loop": 82}
    done = paint_all([("blade", paint_blade), ("sheath", paint_sheath), ("grip", paint_grip), ("loop", paint_loop), ("dark", paint_dark), ("pommel", paint_metal, "pommel", 7.2, 15.4, 62, 90),
                      ("guard", paint_metal, "guard", 22.4, 7.1, 82, 260), ("collar", paint_metal, "collar", 3.4, 15.4, 62, 40), ("throat", paint_metal, "throat", 3.6, 7.6, 82, 60), ("slider", paint_metal, "slider", 4.0, 5.2, 82, 40)])
    atlas = Atlas(4096, 4096)
    y = 8
    UV["blade_a"] = atlas.place(done["blade"], 8, y, 0, CUT + .3)
    y += 2 * ROW * 80 + 14
    UV["blade_b"] = atlas.place(done["blade"], 8, y, CUT - .3)
    y += 2 * ROW * 80 + 14
    UV["sheath_a"] = atlas.place(done["sheath"], 8, y, 0, CUT + .3)
    y += ACROSS * 82 + 14
    UV["sheath_b"] = atlas.place(done["sheath"], 8, y, CUT - .3)
    y += ACROSS * 82 + 14
    x = 8
    for n, px in (("grip", 90), ("pommel", 62), ("collar", 62), ("loop", 82), ("throat", 82), ("slider", 82)):
        UV[n] = atlas.place(done[n], x, y)
        x += int(done[n].wide * px) + 16
    y += 970
    UV["guard"], UV["dark"] = atlas.place(done["guard"], 8, y), atlas.place(done["dark"], 1900, y)
    atlas.save(out, FILE)
    export(out, FILE, "Trunks' sword", {"handle": handle, "blade": blade, "scabbard": scabbard}, {"handle": 0.0, "blade": HALF, "scabbard": HALF})
    print(f"blade starts {SEAT:.1f}, reach {SEAT + BLADE:.1f}")
