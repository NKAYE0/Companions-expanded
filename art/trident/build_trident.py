"""Builds the model and textures for the trident. Run sculpt.py first, then: python build_trident.py [--quick]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE)]
from forge import Atlas, Canvas, blur, export, grid, join, paint_all, smooth  # noqa: E402
from scrolls import vine  # noqa: E402
from skin import Skin, piece  # noqa: E402

FILE = "ce_trident"
OUT = os.path.join(HERE, "output")
UV = {}
R = 1.50                                      # the shaft's radius
AROUND = 2 * np.pi * R
FOOT, TOP = 22.1, 179.0                       # where the shaft begins and ends, from the end of the foot
RINGS = (54.0, 137.0)
GOLD, OLD_GOLD = np.array([.88, .60, .20]), np.array([.30, .16, .045])
WHITE, BLACK, STEEL = np.array([.90, .89, .85]), np.array([.006, .006, .008]), np.array([.72, .74, .77])
STONES = {2: (np.array([.002, .11, .035]), np.array([.02, .75, .28])), 3: (np.array([.003, .018, .17]), np.array([.05, .26, .98]))}


def drawings():
    """Scrolls for the panels, and a second set for the gold tips. Across is x, down is z."""
    panel, tips = Canvas(30, 46, 62), Canvas(30, 46, 62)

    def on_panels(pen):
        for s in (-1, 1):
            m = lambda q: [(15 + s * a, b) for a, b in q]
            vine(pen, m([(3.6, 7.0), (6.6, 8.1), (8.9, 10.2), (9.75, 13.2), (9.85, 17.0), (9.85, 22.2)]), lambda f: np.interp(f, [0, .25, .45, .7, 1], [1.9, 2.2, 1.35, .8, .5]), .060)
            vine(pen, m([(2.2, 10.2), (5.0, 10.3), (7.2, 11.8), (8.6, 14.6)]), lambda f: np.interp(f, [0, .5, 1], [1.0, 1.2, .5]), .050)
            vine(pen, m([(.85, 11.2), (.75, 16), (.55, 20), (.45, 24)]), lambda f: np.interp(f, [0, .4, 1], [1.2, .8, .5]), .052)
    panel.height = panel.mask(on_panels)

    def on_tips(pen):
        for s in (-1, 1):
            m = lambda q: [(15 + s * a, b) for a, b in q]
            vine(pen, m([(1.15, 29.2), (.95, 33.0), (.35, 39.0)]), lambda f: 1.15 - .85 * f, .045)
            vine(pen, m([(10.5, 28.4), (11.3, 30.2), (12.5, 32.8)]), lambda f: .75 - .45 * f, .040)
        pen.stroke([(15, 28.6), (15, 41.5)], .05, .03)
    tips.height = tips.mask(on_tips)
    return panel, tips


def paint_sculpt(name):
    c = Skin(OUT, name)
    grain = .5 * c.noise(6) + .5 * c.noise(14)
    g = np.clip(.06 + .82 * c.open + .75 * c.proud + .06 * grain, 0, 1)
    gold = OLD_GOLD * .55 + (GOLD - OLD_GOLD * .55) * smooth(.15, .85, g)[..., None]
    c.paint(gold, rough=.20 + .16 * (1 - g), metal=1)
    if name == "head":
        panel, tips = drawings()
        white = c.read(panel, c.x + 15, c.z)
        carve = c.read(tips, c.x + 15, c.z)
        # Black enamel with raised white scrolls.
        k = c.kinds[..., 1]
        c.paint(BLACK * (1 + .3 * c.noise(3))[..., None], rough=.13, metal=.1, mask=k)
        c.paint(WHITE * (.55 + .45 * c.open)[..., None], rough=.24, metal=.15, mask=smooth(.3, .6, white) * smooth(.5, .9, k))
        c.carve(blur(white * k, 1), -.035)
        # Bright steel edges, gold cheeks with cut scrolls.
        e = blur(c.kinds[..., 5], 1)
        brushed = c.noise(30)
        c.paint(STEEL * (.95 + .04 * brushed)[..., None] * (.55 + .45 * c.open)[..., None], rough=.17 + .02 * brushed, metal=1, mask=e)
        cheek = carve * (1 - smooth(.1, .4, e)) * c.kinds[..., 0]
        c.carve(blur(cheek, 1), .025)
        c.paint(BLACK * 1.5 + OLD_GOLD * .12, rough=.4, metal=.5, mask=cheek * .92)
        # White enamel lies in the folds of the shell.
        r, a = np.hypot(c.x, c.z - 3), np.arctan2(c.x, c.z - 3)
        wave, far = np.cos(a / 1.28 * np.pi * 6.5), 9.0 - 1.5 * (a / 1.28) ** 2
        fold = smooth(-.15, -.35, wave + 1.1 * smooth(.66, .44, r / far)) * smooth(.965, .935, r / far) * (np.abs(a) < 1.2) * (c.y > .45) * c.kinds[..., 0]
        c.paint(WHITE * (.45 + .55 * c.open)[..., None], rough=.18, metal=.1, mask=blur(fold, 1))
    for kind, (deep, bright) in STONES.items():
        k = c.kinds[..., kind]
        spark = np.clip(.42 + .16 * c.noise(26) + .9 * (c.lean[..., 1] - c.lean[..., 0]), .04, 1)
        c.paint(deep + (bright - deep) * (spark ** 2)[..., None], rough=.045, metal=.35, mask=k)
    c.paint(WHITE * (.5 + .5 * c.open)[..., None], rough=.13, metal=.2, mask=c.kinds[..., 4])
    c.shade = np.clip(.12 + 1.02 * c.open, 0, 1)
    return c


def paint_shaft():
    """Twelve gold ribs with black enamel between them, and a row of small white petals in every groove."""
    c = Canvas(24.2, AROUND, 78, wrap=True)
    w = c.t / AROUND * 12
    d = np.abs(w % 1 - .5) * 2                 # 0 in the groove, 1 on the rib
    c.height += .085 * np.sqrt(np.clip(1 - ((1 - d) / .52) ** 2, 0, 1)) + .01 * smooth(.35, .30, d)
    rib = smooth(.42, .47, d)
    c.paint(BLACK * 1.2, rough=.14, metal=.1)
    u = ((c.s - .1) / 1.2 + .5 * (np.floor(w) % 2)) % 1 - .5
    far = np.abs(u) / .34
    petal = smooth(.04, -.04, d - .30 * np.sqrt(np.clip(1 - far ** 2, 0, 1)) * (1 - .55 * far)) * (far < 1)
    dot = smooth(.05, .03, np.hypot((np.abs(u) - .5) * 1.2, d * AROUND / 24))
    c.paint(WHITE, rough=.24, metal=.1, mask=np.maximum(petal, dot))
    c.height += .012 * blur(np.maximum(petal, dot), 1, True)
    peak = np.clip(.62 + (c.height - blur(c.height, .07 * c.scale, True)) * 16 + .07 * c.noise(1.2), 0, 1)
    c.paint(OLD_GOLD + (GOLD - OLD_GOLD) * peak[..., None], rough=.24 + .05 * c.noise(2, 20), metal=1, mask=rib)
    marks = c.scratches(70, 2.4, .0012, 0, .5)
    c.rough += .06 * marks
    c.cavities(.08, 1.4)
    return c


def paint_grip():
    """Black leather wound round the shaft, held by a gold wire."""
    c = Canvas(30.2, AROUND, 66, wrap=True)
    pitch = 2.0
    u = ((c.s - .1) / pitch - c.t / AROUND) % 1
    lap = smooth(0, .07, u) * (1 - .25 * u)
    leather = .5 * c.noise(7) + .5 * c.noise(16)
    c.height += .060 * lap + .010 * leather
    c.paint(np.array([.009, .0075, .007]) * (1 + .35 * leather + .4 * smooth(.12, .30, u) * smooth(1, .7, u))[..., None], rough=.48 + .07 * leather, metal=0)
    wire = np.clip(1 - ((u - .035) / .060) ** 2, 0, 1) + np.clip(1 - ((u - .965 - .035) / .060) ** 2, 0, 1)
    turn = .5 + .5 * np.cos(2 * np.pi * (c.t / AROUND * 46 + u * 9))
    c.height += .085 * np.sqrt(np.clip(wire, 0, 1)) * (1 + .18 * turn)
    c.paint(OLD_GOLD + (GOLD - OLD_GOLD) * (.45 + .55 * turn)[..., None], rough=.25, metal=1, mask=smooth(.05, .3, wire))
    c.cavities(.12, 1.5)
    return c


def length(name, low, high, tile, steps, sides=18):
    """A stretch of the shaft. The picture repeats every tile."""
    parts, n = [], max(1, int(round((high - low) / tile)))
    t = np.linspace(0, 2 * np.pi, sides + 1)
    for i in range(n):
        z = np.linspace(low + (high - low) * i / n, low + (high - low) * (i + 1) / n, steps)
        P = np.array([[(R * np.cos(a), R * np.sin(a), h) for a in t] for h in z])
        spots = np.array([UV[name](np.full(sides + 1, .1 + tile * k), t * R) for k in np.linspace(0, 1, steps)])
        parts.append(grid(P, spots, P * [0, 0, 1]))
    return parts


def handle():
    parts = [piece(OUT, "foot", UV["foot"], (0, 0, FOOT))]
    parts += [piece(OUT, "ring", UV["ring"], (0, 0, z)) for z in RINGS]
    parts += length("shaft", FOOT - .2, RINGS[0] - 1.9, 24, 2) + length("shaft", RINGS[1] + 1.9, TOP + .3, 24, 2) + length("grip", RINGS[0] + 1.9, RINGS[1] - 1.9, 30, 2)
    round_ = np.concatenate([np.full(len(p[0]), i < 3) for i, p in enumerate(parts)])
    P, uv, T = join(parts)
    return P - [0, 0, TOP / 2], uv, T, round_


def head():
    P, uv, T = join([piece(OUT, "head", UV["head"]), piece(OUT, "neck", UV["neck"])])
    return P, uv, T, np.ones(len(P), bool)


def main():
    done = paint_all([("head", paint_sculpt, "head"), ("shaft", paint_shaft), ("grip", paint_grip), ("neck", paint_sculpt, "neck"), ("foot", paint_sculpt, "foot"), ("ring", paint_sculpt, "ring")], 5)
    atlas = Atlas(4096, 3072)
    y = 8
    UV["head"] = atlas.place(done["head"], 8, y)
    x = 8 + done["head"].room + 12
    UV["neck"] = atlas.place(done["neck"], x, y)
    UV["foot"] = atlas.place(done["foot"], x + done["neck"].room + 12, y)
    y += max(done["neck"].room, done["foot"].room) + 12
    UV["ring"] = atlas.place(done["ring"], x, y)
    y = 8 + done["head"].room + 12
    UV["shaft"] = atlas.place(done["shaft"], 8, y)
    UV["grip"] = atlas.place(done["grip"], 8 + done["shaft"].room + 12, y)
    atlas.save(OUT, FILE)
    export(OUT, FILE, "The trident", {"handle": handle, "head": head}, {"handle": TOP / 2, "head": TOP + 17.1})
    print(f"length {TOP + 17.1 + 44.4:.1f}")


if __name__ == "__main__":
    main()
