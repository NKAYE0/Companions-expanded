"""Builds the model and textures for The Blade Reforged. Run: python build_sword.py"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")

# All sizes are in centimetres. Every part is centred on its own middle, with Z pointing at the tip.
BLADE, GUARD, GRIP, POMMEL = 104.0, 2.0, 23.5, 7.2
W, H = 4096, 1024
rng = np.random.default_rng(7)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- shapes ----------

def grid_mesh(P, UV, flip=False):
    """Turns a grid of points into triangles."""
    r, c = P.shape[:2]
    i = np.arange(r * c).reshape(r, c)
    a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()
    tri = np.concatenate([np.stack([a, b, e], 1), np.stack([a, e, d], 1)])
    if flip:
        tri = tri[:, ::-1]
    return P.reshape(-1, 3), UV.reshape(-1, 2), tri


def join(parts):
    P, UV, T, n = [], [], [], 0
    for p, uv, t in parts:
        P.append(p); UV.append(uv); T.append(t + n); n += len(p)
    return np.concatenate(P), np.concatenate(UV), np.concatenate(T)


def normals(P, T, crease=30):
    """Smooth shading, but keeps edges sharper than the crease angle."""
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    area = np.linalg.norm(fn, axis=1)
    keep = area > 1e-9
    T, fn, area = T[keep], fn[keep], area[keep]
    unit = fn / area[:, None]
    _, weld = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    weld = weld.ravel()
    around = {}
    for f, tri in enumerate(T):
        for k, v in enumerate(tri):
            around.setdefault(weld[v], []).append((f, k))
    # Each face counts by its angle at the corner, so uneven triangles still shade evenly.
    angle = np.zeros((len(T), 3))
    for k in range(3):
        u, v = P[T[:, (k + 1) % 3]] - P[T[:, k]], P[T[:, (k + 2) % 3]] - P[T[:, k]]
        angle[:, k] = np.arctan2(np.linalg.norm(np.cross(u, v), axis=1), np.einsum("ij,ij->i", u, v))
    corner = np.zeros((len(T), 3, 3))
    limit = np.cos(np.radians(crease))
    for f, tri in enumerate(T):
        for k, v in enumerate(tri):
            near = np.array(around[weld[v]])
            near = near[unit[near[:, 0]] @ unit[f] > limit]
            n = (unit[near[:, 0]] * angle[near[:, 0], near[:, 1]][:, None]).sum(0)
            corner[f, k] = n / np.linalg.norm(n)
    return T, corner


def weld_corners(P, UV, T, N):
    """Shares corners that match exactly, so the model has as few points as possible."""
    rows = np.concatenate([P[T.ravel()], UV[T.ravel()], N.reshape(-1, 3)], 1)
    _, first, inverse = np.unique(np.round(rows, 5), axis=0, return_index=True, return_inverse=True)
    rows = rows[first]
    return rows[:, :3], rows[:, 3:5], rows[:, 5:], inverse.reshape(-1, 3)


# Blade outline and thickness, measured from the hidden end (0) to the tip (BLADE).
TIP = 17.0
TIP_WIDTH = 1.50


def blade_half_width(z):
    straight = 2.95 - (2.95 - TIP_WIDTH) * (z / (BLADE - TIP))
    t = np.clip((z - (BLADE - TIP)) / TIP, 0, 1)
    return np.where(t <= 0, straight, TIP_WIDTH * np.power(np.clip(1 - t ** 1.6, 0, 1), 0.9))


def blade_half_thick(z):
    return (0.33 - 0.14 * z / BLADE) * (1 - 0.72 * smooth(BLADE - TIP, BLADE, z))


FULLER = (6.2, 74.0, 86.0)  # round start, start of the fade, end


def fuller(z):
    """How wide the central groove is. It starts round and ends in a soft point."""
    start, fade, end = FULLER
    opening = np.sqrt(np.clip(1 - (1 - np.clip((z - start) / 0.95, 0, 1)) ** 2, 0, 1))
    return flat_width(z) * opening


def flat_width(z):
    """The level strip down the middle of the blade that the groove is cut into."""
    return (1.0 - 0.0052 * z) * np.sqrt(np.clip(1 - smooth(FULLER[1], FULLER[2], z) ** 1.2, 0, 1))


BLADE_PX = (40, 4056, 128, 38.6)  # left, right, centre row, pixels per centimetre


def blade():
    start, fade, end = FULLER
    zs = np.unique(np.concatenate([[0, 3], start + 0.95 * (1 - np.cos(np.linspace(0, np.pi / 2, 6))), np.linspace(9, fade - 3, 14),
                                   np.linspace(fade, end, 9), BLADE - TIP * (1 - np.linspace(0, 1, 13) ** 0.8)]))
    faces = []
    for side in (1, -1):
        rows, uvs = [], []
        for z in zs:
            w, t, f = float(blade_half_width(z)), float(blade_half_thick(z)), float(fuller(z))
            f, level = min(f, w * 0.45), min(float(flat_width(z)), w * 0.45)
            t *= min(1, w / 0.3)
            open_ = min(1, f / 0.35)
            ridge = level + 0.10 * min(1, level / 0.35)
            depth = t * 0.62 * open_
            bevel = ridge + (w - ridge) * 0.62
            half = [(w, 0.0), (bevel, t * 0.66), (ridge, t), (f * 0.98, t * (1 - 0.015 * open_)), (f * 0.8, t - depth * 0.55), (f * 0.42, t - depth * 0.93)]
            line = [(-x, y) for x, y in half] + [(0.0, t - depth)] + [(x, y) for x, y in half[::-1]]
            rows.append([(x * side, y * side, z - BLADE / 2) for x, y in line])
            left, right, mid, scale = BLADE_PX
            uvs.append([((left + (right - left) * z / BLADE) / W, (mid - x * scale) / H) for x, _ in line])
        faces.append(grid_mesh(np.array(rows), np.array(uvs), True))
    # Closes the end hidden inside the guard.
    w, t = float(blade_half_width(0)), float(blade_half_thick(0))
    z = -BLADE / 2
    cap = np.array([(w, 0, z), (0, t, z), (-w, 0, z), (0, -t, z)])
    faces.append((cap, np.full((4, 2), (42 / W, 128 / H)), np.array([(0, 2, 1), (0, 3, 2)])))
    return join(faces)


PX = 80  # pixels per centimetre on the hilt
STEEL_PX = (3010, 300)  # corner of the plain steel area


def slab(front, uv):
    """A solid part from its front surface: adds a matching back and the edges between them."""
    a, b, d = front[0, 0], front[0, -1], front[-1, 0]
    if np.cross(b - a, d - a)[1] < 0:
        front, uv = front[:, ::-1], uv[:, ::-1]
    back = front * [1, -1, 1]
    parts = [grid_mesh(front, uv), grid_mesh(back, uv, True)]
    for line in (front[0], front[:, -1], front[-1, ::-1], front[::-1, 0]):
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        run = run * min(PX, 1040 / max(run[-1], 1))
        P = np.stack([line, line * [1, -1, 1]])
        UV = np.stack([np.stack([(STEEL_PX[0] + run) / W, (STEEL_PX[1] + 200 - y * PX) / H], 1) for y in (line[:, 1], -line[:, 1])])
        parts.append(grid_mesh(P, UV, True))
    return join(parts)


def fan(v, spread):
    """Points along a rounded end, from one corner (-1) to the other (1): sideways and outward."""
    return np.sin(v * spread) / np.sin(spread), (np.cos(v * spread) - np.cos(spread)) / (1 - np.cos(spread))


# Guard: slim ridged arms, fan-shaped ends and a point that runs up over the blade.
GUARD_PX = (690, 555)  # middle of the guard
GUARD_CORNER, GUARD_BULGE, GUARD_SPREAD = 13.6, 0.9, 0.9


def guard_edges(a):
    """Heights of the hand side, the ridge and the blade side, at a distance from the middle."""
    flare = 1.02 * np.clip((a - 11.2) / 2.4, 0, 1) ** 1.7
    arm = 0.90 - 0.08 * smooth(5, 10.5, a) + flare
    return -arm - 0.20 * np.exp(-a / 1.3), -0.95 * np.exp(-a / 1.5), arm + 2.6 * np.exp(-a / 1.75)


def guard_bulge(a):
    return GUARD_BULGE * np.clip((a - 10.6) / 3.0, 0, 1) ** 2


def guard():
    a = np.concatenate([[0, 0.25, 0.55, 0.95, 1.5, 2.2, 3.1], np.linspace(4.4, 10.4, 5), [11.0, 11.5, 12.0, 12.5, 13.0, 13.35, GUARD_CORNER]])
    v = np.array([-1, -0.92, -0.62, -0.31, 0, 0.31, 0.62, 0.92, 1])
    side, out = fan(v, GUARD_SPREAD)
    rows = []
    for x in np.concatenate([-a[:0:-1], a]):
        d = abs(x)
        low, ridge, high = guard_edges(d)
        flat = float(smooth(10.6, 11.8, d))
        top = (0.84 + 0.72 * np.exp(-d / 1.7)) * (1 - flat) + 0.80 * flat
        near, far = 0.52 + 0.86 * np.exp(-d / 1.5), 0.52
        edge = np.where(v < 0, near, far) * (1 - flat) + 0.78 * flat
        y = top + (edge - top) * np.abs(side)
        y = np.where(np.abs(v) == 1, y - 0.07, y)
        z = ridge + np.where(v < 0, ridge - low, high - ridge) * side
        rows.append(np.stack([x + np.sign(x) * guard_bulge(d) * out, y, z], 1))
    P = np.array(rows)
    UV = np.stack([(GUARD_PX[0] + np.abs(P[..., 0]) * PX) / W, (GUARD_PX[1] - P[..., 2] * PX) / H], 2)
    return slab(P, UV)


# Pommel: a steel neck that flares into a wide fan.
POMMEL_PX = (308, 748)  # middle of the pommel, lying on its side
CORNER, POMMEL_SPREAD = -0.75, 1.38
FLARE = np.array([(-0.75, 3.40), (-0.45, 3.20), (-0.15, 2.92), (0.20, 2.55), (0.60, 2.16), (1.05, 1.80), (1.50, 1.52), (2.05, 1.30), (2.80, 1.17), (3.60, 1.13)])


def neck_line(x, w, spread):
    """Depth across the neck: a flat face with cut corners, opening into an almost flat fan."""
    u = np.abs(x) / w
    neck = 1.02 - 0.50 * np.clip((u - 0.60) / 0.40, 0, 1)
    flat = 0.86 + 0.06 * (1 - u ** 2) - 0.07 * (u > 0.985)
    return neck * (1 - spread) + flat * spread


def pommel():
    v = np.array([-1, -0.95, -0.84, -0.72, -0.60, -0.45, -0.30, -0.15, 0, 0.15, 0.30, 0.45, 0.60, 0.72, 0.84, 0.95, 1])
    curved, out = fan(v, POMMEL_SPREAD)
    # The neck needs columns on its cut corners, the fan needs them evenly along the curve.
    straight = np.array([-1, -0.87, -0.73, -0.60, -0.54, -0.40, -0.27, -0.13, 0, 0.13, 0.27, 0.40, 0.54, 0.60, 0.73, 0.87, 1])
    rows = []
    for z, w in FLARE:
        t = float(np.clip((3.6 - z) / 4.35, 0, 1))
        blend = float(smooth(0.35, 0.95, t))
        x = (straight * (1 - blend) + curved * blend) * w
        rows.append(np.stack([x, neck_line(x, w, float(smooth(0.30, 0.80, t))), z - (POMMEL / 2 + CORNER) * t ** 1.8 * out], 1))
    P = np.array(rows)
    UV = np.stack([(POMMEL_PX[0] + P[..., 2] * PX) / W, (POMMEL_PX[1] - P[..., 0] * PX) / H], 2)
    return slab(P, UV)


# Grip: black leather, a steel collar, then the start of the steel neck.
LEATHER, COLLAR = 13.4, 1.15
LEATHER_PX = (1930, 2960, 280, 1000)
NECK_PX = (596, 748)  # carries straight on from the pommel
RIDGES = 9.5


def wrap(s, turn):
    """The raised cord under the leather, winding round the grip."""
    phase = (s * RIDGES + turn) % 1.0
    return np.cos((phase - 0.5) * 2 * np.pi) * 0.5 + 0.5


def grip():
    top = GRIP / 2
    low = top - LEATHER
    s = np.linspace(0, 1, 40)
    a = np.linspace(0, 2 * np.pi, 19)
    shape = 1.60 + 0.10 * s + 0.05 * np.sin(np.pi * s)
    ends = smooth(0, 0.05, s) * smooth(0, 0.05, 1 - s)
    r = shape[:, None] + 0.075 * (wrap(s[:, None], a[None, :] / (2 * np.pi)) - 0.5) * ends[:, None]
    P = np.stack([np.cos(a) * r, np.sin(a) * r * 0.78, np.repeat((low + s * LEATHER)[:, None], 19, 1)], 2)
    left, right, first, last = LEATHER_PX
    UV = np.stack(np.broadcast_arrays((left + (right - left) * s[:, None]) / W, (first + (last - first) * a / (2 * np.pi)) / H), 2)
    parts = [grid_mesh(P, UV)]

    # The eight-sided collar.
    corner = np.array([(1.72, 0.62), (0.98, 1.32), (-0.98, 1.32), (-1.72, 0.62), (-1.72, -0.62), (-0.98, -1.32), (0.98, -1.32), (1.72, -0.62), (1.72, 0.62)])
    rings = [(0.0, 0.0), (0.78, 0.0), (0.93, 0.10), (0.93, 0.26), (1.0, 0.33), (1.0, 1.0), (0.93, 1.10), (0.0, 1.10)]
    P = np.array([[(x * k, y * k, low - COLLAR + h * COLLAR) for x, y in corner] for k, h in rings])
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(corner, axis=0), axis=1))])
    UV = np.array([[((STEEL_PX[0] + 60 + q * PX) / W, (STEEL_PX[1] + 420 + (h + 1 - k) * 90) / H) for q in along] for k, h in rings])
    parts.append(grid_mesh(P, UV))

    # The neck, which carries on into the pommel.
    v = np.array([-1, -0.60, -0.54, 0, 0.54, 0.60, 1])
    rows = []
    for z in np.linspace(low - COLLAR + 0.3, -top, 7):
        w = 1.13 + 0.10 * float(smooth(-top + 1, low - COLLAR, z))
        rows.append(np.stack([v * w, neck_line(v * w, w, 0.0), np.full(7, z)], 1))
    P = np.array(rows)
    UV = np.stack([(NECK_PX[0] + (P[..., 2] + top) * PX) / W, (NECK_PX[1] - P[..., 0] * PX) / H], 2)
    parts.append(slab(P, UV))
    return join(parts)


# ---------- textures ----------

# Straight-line runes on a grid 2 wide and 4 high, written from the guard towards the tip.
RUNES = {
    "B": [(0, 0, 0, 4), (0, 4, 1.5, 3), (1.5, 3, 0, 2), (0, 2, 1.5, 1), (1.5, 1, 0, 0)], "R": [(0, 0, 0, 4), (0, 4, 1.5, 3), (1.5, 3, 0, 2), (0, 2, 1.5, 0)],
    "O": [(0, 0, 1, 1), (1, 1, 2, 0), (1, 1, 0, 2.5), (1, 1, 2, 2.5), (0, 2.5, 1, 4), (2, 2.5, 1, 4)], "K": [(1.5, 0.6, 0.2, 2), (0.2, 2, 1.5, 3.4)],
    "E": [(0, 0, 0, 4), (2, 0, 2, 4), (0, 4, 1, 3), (1, 3, 2, 4)], "N": [(1, 0, 1, 4), (0.2, 2.6, 1.8, 1.4)], "I": [(1, 0, 1, 4)],
    "W": [(0, 0, 0, 4), (0, 4, 1.4, 3), (1.4, 3, 0, 2)], "A": [(0, 0, 0, 4), (0, 4, 1.5, 3.1), (0, 2.9, 1.5, 2)], "S": [(1.5, 4, 0.3, 2.7), (0.3, 2.7, 1.5, 1.4), (1.5, 1.4, 0.3, 0)],
    "H": [(0, 0, 0, 4), (2, 0, 2, 4), (0, 2.6, 2, 1.4)], "L": [(0.4, 0, 0.4, 4), (0.4, 4, 1.6, 2.8)], "T": [(1, 0, 1, 4), (0, 2.9, 1, 4), (1, 4, 2, 2.9)],
    "D": [(0, 0, 0, 4), (2, 0, 2, 4), (0, 4, 2, 0), (0, 0, 2, 4)], "M": [(0, 0, 0, 4), (2, 0, 2, 4), (0, 4, 2, 2.4), (2, 4, 0, 2.4)], "G": [(0, 0, 2, 4), (0, 4, 2, 0)],
    "V": [(0, 0, 0, 4), (0, 2.2, 1.2, 4), (0, 1, 1.6, 2.6)], "F": [(0, 0, 0, 4), (0, 2.2, 1.2, 4), (0, 1, 1.6, 2.6)], "U": [(0, 0, 0, 4), (0, 4, 1.7, 2.6), (1.7, 2.6, 1.7, 0)],
}
WORDS = ["BROKEN", "I WAS", "REFORGED", "I STAND", "FLAME", "OF THE", "WEST"]
SS = 3


class Mask:
    """A drawing layer made at higher detail, then shrunk for smooth lines."""

    def __init__(self):
        self.image = Image.new("L", (W * SS, H * SS))
        self.draw = ImageDraw.Draw(self.image)

    def line(self, points, width):
        self.draw.line([(x * SS, y * SS) for x, y in points], fill=255, width=max(1, int(width * SS)), joint="curve")
        for x, y in points:
            r = width * SS / 2
            self.draw.ellipse((x * SS - r, y * SS - r, x * SS + r, y * SS + r), fill=255)

    def polygon(self, points):
        self.draw.polygon([(x * SS, y * SS) for x, y in points], fill=255)

    def ring(self, x, y, r, width):
        self.draw.ellipse([(v * SS) for v in (x - r, y - r, x + r, y + r)], outline=255, width=int(width * SS))

    def array(self):
        return np.asarray(self.image.resize((W, H), Image.BOX), float) / 255


def star(x, y, big, small, points, turn=0.0):
    return [(x + np.cos(turn + i * np.pi / points) * (big if i % 2 == 0 else small), y + np.sin(turn + i * np.pi / points) * (big if i % 2 == 0 else small)) for i in range(points * 2)]


def noise(scale_x, scale_y):
    """Soft random variation between -1 and 1."""
    small = Image.fromarray(rng.random((max(2, H // scale_y), max(2, W // scale_x))).astype(np.float32))
    a = np.asarray(small.resize((W, H), Image.BICUBIC), float)
    return (a - a.mean()) / (a.std() * 2 + 1e-9)


def curve(points, n=40):
    """A smooth line through four guiding points."""
    a, b, c, d = np.array(points, float)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d


def scroll(root, lean, middle, size, turns=1.35, way=1, start=0.0):
    """A vine that leaves its stem and curls up into a spiral."""
    t = np.linspace(0, 1, 60)
    angle = start + way * t * turns * 2 * np.pi
    r = size * (1 - 0.80 * t)
    spiral = np.stack([middle[0] + np.cos(angle) * r, middle[1] + np.sin(angle) * r], 1)
    go = spiral[1] - spiral[0]
    go = go / np.linalg.norm(go)
    reach = np.linalg.norm(spiral[0] - np.array(root))
    return np.concatenate([curve([root, np.array(root) + np.array(lean) * reach * 0.45, spiral[0] - go * reach * 0.45, spiral[0]]), spiral[1:]])


class Relief:
    """Draws raised scrollwork in centimetres, for both halves of a mirrored shape."""

    def __init__(self, place):
        self.mask, self.place = Mask(), place

    def vine(self, points, thick=0.15, thin=0.07, knob=0.0):
        for mirror in (1, -1):
            q = np.array([self.place(x * mirror, z) for x, z in points])
            for i in range(len(q) - 1):
                k = i / (len(q) - 1)
                self.mask.line([tuple(q[i]), tuple(q[i + 1])], (thick + (thin - thick) * k) * PX)
            if knob:
                x, y = q[-1]
                r = knob * PX
                self.mask.draw.ellipse([v * SS for v in (x - r, y - r, x + r, y + r)], fill=255)

    def leaf(self, a, b, wide):
        a, b = np.array(a, float), np.array(b, float)
        side = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a) * wide
        t = np.linspace(0, 1, 16)
        body = np.sin(np.pi * t ** 0.8)[:, None]
        shape = np.concatenate([a + (b - a) * t[:, None] + side * body, (a + (b - a) * t[:, None] - side * body)[::-1]])
        for mirror in (1, -1):
            self.mask.polygon([self.place(x * mirror, z) for x, z in shape])


def soften(a, r):
    """Blurs a layer by a few pixels."""
    k = np.exp(-0.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        a = sum(w * np.roll(a, i - 3 * r, axis) for i, w in enumerate(k))
    return a


def sunken(outline, border):
    """The area inside an outline, leaving a raised border."""
    m = Mask()
    m.polygon(outline)
    r = border * PX
    for a, b in zip(outline, outline[1:] + outline[:1]):
        for k in np.linspace(0, 1, max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / 2))):
            x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
            m.draw.ellipse([v * SS for v in (x - r, y - r, x + r, y + r)], fill=0)
    return m.array()


def pommel_art():
    cx, cy = POMMEL_PX

    def place(x, z):
        return cx + z * PX, cy - x * PX
    # The panel starts as a point on the neck and widens to follow the fan.
    z = np.linspace(2.75, CORNER, 60)
    w = np.minimum(np.interp(-z, -FLARE[::-1, 0], FLARE[::-1, 1]), (2.75 - z) * 1.05)
    side, out = fan(np.linspace(1, -1, 60), POMMEL_SPREAD)
    edge = [place(a, b) for a, b in zip(w, z)] + [place(3.4 * s, CORNER - (POMMEL / 2 + CORNER) * o) for s, o in zip(side, out)] + [place(-a, b) for a, b in zip(w[::-1], z[::-1])]
    hollow = sunken(edge, 0.34)
    art = Relief(place)
    art.vine([(0, 2.3), (0, 0.4), (0, -1.2), (0, -2.2)], 0.26, 0.15)
    art.vine(scroll((0, 0.70), (0.45, -0.9), (1.32, -0.86), 0.58, 1.25, -1, 2.3), 0.24, 0.13, 0.13)
    art.vine(scroll((0, -0.75), (0.4, -0.9), (0.80, -2.12), 0.52, 1.25, -1, 2.3), 0.22, 0.13, 0.12)
    art.vine(scroll((0.95, -0.20), (0.8, -0.1), (2.38, -1.02), 0.40, 1.1, -1, 1.9), 0.19, 0.11, 0.10)
    art.vine(scroll((1.25, -1.46), (0.8, -0.1), (1.92, -1.95), 0.38, 1.1, -1, 1.9), 0.18, 0.11, 0.10)
    art.vine(scroll((0, -2.05), (0.2, -0.9), (0.38, -2.86), 0.20, 0.9, -1, 2.2), 0.14, 0.10, 0.08)
    # Long leaves that sweep out towards the corners.
    art.leaf((0.20, 1.45), (1.02, 0.42), 0.12)
    art.leaf((0.55, 0.62), (1.72, 0.05), 0.12)
    art.leaf((1.05, 0.10), (2.72, -0.42), 0.12)
    art.leaf((0.16, 0.10), (0.62, -0.98), 0.11)
    art.leaf((0.12, -1.10), (0.26, -1.95), 0.08)
    art.leaf((1.68, -1.42), (2.75, -1.48), 0.09)
    art.leaf((1.16, -2.62), (1.70, -2.42), 0.08)
    art.leaf((0.70, -2.72), (1.02, -2.80), 0.07)
    art.leaf((1.70, -0.62), (1.98, -1.42), 0.08)
    return hollow, art.mask.array() * hollow


def guard_art():
    cx, cy = GUARD_PX

    def place(z, a):
        return cx + a * PX, cy - z * PX
    # The panel starts as a point on the arm's ridge.
    a = np.linspace(10.6, GUARD_CORNER, 40)
    low, _, high = guard_edges(a)
    low, high = np.maximum(low, -(a - 10.6) * 0.80), np.minimum(high, (a - 10.6) * 0.80)
    side, out = fan(np.linspace(1, -1, 40), GUARD_SPREAD)
    edge = [place(h, x) for h, x in zip(high, a)] + [place(high[-1] * s, GUARD_CORNER + GUARD_BULGE * o) for s, o in zip(side, out)] + [place(l, x) for l, x in zip(low[::-1], a[::-1])]
    hollow = sunken(edge, 0.20)
    art = Relief(place)
    # A pointed oval with a small flower, held between curling leaves.
    t = np.linspace(0, np.pi, 40)
    art.vine(np.stack([0.54 * np.sin(t) ** 1.3, 12.95 - 1.20 * np.cos(t)], 1), 0.14, 0.14)
    for i in range(6):
        q = i * np.pi / 3
        art.leaf((0.04 * np.cos(q), 12.98 + 0.04 * np.sin(q)), (0.33 * np.cos(q), 12.98 + 0.46 * np.sin(q)), 0.07)
    art.vine([(0, 11.1), (0, 11.8)], 0.06, 0.13)
    art.vine(scroll((0.26, 11.95), (0.75, 0.65), (1.02, 13.32), 0.27, 1.0, -1, 2.6), 0.14, 0.09, 0.09)
    art.leaf((0.36, 11.85), (1.02, 12.78), 0.075)
    art.leaf((0.58, 13.45), (0.70, 14.02), 0.07)
    art.leaf((1.26, 13.02), (1.62, 13.46), 0.07)
    return hollow, art.mask.array() * hollow


def textures():
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    height, colour = np.zeros((H, W)), np.zeros((H, W, 3))
    rough, metal, dark = np.full((H, W), 0.30), np.ones((H, W)), np.ones((H, W))

    # Blade: steel polished along its length, and engraving.
    left, right, mid, scale = BLADE_PX
    b = yy < 256
    z = (xx - left) / (right - left) * BLADE
    x = (mid - yy) / scale
    engrave = Mask()

    def at(cm):
        return left + cm * scale

    # The rayed sun by the hilt, the crescent moon by the tip.
    sun, moon = 9.2, 72.5
    engrave.ring(at(sun), mid, 12, 2.6)
    for i in range(16):
        t = i * np.pi / 8
        reach = 30 if i % 2 == 0 else 23
        engrave.polygon([(at(sun) + np.cos(t + o) * q, mid + np.sin(t + o) * q) for o, q in ((-0.15, 15.5), (0, reach), (0.15, 15.5))])
    engrave.polygon(star(at(sun), mid, 6, 3, 6))
    outer = [(at(moon) + np.cos(t) * 19, mid + np.sin(t) * 19) for t in np.linspace(np.radians(62), np.radians(298), 40)]
    inner = [(at(moon) + 9 + np.cos(t) * 16.8, mid + np.sin(t) * 16.8) for t in np.linspace(np.radians(271), np.radians(89), 40)]
    engrave.polygon(outer + inner)

    # Runes spread along the groove, with one of the seven stars before each group.
    unit = 7.0

    def letters(text, pen, draw):
        for ch in text:
            if ch == " ":
                pen += unit * 2.6
                continue
            if draw:
                for x0, y0, x1, y1 in RUNES[ch]:
                    engrave.line([(pen + x0 * unit, mid + (2 - y0) * unit), (pen + x1 * unit, mid + (2 - y1) * unit)], 2.5)
            pen += (max(max(q[0], q[2]) for q in RUNES[ch]) + 1.7) * unit
        return pen - 1.7 * unit
    lengths = [letters(g, 0, False) for g in WORDS]
    gap = (at(moon) - 19 - at(sun) - 30 - sum(lengths)) / (len(WORDS) * 2 + 1)
    assert gap > 25, "the runes do not fit"
    pen = at(sun) + 30
    for g, length in zip(WORDS, lengths):
        pen += gap
        engrave.polygon(star(pen, mid, 15, 4.2, 4)); engrave.polygon(star(pen, mid, 9, 3.6, 4, np.pi / 4))
        pen = letters(g, pen + gap, True)
    e = engrave.array()
    brushed = rng.normal(size=(H, W))
    total = np.cumsum(np.concatenate([rng.normal(size=(H, 160)), brushed], 1), 1)
    streak = (total[:, 160:] - total[:, :-160]) / np.sqrt(160)
    tone = 0.58 + 0.012 * streak + 0.012 * noise(300, 90)
    colour[b] = np.stack([tone * 0.985, tone * 1.0, tone * 1.03], 2)[b]
    rough[b] = (0.27 + 0.02 * noise(160, 60) + 0.018 * streak)[b]
    height[b] = (0.055 * streak)[b]
    edge = smooth(0.80, 0.97, np.abs(x) / np.maximum(blade_half_width(np.clip(z, 0, BLADE)), 0.05))
    colour[b] = (colour * (1 + 0.14 * edge[..., None]))[b]
    rough[b] = (rough - 0.05 * edge)[b]
    groove = (np.abs(x) < fuller(z)) * np.clip(1 - (np.abs(x) / 1.0) ** 4, 0, 1)
    colour[b] = (colour * (1 - 0.10 * groove[..., None]))[b]
    colour[b] = (colour * (1 - e[..., None] * 0.74) + e[..., None] * np.array([0.075, 0.072, 0.07]))[b]
    rough[b] = (rough + 0.28 * e)[b]
    height[b] = (height - 2.4 * e)[b]
    dark[b] = (1 - 0.42 * e - 0.10 * groove)[b]

    # Hilt steel: satin finish, with the scrollwork standing out of a darkened background.
    g = ~b
    cloud = soften(rng.normal(size=(H, W)), 14)
    cloud /= cloud.std() * 2
    fine = soften(rng.normal(size=(H, W)), 1)
    fine /= fine.std() * 2
    hollow, vines = np.zeros((H, W)), np.zeros((H, W))
    for a_, v_ in (pommel_art(), guard_art()):
        hollow, vines = np.maximum(hollow, a_), np.maximum(vines, v_)

    # Cut lines down the neck that open out around the pommel's scrollwork, and a knot below the collar.
    cut, knot = Mask(), Mask()
    neck_end = GRIP - LEATHER - COLLAR
    for s_ in (-1, 1):
        q = np.linspace(-0.05, neck_end - 0.1, 30)
        cut.line([(NECK_PX[0] + k * PX, NECK_PX[1] - s_ * 0.66 * PX) for k in q], 3.2)
        q = np.linspace(POMMEL / 2, 1.0, 30)
        w = np.interp(-q, -FLARE[::-1, 0], FLARE[::-1, 1])
        cut.line([(POMMEL_PX[0] + j * PX, POMMEL_PX[1] - s_ * (k - 0.47 + 0.13 * (1 - smooth(1.0, 1.8, j))) * PX) for k, j in zip(w, q)], 3.2)
    kx, ky = NECK_PX[0] + (neck_end - 0.75) * PX, NECK_PX[1]
    t = np.linspace(0, 2 * np.pi, 60)
    for o in (-17, 17):
        knot.line([(kx + o + np.cos(k) * 27, ky + np.sin(k) * 25) for k in t], 8)
    knot.polygon(star(kx, ky, 13, 6, 4))
    panel = Mask()
    panel.polygon([(kx - 84, ky), (kx - 34, ky - 42), (kx + 50, ky - 42), (kx + 50, ky + 42), (kx - 34, ky + 42)])
    c = cut.array()
    hollow, vines = np.maximum(hollow, panel.array()), np.maximum(vines, knot.array())

    pit = np.clip(hollow - vines, 0, 1)
    tone = 0.46 + 0.020 * cloud + 0.010 * fine + 0.05 * vines
    base = np.stack([tone * 1.0, tone, tone * 1.0], 2)
    colour[g] = (base * (1 - 0.72 * soften(pit, 1)[..., None]) * (1 - 0.6 * c[..., None]))[g]
    rough[g] = (0.34 + 0.03 * cloud + 0.02 * fine + 0.30 * pit + 0.2 * c)[g]
    height[g] = (0.05 * fine - 5.0 * soften(hollow, 2) + 5.0 * soften(vines, 2) - 2.6 * soften(c, 1))[g]
    dark[g] = (1 - 0.45 * soften(pit, 2) - 0.35 * c)[g]

    # Leather: black, pulled tight over a winding cord.
    left, right, top, bottom = LEATHER_PX
    p = (xx >= left - 12) & (xx < right + 12) & (yy >= 262)
    s, turn = (xx - left) / (right - left), (yy - top) / (bottom - top)
    cord = wrap(s, turn)
    grain = noise(7, 7) * 0.5 + noise(4, 4) * 0.35 + noise(40, 40) * 0.5
    crease = np.clip(1 - cord * 6, 0, 1)
    skin = np.array([0.013, 0.0135, 0.0155]) * (1 + 0.18 * grain[..., None]) + (cord ** 2)[..., None] * np.array([0.010, 0.010, 0.011])
    colour[p] = np.clip(skin * (1 - 0.45 * crease[..., None]), 0.004, 1)[p]
    metal[p] = 0
    rough[p] = (0.52 + 0.06 * grain - 0.10 * cord)[p]
    height[p] = (3.0 * cord - 1.4 * crease + 0.42 * grain)[p]
    dark[p] = ((1 - 0.35 * crease) * (0.6 + 0.4 * smooth(0, 0.02, s) * smooth(0, 0.02, 1 - s)))[p]

    save_textures("ce_reforged_blade", colour, height, rough, metal, dark)


def save_textures(name, colour, height, rough, metal, dark):
    """Writes the colour, bump and surface pictures."""
    hx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2
    hy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2
    n = np.stack([-hx * 0.62, hy * 0.62, np.ones((H, W))], 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)

    def save(kind, a):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, f"{name}_{kind}.png"))
    save("colour", np.clip(colour, 0, 1) ** (1 / 2.2))
    save("normal", n * 0.5 + 0.5)
    save("surface", np.stack([metal, np.clip(1 - rough, 0, 1), np.clip(dark, 0, 1)], 2))


# ---------- assembly ----------

def check_outside(name, P, T, N):
    """Stops if any surface is inside out or its shading points the wrong way."""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    face = np.cross(b - a, c - a)
    assert np.einsum("ij,ij->i", a, face).sum() > 0, name + " is inside out"
    assert (np.einsum("ij,ij->i", face, N[T].sum(1)) > 0).all(), name + " has bad shading"
    # Every edge should be shared by two triangles running in opposite directions.
    _, w = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    w = w.ravel()[T]
    count = {}
    for x, y in np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]):
        if x != y:
            count[(x, y)] = count.get((x, y), 0) + 1
    print("   ", name, "same-way edges", sum(v > 1 for v in count.values()), "open edges", sum((y, x) not in count for x, y in count))


def export(file, title, pieces, place):
    """Writes the model file and the viewer's copy of it."""
    view, total, base = [], 0, 1
    with open(os.path.join(OUT, file + ".obj"), "w") as obj:
        obj.write(f"# {title}. One unit is one metre, Z points at the tip.\n")
        for name, make in pieces:
            P, UV, T = make()
            T, N = normals(P, T)
            P, UV, N, T = weld_corners(P, UV, T, N)
            total += len(T)
            check_outside(name, P, T, N)
            part = name.rsplit("_", 1)[1]
            low, high = P[:, 2].min(), P[:, 2].max()
            print(f"{part:7} triangles {len(T):5} points {len(P):5} size x {np.ptp(P[:, 0]):6.2f} y {np.ptp(P[:, 1]):5.2f} z {low:7.2f} to {high:6.2f} cm")
            obj.write(f"o {name}\n" + "".join(f"v {a / 100:.6f} {b / 100:.6f} {c / 100:.6f}\n" for a, b, c in P)
                      + "".join(f"vt {u:.6f} {1 - v:.6f}\n" for u, v in UV) + "".join(f"vn {a:.5f} {b:.5f} {c:.5f}\n" for a, b, c in N)
                      + "".join("f " + " ".join(f"{i + base}/{i + base}/{i + base}" for i in t) + "\n" for t in T))
            base += len(P)
            Q = P + [0, 0, place[part]]
            view.append({"name": part, "p": np.round(Q, 4).ravel().tolist(), "n": np.round(N, 4).ravel().tolist(), "uv": np.round(UV, 5).ravel().tolist(), "i": T.ravel().tolist()})
    with open(os.path.join(OUT, file + ".json"), "w") as f:
        json.dump(view, f, separators=(",", ":"))
    print("total triangles", total)


PIECES = [("ce_reforged_blade_pommel", pommel), ("ce_reforged_blade_grip", grip), ("ce_reforged_blade_guard", guard), ("ce_reforged_blade_blade", blade)]
# Where each part sits when the sword is put together, with the grip at the centre.
PLACE = {"grip": 0.0, "guard": GRIP / 2 + 1.0, "blade": GRIP / 2 + 0.1 + BLADE / 2, "pommel": -GRIP / 2 - POMMEL / 2}


def main():
    os.makedirs(OUT, exist_ok=True)
    textures()
    export("ce_reforged_blade", "The Blade Reforged", PIECES, PLACE)


if __name__ == "__main__":
    main()
