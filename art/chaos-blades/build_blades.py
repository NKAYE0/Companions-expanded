"""Builds the model and textures for the Blades of Chaos. Both hands use the same model. Run: python build_blades.py

The hand is at zero, the tip points up (+Z) and the hooked guard faces -X, which is the knuckle side in both hands."""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, blur, export, follow, grid, join, paint_all, rng, smooth, through  # noqa: E402

OUT = os.path.join(HERE, "output")
UV = {}
SHAPE = "--shape" in sys.argv
PAINT = "--paint" in sys.argv   # only the pictures
# Everything is drawn on a plan: how far along the weapon, then how far towards the hooked side.
K = .058          # centimetres for each plan step
HAND = 150        # where the middle of the hand is
STRETCH, FROM = 1.45, 600   # the blade past this point is drawn out longer


def up(a):
    a = np.asarray(a, float)
    return (np.minimum(a, FROM) - HAND + np.maximum(a - FROM, 0) * STRETCH) * K


def cm(p):
    """Plan position to centimetres: up along the weapon, and towards the hooked side. The grip is slimmer than drawn."""
    p = np.asarray(p, float)
    slim = through(p[..., 0], [-150, -70, -5, 345, 395, 470, 1300], [.86, .82, .70, .70, .76, 1, 1])
    return np.stack([up(p[..., 0]), p[..., 1] * K * slim], -1)


# ---------- outlines. Each list runs from one sharp corner to the next. ----------

SPINE = [
    [(500, -14), (640, -16), (790, -17), (840, -20), (880, -30), (916, -46)],
    [(916, -46), (932, -34), (950, -34), (975, -54)],
    [(975, -54), (994, -37), (1020, -35), (1045, -46), (1068, -62)],
    [(1068, -62), (1088, -46), (1118, -40), (1150, -47), (1186, -70), (1240, -108)],
    [(1240, -108), (1247, -103)], [(1247, -103), (1252, -117)],
    [(1252, -117), (1269, -128), (1287, -142)]]
END = [
    [(1287, -142), (1292, -110), (1291, -70), (1284, -25), (1272, 14)],
    [(1272, 14), (1264, 19)], [(1264, 19), (1263, 34)],
    [(1263, 34), (1244, 68), (1214, 104), (1180, 140), (1156, 162)],
    [(1156, 162), (1148, 156)], [(1148, 156), (1146, 171)],
    [(1146, 171), (1110, 200), (1070, 226), (1026, 257)]]
KEEN = [
    [(1026, 257), (1016, 233), (1000, 213), (980, 204), (958, 208), (936, 223)],
    [(936, 223), (922, 208), (902, 198), (882, 195), (862, 202)],
    [(862, 202), (846, 187), (822, 174), (793, 167)],
    [(793, 167), (788, 155)], [(788, 155), (782, 163)],
    [(782, 163), (750, 161), (716, 160)], [(716, 160), (709, 152)], [(709, 152), (702, 160)],
    [(702, 160), (640, 159), (560, 158), (500, 157)]]
BLADE = SPINE + END + KEEN + [[(500, 157), (500, -14)]]
# The dark flat in the middle of the blade.
PANEL = [
    [(500, 6), (640, 6), (790, 5), (850, 2), (905, -8), (960, -10), (1010, -8), (1065, -20), (1115, -17), (1155, -24), (1195, -50), (1232, -76)],
    [(1232, -76), (1228, -40), (1214, 0), (1194, 40), (1165, 80), (1135, 108), (1100, 142), (1053, 180)],
    [(1053, 180), (1040, 162), (1022, 148), (1000, 144), (978, 149), (958, 164)],
    [(958, 164), (944, 142), (924, 132), (902, 134), (880, 143)],
    [(880, 143), (862, 126), (834, 115), (800, 112), (650, 111), (500, 111)],
    [(500, 111), (500, 6)]]

HILT = [
    [(380, -44), (394, -52), (410, -70)], [(410, -70), (412, -58), (420, -53), (436, -53), (456, -63), (484, -82), (520, -96)],
    [(520, -96), (514, -84), (514, -77), (522, -74), (540, -73), (567, -74), (596, -79)],
    [(596, -79), (589, -67), (590, -60), (600, -56), (614, -55), (642, -56), (672, -52)], [(672, -52), (705, -49), (745, -41), (792, -26)],
    [(792, -26), (755, -27), (720, -30), (694, -29)], [(694, -29), (730, -23), (776, -7)], [(776, -7), (740, -8), (705, -11), (684, -11)],
    [(684, -11), (715, -5), (754, 11)], [(754, 11), (720, 11), (690, 8), (668, 8)], [(668, 8), (692, 15), (726, 30)],
    [(726, 30), (694, 31), (660, 29), (634, 32), (614, 41), (596, 56), (576, 67)], [(576, 67), (558, 79), (551, 94), (538, 106)],
    [(538, 106), (522, 116), (514, 134), (513, 158), (519, 180), (534, 197), (556, 207), (584, 204)],
    [(584, 204), (580, 222), (560, 244), (528, 260), (490, 269), (450, 271), (414, 271)], [(414, 271), (420, 262), (430, 255)],
    [(430, 255), (404, 251), (378, 242), (357, 226)], [(357, 226), (367, 213), (392, 208), (420, 203), (440, 191), (454, 172), (459, 150), (455, 128), (445, 105), (430, 82), (412, 64), (394, 52), (380, 47)],
    [(380, 47), (380, -44)]]
POMMEL = [
    [(10, -46), (-20, -48), (-50, -52), (-76, -61), (-93, -75), (-106, -84), (-120, -73), (-133, -50), (-142, -24), (-147, 2), (-146, 28), (-139, 54), (-126, 78), (-106, 97), (-80, 111), (-50, 118), (-24, 117), (-4, 108)],
    [(-4, 108), (-14, 88), (-20, 68), (-16, 50), (-6, 40), (10, 38)], [(10, 38), (10, -46)]]
HOLE = [
    [(-100, -65), (-66, -55), (-30, -44)], [(-30, -44), (-32, -30), (-42, -20)], [(-42, -20), (-70, -13), (-92, 2), (-108, 21)],
    [(-108, 21), (-118, 4), (-122, -16), (-120, -38), (-112, -56), (-100, -65)]]


def trace(outline, step):
    """Evenly spaced points round an outline, in centimetres, keeping every sharp corner."""
    out = []
    for part in outline:
        p = cm(follow(part, 300) if len(part) > 2 else np.linspace(*part, 60))
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        n = max(1, int(round(run[-1] / step)))
        at = np.linspace(0, run[-1], n + 1)[:-1]
        out.append(np.stack([np.interp(at, run, p[:, i]) for i in (0, 1)], 1))
    return np.concatenate(out)


# ---------- flat shapes filled with triangles ----------

def inside(q, line):
    a, b = line, np.roll(line, -1, 0)
    hit = np.zeros(len(q), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 != y1:
            hit ^= ((y0 > q[:, 1]) != (y1 > q[:, 1])) & (q[:, 0] < (x1 - x0) * (q[:, 1] - y0) / (y1 - y0) + x0)
    return hit


def away(q, line, closed=True):
    """Distance from each point to a line."""
    best = np.full(len(q), 1e9)
    a, b = (line, np.roll(line, -1, 0)) if closed else (line[:-1], line[1:])
    for p, r in zip(a, b):
        d = r - p
        k = np.clip(((q - p) @ d) / max(d @ d, 1e-12), 0, 1)[:, None]
        best = np.minimum(best, ((q - p - k * d) ** 2).sum(1))
    return np.sqrt(best)


def triangles(p):
    """Joins points into even triangles by adding them one at a time."""
    n = len(p)
    mid, big = p.mean(0), np.ptp(p, 0).max() * 40
    q = np.concatenate([p + np.random.default_rng(3).normal(0, 1e-6, p.shape), mid + big * np.array([[0, 1], [-.9, -.6], [.9, -.6]])])
    T, C, R = np.empty((4 * n + 64, 3), int), np.empty((4 * n + 64, 2)), np.full(4 * n + 64, -1.0)
    T[0] = n, n + 1, n + 2
    free, used = list(range(4 * n + 63, 0, -1)), 1

    def circle(t):
        a, b, c = q[t[:, 0]], q[t[:, 1]], q[t[:, 2]]
        b, c = b - a, c - a
        d = 2 * (b[:, 0] * c[:, 1] - b[:, 1] * c[:, 0])
        s, u = (b ** 2).sum(1), (c ** 2).sum(1)
        o = np.stack([c[:, 1] * s - b[:, 1] * u, b[:, 0] * u - c[:, 0] * s], 1) / d[:, None]
        return a + o, (o ** 2).sum(1)
    C[:1], R[:1] = circle(T[:1])
    for i in np.random.default_rng(5).permutation(n):
        with np.errstate(over="ignore", invalid="ignore"):
            bad = np.flatnonzero(((C - q[i]) ** 2).sum(1) < R)
        edges = {}
        for t in T[bad].tolist():
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                if (e[1], e[0]) in edges:
                    del edges[e[1], e[0]]
                else:
                    edges[e] = 1
        R[bad] = -1
        free += bad.tolist()
        spot = [free.pop() for _ in edges]
        T[spot] = [(a, b, i) for a, b in edges]
        C[spot], R[spot] = circle(T[spot])
    t = T[R >= 0]
    return t[(t < n).all(1)]


def sheet(lines, spots, room):
    """Fills outlines (the first is the outside, the rest are holes) using the given inner points. Returns the outlines, points and triangles."""
    ok = inside(spots, lines[0])
    for h in lines[1:]:
        ok &= ~inside(spots, h)
    spots = spots[ok]
    spots = spots[np.min([away(spots, l) for l in lines], 0) > .28 * room]
    keep = []
    for s in spots:
        if not keep or ((np.array(keep) - s) ** 2).sum(1).min() > (.55 * room) ** 2:
            keep.append(s)
    while True:
        P = np.concatenate(lines + [np.array(keep)])
        T = triangles(P)
        m = P[T].mean(1)
        ok = inside(m, lines[0])
        for h in lines[1:]:
            ok &= ~inside(m, h)
        T = T[ok]
        # Every step of the outlines has to be there, or there would be gaps in the metal. Missing steps are halved.
        have = {tuple(sorted(e)) for t in T.tolist() for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
        first, done = 0, True
        for k, l in enumerate(lines):
            new = []
            for i in range(len(l)):
                j = (i + 1) % len(l)
                new.append(l[i])
                if tuple(sorted((first + i, first + j))) not in have:
                    new.append((l[i] + l[j]) / 2)
                    done = False
            first += len(l)
            lines[k] = np.array(new)
        if done:
            return lines, P, T


def rings(line, steps):
    """Rows of points at the given distances inside an outline."""
    d = np.roll(line, -1, 0) - np.roll(line, 1, 0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    x, y = line.T
    n = n if (x * np.roll(y, -1) - np.roll(x, -1) * y).sum() > 0 else -n
    return [line + n * s for s in steps]


def lattice(line, step):
    lo, hi = line.min(0), line.max(0)
    a, b = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step * .866), indexing="ij")
    a = a + (np.arange(a.shape[1]) % 2) * step / 2
    return np.stack([a.ravel(), b.ravel()], 1)


def solid(lines, P, T, y, uv, side):
    """A thick shape: the filled outline in front, its reflection behind, and the rim between them."""
    parts = []
    for s in (-1, 1):
        Q = np.stack([-P[:, 1], s * y, P[:, 0]], 1)
        n = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
        parts.append((Q, uv, np.where((n[:, 1] * s > 0)[:, None], T, T[:, ::-1])))
    first = 0
    for k, l in enumerate(lines):
        i = np.append(np.arange(len(l)), 0) + first
        first += len(l)
        p, t = P[i], y[i]
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        W = np.stack([np.stack([-p[:, 1], s * t, p[:, 0]], 1) for s in (-1, 0, 1)], 1)
        d = np.gradient(p, axis=0)
        n = np.stack([d[:, 1], -d[:, 0]], 1)
        n *= 1 if (l[:, 0] * np.roll(l[:, 1], -1) - np.roll(l[:, 0], -1) * l[:, 1]).sum() * (1 if k == 0 else -1) > 0 else -1
        o = np.stack([-n[:, 1], 0 * run, n[:, 0]], 1)
        parts.append(grid(W, side(run[:, None], np.array([[-1, 0, 1]]) * t[:, None]), W - o[:, None]))
    return parts


# ---------- how thick everything is ----------

BLADE_LINE, PANEL_LINE = trace(BLADE, .3), trace(PANEL, .3)
HILT_LINE, POMMEL_LINE, HOLE_LINE = trace(HILT, .2), trace(POMMEL, .2), trace(HOLE, .2)
EDGE, FACE, FLAT = .035, .58, .50
# Creases of the horned skull on the guard.
CREST = [(520, -92), (492, -78), (467, -61), (450, -42), (439, -20), (433, 5), (431, 30), (436, 57), (446, 86), (456, 118)]
CREST2 = [(512, -76), (482, -63), (462, -48), (449, -27), (442, -2), (441, 26), (447, 56), (456, 84), (463, 118), (466, 150), (470, 176)]
BROW = [(596, -70), (570, -59), (542, -55), (522, -48), (506, -36), (495, -19), (486, 2), (479, 27), (475, 52), (473, 82), (473, 110), (476, 136), (483, 160), (495, 180), (513, 195), (538, 206)]
SOCKET = [(502, -16), (506, -31), (520, -41), (543, -45), (557, -40), (561, -28), (554, -12), (541, -2), (523, 3), (508, -2), (502, -16)]
MOUTH = [(498, 20), (522, 9), (556, 9), (588, 3), (610, -9), (628, -22), (648, -40), (668, -50)]
JAW = [(492, 80), (512, 62), (538, 47), (568, 39), (588, 24), (602, 6), (640, 4)]
# Sinews, folds and wrinkles over the face.
FOLDS = [[(566, -46), (584, -32), (580, -10), (562, 2)], [(572, -50), (598, -38), (600, -20), (586, -6)], [(590, -52), (620, -42), (626, -30), (608, -16)], [(610, -52), (640, -48), (636, -38), (622, -26)],
         [(500, 34), (520, 22), (540, 20), (560, 16)], [(498, 48), (520, 36), (548, 30), (574, 24), (592, 12)], [(502, 12), (512, 4), (530, 6)], [(486, 40), (490, 22), (498, 6)], [(496, -4), (506, 4), (520, 8)],
         [(480, 70), (492, 62), (508, 58), (520, 48)], [(500, 84), (514, 70), (536, 60), (560, 54), (586, 44)], [(512, 92), (524, 80), (536, 72)], [(540, 90), (532, 76), (540, 62), (556, 58)], [(552, 84), (546, 72), (556, 64)],
         [(486, 118), (490, 100), (500, 88), (516, 88), (526, 98), (520, 110), (506, 112), (500, 104), (508, 98)], [(484, 128), (502, 122), (520, 116)], [(486, 140), (500, 138), (512, 144)], [(490, 152), (502, 156), (512, 168)],
         [(530, 104), (540, 94), (546, 82)], [(566, 66), (572, 54), (590, 48)], [(620, 34), (612, 20), (624, 10), (650, 8)], [(640, 28), (636, 18), (650, 14)]]
FANGS = [[(694, -29), (672, -30), (650, -31)], [(684, -11), (660, -13), (636, -16)], [(668, 8), (648, 7), (626, 5)], [(668, -51), (674, -41), (670, -31)], [(690, -49), (695, -39), (691, -30)], [(652, -30), (658, -21), (653, -14)],
         [(676, -29), (681, -20), (676, -12)], [(638, -14), (644, -4), (639, 6)], [(661, -11), (666, -1), (661, 7)], [(640, 7), (646, 19), (641, 31)], [(660, 9), (665, 19), (660, 29)]]
RIDGES = [[(700, -40), (740, -34), (780, -27)], [(692, -20), (730, -15), (768, -8)], [(680, -2), (715, 3), (748, 10)], [(676, 18), (700, 23), (720, 29)]]
HORN = [[(362, 224), (400, 230), (440, 226), (476, 218)], [(414, 266), (440, 252), (475, 243), (512, 235)], [(430, 262), (470, 258), (520, 248), (560, 226)], [(470, 190), (478, 206), (500, 218), (540, 220)], [(400, 212), (430, 210), (456, 200)]]
SCALES = [[(398, -30), (412, -10), (414, 14), (404, 34)], [(418, -44), (426, -20), (424, 10), (418, 40)], [(462, 128), (464, 154), (458, 182)], [(480, 176), (484, 192), (478, 204)], [(520, -88), (500, -80), (488, -70)]]
FACE_AREA = BROW + [(556, 214), (620, 120), (800, 60), (800, -60), (620, -90)]


def blade_depth(q):
    """Half the thickness of the blade: a sunken flat with ground edges all round it."""
    out, line = away(q, BLADE_LINE), away(q, PANEL_LINE)
    within = inside(q, PANEL_LINE)
    f = np.where(within, 1, out / np.maximum(out + line, 1e-6))
    return np.where(within, FACE - (FACE - FLAT) * smooth(0, .30, line), EDGE + (FACE - EDGE) * f) * np.where(inside(q, BLADE_LINE), 1, 0) + EDGE * (out < 1e-6)


def dome(d, r):
    return np.sqrt(np.clip(1 - (1 - np.clip(d / r, 0, 1)) ** 2, 0, 1))


def base(q):
    """How thick the rim of the guard is: heavy over the blade, thin at the spikes and the hook."""
    z, b = q[:, 0], q[:, 1] / K
    a = z / K + HAND
    t = np.where(a > FROM, .60, .52)
    t = t * smooth(-104, -72, b) + .10 * (1 - smooth(-104, -72, b))
    hook = smooth(186, 214, b)
    end = np.maximum(smooth(430, 360, a), smooth(530, 584, a))
    return t * (1 - hook) + hook * (.42 - .30 * end)


def hilt_depth(q):
    d = away(q, HILT_LINE)
    z, b = q[:, 0], q[:, 1] / K
    a = z / K + HAND
    hook = smooth(160, 215, b)
    high = through(a, [360, 430, 520, 600, 650, 700, 800], [1.0, 1.15, 1.25, 1.0, .72, .52, .42]) * (1 - hook) + .85 * hook
    y = base(q) + high * dome(d, 1.55 - .55 * hook)
    line = lambda p: away(q, cm(follow(p, 200)), False)
    # The outer shell lies over the crest, and the face is sunk behind the brow.
    y -= .26 * inside(q, cm(np.array(FACE_AREA, float))) * smooth(0, .25, d)
    y += .10 * np.exp(-(np.maximum(line(BROW) - .16, 0) / .16) ** 2) * smooth(0, .3, d)
    hole = cm(follow(SOCKET, 120))
    y -= .62 * inside(q, hole) * dome(away(q, hole), .55)
    y += .16 * np.exp(-((line(SOCKET) - .20) / .16) ** 2) * ~inside(q, hole)
    y -= .20 * np.exp(-(line(MOUTH) / .16) ** 2) * smooth(0, .2, d)
    y -= .15 * np.exp(-(line(JAW) / .15) ** 2) * smooth(0, .2, d)
    y -= .13 * np.exp(-(line(CREST) / .13) ** 2) * smooth(0, .2, d)
    return np.maximum(y, base(q))


def pommel_depth(q):
    d = np.minimum(away(q, POMMEL_LINE), away(q, HOLE_LINE))
    a = q[:, 0] / K + HAND
    return .55 + .62 * dome(d, 1.0) * through(a, [-150, -90, -30, 10], [.75, .95, 1, 1]) - .22 * smooth(60, 118, q[:, 1] / K / .8)


def plate(name):
    outline, holes, depth, step, room, steps = {
        "blade": (BLADE, [], blade_depth, 1.5, 2.4, ()), "hilt": (HILT, [], hilt_depth, .50, .52, (.07, .20, .42, .75, 1.15)),
        "pommel": (POMMEL, [HOLE], pommel_depth, .85, .95, (.12, .38, .8))}[name]
    lines = [trace(outline, step)] + [trace(h, step) for h in holes]
    if name == "blade":
        # Points along the edge of the flat keep the grind line crisp.
        q = trace(PANEL, 1.0)
        spots = np.concatenate([q[q[:, 0] > up(500) + .2]] + rings(q, (.30,)) + [lattice(lines[0], room)])
        room = .55
    else:
        spots = np.concatenate([r for l in lines for r in rings(l, steps if l is lines[0] else [-s for s in steps[:2]])] + [cm(follow(p, 40)) for p in ((BROW, SOCKET, MOUTH, JAW) if name == "hilt" else ())] + [lattice(lines[0], room)])
    lines, P, T = sheet(lines, spots, room)
    y = depth(P)
    n = sum(len(l) for l in lines)
    y[:n] = {"blade": lambda q: 0 * q[:, 0] + EDGE, "hilt": base, "pommel": lambda q: .55 - .22 * smooth(60, 118, q[:, 1] / K / .8)}[name](P[:n])
    return solid(lines, P, T, y, UV[name](P[:, 0], P[:, 1]), UV["steel" if name == "blade" else "bronze"])


# ---------- grip ----------

GRIP = (up(-4), up(352))
GIRTH = 10.6


def handle():
    """The leather grip and the bronze rings at each end."""
    parts = []
    lo, hi = GRIP
    z = np.linspace(lo, hi, 30)
    wide, deep = through(z, [lo, -4, 2, 8, hi], [1.84, 1.92, 1.98, 1.90, 1.78]), through(z, [lo, -4, 2, 8, hi], [1.42, 1.50, 1.56, 1.50, 1.42])
    # Each strip of leather is a little fatter at its lower end.
    k = ((z - lo) / (hi - lo) * STRIPS) % 1
    wide, deep = wide + .05 * (1 - k), deep + .05 * (1 - k)

    def tube(zs, w, d, uv, n=20):
        a = np.linspace(0, 2 * np.pi, n + 1) - np.pi / 2
        c, s = np.cos(a), np.sin(a)
        r = (np.abs(c) ** 2.3 + np.abs(s) ** 2.3) ** (-1 / 2.3)
        P = np.stack([np.outer(w, c * r), np.outer(d, s * r), np.repeat(zs[:, None], n + 1, 1)], -1)
        parts.append(grid(P, uv(zs, np.linspace(0, 1, n + 1)), np.stack([0 * zs, 0 * zs, zs], 1)[:, None]))
    tube(z, wide, deep, lambda s, t: UV["grip"](s[:, None] - lo, t[None] * GIRTH))
    ring = np.array([(0, .92), (.05, 1.05), (.28, 1.12), (.50, 1.05), (.56, .97), (.95, .95), (1.75, .98), (1.82, 1.06), (2.05, 1.14), (2.28, 1.08), (2.36, .98), (2.8, .96)])
    at = up(344) + ring[:, 0]
    tube(at, 2.02 * ring[:, 1], 1.66 * ring[:, 1], lambda s, t: UV["bronze"](s[:, None] - at[0] + 1, (t[None] - .5) * 2.9))
    low = np.array([(0, .9), (.4, .96), (.45, 1.05), (.75, 1.10), (1.02, 1.04), (1.08, .95)])
    at2 = lo - .75 + low[:, 0]
    tube(at2, 1.92 * low[:, 1], 1.50 * low[:, 1], lambda s, t: UV["bronze"](s[:, None] - at2[0] + 8, (t[None] - .5) * 2.9))
    return parts


STRIPS = 9


def weapon():
    return join(plate("blade") + plate("hilt") + plate("pommel") + handle())


# ---------- paint ----------

def field(c, make, origin, step=.10):
    """Works a measurement out on a coarse grid and spreads it over a canvas."""
    s, t = np.arange(0, c.wide + step, step), np.arange(0, c.tall + step, step)
    S, T = np.meshgrid(s, t)
    v = np.asarray(make(np.stack([S.ravel() + origin[0], T.ravel() + origin[1]], 1)), float).reshape(S.shape)
    x, y = np.clip(c.s / step, 0, len(s) - 1.001), np.clip(c.t / step, 0, len(t) - 1.001)
    i, j = x.astype(int), y.astype(int)
    u, w = x - i, y - j
    return v[j, i] * (1 - u) * (1 - w) + v[j, i + 1] * u * (1 - w) + v[j + 1, i] * (1 - u) * w + v[j + 1, i + 1] * u * w


SIZE = {"blade": (up(1293) - up(498) + .3, 400 * K + .4, 30.5), "hilt": (up(795) - up(355) + .2, 372 * K + .4, 40), "pommel": (up(12) - up(-150) + .2, 206 * K * .86 + .4, 36),
        "grip": (up(352) - up(-4), 10.6, 36), "bronze": (30, 3.2, 40), "steel": (30, 3.2, 40)}
BOX = {"blade": (up(498), -142 * K - .2), "hilt": (up(355), -98 * K - .2), "pommel": (up(-150), -86 * K - .1)}


def on(name, p):
    """Plan positions to places on a canvas."""
    return cm(np.asarray(p, float)) - BOX[name]


def cracks(count, box, reach, seed):
    """Branching cracks as lists of points and widths."""
    r, out = np.random.default_rng(seed), []

    def grow(p, a, length, wide):
        pts = [p]
        for _ in range(int(length / .28)):
            a += r.normal(0, .38)
            p = p + .28 * np.array([np.cos(a), np.sin(a)])
            pts.append(p)
            if r.random() < .10 and wide > .035:
                grow(p, a + r.choice([-1, 1]) * r.uniform(.6, 1.2), length * r.uniform(.25, .5), wide * .65)
        out.append((np.array(pts), wide))
    for _ in range(count):
        grow(np.array([r.uniform(0, box[0]), r.uniform(0, box[1])]), r.uniform(0, 6.3), reach * r.uniform(.4, 1), r.uniform(.045, .085))
    return out


def runes():
    """The burning signs on the flat: a long stem with branches, diamonds and small cross strokes."""
    lines, marks = [], []
    bend = lambda *p: lines.append(follow(np.reshape(p, (-1, 2)), 60))
    line = lambda *p: lines.append(np.reshape(p, (-1, 2)).astype(float))
    gem = lambda a, b, r=9: marks.append(np.array([(a - r / STRETCH * 1.1, b), (a, b - r), (a + r / STRETCH * 1.1, b), (a, b + r), (a - r / STRETCH * 1.1, b)], float))
    line(690, 62, 742, 62); gem(752, 62); line(762, 62, 818, 62); gem(828, 62, 11); line(840, 62, 905, 62); gem(916, 62); line(926, 62, 985, 60); gem(998, 59, 12)
    line(716, 50, 716, 74); line(724, 46, 724, 78); line(790, 48, 790, 76); line(872, 50, 872, 74); line(880, 44, 880, 80); line(955, 48, 955, 74)
    bend(778, 62, 800, 82, 830, 90, 862, 90); gem(872, 90, 7); bend(880, 90, 900, 94, 918, 104); line(912, 96, 906, 110); line(845, 83, 845, 97)
    bend(850, 62, 868, 40, 890, 32, 930, 30); gem(940, 30, 7); line(948, 30, 985, 28); line(968, 20, 968, 38); line(905, 24, 905, 40); line(985, 20, 985, 38)
    bend(1010, 58, 1036, 50, 1060, 32, 1078, 8); gem(1084, 0, 8); bend(1090, -4, 1104, 0, 1122, 2); line(1112, -8, 1114, 10)
    bend(1012, 62, 1050, 66, 1092, 58, 1132, 40); gem(1142, 34, 8); bend(1150, 30, 1170, 12, 1186, -10); line(1160, 8, 1176, 18); line(1172, -8, 1190, 2)
    bend(1008, 66, 1024, 84, 1040, 106, 1050, 128); gem(1054, 138, 7); line(1022, 96, 1040, 90); line(1036, 116, 1054, 108)
    bend(1058, 65, 1080, 76, 1096, 92); gem(1102, 99, 7); line(1070, 84, 1082, 68); bend(1040, 47, 1034, 30, 1030, 12); line(1022, 22, 1042, 18); line(1100, 46, 1106, 64); line(1122, 34, 1130, 54)
    return lines, marks


def paint_blade():
    c = Canvas(*SIZE["blade"])
    out, line = field(c, lambda q: away(q, BLADE_LINE), BOX["blade"]), field(c, lambda q: away(q, PANEL_LINE), BOX["blade"])
    strokes = lambda many, w: c.mask(lambda p: [p.line(on("blade", q), w) for q in many])
    flat = c.mask(lambda p: p.polygon(PANEL_LINE - BOX["blade"]))
    cloud, fine, grit, blot = c.clouds(6), c.noise(.07), c.specks(.13), c.clouds(2.4)
    # Bright, battered steel round the outside.
    grind = c.noise(.12, 1.6) * .5 + c.noise(1.6, .12) * .5
    c.paint(np.array([.33, .33, .33]) * (1 + .16 * cloud + .10 * grind + .06 * grit)[..., None], rough=.34 + .06 * cloud, metal=1)
    c.paint([.105, .10, .095], rough=.60, mask=.72 * smooth(.15, 1.1, blot + .35 * grit))
    dents = smooth(.35, .95, c.specks(.55) + .35 * c.specks(.2))
    c.height -= .045 * dents
    c.paint([.075, .070, .064], rough=.65, mask=.62 * dents)
    stain = smooth(.35, 1.2, c.clouds(5) + .4 * c.specks(.35))
    c.paint([.16, .072, .038], rough=.7, metal=.5, mask=.42 * stain)
    c.height += .010 * c.specks(.9) + .003 * grit
    # The black flat, with old rust.
    c.paint(np.array([.038, .040, .044]) * (1 + .45 * cloud + .18 * grit + .15 * blot)[..., None], rough=.56 + .06 * blot, metal=.75, mask=flat)
    rust = smooth(.05, 1.0, c.clouds(3.6) + .35 * grit) * flat
    c.paint(np.array([.135, .046, .020]) * (1 + .35 * c.clouds(.8))[..., None], rough=.82, metal=.12, mask=.62 * rust)
    pale = smooth(.45, 1.2, c.clouds(4.4) + .45 * c.specks(.3)) * flat
    c.paint([.20, .20, .205], rough=.48, metal=.8, mask=.50 * pale)
    c.height += flat * (.020 * c.specks(.35) + .012 * blot)
    # Cracks run through both.
    for lines, k in ((cracks(26, (c.wide, c.tall), 9, 11), 1.0), (cracks(46, (c.wide, c.tall), 3.4, 12), .6)):
        thin = c.mask(lambda p: [p.line(q, w) for q, w in lines])
        lip = c.mask(lambda p: [p.line(q, w * 3.2) for q, w in lines])
        c.paint([.33, .325, .32], rough=.40, metal=.95, mask=.55 * k * lip * flat * smooth(-.7, .6, blot))
        c.height += .005 * k * lip - .075 * k * thin
        c.paint([.012, .011, .010], rough=.8, metal=.2, mask=.92 * k * thin)
    # The edge itself is rubbed bright, and so is the ridge round the flat.
    c.paint([.74, .745, .75], rough=.20, metal=1, mask=.75 * smooth(.34, .05, out) * smooth(-1.2, .2, c.noise(1.1) + .4 * grit))
    c.paint([.50, .505, .51], rough=.26, metal=1, mask=.6 * smooth(.12, .03, line) * smooth(-.9, .3, c.noise(1.5)))
    c.shade *= 1 - .50 * flat * smooth(.7, .10, line)
    c.paint([.60, .60, .60], rough=.26, metal=1, mask=.45 * c.scratches(260, 2.6, .010, 1.2, 2.2) * (1 - flat))
    c.paint([.22, .22, .225], rough=.4, metal=1, mask=.40 * c.scratches(120, 3.5, .012, .3, 6.3) * flat)
    # The signs glow like embers, with a dull red heat round them.
    lines, marks = runes()
    core = np.maximum(strokes(lines, .085), strokes(marks, .10))
    wide = np.maximum(strokes(lines, .24), strokes(marks, .26))
    heat = np.clip(blur(wide, .30 * c.scale) * 1.5, 0, 1)
    c.height -= .050 * blur(wide, .04 * c.scale)
    c.paint([.085, .009, .003], rough=.7, metal=.1, mask=.50 * heat * flat)
    c.paint([.30, .018, .004], rough=.6, metal=0, mask=.80 * wide * flat)
    live = smooth(-1.3, .1, c.noise(1.8) + .3 * grit)
    c.paint(np.array([.95, .165, .016]) * (.55 + .45 * live)[..., None], rough=.5, metal=0, mask=core * flat * (.30 + .70 * live))
    # Shadow and soot where the guard grips the steel.
    seat = field(c, lambda q: away(q, HILT_LINE) * ~inside(q, HILT_LINE), BOX["blade"])
    c.shade *= 1 - .70 * np.exp(-(seat / .42) ** 2)
    c.paint([.020, .017, .015], rough=.7, metal=.3, mask=.55 * np.exp(-(seat / .7) ** 2))
    c.cavities(.12, 1.2)
    c.tint(.42 + .58 * c.shade)
    return c


BRONZE, DARK, GREEN = np.array([.175, .118, .052]), np.array([.030, .024, .016]), np.array([.056, .064, .040])


def bronze(c, cloud, fine, grit, blot):
    """Old bronze: dark in the dips, green with age in patches and rubbed bright on the high spots."""
    c.paint(BRONZE * (1 + .22 * cloud + .10 * fine + .08 * grit)[..., None], rough=.40 + .06 * cloud, metal=1)
    c.paint(GREEN * (1 + .3 * blot)[..., None], rough=.68, metal=.45, mask=.70 * smooth(-.35, .9, blot + .35 * grit))
    pits = smooth(.60, 1.05, c.specks(.13) + .25 * c.clouds(2))
    c.height += .006 * c.specks(.5) + .003 * grit - .016 * pits
    c.paint(DARK, rough=.75, metal=.3, mask=.7 * pits)


def age(c, dips, lights):
    """Dirt settles in every dip and the high spots shine."""
    c.paint(DARK * .55, rough=.80, metal=.15, mask=np.clip(dips, 0, .93))
    c.paint([.60, .43, .20], rough=.27, metal=1, mask=np.clip(lights, 0, .85) * (1 - np.clip(dips, 0, 1)))


def paint_hilt():
    c = Canvas(*SIZE["hilt"])
    cloud, fine, grit, blot = c.clouds(4), c.noise(.06), c.specks(.11), c.clouds(1.6)
    bronze(c, cloud, fine, grit, blot)
    strokes = lambda many, w: c.mask(lambda p: [p.line(on("hilt", follow(q, 90)), w) for q in many])
    taper = lambda many, w: c.mask(lambda p: [p.stroke(on("hilt", follow(q, 40)), w, w * .15) for q in many])
    # Deep lines between the layers of the skull.
    deep = [CREST, CREST2, BROW, MOUTH, JAW, SOCKET]
    d, f = strokes(deep, .13), np.maximum(taper(FOLDS, .13), strokes(FANGS, .09))
    h, g = np.maximum(taper(HORN, .13), strokes(SCALES, .05)), strokes(RIDGES, .10)
    soft = lambda m, r: blur(m, r * c.scale)
    # The bronze swells up between the cuts like muscle.
    cuts = [cm(follow(q, 12)) for q in deep + FOLDS + FANGS + HORN]
    gap = field(c, lambda q: np.min([away(q, l, False) for l in cuts], 0), BOX["hilt"], .13)
    face = soft(c.mask(lambda p: p.polygon(on("hilt", follow(BROW, 60).tolist() + [(556, 214), (620, 120), (800, 60), (800, -80), (620, -90)]))), .08)
    swell = dome(gap, .62) * (.55 + .45 * face)
    c.height += .26 * soft(swell, .035) + .05 * soft(g, .05)
    c.height -= .09 * soft(d, .04) + .06 * soft(f, .03) + .05 * soft(h, .03)
    # Fine wrinkles that follow the cuts.
    c.height += .012 * np.sin(2 * np.pi * gap / .17) * smooth(.10, .22, gap) * smooth(.62, .34, gap) * face * smooth(-.4, .6, c.noise(.9))
    eye = c.mask(lambda p: p.polygon(on("hilt", follow(SOCKET, 120))))
    c.height += eye * .03 * c.specks(.4)
    # A last ember deep in the eye.
    ex, ey = on("hilt", (533, -20))
    ember = np.exp(-(((c.s - ex) / .55) ** 2 + ((c.t - ey) / .38) ** 2)) * eye
    # Old cuts.
    r = np.random.default_rng(21)
    nick = []
    for _ in range(34):
        x, y, t, l = r.uniform(0, c.wide), r.uniform(0, c.tall), r.uniform(0, 3.1), r.uniform(.3, 1.3)
        nick.append([(x, y), (x + l * np.cos(t), y + l * np.sin(t))])
    cut = c.mask(lambda p: [p.stroke(q, .075, .02) for q in nick])
    c.height -= .045 * soft(cut, .02)
    rubbed = c.cavities(.13, 1.6)
    dips = .85 * np.clip(soft(np.maximum.reduce([d, .85 * f, .7 * h]), .03) * 1.2, 0, 1) + .75 * np.clip(1 - soft(swell, .05), 0, 1) ** 1.6 * (.45 + .55 * face) + .85 * soft(eye, .10) + .5 * cut
    age(c, dips, .85 * rubbed * smooth(-1.0, .4, blot) + .5 * soft(g, .05) + .30 * smooth(.70, 1.0, swell) * smooth(-.2, .9, cloud + .4 * grit))
    c.shade *= 1 - .60 * soft(eye, .12)
    c.paint([.24, .016, .003], rough=.6, metal=0, mask=.85 * ember)
    c.paint([.95, .19, .02], rough=.5, metal=0, mask=np.clip(1.1 * ember ** 4, 0, 1))
    rim = field(c, lambda q: away(q, HILT_LINE), BOX["hilt"])
    c.paint([.60, .43, .20], rough=.30, metal=1, mask=.42 * np.exp(-((rim - .10) / .09) ** 2) * smooth(-.6, .5, c.noise(1.2)))
    c.tint(.36 + .64 * c.shade)
    return c


def paint_pommel():
    c = Canvas(*SIZE["pommel"])
    cloud, fine, grit, blot = c.clouds(3), c.noise(.06), c.specks(.11), c.clouds(1.5)
    bronze(c, cloud, fine, grit, blot)
    band = on("pommel", follow([(-104, -72), (-120, -52), (-131, -24), (-135, 4), (-131, 30), (-118, 55), (-96, 77), (-66, 96), (-36, 106), (-8, 107)], 200))
    groove, wide = c.mask(lambda p: p.line(band, .13)), c.mask(lambda p: p.line(band, .36))
    c.height += .035 * blur(wide, .06 * c.scale) - .10 * blur(groove, .03 * c.scale)
    r = np.random.default_rng(8)
    cut = c.mask(lambda p: [p.stroke([(x, y), (x + l * np.cos(t), y + l * np.sin(t))], .07, .02) for x, y, t, l in zip(r.uniform(0, c.wide, 16), r.uniform(0, c.tall, 16), r.uniform(0, 3.1, 16), r.uniform(.3, 1, 16))])
    c.height -= .04 * cut
    rubbed = c.cavities(.13, 1.5)
    rim = field(c, lambda q: np.minimum(away(q, POMMEL_LINE), away(q, HOLE_LINE)), BOX["pommel"])
    age(c, .9 * np.clip(groove * 1.2, 0, 1) + .30 * blur(groove, .15 * c.scale) + .5 * cut, .75 * rubbed + .40 * np.exp(-((rim - .10) / .10) ** 2) + .25 * smooth(.2, 1, cloud))
    c.tint(.38 + .62 * c.shade)
    return c


def paint_grip():
    """Red leather strips, each cut to a point over the one below it."""
    c = Canvas(*SIZE["grip"], wrap=True)
    cloud, fine, pores = c.clouds(2.6), c.noise(.08), c.specks(.10)
    c.paint(np.array([.088, .026, .017]) * (1 + .38 * cloud + .16 * fine + .12 * pores)[..., None], rough=.52 + .09 * cloud, metal=0)
    long = c.wide / STRIPS
    # Three points round the grip, one of them in the middle of each side.
    turn = np.abs(((c.t / GIRTH * 4 + .5) % 1) - .5) * 2
    edge = c.s + .62 * (turn ** 1.25) - .1
    k = (edge / long) % 1
    c.height += .13 * (1 - k) * smooth(0, .05, k) + .010 * cloud + .004 * pores
    near = np.minimum(k, 1 - k) * long
    lip = np.exp(-((k * long - .14) / .09) ** 2)
    c.paint([.215, .092, .056], rough=.42, mask=.55 * lip * smooth(-.8, .4, c.noise(.8)))
    c.paint([.020, .007, .005], rough=.7, mask=.88 * np.exp(-((1 - k) * long / .13) ** 2))
    c.shade *= 1 - .55 * np.exp(-((1 - k) * long / .30) ** 2)
    stitch = np.exp(-((k * long - .34) / .035) ** 2) * (np.sin(2 * np.pi * c.t / .36) > -.1)
    c.height -= .018 * stitch
    c.paint([.045, .014, .010], rough=.7, mask=.55 * stitch)
    worn = smooth(-.1, 1.1, c.noise(2.2, 1.6)) * smooth(.1, .5, near)
    c.paint([.165, .066, .042], rough=.38, mask=.55 * worn)
    c.paint([.030, .012, .009], rough=.72, mask=.55 * smooth(.2, 1.2, c.clouds(1.4) + .4 * pores))
    grain = c.specks(.22)
    c.height += .010 * grain
    c.paint([.05, .015, .010], rough=.6, mask=.45 * c.scratches(90, 1.3, .008, 1.2, 2))
    c.shade *= 1 - .6 * (smooth(.7, 0, c.s) + smooth(c.wide - .7, c.wide, c.s))
    c.cavities(.10, 1.2)
    c.tint(.40 + .60 * c.shade)
    return c


def paint_strip(kind):
    c = Canvas(*SIZE[kind])
    cloud, fine, grit = c.clouds(3), c.noise(.06), c.specks(.11)
    if kind == "bronze":
        bronze(c, cloud, fine, grit, c.clouds(1.5))
        age(c, .30 * smooth(.2, 1.1, cloud), .8 * c.cavities(.13, 1.4) + .2)
    else:
        c.paint(np.array([.36, .365, .37]) * (1 + .2 * cloud)[..., None], rough=.35, metal=1)
    return c


def textures():
    # With --shape only the model is built and the pictures from last time are kept.
    done = {k: Canvas(*v, wrap=k == "grip") for k, v in SIZE.items()} if SHAPE else paint_all([("blade", paint_blade), ("hilt", paint_hilt), ("pommel", paint_pommel), ("grip", paint_grip), ("bronze", paint_strip, "bronze"), ("steel", paint_strip, "steel")])
    atlas = Atlas(2048, 2048)
    for name, x, y in (("blade", 8, 8), ("hilt", 8, 744)):
        at, o = atlas.place(done[name], x, y), BOX[name]
        UV[name] = lambda a, b, at=at, o=o: at(a - o[0], b - o[1])
    at = atlas.place(done["pommel"], 1240, 744)
    UV["pommel"] = lambda a, b: at(a - BOX["pommel"][0], b - BOX["pommel"][1])
    UV["grip"] = atlas.place(done["grip"], 1240, 1150)
    # The strips are walked back and forth, so they never show a join.
    for name, y in (("bronze", 1680), ("steel", 1820)):
        strip = atlas.place(done[name], 8, y)
        UV[name] = lambda s, t, strip=strip: strip(.2 + np.abs((np.asarray(s, float) + 29.6) % 59.2 - 29.6), 1.6 + t)
    os.makedirs(OUT, exist_ok=True)
    return atlas


if __name__ == "__main__":
    atlas = textures()
    if not SHAPE:
        atlas.save(OUT, "ce_chaos")
    if not PAINT:
        export(OUT, "ce_chaos", "Blades of Chaos", {"blade": weapon}, {"blade": 0})
