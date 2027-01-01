"""Sculpts the trident's head, its neck, a collar for the shaft and the foot. Run: blender -b --python sculpt.py -- [--look folder] [--only head|neck|ring|foot]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from clay import Clay, curve, run, soft  # noqa: E402

GOLD, PANEL, GREEN, BLUE, PEARL, EDGE = range(6)
NECK = 1.55                 # the shaft's radius where the parts meet

# One side of the outline, from the foot of the outer prong to its tip, round the gap and up the middle prong.
OUTER = curve([(0, 3.5), (4.6, 4.6), (8.0, 6.3), (10.2, 9.4), (10.9, 13.6), (10.7, 18.5), (10.8, 23.0), (11.8, 28.0), (14.2, 35.5)], 90)
BARB = np.array([(11.5, 32.4), (9.6, 29.2), (7.7, 25.2), (9.3, 26.2), (9.6, 24.8)])
GAP = curve([(9.5, 24.0), (9.0, 19.0), (8.2, 15.2), (6.6, 12.5), (4.8, 11.6), (3.3, 12.9), (2.35, 16.5), (1.75, 22.0), (1.45, 28.6)], 80)
ARROW = np.array([(4.3, 27.2), (3.7, 30.6), (1.9, 37.2), (0, 44.5)])
SIDE = np.concatenate([OUTER[1:], BARB, GAP, ARROW[:-1]])
OUTLINE = np.concatenate([SIDE, [[0, 44.5]], SIDE[::-1] * [-1, 1], [[0, 3.5]]])


def inside(x, z, points):
    """How deep each spot lies inside an outline. Below zero is outside."""
    x, z = x.astype(np.float32), z.astype(np.float32)
    best, odd = np.full(x.shape, 1e9, np.float32), np.zeros(x.shape, bool)
    for (ax, az), (bx, bz) in zip(points, np.roll(points, -1, 0)):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-9), 0, 1)
        best = np.minimum(best, (x - ax - t * dx) ** 2 + (z - az - t * dz) ** 2)
        if az != bz:
            odd ^= ((az > z) != (bz > z)) & (x < dx * (z - az) / (bz - az) + ax)
    return np.sqrt(best) * np.where(odd, 1, -1)


def gem(c, x, z, y, r, colour, long=1.0, pearls=0):
    """A stone in a gold cup, if wanted with a ring of pearls."""
    box, (X, Y, Z) = c.part((x - r * 2.4, -.2, z - r * 2.4 * long), (x + r * 2.4, y + r * 1.6, z + r * 2.4 * long))
    d = np.sqrt((X - x) ** 2 + ((Z - z) / long) ** 2)
    c.add(box, np.maximum(d - r * 1.28, np.abs(Y - y * .5) - y * .5 - .10), GOLD, .08)
    c.add(box, np.sqrt((d - r * 1.14) ** 2 + (Y - y - .12) ** 2) - r * .17, GOLD, .02)
    # Flat cut faces on a domed stone.
    a = np.arctan2((Z - z) / long, X - x)
    cut = np.maximum.reduce([(d * np.cos((a + o) % (np.pi / 4) - np.pi / 8)) * np.cos(t) + (Y - y) * np.sin(t) - r * s for t, s, o in ((.55, .99, 0), (1.05, .74, np.pi / 8))])
    c.add(box, np.maximum.reduce([cut, Y - y - r * .52, y - .1 - Y, d - r * 1.02]), colour, 0)
    for i in range(pearls):
        t = 2 * np.pi * i / pearls
        c.egg((x + r * 1.62 * np.cos(t), y + .06, z + r * 1.62 * long * np.sin(t)), (r * .24,) * 3, PEARL, k=.01)


def head():
    c = Clay((-14.8, -.25, -1.2), (14.8, 2.9, 45.0), .066)
    box, (x, y, z) = c.everywhere()
    flatx, flatz = x[:, 0], z[:, 0]
    deep = inside(flatx, flatz, OUTLINE)[:, None]
    ax = np.abs(x)
    # The prongs: a gold frame round a sunken panel, and sharp tips with a middle ridge.
    frame = .20 + .48 * np.sqrt(np.clip(1 - np.clip(1 - deep / .36, 0, 1) ** 2, 0, 1)) - .10 * soft(.30, .44, deep) * soft(.74, .58, deep)
    frame = np.where(deep > .76, .44, frame)
    blade = np.minimum(.05 + .58 * np.maximum(deep, 0), 1.0)
    tip = np.maximum(soft(23.6, 25.6, z) * (ax > 5), soft(26.2, 27.9, z) * (ax <= 5))
    stand = frame * (1 - tip) + blade * tip
    c.add(box, np.maximum(np.minimum(np.abs(y) - stand, 1.2) * .8, -deep), GOLD, 0)
    c.kind[(np.broadcast_to((deep > .62) & (tip < .1), c.f.shape)) & (np.abs(c.f) < .3)] = PANEL
    c.kind[np.broadcast_to((deep < .55) & (tip > .6), c.f.shape) & (np.abs(c.f) < .3)] = EDGE
    # A leaf clasps the foot of every tip.
    c.egg((0, 0, 26.4), (1.9, .95, 2.6), GOLD, k=.2)
    for s in (-1, 1):
        c.egg((s * 10.3, 0, 24.6), (1.0, .70, 2.0), GOLD, k=.2)
    for s in (-1, 1):
        for p, q in (((9.9, 22.6), (11.35, 27.4)), ((9.9, 22.4), (9.1, 25.6))):
            c.limb([(s * p[0], .50, p[1]), (s * (p[0] + q[0]) / 2, .86, (p[1] + q[1]) / 2), (s * q[0], .62, q[1])], (.42, .44, .05), GOLD, k=.16, flat=.60, axis=(0, 1, 0), n=16)
    for dx in (-1.7, 0, 1.7):
        c.limb([(dx * .35, .5, 24.9), (dx * .9, .95, 27.2), (dx * 1.05, .85, 29.6 + (dx == 0) * 2.2)], (.55, .52, .05), GOLD, k=.16, flat=.60, axis=(0, 1, 0), n=16)
    for cx, cz, l in ((0, 24.7, 1.95), (10.25, 22.3, 1.35), (-10.25, 22.3, 1.35)):
        for w in (-.34, 0, .34):
            c.limb([(cx - l, .30, cz + w), (cx - l * .5, .70, cz + w), (cx + l * .5, .70, cz + w), (cx + l, .30, cz + w)], (.22, .22), GOLD, k=.02, n=16)
    # Stones on the prongs.
    for s in (-1, 1):
        gem(c, s * 8.55, 9.6, .52, .78, GREEN, pearls=12)
        gem(c, s * 9.55, 13.1, .50, .56, BLUE)
        gem(c, s * 9.90, 16.1, .48, .44, GREEN)
        gem(c, s * 6.1, 8.9, .52, .50, BLUE)
        gem(c, s * 9.95, 18.7, .46, .34, BLUE)
    gem(c, 0, 15.0, .50, .62, GREEN)
    gem(c, 0, 18.3, .48, .48, BLUE)
    gem(c, 0, 21.2, .46, .36, GREEN)
    # The shell.
    hx, hz = 0.0, 3.0
    r, a = np.hypot(x - hx, z - hz), np.arctan2(x - hx, z - hz)
    ribs = 13
    wide = 1.28
    wave = np.cos(a / wide * np.pi * ribs / 2)
    far = (9.0 - 1.5 * (a / wide) ** 2 + .34 * wave)
    f = np.clip(r / far, 0, 1.2)
    dome = .55 + 1.35 * np.clip(1 - (f * 1.02 - .30) ** 2 / .55, 0, 1) ** .6
    fold = .30 * wave * soft(.10, .5, f) + .045 * np.cos(f * 42) * soft(.35, .7, f)
    fan = np.maximum.reduce([(np.abs(y) - dome - fold) * .55, (r - far) * .8, (np.abs(a) - wide) * np.maximum(r, .5) * .8])
    c.add(box, fan, GOLD, .05)
    # Scrolls on both shoulders, and leaves folded over the foot of the shell.
    for s in (-1, 1):
        turn = np.linspace(0, 1, 40)
        ang, rad = -1.9 + turn * 9.2, 1.95 * (1 - turn) ** .8 + .16
        roll = [(s * (5.1 + q * np.sin(t)), .55 + .5 * k, 3.3 + q * np.cos(t)) for t, q, k in zip(ang, rad, turn)]
        c.limb([(s * .8, .9, .9), (s * 2.0, .95, 1.1), (s * 3.3, .75, 1.3)] + roll[2:], (.62, .60, .52, .42, .30), GOLD, k=.05, n=70)
        c.limb([(s * .8, 1.25, 1.0), (s * 2.0, 1.28, 1.2), (s * 3.3, 1.02, 1.42)] + [(p[0], p[1] + .36, p[2]) for p in roll[2:22]], (.13, .13, .09), GOLD, k=.03, n=50)
        for l, t, at in ((6.0, .78, .4), (5.2, .36, .2), (4.4, 1.15, .7)):
            d = np.array([s * np.sin(t), 0, np.cos(t)])
            o = np.array([s * at, 1.05, 1.0])
            mid = o + d * l * .5 + [0, 1.05, 0]
            end = o + d * l + [s * .3, .62, 0]
            c.limb([o, mid, end], (.55, .85, .70, .04), GOLD, k=.05, flat=.38, axis=(0, 1, 0), n=24)
            c.limb([o + [0, .36, 0], mid + [0, .36, 0], end + [0, .12, 0]], (.10, .09, .02), GOLD, k=.04, n=20)
            n = np.cross(d, [0, 1, 0])
            for q in np.linspace(.25, .85, 6):
                p = curve([o, mid, end], 50)[int(q * 49)] + [0, .30, 0]
                for w in (-1, 1):
                    c.limb([p, p + d * .38 + n * w * .52 * np.sin(np.pi * q) - [0, .12, 0]], (.055, .03), GOLD, k=.05, n=3, cut=True)
    gem(c, 0, 3.6, 2.05, 1.12, BLUE, long=1.3, pearls=16)
    # The socket, cut flat where the neck begins.
    rr = np.hypot(x, y)
    body = np.interp(z, [-1.2, 0, 1.5, 3, 5], [1.9, 1.9, 1.75, 1.4, .6])
    c.add(box, np.maximum(rr - body, z - 4.5) * .9, GOLD, .25)
    c.add(box, np.sqrt((rr - 1.95) ** 2 + (z - .35) ** 2) - .34, GOLD, .03)
    c.cut(box, z, .02)
    return c


def neck():
    """Everything between the shaft and the head: a round bulb and two collars wound with gold cord."""
    c = Clay((-2.9, -.25, -17.5), (2.9, 2.9, .3), .045)
    box, (x, y, z) = c.everywhere()
    r, a = np.hypot(x, y), np.arctan2(y, x)
    out = np.interp(z, [-17.5, -12.2, -11.9, -9.6, -8.2, -7.4, -5.2, -4.8, -4.2, -2.7, -1.2, -.7, .3], [NECK + .08, NECK + .08, 1.45, 1.45, 1.55, 1.62, 1.62, 1.5, 1.72, 2.20, 1.72, 1.9, 1.9])
    c.add(box, np.maximum(r - out, np.abs(z + 8.6) - 8.6) * .8, GOLD, 0)
    # Cords.
    for low, high, big in ((-16.2, -13.2, .30), (-7.6, -4.9, .25)):
        n = int(round((high - low) / (big * 1.8)))
        for i in range(n):
            at = low + (i + .5) * (high - low) / n
            base = float(np.interp(at, [-17.5, -12.2, -7.4, -5.2], [NECK + .1, NECK + .1, 1.62, 1.62])) + big * .7
            swirl = .05 * np.cos(a * 22 + (z - at) * 9)
            c.add(box, np.sqrt((r - base) ** 2 + (z - at - .04 * np.sin(a * 2 + i)) ** 2) - big - swirl, GOLD, .01)
    for at, big in ((-16.75, .27), (-12.7, .30), (-8.2, .24), (-4.45, .26), (-.55, .32)):
        base = float(np.interp(at, [-17.5, -12.2, -8.2, -4.4, -.6], [NECK + .1, NECK + .1, 1.55, 1.68, 1.92]))
        c.add(box, np.sqrt((r - base) ** 2 + (z - at) ** 2) - big, GOLD, .02)
    # Pearls in the waist, and ribs on the bulb.
    for i in range(0, 9):
        t = np.pi * i / 8
        c.egg((1.55 * np.cos(t), 1.55 * np.sin(t), -11.9 + .5), (.24, .24, .24), PEARL, k=.01)
    for i in range(0, 5):
        t = np.pi * i / 4
        p, n = np.array([1.50 * np.cos(t), 1.50 * np.sin(t), -9.95]), np.array([np.cos(t), np.sin(t), 0])
        c.egg(p, (.52, .52, .72), GOLD, k=.02)
        c.egg(p + n * .30, (.38, .38, .52), GREEN if i % 2 else BLUE, k=0)
    groove = np.cos(a * 16) * soft(-4.1, -3.4, z) * soft(-1.1, -1.8, z)
    c.f -= (.075 * groove * soft(.35, .1, np.abs(c.f))).astype(np.float32)
    c.cut(box, -z, .02)
    c.cut(box, z + 17.1, .02)
    return c


def ring():
    """A collar for the shaft: stones and pearls between two cords."""
    c = Clay((-2.7, -.25, -2.6), (2.7, 2.7, 2.6), .042)
    box, (x, y, z) = c.everywhere()
    r, a = np.hypot(x, y), np.arctan2(y, x)
    c.add(box, np.maximum(r - NECK - .22, np.abs(z) - 2.1) * .9, GOLD, 0)
    for at in (-1.85, -1.35, 1.35, 1.85):
        c.add(box, np.sqrt((r - NECK - .24) ** 2 + (z - at) ** 2) - .25 - .045 * np.cos(a * 20 + np.sign(at) * z * 10), GOLD, .01)
    for i in range(0, 7):
        t = np.pi * i / 6
        p, n = np.array([(NECK + .2) * np.cos(t), (NECK + .2) * np.sin(t), 0]), np.array([np.cos(t), np.sin(t), 0])
        c.egg(p, (.50, .50, .78), GOLD, k=.02)
        c.egg(p + n * .28, (.36, .36, .58), GREEN if i % 2 else BLUE, k=0)
        t += np.pi / 12
        for s in (-.55, .55):
            c.egg(((NECK + .24) * np.cos(t), (NECK + .24) * np.sin(t), s), (.19, .19, .19), PEARL, k=.01)
    return c


def foot():
    """The long tapering foot with its leaves and the small ring at the end."""
    c = Clay((-2.9, -.25, -22.5), (2.9, 2.9, .4), .05)
    box, (x, y, z) = c.everywhere()
    r, a = np.hypot(x, y), np.arctan2(y, x)
    out = np.interp(z, [-22.5, -19.2, -16, -5, -2.4, -1.2, 0], [.34, .36, .58, 1.55, 2.0, 1.75, 1.75])
    c.add(box, np.maximum(r - out, np.maximum(z, -19.6 - z)) * .8, GOLD, 0)
    facet = np.abs((a / (np.pi / 4)) % 1 - .5) * 2
    c.f += (.10 * facet * soft(-18, -14, z) * soft(-3.5, -6, z) * soft(.4, .1, np.abs(c.f))).astype(np.float32)
    for at, big, base in ((-.45, .34, 1.72), (-1.05, .22, 1.78), (-18.9, .24, .36), (-15.6, .17, .62)):
        c.add(box, np.sqrt((r - base) ** 2 + (z - at) ** 2) - big, GOLD, .02)
    # Two rows of leaves point down the cone.
    for row, (long, lift, n) in enumerate(((8.2, .16, 8), (5.2, .34, 8))):
        for i in range(n):
            t = 2 * np.pi * (i + .5 * row) / n
            if np.sin(t) < -.3:
                continue
            at = lambda f, up: (np.cos(t) * (np.interp(-1.4 - f * long, [-16, -5, -2.4, -1.2], [.58, 1.55, 2.0, 1.75]) + up), np.sin(t) * (np.interp(-1.4 - f * long, [-16, -5, -2.4, -1.2], [.58, 1.55, 2.0, 1.75]) + up), -1.4 - f * long)
            n_ = (np.cos(t), np.sin(t), 0)
            c.limb([at(0, lift * .6), at(.35, lift), at(.75, lift + .05), at(1, lift + .22)], (.50, .74, .46, .03), GOLD, k=.03, flat=.32, axis=n_, n=18)
            c.limb([at(.05, lift + .24), at(.4, lift + .26), at(.9, lift + .18)], (.085, .075, .02), GOLD, k=.04, n=14)
    for i in range(0, 9):
        t = np.pi * i / 8
        c.egg((1.95 * np.cos(t), 1.95 * np.sin(t), -1.75), (.25, .25, .25), PEARL, k=.01)
    # The ring.
    d = np.hypot(x, z + 20.9)
    c.add(box, np.sqrt((d - .92) ** 2 + y ** 2) - .30, GOLD, .08)
    return c


if __name__ == "__main__":
    flat = lambda *at: (lambda x, y, z: any(abs(z - q) < .03 for q in at))
    run([("head", head, dict(faces=8000, side=2300, hidden=flat(0))), ("neck", neck, dict(faces=1500, side=860, hidden=flat(0, -17.1))),
         ("ring", ring, dict(faces=700, side=460, hidden=flat(-2.1, 2.1))), ("foot", foot, dict(faces=1500, side=800, hidden=flat(0)))],
        os.path.join(HERE, "output"), ((.80, .50, .15), (.03, .03, .035), (.01, .35, .12), (.02, .09, .55), (.9, .9, .88), (.8, .8, .82)))
