"""Sculpts the guard, a moon between two great waves, and the lotus pommel. Run: blender -b --python sculpt.py -- [--look folder] [--only guard|lotus]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from clay import Clay, curve, run, soft  # noqa: E402

GOLD, FOAM, MOON, NIGHT = range(4)


def crest(c, points, thick, at=0.0, fingers=9, size=1.0, first=.52, flat=.42):
    """One breaking wave. It swells, curls over and ends in claws of foam."""
    c.limb([(x, y, at) for x, y in points], thick, GOLD, k=.10, flat=flat, axis=(0, 0, 1), n=44)
    q = curve([(x, y, at) for x, y in points], 200)
    way = np.gradient(q, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    inner = np.stack([way[:, 1], -way[:, 0], 0 * way[:, 0]], 1)
    turn = np.sign((np.cross(way[:-1], way[1:])[:, 2]).sum())
    inner = inner * -turn
    r = np.interp(np.linspace(0, 1, 200), np.linspace(0, 1, len(thick)), thick)
    # Raised lines of running water on both faces.
    for off in (-.74, -.46, -.16, .14, .44, .72):
        line = q + inner * (r * off)[:, None]
        for z in (-1, 1):
            depth = r * flat * np.sqrt(max(0, 1 - off ** 2)) * z
            some = line + np.stack([0 * r, 0 * r, depth], 1)
            c.limb(some[8:194:11], .055 * np.array([.6, 1, 1, .5]), GOLD, k=.03, n=60)
    # The foam along the inside of the curl.
    for i, f in enumerate(np.linspace(first, .985, fingers)):
        j = int(f * 199)
        p, big = q[j] + inner[j] * r[j] * .70, size * (.55 + .45 * np.sin(np.pi * (i + .6) / fingers))
        for z in (-1, 0, 1):
            a = p + [0, 0, z * r[j] * flat * .65]
            g, n = way[j] * big, inner[j] * big
            # A claw of water that hooks forward, with a smaller one below it and drops between.
            c.limb([a - n * .10, a + n * .24 + g * .02, a + n * .46 + g * .20, a + n * .44 + g * .44, a + n * .26 + g * .50], (.20 * big, .17 * big, .13 * big, .085 * big, .02), FOAM, k=.03, n=14)
            c.limb([a + n * .12 + g * .12, a + n * .24 + g * .26, a + n * .14 + g * .36], (.11 * big, .08 * big, .02), FOAM, k=.03, n=8)
            if z:
                c.egg(a - n * .14 + g * .16, (.11 * big, .11 * big, .09 * big), FOAM, k=.03)
    return q, inner


def guard():
    c = Clay((-4.7, -.20, -.95), (5.0, 4.9, .95), .034)
    box, (x, y, z) = c.everywhere()
    # The seat round the blade.
    r = np.sqrt((x / 2.35) ** 2 + (y / 1.80) ** 2)
    c.add(box, np.maximum((r - 1) * 1.8, np.abs(z) - .34), GOLD, .05)
    lip = np.sqrt(((r - .93) * 1.9) ** 2 + (np.abs(z) - .34) ** 2) - .11
    c.add(box, lip, GOLD, .03)
    # Two great waves rise from the edge side and meet under the moon. Only one is made; the other is its mirror.
    crest(c, [(-3.35, -.35), (-3.25, 1.35), (-2.20, 2.85), (-.55, 3.72), (1.30, 3.72), (2.80, 2.95), (3.42, 1.95), (3.30, 1.52), (2.92, 1.42)], (.55, .74, .84, .80, .70, .58, .44, .30, .16), fingers=8, size=1.35, first=.46)
    crest(c, [(-2.25, -.1), (-2.35, 1.25), (-1.35, 2.25), (.05, 2.62), (1.25, 2.50), (1.72, 2.00), (1.45, 1.72)], (.40, .50, .50, .44, .34, .24, .12), at=0, fingers=5, size=.95, first=.50, flat=.62)
    # Small waves break along the outside.
    for px, py, a, big in ((-3.55, 1.55, 1.15, .85), (-2.62, 3.05, .72, 1.0), (-1.05, 4.05, .28, 1.05), (.75, 4.25, -.12, .95), (2.35, 3.72, -.55, .75)):
        R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        pts = [np.array((px, py)) + R @ np.array(p) * big for p in ((-.85, -.34), (-.25, -.02), (.22, .46), (.66, .56), (.86, .30), (.66, .12), (.50, .26))]
        c.limb([(p[0], p[1], 0) for p in pts], np.array([.26, .30, .22, .17, .12, .08, .03]) * big, GOLD, k=.05, flat=.8, axis=(0, 0, 1), n=40)
        for p in ((.95, .62), (1.12, .34)):
            q = np.array((px, py)) + R @ np.array(p) * big
            c.egg((q[0], q[1], 0), (.085 * big,) * 3, FOAM, k=.02)
    # Spray.
    for px, py, l in ((2.15, .78, .13), (2.62, .62, .10), (2.02, 1.18, .09), (3.95, 2.35, .12), (4.10, 1.75, .09), (3.55, 2.95, .10), (.9, 1.98, .08)):
        c.egg((px, py, 0), (l, l, l), FOAM, k=.02)
    # The moon sits over the back of the blade, held by a thin ring.
    d = np.sqrt((x - 3.62) ** 2 + y ** 2)
    c.add(box, np.sqrt((d / 1) ** 2 + (z * 1.9) ** 2) - 1.12, MOON, .0)
    c.add(box, np.sqrt((d - 1.16) ** 2 + z ** 2) - .15, GOLD, .02)
    c.limb([(2.1, 0, 0), (2.8, 0, 0)], (.55, .40), GOLD, k=.12, flat=.6, axis=(0, 0, 1))
    for s in (-1, 1):
        c.add(box, np.sqrt((d - .80) ** 2 + (z - s * .36) ** 2) - .045, GOLD, .01)
    return c


def lotus():
    """Closed petals round a dark blue stone. The end of the handle points to lower z."""
    c = Clay((-2.5, -.24, -3.5), (2.5, 2.3, 1.1), .034)
    box, (x, y, z) = c.everywhere()
    r = np.sqrt((x / 2.05) ** 2 + (y / 1.55) ** 2)
    c.add(box, np.maximum((r - 1) * 1.55, np.abs(z - .15) - .55), GOLD, .08)
    c.egg((0, 0, -1.20), (1.18, .94, 1.50), NIGHT, k=.05)
    c.egg((0, 0, -2.28), (.78, .74, .86), MOON, k=.0)
    turn, out = np.arctan2(y / 1.30, x / 1.62), None
    # Three rows of petals, the inner ones longer.
    for row, (n, top, tip, lift, wide) in enumerate(((8, .30, -2.62, .02, .47), (8, .12, -2.05, .16, .50), (8, -.02, -1.25, .30, .52))):
        for i in range(n):
            a = 2 * np.pi * (i + .5 * (row % 2)) / n
            if np.sin(a) < -.35:
                continue
            da = (turn - a + np.pi) % (2 * np.pi) - np.pi
            f = np.clip((top - z) / (top - tip), -.2, 1.3)
            half = wide * np.sqrt(np.clip(np.sin(np.pi * np.clip(f, 0, 1) ** .72), 0, 1)) * (1 - .25 * np.clip(f, 0, 1)) + .015
            # The petal follows a bud shape and turns outwards at its tip.
            bud = 1.0 - .52 * np.clip(f * (top - tip) / 3.1, 0, 1) ** 1.7 + .10 * soft(.72, 1.02, f) + lift * .42
            rr = np.sqrt((x / 1.62) ** 2 + (y / 1.30) ** 2)
            thick = .085 + .05 * (1 - (da / (half + 1e-3)) ** 2).clip(0, 1) + .045 * np.exp(-((np.abs(da) - half * .86) / .05) ** 2)
            d = np.maximum.reduce([np.abs(rr - bud) * 1.3 - thick, (np.abs(da) - half) * 1.2, (z - top) * .8, (tip - z) * .9])
            vein = .018 * np.cos(da / .075) * soft(1, .6, np.abs(da) / (half + .01))
            c.add(box, d + vein, GOLD, .02)
    bead = np.sqrt(np.clip(((np.arctan2(y / 1.55, x / 2.05) * 1.85 / .24) % 1 - .5) * .24, -1, 1) ** 2 + ((r - 1.0) * 1.7) ** 2 + (z - .28) ** 2) - .125
    c.add(box, bead, GOLD, .01)
    c.cut(box, .62 - z, .02)
    return c


if __name__ == "__main__":
    run([("guard", guard, dict(faces=4200, side=1800)), ("lotus", lotus, dict(faces=1500, side=720, hidden=lambda x, y, z: abs(z - .62) < .03))],
        os.path.join(HERE, "output"), ((.80, .50, .15), (.80, .84, .90), (.90, .92, .95), (.01, .03, .14)))
