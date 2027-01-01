"""Shared tools for building weapon models and their textures. Sizes are in centimetres and Z points at the tip."""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

rng = np.random.default_rng(7)
QUICK = .5 if "--quick" in sys.argv else 1.0  # half size pictures for a fast look


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- shapes ----------

def grid(P, UV, out):
    """Turns a grid of points into triangles that face away from the given point or line of points."""
    P, UV = np.asarray(P, float), np.asarray(UV, float)
    r, c = P.shape[:2]
    i = np.arange(r * c).reshape(r, c)
    a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()
    T = np.concatenate([np.stack([a, b, e], 1), np.stack([a, e, d], 1)])
    Q = P.reshape(-1, 3)
    away = (P - np.broadcast_to(out, P.shape)).reshape(-1, 3)
    n = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
    if np.einsum("ij,ij->", n, away[T].sum(1)) < 0:
        T = T[:, ::-1]
    return Q, UV.reshape(-1, 2), T


def turned(profile, uv, sides=24, start=0.0):
    """A round part from its outline: pairs of height and radius."""
    a = np.linspace(0, 2 * np.pi, sides + 1) + start
    profile = np.asarray(profile, float)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(profile, axis=0).T))])
    P = np.array([[(r * np.cos(t), r * np.sin(t), z) for t in a] for z, r in profile])
    big = profile[:, 1].max()
    UV = np.array([[uv((t - start) * big, s) for t in a] for s in run])
    # The outline is listed from low to high, which puts the outside on the right side of the triangles.
    n = len(a)
    i = np.arange(len(profile) * n).reshape(-1, n)
    p, q, u, v = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()
    return P.reshape(-1, 3), UV.reshape(-1, 2), np.concatenate([np.stack([p, q, v], 1), np.stack([p, v, u], 1)])


def fill(outline):
    """Covers a flat outline of any shape with triangles."""
    p = np.asarray(outline, float)
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    left = list(range(len(p)))
    if sum(cross(p[0], p[i], p[i + 1]) for i in range(1, len(p) - 1)) < 0:
        left.reverse()
    T = []
    while len(left) > 3:
        best = None
        for k in range(len(left)):
            a, b, c = left[k - 1], left[k], left[(k + 1) % len(left)]
            size = cross(p[a], p[b], p[c])
            if size <= 1e-9 or any(min(cross(p[a], p[b], p[q]), cross(p[b], p[c], p[q]), cross(p[c], p[a], p[q])) >= -1e-9 for q in left if q not in (a, b, c)):
                continue
            # Prefers the fattest triangle, so there are few long slivers.
            fat = size / max(((p[a] - p[b]) ** 2).sum(), ((p[b] - p[c]) ** 2).sum(), ((p[c] - p[a]) ** 2).sum())
            if best is None or fat > best[0]:
                best = (fat, k)
        assert best, "outline crosses itself"
        k = best[1]
        T.append((left[k - 1], left[k], left[(k + 1) % len(left)]))
        left.pop(k)
    return np.array(T + [tuple(left)])


def turn_round(part):
    """The same part on the other side of the weapon, so lettering still reads the right way."""
    P, UV, T = part
    return P * [-1, -1, 1], UV, T


def join(parts):
    P, UV, T, n = [], [], [], 0
    for p, uv, t in parts:
        P.append(p); UV.append(uv); T.append(t + n); n += len(p)
    return np.concatenate(P), np.concatenate(UV), np.concatenate(T)


def normals(P, T, crease=30, round_=None):
    """Smooth shading, but keeps edges sharper than the crease angle. Points marked in round_ are always smooth."""
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    area = np.linalg.norm(fn, axis=1)
    keep = area > 1e-9
    T, unit = T[keep], fn[keep] / area[keep][:, None]
    _, weld = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    at = weld.ravel()[T]
    angle = np.zeros((len(T), 3))
    for k in range(3):
        u, v = P[T[:, (k + 1) % 3]] - P[T[:, k]], P[T[:, (k + 2) % 3]] - P[T[:, k]]
        angle[:, k] = np.arctan2(np.linalg.norm(np.cross(u, v), axis=1), np.einsum("ij,ij->i", u, v))
    order = np.argsort(at.ravel(), kind="stable")
    ends = np.cumsum(np.bincount(at.ravel()))
    corner, limit = np.zeros((len(T) * 3, 3)), np.cos(np.radians(crease))
    first = 0
    for last in ends:
        c = order[first:last]
        first = last
        if len(c):
            near = unit[c // 3]
            corner[c] = (((near @ near.T) > (limit if round_ is None or not round_[T.ravel()[c[0]]] else -2)) * angle.ravel()[c][None]) @ near
    lost = np.linalg.norm(corner, axis=1) < 1e-9
    corner[lost] = np.repeat(unit, 3, 0)[lost]
    corner /= np.linalg.norm(corner, axis=1, keepdims=True)
    return T, corner.reshape(-1, 3, 3)


def weld_corners(P, UV, T, N):
    """Shares corners that match exactly, so the model has as few points as possible."""
    rows = np.concatenate([P[T.ravel()], UV[T.ravel()], N.reshape(-1, 3)], 1)
    _, first, inverse = np.unique(np.round(rows, 5), axis=0, return_index=True, return_inverse=True)
    rows = rows[first]
    return rows[:, :3], rows[:, 3:5], rows[:, 5:], inverse.reshape(-1, 3)


def export(folder, file, title, pieces, place, colours=None):
    """Writes the model file and the viewer's copy of it. colours can give each point a colour."""
    view, total, base = [], 0, 1
    with open(os.path.join(folder, file + ".obj"), "w") as obj:
        obj.write(f"# {title}. One unit is one metre, Z points at the tip.\n")
        for part, make in pieces.items():
            P, UV, T, *more = make()
            assert UV.min() >= 0 and UV.max() <= 1, part + " reaches outside its picture"
            T, N = normals(P, T, 30, *more)
            P, UV, N, T = weld_corners(P, UV, T, N)
            face = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
            wrong = (np.einsum("ij,ij->i", face, N[T].sum(1)) <= 0).sum()
            assert np.einsum("ij,ij->", P[T[:, 0]], face) > 0 and (more or not wrong), f"{part} is inside out or badly shaded ({wrong})"
            total += len(T)
            print(f"{part:7} triangles {len(T):5} points {len(P):5} size x {np.ptp(P[:, 0]):6.2f} y {np.ptp(P[:, 1]):5.2f} z {P[:, 2].min():7.2f} to {P[:, 2].max():6.2f} cm")
            obj.write(f"o {file}_{part}\n" + "".join(f"v {a / 100:.6f} {b / 100:.6f} {c / 100:.6f}\n" for a, b, c in P)
                      + "".join(f"vt {u:.6f} {1 - v:.6f}\n" for u, v in UV) + "".join(f"vn {a:.5f} {b:.5f} {c:.5f}\n" for a, b, c in N)
                      + "".join("f " + " ".join(f"{i + base}/{i + base}/{i + base}" for i in t) + "\n" for t in T))
            base += len(P)
            view.append({"name": part, "p": np.round(P + [0, 0, place[part]], 4).ravel().tolist(), "n": np.round(N, 4).ravel().tolist(), "uv": np.round(UV, 5).ravel().tolist(), "i": T.ravel().tolist()})
            if colours:
                view[-1]["c"] = np.round(colours(P, UV), 4).ravel().tolist()
    with open(os.path.join(folder, file + ".json"), "w") as f:
        json.dump(view, f, separators=(",", ":"))
    print("total triangles", total)


# ---------- textures ----------

def blur(a, r, wrap=False):
    """Softens a picture by about r pixels."""
    r = max(1, int(round(r)))
    for _ in range(3):
        for ax in (0, 1):
            pad = [(0, 0)] * a.ndim
            pad[ax] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, mode="wrap" if wrap and ax == 0 else "edge"), ax)
            n = c.shape[ax]
            a = (np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)
    return a


class Canvas:
    """One painted surface. s runs to the right and t runs down, both in centimetres. Heights are in centimetres too."""
    SS = 3

    def __init__(self, wide, tall, scale, wrap=False):
        self.room = int(round(wide * scale))
        scale *= QUICK
        self.wide, self.tall, self.scale, self.wrap = wide, tall, scale, wrap
        self.w, self.h = int(round(wide * scale)), int(round(tall * scale))
        self.s, self.t = np.meshgrid((np.arange(self.w) + .5) / scale, (np.arange(self.h) + .5) / scale)
        self.colour = np.zeros((self.h, self.w, 3))
        self.height, self.metal = np.zeros((self.h, self.w)), np.zeros((self.h, self.w))
        self.rough, self.shade = np.full((self.h, self.w), .5), np.ones((self.h, self.w))

    def noise(self, across, down=None):
        """Soft random variation, mostly between -1 and 1, with blobs of the given size."""
        nx, ny = max(2, int(self.wide / across)), max(2, int(self.tall / (down or across)))
        a = rng.random((ny, nx)).astype(np.float32)
        if self.wrap:
            a = np.concatenate([a, a, a])
        a = np.asarray(Image.fromarray(a).resize((self.w, self.h * (3 if self.wrap else 1)), Image.BICUBIC), float)
        a = a[self.h:2 * self.h] if self.wrap else a
        return (a - a.mean()) / (a.std() * 2 + 1e-9)

    def specks(self, size):
        """Round, unordered spots of the given size, mostly between -1 and 1."""
        a = blur(rng.random((self.h, self.w), dtype=np.float32), max(1, size * self.scale / 4), self.wrap)
        return (a - a.mean()) / (a.std() * 2 + 1e-9)

    def clouds(self, size, steps=4):
        return sum(self.noise(size / 2 ** k) / 2 ** k for k in range(steps)) / 1.6

    def mask(self, draw):
        """Draws at three times the detail and shrinks it for smooth edges. The drawing function gets a pen."""
        image = Image.new("L", (self.w * self.SS, self.h * self.SS))
        draw(Pen(ImageDraw.Draw(image), self.scale * self.SS))
        return np.asarray(image.resize((self.w, self.h), Image.BOX), float) / 255

    def paint(self, colour=None, rough=None, metal=None, mask=1.0):
        m = np.broadcast_to(np.asarray(mask, float), self.s.shape)
        if colour is not None:
            self.colour = self.colour * (1 - m[..., None]) + np.broadcast_to(colour, self.colour.shape) * m[..., None]
        if rough is not None:
            self.rough = self.rough * (1 - m) + rough * m
        if metal is not None:
            self.metal = self.metal * (1 - m) + metal * m

    def tint(self, k):
        self.colour = self.colour * (k if np.ndim(k) == 3 else np.asarray(k)[..., None])

    def scratches(self, count, longest, depth, along=0.0, spread=3.2):
        """Fine random scratches."""
        def draw(pen):
            for _ in range(count):
                x, y, a, l = rng.random() * self.wide, rng.random() * self.tall, along + (rng.random() - .5) * spread, longest * rng.random() ** 2 + .1
                bend = (rng.random() - .5) * .3
                pen.line([(x + np.cos(a + bend * k) * l * k, y + np.sin(a + bend * k) * l * k) for k in np.linspace(0, 1, 6)], 1.1 / self.scale)
        m = self.mask(draw) * smooth(-.6, .5, self.noise(1.2))
        self.height -= m * depth
        return m

    def cavities(self, size, strength):
        """Darkens dips and returns how much each spot stands proud."""
        d = (self.height - blur(self.height, size * self.scale, self.wrap)) / size
        self.shade *= np.clip(1 + np.minimum(d, 0) * strength, .15, 1)
        return np.clip(d * strength, 0, 1)


def through(x, xs, ys):
    """A smooth line through a table of points that never overshoots them."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    h, d = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.zeros_like(ys)
    same = d[:-1] * d[1:] > 0
    m[1:-1][same] = 2 * d[:-1][same] * d[1:][same] / (d[:-1][same] + d[1:][same])
    m[0], m[-1] = d[0], d[-1]
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)
    k = (x - xs[i]) / h[i]
    return ys[i] * (1 + 2 * k) * (1 - k) ** 2 + h[i] * m[i] * k * (1 - k) ** 2 + ys[i + 1] * k * k * (3 - 2 * k) + h[i] * m[i + 1] * k * k * (k - 1)


def follow(points, n=400):
    """A rounded curve through a list of points, evenly spaced along its length."""
    p = np.asarray(points, float)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        k = np.linspace(0, 1, 30, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k ** 2 + (3 * b - a - 3 * c + d) * k ** 3))
    out = np.concatenate(out + [p[-1:]])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    at = np.linspace(0, run[-1], n)
    return np.stack([np.interp(at, run, out[:, i]) for i in range(p.shape[1])], 1)


def ripple(c, stretch=1.0, scale=1.0):
    """The flowing two-tone grain of Valyrian steel: 0 is dark, 1 is bright."""
    flow = 1.9 * c.noise(4.6 * stretch * scale, 1.9 * scale) + .95 * c.noise(2.0 * stretch * scale, 1.0 * scale) + .33 * c.noise(.8 * stretch * scale, .5 * scale) + .10 * c.noise(.28, .2)
    flow = flow + .42 * c.t / scale
    broad = np.sin(2 * np.pi * flow * 1.55)
    fine = np.sin(2 * np.pi * flow * 6.2 + 1.1)
    hair = np.sin(2 * np.pi * flow * 15)
    return np.clip(.5 + .62 * np.tanh(1.7 * broad + .85 * fine) * .62 + .10 * hair, 0, 1)


class Pen:
    def __init__(self, draw, k):
        self.draw, self.k = draw, k

    def polygon(self, points, fill=255):
        self.draw.polygon([(x * self.k, y * self.k) for x, y in points], fill=fill)

    def dot(self, x, y, r, fill=255):
        self.draw.ellipse([v * self.k for v in (x - r, y - r, x + r, y + r)], fill=fill)

    def line(self, points, width, fill=255):
        self.draw.line([(x * self.k, y * self.k) for x, y in points], fill=fill, width=max(1, int(round(width * self.k))), joint="curve")

    def stroke(self, points, start, end, fill=255):
        """A line that changes thickness along the way."""
        p = np.asarray(points, float)
        for i, (x, y) in enumerate(p[:-1]):
            for f in np.linspace(0, 1, 6):
                k = (i + f) / (len(p) - 1)
                self.dot(x + (p[i + 1, 0] - x) * f, y + (p[i + 1, 1] - y) * f, (start + (end - start) * k) / 2, fill)

    def cut(self, a, b, width, flare=1.7):
        """A chiselled stroke: straight sided, spreading at both ends."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        l = np.linalg.norm(d)
        side = np.array([-d[1], d[0]]) / l
        k = np.array([0, .16, .5, .84, 1])
        w = width / 2 * np.array([flare, 1.08, .92, 1.08, flare])
        self.polygon([tuple(a + d * q + side * v) for q, v in zip(k, w)] + [tuple(a + d * q - side * v) for q, v in zip(k[::-1], w[::-1])])


# Letters on a grid one unit high. Each entry is its width, its straight strokes and its curves.
def arc(cx, cy, rx, ry, a, b, n=14):
    return [(cx + rx * np.cos(np.radians(t)), cy - ry * np.sin(np.radians(t))) for t in np.linspace(a, b, n)]


LETTERS = {
    "A": (.80, [(.04, 1, .38, .03), (.80, 1, .46, .03), (.19, .66, .66, .66), (.20, .03, .58, .03)], []),
    "N": (.74, [(.08, 1, .08, 0), (.08, .04, .68, .96), (.68, 1, .68, 0)], []),
    "Y": (.74, [(.02, 0, .37, .50), (.74, 0, .37, .50), (.37, .46, .37, 1)], []),
    "Z": (.70, [(.04, .05, .68, .05), (.66, .05, .06, .95), (.04, .95, .72, .95)], []),
    "P": (.58, [(.10, 1, .10, 0)], [arc(.10, .28, .46, .26, 90, -90)]),
    "T": (.72, [(.02, .05, .72, .05), (.37, .05, .37, 1)], []),
    "I": (.20, [(.10, 0, .10, 1)], []),
    "O": (.84, [], [arc(.42, .5, .38, .46, 0, 360, 30)]),
    "M": (.94, [(.06, 1, .14, 0), (.14, .02, .47, .74), (.47, .74, .80, .02), (.80, 0, .88, 1)], []),
    "E": (.56, [(.10, 0, .10, 1), (.10, .05, .54, .05), (.10, .5, .44, .5), (.10, .95, .56, .95)], []),
    "D": (.76, [(.10, 0, .10, 1)], [arc(.10, .5, .60, .46, 90, -90)]),
    "+": (.62, [(.31, .02, .31, 1), (.02, .36, .60, .36)], []),
}


def letter(pen, ch, x, y, size, weight):
    """Draws one letter with its top left corner at x, y."""
    _, lines, bends = LETTERS[ch]
    for a, b, c, d in lines:
        pen.cut((x + a * size, y + b * size), (x + c * size, y + d * size), weight * size, 2.3 if ch == "+" else 1.7)
    for line in bends:
        pen.line([(x + a * size, y + b * size) for a, b in line], weight * size)


def _paint(job):
    number, make, given = job
    rng.bit_generator.state = np.random.default_rng(100 + number).bit_generator.state
    return make(*given)


def paint_all(jobs, workers=4):
    """Paints several surfaces at the same time. Each job is a name, a function and what to give it."""
    with ProcessPoolExecutor(workers) as pool:
        return dict(zip([j[0] for j in jobs], pool.map(_paint, [(i, j[1], j[2:]) for i, j in enumerate(jobs)])))


class Atlas:
    """The finished pictures that all the painted surfaces are packed into."""

    def __init__(self, w, h):
        w, h = int(w * QUICK), int(h * QUICK)
        self.w, self.h = w, h
        self.colour, self.normal = np.zeros((h, w, 3)), np.zeros((h, w, 3)) + [0, 0, 1]
        self.surface = np.zeros((h, w, 3)) + [0, .5, 1]
        self.used = np.zeros((h, w), bool)

    def place(self, c, x, y, left=0.0, right=None):
        """Copies a surface, or a length of it, into the pictures. Returns the way to find spots on it."""
        x, y = int(np.ceil(x * QUICK)), int(np.ceil(y * QUICK))
        a, b = int(round(left * c.scale)), int(round((c.wide if right is None else right) * c.scale))
        b = min(b, c.w)
        box = (slice(y, y + c.h), slice(x, x + b - a))
        assert x + b - a <= self.w and y + c.h <= self.h, f"does not fit: {x + b - a} x {y + c.h}"
        assert not self.used[box].any(), "surfaces overlap"
        self.used[box] = True
        h = c.height * c.scale
        up, down = (np.roll(h, 1, 0), np.roll(h, -1, 0)) if c.wrap else (np.pad(h, ((1, 0), (0, 0)), "edge")[:-1], np.pad(h, ((0, 1), (0, 0)), "edge")[1:])
        hx, hy = np.gradient(h, axis=1), (down - up) / 2
        n = np.stack([-hx, hy, np.ones_like(h)], 2)
        if getattr(c, "lean", None) is not None:
            n = c.lean + np.stack([-hx, hy, np.zeros_like(h)], 2)   # directions read from a sculpted shape
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        self.colour[box], self.normal[box] = c.colour[:, a:b], n[:, a:b]
        self.surface[box] = np.stack([c.metal, 1 - c.rough, c.shade], 2)[:, a:b]

        def uv(s, t):
            u, v = x + (np.asarray(s, float) - left) * c.scale, y + np.asarray(t, float) * c.scale
            return np.stack(np.broadcast_arrays(np.clip(u, x + 1, x + b - a - 1) / self.w, np.clip(v, y + 1, y + c.h - 1) / self.h), -1)
        return uv

    def save(self, folder, name):
        # Fills the gaps so edges do not pick up the background from far away.
        fill = self.used.copy()
        for _ in range(16):
            for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
                y, x = np.nonzero(np.roll(fill, s, ax) & ~fill)
                from_y, from_x = ((y - s) % self.h, x) if ax == 0 else (y, (x - s) % self.w)
                for a in (self.colour, self.normal, self.surface):
                    a[y, x] = a[from_y, from_x]
                fill[y, x] = True
        def write(kind, a):
            Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(folder, f"{name}_{kind}.png"), compress_level=4)
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(write, ("colour", "normal", "surface"), (np.clip(self.colour, 0, 1) ** (1 / 2.2), self.normal * .5 + .5, self.surface)))
        print(f"picture space used {self.used.mean():.0%}")
