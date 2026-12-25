"""Shared tools for building the outfit's models and textures. All sizes are in metres, Z is up and the wearer faces +Y."""
import json
import os
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(x, xs, ys):
    """A smooth line through a table of points."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    if xs[0] > xs[-1]:
        xs, ys = xs[::-1], ys[::-1]
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros_like(ys)
    same = d[:-1] * d[1:] > 0
    m[1:-1][same] = 2 * d[:-1][same] * d[1:][same] / (d[:-1][same] + d[1:][same])
    m[0], m[-1] = d[0], d[-1]
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)
    t = (x - xs[i]) / h[i]
    return ys[i] * (1 + 2 * t) * (1 - t) ** 2 + h[i] * m[i] * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) + h[i] * m[i + 1] * t * t * (t - 1)


# ---------- shapes ----------

class Piece:
    """A grid of points with matching texture positions, turned into triangles."""
    def __init__(self, name, P, UV, flip=False, loop=False):
        r, c = P.shape[:2]
        i = np.arange(r * c).reshape(r, c)
        a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()
        q = (np.arange(len(a)) // (c - 1) + np.arange(len(a))) % 2 == 0
        T = np.concatenate([np.stack([a, b, e], 1)[q], np.stack([a, e, d], 1)[q], np.stack([a, b, d], 1)[~q], np.stack([b, e, d], 1)[~q]])
        self.name, self.P, self.UV, self.T, self.loop = name, P.reshape(-1, 3), UV.reshape(-1, 2), T[:, ::-1] if flip else T, loop
        self.N = self.normals()

    def normals(self):
        fn = np.cross(self.P[self.T[:, 1]] - self.P[self.T[:, 0]], self.P[self.T[:, 2]] - self.P[self.T[:, 0]])
        keep = np.linalg.norm(fn, axis=1) > 1e-12
        self.T, fn = self.T[keep], fn[keep]
        _, w = np.unique(np.round(self.P, 5), axis=0, return_inverse=True)
        w = w.ravel()
        n = np.zeros((w.max() + 1, 3))
        for k in range(3):
            np.add.at(n, w[self.T[:, k]], fn)
        n = n[w]
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def grid_normals(P, wrap=False):
    """The outward direction at every point of a grid."""
    if wrap:
        Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1)
        du = (Q[:, 2:] - Q[:, :-2])
    else:
        du = np.gradient(P, axis=1)
    n = np.cross(du, np.gradient(P, axis=0))
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)


def dome(centre, normal, radius, height, uv, name, sides=7):
    """A small stud or button."""
    n = normal / np.linalg.norm(normal)
    a = np.cross(n, [0.0, 0.0, 1.0] if abs(n[2]) < .9 else [1.0, 0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    t = np.linspace(0, 2 * np.pi, sides + 1)
    rings = [(1.0, -0.3), (.82, .6), (.0, 1.0)]
    P = np.stack([centre + radius * r * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b) + n * height * h for r, h in rings])
    UV = np.stack([np.stack([uv[0] + uv[2] * r * np.cos(t), uv[1] + uv[2] * r * np.sin(t)], 1) for r, h in rings])
    return Piece(name, P, UV)


# ---------- textures ----------

class Atlas:
    """The pictures being painted: colour, bumps, roughness, metal and shade."""
    def __init__(self, size):
        self.n = size
        self.colour = np.zeros((size, size, 3))
        self.height = np.zeros((size, size))
        self.rough = np.ones((size, size)) * .8
        self.metal = np.zeros((size, size))
        self.shade = np.ones((size, size))
        self.used = np.zeros((size, size), bool)

    def region(self, x, y, w, h, metres_w, metres_h):
        assert not self.used[y:y + h, x:x + w].any(), "texture areas overlap"
        assert x + w <= self.n and y + h <= self.n, "texture area is off the edge"
        self.used[y:y + h, x:x + w] = True
        return Region(self, x, y, w, h, metres_w, metres_h)

    def save(self, name):
        # Fills the gaps between areas so edges do not pick up the background.
        fill = self.used.copy()
        for _ in range(12):
            for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
                near = np.roll(fill, s, ax) & ~fill
                for a in (self.colour, self.rough, self.metal, self.shade, self.height):
                    a[near] = np.roll(a, s, ax)[near]
                fill |= near
        h = self.height
        hx, hy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
        n = np.stack([-hx, hy, np.ones_like(h)], 2)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        put = lambda kind, a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, f"{name}_{kind}.png"))
        put("colour", np.clip(self.colour, 0, 1) ** (1 / 2.2))
        put("normal", n * .5 + .5)
        put("surface", np.stack([self.metal, np.clip(1 - self.rough, 0, 1), np.clip(self.shade, 0, 1)], 2))


class Region:
    """One rectangle of the picture. s runs across and t runs down, both in metres."""
    def __init__(self, atlas, x, y, w, h, mw, mh):
        self.atlas, self.x, self.y, self.w, self.h, self.mw, self.mh = atlas, x, y, w, h, mw, mh
        self.box = (slice(y, y + h), slice(x, x + w))
        self.s, self.t = np.meshgrid((np.arange(w) + .5) / w * mw, (np.arange(h) + .5) / h * mh)
        self.px = w / mw

    def uv(self, a, b):
        """Turns 0-1 positions in this rectangle into texture positions, staying off the border."""
        m = 2.0
        return np.stack([(self.x + m + np.asarray(a) * (self.w - 2 * m)) / self.atlas.n, (self.y + m + np.asarray(b) * (self.h - 2 * m)) / self.atlas.n], -1)

    def noise(self, size, size_t=None):
        """Soft random variation between about -1 and 1, with blobs of the given size in metres."""
        nx, ny = max(2, int(self.mw / size)), max(2, int(self.mh / (size_t or size)))
        a = np.asarray(Image.fromarray(rng.random((ny, nx)).astype(np.float32)).resize((self.w, self.h), Image.BICUBIC), float)
        return (a - a.mean()) / (a.std() * 2 + 1e-9)

    def clouds(self, size):
        return sum(self.noise(size / 2 ** k) / 2 ** k for k in range(4)) / 1.9

    def line(self, points, width, closed=False):
        """A soft-edged line through points given in metres."""
        p = list(points) + ([points[0]] if closed else [])
        im = Image.new("L", (self.w * 2, self.h * 2))
        q = [(x * self.px * 2, y * self.h / self.mh * 2) for x, y in p]
        ImageDraw.Draw(im).line(q, fill=255, width=max(2, round(width * self.px * 2)), joint="curve")
        return np.asarray(im.resize((self.w, self.h), Image.BICUBIC), float) / 255

    def stitches(self, points, width=.0014, gap=.006, closed=False):
        """A dashed line, like thread."""
        p = np.array(list(points) + ([points[0]] if closed else []), float)
        seg = np.hypot(*np.diff(p, axis=0).T)
        at = np.concatenate([[0], np.cumsum(seg)])
        out = np.zeros(self.s.shape)
        im = Image.new("L", (self.w * 2, self.h * 2))
        dr = ImageDraw.Draw(im)
        for a in np.arange(0, at[-1] - gap * .6, gap):
            q = [(np.interp(v, at, p[:, 0]) * self.px * 2, np.interp(v, at, p[:, 1]) * self.h / self.mh * 2) for v in (a, a + gap * .62)]
            dr.line(q, fill=255, width=max(2, round(width * self.px * 2)))
        return np.maximum(out, np.asarray(im.resize((self.w, self.h), Image.LANCZOS), float) / 255)

    def polygon(self, points):
        im = Image.new("L", (self.w * 3, self.h * 3))
        ImageDraw.Draw(im).polygon([(x * self.px * 3, y * self.h / self.mh * 3) for x, y in points], fill=255)
        return np.asarray(im.resize((self.w, self.h), Image.LANCZOS), float) / 255

    def put(self, colour=None, height=None, rough=None, metal=None, shade=None, mask=1.0):
        m = np.broadcast_to(np.asarray(mask, float), self.s.shape)
        A = self.atlas
        if colour is not None:
            c = np.broadcast_to(np.asarray(colour, float), self.s.shape + (3,))
            A.colour[self.box] = A.colour[self.box] * (1 - m[..., None]) + c * m[..., None]
        for a, v in ((A.height, height), (A.rough, rough), (A.metal, metal), (A.shade, shade)):
            if v is not None:
                a[self.box] = a[self.box] * (1 - m) + np.broadcast_to(v, m.shape) * m

    def bump(self, amount):
        self.atlas.height[self.box] += amount

    def tint(self, factor):
        f = np.asarray(factor, float)
        self.atlas.colour[self.box] *= f if f.ndim == 3 else f[..., None]

    def join(self, part=.06):
        """Blends the left and right ends together, for surfaces that wrap all the way round."""
        m = int(self.w * part)
        w = .5 * (1 - smooth(0, 1, np.arange(m) / m))[None]
        for a in (self.atlas.colour, self.atlas.height, self.atlas.rough, self.atlas.metal):
            b = a[self.box]
            k = w[..., None] if b.ndim == 3 else w
            left, right = b[:, :m].copy(), b[:, ::-1][:, :m].copy()
            b[:, :m] = left * (1 - k) + right * k
            b[:, ::-1][:, :m] = right * (1 - k) + left * k


def rgb(r, g, b):
    """A normal 0-255 colour, converted for light calculations."""
    return (np.array([r, g, b]) / 255) ** 2.2


def leather(R, base, grain=.0022, wear=.35):
    """Worn leather: fine grain, creases and faded patches."""
    fine, mid, big = R.noise(grain), R.noise(grain * 4), R.clouds(.06)
    crack = np.exp(-(R.noise(.014, .006) / .10) ** 2) * smooth(-.1, .6, R.noise(.05))
    R.put(np.asarray(base) * (1 + .16 * mid + .30 * big)[..., None], height=.5 * fine + .5 * mid - 1.5 * crack, rough=.62 + .10 * big + .12 * crack)
    R.tint(1 - .45 * crack)
    pale = smooth(.25, 1.1, big + .5 * mid) * wear
    R.put(np.asarray(base) * 2.1 + .012, rough=.72, mask=pale)


def stitch(R, points, colour, width=.0014, gap=.006, closed=False):
    s = R.stitches(points, width, gap, closed)
    groove = R.line(points, width * 1.9, closed)
    R.bump(-1.1 * groove)
    R.tint(1 - .35 * groove)
    R.put(colour, rough=.8, mask=s)
    R.bump(2.0 * s)


# ---------- saving ----------

def export(file, pieces, weights=None):
    """Writes the model for the importer and a copy for the preview page."""
    P = np.concatenate([p.P for p in pieces])
    N = np.concatenate([p.N for p in pieces])
    UV = np.concatenate([p.UV for p in pieces])
    start = np.cumsum([0] + [len(p.P) for p in pieces])
    T = np.concatenate([p.T + s for p, s in zip(pieces, start)])
    assert UV.min() >= 0 and UV.max() <= 1, "texture position outside the picture"
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    wrong = np.einsum("ij,ij->i", np.cross(b - a, c - a), N[T].sum(1)) <= 0
    for p, i in zip(pieces, start):
        bad = wrong[(T[:, 0] >= i) & (T[:, 0] < i + len(p.P))].sum()
        if bad:
            print("   check shading:", p.name, bad)
    print(f"{file}: triangles {len(T)}, points {len(P)}, badly shaded {wrong.sum()}, size {np.ptp(P, 0).round(3)}, z {P[:, 2].min():.3f} to {P[:, 2].max():.3f}")
    keep = {"P": P, "N": N, "UV": UV, "T": T}
    W = weights(P) if weights is not None else np.concatenate([p.W for p in pieces])
    # The game allows four bones per point.
    W = np.where(W >= np.sort(W, axis=1)[:, -4:-3], W, 0)
    W[W < .02] = 0
    keep["W"] = W / W.sum(1, keepdims=True)
    np.savez_compressed(os.path.join(OUT, file + ".npz"), **keep)
    with open(os.path.join(OUT, file + ".json"), "w") as f:
        json.dump({"p": np.round(P, 5).ravel().tolist(), "n": np.round(N, 3).ravel().tolist(), "uv": np.round(UV, 5).ravel().tolist(), "i": T.ravel().tolist()}, f, separators=(",", ":"))
    return P, N, UV, T
