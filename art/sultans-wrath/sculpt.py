"""Sculpts the peacock hilt and the bands that carry the scabbard. Run: blender -b --python sculpt.py -- [--look folder] [--only hilt|mount]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from clay import Clay, curve, run, soft  # noqa: E402

GOLD, TEAL, BLUE, GREEN, PEARL, DARK = range(6)
SHEATH = (2.18, 1.02)        # half the scabbard's width and depth at the mouth


def drop(c, a, b, up, r, kind, lift=.2, flat=.45, k=.03):
    """One leaf or feather from a to b, lying flat on the surface that looks towards up."""
    a, b, up = np.asarray(a, float), np.asarray(b, float), np.asarray(up, float)
    c.limb([a, a * .6 + b * .4 + up * lift, a * .15 + b * .85 + up * lift * 1.1, b + up * lift * .8], (r * .55, r, r * .75, r * .12), kind, k=k, flat=flat, axis=up, n=10)


def hilt():
    """Zero is where the blade leaves the guard. The back of the blade is on plus x, the edge on minus x."""
    c = Clay((-7.0, -.25, -17.2), (7.0, 2.5, 4.3), .046)
    # The grip is the neck of a peacock. Its head bends towards the edge.
    line = [(.0, 0, -.6), (.28, 0, -3.0), (.42, 0, -5.8), (.25, 0, -8.6), (-.45, 0, -11.0), (-1.7, 0, -12.7), (-3.0, 0, -13.3)]
    thick = [1.60, 1.48, 1.56, 1.58, 1.46, 1.34, 1.36]
    flat = .80
    c.limb(line, thick, GOLD, k=.05, flat=flat, axis=(0, 1, 0), n=50)
    path = curve(line, 240)
    r = np.interp(np.linspace(0, 1, 240), np.linspace(0, 1, len(thick)), thick)
    way = np.gradient(path, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    side = np.stack([way[:, 2], 0 * r, -way[:, 0]], 1)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    skin = lambda i, a, up=0.0: path[i] + side[i] * np.cos(a) * (r[i] + up) + np.array([0, 1, 0]) * np.sin(a) * (r[i] * flat + up)
    # Rows of feathers that point away from the head. Every one holds a drop of enamel.
    rows = np.arange(2.3, 13.9, .98)
    for m, at in enumerate(rows):
        i, j = int(np.searchsorted(far, at + .66)), int(np.searchsorted(far, at - .78))
        for a in (np.arange(-1, 7) + .5 * (m % 2)) * np.pi / 6:
            if a < -.5 or a > np.pi + .5:
                continue
            n = side[i] * np.cos(a) + np.array([0, 1, 0]) * np.sin(a) * 1.2
            n /= np.linalg.norm(n)
            drop(c, skin(i, a), skin(j, a), n, .46, GOLD, .24, .46, .010)
            p = skin(int((i * .30 + j * .70)), a) + n * .33
            c.egg(p, (.215, .215, .215), TEAL if m % 3 else BLUE, k=0)
            # A cut shaft with barbs to both sides.
            o, e = skin(i, a) + n * .30, skin(int(i * .42 + j * .58), a) + n * .44
            c.limb([o, e], (.07, .05), GOLD, k=.04, n=4, cut=True)
            t = (e - o) / np.linalg.norm(e - o)
            w = np.cross(t, n)
            for f in (.25, .62):
                for q in (-1, 1):
                    b = o * (1 - f) + e * f
                    c.limb([b, b + t * .24 + w * q * .30 - n * .10], (.055, .035), GOLD, k=.04, n=3, cut=True)
    # The head.
    h = np.array([-3.35, 0, -13.35])
    c.egg(h, (1.42, 1.04, 1.32), GOLD, k=.18)
    c.limb([(-4.2, 0, -13.3), (-5.1, 0, -13.2), (-5.9, 0, -12.85), (-6.5, 0, -12.3)], (.72, .42, .25, .05), GOLD, k=.14, flat=.85, axis=(0, 1, 0), n=24)
    c.limb([(-4.65, .48, -13.05), (-5.3, .33, -12.95), (-6.0, .17, -12.6)], (.05, .065, .03), GOLD, k=.04, n=14, cut=True)
    c.egg((-5.05, .36, -13.35), (.15, .10, .09), GOLD, k=.03, cut=True)
    # Cheek patches and the eye.
    drop(c, (-3.0, .95, -12.72), (-4.5, .62, -12.90), (-.1, 1, .25), .21, TEAL, .08, .5)
    drop(c, (-3.0, .88, -14.0), (-4.5, .55, -13.80), (-.1, 1, -.3), .21, TEAL, .08, .5)
    c.egg((-3.85, .98, -13.3), (.50, .24, .46), GOLD, k=.03)
    c.egg((-3.85, 1.14, -13.3), (.32, .22, .30), BLUE, k=0)
    for q in np.linspace(0, 2 * np.pi, 15)[:-1]:
        c.egg((-3.85 + .55 * np.cos(q), 1.05 - .04 * np.cos(q), -13.3 + .51 * np.sin(q)), (.075, .075, .075), GOLD, k=.01)
    # A crown of small feathers.
    for a, l in ((-.75, 1.35), (-.40, 1.65), (-.05, 1.80), (.30, 1.65), (.65, 1.35)):
        d = np.array([np.sin(a) + .25, 0, -np.cos(a)])
        o = h + [.35, 0, -1.0]
        c.limb([o, o + d * l * .6, o + d * l], (.20, .12, .11), GOLD, k=.06, n=8)
        c.egg(o + d * (l + .16), (.27, .24, .27), GOLD, k=.02)
        c.egg(o + d * (l + .16) + [0, .17, 0], (.16, .14, .16), BLUE, k=0)
    # A collar where the neck meets the guard.
    box, (x, y, z) = c.everywhere()
    rr = np.sqrt((x / 1.72) ** 2 + (y / 1.36) ** 2)
    for at, big in ((-1.50, .20), (-2.15, .16)):
        c.add(box, np.sqrt(((rr - 1.0) * 1.45) ** 2 + (z - at) ** 2) - big, GOLD, .02)
    for q in np.linspace(0, np.pi, 10):
        c.egg((1.76 * np.cos(q), 1.38 * np.sin(q), -1.83), (.17, .17, .17), PEARL, k=.01)
    # The cross guard with its buds.
    c.egg((0, 0, -.1), (2.0, 1.50, 1.18), GOLD, k=.15)
    for s in (-1, 1):
        c.limb([(s * .8, 0, -.1), (s * 2.4, 0, -.05), (s * 4.0, 0, .08), (s * 5.2, 0, .30)], (1.02, .74, .50, .46), GOLD, k=.10, flat=.80, axis=(0, 1, 0), n=24)
        for at in (2.35, 2.75, 4.35):
            f = float(np.interp(at, [.8, 2.4, 4.0, 5.2], [1.02, .74, .50, .46]))
            c.limb([(s * at, .8 * (f + .05) * np.sin(q), (f + .05) * np.cos(q) + (at - 2.4) * .04) for q in np.linspace(-.3, np.pi + .3, 13)], (.13, .13), GOLD, k=.02, n=22)
        o = np.array([s * 5.35, 0, .32])
        c.egg(o + [s * .45, 0, .05], (.72, .60, .62), TEAL, k=.02)
        for q in np.linspace(0, 2 * np.pi, 7)[:-1] + .2:
            n = np.array([0, np.sin(q), np.cos(q)])
            if n[1] > -.3:
                drop(c, o + n * .30 - [s * .25, 0, 0], o + n * .55 + [s * 1.05, 0, 0], n, .34, GOLD, .22, .42)
        c.egg(o + [s * 1.22, 0, .08], (.20, .20, .20), PEARL, k=.02)
    # Pointed shields over the blade's foot and the grip, each with a stone.
    for way, long in ((1, 3.7), (-1, 1.5)):
        f = np.linspace(0, 1, 14)
        plate, (X, Y, Z) = c.part((-1.6, .5, -1.9), (1.6, 2.3, 4.2))
        u = np.clip((Z * way) / long, 0, 1.2)
        half = 1.18 * np.sqrt(np.clip(1 - u ** 1.5, 0, 1)) * (1 - .28 * np.sin(np.pi * u) ** 2)
        if way > 0:
            at_y = 1.27 - .05 * u
            c.add(plate, np.maximum.reduce([(np.abs(X) - half) * .75, np.abs(Y - at_y) - .15, -Z - .2]), GOLD, .06)
            rim = np.sqrt((np.abs(X) - half + .06) ** 2 + (Y - at_y - .14) ** 2) - .085
            c.add(plate, np.maximum(rim, np.maximum(-Z + .6, Z - long)), GOLD, .02)
    c.egg((0, 1.40, 0), (1.02, .30, 1.02), GOLD, k=.05)
    for q in np.linspace(0, 2 * np.pi, 17)[:-1]:
        c.egg((.95 * np.cos(q), 1.56, .95 * np.sin(q)), (.13, .13, .13), PEARL, k=.01)
    c.egg((0, 1.52, 0), (.72, .46, .72), GREEN, k=0)
    for p, l in (((0, 1.44, 1.78), .36), ((0, 1.38, 2.62), .22)):
        c.egg(p, (l * 1.35, .22, l * 1.5), GOLD, k=.04)
        c.egg((p[0], p[1] + .08, p[2]), (l, .26, l * 1.15), BLUE, k=0)
    return c


def mount():
    """The gold band round the scabbard with a ring on the back, and leaves that reach along both sides."""
    X, Y = SHEATH
    c = Clay((-3.0, -.25, -3.5), (4.9, 2.1, 3.5), .042)
    box, (x, y, z) = c.everywhere()
    r = np.sqrt((x / X) ** 2 + (y / Y) ** 2)
    d = (r - 1) * np.minimum(X, Y) / np.maximum(r, .3) * (1 + .9 * np.abs(x / X) ** 2)
    c.add(box, np.maximum(np.abs(d - .08) - .20, np.abs(z) - .95), GOLD, .02)
    for at in (-.90, .90):
        c.add(box, np.sqrt((d - .24) ** 2 + (z - at) ** 2) - .17, GOLD, .02)
    # Leaves over the face.
    for s in (-1, 1):
        for a, l in ((0, 2.1), (-.62, 1.55), (.62, 1.55), (-1.15, .95), (1.15, .95)):
            o = np.array([np.sin(a) * .9, Y * .97, s * .95])
            e = o + [np.sin(a) * l * .55, 0, s * np.cos(a * .6) * l]
            e[1] = Y * np.sqrt(max(.05, 1 - (e[0] / X) ** 2))
            drop(c, o, e, (e[0] * .25, 1, 0), .44, GOLD, .16, .45)
            drop(c, o * .7 + e * .3 + [0, .20, 0], o * .1 + e * .9 + [0, .10, 0], (e[0] * .25, 1, 0), .15, TEAL, .06, .5, 0)
    c.egg((0, Y + .22, 0), (.80, .26, .68), GOLD, k=.04)
    c.egg((0, Y + .36, 0), (.58, .36, .48), GREEN, k=0)
    for s in (-1, 1):
        px = 1.28
        c.egg((s * px, Y * np.sqrt(1 - (px / X) ** 2) + .20, 0), (.34, .24, .34), GOLD, k=.03)
        c.egg((s * px * 1.03, Y * np.sqrt(1 - (px / X) ** 2) + .32, 0), (.23, .22, .23), BLUE, k=0)
    # The ring on the back.
    c.egg((X + .30, 0, 0), (.50, .42, .55), GOLD, k=.10)
    c.add(box, np.sqrt((np.hypot(x - X - 1.30, z) - .82) ** 2 + y ** 2) - .19, GOLD, .03)
    return c


if __name__ == "__main__":
    run([("hilt", hilt, dict(faces=7600, side=2100, margin=.001)), ("mount", mount, dict(faces=1500, side=760))],
        os.path.join(HERE, "output"), ((.80, .50, .15), (.01, .35, .36), (.01, .06, .50), (.01, .40, .12), (.9, .9, .88), (.02, .02, .02)))
