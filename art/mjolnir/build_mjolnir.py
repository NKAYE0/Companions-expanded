"""Builds the model and textures for Mjolnir. Run sculpt.py first, then: python build_mjolnir.py [--quick]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE)]
from forge import Atlas, Canvas, blur, export, follow, grid, join, paint_all, smooth  # noqa: E402
from skin import Skin, piece  # noqa: E402

FILE = "ce_mjolnir"
OUT = os.path.join(HERE, "output")
UV = {}
GRIP = (1.95, 1.60)
AROUND = np.pi * (3 * sum(GRIP) - np.sqrt((3 * GRIP[0] + GRIP[1]) * (GRIP[0] + 3 * GRIP[1])))
POMMEL, WEAVE = 8.2, 13.1           # where the sculpted parts sit, from the end of the pommel
WOOD = (17.8, 39.2)                 # the bare handle
TOP = 39.0                          # where the head's collar begins
GOLD, OLD_GOLD = np.array([.86, .57, .17]), np.array([.24, .125, .035])
STEEL, INK = np.array([.56, .57, .585]), np.array([.010, .010, .012])


# ---------- the black staves on the head ----------

def staves(pen):
    """Branching lines, forks, diamonds and dots, the same on both sides. Across is x, down is z."""
    w = .135

    def both(draw):
        for s in (-1, 1):
            draw(lambda x, z: (12 + s * x, z + 1))

    def line(at, *q, k=1.0):
        pen.line([at(*p) for p in q], w * k)

    def dot(at, x, z, r=.15):
        pen.dot(*at(x, z), r)

    def diamond(at, x, z, r, hole=True):
        q = [(x - r, z), (x, z + r), (x + r, z), (x, z - r)]
        pen.polygon([at(*p) for p in q])
        if hole:
            pen.polygon([at(x + (a - x) * .48, z + (b - z) * .48) for a, b in q], 0)

    def curve(at, *q, k=1.0):
        pen.stroke([at(*p) for p in follow(q, 60)], w * k, w * k)

    def rung(at, x, z, half, a=0.0, ends=True, k=.9):
        d = np.array([np.cos(a), np.sin(a)]) * half
        line(at, (x - d[0], z - d[1]), (x + d[0], z + d[1]), k=k)
        if ends:
            n = np.array([-np.sin(a), np.cos(a)]) * .17
            for m in (-1, 1):
                line(at, (x + m * d[0] - n[0], z + m * d[1] - n[1]), (x + m * d[0] + n[0], z + m * d[1] + n[1]), k=k)

    def fork(at, x, z, a, size):
        """A trident at the end of a line that runs in direction a."""
        t, n = np.array([np.cos(a), np.sin(a)]) * size, np.array([-np.sin(a), np.cos(a)]) * size
        o = np.array([x, z])
        line(at, o, o + t)
        for m in (-1, 1):
            curve(at, o + t * .05, o + n * m * .42 + t * .12, o + n * m * .62 + t * .50, o + n * m * .58 + t * .92)

    def tree(at, x, low, high, rungs, up=.8, down=.6):
        line(at, (x, low), (x, high))
        fork(at, x, high - .1, np.pi / 2, up)
        fork(at, x, low + .1, -np.pi / 2, down)
        for z, half in rungs:
            rung(at, x, z, half)

    one = lambda x, z: (12 + x, z + 1)
    diamond(one, 0, 9.05, .52)
    line(one, (0, 9.5), (0, 11.2))
    fork(one, 0, 11.05, np.pi / 2, 1.05)
    rung(one, 0, 10.05, .42)
    rung(one, 0, 10.55, .62)
    line(one, (0, 7.9), (0, 8.55))
    line(one, (0, 4.75), (0, 3.0))
    rung(one, 0, 4.1, .55)
    rung(one, 0, 3.5, .36)
    fork(one, 0, 3.3, -np.pi / 2, .75)
    diamond(one, 0, 4.72, .24, False)

    def side(at):
        # From the middle diamond out along the top edge to the end of the head.
        line(at, (.45, 9.2), (1.75, 10.35))
        diamond(at, 2.05, 10.60, .42)
        line(at, (2.05, 10.95), (2.05, 11.35))
        rung(at, 2.05, 11.38, .30, ends=False)
        line(at, (2.42, 10.45), (4.2, 9.72), (6.2, 9.05), (8.25, 8.55))
        for x, z, l in ((3.1, 10.18, .34), (5.1, 9.42, .32), (7.1, 8.84, .30)):
            line(at, (x - .11, z - l), (x + .11, z + l * .8))
            dot(at, x + .14, z + l * .95, .11)
        diamond(at, 8.45, 8.30, .36)
        line(at, (8.45, 7.95), (8.45, 5.0))
        rung(at, 8.45, 7.2, .42)
        rung(at, 8.45, 6.5, .58)
        fork(at, 8.45, 5.1, -np.pi / 2, .80)
        # Two tall staves.
        tree(at, 5.75, 6.3, 8.15, ((7.0, .62), (7.55, .44)), .72, .55)
        tree(at, 7.15, 5.9, 7.75, ((6.6, .36), (7.2, .36)), .55, .50)
        # A branch that leaves the big medal and follows the arch.
        curve(at, (.42, 8.75), (1.45, 8.35), (2.1, 7.3), (2.25, 5.9), (1.95, 4.75))
        for x, z, a in ((1.72, 8.08, .9), (2.20, 6.9, .15), (2.20, 5.75, -.15)):
            d = np.array([np.cos(a), np.sin(a)])
            line(at, (x, z), (x + d[0] * .62, z + d[1] * .62))
            dot(at, x + d[0] * .70, z + d[1] * .70, .14)
        diamond(at, 1.88, 4.55, .22, False)
        curve(at, (2.30, 6.2), (3.1, 6.9), (4.0, 7.05), (4.9, 6.65), (5.5, 5.75))
        for x, z, a in ((3.05, 6.85, -1.1), (4.0, 7.05, -1.57), (4.85, 6.68, -2.1)):
            d = np.array([np.cos(a), np.sin(a)])
            line(at, (x, z), (x + d[0] * .55, z + d[1] * .55))
            rung(at, x + d[0] * .55, z + d[1] * .55, .22, a + np.pi / 2, False)
        curve(at, (6.0, 5.55), (6.9, 5.35), (7.7, 4.75), (8.1, 3.9))
        for x, z in ((6.6, 5.45), (7.45, 4.98), (7.98, 4.25)):
            dot(at, x + .32, z + .30, .12)
        dot(at, 8.15, 3.72, .17)
        for x, z in ((3.05, 9.3), (4.15, 9.25), (5.25, 8.75), (3.1, 7.7), (1.15, 11.1), (1.2, 9.25), (6.45, 8.45), (7.8, 8.15)):
            dot(at, x, z, .095)
    both(side)


def paint_sculpt(name):
    c = Skin(OUT, name)
    grain = .5 * c.noise(6) + .5 * c.noise(14)
    g = np.clip(.04 + .84 * c.open + .85 * (c.proud - .0) + .07 * grain, 0, 1)
    c.paint(OLD_GOLD * .5 + (GOLD - OLD_GOLD * .5) * smooth(.15, .85, g)[..., None], rough=.24 + .18 * (1 - g), metal=1)
    c.tint(np.where(c.kinds[..., 2:3] > .5, [1.02, 1.08, 1.25], 1.0))
    if name == "head":
        m = c.kinds[..., 0]
        face = smooth(3.86, 3.94, c.y) * smooth(4.3, 4.2, c.y) * m
        # Beaten and brushed steel, darker in the pits and bright on the worn edges.
        pits = np.clip(c.noise(9) * .6 + c.noise(4) * .5 + .4 * c.noise(40) - .55, 0, 1)
        cloud = .6 * c.noise(150) + .4 * c.noise(55)
        edge = smooth(.50, .80, c.proud + .10 * c.noise(12))
        tone = .78 + .13 * cloud + .05 * grain - .55 * pits
        c.paint(STEEL * np.clip(tone, .15, 1.2)[..., None], rough=.33 + .07 * cloud + .25 * pits, metal=1, mask=m)
        c.paint(STEEL * 1.35, rough=.22, metal=1, mask=m * edge * .85)
        c.tint(1 - (.55 * (1 - c.open) * m))
        c.carve(pits * m, .020)
        flat = Canvas(24, 16, 88)
        flat.height = flat.mask(staves)
        ink = c.read(flat, c.x + 12, c.z + 1) * face
        c.paint(INK, rough=.55, metal=.2, mask=smooth(.25, .65, ink))
        c.carve(blur(ink, 1), .045)
    c.paint(np.array([.020, .010, .008]) * (1 + .3 * grain)[..., None], rough=.5, metal=0, mask=c.kinds[..., 4])
    c.shade = np.clip(.12 + 1.02 * c.open, 0, 1)
    return c


def paint_wood():
    """Dark red wood, oiled and worn."""
    c = Canvas(WOOD[1] - WOOD[0] + .4, AROUND, 64, wrap=True)
    warp = c.t + .22 * c.noise(9, 1.4) + .07 * c.noise(3, .5)
    ring = .5 + .5 * np.sin(2 * np.pi * warp / (AROUND / 19))
    grain, cloud = c.noise(4, .05), c.clouds(4)
    c.height += .018 * ring + .008 * grain
    c.paint(np.array([.105, .020, .013]) * (1 + .32 * grain + .28 * cloud)[..., None], rough=.36 + .05 * grain, metal=0)
    c.paint([.030, .007, .006], rough=.5, mask=.60 * smooth(.45, .02, ring + .25 * grain))
    c.paint([.21, .050, .028], rough=.30, mask=.35 * smooth(.75, 1, ring) * smooth(0, .8, c.noise(4, .4)))
    c.scratches(40, 1.6, .006, 0, .8)
    c.cavities(.12, 1.2)
    return c


def paint_strap():
    """Brown leather with stitched edges."""
    c = Canvas(24, 1.5, 60)
    edge = np.minimum(c.t, 1.5 - c.t)
    rough = .5 * c.clouds(.8) + .5 * c.noise(.12)
    c.height = .07 * np.sqrt(np.clip(1 - ((c.t - .75) / .80) ** 2, 0, 1)) + .012 * rough
    c.paint(np.array([.060, .029, .018]) * (1 + .35 * c.clouds(3) + .15 * rough)[..., None], rough=.48, metal=0)
    c.paint([.16, .085, .050], rough=.42, mask=.55 * smooth(.24, .10, edge) * smooth(-.4, .5, c.noise(1.0, .3)))
    seam = np.exp(-((edge - .30) / .045) ** 2)
    c.height -= .025 * seam
    stitch = seam * smooth(.25, .5, .5 + .5 * np.cos(2 * np.pi * c.s / .34))
    c.paint([.35, .24, .13], rough=.6, mask=stitch * .9)
    c.height += .030 * stitch
    c.scratches(60, .9, .010)
    c.cavities(.12, 1.4)
    return c


# ---------- the handle ----------

def swell(z):
    """The handle is a little fuller in the middle."""
    return 1 + .05 * np.sin(np.pi * np.clip((z - WOOD[0]) / (WOOD[1] - WOOD[0]), 0, 1))


def ribbon(path, face, wide, thick, start=0.0):
    """A flat strap along a path. face is the way it looks at each point."""
    p, f = np.asarray(path, float), np.asarray(face, float)
    f = f / np.linalg.norm(f, axis=1, keepdims=True)
    d = np.gradient(p, axis=0)
    side = np.cross(d, f)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    along = start + np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    P = np.stack([p - side * wide / 2 - f * .08, p - side * wide * .46 + f * thick, p + side * wide * .46 + f * thick, p + side * wide / 2 - f * .08])
    t = np.array([.02, .10, 1.40, 1.48])[:, None]
    far = along[-1]
    return grid(P, UV["strap"](.2 + along[None] * min(1, 23.4 / far), t), p[None] - f[None])


def handle():
    X, Y = GRIP
    parts = [piece(OUT, "beasts", UV["beasts"], (0, 0, POMMEL)), piece(OUT, "weave", UV["weave"], (0, 0, WEAVE))]
    z = np.linspace(*WOOD, 7)
    a = np.linspace(0, 2 * np.pi, 21)
    P = np.array([[(X * swell(h) * np.cos(t), Y * swell(h) * np.sin(t), h) for t in a] for h in z])
    parts.append(grid(P, np.array([UV["wood"](h - WOOD[0] + .2, a / (2 * np.pi) * AROUND) for h in z]), P * [0, 0, 1]))
    # Two straps wound opposite ways, so they cross over the front and the back.
    k = np.linspace(0, 1, 4 * 13 + 1)
    for way, lift in ((1, .05), (-1, .18)):
        t = way * 2 * np.pi * 3.5 * k + np.pi / 2
        h = WOOD[0] + .9 + (TOP - WOOD[0] - 1.9) * k
        r = swell(h)
        path = np.stack([(X * r + lift) * np.cos(t), (Y * r + lift) * np.sin(t), h], 1)
        parts.append(ribbon(path, np.stack([np.cos(t) / X, np.sin(t) / Y, 0 * t], 1), 1.0, .13))
    for h in (WOOD[0] + .75, TOP - .75):
        t = np.linspace(0, 2 * np.pi, 19)
        path = np.stack([(X + .22) * np.cos(t), (Y + .22) * np.sin(t), np.full(19, h)], 1)
        parts.append(ribbon(path, np.stack([np.cos(t) / X, np.sin(t) / Y, 0 * t], 1), 1.1, .14))
    # Medals in the openings between the straps.
    step = (TOP - WOOD[0] - 1.9) / 7
    for i in (6, 5, 4):
        h = WOOD[0] + .9 + step * (i + .5)
        parts.append(piece(OUT, "medal", UV["medal"], (0, 0, h)))
    P, uv, T = join(parts)
    n = len(parts[0][0]) + len(parts[1][0])
    round_ = np.zeros(len(P), bool)
    round_[:n] = True
    return P - [0, 0, TOP / 2], uv, T, round_


def head():
    parts = [piece(OUT, "head", UV["head"])]
    for x, z, r in ((0, 6.35, 1.28), (4.15, 8.35, .70), (-4.15, 8.35, .70)):
        P, uv, T = piece(OUT, "medal", UV["medal"])
        k = r / .78
        y = np.sign(P[:, 1]) * ((np.abs(P[:, 1]) - 1.62) * k + 4.06)
        parts.append((np.stack([P[:, 0] * k + x, y, P[:, 2] * k + z], 1), uv, T))
    P, uv, T = join(parts)
    return P, uv, T, np.ones(len(P), bool)


def main():
    done = paint_all([("head", paint_sculpt, "head"), ("weave", paint_sculpt, "weave"), ("beasts", paint_sculpt, "beasts"), ("medal", paint_sculpt, "medal"), ("wood", paint_wood), ("strap", paint_strap)], 5)
    atlas = Atlas(4096, 3072)
    UV["head"] = atlas.place(done["head"], 8, 8)
    x = 8 + done["head"].room + 12
    UV["weave"] = atlas.place(done["weave"], x, 8)
    y = 8 + done["weave"].room + 12
    UV["beasts"] = atlas.place(done["beasts"], x, y)
    UV["wood"] = atlas.place(done["wood"], 8, 20 + done["head"].room)
    UV["medal"] = atlas.place(done["medal"], x + done["beasts"].room + 12, y)
    UV["strap"] = atlas.place(done["strap"], 24 + done["wood"].room, 20 + done["head"].room)
    atlas.save(OUT, FILE)
    export(OUT, FILE, "Mjolnir", {"handle": handle, "head": head}, {"handle": TOP / 2, "head": TOP + 4.3})
    print(f"length {TOP + 4.3 + 13.6:.1f}")


if __name__ == "__main__":
    main()
