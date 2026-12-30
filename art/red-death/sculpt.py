"""Sculpts the dragon head and the clawed pommel, then makes light copies with their fine detail kept in pictures.
Run: blender -b --python sculpt.py -- [--look folder] [--only head|claw]"""
import os
import sys
import bpy
import numpy as np
import openvdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from patterns import scales, soft  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HIDE, GOLD, TOOTH, EYE, DARK, ORB = range(6)
SHEATH = (2.42, 1.64)      # the room left for the scabbard between the jaws


def curve(points, n):
    """A rounded line through a few points."""
    p = np.asarray(points, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        k = np.linspace(0, 1, 16, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k ** 2 + (3 * b - a - 3 * c + d) * k ** 3))
    out = np.concatenate(out + [p[-1:]])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out[:, :3], axis=0), axis=1))])
    at = np.linspace(0, run[-1], n)
    return np.stack([np.interp(at, run, out[:, i]) for i in range(p.shape[1])], 1)


class Clay:
    """A block of space that holds the distance to the surface at every spot. Shapes are added or cut away."""

    def __init__(self, low, high, step):
        self.low, self.step = np.array(low, float), step
        self.n = np.ceil((np.array(high) - self.low) / step).astype(int) + 1
        self.f = np.full(self.n, 9.0, np.float32)
        self.kind = np.zeros(self.n, np.uint8)

    def part(self, low, high):
        a = np.clip(np.floor((np.asarray(low) - self.low) / self.step).astype(int), 0, self.n)
        b = np.clip(np.ceil((np.asarray(high) - self.low) / self.step).astype(int) + 1, 0, self.n)
        box = tuple(slice(i, max(i, j)) for i, j in zip(a, b))
        axes = [(np.arange(s.start, s.stop) * self.step + o).astype(np.float32) for s, o in zip(box, self.low)]
        return box, np.meshgrid(*axes, indexing="ij")

    def add(self, box, d, kind, k):
        f = self.f[box]
        if not f.size:
            return
        if k:
            h = np.clip(.5 + .5 * (f - d) / k, 0, 1)
            new = f * (1 - h) + d * h - k * h * (1 - h)
        else:
            new = np.minimum(f, d)
        self.kind[box] = np.where(d < f, kind, self.kind[box])
        self.f[box] = new

    def cut(self, box, d, k=.05, kind=None):
        f = self.f[box]
        h = np.clip(.5 - .5 * (f + d) / k, 0, 1)
        if kind is not None:
            self.kind[box] = np.where(-d > f - .06, kind, self.kind[box])
        self.f[box] = f * (1 - h) - d * h + k * h * (1 - h)

    def egg(self, at, size, kind=HIDE, k=.3, cut=False):
        at, size = np.asarray(at, float), np.asarray(size, float)
        box, (x, y, z) = self.part(at - size - k - .3, at + size + k + .3)
        p = [(v - c) for v, c in zip((x, y, z), at)]
        a = np.sqrt(sum((v / s) ** 2 for v, s in zip(p, size)))
        b = np.sqrt(sum((v / s ** 2) ** 2 for v, s in zip(p, size))) + 1e-6
        d = a * (a - 1) / b
        self.cut(box, d, k, kind) if cut else self.add(box, d, kind, k)

    def limb(self, points, thick, kind=HIDE, k=.12, flat=1.0, axis=None, n=14, cut=False):
        """A tapering tube along a curve. Flat squeezes it along one direction."""
        points = np.asarray(points, float)
        thick = np.interp(np.linspace(0, 1, len(points)), np.linspace(0, 1, len(thick)), thick)
        q = curve(np.concatenate([points, thick[:, None]], 1), n)
        r = q[:, 3]
        room = r.max() + k + .15
        box, (x, y, z) = self.part(q[:, :3].min(0) - room, q[:, :3].max(0) + room)
        if not x.size:
            return
        P = np.stack([x, y, z], -1)
        squeeze = None
        if axis is not None and flat != 1:
            axis = np.asarray(axis, float) / np.linalg.norm(axis)
            squeeze = axis
        d = np.full(x.shape, 9.0, np.float32)
        for i in range(n - 1):
            a, b = q[i, :3], q[i + 1, :3]
            ab = b - a
            t = np.clip(((P - a) @ ab.astype(np.float32)) / (ab @ ab + 1e-9), 0, 1)
            v = P - a.astype(np.float32) - t[..., None] * ab.astype(np.float32)
            if squeeze is not None:
                v = v + (v @ squeeze.astype(np.float32))[..., None] * squeeze.astype(np.float32) * (1 / flat - 1)
            e = np.sqrt((v * v).sum(-1)) - (r[i] + (r[i + 1] - r[i]) * t)
            if squeeze is not None:
                e = np.where(e < 0, e * flat, e * (.5 + .5 * flat))
            d = np.minimum(d, e)
        self.cut(box, d, k, kind if kind != HIDE else None) if cut else self.add(box, d, kind, k)

    def everywhere(self):
        return self.part(self.low, self.low + self.n * self.step)


# ---------- the head ----------
# X is up over the back of the blade, Y is to the side, Z runs forward out of the mouth. Zero is where the blade leaves the guard.

BACK = -5.5


def head():
    c = Clay((-5.2, -.24, BACK - .3), (6.6, 3.9, 5.7), .040)
    # Skull, neck, snout and lower jaw.
    c.limb([(.1, 0, BACK - 1), (.15, 0, -4), (.4, 0, -2.4)], (2.15, 2.2, 2.45), flat=.76, axis=(0, 1, 0), k=.2)
    c.egg((.9, 0, -1.9), (2.75, 1.98, 2.5), k=.5)
    c.egg((-.4, 0, -.3), (2.5, 2.06, 1.7), k=.5)
    c.limb([(1.9, 0, -1.6), (2.45, 0, .8), (2.65, 0, 2.6), (2.75, 0, 3.9)], (1.65, 1.5, 1.26, 1.10), k=.45, flat=1.34, axis=(0, 1, 0))
    c.limb([(1.0, 1.55, .2), (1.75, 1.42, 1.4), (1.98, 1.30, 2.6), (2.0, 1.12, 3.8), (2.35, .75, 4.45)], (.55, .52, .50, .52, .45), k=.35, n=18)
    c.limb([(-.9, 1.50, .1), (-1.75, 1.36, 1.3), (-2.25, 1.10, 2.4), (-2.55, .60, 3.2)], (.50, .46, .44, .42), k=.3, n=16)
    c.limb([(-1.2, 0, -1.8), (-2.05, 0, .3), (-2.5, 0, 1.9), (-2.75, 0, 3.0)], (1.4, 1.3, 1.05, .82), k=.4, flat=1.25, axis=(0, 1, 0))
    # Cheek muscles.
    c.egg((.35, 1.62, -.75), (1.05, .62, 1.05), k=.35)
    c.egg((-1.35, 1.45, -.35), (.8, .5, 1.1), k=.3)
    # Scales on the neck, the cheeks and under the jaw.
    box, (x, y, z) = c.everywhere()
    turn = np.arctan2(y * 1.35, x)
    h = scales(turn * 2.15, z, .50, .52)
    where = np.maximum(soft(.9, -.1, z - .32 * x) * soft(4.4, 2.2, x), soft(-1.0, -1.6, x) * soft(3.3, 2.6, z))
    near = soft(.5, .1, np.abs(c.f))
    c.f -= (.115 * h * where * near).astype(np.float32)
    small = scales(np.arctan2(y * 1.2, x - 1.2) * 1.9, z, .30, .33)
    c.f -= (.050 * small * soft(.7, 1.5, z) * soft(4.2, 3.6, z) * soft(1.4, 2.0, x) * near).astype(np.float32)
    # The room for the scabbard and the gap between the jaws.
    r = np.sqrt((x / SHEATH[0]) ** 2 + (y / SHEATH[1]) ** 2)
    hole = np.maximum((r - 1) * SHEATH[1], -.12 - z)
    c.cut(box, hole, .08, DARK)
    upper = np.interp(z, [.1, 1.0, 2.2, 3.2, 4.0, 5.5], [-.1, .85, 1.28, 1.42, 1.25, 1.1])
    lower = np.interp(z, [.1, 1.0, 2.2, 3.4, 5.5], [-.2, -1.15, -1.72, -1.95, -1.9])
    gap = np.maximum(np.maximum(x - upper, lower - x), .22 - z) * .75
    c.cut(box, gap, .12)
    # Lips roll outward along both jaws.
    U = [(-.15, 1.98, .12), (.75, 1.90, .85), (1.30, 1.66, 2.1), (1.46, 1.56, 3.1), (1.40, 1.46, 3.8), (1.80, 1.22, 4.5), (2.45, .66, 4.95), (2.66, 0, 5.08)]
    L = [(-.15, 1.98, .12), (-1.15, 1.86, .85), (-1.78, 1.55, 2.0), (-2.05, 1.32, 2.9), (-2.45, .74, 3.52), (-2.62, 0, 3.74)]
    c.limb(U, (.17, .21, .20, .22, .23, .20, .18), k=.14, n=34)
    c.limb(L, (.17, .19, .18, .18, .16), k=.14, n=30)
    # Folds that sweep up the snout from the lips.
    for i, z0 in enumerate((.55, 1.2, 1.85, 2.5, 3.1)):
        c.limb([(1.80 - i * .02, 1.86 - i * .05, z0 + .55), (2.45, 1.80 - i * .07, z0 + .22), (3.05, 1.46 - i * .08, z0 - .12), (3.50, .98 - i * .07, z0 - .3)], (.12, .19, .18, .06), k=.07)
    # The bridge of the nose with stepped plates.
    for i in range(6):
        zz = 3.55 - i * .62
        c.egg((3.72 + .035 * i, 0, zz), (.40, .60 + .035 * i, .40), k=.05)
    # Nostrils curl back, and the tip of the nose is a round boss.
    c.egg((3.05, 0, 4.55), (.85, .95, .62), k=.25)
    c.egg((3.42, .66, 4.50), (.66, .60, .66), k=.12)
    c.limb([(2.75, 1.12, 4.72), (2.95, 1.42, 4.20), (3.45, 1.44, 3.85), (3.95, 1.10, 3.85), (4.02, .72, 4.15)], (.15, .22, .24, .20, .10), k=.10, n=20)
    c.egg((3.18, .98, 4.95), (.20, .20, .30), k=.10, cut=True, kind=DARK)
    for y0, top, l in ((0, .55, 1.1), (.42, .40, .95)):
        c.limb([(3.75, y0, 4.05), (3.95 + top * .5, y0, 3.60), (3.85 + top, y0 * 1.3, 4.05 - l)], (.24, .20, .03), k=.10, n=12)
    # Eyes under heavy brows that end in flames.
    c.egg((2.62, 1.98, .55), (.60, .52, .80), k=.12, cut=True)
    c.egg((2.62, 1.56, .55), (.43, .42, .47), kind=EYE, k=0)
    c.limb([(2.42, 1.70, 1.42), (2.92, 1.86, 1.05), (3.08, 1.95, .50), (2.88, 2.02, -.05), (2.55, 2.05, -.45)], (.08, .17, .20, .18, .10), k=.05, n=18)
    c.limb([(2.42, 1.70, 1.42), (2.20, 1.86, 1.00), (2.16, 1.96, .45), (2.32, 2.02, -.10), (2.60, 2.05, -.45)], (.08, .15, .16, .14, .08), k=.05, n=18)
    c.limb([(2.85, 1.42, 1.95), (3.28, 1.76, 1.1), (3.55, 1.95, .0), (4.05, 2.18, -1.0), (4.85, 2.30, -1.7)], (.13, .30, .33, .22, .03), k=.12, flat=.8, axis=(0, 1, 0), n=18)
    c.limb([(3.20, 1.80, -.3), (3.35, 2.25, -1.1), (3.75, 2.62, -1.9), (4.35, 2.70, -2.4)], (.20, .24, .16, .03), k=.10, n=16)
    c.limb([(3.55, 1.35, .9), (4.15, 1.45, .35), (4.65, 1.40, -.35)], (.18, .15, .02), k=.10)
    # The great horns, ringed at the root.
    horn = [(3.35, 1.02, -1.25), (4.15, 1.30, -2.15), (4.90, 1.55, -3.25), (5.35, 1.60, -4.35), (6.05, 1.45, -5.1)]
    c.egg((3.3, 1.0, -1.3), (.68, .62, .72), k=.2)
    c.limb(horn, (.50, .42, .31, .19, .03), kind=GOLD, k=.03, n=26)
    H = curve(horn, 40)
    for i in range(5, 25, 3):
        s = .47 - .009 * i
        c.egg(H[i], (s, s, s * .62), kind=GOLD, k=.05)
    # A comb of spines down the middle.
    for i in range(6):
        z0, top = -.45 - i * .88, 3.72 - .05 * i - .034 * i * i * 1.9
        c.limb([(top - .5, 0, z0 + .30), (top + .20, 0, z0 - .12), (top + .72 - .05 * i, 0, z0 - .80)], (.42, .26, .03), k=.09, flat=.62, axis=(0, 1, 0))
    # Ear fins behind the cheeks.
    for i, (x0, dx, dy, l) in enumerate(((1.95, .85, 1.35, 2.7), (1.35, .35, 1.55, 2.6), (.75, -.15, 1.45, 2.3))):
        c.limb([(x0, 1.70, -1.35), (x0 + dx * .45, 1.8 + dy * .5, -1.35 - l * .42), (x0 + dx * .8, 1.8 + dy * .82, -1.35 - l * .78), (x0 + dx * 1.35, 1.8 + dy, -1.35 - l)], (.30, .30, .19, .03), k=.10, flat=.6, axis=(1, 0, .3), n=16)
    # Spikes behind the jaw.
    for x0, z0, dx, dy, l, r in ((-.35, -1.0, -.55, 1.25, 1.9, .27), (-1.35, -.75, -1.05, .95, 1.9, .27), (-2.15, -.35, -1.45, .55, 1.8, .24), (-2.55, .75, -1.25, .30, 1.5, .20)):
        side = 1.72 if x0 > -1 else 1.45 if x0 > -2 else .85
        c.limb([(x0, side, z0), (x0 + dx * .45, side + dy * .55, z0 - l * .5), (x0 + dx, side + dy * .9, z0 - l)], (r, r * .72, .03), kind=GOLD if x0 > -2 else HIDE, k=.06, n=14)
    # The mane: two layers of locks that sweep back over the neck and curl out at the ends.
    for layer, (z0, l, lift, r) in enumerate(((-2.0, 3.2, .62, .37), (-1.35, 2.7, 1.05, .33))):
        for i in range(8 - layer):
            a = np.radians(14 + (i + .5 * layer) * 22.5)
            sway = np.radians(5 if i % 2 else -4)
            line = []
            for t, out in ((0, .02), (.35, .16), (.68, .34), (.88, .72), (1, 1)):
                b = a + sway * np.sin(t * 5.0) * 1.2
                line.append(((2.28 + lift * out) * np.cos(b) + .12, (1.72 + lift * out) * np.sin(b), z0 - l * (t - .10 * (t > .9)) + .15 * np.cos(i * 2.1)))
            c.limb(line, (r * .8, r * 1.05, r * .80, r * .45, .03), k=.05, n=18)
            # A groove down each lock.
            groove = [(p[0] + np.cos(a) * r * .85, p[1] + np.sin(a) * r * .85, p[2]) for p in line[:4]]
            c.limb(groove, (.02, .07, .06, .01), k=.05, cut=True)
    # Beard under the chin and along the jaw.
    for x0, y0, z0, l, drop, r in ((-3.35, 0, 3.0, 2.4, 1.15, .26), (-3.25, .42, 2.5, 2.2, 1.0, .22), (-3.15, .72, 1.75, 1.9, .85, .20)):
        c.limb([(x0 + .35, y0, z0 + .25), (x0 - drop * .35, y0 * 1.1, z0 - l * .28), (x0 - drop * .7, y0 * 1.35, z0 - l * .68), (x0 - drop * 1.25, y0 * 1.5, z0 - l)], (r, r * .95, r * .6, .03), k=.10, n=16)
    # Whiskers.
    c.limb([(2.35, 1.50, 3.70), (2.05, 1.98, 3.25), (1.72, 2.20, 2.3), (1.62, 2.30, 1.2), (1.45, 2.46, .1), (.95, 2.64, -.75), (1.15, 2.88, -1.55)], (.20, .17, .14, .12, .10, .085, .05), kind=GOLD, k=.08, n=34)
    # Teeth.
    c.limb([(1.62, 1.42, 3.78), (1.05, 1.50, 3.90), (.25, 1.46, 3.72)], (.23, .19, .025), kind=TOOTH, k=.02)
    c.limb([(1.80, 1.20, 4.48), (1.35, 1.32, 4.58), (.82, 1.32, 4.48)], (.18, .14, .02), kind=TOOTH, k=.02)
    for z0, x0, y0, l in ((3.15, 1.45, 1.54, .55), (2.6, 1.42, 1.60, .50), (2.05, 1.30, 1.68, .48), (1.5, 1.08, 1.76, .42), (1.02, .80, 1.84, .34)):
        c.limb([(x0, y0, z0), (x0 - l * .55, y0 + .03, z0 + .03), (x0 - l, y0 + .02, z0 - .03)], (.15, .11, .02), kind=TOOTH, k=.02, n=8)
    c.limb([(-2.10, 1.02, 3.22), (-1.55, 1.36, 3.36), (-.80, 1.42, 3.22)], (.21, .17, .025), kind=TOOTH, k=.02)
    for z0, x0, y0, l in ((2.65, -1.90, 1.42, .48), (2.15, -1.80, 1.54, .45), (1.6, -1.55, 1.68, .42), (1.1, -1.28, 1.80, .35)):
        c.limb([(x0, y0, z0), (x0 + l * .55, y0 + .03, z0 + .03), (x0 + l, y0 + .02, z0 - .03)], (.14, .10, .02), kind=TOOTH, k=.02, n=8)
    # Everything ends in a flat face that the grip's collar covers.
    c.cut(box, z * 0 + (z - BACK), .02)
    return c


# ---------- the pommel: a claw that holds a red jewel ----------

def claw():
    c = Clay((-2.5, -.24, -3.6), (2.5, 2.3, 1.1), .034)
    box, (x, y, z) = c.everywhere()
    c.egg((0, 0, -1.75), (1.34, 1.30, 1.34), kind=ORB, k=0)
    r = np.sqrt((x / 2.12) ** 2 + (y / 1.60) ** 2)
    c.add(box, np.maximum((r - 1) * 1.6, np.abs(z - .15) - .55), HIDE, .1)
    h = scales(np.arctan2(y * 1.3, x) * 1.95, z + .2, .42, .47)
    c.f -= (.10 * h * soft(.4, .1, np.abs(c.f)) * soft(-.75, -.3, z)).astype(np.float32)
    c.limb([(2.17 * np.cos(q), 1.66 * np.sin(q), -.40) for q in np.linspace(-.2, np.pi + .2, 13)], (.17, .17), kind=GOLD, k=.015, n=40)
    # Four toes with gold talons.
    for a in (35, 145, 90, 0, 180):
        a = np.radians(a)
        thin = .82 if a in (0, np.pi) else 1
        at = lambda out, z0: (out * 1.10 * np.cos(a), out * np.sin(a), z0)
        c.limb([at(1.52, -.25), at(1.70, -.95), at(1.66, -1.65), at(1.42, -2.25)], (.40 * thin, .36 * thin, .30 * thin, .27 * thin), k=.10, n=18)
        for o, zz in ((1.80, -.78), (1.78, -1.30), (1.66, -1.85)):
            c.egg(at(o, zz), (.30, .30, .20), k=.08)
        c.limb([at(1.42, -2.2), at(1.10, -2.78), at(.55, -3.18)], (.25, .19, .025), kind=GOLD, k=.02, n=12)
    c.cut(box, .62 - z, .02)
    return c


# ---------- turning clay into light models ----------

def surface(c):
    """The outside of the clay as an even mesh, only the half with y above zero."""
    g = openvdb.FloatGrid(9.0)
    g.copyFromArray(np.minimum(c.f, 9.0))
    p, t, q = g.convertToPolygons(0.0, 0.0)
    T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]] + ([t] if len(t) else []))
    return p * c.step + c.low, T


def look(c, at):
    """Reads the distance at any spots."""
    q = (np.asarray(at) - c.low) / c.step
    q = np.clip(q, 0, c.n - 1.001)
    i = q.astype(int)
    w = q - i
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1):
                k = np.abs(1 - a - w[..., 0]) * np.abs(1 - b - w[..., 1]) * np.abs(1 - d - w[..., 2])
                out = out + k * c.f[i[..., 0] + a, i[..., 1] + b, i[..., 2] + d]
    return out


def slope(c, at, e=.045):
    g = np.stack([look(c, at + d) - look(c, at - d) for d in np.eye(3) * e], -1)
    return g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-9)


def kind(c, at):
    i = np.clip(np.round((np.asarray(at) - c.low) / c.step).astype(int), 0, c.n - 1)
    return c.kind[i[..., 0], i[..., 1], i[..., 2]]


def mesh_of(p, t, name="m"):
    m = bpy.data.meshes.new(name)
    m.from_pydata(p.tolist(), [], t.tolist())
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    return o


TONE = np.array([(.30, .012, .010), (.85, .55, .18), (.80, .72, .58), (1, .55, .05), (.03, .004, .004), (.55, .005, .012)])


def show(c, p, t, folder, name):
    """Quick pictures of the clay itself."""
    import math
    from mathutils import Matrix, Vector
    sc = bpy.context.scene
    n = slope(c, p + 0.0)
    shade = np.clip(.5 + sum(look(c, p + n * d) / d for d in (.12, .3)) / 2 * .5, 0, 1)
    col = TONE[kind(c, p - n * .02)] * (shade[:, None] ** 2.2)
    P = np.concatenate([p, p * [1, -1, 1]])
    T = np.concatenate([t, t[:, ::-1] + len(p)])
    o = mesh_of(P, T)
    o.data.shade_smooth()
    a = o.data.color_attributes.new("c", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.tile(col, (2, 1)), np.ones((len(P), 1))], 1).astype(np.float32).ravel())
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    v = m.node_tree.nodes.new("ShaderNodeVertexColor")
    v.layer_name = "c"
    m.node_tree.links.new(v.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = .32, .35
    o.data.materials.append(m)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.32, .34, .38, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera, cam.data.lens = cam, 70
    lamps = []
    for place, size, power in (((-9, 9, 14), 7, 2600), ((12, 3, 8), 5, 1300), ((0, -10, 8), 8, 700)):
        l = bpy.data.lights.new("l", "AREA")
        l.size, l.energy = size, power
        q = bpy.data.objects.new("l", l)
        sc.collection.objects.link(q)
        lamps.append((q, Vector(place)))
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 20, True
    sc.render.resolution_x, sc.render.resolution_y = 760, 760
    centre = Vector((p.min(0) + p.max(0)) / 2 * [1, 0, 1])
    # Screen up is X and right is Z in the side view.
    base = Matrix(((0, 1, 0), (0, 0, -1), (-1, 0, 0))).transposed()
    base = Matrix((Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0)))).transposed()
    for i, (turn, tilt) in enumerate(((0, 0), (40, 18), (-38, 20), (75, 5))):
        R = Matrix.Rotation(math.radians(turn), 3, "X") @ Matrix.Rotation(math.radians(tilt), 3, "Z") @ base
        cam.matrix_world = Matrix.Translation(centre + R @ Vector((0, 0, float(np.ptp(p, 0).max()) * 2.45))) @ R.to_4x4()
        for q, place in lamps:
            q.location = centre + R @ place
            q.rotation_euler = (centre - q.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(folder, f"{name}_{i}.png")
        bpy.ops.render.render(write_still=True)


def light(c, p, t, name):
    """Makes the light model, lays it out flat and reads the fine detail into pictures. Saved for the builder."""
    faces, side = {"head": (3300, 2000), "claw": (900, 640)}[name]
    o = mesh_of(p, t)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=.0005)
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.bisect(plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    m = o.modifiers.new("less", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = faces / len(o.data.polygons), True
    bpy.ops.object.modifier_apply(modifier="less")
    # The flat faces hidden under the collars are not needed.
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    end = BACK if name == "head" else .62
    bmesh.ops.delete(b, geom=[f for f in b.faces if all(abs(v.co.z - end) < .03 for v in f.verts)], context="FACES")
    b.to_mesh(o.data)
    b.free()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(78), island_margin=.003, area_weight=.2)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=.003, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    d = o.data
    P = np.empty(len(d.vertices) * 3)
    d.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3)
    T = np.empty(len(d.loops), int)
    d.loops.foreach_get("vertex_index", T)
    uv = np.empty(len(d.loops) * 2)
    d.uv_layers.active.data.foreach_get("uv", uv)
    T, uv = T.reshape(-1, 3), uv.reshape(-1, 3, 2)
    uv[..., 1] = 1 - uv[..., 1]
    P[np.abs(P[:, 1]) < .02, 1] = 0
    # Smooth shading, one direction for every point.
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    N = np.zeros_like(P)
    for k in range(3):
        u, v = P[T[:, (k + 1) % 3]] - P[T[:, k]], P[T[:, (k + 2) % 3]] - P[T[:, k]]
        angle = np.arccos(np.clip((u * v).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1) + 1e-12), -1, 1))
        np.add.at(N, T[:, k], fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12) * angle[:, None])
    N[P[:, 1] == 0, 1] = 0
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    out = bake(c, P, T, uv, N, side)
    if name == "head":
        # The head seen from the side: how far each spot stands out, and its material.
        solid = c.f <= 0
        solid[:, :int(.05 / c.step - c.low[1] / c.step)] = False
        last = solid.shape[1] - 1 - solid[:, ::-1].argmax(1)
        any_ = solid.any(1)
        i, j = np.indices(any_.shape)
        f0, f1 = c.f[i, last, j], c.f[i, np.minimum(last + 1, solid.shape[1] - 1), j]
        depth = np.where(any_, c.low[1] + (last + f0 / (f0 - f1 - 1e-6)) * c.step, 0)
        out.update(side_depth=depth.astype(np.float32), side_kind=np.where(any_, c.kind[i, last, j], 255).astype(np.uint8), side_low=np.array([c.low[0], c.low[2], c.step]))
    folder = os.path.join(HERE, "output")
    os.makedirs(folder, exist_ok=True)
    # Rounded so the file stays small.
    for key, steps in (("normal", 250), ("open", 250), ("proud", 250), ("kinds", 30), ("spot", 100), ("side_depth", 1000)):
        if key in out:
            out[key] = (np.round(out[key] * steps) / steps).astype(np.float16 if key != "side_depth" else np.float32)
    np.savez_compressed(os.path.join(folder, f"sculpt_{name}.npz"), P=P, T=T, uv=uv, N=N, **out)
    print("LIGHT", name, len(T), "used", round(float(out["used"].mean()), 2))


def bake(c, P, T, uv, N, side):
    """Fills a picture with the clay's own shading, shadows and materials."""
    Q, M = P[T], N[T]
    # The direction of the picture's right side on every triangle, averaged where the picture is joined.
    e1, e2, d1, d2 = Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0], uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    right = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * np.sign(det)[:, None]
    right /= np.linalg.norm(right, axis=1, keepdims=True) + 1e-12
    key = np.concatenate([np.repeat(T.ravel()[:, None], 1, 1), np.round(uv.reshape(-1, 2) * 1e5)], 1)
    _, same = np.unique(key, axis=0, return_inverse=True)
    same = same.ravel()
    R = np.zeros((same.max() + 1, 3))
    np.add.at(R, same, np.repeat(right, 3, 0))
    R = R[same].reshape(-1, 3, 3)
    hand = np.sign(det)
    spot = np.zeros((side, side, 3), np.float32)
    n, r = np.zeros_like(spot), np.zeros_like(spot)
    turn = np.zeros((side, side), np.float32)
    used = np.zeros((side, side), bool)
    px = uv * side
    for i in range(len(T)):
        a, b, d = px[i]
        x0, y0 = np.maximum(np.floor(px[i].min(0) - 1.5).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(px[i].max(0) + 1.5).astype(int), side)
        x, y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        area = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9 or not x.size:
            continue
        w1 = ((x - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (y - a[1])) / area
        w2 = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
        w = np.stack([1 - w1 - w2, w1, w2], -1)
        size = np.sqrt(abs(area))
        true = (w > -1e-6).all(-1)
        # A thin rim round each triangle is filled too, but never over another triangle.
        near = (w > -1.2 / max(size, 1.2)).all(-1) & ~used[y0:y1, x0:x1]
        put = true | near
        box = (slice(y0, y1), slice(x0, x1))
        for target, values in ((spot, Q[i]), (n, M[i]), (r, R[i])):
            target[box][put] = (w @ values)[put]
        turn[box][put] = hand[i]
        used[box] |= true
    full = turn != 0
    p, n, r = spot[full], n[full], r[full]
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    # Slides each spot along its direction onto the clay.
    steps = np.linspace(-.22, .22, 23)
    f = np.stack([look(c, p + n * s) for s in steps], 1)
    cross = (f[:, :-1] <= 0) & (f[:, 1:] > 0)
    miss = np.where(cross, np.abs((steps[:-1] + steps[1:]) / 2)[None], 9)
    j = miss.argmin(1)
    rows = np.arange(len(p))
    f0, f1 = f[rows, j], f[rows, j + 1]
    go = np.where(miss[rows, j] < 9, steps[j] + (steps[1] - steps[0]) * f0 / (f0 - f1 + 1e-9), 0)
    p = p + n * go[:, None]
    g = slope(c, p)
    r = r - n * (r * n).sum(1, keepdims=True)
    r /= np.linalg.norm(r, axis=1, keepdims=True) + 1e-9
    up = np.cross(n, r) * turn[full][:, None]          # points down the picture
    local = np.stack([(g * r).sum(1), -(g * up).sum(1), np.maximum((g * n).sum(1), .12)], 1)
    local /= np.linalg.norm(local, axis=1, keepdims=True)
    # Shadow from nearby shapes, and how much each spot stands proud of its surroundings.
    open_ = np.ones(len(p))
    for s, weight in ((.08, .25), (.18, .30), (.40, .30), (.80, .25)):
        open_ -= weight * np.clip(1 - look(c, p + g * s) / s, 0, 1)
    proud = np.clip(.5 + sum((look(c, p + g * -s) + s) / s for s in (.10, .22)) * .8, 0, 1)
    dirs = np.stack([r, -r, up, -up], 0)
    ring = np.mean([look(c, p + v * .12 - g * .02) for v in dirs], 0) / .12
    kinds = []
    jig = np.random.default_rng(2).normal(0, .022, (6, 1, 3))
    for k in range(6):
        kinds.append(np.mean([kind(c, p - g * .02 + v) == k for v in jig], 0))
    def picture(v):
        a = np.zeros((side, side) + v.shape[1:], np.float32)
        a[full] = v
        return a
    return dict(normal=picture(local), open=picture(open_), proud=picture(ring), kinds=picture(np.stack(kinds, 1)), spot=picture(p), used=full, side=side)


if __name__ == "__main__":
    for name, make in (("head", head), ("claw", claw)):
        if "--only" in ARGS and ARGS[ARGS.index("--only") + 1] != name:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        clay = make()
        p, t = surface(clay)
        print("SCULPT", name, clay.n, len(t), p.min(0).round(2), p.max(0).round(2))
        if "--look" not in ARGS:
            light(clay, p, t, name)
        else:
            keep = (p[t][:, :, 1].min(1) > -.03)
            show(clay, p, t[keep], ARGS[ARGS.index("--look") + 1], name)
