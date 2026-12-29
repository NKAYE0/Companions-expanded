"""Builds the Guardian Shield model and its pictures. Run: python build_shield.py [--quick]"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from forge import Atlas, Canvas, blur, export, fill, follow, grid, join, paint_all, smooth, through, turn_round

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
UV = {}
WIDE, PAD = 45.0, .6            # half the width of the painted area, and a little spare past the middle line
BOSS, RING, FIELD, RIM = 13.2, 17.2, 38.3, 42.0
SPOKES = (30, 60, 120, 150)     # degrees away from the long bar; the ladder columns sit at 90
PLATE = (4.0, 27.0)             # the plain plates on the rim beside the bar


def spoke_width(r):
    r = np.asarray(r, float)
    return 1.35 + 1.0 * np.exp(-(r - RING) / 2.0) + 3.3 * np.clip((r - 21) / (FIELD - 21), 0, None) ** 2.4


def ladder_width(r):
    r = np.asarray(r, float)
    return 1.75 + .75 * (smooth(20.6, 20.3, r) + smooth(35.2, 35.5, r))


def front(r):
    return through(r, [0, 13, 17, 28, 38.3, 47], [4.2, 4.0, 3.85, 3.45, 3.0, 2.9])


def back(r):
    return through(r, [0, 13, 38.3, 47], [2.3, 2.2, 1.55, 1.5])


# ---------- painting ----------

DARK, BROWN, GOLD, BRIGHT = np.array([.034, .018, .010]), np.array([.19, .085, .028]), np.array([.60, .365, .110]), np.array([.86, .60, .26])


def even(n, c):
    """Makes the middle line match itself when the half is turned round."""
    k = np.exp(-(np.maximum(c.t - PAD, 0) / 2.5) ** 2)
    return n * (1 - k) + (n + n[:, ::-1]) / 2 ** .5 * k


def aged(c, dull=0.0, soft=lambda n, c: n):
    """Old gold: bright where hands rub it, nearly black in the dips."""
    cloud, fine = soft(c.clouds(9), c), soft(c.specks(.25), c)
    fine_dip = (c.height - blur(c.height, .16 * c.scale, c.wrap)) / .05
    wide_dip = (c.height - blur(c.height, .7 * c.scale, c.wrap)) / .12
    proud = np.clip(.62 + .55 * fine_dip + .50 * wide_dip + .09 * cloud + .02 * fine - .22 * dull, 0, 1.35)
    tone = np.where(proud[..., None] < .45, DARK + (BROWN - DARK) * smooth(0, .45, proud)[..., None], BROWN + (GOLD - BROWN) * smooth(.45, .82, proud)[..., None])
    tone = tone + (BRIGHT - tone) * (smooth(.85, 1.3, proud) * .75)[..., None]
    c.paint(tone * (1 + .06 * fine + .07 * cloud)[..., None], rough=.62 - .32 * smooth(.2, 1.1, proud), metal=.35 + .6 * smooth(.15, .6, proud))
    # Reddish brown grime left over in patches.
    c.paint([.25, .115, .045], rough=.55, mask=.38 * smooth(.2, 1.1, soft(c.clouds(5), c)) * smooth(1.1, .5, proud))
    c.height += .003 * fine
    c.cavities(.35, 1.6)


def groove(d, w):
    return np.exp(-(d / w) ** 2)


def braid(s, t, period, reach, thick, strands=3):
    """Strands woven over and under each other along s. Returns their height, from 0 to 1."""
    out = np.zeros(np.broadcast(s, t).shape)
    q = 2 * np.pi * s / period
    for i in range(strands):
        p = q + 2 * np.pi * i / strands
        slope = reach * np.cos(p) * 2 * np.pi / period
        d = np.abs(t - reach * np.sin(p)) / np.sqrt(1 + slope ** 2) / thick
        lift = .74 + .26 * np.cos(p * (1 if strands == 2 else 2) + (0 if strands == 2 else np.pi / 6))
        out = np.maximum(out, np.sqrt(np.clip(1 - d ** 2, 0, 1)) * lift)
    return out


def scales(along, across, pitch=2.0, wide=2.35, long=3.9):
    """Overlapping pointed scales that lie towards the rim. Returns their height."""
    k0 = np.floor(along / pitch)
    result = None
    for j in (0, 1):
        k = k0 - j
        q = (along - k * pitch) / long
        u = ((across / wide + .5 * (k % 2)) % 1 - .5) * 2
        half = np.clip(1 - (np.maximum(q - .47, 0) / .55) ** 1.75, 0, 1) ** .85
        inside = (np.abs(u) < half) & (q < 1.02)
        h = .24 * q + .10 * (1 - np.abs(u)) * smooth(1.1, .4, q) - .06 * smooth(.72, 1, np.abs(u) / np.maximum(half, .05))
        result = h if result is None else np.where(inside, h, result)
    return result


def paint_front():
    c = Canvas(2 * WIDE, WIDE + PAD, 22)
    x, y = c.s - WIDE, c.t - PAD
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x)) % 180
    rad = np.radians(a)
    h = np.zeros_like(r)
    # Dragon scales in the open fields.
    mid = np.floor(a / 30) * 30 + 15
    da = np.radians(a - mid)
    field = scales(r * np.cos(da) + 3.1 * (np.floor(a / 30) % 2), r * np.sin(da))
    h = np.where((r > RING) & (r < FIELD), field, h)
    spoke = np.zeros(r.shape, bool)
    for at in SPOKES:
        d = np.radians(a - at)
        u, v = r * np.cos(d), r * np.sin(d)
        inside = (np.abs(v) < spoke_width(r)) & (r > RING) & (r < FIELD) & (np.abs(d) < 1)
        # A slot with rounded ends holds the braid.
        near = np.hypot(v, u - np.clip(u, 19.6, 32.2))
        width = .78 + .20 * smooth(19, 33, u)
        slot = smooth(width + .10, width - .06, near)
        lip = groove(near - width - .13, .11)
        weave = braid(u, v / (width / .9), 4.4, .55, .235)
        g = .20 - .15 * slot + .13 * slot * weave + .05 * lip
        edge = spoke_width(r) - np.abs(v)
        g += .035 * groove(edge - .18, .10) - .035 * groove(edge - .42, .07)
        h = np.where(inside, g, h)
        spoke |= inside
    # The two ladder columns.
    d = np.radians(a - 90)
    u, v = r * np.cos(d), r * np.sin(d)
    inside = (np.abs(v) < ladder_width(r)) & (r > RING) & (r < FIELD) & (np.abs(d) < 1)
    rope = np.sqrt(np.clip(1 - ((np.abs(v) - 1.32) / .36) ** 2, 0, 1)) * (.72 + .28 * np.cos(2 * np.pi * (u / .55 + np.abs(v) / .9)))
    rung = .5 + .5 * np.cos(2 * np.pi * u / .82)
    bar = np.where(np.abs(v) < .96, .02 + .15 * rung ** .6 + .05 * groove(np.abs(v) - .48, .12), .05 + .17 * rope)
    for low, high in ((17.2, 20.4), (35.2, 38.3)):
        cu, half = u - (low + high) / 2, 1.38
        diamond = np.abs(cu) + np.abs(v)
        knot = .10 + .10 * groove(np.maximum(np.abs(cu), np.abs(v)) - half, .14) + .09 * groove(diamond - 1.45, .16) + .09 * groove(np.hypot(cu, v) - .62, .14) + .08 * groove(np.hypot(np.abs(cu) - .98, np.abs(v) - .98) - .2, .12)
        bar = np.where((u > low) & (u < high), knot, bar)
    h = np.where(inside, bar, h)
    # Knotwork panels on the ring round the boss, with plain blocks between them.
    ring = (r >= BOSS) & (r <= RING)
    s, t = rad * 15.2, r - 15.25
    part = (a - 15) % 30 - 15
    gap = np.minimum(np.abs(a - 45), np.abs(a - 135))
    panel = smooth(1.28, 1.16, np.abs(t)) * smooth(2.2, 2.8, gap) * smooth(7.3, 7.9, np.abs(a - 90)) * smooth(12.2, 12.8, np.minimum(a, 180 - a))
    weave = braid(s, t, 15.2 * np.pi / 14, .80, .22, 4)
    g = .16 - .13 * panel + .12 * panel * weave + .05 * groove(np.abs(t) - 1.62, .13) - .04 * groove(np.abs(t) - 1.38, .07)
    block = np.hypot((a - 90) * np.pi / 180 * 15.2, t)
    square = np.maximum(np.abs((a - 90) * np.pi / 180 * 15.2), np.abs(t))
    g = np.where(np.abs(a - 90) < 7.3, .09 + .09 * groove(square - 1.45, .13) + .08 * groove(block - .95, .13) + .10 * groove(block, .32)
                 + .07 * groove(np.hypot(np.abs((a - 90) * np.pi / 180 * 15.2) - 1.0, np.abs(t) - 1.0), .20), g)
    h = np.where(ring, g, h)
    # Two layers of long petals on the dome.
    for tip, start, shift in ((13.5, 9.5, 0), (12.6, 6.0, .5), (9.0, 3.5, 0)):
        n = 20
        u = ((a / 180 * n + shift) % 1 - .5) * 2
        h = np.where((r < BOSS) & (r > tip - 1.2), h - .05, h)
        end = tip - 1.05 * np.abs(u) ** 2.6
        inside = (r < end) & (r > start - .4)
        q = np.clip((r - start) / (tip - start), 0, 1)
        g = .10 + .13 * q + .10 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) - .05 * groove(end - r, .14)
        h = np.where(inside, g, h)
    # The small round cross in the middle.
    m = r < 3.75
    ax, ay = np.abs(x), np.abs(y)
    least = np.minimum(ax, ay)
    cross = smooth(.62, .52, least)
    q = np.hypot(ax - 1.62, ay - 1.62)
    g = .08 * groove(q - .30, .10) + .09 * groove(q - .72, .10) + .06 * groove(np.hypot(ax - .95, ay - .95), .12)
    g = np.where(cross > .5, .16 - .05 * groove(least - .30, .08) + .05 * groove(np.maximum(ax, ay) - .75, .12), g)
    g = np.where(r > 2.85, .15 + .09 * np.sqrt(np.clip(1 - ((r - 3.3) / .42) ** 2, 0, 1)) - .05 * groove(((a / 180 * 40) % 1 - .5) / 2.2, .10) * (np.abs(r - 3.3) < .3), g)
    h = np.where(m, g + .06, h)
    # The rim: a thin braid, then slanting feathers.
    e = r >= FIELD
    waves = 66
    thin = braid(rad * 39.35, r - 39.35, 39.35 * np.pi / waves, .33, .17, 2)
    g = .05 + .13 * thin + .10 * groove(np.abs(r - 39.35) - .72, .13)
    lean = a / 180 * 158 + .55 * (r - 41.1)
    tooth = lean % 1
    g = np.where(r > 40.25, .06 + .19 * smooth(0, .72, tooth) * smooth(1.0, .86, tooth) + .05 * np.sqrt(np.clip(1 - ((r - 41.2) / 1.1) ** 2, 0, 1)), g)
    h = np.where(e, g, h)
    # The plain plates beside the bar.
    side = np.minimum(a, 180 - a)
    plate = (r > 37.0) & (side < PLATE[1])
    d = np.minimum(np.minimum(r - 37.0, 43.4 - r), (PLATE[1] - side) * np.pi / 180 * 40)
    g = .22 + .012 * even(c.clouds(2.5), c) + .05 * groove(d - .30, .12) - .06 * groove(d - .62, .10) + .04 * groove(d - .95, .12) - .05 * groove(d - 1.25, .08)
    h = np.where(plate, g, h)
    c.height = h
    deep = np.where((r > RING) & (r < FIELD) & (h == field), smooth(.19, .05, h), 0)
    c.scratches(120, 1.6, .005)
    c.height += .010 * even(c.clouds(1.6), c)
    aged(c, soft=even)
    c.paint([.075, .032, .014], rough=.6, metal=.5, mask=.72 * deep)
    return c


def paint_back():
    c = Canvas(2 * WIDE, WIDE + PAD, 14.6)
    x, y = c.s - WIDE, c.t - PAD
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x)) % 180
    # Curved slats that overlap towards the middle.
    mid = np.where(a < 90, 45, 135)
    along = r * (1 - .10 * np.cos(np.radians(4 * (a - mid))) * .5)
    q = (along / 2.35) % 1
    h = .20 * q - .06 * groove(np.minimum(q, 1 - q), .07) + .008 * c.clouds(3)
    d = np.radians(a - 90)
    u, v = r * np.cos(d), r * np.sin(d)
    zig = np.abs(((u / 1.1) % 1) - .5) * 2
    column = .12 + .12 * groove(np.abs(v) - 1.5, .16) + .10 * groove(np.abs(v) - .15 - .75 * zig, .20) * (np.abs(v) < 1.2)
    column = np.where((u < 19.5) | (u > 35.6), .15 + .09 * groove(np.maximum(np.abs(v), np.abs(u - np.where(u < 28, 17.6, 37.2))) - 1.3, .15), column)
    h = np.where((np.abs(v) < 1.95) & (r > 14.6) & (np.abs(d) < 1), column, h)
    # Straps with a rivet at each end.
    strap = np.zeros_like(h)
    for at in STRAPS:
        e = np.radians(a - at)
        u, v = r * np.cos(e), r * np.sin(e)
        near = np.hypot(v, u - np.clip(u, 16.3, 36.2))
        on = (near < .95) & (np.abs(e) < 1)
        rivet = sum(.16 * np.sqrt(np.clip(1 - (np.hypot(u - p, v) / .42) ** 2, 0, 1)) - .06 * groove(np.hypot(u - p, v) - .50, .10) for p in (16.3, 36.2))
        h = np.where(on, .20 - .05 * smooth(.70, .95, near) + rivet, h)
        strap = np.maximum(strap, on)
    # The round plate in the middle.
    ring = (r > 11.2) & (r < 14.7)
    lean = (a / 180 * 46 + .30 * (r - 12)) % 1
    h = np.where(ring, .10 + .16 * np.sqrt(np.clip(1 - ((r - 13.7) / .75) ** 2, 0, 1)) + .10 * smooth(0, .7, lean) * smooth(1, .86, lean) * (np.abs(r - 12.2) < .62), h)
    n = 18
    w = np.abs(((a / 180 * n) % 1 - .5) * 2)
    ray = .12 - .10 * groove((1 - w) * r * np.pi / n / 2, .10) + .05 * smooth(5.5, 11, r) - .05 * groove(np.hypot(w * r * np.pi / n / 2, r - 10.3), .13)
    h = np.where(r <= 11.2, ray, h)
    b = np.radians(a)
    flower = sum(groove(r - rr * np.abs(np.cos(k * b)) ** .5, .16) for k, rr in ((4, 4.3), (4, 2.7))) + groove(r - 4.7, .18) + groove(r - 5.1, .12) + groove(r - 1.0, .16)
    h = np.where(r < 5.35, .06 + .09 * np.clip(flower, 0, 1.2), h)
    # The rim and its plates.
    tooth = (a / 180 * 158 + .55 * (r - 41.1)) % 1
    h = np.where(r > FIELD, .10 + .08 * groove(r - 39.0, .22) + .14 * smooth(0, .72, tooth) * smooth(1, .86, tooth) * (r > 40.0), h)
    side = np.minimum(a, 180 - a)
    d = np.minimum(np.minimum(r - 37.0, 43.4 - r), (PLATE[1] - side) * np.pi / 180 * 40)
    h = np.where((r > 37.0) & (side < PLATE[1]), .20 - .06 * groove(d - .62, .13) + .05 * groove(d - .28, .13) - .05 * groove(d - 1.2, .10), h)
    c.height = h + .012 * even(c.clouds(2), c)
    c.scratches(120, 1.8, .006)
    aged(c, .55, even)
    c.tint(.72 + .28 * np.maximum(strap, (r < 14.7) | (r > 37)))
    c.shade *= .75 + .25 * smooth(6, 16, r)
    return c


def paint_vine():
    """A long ribbed cord, for the twisting vines and horns."""
    c = Canvas(32, 3.8, 22, wrap=True)
    rib = (c.s / .30 + 2 * c.t / 3.8) % 1
    seam = (c.t / 3.8 * 3 + c.s / 9) % 1 - .5
    c.height = .030 * np.sqrt(np.clip(1 - ((rib - .5) / .52) ** 2, 0, 1)) + .015 * c.clouds(1.2) - .06 * groove(seam, .05)
    c.scratches(60, 1.2, .01)
    aged(c)
    return c


def paint_stem():
    """The bundle of smooth stems along the middle of the bar."""
    c = Canvas(24, 8.6, 22)
    across = c.t - 4.3 + .30 * np.sin(c.s / 3.1)
    q = (across / 1.42 + .5) % 1 - .5
    c.height = .30 * np.sqrt(np.clip(1 - (q / .52) ** 2, 0, 1)) + .02 * c.noise(4, .18) + .01 * c.clouds(1)
    c.scratches(80, 2, .012, 0, .6)
    aged(c)
    return c


def paint_plain():
    """Smooth worn metal for the bands and the pointed plates."""
    c = Canvas(14, 14, 22)
    c.height = .02 * c.clouds(3)
    # The left part is for the bands, with a raised lip along both edges. The right part is for the pointed plates.
    x, y = c.s, c.t - 7
    lip = np.minimum(x, 2.4 - x)
    c.height += np.where(x < 2.6, .06 * groove(lip - .22, .12) - .07 * groove(lip - .48, .08), 0)
    u = (x - 4) * 1.0
    d = np.minimum(np.minimum(u, 3.4 - np.abs(y) - .02 * u), (8.75 - u) * .56 - np.abs(y) + .2)
    c.height += np.where(x > 3, .06 * groove(d - .30, .12) - .08 * groove(d - .60, .09) + .05 * groove(d - .90, .11), 0)
    c.scratches(90, 2.0, .012)
    aged(c)
    c.paint(BRIGHT * .93, rough=.30, metal=1, mask=.30 * smooth(-.4, .8, c.clouds(6)) * smooth(-.03, .03, c.height - blur(c.height, .3 * c.scale) + .02))
    return c


def paint_grip():
    c = Canvas(27, 8.6, 18, wrap=True)
    c.height = .010 * c.clouds(2) + .004 * c.specks(.2)
    c.scratches(140, 3, .012, 0, .9)
    aged(c, .5)
    hand = np.exp(-((c.s - 13.5) / 5) ** 2)
    c.paint([.50, .31, .10], rough=.30, metal=1, mask=.6 * hand)
    return c


# ---------- shapes ----------

STRAPS = (14, 29, 44, 59, 74, 106, 121, 136, 151, 166)
face_uv = lambda P: UV["front"](P[..., 0] + WIDE, P[..., 1] + PAD)
rear_uv = lambda P: UV["back"](WIDE - P[..., 0], P[..., 1] + PAD)


def polar(r, degrees, z):
    a = np.radians(degrees)
    return np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), z), -1)


def lathe(profile, uv, out, steps=37, turn=(0, 180)):
    """Half of a round part from pairs of radius and height."""
    p = np.asarray(profile, float)
    P = polar(p[:, :1], np.linspace(*turn, steps)[None], p[:, 1:])
    return grid(P, uv(P), out)


def slab(outline, low, high, uv, inset=.12, up=1):
    """A raised flat shape with straight sides and a softened edge."""
    o = np.asarray(outline, float)
    mid = o.mean(0)
    n = len(o)
    d = np.roll(o, -1, 0) - np.roll(o, 1, 0)
    side = np.stack([d[:, 1], -d[:, 0]], 1) / np.linalg.norm(d, axis=1, keepdims=True)
    side *= np.sign(np.einsum("ij,ij->", side, o - mid))
    lift = lambda q, z: np.c_[q, z(q) if callable(z) else np.full(n, z)]
    top = lift(o - side * inset, high)
    T = fill(top[:, :2])
    if (np.cross(top[T[0, 1]] - top[T[0, 0]], top[T[0, 2]] - top[T[0, 0]])[2] > 0) != (up > 0):
        T = T[:, ::-1]
    edge = lift(o, high) - [0, 0, up * inset]
    wall = np.stack([np.r_[q, q[:1]] for q in (lift(o, low), edge, top)])
    return join([(top, uv(top), T), grid(wall, uv(wall), np.r_[mid, (wall[0, 0, 2] + wall[1, 0, 2]) / 2 - up])])


def fields():
    """The scale fields with the spokes and ladders standing above them."""
    r = np.array([RING - .3, 18.2, 19.6, 20.35, 20.65, 23, 26, 29, 32, 34, 35.15, 35.45, 36.8, FIELD])[:, None]
    lines, heights, seen = [np.zeros_like(r)], [0.0], [np.zeros_like(r)]
    edges = [(at, spoke_width) for at in SPOKES[:2]] + [(90, ladder_width)] + [(at, spoke_width) for at in SPOKES[2:]]
    last = np.zeros_like(r)
    for at, wide in edges:
        w = np.degrees(np.arcsin(np.clip(wide(r) / r, 0, 1)))
        thin = np.degrees(.16 / r)
        for k in (1 / 3, 2 / 3):
            lines.append(last + (at - w - last) * k); heights.append(0); seen.append(lines[-1])
        for x, h, u in ((-w, 0, -w - .3 * thin), (-w, 0, -w + .6 * thin), (-w + thin, .5, -w + thin), (0 * w, .56, 0 * w), (w - thin, .5, w - thin), (w, 0, w - .6 * thin), (w, 0, w + .3 * thin)):
            lines.append(at + x); heights.append(h); seen.append(at + u)
        last = at + w
    for k in (1 / 3, 2 / 3, 1):
        lines.append(last + (180 - last) * k); heights.append(0); seen.append(lines[-1])
    A = np.concatenate(lines, 1)
    P = polar(np.broadcast_to(r, A.shape), A, front(r) + np.array(heights)[None])
    S = np.concatenate(seen, 1)
    return grid(P, face_uv(polar(np.broadcast_to(r, S.shape), S, 0)), P * [1, 1, 0] - [0, 0, 5])


def tube(path, radius, uv, sides=7, flat=1.0, closed=True, up=(0, 0, 1)):
    """A round bar along a path. The radius can change along the way, and flat squashes it."""
    p = np.asarray(path, float)
    radius = np.broadcast_to(radius, len(p))
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.cross(np.broadcast_to(up, d.shape), d)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    top = np.cross(d, side)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    P = p[:, None] + radius[:, None, None] * (np.cos(a)[None, :, None] * side[:, None] + flat * np.sin(a)[None, :, None] * top[:, None])
    parts = [grid(P, uv(run[:, None], (a / (2 * np.pi))[None]), p[:, None])]
    if closed:
        for end, way in ((0, -1), (-1, 1)):
            if radius[end] > .2:
                cap = np.concatenate([P[end, :-1], [p[end] + d[end] * way * radius[end] * .5]])
                m = np.arange(sides)
                T = np.stack([m, (m + 1) % sides, np.full(sides, sides)], 1)
                n = np.cross(cap[T[0, 1]] - cap[T[0, 0]], cap[T[0, 2]] - cap[T[0, 0]])
                T = T if n @ d[end] * way > 0 else T[:, ::-1]
                at = run[end] + way * -.3
                parts.append((cap, np.r_[uv(np.full(sides, at), a[:-1] / (2 * np.pi)), uv(np.array([at + way * .3]), np.array([.5]))], T))
    return join(parts)


vine_uv = lambda shift=0: (lambda s, a: UV["vine"](s + .3 + shift, a * 3.8))


def vine(points, radii, n=18, base=front, face=1, **k):
    """A cord laid on the shield: each point is distance out, distance sideways and height above the surface."""
    q = follow(points, n)
    z = base(np.hypot(q[:, 0], q[:, 1])) + face * q[:, 2]
    r = through(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
    return tube(np.c_[q[:, :2], z], r, vine_uv(), **k)


def hull(x0, x1, base, face, high):
    """The rounded middle of the bar."""
    x = np.linspace(x0, x1, 9)
    a = np.linspace(-1, 1, 9) * np.pi / 2
    w = stem_width(x)
    P = np.stack(np.broadcast_arrays(x[:, None], w[:, None] * np.sin(a), base(x)[:, None] + face * high * np.cos(a) ** .8), -1)
    return grid(P, UV["stem"](x[:, None] - x0 + .2, 4.3 + np.sin(a)[None] * 3.9), np.stack([x[:, None] * np.ones(9), 0 * P[..., 1], np.broadcast_to(base(x)[:, None] - face, (9, 9))], -1))


stem_width = lambda x: through(x, [15, 20, 28, 36, 40], [2.3, 2.5, 2.8, 3.4, 3.7])


def band(at, lean, base, face, high, wide=.62):
    """A flat strap folded over the bar."""
    a = np.linspace(-1, 1, 9) * np.pi / 2
    y = np.sin(a)
    rows = []
    for dx, grow in ((-wide, .05), (-wide + .1, .42), (wide - .1, .42), (wide, .05)):
        x = at + dx + (lean * np.abs(y) if lean > 0 else -lean * y)
        rows.append(np.stack([x, (stem_width(x) + grow + .25) * y, base(x) + face * (high * np.cos(a) ** .8 + grow)], -1))
    P = np.array(rows)
    return grid(P, UV["plain"]((np.array([0, .12, 2.28, 2.4])[:, None] + 0 * P[..., 0]), 7 + P[..., 1] * 1.4), P * [1, 0, 0] + [0, 0, base(at) - face])


def wedge(x0, x1, wide, base, face, high):
    """The pointed plate where the bar meets the ring."""
    o = [(x0, -wide), (x0, wide), (x0 + (x1 - x0) * .42, wide * 1.06), (x1, 0), (x0 + (x1 - x0) * .42, -wide * 1.06)]
    o = np.array(o, float)
    n = len(o)
    zb = np.array([base(np.hypot(*p)) for p in o])
    low, edge = np.c_[o, zb], np.c_[o, zb + face * high]
    peak = np.array([[x0 + (x1 - x0) * .40, 0, base(x0) + face * (high + .55)]])
    ring = np.stack([np.r_[low, low[:1]], np.r_[edge, edge[:1]]])
    uv = lambda P: UV["plain"](4 + (P[..., 0] - x0) * 8.6 / (x1 - x0), 7 + P[..., 1] * 3.3 / (wide * 1.06))
    top = np.r_[edge, peak]
    T = np.array([(i, (i + 1) % n, n) for i in range(n)])
    if np.cross(top[T[0, 1]] - top[T[0, 0]], top[T[0, 2]] - top[T[0, 0]])[2] * face < 0:
        T = T[:, ::-1]
    mid = np.r_[o.mean(0), base(x0) + face * high / 2]
    return join([grid(ring, uv(ring), mid), (top, uv(top), T)])


def bar():
    """One half of the long bar, from the ring to the horns that reach past the rim."""
    parts = [hull(18.5, 40.5, front, 1, 1.8), band(23.6, 1.9, front, 1, 1.9, .75), band(28.0, 1.9, front, 1, 1.9, .75), wedge(13.0, 21.6, 3.3, front, 1, 1.7)]
    for m in (1, -1):
        flip = lambda pts: [(x, y * m, z) for x, y, z in pts]
        # Horns: they run beside the bar, spread, then curl back towards each other.
        parts.append(vine(flip([(19.0, 2.5, .3), (25, 2.8, .4), (31, 3.1, .5), (36, 3.9, .7), (39.6, 5.0, .7), (42.6, 5.5, .35), (45.2, 4.9, .1), (47.0, 3.5, .1), (47.8, 2.0, .2)]), [.62, .72, .85, 1.15, 1.45, 1.35, .95, .08], 24, sides=8))
        # Vines that cross over the bar and end beside the horns.
        parts.append(vine(flip([(29.0, -2.9, .9), (32.5, -2.5, 1.7), (35.4, -.6, 2.45 + .3 * m), (38.0, 2.2, 2.35 + .2 * m), (40.2, 5.0, 1.9), (41.8, 7.0, 1.3), (44.0, 7.9, .95), (46.0, 7.6, .8)]), [.35, .72, .85, .88, .85, .75, .5, .08], 22, sides=8))
        # The back of the bar.
        parts.append(vine(flip([(19.5, 2.4, .2), (28, 2.8, .3), (35, 3.6, .4), (39.6, 4.8, .3)]), [.5, .65, .85, 1.0], 9, back, -1, sides=6))
        parts.append(vine(flip([(29, -2.4, .8), (33.5, -1.6, 1.4), (36.6, .8, 1.7 + .25 * m), (39, 3.6, 1.2), (41, 5.6, .3)]), [.3, .7, .75, .72, .35], 11, back, -1, sides=6))
    # The curved root that joins the horns.
    parts.append(tube(np.c_[follow([(38.4, -4.8), (41.0, -2.9), (41.9, 0), (41.0, 2.9), (38.4, 4.8)], 11), np.full(11, 2.75)], through(np.linspace(0, 1, 11), [0, .5, 1], [1.0, 1.55, 1.0]), vine_uv(4), 8))
    parts += [hull(15.5, 40.5, back, -1, 1.1), band(24.4, 1.9, back, -1, 1.15, .7), band(28.6, 1.9, back, -1, 1.15, .7), wedge(13.7, 21.0, 3.1, back, -1, 1.0)]
    return join(parts)


def plate(low, high):
    """A plain metal plate wrapped over the rim, in front and behind."""
    a = np.linspace(low, high, 7)
    r = np.array([37.0, 37.25, 40.2, 42.9, 43.4])
    f = np.array([front(37.0), front(37.25) + .72, 3.95, 3.55, 3.15])
    b = np.array([back(37.0), back(37.25) - .45, .95, 1.05, 1.45])
    F, B = (polar(r[:, None], a[None], z[:, None]) for z in (f, b))
    core = polar(np.full((1, 1), 40.2), a[None], 2.3)
    parts = [grid(F, face_uv(F), core), grid(B, rear_uv(B), core)]
    wall = np.stack([F[-1], B[-1]])
    parts.append(grid(wall, face_uv(np.stack([F[-1], F[-2]])), core[0]))
    for k in (0, -1):
        wall = np.stack([F[:, k], B[:, k]])
        parts.append(grid(wall, face_uv(np.stack([F[:, k]] * 2)), polar(np.full((2, 5), 40.2), (low + high) / 2, wall[..., 2])))
    return join(parts)


def strap(at):
    """A riveted strap on the back."""
    a = np.radians(at)
    turn = lambda u, v: (u * np.cos(a) - v * np.sin(a), u * np.sin(a) + v * np.cos(a))
    ends = np.linspace(-90, 90, 6) * np.pi / 180
    o = [turn(36.2 + .95 * np.cos(t), .95 * np.sin(t)) for t in ends] + [turn(16.3 - .95 * np.cos(t), -.95 * np.sin(t)) for t in ends]
    on = lambda d: (lambda q: back(np.hypot(q[:, 0], q[:, 1])) + d)
    return slab(o, on(.1), on(-.38), rear_uv, .10, -1)


def grip():
    """The curved handle on the back."""
    q = follow([(-11.0, 0, 2.6), (-10.6, 0, 1.0), (-8.6, 0, .15), (-4, 0, -.12), (0, 0, -.18), (4, 0, -.12), (8.6, 0, .15), (10.6, 0, 1.0), (11.0, 0, 2.6)], 19)
    r = through(np.linspace(0, 1, 19), [0, .1, .22, .5, .78, .9, 1], [1.55, 1.25, 1.2, 1.42, 1.2, 1.25, 1.55])
    return tube(q, r, lambda s, a: UV["grip"](s + .3, a * 8.6), 10, 1.0, False, (0, 1, 0))


def shield():
    below = lambda n, z: np.array([[0, 0, z]] * n).reshape(-1, 1, 3)
    dome = [(r, 3.9 + 4.6 * np.sqrt(1 - (r / 15.6) ** 2)) for r in (13.1, 12.5, 11.2, 9.6, 7.8, 5.8, 3.9)]
    top = dome[-1][1]
    middle = lathe([(RING + .1, front(RING)), (RING, 5.0), (RING - .3, 5.25), (BOSS + .35, 5.45), (BOSS + .1, 5.25), *dome, (3.75, top + .28), (2.9, top + .42), (1.4, top + .52), (0.001, top + .56)], face_uv, below(16, 0), 37)
    edge = [(FIELD - .1, front(FIELD) - .1), (FIELD + .1, 3.45), (39.4, 3.55), (40.6, 3.75), (41.5, 3.45), (RIM, 2.75)]
    ring = polar(np.full((1, 1), 40.2), np.linspace(PLATE[1] - .5, 180.5 - PLATE[1], 53)[None], 2.2)
    span = (PLATE[1] - .5, 180.5 - PLATE[1])
    rim = lathe(edge, face_uv, ring, 53, span)
    behind = lathe([(FIELD - .2, back(FIELD) + .1), (FIELD, 1.2), (40.4, 1.05), (41.5, 1.5), (RIM, 2.75)], rear_uv, ring, 53, span)
    flat = lathe([(14.5, back(14.5)), (22, back(22)), (30, back(30)), (FIELD, back(FIELD))], rear_uv, below(4, 9), 33)
    bowl = lathe([(14.7, back(14.6) + .1), (14.5, 1.75), (13.4, 1.65), (11.4, 1.95), (11.1, 2.5), (8.5, 3.9), (5.3, 5.0), (0.001, 5.6)], rear_uv, below(8, 9), 33)
    half = join([fields(), middle, rim, behind, flat, bowl, plate(PLATE[0], PLATE[1]), plate(180 - PLATE[1], 180 - PLATE[0])] + [strap(a) for a in STRAPS])
    # The ladder on the back stands a little proud too.
    ladder = slab([(-1.95, 14.9), (1.95, 14.9), (1.95, 38.2), (-1.95, 38.2)], lambda q: back(np.hypot(*q.T)) + .1, lambda q: back(np.hypot(*q.T)) - .30, rear_uv, .10, -1)
    half = join([half, ladder, bar()])
    return join([half, turn_round(half), grip()])


def textures():
    done = paint_all([("front", paint_front), ("back", paint_back), ("vine", paint_vine), ("stem", paint_stem), ("plain", paint_plain), ("grip", paint_grip)])
    atlas = Atlas(2048, 2048)
    for name, x, y in (("front", 8, 8), ("back", 8, 1020), ("vine", 1336, 1020), ("stem", 1336, 1116), ("plain", 1336, 1316), ("grip", 1336, 1640)):
        UV[name] = atlas.place(done[name], x, y)
    os.makedirs(OUT, exist_ok=True)
    return atlas


if __name__ == "__main__":
    textures().save(OUT, "ce_guardian_shield")
    export(OUT, "ce_guardian_shield", "Guardian Shield", {"shield": shield}, {"shield": 0})
