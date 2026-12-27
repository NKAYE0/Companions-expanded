"""Builds the model and textures for the Ashen Ghost's axe. Run: python build_axe.py"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import Atlas, Canvas, blur, export, follow, grid, join, paint_all, smooth, through  # noqa: E402

OUT = os.path.join(HERE, "output")
UV = {}
# The head is drawn on a plan. K turns plan steps into centimetres, MID is the middle of the handle and TOP is the top of the wood.
K, MID, TOP = .0487, 567, 140
LONG = 94.8      # whole length of the wood
HAND = 61.5      # where the hand holds it, measured down from the top
LEAN = np.radians(4.0)


# Two enlarged views of the plan are used for tracing: B for the big blade and R for everything right of it.
def B(*p):
    p = np.asarray(p, float).reshape(-1, 2)
    return np.stack([60 + p[:, 0] / 3, 110 + p[:, 1] / 3], 1)


def R(*p):
    p = np.asarray(p, float).reshape(-1, 2)
    return np.stack([420 + p[:, 0] / 2.4, 110 + p[:, 1] / 2.4], 1)


def cm(p):
    """Plan position to centimetres: across from the middle of the handle, and up from the top of the wood."""
    p = np.asarray(p, float)
    return np.stack([(p[..., 0] - MID) * K, (TOP - p[..., 1]) * K], -1)


def along(points, k, round_=True):
    """Points at the given fractions of the way along a line."""
    p = follow(points, 600) if round_ else np.asarray(points, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    return np.stack([np.interp(np.asarray(k) * run[-1], run, p[:, i]) for i in (0, 1)], 1)


# ---------- outline of the head ----------

BIG = dict(
    neck=R(100, 110, 100, 335),
    top=np.concatenate([R(100, 110), B(1140, 155, 1000, 162, 850, 157, 700, 140, 560, 110, 420, 75, 300, 55, 180, 46)]),
    low=np.concatenate([R(100, 335), B(1140, 426, 1070, 455, 1000, 510, 945, 590, 905, 690, 880, 790, 862, 880, 856, 1000, 866, 1130, 882, 1250, 907, 1340, 958, 1505)]),
    end=B(958, 1505, 912, 1610),
    line=B(180, 46, 225, 115, 255, 180, 270, 250, 273, 340, 266, 430, 268, 520, 285, 620, 315, 740, 355, 860, 405, 970, 470, 1085, 560, 1220, 660, 1355, 760, 1465, 850, 1555, 912, 1610),
    edge=B(48, 50, 78, 95, 125, 143, 160, 195, 180, 255, 184, 330, 175, 420, 173, 520, 190, 630, 225, 760, 275, 890, 345, 1030, 425, 1165, 522, 1310, 620, 1430, 720, 1540, 800, 1618, 872, 1688),
)
SMALL = dict(
    neck=R(600, 117, 600, 309),
    top=R(600, 117, 660, 118, 780, 105, 850, 91, 900, 80),
    low=R(600, 309, 645, 328, 675, 352, 690, 374),
    end=None,
    line=R(900, 80, 881, 140, 850, 197, 808, 257, 755, 316, 690, 374),
    edge=R(960, 65, 963, 130, 942, 210, 892, 300, 832, 365, 772, 405, 702, 435),
)
CHEEK, BEVEL, KEEN = 1.62, .44, .03


def depth(p, line):
    """How far the face stands out from the middle: thick at the handle, thinning towards each blade."""
    x = np.abs(cm(p)[..., 0])
    d = np.sqrt(((p[..., None, :] - line) ** 2).sum(-1)).min(-1) * K
    f = through(np.clip(x, 0, 17), [0, 5.7, 7.6, 10.2, 17], [CHEEK, CHEEK, 1.16, .76, .56])
    return BEVEL + (f - BEVEL) * smooth(0, 3.2, d)


def flat_uv(p):
    return UV["head"]((p[..., 0] - LEFT) * K, (p[..., 1] - HIGH) * K)


def both(P, uv, out, parts):
    """Adds a surface on the front and its reflection on the back."""
    for side in (-1, 1):
        Q = P * [1, -side, 1]
        parts.append(grid(Q, uv, Q - np.asarray(out) * [1, -side, 1]))


def solid(p, y):
    x = cm(p)
    return np.stack([x[..., 0], y, x[..., 1]], -1)


def wall(p, y, out, parts):
    """The side of the metal between front and back, following a line."""
    x = cm(p)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))])
    P = np.stack([np.stack([x[:, 0], s * y, x[:, 1]], 1) for s in (-1, -.5, .5, 1)], 1)
    uv = UV["side"](.2 + run[:, None], 1.75 + np.array([[-1, -.5, .5, 1]]) * y[:, None])
    o = np.stack([out[:, 0], 0 * run, out[:, 1]], 1)
    parts.append(grid(P, uv, P - o[:, None]))


def outward(p, middle):
    """Which way is out along a line, in centimetres, away from the given plan position."""
    x = cm(p)
    d = np.gradient(x, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return n * np.where((n * (x - middle(x))).sum(1).mean() > 0, 1, -1)


def wing(w, across, down):
    """One blade with the arm that carries it, stretched between its four sides."""
    parts, dense = [], follow(w["line"], 300)
    u = np.linspace(0, 1, across)
    v = np.linspace(0, 1, down)
    low = follow(w["low"], 600)
    if w["end"] is not None:
        # The flat end of the beard begins at a sharp corner, so one step is put exactly there.
        low = np.concatenate([low, w["end"][1:]])
        run = np.cumsum(np.linalg.norm(np.diff(low, axis=0), axis=1))
        u = np.append(np.linspace(0, run[-2] / run[-1], across - 1), 1)
    C, D = along(w["top"], u), along(low, u, False)
    A, E = along(w["neck"], v, False), along(w["line"], v)
    U, V = u[:, None, None], v[None, :, None]
    P = (1 - U) * A[None] + U * E[None] + (1 - V) * C[:, None] + V * D[:, None] \
        - (1 - U) * (1 - V) * A[0] - (1 - U) * V * A[-1] - U * (1 - V) * E[0] - U * V * E[-1]
    # Evens out the inside of the sheet, so it follows the curved sides without folding over itself.
    for _ in range(1500):
        du, dv = (P[2:, 1:-1] - P[:-2, 1:-1]) / 2, (P[1:-1, 2:] - P[1:-1, :-2]) / 2
        f, g, h = [(q * r).sum(-1, keepdims=True) for q, r in ((dv, dv), (du, dv), (du, du))]
        cross = (P[2:, 2:] - P[2:, :-2] - P[:-2, 2:] + P[:-2, :-2]) / 4
        P[1:-1, 1:-1] = (f * (P[2:, 1:-1] + P[:-2, 1:-1]) + h * (P[1:-1, 2:] + P[1:-1, :-2]) - 2 * g * cross) / (2 * (f + h))
    # A narrow row along the top and bottom makes the rounded rim.
    rim = lambda q, r: q + (r - q) * np.minimum(.13 / K / np.linalg.norm(r - q, axis=-1, keepdims=True), .4)
    P = np.concatenate([P[:, :1], rim(P[:, :1], P[:, 1:2]), P[:, 1:-1], rim(P[:, -1:], P[:, -2:-1]), P[:, -1:]], 1)
    a, b = P[1:, :-1] - P[:-1, :-1], P[:-1, 1:] - P[:-1, :-1]
    turn = a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    assert (turn > 0).all() or (turn < 0).all(), f"the sheet folds over itself in {min((turn > 0).sum(), (turn < 0).sum())} places"
    y = depth(P, dense)
    y[:, [0, -1]] -= .10 * smooth(.2, .8, y[:, [0, -1]]) + .03
    v = np.concatenate([[0], [.004], v[1:-1], [.996], [1]])
    E = P[-1]
    both(solid(P, -y), flat_uv(P), [0, -1, 0], parts)
    # The sharpened edge.
    F = along(w["edge"], v)
    k = np.array([0, .05, .55, 1])[:, None, None]
    Q = E[None] * (1 - k) + F[None] * k
    yy = np.array([1, .90, .42, 0])[:, None] * (y[-1] - KEEN)[None] + KEEN
    both(solid(Q, -yy), flat_uv(Q), [0, -1, 0], parts)
    outer = solid(np.stack([F, F], 1), np.array([[-KEEN, KEEN]]) + 0 * v[:, None])
    away = np.array([-1 if w is BIG else 1, 0, 0])
    parts.append(grid(outer, flat_uv(np.stack([F, F], 1)), outer - away))
    for j, way in ((0, 1), (-1, -1)):
        S = solid(np.stack([Q[:, j]] * 2, 1), np.stack([-yy[:, j], yy[:, j]], 1))
        parts.append(grid(S, UV["side"](.2 + np.linspace(0, 1.6, 4)[:, None] * [1, 1], 1.75 + S[..., 1]), S - [0, 0, way]))
    up = np.stack([0 * u, 0 * u + 1], 1)
    wall(C, y[:, 0], up, parts)
    corner = across - 1 if w["end"] is not None else across
    wall(D[:corner], y[:corner, -1], outward(D[:corner], lambda x: x * [0, 0] + [-15, -14] if w is BIG else x * [0, 0] + [8, 5]), parts)
    if w["end"] is not None:
        wall(D[-2:], y[-2:, -1], np.array([[.9, -.45]] * 2), parts)
    return parts


# ---------- middle of the head ----------

TONGUE_Y, TONGUE_W = [285, 600, 880, 950, 1010, 1060, 1095, 1115, 1124], [90, 90, 90, 84, 71, 54, 36, 19, 5]
DISCS = [(347, 197, 70, .13), (343, 592, 76, .12), (343, 815, 76, .12)]


def middle():
    parts = []
    x = np.linspace(100, 600, 11)
    top = R(100, 110, 230, 97, 345, 97, 480, 100, 560, 113, 600, 117)
    low = R(100, 335, 190, 318, 260, 306, 345, 300, 440, 300, 530, 303, 600, 309)
    px = 420 + x / 2.4
    t, b = through(px, top[:, 0], top[:, 1]), through(px, low[:, 0], low[:, 1])
    v = np.array([0, .012, .5, .988, 1])
    P = np.stack([np.repeat(px[:, None], 5, 1), t[:, None] + (b - t)[:, None] * v], -1)
    y = np.full(P.shape[:2], CHEEK)
    y[:, [0, -1]] -= .13
    both(solid(P, -y), flat_uv(P), [0, -1, 0], parts)
    wall(P[:, 0], y[:, 0], np.array([[0, 1]] * 11), parts)
    wall(P[:, -1], y[:, -1], np.array([[0, -1]] * 11), parts)
    # The long tongue that runs down over the wood.
    rows = np.array([285, 440, 600, 760, 880, 950, 1010, 1060, 1095, 1115, 1124])
    w = through(rows, TONGUE_Y, TONGUE_W)
    side = np.stack([-w, -w, -np.maximum(w - 7, w * .3), 0 * w, np.maximum(w - 7, w * .3), w, w], 1)
    P = np.stack([R(*np.stack([343 + side[:, j], rows], 1).ravel()) for j in range(7)], 1)
    y = np.array([[.95, CHEEK - .16, CHEEK - .02, CHEEK, CHEEK - .02, CHEEK - .16, .95]]) + 0 * w[:, None]
    y[-1, 1:-1] = CHEEK - .16
    S = solid(P, -y)
    both(S[:, 1:-1], flat_uv(P[:, 1:-1]), np.array([0, -1, 0]), parts)
    for j, k in ((0, 1), (-1, -2)):
        both(S[:, [j, k]], UV["side"](.2 + (rows[:, None] - 285) / 2.4 * K, 1.75 + S[:, [j, k], 1]), np.array([-1 if j == 0 else 1, 0, 0]), parts)
    both(np.stack([S[-1, 1:-1], S[-1, 1:-1] * [1, 0, 1] - [0, .95, 0]]), flat_uv(np.stack([P[-1, 1:-1]] * 2)), [0, 0, -1], parts)
    # Three raised medallions.
    a = np.linspace(0, 2 * np.pi, 25)
    for cx, cy, r, h in DISCS:
        rings = [(r + 2, CHEEK - .05), (r, CHEEK + h * .6), (r - 5, CHEEK + h), (r * .5, CHEEK + h), (.5, CHEEK + h)]
        P = np.stack([R(*np.stack([cx + q * np.cos(a), cy + q * np.sin(a)], 1).ravel()) for q, _ in rings])
        S = solid(P, -np.array([[q] * 25 for _, q in rings]))
        out = np.stack([np.cos(a), 0 * a - 1, -np.sin(a)], 1) * [.5, 1, .5]
        both(S, flat_uv(P), out[None], parts)
    return parts


def lean(P):
    """Tips the axe a little so the bent handle passes straight through the hand."""
    x, z = P[:, 0] - np.interp(HAND, DOWN, SHIFT), P[:, 2] + HAND
    c, s = np.cos(LEAN), np.sin(LEAN)
    return np.stack([x * c + z * s, P[:, 1], z * c - x * s - HAND], 1)


def head():
    P, uv, T = join(wing(BIG, 23, 26) + wing(SMALL, 9, 11) + middle())
    return lean(P) - [0, 0, HEAD_MID], uv, T


# ---------- handle ----------

# Down from the top, sideways shift, half width and half depth of the wood.
WOOD = np.array([
    (-.55, -.20, 2.45, 1.02), (-.35, -.20, 2.72, 1.22), (0, -.20, 2.80, 1.30), (5.6, 0, 3.0, 1.32), (6.4, .02, 3.42, 1.34), (7.6, .04, 3.64, 1.36), (10.7, .10, 3.62, 1.36), (14.8, .10, 3.46, 1.36), (18.4, -.08, 3.16, 1.36),
    (21.9, -.36, 2.76, 1.38), (24.9, -.62, 2.42, 1.40), (29.0, -.80, 2.18, 1.42), (35.1, -.80, 2.05, 1.44), (40.3, -.42, 1.93, 1.46), (44.3, .02, 1.90, 1.46), (49.0, .75, 1.90, 1.47), (55.6, 2.05, 1.94, 1.48),
    (61.3, 3.10, 1.96, 1.50), (63.8, 3.50, 1.96, 1.50), (67.8, 3.86, 2.0, 1.52), (73.5, 4.10, 2.22, 1.58), (78.4, 3.80, 2.55, 1.68), (81.8, 3.20, 2.86, 1.80), (82.7, 3.00, 2.96, 1.86)])
DOWN, SHIFT = WOOD[:, 0], WOOD[:, 1]
# The carved beast, traced from a close picture: how far down it, then its left and right outline.
BEAST = np.array([(175, 225, 790), (240, 243, 793), (330, 190, 786), (450, 178, 762), (560, 165, 755), (700, 135, 764), (800, 84, 770), (900, 98, 748), (1000, 158, 700), (1080, 228, 618), (1125, 310, 510), (1145, 408, 418)], float)


def beast_at(y):
    """How far down a height in the beast picture is, with its sideways shift, half width and half depth."""
    l, r = through(y, BEAST[:, 0], BEAST[:, 1]), through(y, BEAST[:, 0], BEAST[:, 2])
    w = (r - l) / 2 * .0107
    deep = through(y, [175, 240, 330, 560, 800, 900, 1000, 1080, 1125, 1145], [1.62, 1.66, 1.78, 1.98, 2.12, 2.04, 1.72, 1.22, .66, .04])
    return np.stack([82.45 + (y - 175) * .0112, 2.95 + ((l + r) / 2 - 507) * .0107, w, deep], -1)


KNOB = beast_at(np.array([175, 205, 240, 285, 330, 390, 450, 560, 640, 720, 800, 860, 920, 980, 1035, 1080, 1110, 1130, 1145], float))
HALF = 6.4       # width of the painted strip from one edge of the wood to the other
SIDES = 9
WRAP = (40.2, 64.2)


def ring(shift, w, d, n=SIDES):
    """The front half of a rounded cross section, from one edge to the other, and the same for the back."""
    a = np.linspace(np.pi, 2 * np.pi, n)
    c, s = np.cos(a), np.sin(a)
    x, y = np.sign(c) * np.abs(c) ** .84, -np.abs(s) ** .84
    return shift + w * x, d * y


def bar(rows, uv, parts):
    """A solid with rounded sides through a list of cross sections."""
    R_ = [ring(*r[1:]) for r in rows]
    P = np.array([[(x, y, -r[0]) for x, y in zip(*q)] for r, q in zip(rows, R_)])
    t = np.linspace(.06, HALF - .06, SIDES)
    middle_ = np.array([[(r[1], 0, -r[0])] * SIDES for r in rows])
    for side in (1, -1):
        Q = P * [1, side, 1]
        parts.append(grid(Q, uv(-P[..., 2], np.broadcast_to(t, P.shape[:2])), middle_))


def wood_at(d):
    return np.stack([d] + [through(d, DOWN, WOOD[:, i]) for i in (1, 2, 3)], 1)


def handle():
    parts = []
    first = np.unique(np.concatenate([DOWN[DOWN < WRAP[0]], np.linspace(23, 38, 7), [WRAP[0] + .1]]))
    last = np.unique(np.concatenate([DOWN[DOWN > WRAP[1]], np.linspace(66, 80, 6), [WRAP[1] - .1]]))
    bar(wood_at(first), UV["upper"], parts)
    bar(wood_at(last), UV["lower"], parts)
    # The top of the wood, showing above the head.
    x, y = ring(*WOOD[0, 1:])
    P = np.stack([np.stack([x, 0 * y + k * y, 0 * x + .55], 1) for k in (1, .33, -.33, -1)])
    parts.append(grid(P, UV["upper"](.9 + P[..., 1] * .4, 3.2 + P[..., 0]), P - [0, 0, 1]))
    # The rim at the bottom of the carved part.
    r = WOOD[-1].copy()
    q = np.array([[r[0], *r[1:]], [r[0] + .12, r[1], r[2] - .06, r[3] - .06], [r[0] + .14, r[1], 2.4, 1.4]])
    bar(q, UV["lower"], parts)
    # Leather around the grip, with a soft lip at each end.
    d = np.concatenate([[WRAP[0], WRAP[0] + .02, WRAP[0] + .16], np.linspace(WRAP[0] + 1, WRAP[1] - 1, 13), [WRAP[1] - .16, WRAP[1] - .02, WRAP[1]]])
    g = wood_at(d)
    more = np.array([-.05, .07, .13] + [.14] * 13 + [.13, .07, -.05])
    g[:, 2:] += more[:, None]
    bar(g, UV["lower"], parts)
    bar(KNOB, UV["lower"], parts)
    bar(np.array([(91.6, .55, .72, .55), (92.6, .42, 1.02, .66), (93.2, .36, .96, .60), (94.0, .26, .52, .36), (LONG, .16, .03, .03)]), UV["lower"], parts)
    P, uv, T = join(parts)
    return lean(P) - [0, 0, -LONG / 2], uv, T


# ---------- drawings on the metal ----------

LEFT, HIGH = 70, 95


def diamond(c, r, squash=1.0):
    x, y = c
    return [(x, y - r), (x + r * squash, y), (x, y + r), (x - r * squash, y), (x, y - r), (x + r * squash, y)]


def tree():
    """The branching rune tree on the big blade: straight strokes, curves and diamonds."""
    s, d = [], []
    line = lambda *p: s.append(B(*p))
    bend = lambda *p: s.append(follow(B(*p), 60))
    mark = lambda x, y, r: d.append(B(*np.ravel(diamond((x, y), r))))
    # Along the arm.
    line(1165, 278, 1194, 266)
    mark(1225, 262, 33); line(1225, 230, 1225, 294); line(1194, 262, 1256, 262);
    mark(1128, 280, 38); line(1122, 243, 1122, 198); line(1100, 198, 1142, 198); line(1102, 224, 1142, 224)
    mark(1135, 344, 32); line(1135, 318, 1135, 370); line(1108, 344, 1162, 344)
    bend(1096, 266, 1070, 240, 1048, 224)
    for x in (1018, 940, 862):
        mark(x, 222, 29)
    line(989, 222, 969, 222); line(911, 222, 891, 222); line(833, 222, 816, 222); line(825, 190, 825, 262); line(812, 190, 838, 190); line(812, 262, 838, 262)
    bend(1092, 288, 1030, 297, 968, 307); mark(935, 310, 34); bend(902, 316, 850, 328, 814, 346); mark(782, 362, 37)
    # Twigs up from the middle of the tree.
    bend(757, 336, 738, 312, 712, 286, 660, 283, 610, 300); bend(712, 286, 723, 245, 714, 215, 729, 184)
    line(652, 256, 672, 216, 696, 262, 652, 256); line(660, 236, 636, 228); line(735, 328, 756, 304); line(704, 302, 728, 276); line(640, 268, 640, 300)
    # Left.
    bend(748, 372, 690, 393, 620, 398, 572, 380, 556, 366); mark(550, 348, 29); line(521, 348, 492, 350); line(536, 328, 526, 314); line(505, 338, 512, 362)
    bend(546, 319, 537, 270, 536, 222); mark(537, 190, 31)
    bend(752, 386, 700, 430, 640, 456, 570, 474); mark(541, 488, 31); line(516, 504, 470, 526); line(464, 508, 480, 540); line(488, 500, 504, 526)
    # Down on the left.
    bend(748, 400, 680, 480, 636, 570, 615, 680, 609, 800, 619, 918)
    mark(547, 650, 28); line(575, 650, 642, 652); line(642, 636, 642, 668); line(547, 622, 547, 598); line(533, 608, 561, 608); line(519, 650, 488, 648); line(498, 636, 498, 662); line(547, 678, 547, 702); line(533, 692, 561, 692)
    mark(565, 800, 28); line(593, 800, 638, 788); line(537, 800, 522, 801); line(626, 768, 644, 822)
    mark(578, 930, 28); line(606, 926, 619, 918, 634, 970); line(614, 972, 658, 966)
    # Down the middle.
    bend(760, 402, 715, 470, 690, 570, 682, 686); mark(680, 725, 38); bend(682, 764, 688, 840, 704, 908)
    line(692, 866, 650, 840); line(692, 866, 734, 824); line(684, 850, 672, 832)
    line(704, 908, 750, 1066); line(728, 1052, 750, 1066, 774, 1044); bend(704, 908, 752, 940, 780, 976); mark(789, 1001, 27); bend(704, 908, 685, 956, 683, 1004); mark(685, 1032, 28)
    # Down on the right.
    bend(776, 400, 744, 460, 738, 540, 744, 620, 753, 682)
    line(742, 540, 812, 530); mark(844, 543, 30); line(874, 548, 902, 556); line(884, 522, 874, 586); line(894, 526, 890, 580); line(770, 524, 776, 552)
    mark(772, 645, 26); line(796, 652, 852, 690); line(822, 640, 828, 716); line(788, 625, 796, 604); line(836, 652, 862, 660); line(812, 704, 836, 718)
    line(806, 386, 852, 442); line(784, 428, 836, 402, 852, 374); line(826, 440, 852, 456)
    # Below the second diamond.
    bend(926, 343, 900, 380, 905, 440, 931, 490, 926, 545); line(874, 380, 918, 386); line(890, 364, 902, 412); line(931, 490, 972, 470); line(924, 502, 978, 492)
    bend(950, 340, 972, 382, 987, 436); line(972, 384, 1022, 400); line(988, 408, 960, 430); line(992, 404, 1002, 440)
    q = lambda *p: s.append(R(*p))
    # The panel over the handle and the small blade.
    m = lambda x, y, r: d.append(R(*np.ravel(diamond((x, y), r))))
    q(138, 206, 174, 203); m(203, 202, 29); q(203, 173, 203, 138); q(186, 140, 221, 140); q(186, 160, 221, 160); q(203, 231, 203, 262); q(186, 244, 221, 244); q(186, 260, 221, 260); q(232, 199, 274, 197)
    q(420, 198, 628, 209); m(660, 210, 33); q(693, 210, 720, 210); q(660, 177, 660, 153); q(660, 243, 660, 264); q(590, 150, 590, 262)
    q(574, 148, 590, 168, 608, 148); q(574, 190, 610, 188); q(576, 236, 606, 234); q(576, 260, 606, 260); q(710, 202, 710, 218); q(652, 156, 668, 156); q(652, 262, 668, 262)
    return s, d


def braid(a, b, n, w=.94):
    """Two strands that cross over each other between two lines."""
    k = np.linspace(0, 1, n * 16 + 1)
    p, q = along(a, k), along(b, k)
    mid, half = (p + q) / 2, (q - p) / 2
    swing = np.sin(np.pi * n * k)[:, None] * w * .86
    return [mid + half * swing, mid - half * swing]


# The two gold lines on each blade that hold a braid between them.
BAND = (B(186, 66, 225, 117, 255, 182, 270, 250, 274, 340, 268, 430, 270, 520, 288, 620, 318, 740, 358, 860, 408, 970, 473, 1085, 563, 1220, 663, 1355, 763, 1465, 852, 1553, 908, 1602),
        B(300, 74, 335, 150, 355, 220, 361, 320, 359, 420, 369, 540, 391, 650, 431, 780, 482, 900, 546, 1040, 621, 1170, 711, 1290, 802, 1390, 882, 1460, 936, 1510))
BAND2 = (R(892, 92, 872, 146, 838, 204, 794, 264, 742, 320, 697, 360), R(824, 112, 800, 170, 762, 230, 716, 285, 678, 322))


def gold_lines():
    g = [follow(p, 200) for p in BAND + BAND2] + braid(*BAND, 17) + braid(*BAND2, 5)
    g += [follow(np.concatenate([B(300, 74, 420, 98, 560, 132, 700, 162, 850, 180, 1000, 184, 1130, 179), R(80, 137, 152, 126)]), 200),
          follow(np.concatenate([B(936, 1510, 882, 1350, 850, 1180, 836, 1010, 846, 880, 871, 760, 930, 600, 1000, 494, 1080, 424, 1190, 366, 1262, 348)]), 200)]
    g += [R(152, 126, 152, 166, 115, 172, 115, 262, 152, 266, 152, 280), R(517, 118, 517, 155, 558, 155, 558, 258, 520, 262, 520, 280)]
    curve = lambda *p: g.append(follow(R(*p), 100))
    curve(152, 126, 230, 113, 345, 108, 460, 111, 517, 118); curve(517, 121, 600, 131, 700, 129, 824, 112); curve(520, 280, 590, 288, 640, 303, 678, 322)
    curve(152, 280, 200, 276, 250, 280, 296, 296, 343, 318); curve(520, 280, 480, 278, 432, 281, 390, 297, 343, 318)
    # The knots on the tongue. Each stroke is drawn on both sides of the middle.
    for m in (1, -1):
        c = lambda *p, m=m: g.append(follow(R(*np.ravel([(343 + (x - 343) * m, y) for x, y in np.reshape(p, (-1, 2))])), 60))
        c(290, 296, 312, 346, 343, 385, 378, 430, 402, 490, 412, 545)
        c(343, 318, 318, 345, 294, 388, 285, 415, 309, 430, 343, 466, 366, 500, 376, 520)
        c(300, 664, 283, 683, 268, 704); c(268, 704, 283, 724, 300, 744)
        c(310, 953, 290, 938, 292, 916, 310, 908, 329, 916, 331, 938, 310, 966, 286, 990, 312, 1016, 343, 1046, 362, 1066)
        c(318, 960, 343, 990, 372, 1018, 396, 1042); c(343, 990, 314, 1016, 290, 1044)
    return g


def runes():
    """Small black letters on the sharpened edge."""
    out = []
    for x, y, a, strokes in ((212, 480, 0, [(-1, -1, 1, 1), (1, -.8, -1, .8)]), (240, 645, 0, [(-1, -1.2, -.4, .2), (-.4, .2, .8, -.4), (.8, -.4, 1, 1.4)]), (305, 868, -.2, [(-1, -.8, 1, -.8), (-1, .1, 1, -.2), (-1, .1, 0, 1), (0, 1, 1, .4)]),
                             (393, 1060, .1, [(-.9, -.7, .9, .7), (.2, -1.2, -.2, 1.2)]), (515, 1275, 0, [(-.8, -1, 1.1, 0), (1.1, 0, -.6, 1.1), (-.6, 1.1, -.8, -1)]), (662, 1458, -.4, [(0, 1.1, 0, 0), (0, 0, -.8, -1), (0, 0, .8, -1)]), (828, 1622, .3, [(-.9, .8, -.6, -.8), (-.6, -.8, .6, .8), (.6, .8, .9, -.8)])):
        c, s = np.cos(a), np.sin(a)
        out += [B(*np.ravel([(x + 17 * (p * c - q * s), y + 17 * (p * s + q * c)) for p, q in ((i, j), (k, l))])) for i, j, k, l in strokes]
    return out


def paint_head():
    c = Canvas(37.2, 28.6, 48)
    pt = lambda p: [((x - LEFT) * K, (y - HIGH) * K) for x, y in np.asarray(p)]
    strokes = lambda lines, w: c.mask(lambda p: [p.line(pt(q), w) for q in lines])
    cloud, fine, grit, blot = c.clouds(6), c.noise(.05), c.specks(.10), c.clouds(1.9)
    # Old forged steel, pitted all over.
    c.paint(np.array([.225, .232, .240]) * (1 + .20 * cloud + .13 * blot + .05 * fine + .06 * grit)[..., None], rough=.40 + .05 * cloud, metal=1)
    pits = smooth(.55, 1.0, c.specks(.115) + .22 * c.clouds(3))
    c.paint([.035, .036, .040], rough=.7, mask=.72 * pits)
    c.height += .005 * c.specks(1.2) + .002 * grit - .012 * pits
    big, small = [np.concatenate([along(w["line"], np.linspace(0, 1, 200)), along(w["edge"], np.linspace(1, 0, 200))]) for w in (BIG, SMALL)]
    ground = c.mask(lambda p: [p.polygon(pt(q)) for q in (big, small)])
    # The knotwork strip along each blade is a little darker than the rest.
    strip = c.mask(lambda p: [p.polygon(pt(np.concatenate([follow(a, 200), follow(b, 200)[::-1]]))) for a, b in (BAND, BAND2)])
    c.paint([.135, .140, .150], rough=.46, mask=.55 * strip)
    tongue = c.mask(lambda p: p.polygon(pt(R(*np.ravel([(343 - w, y) for y, w in zip(TONGUE_Y, TONGUE_W)] + [(343 + w, y) for y, w in list(zip(TONGUE_Y, TONGUE_W))[::-1]])))))
    # The sharpened steel, polished with fine marks running across it.
    grind = c.noise(1.8, .05) * .5 + c.noise(.05, 1.8) * .5
    c.paint(np.array([.60, .61, .62]) * (1 + .05 * cloud + .06 * grind)[..., None], rough=.20 + .03 * grind, metal=1, mask=ground)
    c.height *= 1 - ground
    c.height += .0012 * grind * ground
    s, d = tree()
    dark = np.maximum(strokes(s, .125), strokes(d, .135))
    wide = np.maximum(strokes(s, .26), strokes(d, .27))
    marks = strokes(runes(), .11)
    tri = []
    for x, y, a in ((387, 165, .1), (405, 378, 0), (420, 603, -.1), (476, 800, .15), (577, 1020, .5), (692, 1205, .6), (832, 1378, .6)):
        tri.append(B(*np.ravel([(x + 27 * np.cos(a + k * 2.0944), y + 27 * np.sin(a + k * 2.0944)) for k in (0, 1, 2, 3, 4)])))
    gold_s = gold_lines()
    disc = {i: np.hypot(c.s - pt(R(x, y))[0][0], c.t - pt(R(x, y))[0][1]) / (r / 2.4 * K) for i, (x, y, r, _) in enumerate(DISCS)}
    over = [smooth(1.05, .98, q) for q in disc.values()]
    clear = 1 - np.maximum(over[1], over[2])
    gold = np.maximum(strokes(gold_s, .095), strokes(tri, .125)) * clear
    groove = np.maximum(strokes(gold_s, .21), strokes(tri, .25)) * clear
    # Dark engraved lines, with soft soot around them.
    for m, k in ((wide, .30), (dark, .97), (strokes(runes(), .20), .30), (marks, .97)):
        c.paint([.011, .011, .013], rough=.72, mask=m * k)
    c.paint([.030, .030, .034], rough=.6, mask=.35 * np.clip(blur(wide, .35 * c.scale) * 1.6, 0, 1) * (1 - ground) * smooth(-.6, .8, blot))
    c.height -= .055 * dark + .030 * marks
    # Gold laid into grooves, worn away here and there.
    c.paint([.022, .018, .012], rough=.65, mask=.80 * groove)
    c.height -= .040 * groove
    worn = smooth(-1.1, -.5, c.noise(.7) + .4 * grit)
    c.paint(np.array([.72, .40, .075]) * (1 + .12 * fine + .10 * blot)[..., None], rough=.30, metal=1, mask=gold * (.35 + .65 * worn))
    c.height += .030 * gold
    # The gold medallion with its three spirals.
    q = disc[0]
    x0, y0 = pt(R(347, 197))[0]
    size = 70 / 2.4 * K
    whirl = []
    for k in range(3):
        a = k * 2.0944 - np.pi / 2
        cx, cy = x0 + .47 * size * np.cos(a), y0 + .47 * size * np.sin(a)
        t = np.linspace(0, 1, 70)
        r = size * (.045 + .33 * t)
        whirl.append(np.stack([cx + r * np.cos(a + 3.0 + 11.5 * t), cy + r * np.sin(a + 3.0 + 11.5 * t)], 1))
        b = a + 1.0472
        whirl.append(np.stack([x0 + size * .80 * np.cos(b) + size * .13 * t * np.cos(b + 7 * t), y0 + size * .80 * np.sin(b) + size * .13 * t * np.sin(b + 7 * t)], 1))
        whirl.append(np.stack([x0 + size * (.10 + .30 * t) * np.cos(b - .4 + .8 * t), y0 + size * (.10 + .30 * t) * np.sin(b - .4 + .8 * t)], 1))
    inside = smooth(.93, .90, q)
    ridge = c.mask(lambda p: [p.line(w, .075) for w in whirl]) * inside
    c.paint(np.array([.66, .345, .055]) * (1 + .06 * fine)[..., None], rough=.36, metal=1, mask=smooth(1.0, .97, q))
    c.height = c.height * (1 - over[0]) + (.045 * ridge + .05 * np.exp(-((q - .945) / .035) ** 2)) * over[0]
    c.paint([.27, .115, .015], rough=.5, mask=.75 * inside * (1 - ridge) * smooth(.0, .8, blur(ridge, .05 * c.scale)))
    c.paint([.92, .58, .16], rough=.22, mask=.6 * ridge)
    # The two medallions on the tongue: a gold ring with a diamond, and one with a triangle.
    for i, shape in ((1, [(343, 540), (395, 592), (343, 644), (291, 592)]), (2, [(297, 783), (389, 783), (343, 868)])):
        q = disc[i]
        c.paint(np.array([.105, .110, .118]) * (1 + .2 * blot + .1 * grit)[..., None], rough=.45, metal=1, mask=over[i])
        c.height = c.height * (1 - over[i]) + over[i] * (.004 * c.specks(.3) - .05 * smooth(.80, .76, q))
        mid = np.mean(shape, 0)
        face = lambda k: pt(R(*np.ravel([mid + (np.array(p) - mid) * k for p in shape])))
        plate = c.mask(lambda p: p.polygon(face(.98)))
        inner = c.mask(lambda p: p.polygon(face(.60 if i == 1 else .52)))
        core = c.mask(lambda p: p.polygon(face(.26)))
        c.height += .05 * plate - .05 * inner + .03 * core
        c.paint([.020, .020, .023], rough=.65, mask=.8 * over[i] * np.clip(np.exp(-((q - .985) / .05) ** 2) + np.exp(-((q - .77) / .035) ** 2), 0, 1))
        c.paint([.72, .40, .075], rough=.28, metal=1, mask=np.clip(np.exp(-((q - .875) / .062) ** 6), 0, 1))
        c.paint([.74, .42, .085], rough=.28, metal=1, mask=np.clip(plate - inner, 0, 1))
        c.paint([.060, .062, .068], rough=.55, mask=.7 * inner * (1 - core))
        if i == 1:
            hub = c.mask(lambda p: p.dot(*pt(R(343, 592))[0], .20))
            c.height += .05 * hub
            c.paint([.10, .10, .11], rough=.4, mask=hub)
    # A small silver knot between them.
    t = np.linspace(0, 2 * np.pi, 80)
    eight = pt(R(*np.ravel(np.stack([343 + 47 * np.sin(t), 703 + 26 * np.sin(t) * np.cos(t) * 1.35], 1))))
    loop, bed = c.mask(lambda p: p.line(eight, .155)), c.mask(lambda p: p.line(eight, .36))
    c.paint([.030, .031, .035], rough=.6, mask=.75 * bed)
    c.height += .05 * loop - .02 * bed
    c.paint([.42, .43, .45], rough=.28, metal=1, mask=loop)
    # The rivet near the end of the tongue.
    rx, ry = pt(R(331, 1074))[0]
    r = np.hypot(c.s - rx, c.t - ry)
    c.paint([.44, .45, .47], rough=.30, metal=1, mask=smooth(.40, .36, r))
    c.height += .10 * np.sqrt(np.clip(1 - (r / .39) ** 2, 0, 1))
    c.shade *= 1 - .6 * np.exp(-((r - .42) / .06) ** 2)
    # Rims are rubbed bright, and the edge of the sharpened part is dark against the face.
    rims = strokes([along(w[k], np.linspace(0, 1, 200)) for w in (BIG, SMALL) for k in ("top", "low")] + [R(100, 110, 230, 97, 345, 97, 480, 100, 560, 113, 600, 117)], .16)
    c.paint([.50, .51, .53], rough=.26, mask=.65 * rims * smooth(-.8, .4, c.noise(.9)))
    keen = strokes([along(w["edge"], np.linspace(0, 1, 300)) for w in (BIG, SMALL)], .14)
    c.paint([.82, .83, .84], rough=.12, mask=.8 * keen)
    step = strokes([along(w["line"], np.linspace(0, 1, 300)) for w in (BIG, SMALL)], .10)
    c.paint([.10, .10, .11], rough=.5, mask=.55 * step)
    c.paint([.34, .345, .36], rough=.3, mask=.5 * c.scratches(170, 3.2, .003, .6, 6.3))
    edge = np.clip(1 - np.abs(blur(tongue, .12 * c.scale) * 2 - 1), 0, 1) * (c.t > (R(343, 330)[0, 1] - HIGH) * K)
    c.shade *= 1 - .55 * edge
    c.cavities(.09, 1.5)
    c.tint(.45 + .55 * c.shade)
    return c


def paint_side():
    c = Canvas(41, 3.5, 40)
    cloud, fine = c.clouds(3), c.noise(1.6, .06)
    c.paint(np.array([.165, .170, .178]) * (1 + .22 * cloud + .14 * fine)[..., None], rough=.40 + .05 * cloud, metal=1)
    c.paint([.035, .035, .038], rough=.65, mask=.5 * smooth(.3, 1.1, c.specks(.15) + .3 * cloud))
    c.height += .004 * fine + .004 * c.specks(.4)
    c.scratches(80, 2, .004, 0, .6)
    c.cavities(.12, 1.2)
    return c


# ---------- carving and leather on the handle ----------

def around(f):
    """Position across the painted strip for a place between the left (-1) and right (1) outline."""
    f = np.clip(f, -.985, .985)
    return HALF * (.5 + .97 * np.arcsin(np.sign(f) * np.abs(f) ** (1 / .84)) / np.pi)


def on_wood(p):
    """Tracing position on the wood to its painted strip."""
    p = R(*np.ravel(p))
    down = (p[:, 1] - TOP) * K
    x = (p[:, 0] - MID) * K
    return np.stack([down, around((x - through(down, DOWN, SHIFT)) / through(down, DOWN, WOOD[:, 2]))], 1)


def on_low(p):
    """The same for the picture of the carving below the grip."""
    x, y = np.reshape(p, (-1, 2)).astype(float).T
    rows = [60, 100, 300, 500, 700, 900, 1000, 1100, 1200, 1280]
    l, r = np.interp(y, rows, [1000, 1005, 1035, 1055, 1060, 1040, 1030, 1000, 960, 940]), np.interp(y, rows, [1285, 1290, 1320, 1350, 1380, 1392, 1390, 1385, 1375, 1365])
    f = (x - l) / (r - l)
    t, b = 105 - 70 * f, 1250 + 70 * f
    return np.stack([64.2 + 17.9 * (y - t) / (b - t), around(2 * f - 1)], 1)


def on_beast(p):
    x, y = np.reshape(p, (-1, 2)).astype(float).T
    d = beast_at(np.clip(y, 175, 1140))
    return np.stack([d[:, 0], around((2.95 + (x - 507) * .0107 - d[:, 1]) / np.maximum(d[:, 2], .3))], 1)


def carving():
    """The serpent above the grip and the knotwork below it."""
    g = []
    c = lambda *p: g.append(follow(on_wood(np.reshape(p, (-1, 2))), 80))
    # The serpent's crest, neck and coils.
    c(243, 1100, 246, 1150, 262, 1176, 284, 1180); c(262, 1138, 268, 1166); c(248, 1206, 262, 1196, 262, 1222, 248, 1222, 248, 1206)
    c(272, 1198, 286, 1194, 286, 1216, 273, 1218, 272, 1198); c(296, 1190, 314, 1188, 312, 1212, 298, 1212, 296, 1190)
    c(250, 1232, 244, 1290); c(268, 1230, 262, 1290, 276, 1312, 316, 1342, 336, 1384, 320, 1426, 262, 1444, 224, 1436)
    c(300, 1228, 282, 1250, 288, 1290, 334, 1330, 354, 1384, 338, 1442, 280, 1464, 222, 1452)
    c(234, 1288, 268, 1330, 306, 1372, 318, 1412); c(228, 1318, 262, 1362, 292, 1416); c(226, 1344, 246, 1384, 266, 1424); c(224, 1372, 234, 1400, 244, 1420); c(262, 1312, 300, 1350, 326, 1392)
    c(218, 1466, 246, 1510, 290, 1560, 310, 1612); c(240, 1464, 276, 1512, 312, 1536); c(280, 1478, 290, 1506); c(298, 1474, 306, 1502); c(318, 1474, 320, 1500); c(230, 1500, 262, 1546, 288, 1590)
    c(222, 1540, 244, 1562, 262, 1546, 254, 1530); c(232, 1594, 240, 1584, 248, 1594, 240, 1604, 232, 1594); c(254, 1570, 264, 1560, 270, 1572, 260, 1582, 254, 1570)
    c(330, 1580, 336, 1630, 350, 1682); c(352, 1556, 354, 1620, 370, 1690); c(342, 1500, 366, 1486, 392, 1500, 376, 1536, 348, 1530, 352, 1508, 374, 1512); c(384, 1470, 398, 1466)
    c(300, 1616, 262, 1612, 244, 1648, 262, 1692, 306, 1698); c(312, 1650, 294, 1632, 270, 1642, 266, 1666, 286, 1682, 306, 1668, 294, 1652, 282, 1660)
    c(226, 1690, 234, 1740, 268, 1782, 300, 1834); c(246, 1700, 262, 1746, 296, 1784, 318, 1830); c(262, 1712, 290, 1756, 320, 1752, 324, 1722, 306, 1712); c(228, 1764, 246, 1812, 258, 1862)
    c(330, 1706, 344, 1744, 362, 1740, 356, 1716); c(352, 1762, 364, 1790); c(334, 1784, 360, 1822, 352, 1876, 318, 1880, 316, 1848, 338, 1844)
    c(226, 1880, 262, 1900, 300, 1950, 312, 2010); c(246, 1868, 288, 1888, 326, 1940, 340, 2000); c(270, 1862, 318, 1896, 354, 1950, 366, 1980); c(228, 1920, 250, 1960, 244, 2010, 270, 2036, 294, 2008, 270, 1984); c(228, 1960, 232, 2010, 246, 2050)
    for k in range(5):
        c(322 - 9 * k, 2130, 330 - 7 * k, 2030 + 18 * k, 372, 2004 + 22 * k, 404 + 5 * k, 2032 + 24 * k)
    c(250, 2050, 272, 2090, 300, 2130)

    q = lambda *p: g.append(follow(on_low(p), 80))
    # Crossing ribbons under the grip and the loop below them.
    q(1060, 105, 1130, 165, 1200, 230, 1275, 290); q(1088, 100, 1152, 155, 1215, 205, 1290, 262); q(1205, 48, 1172, 110, 1146, 158); q(1240, 60, 1214, 150, 1180, 230, 1140, 306, 1112, 384, 1122, 446)
    q(1262, 90, 1240, 170, 1226, 220); q(1196, 236, 1240, 290, 1262, 352, 1244, 424, 1192, 464, 1140, 450); q(1150, 440, 1132, 384, 1162, 334, 1212, 334, 1228, 376, 1206, 412, 1172, 404, 1166, 374, 1192, 362)
    q(1052, 160, 1086, 220, 1072, 300, 1084, 380); q(1290, 300, 1298, 420, 1280, 500); q(1256, 330, 1284, 380)
    # The ribbed arch.
    q(1062, 570, 1110, 505, 1180, 480, 1250, 500, 1292, 556); q(1084, 606, 1120, 540, 1180, 512, 1240, 530, 1264, 572)
    q(1106, 580, 1128, 640, 1118, 690); q(1138, 550, 1156, 610, 1152, 660); q(1170, 540, 1184, 584, 1178, 616); q(1204, 538, 1210, 570)
    # The curled beast.
    q(1182, 706, 1180, 640, 1226, 592, 1292, 598, 1334, 646, 1348, 722, 1322, 776, 1270, 815, 1232, 800); q(1262, 662, 1284, 684, 1262, 708, 1240, 684, 1262, 662)
    q(1212, 690, 1222, 744, 1262, 764, 1304, 742, 1314, 688, 1290, 640, 1248, 632, 1220, 656); q(1332, 560, 1352, 620, 1368, 720); q(1246, 790, 1262, 776, 1286, 786)
    q(1080, 660, 1112, 690, 1150, 670); q(1094, 720, 1140, 716, 1166, 750, 1200, 790, 1206, 836); q(1076, 750, 1110, 760, 1140, 800, 1150, 830); q(1070, 800, 1090, 830)
    # Around the dark knot and in the corners.
    q(1052, 880, 1064, 960, 1090, 1040, 1116, 1090); q(1346, 830, 1352, 940, 1336, 1040, 1306, 1080); q(1210, 850, 1226, 880, 1216, 908)
    q(1040, 1104, 1010, 1172, 1018, 1230, 1062, 1246, 1100, 1214, 1130, 1186); q(1058, 1124, 1036, 1184, 1056, 1216, 1094, 1180, 1118, 1152); q(1070, 1090, 1100, 1120); q(1064, 1170, 1080, 1150)
    q(1352, 1090, 1296, 1120, 1262, 1184, 1278, 1240, 1312, 1246, 1338, 1200, 1336, 1150, 1310, 1136, 1288, 1176, 1300, 1212); q(1360, 1130, 1358, 1200, 1344, 1260)
    q(1186, 1190, 1222, 1196, 1190, 1222, 1204, 1252, 1244, 1254, 1238, 1224); q(1150, 1200, 1140, 1236, 1166, 1256); q(1240, 1190, 1250, 1204)
    q(1318, 120, 1312, 280, 1340, 480, 1366, 680, 1376, 900, 1372, 1100, 1364, 1290); q(1010, 120, 1044, 330, 1064, 520, 1066, 740, 1044, 900, 1034, 1010, 1000, 1110, 966, 1210)
    return g


def knot():
    """The wide dark knot below the grip."""
    g = []
    for p in ((1160, 868, 1130, 846, 1104, 866, 1116, 906, 1160, 948, 1204, 990, 1246, 1032, 1290, 1012, 1246, 966, 1204, 924, 1116, 1010, 1160, 1052, 1204, 1092, 1290, 1012),
              (1274, 882, 1294, 854, 1324, 866, 1316, 906, 1262, 950, 1204, 1004, 1160, 1050)):
        g.append(on_low(p))
    g += [on_low((1204, 1088, 1130, 1162)), on_low((1204, 1088, 1250, 1166)), on_low((1130, 1160, 1160, 1140, 1204, 1158, 1250, 1166))]
    return g


def beast():
    """The carved beast: thin cuts, wide cuts and hollows."""
    c = lambda *p: follow(on_beast(p), 90)
    thin = [c(790, 372, 704, 440, 668, 556, 612, 704), c(268, 286, 212, 312, 190, 384, 206, 452, 246, 474, 292, 500, 336, 540),
            c(232, 470, 200, 494, 186, 560, 210, 580), c(262, 588, 246, 680, 276, 752, 340, 780, 404, 752, 446, 690, 466, 618, 440, 574),
            c(196, 720, 208, 744, 196, 772, 176, 756), c(176, 830, 232, 818, 296, 862, 366, 912, 372, 952, 326, 980, 236, 942, 180, 880, 176, 830), c(282, 1090, 340, 1040), c(150, 600, 210, 640, 214, 700)]
    wide = [c(262, 246, 332, 272, 404, 344, 464, 404, 524, 484, 566, 572, 592, 680, 588, 742), c(214, 388, 236, 344, 292, 342, 342, 380, 368, 442, 358, 502, 332, 524), c(268, 606, 334, 592)]
    hollow = [c(424, 456, 474, 468, 532, 560, 548, 622, 520, 600, 480, 562, 432, 552, 410, 516, 424, 456), c(548, 676, 584, 740, 582, 800, 546, 872, 494, 892, 446, 862, 440, 804, 482, 744, 520, 716, 548, 676),
              c(276, 690, 296, 640, 330, 634, 362, 672, 362, 726, 326, 748, 292, 732, 276, 690), c(396, 700, 392, 640, 416, 604, 440, 610, 430, 650, 396, 700), c(200, 836, 236, 836, 288, 878, 340, 918, 340, 944, 310, 950, 240, 912, 200, 868, 200, 836)]
    fan = c(330, 252, 780, 280, 780, 360, 700, 440, 664, 556, 604, 700, 580, 580, 530, 480, 460, 390, 330, 252)
    return thin, wide, hollow, fan


def paint_wood():
    c = Canvas(96, HALF, 36)
    cloud = c.clouds(5)
    grain = c.noise(9, .10) * .6 + c.noise(4, .05) * .5 + .45 * np.sin(2 * np.pi * (c.t / .55 + .5 * c.noise(12, 1.4)))
    c.paint(np.array([.090, .045, .029]) * (1 + .28 * grain + .22 * cloud)[..., None], rough=.52 + .05 * grain, metal=0)
    c.paint([.032, .015, .010], rough=.62, mask=.72 * smooth(.15, 1.1, grain + .3 * cloud))
    pores = smooth(.25, .95, c.noise(2.6, .055)) * smooth(-.9, .5, c.noise(6, .5))
    c.paint([.018, .009, .006], rough=.7, mask=.70 * pores)
    c.height += .012 * grain - .014 * pores
    line = lambda lines, w: c.mask(lambda p: [p.line(q, w) for q in lines])
    cuts = carving()
    thin, wide, hollow, fan = beast()
    near = smooth(82.3, 82.6, c.s)
    # The carved areas are cut back and rubbed paler than the plain wood.
    ground = np.clip(blur(line(cuts, .55), .22 * c.scale) * 1.5, 0, 1)
    pale = np.array([.165, .088, .060]) * (1 + .16 * grain + .10 * cloud)[..., None]
    c.paint(pale, rough=.46, mask=.60 * ground * (1 - .75 * pores))
    c.height -= .03 * ground
    # Ridges between the cuts are rounded over.
    m = np.maximum(line(cuts, .095), line(thin, .11) * near)
    soft = blur(np.maximum(line(cuts, .19), line(thin, .22) * near), .07 * c.scale)
    c.height -= .060 * m + .085 * soft
    c.paint([.030, .014, .009], rough=.68, mask=.62 * np.clip(soft * 1.4, 0, 1))
    c.paint([.010, .005, .003], rough=.78, mask=.90 * m)
    # The dark knot.
    k, bed = line(knot(), .27), line(knot(), .42)
    c.paint([.016, .009, .007], rough=.7, mask=.85 * bed)
    c.paint([.040, .034, .030], rough=.45, mask=k)
    c.height = c.height * (1 - bed) + bed * (.07 * blur(k, .05 * c.scale) - .06)
    # The beast's face: polished and rounded, with deep hollows.
    face = near * smooth(91.9, 91.6, c.s)
    c.paint(np.array([.150, .075, .044]) * (1 + .20 * grain + .12 * cloud)[..., None], rough=.38, mask=.75 * face * (1 - .6 * pores) * (1 - np.clip(soft * 1.4, 0, 1)))
    pits, area = c.specks(.13), c.mask(lambda p: p.polygon(fan))
    c.paint([.030, .014, .008], rough=.7, mask=area * (.45 + .5 * smooth(-.1, .5, pits)))
    c.height += area * (.05 * np.clip(pits, -1, 1) - .06)
    w = line(wide, .24)
    c.height -= .19 * blur(w, .06 * c.scale)
    c.paint([.012, .006, .004], rough=.75, mask=.88 * np.clip(blur(w, .03 * c.scale) * 1.2, 0, 1))
    for i, h in enumerate(hollow):
        d = c.mask(lambda p: p.polygon(h))
        c.height -= .24 * blur(d, .07 * c.scale)
        c.paint([.010, .006, .005], rough=.7, mask=.93 * d)
    # A glint in the eye, and small tool marks over the cheek.
    ex, ey = on_beast((318, 694))[0]
    r = np.hypot(c.s - ex, c.t - ey)
    c.height += .07 * np.sqrt(np.clip(1 - (r / .24) ** 2, 0, 1))
    c.paint([.022, .014, .011], rough=.30, mask=smooth(.24, .20, r))
    c.height += .010 * c.specks(.16) * smooth(89.4, 90.6, c.s) * face
    # The little spike has a carved diamond.
    c.paint([.140, .070, .042], rough=.45, mask=.7 * smooth(92.4, 92.6, c.s))
    e = c.mask(lambda p: p.line([(92.7, HALF * .5), (93.3, HALF * .28), (94.0, HALF * .5), (93.3, HALF * .72), (92.7, HALF * .5)], .10))
    c.height -= .05 * e
    c.paint([.015, .007, .005], rough=.7, mask=.8 * e)
    # The groove above the beast.
    c.height -= .10 * np.exp(-((c.s - 82.0) / .10) ** 2)
    c.paint([.014, .007, .005], rough=.7, mask=.85 * np.exp(-((c.s - 82.0) / .10) ** 4))
    rubbed = c.cavities(.14, 1.7)
    c.paint([.215, .118, .078], rough=.38, mask=.45 * rubbed)
    c.paint([.22, .12, .08], rough=.5, mask=.35 * c.scratches(90, 3, .005, 0, .9))
    # The wood is sunk and dark where the tongue lies on it and right under the head.
    y = (c.s / K + TOP - 110) * 2.4
    w = through(np.clip(y, 285, 1124), TONGUE_Y, TONGUE_W) * K / 2.4
    x = np.sin(np.clip((c.t / HALF - .5) * 2 / .95, -1, 1) * np.pi / 2) * through(c.s, DOWN, WOOD[:, 2]) + through(c.s, DOWN, SHIFT)
    gap = np.where(y < 1124, np.abs(x) - w, np.hypot(x, (y - 1124) * K / 2.4))
    near = smooth(.62, .08, gap)
    c.shade *= 1 - .80 * near
    c.height -= .06 * smooth(.42, .20, gap)
    c.paint([.010, .006, .005], rough=.75, mask=.82 * near)
    c.shade *= 1 - .7 * smooth(8.2, 6.4, c.s) * smooth(1.2, 3, c.s)
    c.shade *= 1 - .6 * np.exp(-((c.s - 82.55) / .16) ** 2)
    wrap(c)
    c.tint(.40 + .60 * c.shade)
    return c


def wrap(c):
    """Black leather strips: crossed over the top part of the grip and plain bands below."""
    a, b = WRAP
    on = smooth(a - .03, a + .03, c.s) * smooth(b + .03, b - .03, c.s)
    cloud, fine, pores = c.clouds(2.5), c.noise(.08), c.specks(.10)
    skin = np.array([.021, .021, .023]) * (1 + .30 * cloud + .16 * fine)[..., None]
    c.paint(skin, rough=.46 + .06 * cloud, metal=0, mask=on)
    h = .004 * pores + .010 * cloud
    across = c.t - HALF / 2
    seams, dark = np.zeros_like(h), np.zeros_like(h)
    edges = np.array([a, 43.6, 47.0, 50.4, 53.8, 57.0, 58.8, 60.6, 62.4, b])
    for i, (p, q) in enumerate(zip(edges, edges[1:])):
        slant = .10 * across * (1 if i % 2 else -1) * (1 if i < 5 else .15)
        s = c.s - slant
        k = np.clip((s - p) / (q - p), 0, 1)
        band = smooth(p - .02, p + .05, s) * smooth(q + .02, q - .05, s)
        h += band * (.055 * np.sqrt(np.clip(1 - (2 * k - 1) ** 4, 0, 1)) + .035 * k)
        dark += np.exp(-((s - p) / .07) ** 2)
        seams += np.exp(-((s - p - .30) / .035) ** 2) * (np.sin(2 * np.pi * c.t / .42) > -.2)
        if i < 5:
            # A flap folded over on the slant, held by a small stud.
            way = 1 if i % 2 else -1
            d = (c.s - (p + q) / 2) * .86 - way * across * .55
            flap = smooth(.86, .80, np.abs(d)) * band
            h += .050 * flap
            dark += .9 * np.exp(-((np.abs(d) - .88) / .06) ** 2) * band
            c.paint([.040, .040, .043], rough=.38, mask=.55 * flap * on)
            r = np.hypot(c.s - (p + q) / 2, across + way * .15)
            c.paint([.21, .20, .19], rough=.32, metal=1, mask=on * smooth(.17, .14, r))
            h += .06 * np.sqrt(np.clip(1 - (r / .17) ** 2, 0, 1))
            c.shade *= 1 - .5 * np.exp(-((r - .19) / .04) ** 2) * on
    c.height = c.height * (1 - on) + h * on
    c.shade = c.shade * (1 - on) + (1 - .78 * np.clip(dark, 0, 1)) * on
    c.paint([.115, .110, .100], rough=.6, mask=.50 * np.clip(seams, 0, 1) * on)
    c.paint([.075, .073, .072], rough=.36, mask=.30 * on * smooth(-.1, .9, c.noise(1.1)) * smooth(.4, .9, c.clouds(4)))
    for e, way in ((a, -1), (b, 1)):
        c.shade *= 1 - .6 * np.exp(-((c.s - e) / .22) ** 2) * (way * (c.s - e) > 0)


def textures():
    done = paint_all([("head", paint_head), ("wood", paint_wood), ("side", paint_side)])
    atlas = Atlas(2048, 2048)
    UV["head"] = atlas.place(done["head"], 8, 8)
    UV["side"] = atlas.place(done["side"], 8, 1392)
    # The handle is too long for the picture, so it is cut under the leather.
    UV["upper"] = lambda s, t, uv=atlas.place(done["wood"], 8, 1544, 0, 41): uv(s, t)
    UV["lower"] = atlas.place(done["wood"], 8, 1786, 40, 96)
    os.makedirs(OUT, exist_ok=True)
    return atlas


HEAD_MID = cm((MID, (100 + 672) / 2))[1]
PLACE = {"handle": LONG / 2, "head": LONG + HEAD_MID}

if __name__ == "__main__":
    textures().save(OUT, "ce_ashen_axe")
    export(OUT, "ce_ashen_axe", "Leviathan axe", {"handle": handle, "head": head}, PLACE)
