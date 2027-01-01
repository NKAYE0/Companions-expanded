"""Sculpts the dragon head and the clawed pommel, then makes light copies with their fine detail kept in pictures.
Run: blender -b --python sculpt.py -- [--look folder] [--only head|claw]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from clay import Clay, run  # noqa: E402
from patterns import scales, soft  # noqa: E402

HIDE, GOLD, TOOTH, EYE, DARK, ORB = range(6)
SHEATH = (2.42, 1.64)      # the room left for the scabbard between the jaws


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


if __name__ == "__main__":
    run([("head", head, dict(faces=3300, side=2000, hidden=lambda x, y, z: abs(z - BACK) < .03)), ("claw", claw, dict(faces=900, side=640, hidden=lambda x, y, z: abs(z - .62) < .03))],
        os.path.join(HERE, "output"))
