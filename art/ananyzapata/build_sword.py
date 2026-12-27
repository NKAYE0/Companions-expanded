"""Builds the model and textures for Ananyzapata, Bishop Heahmund's sword. Run: python build_sword.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import LETTERS, Atlas, Canvas, arc, blur, export, grid, join, letter, rng, smooth, turn_round, turned  # noqa: E402

OUT = os.path.join(HERE, "output")
BLADE, GRIP, POMMEL = 90.0, 13.5, 8.0
BRASS, GOLD, STEEL = np.array([.53, .335, .135]), np.array([.68, .43, .16]), np.array([.56, .565, .58])
UV = {}  # where each painted surface ended up


# ---------- blade ----------

FLAT_END, TIP = 2.9, 15.0  # end of the square base, length of the point
GROOVE = (4.7, 60.0, 71.0)  # round start, start of the fade, end


def half_width(z):
    z = np.asarray(z, float)
    w = 2.72 - .13 * smooth(FLAT_END, FLAT_END + .35, z) - .80 * np.clip(z - 3, 0, None) / (BLADE - TIP - 3)
    k = np.clip((z - (BLADE - TIP)) / TIP, 0, 1)
    return w * np.clip(1 - k ** 1.75, 0, 1) ** .92


def half_thick(z):
    return (.32 - .13 * z / BLADE) * (1 - .62 * smooth(BLADE - TIP, BLADE, z))


def bevel_start(z):
    """Where the flat of the blade ends and the sharpened slope begins, as a share of the width."""
    return .965 - .415 * smooth(FLAT_END + .1, FLAT_END + 2.6, z) ** .55 + .03 * smooth(60, 80, z)


def groove_width(z):
    a, b, c = GROOVE
    open_ = np.sqrt(np.clip(1 - (1 - np.clip((z - a) / .95, 0, 1)) ** 2, 0, 1))
    return (.98 - .0045 * z) * open_ * np.sqrt(np.clip(1 - smooth(b, c, z), 0, 1))


BLADE_ROW = 2.8


def blade_uv(z, x):
    k = np.asarray(z) < BLADE / 2
    return np.where(k[..., None], UV["blade_a"](z, BLADE_ROW - x), UV["blade_b"](z, BLADE_ROW - x))


def blade():
    a, b, c = GROOVE
    zs = np.unique(np.round(np.concatenate([[0, 1.5, FLAT_END], FLAT_END + np.array([.1, .2, .35, .6, .9, 1.3]), a + .95 * (1 - np.cos(np.linspace(0, np.pi / 2, 9))),
                    np.linspace(a + 1.6, b, 12), [BLADE / 2], np.linspace(b, c, 10), BLADE - TIP * (1 - np.linspace(0, 1, 16) ** .8)]), 4))
    parts = []
    for part in (zs[zs <= BLADE / 2], zs[zs >= BLADE / 2]):
        rows = []
        for z in part:
            w, t, g = float(half_width(z)), float(half_thick(z)), float(groove_width(z))
            t *= min(1, w / .35)
            edge = .20 * (1 - float(smooth(FLAT_END, FLAT_END + .5, z)))
            bev = w * float(bevel_start(z))
            g = min(g, bev * .72)
            deep = .175 * min(1, g / .5)
            half = [(w, 0), (w, edge), (bev + (w - bev) * .5, t + (edge - t) * .5), (bev, t), ((bev + g) / 2, t), (g + .05 * min(1, g), t)]
            half += [(g * q, t - deep * (1 - q ** 2) ** .75) for q in (.97, .86, .66, .4, .15)]
            rows.append([(-x, y, z) for x, y in half] + [(0, t - deep, z)] + [(x, y, z) for x, y in half[::-1]])
        P = np.array(rows)
        front = grid(P - [0, 0, BLADE / 2], UV["blade_a" if part[0] < BLADE / 2 else "blade_b"](P[..., 2], BLADE_ROW - P[..., 0]), P * [0, 0, 1] - [0, 0, BLADE / 2])
        parts += [front, turn_round(front)]
    # Closes the end hidden inside the guard.
    ring = parts[0][0][:23]
    ring = np.concatenate([ring, ring[::-1] * [1, -1, 1]])
    cap = np.stack([ring, ring * [0, 0, 1]])
    parts.append(grid(cap, np.broadcast_to(UV["blade_a"](.3, 1.0), (2, len(ring), 2)), [0, 0, 0]))
    return join(parts)


def paint_blade():
    c = Canvas(BLADE, 2 * BLADE_ROW, 86)
    z, x = c.s, BLADE_ROW - c.t
    brushed = c.noise(1.6, .013) * .6 + c.noise(.5, .012) * .4
    cloud = c.clouds(7)
    w = np.maximum(half_width(z), .05)
    bevel = smooth(-.004, .004, np.abs(x) / w - bevel_start(z))
    g = groove_width(z)
    groove = smooth(-.03, .03, g - np.abs(x)) * (g > .02)
    c.paint(STEEL * (1 + .035 * cloud + .03 * brushed)[..., None], rough=.27 + .035 * cloud + .02 * brushed, metal=1)
    c.height += .0005 * brushed
    # The flat of the blade is darker and duller than the polished slopes.
    c.tint(1 - .20 * (1 - bevel) - .10 * groove)
    c.rough += .07 * (1 - bevel) + .05 * groove
    c.colour *= 1 - .06 * (1 - bevel)[..., None] * [1.0, .6, 0]
    edge = smooth(.93, .985, np.abs(x) / w) * smooth(FLAT_END, 6, z)
    c.tint(1 + .16 * edge)
    c.rough -= .06 * edge

    words = "IN NOMINE DOMINI +"
    size, gap = .92, .21

    def letters(pen):
        s = 9.2
        for ch in words:
            if ch == " ":
                s += .75
                continue
            letter(pen, ch, s, BLADE_ROW - size / 2, size, .125)
            s += (LETTERS[ch][0] + gap) * size
    text = c.mask(letters)
    worn = np.clip(.80 + .30 * c.noise(1.5), .45, 1)
    c.height -= .016 * blur(text, 1) * worn
    c.paint(STEEL * .16, rough=.52, mask=text * worn * .74)

    marks = c.scratches(420, 3.2, .0035, 0, 6.3)
    c.tint(1 + .10 * marks)
    fleck = np.exp(-(c.noise(.35) / .045) ** 2) * smooth(.45, 1.1, c.noise(2.5) + .3 * cloud)
    c.paint(STEEL * [.30, .27, .24], rough=.55, mask=fleck * .30)
    grime = smooth(4.4, 1.4, z) * (.45 + .3 * c.noise(.9))
    c.tint(1 - .45 * np.clip(grime, 0, 1))
    c.cavities(.10, 1.3)
    c.shade *= 1 - .22 * groove * smooth(.4, 1, np.abs(x) / np.maximum(g, .05))
    return c


# ---------- guard ----------

ARCH, REACH = 18.5, 8.95  # radius of the arch, length of each arm along it
FACE = 1.35  # half the height of the painted face


def guard_height(a):
    return 1.66 + .56 * (np.abs(a) / REACH) ** 2.3


def scallop(v):
    """The outline of the ends: two corners with a rounded lobe between them."""
    return .46 * np.abs(v) ** 5 + .27 * np.exp(-(v / .27) ** 2)


def guard_point(a, v, y):
    """Bends a flat strip into the arch. v runs from the hand side (-1) to the blade side (1)."""
    r = ARCH - v * guard_height(a) / 2
    return np.stack(np.broadcast_arrays(r * np.sin(a / ARCH), y, ARCH - r * np.cos(a / ARCH)), -1)


def guard_grid():
    a = np.concatenate([np.linspace(0, 7.4, 17), [7.9, 8.3, 8.6, 8.8, 8.89, REACH]])
    a = np.concatenate([-a[:0:-1], a])
    v = np.array([-1, -.95, -.86, -.72, -.58, -.44, -.30, -.15, 0, .15, .30, .44, .58, .72, .86, .95, 1])
    A, V = np.meshgrid(a, v, indexing="ij")
    A = A + np.sign(A) * scallop(V) * smooth(6.9, REACH, np.abs(A))
    y = .98 - .20 * np.abs(A) / REACH
    rim = np.maximum(np.abs(V) > .99, np.abs(np.broadcast_to(a[:, None], A.shape)) >= REACH)
    return A, V, y - .075 * rim


def guard():
    A, V, y = guard_grid()
    P = guard_point(A, V, y)
    centre = guard_point(A, 0, 0)
    front = grid(P, UV["guard"](A + 9.7, FACE + V * guard_height(A) / 2), centre)
    parts = [front, turn_round(front)]
    # The thickness of the bar, all the way round.
    for line, a, along in ((P[:, 0], A[:, 0], 0), (P[:, -1], A[:, -1], 0), (P[0], V[0], 1), (P[-1], V[-1], 1)):
        k = np.array([1, .5, 0, -.5, -1])
        strip = np.stack([np.stack([line[:, 0], line[:, 1] * q, line[:, 2]], 1) for q in k])
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line[:, [0, 2]], axis=0).T))]) if along else a + 9.7
        spot = np.stack([UV["edge"](run, 1.0 - line[:, 1] * q) for q in k])
        inside = np.broadcast_to(guard_point(a if not along else A[0 if line is P[0] else -1].mean() * .5, 0, 0), strip.shape) if not along else guard_point(np.sign(line[:, 0]) * 6.0, 0, 0)
        parts.append(grid(strip, spot, inside))
    return join(parts)


def metal_base(c, colour, wear=1.0):
    """Old cast brass: cloudy, softly dented and worn."""
    cloud, fine = c.clouds(2.5), c.noise(.05)
    c.paint(colour * (1 + .10 * cloud + .03 * fine)[..., None], rough=.30 + .05 * cloud + .02 * fine, metal=1)
    c.height += .004 * c.noise(.8) + .0012 * c.noise(.22) + .0004 * fine
    c.scratches(int(14 * c.wide * c.tall ** .5 * wear), 1.2, .003, 0, 6.3)


def patina(c, size, strength, dirt=(.10, .055, .022)):
    """Darkens the dips and brightens the high spots."""
    high = c.cavities(size, strength)
    low = 1 - c.shade
    c.paint(dirt, rough=.62, mask=np.clip(low * 1.25, 0, .92))
    c.metal -= .35 * np.clip(low, 0, 1)
    c.tint(1 + .22 * high)
    c.rough = np.clip(c.rough - .08 * high, .12, 1)


def paint_guard():
    c = Canvas(19.4, 2 * FACE, 110)
    metal_base(c, BRASS)
    a, r = c.s - 9.7, c.t - FACE
    words, size, gap = "ANANYZAPATA", 1.16, .355
    long = sum(LETTERS[ch][0] for ch in words) * size + gap * (len(words) - 1)

    def text(pen):
        s = 9.7 - long / 2
        for ch in words:
            letter(pen, ch, s, FACE - size / 2, size, .135)
            s += LETTERS[ch][0] * size + gap
        for side in (-1, 1):
            letter(pen, "+", 9.7 + side * 7.92 - .32, FACE - .53, 1.04, .19)
    m = c.mask(text)
    # Cut deep in the middle of each stroke, with a slightly raised lip where the chisel pushed the metal up.
    c.height += .012 * np.clip(blur(m, 7) - m, 0, 1) - .075 * blur(m, 2.2)
    rim = guard_height(a) / 2 - np.abs(r)
    c.height -= .018 * np.exp(-((rim - .10) / .03) ** 2)
    patina(c, .13, 2.6)
    c.paint(BRASS * .13, rough=.6, mask=.62 * m)
    c.tint(1 + .15 * np.exp(-(rim / .05) ** 2))
    return c


def paint_edge():
    c = Canvas(19.4, 2.0, 60)
    metal_base(c, BRASS * 1.04)
    patina(c, .2, 2)
    return c


# ---------- grip ----------

BANDS = ((1.5, 5.0), (6.75, 10.75))  # the two wire bindings, measured from the pommel
RIDGES = (5.95, 12.05)
AROUND = 9.0


def grip_radius(s):
    r = 1.235 + .335 * s / GRIP + .055 * np.sin(np.pi * s / GRIP) + .075 * smooth(6.60, 6.75, s)
    for a, b in BANDS:
        r = r + .05 * smooth(a - .02, a + .05, s) * smooth(b + .02, b - .05, s)
    for q in RIDGES:
        r = r + .055 * np.exp(-((s - q) / .085) ** 2)
    return r - .16 * smooth(.16, 0, s) ** 2


def grip():
    s = np.unique(np.round(np.concatenate([[0, .05, .16], np.linspace(.4, GRIP, 12)] + [[a - .05, a + .05, b - .05, b + .05] for a, b in BANDS] + [[q - .2, q - .09, q, q + .09, q + .2] for q in RIDGES]), 3))
    s = s[np.concatenate([[True], np.diff(s) > .03])]
    turn = np.linspace(0, 1, 29)
    r = grip_radius(s)[:, None]
    q = turn * 2 * np.pi
    P = np.stack(np.broadcast_arrays(np.cos(q) * r, np.sin(q) * r * .80, s[:, None] - GRIP / 2), -1)
    parts = [grid(P, UV["grip"](s[:, None], turn[None] * AROUND), P * [0, 0, 1])]
    for i, z in ((0, -1), (-1, 1)):
        cap = np.stack([P[i], P[i] * [.05, .05, 1]])
        parts.append(grid(cap, UV["grip"](np.array([[.1], [.6]]) if i == 0 else np.array([[13.4], [12.9]]), turn[None] * AROUND), [0, 0, 0]))
    return join(parts)


def paint_grip():
    c = Canvas(GRIP, AROUND, 105, wrap=True)
    s, t = c.s, c.t / AROUND
    grain, crease = c.noise(.05), c.clouds(1.1)
    c.paint(np.array([.040, .041, .044]) * (1 + .22 * crease + .10 * grain)[..., None], rough=.62 + .06 * crease, metal=0)
    c.height += .0022 * grain + .005 * c.noise(.18) + .010 * crease
    wrinkle = np.exp(-(c.noise(.30, 1.3) / .08) ** 2) * smooth(-.2, .8, c.noise(1.6))
    c.height -= .008 * wrinkle
    rub = smooth(.2, 1.2, crease + .4 * c.noise(.3)) * .5 + sum(np.exp(-((s - q) / .05) ** 2) for q in RIDGES) * .8
    c.paint([.115, .113, .112], rough=.50, mask=np.clip(rub, 0, 1) * .55)

    # Each binding is about forty turns of thin wire, with a few loose turns laid across the rest.
    for a, b in BANDS:
        band = smooth(a - .02, a + .02, s) * smooth(b + .02, b - .02, s)
        drift = .07 * np.sin(2 * np.pi * (t + a)) + .035 * c.noise(1.4, 3.0)
        phase = (s - a + drift) * 13 + t
        turn = np.floor(phase).astype(int)
        spread = rng.random(400)
        gap = np.where(spread < .11, .34, np.where(spread < .35, .16, .08))[turn % 400]
        shine = (.90 + .22 * rng.random(400))[turn % 400]
        side = np.abs(phase - turn - .5) * 2
        wire = np.sqrt(np.clip(1 - (side / (1 - gap)) ** 2, 0, 1))
        for n in range(3):
            mid, lean, start, length = a + .7 + (n + .3 + .4 * rng.random()) / 3 * (b - a - 1.2), (1 if n % 2 else -1) * (.5 + .5 * rng.random()), (n * .37 + .2 * rng.random()) % 1, .40 + .15 * rng.random()
            k = (t - start) % 1.0
            thick = .24 * np.sin(np.pi * np.clip(k / length, 0, 1)) ** .7
            line = s - (mid + lean * (k / length - .5))
            over = (np.abs(line) < thick) & (k < length)
            p2 = line * 13
            w2 = np.sqrt(np.clip(1 - ((np.abs(p2 - np.floor(p2) - .5) * 2) / .90) ** 2, 0, 1))
            rim = np.exp(-((np.abs(line) - thick) / .035) ** 2) * (k < length)
            wire = np.where(over, w2 * (1 - .8 * rim) + .15, wire * (1 - .9 * rim))
            shine = np.where(over, 1.05, shine)
        wire = np.clip(wire, 0, 1.15)
        tone = GOLD * [1.0, 1.02, 1.12] * (shine * (1 + .09 * c.clouds(1.8)))[..., None]
        c.paint(tone * (.34 + .66 * np.clip(wire, 0, 1))[..., None], rough=.30, metal=1, mask=band)
        c.height = c.height * (1 - band) + band * .045 * wire
        c.shade = c.shade * (1 - band) + band * np.clip(.34 + .8 * wire, 0, 1)
        for q in (a, b):
            c.shade *= 1 - .45 * np.exp(-((s - q) / .07) ** 2) * (1 - band)
    leather = 1 - c.metal
    d = c.height - blur(c.height, 9, True)
    c.shade *= np.clip(1 + np.minimum(d, 0) * 22 * leather, .3, 1)
    c.shade *= .55 + .45 * smooth(GRIP, GRIP - .7, s)
    return c


# ---------- pommel ----------

BALL, MIDDLE = 2.52, .05  # radius of the glass and the height of its centre
QUARTER, BAND = 2.60 * np.pi / 2, .84


def on_ball(d, r):
    return np.asarray(d, float) * np.asarray(r)[..., None] + [0, 0, MIDDLE]


def pommel():
    parts = []
    # The glass, in eight matching pieces.
    q = np.linspace(0, 1, 9)
    lon, lat = np.meshgrid(q, q)
    for i in range(4):
        for up in (1, -1):
            a, b = (i + lon) * np.pi / 2, lat * np.pi / 2 * up
            d = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)], -1)
            u = lon if i % 2 == 0 else 1 - lon
            parts.append(grid(on_ball(d, np.full(d.shape[:2], BALL)), UV["glass"](.1 + u * 3.8, .1 + lat * 3.8), [0, 0, MIDDLE]))

    # Three gold hoops, each made of four matching lengths.
    v = np.array([-.42, -.42, -.375, -.33, -.285, 0, .285, .33, .375, .42, .42])
    r = np.array([2.45, 2.60, 2.665, 2.665, 2.60, 2.625, 2.60, 2.665, 2.665, 2.60, 2.45])
    for along, across, side in (((1, 0, 0), (0, 0, 1), (0, 1, 0)), ((0, 1, 0), (0, 0, 1), (1, 0, 0)), ((1, 0, 0), (0, 1, 0), (0, 0, 1))):
        along, across, side = (np.array(k, float) for k in (along, across, side))
        for i in range(4):
            k = np.linspace(0, 1, 11)[:, None]
            t = (i + k) * np.pi / 2
            line = np.cos(t)[..., None] * along + np.sin(t)[..., None] * across
            P = line * r[None, :, None] + side * v[None, :, None] + [0, 0, MIDDLE]
            parts.append(grid(P, UV["band"](k * QUARTER, BAND / 2 + v[None]), [0, 0, MIDDLE]))

    # A flower with a ruby where the hoops cross, and small rubies round the outside.
    def stone(d, big):
        d = np.array(d, float) / np.linalg.norm(d)
        u = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0])
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        a = np.linspace(0, 2 * np.pi, 17 if big else 9)

        def disc(rings, name, half, scale):
            P = np.array([[d * h + (u * np.cos(t) + w * np.sin(t)) * k + [0, 0, MIDDLE] for t in a] for k, h in rings])
            spot = np.array([[UV[name](half + k * scale * np.cos(t), half + k * scale * np.sin(t)) for t in a] for k, h in rings])
            parts.append(grid(P, spot, [0, 0, MIDDLE]))
        if big:
            disc([(.64, 2.50), (.62, 2.66), (.52, 2.72), (.36, 2.72), (.33, 2.84), (.27, 2.86), (.25, 2.78), (0, 2.78)], "flower", .7, 1)
            disc([(.265, 2.78), (.25, 2.87), (.20, 2.95), (.11, 3.0), (0, 3.02)], "ruby", .5, 1.6)
        else:
            disc([(.20, 2.60), (.19, 2.71), (.145, 2.73), (.13, 2.69), (0, 2.69)], "flower", .7, .33 / .20)
            disc([(.135, 2.69), (.11, 2.77), (0, 2.81)], "ruby", .5, 3.0)
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
        stone(d, True)
    for x in (1, -1):
        for z in (1, -1):
            stone((x, 0, z), False)

    # The ringed neck that meets the grip, and the capped ruby at the end.
    top = POMMEL / 2
    neck = [(2.35, 0), (2.36, .80), (2.44, .98), (2.56, 1.10), (2.72, 1.17), (2.90, 1.17), (3.04, 1.09), (3.12, .94), (3.18, .90), (3.24, .95), (3.33, 1.08), (3.45, 1.14), (3.60, 1.12), (3.70, 1.02), (3.78, .95), (top, .97), (top, 0)]
    parts.append(turned(neck, lambda s, t: UV["brass"](s, t + .1), 24))
    low = [(-3.42, 0), (-3.42, .50), (-3.40, .60), (-3.32, .68), (-3.18, .73), (-3.04, .72), (-2.95, .64), (-2.90, .62), (-2.85, .70), (-2.76, .80), (-2.64, .84), (-2.52, .82), (-2.40, .70), (-2.30, 0)]
    parts.append(turned(low, lambda s, t: UV["collar"](s, t), 20))
    a = np.linspace(0, 2 * np.pi, 17)
    dome = [(.53, -3.36), (.50, -3.55), (.41, -3.72), (.27, -3.85), (.12, -3.91), (0, -3.92)]
    P = np.array([[(np.cos(t) * r, np.sin(t) * r, z) for t in a] for r, z in dome])
    parts.append(grid(P, np.array([[UV["ruby"](.5 + r * .8 * np.cos(t), .5 + r * .8 * np.sin(t)) for t in a] for r, z in dome]), [0, 0, 0]))
    return join(parts)


def paint_glass():
    c = Canvas(4, 4, 105)
    cloud, small = c.clouds(1.6), c.clouds(.5)
    vein = np.exp(-(c.clouds(1.1) / .10) ** 2) * smooth(-.4, .7, c.noise(.9))
    mix = smooth(-.8, .9, cloud + .4 * small)[..., None]
    c.paint(np.array([.006, .022, .036]) * (1 - mix) + np.array([.022, .088, .125]) * mix, rough=.07 + .02 * small, metal=0)
    c.paint([.11, .22, .25], mask=.36 * vein)
    c.paint([.09, .07, .045], mask=.22 * smooth(.5, 1.2, c.noise(1.3)))
    # The hoops cast a soft shadow on the glass beside them.
    near = np.minimum(np.minimum(c.s - .1, 3.9 - c.s), c.t - .1)
    c.shade *= .35 + .65 * smooth(.30, .85, near)
    return c


def paint_band():
    c = Canvas(QUARTER, BAND, 115)
    metal_base(c, GOLD, .4)
    s, v = c.s, c.t - BAND / 2
    # A string of tiny beads along both edges.
    count = 34
    k = (s / QUARTER * count) % 1 - .5
    bead = np.sqrt(np.clip(1 - (k / .5) ** 2 - ((np.abs(v) - .352) / .062) ** 2, 0, 1))
    c.height += .055 * bead - .02 * np.exp(-((np.abs(v) - .27) / .02) ** 2)

    def art(pen):
        for mid in (.31, .69):
            x0 = mid * QUARTER
            for way in (-1, 1):
                for up in (-1, 1):
                    t = np.linspace(0, 1, 26)
                    ang = np.pi * (1.0 + 1.75 * t)
                    r = .125 * (1 - .68 * t)
                    x, y = .25 + np.cos(ang) * r, .085 + np.sin(ang) * r * .85
                    pen.stroke(np.stack([x0 + way * x, BAND / 2 + up * y], 1), .062, .034)
                    pen.dot(x0 + way * (.25 + np.cos(ang[-1]) * r[-1] * .3), BAND / 2 + up * .085, .030)
                pen.stroke([(x0 + way * .09, BAND / 2), (x0 + way * .17, BAND / 2), (x0 + way * .42, BAND / 2)], .075, .02)
                pen.dot(x0 + way * .505, BAND / 2, .034)
            for q in range(8):
                pen.dot(x0 + np.cos(q * np.pi / 4) * .088, BAND / 2 + np.sin(q * np.pi / 4) * .088, .030)
            pen.dot(x0, BAND / 2, .045)
    m = c.mask(art)
    field = smooth(.265, .235, np.abs(v)) * smooth(.60, .68, s) * smooth(.60, .68, QUARTER - s)
    c.height += -.030 * field + .058 * np.sqrt(blur(m, 1.6)) * field
    patina(c, .07, 2.4)
    return c


def paint_flower():
    c = Canvas(1.4, 1.4, 125)
    metal_base(c, GOLD, .4)
    x, y = c.s - .7, c.t - .7
    r, a = np.hypot(x, y), np.arctan2(y, x)
    petals = np.abs(np.cos(a * 4))
    edge = .40 + .17 * petals ** .6
    petal = smooth(.02, -.03, r - edge) * smooth(.30, .36, r)
    c.height += petal * (.05 * np.sqrt(np.clip(petals, 0, 1)) + .02) - .02 * np.exp(-((np.abs(np.sin(a * 4)) * r) / .02) ** 2) * petal
    bead = np.sqrt(np.clip(1 - (((a * 20 / 2 / np.pi) % 1 - .5) / .5) ** 2 - ((r - .30) / .042) ** 2, 0, 1))
    c.height += .04 * bead
    patina(c, .08, 2.2)
    return c


def paint_ruby():
    c = Canvas(1, 1, 110)
    r = np.hypot(c.s - .5, c.t - .5)
    c.paint(np.array([.16, .004, .006]) * (1 + .4 * c.clouds(.4))[..., None], rough=.06, metal=0)
    c.paint([.34, .012, .010], mask=.55 * smooth(.32, 0, np.hypot(c.s - .58, c.t - .60)))
    c.shade *= .35 + .65 * smooth(.47, .33, r)
    return c


def paint_brass(wide, tall, rope):
    c = Canvas(wide, tall, 110)
    metal_base(c, GOLD * .95)
    c.height += .0012 * c.noise(1.2, .02)
    if rope:
        # Fine slanted cuts round the lower ring.
        t = c.t
        ring = smooth(.95, 1.0, t) * smooth(1.52, 1.47, t)
        c.height += .022 * ring * np.abs(np.sin((c.s / (2 * np.pi * .84) * 30 + t * 2.2) * np.pi))
    patina(c, .10, 2.2)
    return c


# ---------- assembly ----------

def textures():
    atlas = Atlas(4096, 2048)
    b = paint_blade()
    UV["blade_a"] = atlas.place(b, 8, 8, 0, BLADE / 2 + .5)
    UV["blade_b"] = atlas.place(b, 8, 502, BLADE / 2 - .5, BLADE)
    c = paint_guard()
    UV["guard"] = atlas.place(c, 8, 1000)
    UV["grip"] = atlas.place(paint_grip(), 2170, 1000)
    UV["edge"] = atlas.place(paint_edge(), 8, 1320)
    UV["glass"] = atlas.place(paint_glass(), 8, 1470)
    c = paint_brass(7.5, 2.9, False)
    UV["brass"] = atlas.place(c, 460, 1470)
    UV["collar"] = atlas.place(paint_brass(5.4, 2.9, True), 1310, 1470)
    UV["band"] = atlas.place(paint_band(), 460, 1810)
    UV["flower"] = atlas.place(paint_flower(), 960, 1810)
    UV["ruby"] = atlas.place(paint_ruby(), 1160, 1810)
    os.makedirs(OUT, exist_ok=True)
    atlas.save(OUT, "ce_ananyzapata")


PLACE = {"grip": 0.0, "guard": GRIP / 2 + .72, "blade": GRIP / 2 + .1 + BLADE / 2, "pommel": -GRIP / 2 - POMMEL / 2 + .02}

if __name__ == "__main__":
    textures()
    export(OUT, "ce_ananyzapata", "Ananyzapata", {"pommel": pommel, "grip": grip, "guard": guard, "blade": blade}, PLACE)
