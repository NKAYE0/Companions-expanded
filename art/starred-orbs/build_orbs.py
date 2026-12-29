"""Builds the seven starred orbs and their shared textures. Run: python build_orbs.py

Each orb is a glass ball with its stars on two opposite sides, tilted up to face the player in the inventory."""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from forge import export, smooth  # noqa: E402

OUT = os.path.join(HERE, "output")
RADIUS = 6.0                        # centimetres
CELL = 1024                         # picture size of one orb
COLS, ROWS = 4, 2
# The stars face two ways: at the big inventory preview, and at the camera that takes the small icon.
PREVIEW, ICON = np.radians(225), np.radians(76)
TILT = np.radians(23)
REACH = np.sin(np.radians(122) / 2)  # how far round the ball one picture goes
FILL = .97

# Star middles as seen from the front, in ball widths from the middle: right, then up. Taken from NK's picture.
STARS = {
    1: [(0, 0)],
    2: [(-.26, -.19), (.26, .19)],
    3: [(0, .27), (-.29, -.19), (.29, -.19)],
    4: [(-.26, .25), (.26, .25), (-.26, -.25), (.26, -.25)],
    5: [(0, .43), (-.29, .06), (.29, .06), (-.29, -.41), (.29, -.41)],
    6: [(-.31, .40), (.31, .40), (-.50, -.08), (0, .04), (.50, -.08), (0, -.50)],
    7: [(-.27, .41), (.27, .41), (-.54, 0), (0, 0), (.54, 0), (-.27, -.41), (.27, -.41)]}
SIZE = {1: .20, 2: .19, 3: .19, 4: .175, 5: .17, 6: .16, 7: .165}


def facing(way):
    """The directions towards the viewer, to their right and up, for stars that face the given way."""
    front = np.array([np.cos(way) * np.cos(TILT), np.sin(way) * np.cos(TILT), np.sin(TILT)])
    right = np.array([-np.sin(way), np.cos(way), 0])
    return front, right, np.cross(front, right)


def ball(number):
    """One orb: two halves that share a picture. They meet half way between the two star sides."""
    n = 32
    tilt = np.linspace(-np.pi / 2, np.pi / 2, n + 1)
    near = (PREVIEW - ICON) / 2
    cell = np.array([(number - 1) % COLS, (number - 1) // COLS])
    P, UV, T, base = [], [], [], 0
    for way, low in ((PREVIEW, -near), (ICON, near - np.pi)):
        front, right, above = facing(way)
        for e in tilt:
            for turn in np.linspace(low, low + np.pi, n + 1) + way:
                d = np.array([np.cos(turn) * np.cos(e), np.sin(turn) * np.cos(e), np.sin(e)])
                away = np.sqrt(max(0, (1 - d @ front) / 2)) / REACH
                x, y = d @ right, d @ above
                r = max(np.hypot(x, y), 1e-9)
                UV.append((cell + np.array([x / r * away, -y / r * away]) * FILL * .5 + .5 * np.ones(2)) / [COLS, ROWS])
                P.append(d * RADIUS)
        for j in range(n):
            for i in range(n):
                a = base + j * (n + 1) + i
                b, c, e = a + 1, a + n + 1, a + n + 2
                if j > 0:
                    T.append((a, b, e))
                if j < n - 1:
                    T.append((a, e, c))
        base = len(P)
    return np.array(P), np.array(UV), np.array(T)


def mix(a, b, t):
    return a + (np.asarray(b) - a) * t[..., None]


def colour(hexa):
    return (np.array([int(hexa[i:i + 2], 16) for i in (0, 2, 4)]) / 255) ** 2.2


def star(x, y, size):
    """Distance inside a five pointed star, and how lit each of its folded faces is."""
    a = np.arctan2(x, y)
    r = np.hypot(x, y)
    step = 2 * np.pi / 5
    arm = np.round(a / step)
    b = a - arm * step
    px, py = r * np.sin(np.abs(b)), r * np.cos(b)
    tip, dip = np.array([0, size]), .40 * size * np.array([np.sin(np.pi / 5), np.cos(np.pi / 5)])
    edge = dip - tip
    out = np.array([-edge[1], edge[0]]) / np.hypot(*edge)
    if out @ -tip > 0:
        out = -out
    inside = -((px - tip[0]) * out[0] + (py - tip[1]) * out[1])
    way = arm * step + np.sign(b) * np.pi / 5 * 1.3
    lit = .5 + .5 * np.cos(way + .75)     # light from the upper left
    ridge = np.minimum(px, np.abs(px * np.cos(np.pi / 5) - py * np.sin(np.pi / 5)))
    return inside, lit, ridge


def paint(number, scale=2):
    """The picture for one orb, drawn double size and shrunk so the edges are clean."""
    n = CELL * scale
    g = ((np.arange(n) + .5) / n * 2 - 1) / FILL
    u, v = np.meshgrid(g, -g)
    away = np.minimum(np.hypot(u, v) * REACH, 1)
    half = np.arcsin(away)
    r = np.maximum(np.hypot(u, v), 1e-9)
    x, y, z = np.sin(2 * half) * u / r, np.sin(2 * half) * v / r, np.cos(2 * half)
    # Everything in the glass is the same to the left and right, so the two halves meet without a line.
    up = z * np.sin(TILT) + y * np.cos(TILT)
    ahead = z * np.cos(TILT) - y * np.sin(TILT)
    side = np.abs(x)
    cloud = np.sin(3.4 * ahead + 2.6 * up + .8) * np.sin(3.9 * side * side - 2.9 * up + .3) + .5 * np.sin(4.6 * ahead - 3.7 * up + 5 * side * side)
    base = np.zeros(z.shape + (3,)) + colour("FF7403")
    base = mix(base, colour("FF951A"), smooth(.30, -.75, up) * .7)
    base = mix(base, colour("F0430A"), smooth(.30, 1.0, up) * .85)
    base = mix(base, colour("FFAE2B"), smooth(.2, 1.3, cloud) * .32)
    base = mix(base, colour("FF9F1E"), smooth(1.0, .1, 2 * half) * .5)
    # A crescent of gold low in the glass, like light caught inside it.
    base = mix(base, colour("FFD257"), smooth(.10, 0, np.abs(np.hypot(x, y - .06) - .80)) * smooth(-.25, -.70, y) * (z > 0) * .55)
    for sx, sy in STARS[number]:
        inside, lit, ridge = star(x - sx, y - sy, SIZE[number])
        inside = np.where(z > 0, inside, -1)
        # A soft warm shadow makes the star look sunk in the glass.
        base = mix(base, colour("E2570C"), smooth(-.02, 0, inside) * .45)
        red = mix(np.zeros(base.shape) + colour("A80D0A"), colour("F5301C"), smooth(.05, .95, lit))
        red = mix(red, colour("FF6A3C"), smooth(.006, 0, ridge) * .35)
        red = mix(red, colour("7E0806"), smooth(.012, 0, inside) * .55)
        base = mix(base, red, smooth(-.0025, .0025, inside))
    base = base.reshape(CELL, scale, CELL, scale, 3).mean((1, 3))
    return (np.clip(base, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = np.zeros((CELL * ROWS, CELL * COLS, 3), np.uint8) + np.array([255, 138, 18], np.uint8)
    with ProcessPoolExecutor(3) as pool:
        pictures = pool.map(paint, STARS, [1 if "--quick" in sys.argv else 2] * len(STARS))
    for number, picture in zip(STARS, pictures):
        i, j = (number - 1) % COLS, (number - 1) // COLS
        sheet[j * CELL:(j + 1) * CELL, i * CELL:(i + 1) * CELL] = picture
    Image.fromarray(sheet).save(os.path.join(OUT, "ce_star_orb_colour.png"))
    small = (CELL // 4 * ROWS, CELL // 4 * COLS, 1)
    Image.fromarray(np.tile(np.array([128, 128, 255], np.uint8), small)).save(os.path.join(OUT, "ce_star_orb_normal.png"))
    # No metal, very shiny, no dark corners.
    Image.fromarray(np.tile(np.array([0, 235, 255], np.uint8), small)).save(os.path.join(OUT, "ce_star_orb_surface.png"))
    # The viewer shows the orbs in two rows. The game gets them one by one.
    pieces = {str(k): (lambda k=k: ball(k)) for k in STARS}
    export(OUT, "ce_star_orb", "The seven starred orbs", pieces, {k: 0 for k in pieces})
    path = os.path.join(OUT, "ce_star_orb.json")
    with open(path) as f:
        view = json.load(f)
    a = -np.pi / 2 - PREVIEW
    turn = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
    for k, part in enumerate(view):
        place = [k * 14 - 21, 0, 7] if k < 4 else [(k - 4) * 14 - 14, 0, -7]
        part["p"] = np.round(np.array(part["p"]).reshape(-1, 3) @ turn + place, 4).ravel().tolist()
        part["n"] = np.round(np.array(part["n"]).reshape(-1, 3) @ turn, 4).ravel().tolist()
    with open(path, "w") as f:
        json.dump(view, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
