"""Sculpts Mjolnir's head, the gold work on its handle and the pommel of two beasts. Run: blender -b --python sculpt.py -- [--look folder] [--only head|weave|beasts]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from clay import Clay, curve, run, soft  # noqa: E402

STEEL, GOLD, COIN, WOOD, DARK = range(5)
LONG, DEEP = 11.6, 4.1       # half the head's length and half its depth
GRIP = (1.95, 1.60)          # the handle, across and deep


def top(x):
    """The peaked top edge: flat in the middle, sweeping down to square ends."""
    q = curve([(0, 13.6), (1.25, 13.6), (1.9, 13.35), (3.5, 12.2), (5.5, 11.0), (7.5, 10.2), (9.2, 9.75), (10.2, 9.65), (12.4, 9.65)], 160)
    return np.interp(np.abs(x), np.maximum.accumulate(q[:, 0]) + np.arange(160) * 1e-6, q[:, 1])


def low(x):
    """The lower edge: an arch on both sides of the neck."""
    a = np.abs(x)
    arch = 1.0 + 3.1 * np.sqrt(np.clip(1 - ((a - 6.1) / 3.9) ** 2, 0, 1))
    return np.where(a < 2.3, 1.6, np.where(a > 10.0, .9, arch))


def coin(c, x, z, y, r, wide=.24):
    """A gold medal with a cross in a ring."""
    box, (X, Y, Z) = c.part((x - r - .4, y - .6, z - r - .4), (x + r + .4, y + .6, z + r + .4))
    d, a = np.hypot(X - x, Z - z), np.arctan2(Z - z, X - x)
    c.add(box, np.maximum(d - r, np.abs(Y - y) - wide), COIN, .02)
    c.add(box, np.sqrt((d - r * .93) ** 2 + (Y - y - wide) ** 2) - r * .10, COIN, .02)
    c.add(box, np.sqrt((d - r * .30) ** 2 + (Y - y - wide) ** 2) - r * .07, COIN, .01)
    arms = np.minimum(np.abs(X - x), np.abs(Z - z))
    c.add(box, np.maximum.reduce([arms - r * (.05 + .10 * d / r), d - r * .9, np.abs(Y - y) - wide - r * .09]), COIN, .02)
    beads = np.sqrt((d - r * .70) ** 2 + (d * ((a * 12 / np.pi) % 1 - .5) * np.pi / 12) ** 2 + (Y - y - wide) ** 2) - r * .075
    c.add(box, beads, COIN, .01)


def band(c, points, thick, ribs=1.0, till=.95):
    """A gold serpent lying along a curve, with ribs across its back."""
    c.limb(points, thick, GOLD, k=.03, n=80)
    q = curve(points, 260)
    r = np.interp(np.linspace(0, 1, 260), np.linspace(0, 1, len(thick)), thick)
    way = np.gradient(q, axis=0)
    run_ = np.concatenate([[0], np.cumsum(np.linalg.norm(way, axis=1)[1:])])
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    for at in np.arange(.5, run_[-1] * till, .50 * ribs):
        i = min(int(np.searchsorted(run_, at)), 259)
        p, t, l = q[i], way[i], r[i]
        side = np.cross(t, [0, 1, 0])
        side /= np.linalg.norm(side) + 1e-9
        out = np.cross(side, t)
        out *= np.sign(out[1]) or 1
        ring = [p + side * l * 1.0 * np.cos(a) + out * l * 1.0 * np.sin(a) for a in np.linspace(.25, np.pi - .25, 7)]
        c.limb(ring, (.10, .13, .10), GOLD, k=.06, n=7, cut=True)
    # A smooth rope along the crest.
    c.limb([q[i] + [0, r[i] * .88, 0] for i in range(6, 252, 12)], r[6:252:12] * .24, GOLD, k=.04, n=60)


def head():
    c = Clay((-12.3, -.25, -4.6), (12.3, 5.5, 14.3), .066)
    box, (x, y, z) = c.everywhere()
    ax = np.abs(x)
    # The steel block with wide bevels. The bevel grows where the top sweeps down.
    up, down = top(x), low(x)
    slope_up = 1 / np.sqrt(1 + np.gradient(top(x[:, 0, 0]), c.step) ** 2)[:, None, None]
    slope_down = 1 / np.sqrt(1 + np.clip(np.gradient(low(x[:, 0, 0]), c.step), -2, 2) ** 2)[:, None, None]
    d_up, d_down, d_end, d_face = (z - up) * slope_up, (down - z) * slope_down, ax - LONG, np.abs(y) - DEEP
    flat = np.maximum.reduce([d_up, d_down, d_end, d_face])
    worn = .05 * np.sin(x * 1.7 + z * .6) + .04 * np.sin(z * 2.9 + x)
    bevel = np.maximum.reduce([(d_up + d_face) * .7071 + .62, (d_down + d_face) * .7071 + .26, (d_end + d_face) * .7071 + .62, (d_end + d_up) * .7071 + .42, (d_end + d_down) * .7071 + .30]) + worn * .6
    c.add(box, np.maximum(flat, bevel), STEEL, 0)
    # A step in the steel before the square ends.
    c.cut(box, np.sqrt((ax - 9.75) ** 2 + np.minimum(-np.maximum(d_face, d_up), .9) ** 2) - .16, .05)
    # The engraving sits on a slightly sunken face.
    inner = np.maximum.reduce([d_up + 1.15, d_down + .9, ax - 9.3])
    c.cut(box, np.maximum(inner, np.abs(np.abs(y) - DEEP) - .07), .10)
    # Chips and dents from a long life.
    q = np.random.default_rng(8)
    for _ in range(34):
        px = q.uniform(-LONG, LONG)
        zz = top(px) if q.random() < .6 else low(px)
        r = q.uniform(.10, .30)
        c.egg((px, q.choice([DEEP - .30, q.uniform(0, DEEP)]), zz + (1 if zz > 6 else -1) * r * .55), (r * q.uniform(1.2, 2.6), r * 1.3, r), k=.06, cut=True)
    for _ in range(16):
        s = q.choice([-1, 1])
        r = q.uniform(.12, .34)
        c.egg((s * (LONG + r * .35), q.uniform(0, DEEP), q.uniform(1.2, 9.4)), (r * .6, r * q.uniform(.8, 2), r * 1.4), k=.06, cut=True)
    face = DEEP - .05
    for s in (-1, 1):
        # Serpents along the arches. They end in a curl with a round eye.
        arch = [(s * a, face + .12, float(low(a)) + .42) for a in np.linspace(2.9, 9.55, 12)]
        t = np.linspace(0, 1, 14)
        roll = [(s * (9.85 + (.95 * (1 - k) ** .9 + .12) * np.sin(np.pi * .9 + k * 6.6) * -1 + .15), face + .18 + .25 * k, 1.75 + (.95 * (1 - k) ** .9 + .12) * np.cos(np.pi * .9 + k * 6.6) * -1 - .35) for k in t]
        band(c, [(s * 1.9, face + .05, 1.7)] + arch + roll[3:], (.30, .46, .60, .66, .62, .50, .34, .22), till=.70)
        c.egg((s * 9.98, face + .50, 1.45), (.26, .26, .26), GOLD, k=.02)
        # Two curls rise from the handle, cross the arches and roll outwards.
        rise = [(s * 1.15, 1.9, -4.2), (s * 1.75, 2.5, -2.6), (s * 2.25, 3.5, -1.0), (s * 2.05, 4.45, .9), (s * 1.50, face + .42, 2.5), (s * 1.62, face + .45, 3.9)]
        k = np.linspace(0, 1, 12)
        rr = .92 * (1 - k) ** .8 + .14
        roll = [(s * (2.55 - r * np.cos(f)), face + .42 + .25 * g, 4.15 + r * np.sin(f)) for r, f, g in zip(rr, .3 + k * 5.8, k)]
        band(c, rise + roll[1:], (.34, .48, .56, .60, .56, .50, .42, .34, .24, .18), 1.15, .52)
        c.egg((s * 2.55, face + .72, 4.2), (.25, .25, .25), GOLD, k=.02)
    # Two bands cross in front of the neck.
    for s in (-1, 1):
        path = [(s * 2.75, 3.1, .9), (s * 1.9, 3.75, .35), (s * .7, 4.0 + .16 * s, -.75), (-s * .55, 3.45 + .1 * s, -1.95), (-s * 1.25, 2.55, -3.1), (-s * 1.5, 1.9, -4.0)]
        band(c, path, (.34, .46, .50, .48, .42, .34), 1.0)
    # The collar that joins head and handle.
    rr = np.sqrt((x / 1.22) ** 2 + y ** 2)
    size = np.interp(z, [-4.6, -4.2, -2.4, .4, 2.2, 3.5], [1.78, 1.78, 2.0, 2.85, 3.4, 3.4])
    c.add(box, np.maximum(rr - size, z - 3.4) * .85, GOLD, .05)
    grain = np.cos(np.arctan2(y, x / 1.22) * 24 + np.abs(z) * 1.5)
    c.f -= (.05 * grain * soft(.25, .05, np.abs(c.f)) * soft(1.0, 0, z) * (c.kind == GOLD)).astype(np.float32)
    c.add(box, np.sqrt((rr - 1.82) ** 2 + (z + 4.05) ** 2) - .32, GOLD, .03)
    c.cut(box, z + 4.3, .02)
    return c


def weave():
    """The open gold knot round the lower handle, on a sleeve of dark leather."""
    c = Clay((-3.0, -.25, -5.6), (3.0, 2.8, 5.4), .045)
    box, (x, y, z) = c.everywhere()
    X, Y = GRIP
    r = np.sqrt((x / X) ** 2 + (y / Y) ** 2)
    c.add(box, np.maximum((r - 1.02) * Y, np.abs(z) - 5.0) * .9, DARK, 0)
    at = lambda a, h, up: ((X + up) * np.cos(a), (Y + up) * np.sin(a), h)
    for i in range(4):
        for way in (-1, 1):
            a0 = np.pi / 4 + i * np.pi / 2
            f = np.linspace(0, 1, 15)
            over = .20 + .15 * np.cos(f * np.pi * 4 + (way > 0) * np.pi)
            path = [at(a0 + way * np.pi * .5 * g * 2.0, -4.5 + 8.2 * g, o) for g, o in zip(f, over)]
            # Each strand ends in a small curl at the top.
            a1 = a0 + way * np.pi
            path += [at(a1 + way * .10, 4.1, .32), at(a1 - way * .12, 4.75, .42), at(a1 - way * .42, 4.7, .40), at(a1 - way * .44, 4.2, .34)]
            c.limb(path, (.30, .33, .33, .33, .33, .32, .28, .16), GOLD, k=.015, n=90)
            c.limb([np.array(p) * [1.11, 1.13, 1] for p in path[:-3]], (.07, .09, .09, .07), GOLD, k=.05, n=80, cut=True)
    for h, big in ((-4.75, .34), (-4.15, .18)):
        ring = [at(a, h, .10) for a in np.linspace(-.2, np.pi + .2, 15)]
        c.limb(ring, (big, big), GOLD, k=.02, n=44)
    c.cut(box, z + 5.0, .02)
    c.cut(box, 5.0 - z, .02)
    return c


def beasts():
    """Two beast heads back to back. Their long beaks meet and leave a gap like a diamond."""
    c = Clay((-4.3, -.25, -8.4), (4.3, 2.5, .5), .042)
    box, (x, y, z) = c.everywhere()
    X, Y = GRIP
    r = np.sqrt((x / X) ** 2 + (y / Y) ** 2)
    c.add(box, np.maximum((r - 1.12) * Y, np.abs(z + .6) - .6) * .9, GOLD, 0)
    for h in (-.35, -1.1):
        c.limb([((X + .25) * np.cos(a), (Y + .22) * np.sin(a), h) for a in np.linspace(-.2, np.pi + .2, 15)], (.26, .26), GOLD, k=.02, n=44)
    for s in (-1, 1):
        # Neck, skull and the long beak.
        c.limb([(s * .85, 0, -1.0), (s * 1.65, 0, -2.1), (s * 2.05, 0, -3.2)], (1.15, 1.18, 1.02), GOLD, k=.12, flat=1.0)
        c.egg((s * 2.05, 0, -3.35), (1.18, 1.05, 1.18), GOLD, k=.20)
        c.limb([(s * 2.30, 0, -3.9), (s * 2.35, 0, -5.0), (s * 1.55, 0, -6.35), (s * .30, 0, -7.75)], (.82, .66, .46, .16), GOLD, k=.15, n=26)
        c.limb([(s * 1.75, .62, -4.2), (s * 1.85, .60, -5.0), (s * 1.25, .42, -6.1), (s * .35, .15, -7.2)], (.05, .07, .07, .03), GOLD, k=.05, n=20, cut=True)
        # Brow, eye, and a rolled crest behind the head.
        c.limb([(s * 1.15, .80, -2.55), (s * 1.95, 1.10, -2.75), (s * 2.75, .78, -3.5), (s * 2.95, .45, -4.3)], (.16, .27, .24, .08), GOLD, k=.05, n=24)
        c.egg((s * 2.0, 1.02, -3.42), (.40, .24, .40), GOLD, k=.02)
        c.egg((s * 2.0, 1.20, -3.42), (.20, .14, .20), DARK, k=0)
        t = np.linspace(0, 1, 16)
        rr = .78 * (1 - t) ** .8 + .10
        roll = [(s * (3.25 - q * np.cos(f)), .10 + .1 * g, -2.95 + q * np.sin(f)) for q, f, g in zip(rr, -.5 + t * 6.5, t)]
        c.limb([(s * 1.75, .1, -1.35), (s * 2.35, .1, -1.75)] + roll, (.36, .42, .36, .28, .20, .15), GOLD, k=.04, n=50)
        c.egg((s * 3.25, .22, -2.95), (.20, .34, .20), GOLD, k=.02)
        # Carved feathers on the neck and bands across the beak.
        for i in range(5):
            a = .25 + i * .30
            c.limb([(s * (.55 + .28 * i), .95 + .10 * np.sin(a * 2), -1.45 - .06 * i), (s * (.75 + .28 * i), 1.10, -1.95), (s * (1.05 + .22 * i), .95, -2.35)], (.03, .075, .03), GOLD, k=.05, n=10, cut=True)
        for p, l in (((2.36, -4.62), .72), ((2.26, -4.98), .67), ((1.05, -6.90), .36)):
            c.limb([(s * (p[0] + l * np.cos(a) * .95), l * np.sin(a), p[1] - .25 * np.cos(a) * .6) for a in np.linspace(-.3, np.pi + .3, 11)], (.09, .09), GOLD, k=.02, n=24)
        # A ball in the corner of the jaw.
        c.egg((s * 1.30, 0, -4.35), (.42, .48, .42), GOLD, k=.06)
    c.limb([(-.5, 0, -7.55), (0, 0, -7.95), (.5, 0, -7.55)], (.20, .30, .20), GOLD, k=.10)
    c.cut(box, .0 - z, .02)
    return c


def medal():
    """The gold medal. The head and the handle both carry it in different sizes."""
    c = Clay((-1.1, 1.0, -1.1), (1.1, 2.3, 1.1), .024)
    coin(c, 0, 0, 1.62, .78, .20)
    return c


if __name__ == "__main__":
    flat = lambda *at: (lambda x, y, z: any(abs(z - q) < .03 for q in at))
    run([("head", head, dict(faces=7000, side=2300, hidden=flat(-4.3))), ("weave", weave, dict(faces=2600, side=1000, hidden=flat(-5, 5))), ("beasts", beasts, dict(faces=2400, side=900, hidden=flat(0))), ("medal", medal, dict(faces=300, side=460, hidden=lambda x, y, z: y < 1.5))],
        os.path.join(HERE, "output"), ((.55, .56, .58), (.80, .50, .15), (.85, .65, .25), (.2, .05, .03), (.03, .02, .02)))
