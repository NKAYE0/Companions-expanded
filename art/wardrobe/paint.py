"""Paints the pictures for the clothes. Sizes are in metres, s runs across an area and t runs down it."""
import json  # noqa: F401
import os
import numpy as np
from PIL import Image, ImageDraw
from layout import curve, smooth  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = 2 * np.pi


def rgb(r, g, b):
    """Screen colour (0 to 255) to paint colour."""
    return (np.array([r, g, b]) / 255.0) ** 2.2


def soften(a, r, wrap=False):
    """Blurs a picture by about r dots."""
    r = max(1, int(round(r)))
    for _ in range(2):
        for ax in (0, 1):
            pad = [(0, 0)] * a.ndim
            pad[ax] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, mode="wrap" if wrap and ax == 1 else "edge"), ax)
            n = c.shape[ax]
            a = (np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)
    return a


def line(d, wide):
    """1 on a line and 0 away from it."""
    return smooth(wide, wide * .35, np.abs(d))


def tri(x):
    """A zigzag between 0 and 1 that repeats every 1."""
    return 1 - np.abs((np.asarray(x) % 1) * 2 - 1)


class Area:
    def __init__(self, book, name):
        x, y, w, h = book["box|" + name]
        self.name, self.x, self.y, self.w, self.h = name, x, y, w, h
        self.wide, self.tall = book["metres|" + name]
        self.k = (w / self.wide + h / self.tall) / 2
        self.rng = np.random.default_rng(sum(map(ord, name)) * 7919)
        self.u, self.v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
        self.wrap = f"field|{name}|wrap" in book
        self.s, self.t = (self.u - .5) * self.wide, self.v * self.tall
        for f in [k.split("|")[2] for k in book if k.startswith(f"field|{name}|")]:
            a = book[f"field|{name}|{f}"]
            if a.ndim < 2:
                setattr(self, "f_" + f, a)
            elif f == "P":
                self.X, self.Y, self.Z = (self.spread(a[..., i]) for i in range(3))
            else:
                setattr(self, {"S": "s", "D": "t"}.get(f, "f_" + f), self.spread(a))
        self.colour, self.height = np.zeros((h, w, 3)), np.zeros((h, w))
        self.rough, self.metal, self.shade = np.full((h, w), .8), np.zeros((h, w)), np.ones((h, w))

    def spread(self, a):
        r, c = a.shape
        y, x = self.v * (r - 1), self.u * (c - 1)
        i, j = np.minimum(y.astype(int), r - 2), np.minimum(x.astype(int), c - 2)
        y, x = y - i, x - j
        return a[i, j] * (1 - y) * (1 - x) + a[i + 1, j] * y * (1 - x) + a[i, j + 1] * (1 - y) * x + a[i + 1, j + 1] * y * x

    # ---------- patterns ----------

    def noise(self, across, down=None):
        """Soft random variation, mostly between -1 and 1, with blobs of the given size."""
        nx, ny = max(2, int(round(self.wide / across))), max(2, int(round(self.tall / (down or across))))
        nx, ny = min(nx, self.w), min(ny, self.h)
        a = self.rng.random((ny, nx)).astype(np.float32)
        if self.wrap:
            a = np.concatenate([a] * 3, 1)
        a = np.asarray(Image.fromarray(a).resize((self.w * (3 if self.wrap else 1), self.h), Image.BICUBIC), float)
        a = a[:, self.w:2 * self.w] if self.wrap else a
        return (a - a.mean()) / (a.std() * 2 + 1e-9)

    def clouds(self, size, steps=4):
        return sum(self.noise(size / 2 ** i) / 2 ** i for i in range(steps)) / 1.6

    def draw(self, how, detail=3):
        """Draws shapes with a pen that works in metres from the top left corner."""
        im = Image.new("L", (self.w * detail, self.h * detail))
        how(Pen(ImageDraw.Draw(im), self.w * detail / self.wide, self.h * detail / self.tall))
        return np.asarray(im.resize((self.w, self.h), Image.BOX), float) / 255

    # ---------- laying down paint ----------

    def paint(self, colour=None, rough=None, metal=None, mask=1.0):
        m = np.broadcast_to(np.clip(np.asarray(mask, float), 0, 1), self.s.shape)
        if colour is not None:
            self.colour = self.colour * (1 - m[..., None]) + np.broadcast_to(colour, self.colour.shape) * m[..., None]
        if rough is not None:
            self.rough = self.rough * (1 - m) + rough * m
        if metal is not None:
            self.metal = self.metal * (1 - m) + metal * m

    def tint(self, k, mask=1.0):
        self.colour = self.colour * (1 + (np.asarray(k) - 1) * mask)[..., None]

    def carve(self, size, strength=1.0, light=.35):
        """Darkens dips and brightens raised edges, like old wear and dirt."""
        d = (self.height - soften(self.height, size * self.k, self.wrap)) / size * strength
        self.shade *= np.clip(1 + np.minimum(d, 0) * 1.6, .25, 1)
        self.colour = self.colour * np.clip(1 + np.minimum(d, 0) * 1.2, .35, 1)[..., None] * (1 + light * np.clip(d, 0, 1.2))[..., None]
        return np.clip(d, 0, 1)

    # ---------- materials ----------

    def cloth(self, tone, mask=1.0, weave=.0016, rough=.90, slub=.10, fade=.20, bump=1.0):
        cloud = self.clouds(.16)
        a = np.sin(TAU * self.s / weave) * np.sign(np.sin(TAU * self.t / (2 * weave)))
        b = np.sin(TAU * self.t / weave)
        thread = .5 * a + .5 * b if self.k * weave > 1.6 else self.noise(.0016, .0016)
        streak = self.noise(.05, .0022) * .5 + self.noise(.0022, .05) * .5
        self.paint(np.asarray(tone) * (1 + fade * cloud + slub * streak + .07 * thread)[..., None], rough + .04 * cloud, 0, mask)
        self.height += mask * bump * (.00022 * thread + .00018 * streak)

    def leather(self, tone, mask=1.0, wear=1.0, rough=.50, crack=1.0, bump=1.0):
        cloud, fine, mid = self.clouds(.10), self.noise(.0016), self.noise(.0045)
        c = np.exp(-(self.noise(.007, .005) / .10) ** 2) * smooth(-.1, .9, self.noise(.035)) * crack
        tone = np.asarray(tone)
        self.paint(tone * (1 + .24 * cloud + .08 * mid + .05 * fine)[..., None], rough + .07 * cloud, 0, mask)
        self.paint(tone * 1.9 + .006, rough - .04, None, mask * .34 * wear * smooth(.2, 1.1, self.clouds(.05) + .4 * mid))
        self.height += bump * mask * (.00016 * mid + .00009 * fine - .00026 * c)
        self.tint(1 - .32 * c, mask)

    def steel(self, tone=(.16, .158, .155), mask=1.0, rough=.36, rust=.5, dents=1.0):
        cloud, fine = self.clouds(.07), self.noise(.0014)
        self.paint(np.asarray(tone) * (1 + .22 * cloud + .08 * fine)[..., None], rough + .07 * cloud, 1, mask)
        spots = smooth(.25, 1.2, self.noise(.006) + .7 * self.clouds(.05))
        self.paint([.050, .036, .026], .62, .35, mask * rust * .55 * spots)
        self.height += mask * (.00030 * dents * self.noise(.018) + .00002 * fine)
        s = self.draw(lambda p: [p.line([(x, y), (x + np.cos(a) * d, y + np.sin(a) * d)], .0005) for x, y, a, d in zip(self.rng.random(260) * self.wide, self.rng.random(260) * self.tall, self.rng.random(260) * TAU, .004 + .03 * self.rng.random(260) ** 2)], 2)
        self.colour = self.colour * (1 + .35 * mask * s)[..., None]

    def mail(self, size=.0092, tone=(.20, .195, .185), mask=1.0, dirt=.5, s=None, t=None):
        """Linked rings in rows that lean opposite ways."""
        s, t = self.s if s is None else s, self.t if t is None else t
        out, lean = np.zeros_like(s), np.zeros_like(s)
        for row in (0, 1):
            y = t / size - row * .5
            j = np.round(y)
            x = s / size - row * .5
            i = np.round(x)
            for di in (-1, 0, 1):
                dx, dy = x - i - di * .0, y - j
                dx = x - (i + di)
                r = np.hypot(dx * 1.02, dy * 1.30)
                ring = np.clip(1 - np.abs(r - .52) / .155, 0, 1) ** .6
                h = ring * (.72 + .28 * np.sin(np.arctan2(dy, dx) * 1 + (1.2 if row else -1.2)))
                lean = np.where(h > out, row, lean)
                out = np.maximum(out, h)
        cloud = self.clouds(.07)
        self.paint([.010, .009, .008], .85, .1, mask)
        self.paint(np.asarray(tone) * (1 + .25 * cloud + .10 * (lean - .5))[..., None] * (.35 + .75 * out)[..., None], .34 + .08 * cloud, 1, mask * smooth(.12, .42, out))
        self.paint([.060, .042, .026], .7, .3, mask * dirt * .5 * smooth(.2, 1.2, cloud + .6 * self.noise(.012)))
        self.height += mask * out * size * .20
        self.shade *= 1 - mask * .55 * (1 - smooth(0, .35, out))
        return out

    def scales(self, size, tones, mask=1.0, tall=1.0, depth=.0016, s=None, t=None, metal=0, rough=.5):
        """Overlapping rounded scales. Each picks one of the given colours."""
        s, t = self.s if s is None else s, self.t if t is None else t
        best, shade, pick = np.full(s.shape, -1.0), np.zeros(s.shape), np.zeros(s.shape)
        for k in (0, 1):
            j = np.floor(t / (size * tall)) - 1 + k
            x = s / size - (j % 2) * .5
            i = np.round(x)
            dx, dy = x - i, t / (size * tall) - j
            end = 1.56 - .56 * np.abs(2 * dx) ** 2.3 - dy
            take = (end > 0) & (best < 0)
            best = np.where(take, 1, best)
            side = smooth(.5, .40, np.abs(dx))
            shade = np.where(take, (.30 + .55 * np.clip(dy / 1.5, 0, 1) + .15 * side) * (.55 + .45 * smooth(0, .10, end)), shade)
            pick = np.where(take, (np.sin(i * 12.9898 + j * 78.233) * 43758.5453) % 1, pick)
        n = np.asarray(tones)
        c = n[np.clip((pick * len(n)).astype(int), 0, len(n) - 1)]
        self.paint(c * (.42 + .75 * shade + .10 * self.noise(.02))[..., None], rough + .10 * (1 - shade), metal, mask)
        self.height += mask * depth * shade
        self.shade *= 1 - .45 * mask * (1 - smooth(.25, .65, shade))
        return shade

    def braid(self, d, along, half, period, strands=3, thick=.34):
        """Interlaced cords that run along a band. Returns how high they stand."""
        best = np.zeros_like(d)
        for i in range(strands):
            a = TAU * (along / period + i / strands)
            y = np.sin(a) * half * (1 - thick)
            slope = np.cos(a) * half * (1 - thick) * TAU / period
            w = half * thick
            e = np.abs(d - y) / np.sqrt(1 + slope ** 2) / w
            over = .62 + .38 * np.sin(2 * a + .6)
            h = np.sqrt(np.clip(1 - e ** 2, 0, 1)) * over
            best = np.maximum(best, h * (e < 1))
        return best

    def stitches(self, d, along, tone, gap=.006, long=.62, wide=.0009, depth=.0005, mask=1.0):
        """A row of stitches where the distance d is 0."""
        on = smooth(long / 2 + .06, long / 2 - .06, np.abs((along / gap) % 1 - .5))
        m = line(d, wide * 1.3) * on * mask
        self.height -= depth * .8 * mask * np.exp(-(d / (wide * 2.4)) ** 2)
        self.height += depth * 1.1 * m
        self.paint(tone, .8, 0, .92 * m)
        self.shade *= 1 - .35 * mask * np.exp(-(d / (wide * 2.6)) ** 2) * (1 - m)

    def rivets(self, places, r, tone=(.30, .22, .10), rough=.32, high=.0011):
        """Round heads at a list of places given in s and t."""
        for x, y in places:
            d = np.hypot(self.s - x, self.t - y)
            if d.min() > r:
                continue
            m = smooth(r, r * .75, d)
            self.paint(np.asarray(tone) * (1.25 - .45 * (d / r) ** 2).clip(0)[..., None], rough, 1, m)
            self.height += high * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
            self.shade *= 1 - .5 * smooth(r * 1.7, r * 1.0, d) * (1 - m)


class Pen:
    def __init__(self, draw, kx, ky):
        self.d, self.kx, self.ky = draw, kx, ky

    def at(self, points):
        return [(x * self.kx, y * self.ky) for x, y in points]

    def line(self, points, wide, fill=255):
        self.d.line(self.at(points), fill=fill, width=max(1, int(round(wide * self.kx))), joint="curve")

    def polygon(self, points, fill=255):
        self.d.polygon(self.at(points), fill=fill)

    def dot(self, x, y, r, fill=255):
        self.d.ellipse([(x - r) * self.kx, (y - r) * self.ky, (x + r) * self.kx, (y + r) * self.ky], fill=fill)


def mirrored(points):
    return [(-x, y) for x, y in points]




def run(name, painters, dirt=.55, share=.45):
    """Paints every area, adds the soft shadows and saves the pictures and models."""
    book = dict(np.load(os.path.join(HERE, "local", name + ".shape.npz")))
    size = int(book["size"])
    shadow = os.path.join(HERE, "local", name + ".shadow.npy")
    ao = np.ones((size, size))
    if os.path.exists(shadow):
        a = Image.fromarray(np.load(shadow).astype(np.float32)).resize((size, size), Image.BICUBIC)
        ao = np.clip(np.asarray(a, float), 0, 1)
    colour, normal = np.zeros((size, size, 3)) + .02, np.zeros((size, size, 3)) + [0, 0, 1]
    surface, used = np.zeros((size, size, 3)) + [0, .3, 1], np.zeros((size, size), bool)
    from concurrent.futures import ThreadPoolExecutor

    def one(n):
        n = str(n)
        a = Area(book, n)
        painters[n if n in painters else n.split(".")[0]](a)
        return a
    with ThreadPoolExecutor(6) as pool:
        areas = list(pool.map(one, book["regions"]))
    for a in areas:
        box = (slice(a.y, a.y + a.h), slice(a.x, a.x + a.w))
        h = a.height * a.k
        p = np.pad(h, 1, mode="edge")
        if a.wrap:
            p[1:-1, 0], p[1:-1, -1] = h[:, -1], h[:, 0]
        hx, hy = (p[1:-1, 2:] - p[1:-1, :-2]) / 2, (p[2:, 1:-1] - p[:-2, 1:-1]) / 2
        n = np.stack([-hx, hy, np.ones_like(h)], 2)
        normal[box] = n / np.linalg.norm(n, axis=2, keepdims=True)
        o = ao[box]
        grime = smooth(.75, .15, o) * dirt
        colour[box] = a.colour * (1 - share * (1 - o))[..., None] * (1 - .5 * grime)[..., None]
        surface[box] = np.stack([a.metal, 1 - np.clip(a.rough, .05, 1), np.clip(a.shade * (.25 + .75 * o), 0, 1)], 2)
        used[box] = True
    for _ in range(8):
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            new = np.roll(used, s, ax) & ~used
            for a in (colour, normal, surface):
                a[new] = np.roll(a, s, ax)[new]
            used |= new
    out = os.path.join(HERE, "output")
    os.makedirs(out, exist_ok=True)
    for kind, a in (("colour", np.clip(colour, 0, 1) ** (1 / 2.2)), ("normal", normal * .5 + .5), ("surface", surface)):
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(out, f"{name}_{kind}.png"), compress_level=4)
    print("painted", len(areas), "areas")
