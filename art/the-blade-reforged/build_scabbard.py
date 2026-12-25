"""Builds the model and textures for the scabbard of The Blade Reforged. Run: python build_scabbard.py"""
import numpy as np
import build_sword as sword
from build_sword import BLADE, GRIP, H, PLACE, RUNES, W, Mask, grid_mesh, guard_edges, join, noise, rng, smooth, soften, star

# All sizes are in centimetres. S runs along the scabbard, from the blade's hidden end (0) past its tip (104).
GUARD_S = GRIP / 2 + 1.0 - (PLACE["blade"] - BLADE / 2)
END = 113.0
WIDTH = np.array([(0, 3.45), (14, 3.38), (60, 3.0), (93, 2.42), (97.3, 2.12), (102.7, 1.52), (105.4, 1.12), (108.1, 0.64), (109.6, 0.42), (111, 0.36)])
THICK = np.array([(0, 1.35), (60, 1.15), (93, 1.0), (97.3, 0.94), (102.7, 0.72), (105.4, 0.56), (108.1, 0.38), (109.6, 0.30), (111, 0.27)])


def follow(table, s):
    """A smooth line through a table of points."""
    x, y = table.T
    slope = np.gradient(y, x)
    s = np.clip(np.asarray(s, float), x[0], x[-1])
    i = np.clip(np.searchsorted(x, s, "right") - 1, 0, len(x) - 2)
    h = x[i + 1] - x[i]
    t = (s - x[i]) / h
    return ((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h * slope[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h * slope[i + 1])


def section(u):
    """The rounded outline of the body with a soft ridge down the middle."""
    u = np.abs(u)
    return 0.42 * (1 - u) + 0.58 * np.sqrt(np.clip(1 - u ** 8, 0, 1))


def surface(s, x, lift):
    """A point on the front of the scabbard, raised off the leather by lift. Also gives the distance across, for textures."""
    s, x, lift = np.broadcast_arrays(np.asarray(s, float), x, lift)
    w, t = follow(WIDTH, s), follow(THICK, s)
    u = np.clip(np.round(x / w, 6), -1, 1)
    y = section(u) * (t + lift)
    return np.stack([u * (w + lift), y, s - BLADE / 2], -1), np.sign(x) * (np.abs(x) + np.maximum(0, 0.5 * (t + lift) - y))


ACROSS = np.array([-1, -0.99, -0.96, -0.90, -0.78, -0.5, -0.2, 0, 0.2, 0.5, 0.78, 0.90, 0.96, 0.99, 1])

# ---------- where each area sits in the picture ----------
BODY_PX = (20, 158, 38)      # left, middle row, pixels per centimetre
PX = 80
THROAT_PX = (20, 670)        # left, row of the centre line
CHAPE_PX = (1130, 560)
PLATE_PX = (1130, 680)       # left, middle row
STRAP_PX = (376, 860)        # middle, middle row
STEEL_PX, GOLD_PX, DARK_PX = (3560, 330), (3560, 560), (3560, 800)
THROAT_S, CHAPE_S = 1.8, 89.8


def spot(corner, along, across):
    return np.stack(np.broadcast_arrays((corner[0] + along * PX) / W, (corner[1] + across * PX) / H), -1)


def body():
    s = np.concatenate([np.linspace(4.7, 14, 4), np.linspace(20, 88, 11), np.linspace(91, 97.4, 5)])
    P, V = surface(s[:, None], ACROSS * follow(WIDTH, s)[:, None], 0.0)
    left, mid, px = BODY_PX
    return grid_mesh(P, np.stack(np.broadcast_arrays((left + s[:, None] * px) / W, (mid - V * px) / H), -1), True)


# ---------- steel fittings ----------

def mouth(x):
    """The opening's edge, cut to fit round the guard."""
    return GUARD_S + guard_edges(np.abs(x))[2] + 0.10


STEM, HEAD, HEAD_TOP, HEAD_LOW, STEM_TOP, THROAT_END, BARB = 0.82, 2.55, 5.15, 6.75, 8.3, 11.9, 14.5


def throat_inner(s):
    """Inner edge of the steel: the mouth, then a round-headed keyhole."""
    s = np.asarray(s, float)
    xs = np.linspace(0, 3.8, 200)
    lip = np.interp(-s, -(mouth(xs) + 0.10), xs)
    head = HEAD * np.sqrt(np.clip(1 - ((HEAD_LOW - s) / (HEAD_LOW - HEAD_TOP)) ** 2, 0, 1))
    curl = STEM + (HEAD - STEM) * np.clip((STEM_TOP - s) / (STEM_TOP - HEAD_LOW), 0, 1) ** 2.2
    return np.where(s < HEAD_TOP, lip, np.where(s < HEAD_LOW, head, curl))


def throat_outer(s):
    w = follow(WIDTH, s)
    return np.where(s < THROAT_END, w, STEM + (w - STEM) * np.clip((BARB - s) / (BARB - THROAT_END), 0, 1) ** 2.1)


CH_STEM, CH_HEAD, CH_BARB, CH_START, CH_NECK, CH_LOW, CH_TOP = 0.52, 1.22, 90.2, 93.0, 95.0, 96.0, 97.0


def chape_inner(s):
    s = np.asarray(s, float)
    head = CH_HEAD * np.sqrt(np.clip(1 - ((s - CH_LOW) / (CH_TOP - CH_LOW)) ** 2, 0, 1))
    curl = CH_STEM + (CH_HEAD - CH_STEM) * np.clip((s - CH_NECK) / (CH_LOW - CH_NECK), 0, 1) ** 2.2
    return np.where(s < CH_LOW, curl, head)


def chape_outer(s):
    w = follow(WIDTH, s)
    return np.where(s > CH_START, w, CH_STEM + (w - CH_STEM) * np.clip((s - CH_BARB) / (CH_START - CH_BARB), 0, 1) ** 1.9)


def plate(s, inner, outer, lift, trim, corner, start):
    """A raised steel plate between two edges, on both halves of the front."""
    parts = []
    w = follow(WIDTH, s)
    lo, hi = np.minimum(inner(s), outer(s)), outer(s)
    rim = np.minimum(lo + trim, (lo + hi) / 2)
    open_ = hi < w - 1e-6
    # The columns follow the leather's, so the steel bends in the same places.
    spread = np.clip(ACROSS[8:] * w[:, None], rim[:, None], hi[:, None])
    X = np.concatenate([lo[:, None], lo[:, None], rim[:, None], spread, hi[:, None]], 1)
    L = np.full(X.shape, lift)
    L[:, 0] = -0.05
    L[:, -1] = np.where(open_, -0.05, lift)
    for way in (1, -1):
        P, V = surface(s[:, None], X * way, L)
        parts.append(grid_mesh(P, spot(corner, s[:, None] - start, -np.abs(V)), way > 0))
    return join(parts)


def throat():
    s = np.concatenate([np.linspace(2.4, 4.5, 6), [4.8, HEAD_TOP - 0.001], HEAD_LOW - (HEAD_LOW - HEAD_TOP) * np.cos(np.linspace(0.12, np.pi / 2, 8)), [HEAD_LOW + 0.02, 6.95, 7.25, 7.6, STEM_TOP, 10.2],
                        THROAT_END + (BARB - THROAT_END) * np.array([0, 0.02, 0.10, 0.22, 0.38, 0.60, 0.80, 1.0])])
    return plate(s, throat_inner, throat_outer, 0.26, 0.24, THROAT_PX, THROAT_S)


def chape():
    s = np.concatenate([CH_BARB + (CH_START - CH_BARB) * np.array([0, 0.2, 0.42, 0.62, 0.78, 0.9, 0.98, 1.0]), [94.0, CH_NECK, 95.4, 95.7, 95.9, CH_LOW - 0.02],
                        CH_LOW + (CH_TOP - CH_LOW) * np.sin(np.linspace(0, np.pi / 2, 8)), [98.3, 100, 101.8, 103.6, 105.4, 107, 108.4, 109.6, 110.6]])
    return plate(s, chape_inner, chape_outer, 0.11, 0.10, CHAPE_PX, CHAPE_S)


def lip():
    """The gold rim of the opening and the dark hollow inside it. Goes all the way round."""
    u = np.concatenate([ACROSS, -ACROSS[1:]])
    front = np.concatenate([np.ones(len(ACROSS)), -np.ones(len(ACROSS) - 1)])
    x = u * 3.45
    rows, uvs = [], []
    run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), 0.05))])
    for lift, drop, gold in [(0.20, 0.42, 1), (0.36, 0.38, 1), (0.40, 0.20, 1), (0.36, 0.03, 1), (0.26, 0.0, 1), (-0.24, 0.0, 1), (-0.30, 0.10, 1), (-0.30, 0.10, 0), (-0.30, 4.0, 0), (-1.0, 4.0, 0)]:
        P, _ = surface(5.0, x, lift)
        P = P * np.stack([np.ones(len(u)), front, np.ones(len(u))], 1)
        P[:, 2] = mouth(u * 3.6) + drop - BLADE / 2
        if lift == -1.0:
            P[:, :2] = 0
        rows.append(P)
        base = GOLD_PX if gold else DARK_PX
        uvs.append(np.stack([(base[0] + (run * 20 if gold else run * 4)) / W, np.full(len(u), (base[1] + (lift + drop) * 60 * gold) / H)], 1))
    # The gold and dark halves meet on the same line, so they are built apart to keep their textures clean.
    rows, uvs = np.array(rows), np.array(uvs)
    return join([grid_mesh(rows[:7], uvs[:7]), grid_mesh(rows[7:], uvs[7:])])


def frame(outer, inner, y, half):
    """A flat ring of metal lying along the scabbard."""
    loops = []
    for line, side in ((outer, 1), (inner, 1), (inner, -1), (outer, -1), (outer, 1)):
        line = np.concatenate([line, line[:1]])
        loops.append(np.stack([line[:, 0], y(line[:, 0]) + side * half, line[:, 1] - BLADE / 2], 1))
    P = np.array(loops)
    around = np.linspace(0, 200, P.shape[1])
    UV = np.stack([np.broadcast_to((STEEL_PX[0] + around) / W, P.shape[:2]), np.broadcast_to(((STEEL_PX[1] + 24 * np.arange(5)) / H)[:, None], P.shape[:2])], 2)
    mesh = grid_mesh(P, UV)
    a, b = outer - outer.mean(0), np.roll(outer, -1, 0) - outer.mean(0)
    return mesh if (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() > 0 else (mesh[0], mesh[1], mesh[2][:, ::-1])


def fan_ring(length, base, wide, bulge, wall):
    """Outline of a small fan-shaped ring and its opening, starting at 0 and pointing along the first axis."""
    k = np.linspace(-1, 1, 9)
    out = np.concatenate([[(0, -base)], [(length * 0.5, -base - (wide - base) * 0.32)], np.stack([length + bulge * (1 - k ** 2), k * wide], 1), [(length * 0.5, base + (wide - base) * 0.32)], [(0, base)]])
    inside = np.concatenate([[(wall * 2.2, -0.02)], [(length * 0.55, -max(0.05, base + (wide - base) * 0.30 - wall))], np.stack([length - wall + bulge * 0.8 * (1 - k ** 2), k * (wide - wall * 1.5)], 1), [(length * 0.55, max(0.05, base + (wide - base) * 0.30 - wall))], [(wall * 2.2, 0.02)]])
    return out, inside


def rings():
    """The open fan at the very tip and the two small loops by the mouth."""
    flat = lambda x: np.zeros_like(x)
    parts = []
    out, inside = fan_ring(2.75, 0.34, 1.12, 0.30, 0.24)
    parts.append(frame(out[:, ::-1] + [0, 109.95], inside[:, ::-1] + [0, 109.95], flat, 0.24))
    for way, s in ((1, 4.6), (-1, 10.2)):
        out, inside = fan_ring(0.80, 0.26, 0.62, 0.26, 0.17)
        edge = follow(WIDTH, s) + 0.18
        parts.append(frame(out * [way, 1] + [way * edge, s], inside * [way, 1] + [way * edge, s], flat, 0.15))
    return join(parts)


# ---------- rune plate and straps ----------

RUNE = (30.0, 58.2)
MIDDLE = sum(RUNE) / 2


def rune_half(s):
    """Half width of the rune plate: flared ends and a small diamond in the middle."""
    s = np.asarray(s, float)
    d, e = np.abs(s - MIDDLE), (RUNE[1] - RUNE[0]) / 2 - np.abs(s - MIDDLE)
    wide = 0.70 + 0.30 * np.clip(1 - e / 1.1, 0, 1) ** 2
    return np.where(d < 1.25, np.maximum(0.28, 0.80 * (1 - d / 1.25)), wide)


def rune_plate():
    d = np.array([0, 0.3, 0.6, 0.8, 1.0, 1.24, 1.26, 5, 9, 12.9, 13.2, 13.5, 13.75, 13.95, 14.1])
    s = MIDDLE + np.concatenate([-d[:0:-1], d])
    s = np.concatenate([s[:1], s, s[-1:]])
    k = np.array([-1, -1, -0.5, 0, 0.5, 1, 1])
    L = np.full((len(s), 7), 0.15)
    L[:, (0, -1)] = -0.05
    L[(0, -1), :] = -0.05
    P, V = surface(s[:, None], k * rune_half(s)[:, None], L)
    # The ends bulge out a little.
    P[..., 2] += np.sign(s - MIDDLE)[:, None] * np.clip((np.abs(s - MIDDLE) - 12.9) / 1.2, 0, 1)[:, None] ** 2 * 0.22 * (1 - k ** 2)
    return grid_mesh(P, spot(PLATE_PX, s[:, None] - RUNE[0], -V), True)


def straps():
    parts = []
    for mid in (17.0, 34.0):
        w = float(follow(WIDTH, mid))
        s = mid + np.array([-1.0, -1.0, -0.92, 0.92, 1.0, 1.0])
        # The belt itself.
        P, V = surface(s[:, None], ACROSS * w, np.array([-0.05, 0.14, 0.20, 0.20, 0.14, -0.05])[:, None])
        parts.append(grid_mesh(P, spot(STRAP_PX, V, s[:, None] - mid), True))
        # Its pointed end, lying on top.
        x = np.array([0.50, 0.50, 0.75, 1.10, 1.6, 2.2, 2.7, 3.0, w * 0.96, w])
        half = np.array([0.02, 0.02, 0.52, 0.86, 0.90, 0.90, 0.90, 0.90, 0.90, 0.90])
        k = np.array([-1, -1, -0.92, 0.92, 1, 1])
        L = np.broadcast_to(np.array([0.15, 0.30, 0.34, 0.34, 0.30, 0.15]), (len(x), 6)).copy()
        L[0], L[-1] = 0.15, 0.19
        S = mid + half[:, None] * k
        P, V = surface(S, x[:, None], L)
        parts.append(grid_mesh(P, spot(STRAP_PX, V, S - mid)))
        # The keeper loop that holds the end down.
        x = np.array([2.62, 2.62, 2.68, 3.02, 3.08, 3.08])
        k = np.array([-1.12, -1.12, -1.0, 1.0, 1.12, 1.12])
        L = np.minimum(np.array([0.15, 0.44, 0.48, 0.48, 0.44, 0.15])[:, None], np.array([0.0, 0.40, 0.48, 0.48, 0.40, 0.0]))
        P, V = surface(mid + k, x[:, None], L)
        parts.append(grid_mesh(P, spot(STRAP_PX, V - 0.2, np.broadcast_to(k * 0.85, V.shape))))
        # The buckle and its pin.
        level = lambda x: surface(mid, x, 0.40)[0][:, 1]
        a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        round_ = lambda rx, rs, p: np.stack([1.85 + rx * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** p, mid + rs * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** p], 1)
        parts.append(frame(round_(0.62, 1.32, 0.5), round_(0.42, 1.10, 0.5), level, 0.11))
        pin = np.array([(1.35, 0.10), (2.40, 0.13), (2.40, -0.13), (1.35, -0.10)]) + [0, mid]
        parts.append(frame(pin, np.repeat(pin.mean(0)[None], 4, 0), lambda x: level(x) + 0.10, 0.06))
    return join(parts)


def turned(part):
    """The same part on the other side."""
    P, UV, T = part
    return P * [-1, -1, 1], UV, T


def scabbard():
    both = [f() for f in (body, throat, chape, rune_plate, straps)]
    return join(both + [turned(p) for p in both] + [lip(), rings()])


# ---------- textures ----------

SILVER, GOLD, INK = np.array([0.60, 0.605, 0.61]), np.array([0.66, 0.45, 0.17]), np.array([0.035, 0.037, 0.042])


def textures():
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    cloud, fine = soften(rng.normal(size=(H, W)), 14), soften(rng.normal(size=(H, W)), 1)
    cloud, fine = cloud / cloud.std() / 2, fine / fine.std() / 2
    brushed = np.cumsum(np.concatenate([rng.normal(size=(H, 60)), rng.normal(size=(H, W))], 1), 1)
    brushed = (brushed[:, 60:] - brushed[:, :-60]) / np.sqrt(60)

    # Leather: black with a fine pebbled grain. Everything else is drawn over it.
    pebble = noise(6, 6) * 0.5 + noise(3, 3) * 0.5
    pores = np.clip(noise(4, 4) - 0.75, 0, 1)
    patchy = noise(170, 60)
    colour = np.array([0.0125, 0.0125, 0.0138]) * (1 + 0.22 * pebble + 0.20 * patchy)[..., None]
    rough = 0.50 + 0.05 * pebble + 0.05 * patchy
    height = 0.50 * pebble - 0.8 * pores
    metal, dark = np.zeros((H, W)), 1 - 0.25 * pores

    # The ridge catches the light where it is worn, and the leather darkens beside the fittings.
    left, mid, px = BODY_PX
    b = yy < 316
    s, x = (xx - left) / px, (mid - yy) / px
    ridge = np.exp(-(x / 0.09) ** 2) * b
    colour += ridge[..., None] * 0.016 * (0.8 + 0.5 * patchy[..., None])
    rough -= 0.08 * ridge
    height += b * 1.6 * np.exp(-(x / 0.16) ** 2)
    near = np.zeros((H, W))
    for a, c in ((16.0, 18.0), (33.0, 35.0)):
        near = np.maximum(near, 1 - smooth(0, 0.7, np.maximum(a - s, s - c)))
    near = np.maximum(near, (1 - smooth(0, 0.5, np.abs(x) - rune_half(s))) * (s > RUNE[0] - 0.3) * (s < RUNE[1] + 0.3))
    near = np.maximum(near, (1 - smooth(0, 0.8, s - 14.0)) * (np.abs(x) > 0.6))
    dark *= 1 - 0.40 * near * b

    # Steel and gold areas.
    steel, gold, ink = np.zeros((H, W)), Mask(), Mask()
    boxes = ((0, THROAT_PX[1] - 350, 1110, THROAT_PX[1] + 14), (1112, CHAPE_PX[1] - 226, 3500, CHAPE_PX[1] + 14), (1112, PLATE_PX[1] - 100, 3500, PLATE_PX[1] + 100), (3520, 318, W, 540))
    for x0, y0, x1, y1 in boxes:
        steel[y0:y1, x0:x1] = 1
    edge = Mask()

    def trace(mask, corner, start, s, x, width):
        mask.line([(corner[0] + (a - start) * PX, corner[1] - c * PX) for a, c in zip(s, x)], width * PX)
    s = np.concatenate([[HEAD_TOP], HEAD_LOW - (HEAD_LOW - HEAD_TOP) * np.cos(np.linspace(0, np.pi / 2, 40)), np.linspace(HEAD_LOW, BARB, 60)])
    trace(gold, THROAT_PX, THROAT_S, s, throat_inner(s), 0.46)
    s = np.linspace(THROAT_END, BARB, 60)
    trace(gold, THROAT_PX, THROAT_S, s, throat_outer(s), 0.46)
    trace(gold, THROAT_PX, THROAT_S, [THROAT_END] * 2, [3.3, 4.6], 0.46)
    s = np.concatenate([np.linspace(CH_BARB, CH_LOW, 60), CH_LOW + (CH_TOP - CH_LOW) * np.sin(np.linspace(0, np.pi / 2, 40))])
    trace(edge, CHAPE_PX, CHAPE_S, s, chape_inner(s), 0.18)
    s = np.linspace(CH_BARB, CH_START, 60)
    trace(edge, CHAPE_PX, CHAPE_S, s, chape_outer(s), 0.18)

    # The rune plate: gold borders, then a moon, a leaf, six runes and a star, mirrored about the middle.
    left, mid = PLATE_PX

    def at(s, x):
        return left + (s - RUNE[0]) * PX, mid - x * PX
    half = (RUNE[1] - RUNE[0]) / 2
    for way in (-1, 1):
        d = np.concatenate([[1.27], np.linspace(1.3, 12.9, 10), np.linspace(13, half, 16)])
        side = [at(MIDDLE + way * a, float(rune_half(MIDDLE + way * a))) for a in d]
        low = [(a, 2 * mid - c) for a, c in side]
        k = np.linspace(1, -1, 14)
        gold.line(side + [at(MIDDLE + way * half, 1.0 * c) for c in k] + low[::-1], 0.20 * PX)
        t = np.linspace(np.radians(50), np.radians(310), 30)
        cx, cy = at(MIDDLE + way * 13.15, 0)
        outer = [(cx + way * np.cos(k) * -27, cy + np.sin(k) * 27) for k in t]
        inner = [(cx + way * (-10 - np.cos(k) * 20), cy + np.sin(k) * 21) for k in t[::-1]]
        ink.polygon(outer + inner)
        ink.polygon([at(MIDDLE + way * (12.15 + a), c) for a, c in ((-0.33, 0), (0, 0.13), (0.30, 0), (0, -0.13))])
        unit = 0.205
        for i, letter in enumerate("BNKODF"):
            place = 2.55 + i * 1.55
            for x0, y0, x1, y1 in RUNES[letter]:
                wide = max(max(q[0], q[2]) for q in RUNES[letter])
                ink.line([at(MIDDLE + way * (place + (q - wide / 2) * unit * 1.7), (2 - r) * -unit * 0.92) for q, r in ((x0, y0), (x1, y1))], 6.2)
                for q, r in ((x0, y0), (x1, y1)):
                    if r in (0, 4):
                        ink.line([at(MIDDLE + way * (place + (q + o - wide / 2) * unit * 1.7), (2 - r) * -unit * 0.92) for o in (-0.28, 0.28)], 4.2)
    cx, cy = at(MIDDLE, 0)
    ink.polygon(star(cx, cy, 30, 13, 8))
    shine = Mask()
    shine.polygon(star(cx, cy, 20, 8, 8))

    gold, ink, edge, shine = gold.array(), ink.array(), edge.array(), shine.array()
    gold[540:760, 3520:], gold[:318] = 1, 0
    ink = np.clip(ink - shine, 0, 1) * (1 - gold)
    on_plate = np.zeros((H, W))
    on_plate[PLATE_PX[1] - 100:PLATE_PX[1] + 100, 1112:3500] = 1
    m = np.maximum(steel, gold)
    tone = 0.62 + 0.05 * cloud + 0.035 * brushed + 0.36 * on_plate
    tone *= 1 - 0.10 * soften(edge, 2) + 0.25 * edge
    base = SILVER * tone[..., None]
    base = base * (1 - gold[..., None]) + GOLD * (0.96 + 0.10 * cloud + 0.05 * fine)[..., None] * gold[..., None]
    grime = np.clip(soften(gold, 4) - gold, 0, 1) * steel
    base = base * (1 - 0.55 * grime[..., None])
    base = base * (1 - ink[..., None]) + INK * ink[..., None]
    colour = colour * (1 - m[..., None]) + base * m[..., None]
    rough = rough * (1 - m) + (0.33 + 0.03 * cloud + 0.02 * brushed - 0.05 * gold - 0.04 * edge + 0.30 * ink + 0.12 * grime) * m
    height = height * (1 - m) + (0.05 * fine + 0.07 * brushed + 3.4 * soften(gold, 2) + 2.0 * soften(edge, 1) - 3.2 * soften(ink, 1)) * m
    metal = metal * (1 - m) + (1 - 0.75 * ink) * m
    dark = dark * (1 - m) + (1 - 0.45 * grime - 0.45 * soften(ink, 1)) * m

    # Straps: smoother leather with stitched edges and punched holes.
    cx, cy = STRAP_PX
    p = (np.abs(yy - cy) < 100) & (np.abs(xx - cx) < 372)
    stitch, hole = Mask(), Mask()
    for way in (-1, 1):
        stitch.line([(cx - 370, cy + way * 62), (cx + 370, cy + way * 62)], 3)
    for k in (-2.5, -1.5, -0.5):
        x, y, r = cx + k * PX, cy, 7
        hole.draw.ellipse([v * sword.SS for v in (x - r, y - r, x + r, y + r)], fill=255)
    stitch, hole = stitch.array(), hole.array()
    thread = stitch * (np.sin(xx * 2 * np.pi / 13) > -0.35)
    worn = smooth(66, 82, np.abs(yy - cy))
    colour[p] = (np.array([0.0165, 0.0162, 0.0170]) * (1 + 0.12 * pebble + 0.15 * cloud)[..., None] + 0.018 * thread[..., None] + 0.010 * worn[..., None])[p] * (1 - 0.8 * hole[p])[:, None]
    rough[p] = (0.46 + 0.04 * pebble + 0.05 * cloud)[p]
    height[p] = (0.30 * pebble - 2.2 * soften(stitch, 2) + 1.5 * thread - 5 * soften(hole, 1))[p]
    metal[p], dark[p] = 0, (1 - 0.7 * hole - 0.25 * stitch)[p]

    # The inside of the opening.
    colour[770:, 3520:], rough[770:, 3520:], metal[770:, 3520:], dark[770:, 3520:], height[770:, 3520:] = 0.004, 0.9, 0, 0.25, 0
    sword.save_textures("ce_reforged_scabbard", colour, height, rough, metal, dark)


if __name__ == "__main__":
    textures()
    sword.export("ce_reforged_scabbard", "Scabbard of The Blade Reforged", [("ce_reforged_scabbard", scabbard)], {"scabbard": PLACE["blade"]})
