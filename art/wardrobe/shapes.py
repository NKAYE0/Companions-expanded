"""Tools for building clothes around the game's body. Runs inside Blender. Metres, Z is up, the wearer faces +Y and their right side is +X."""
import os
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from layout import curve, pack, smooth  # noqa: E402,F401

BODY = os.environ.get("CE_BODY", "body")
B = np.load(os.path.join(HERE, "local", BODY + ".npz"))
BP, BF, BW, BG, JOINT = B["P"], B["F"], B["W"], B["G"], B["J"]
ARMS = BW[:, 15:21].sum(1) + BW[:, 22:28].sum(1)
MID = BP[BF].mean(1)
FARM, FG = ARMS[BF].mean(1), BG[BF].max(1)


# ---------- the body ----------

def tree(P, F=None):
    """Something that rays and nearest-point searches can hit."""
    if isinstance(P, (list, tuple)):
        n = np.cumsum([0] + [len(p.P) for p in P])
        return BVHTree.FromPolygons(np.concatenate([p.P for p in P]).tolist(), np.concatenate([p.T + s for p, s in zip(P, n)]).tolist(), all_triangles=True)
    return BVHTree.FromPolygons(np.asarray(P).tolist(), np.asarray(F).tolist(), all_triangles=True)


TORSO = tree(BP, BF[(FG == 0) & (np.abs(MID[:, 0]) < .205) & (MID[:, 2] > .80)])
LEGS = tree(BP, BF[(FG != 1) & (FG != 3) & (FARM < .3)])
LEG = {s: tree(BP, BF[((FG == 0) | (FG == 2)) & (FARM < .3) & (MID[:, 0] * s > -.002) & (MID[:, 2] < .95)]) for s in (1, -1)}
ARM = {s: tree(BP, BF[(FG < 2) & ((FARM > .1) | (FG == 1)) & (MID[:, 0] * s > .10)]) for s in (1, -1)}
SKIN = tree(BP, BF[FG != 3])


def bones(use):
    k = KDTree(int(use.sum()))
    ids = np.flatnonzero(use)
    for i, p in enumerate(BP[ids]):
        k.insert(Vector(p), i)
    k.balance()
    return k, ids


NEAR = {"all": bones(BG < 3), "torso": bones((ARMS < .35) & (BG == 0)), "legs": bones((ARMS < .3) & (BG != 1) & (BG != 3) & (BP[:, 2] < 1.1)),
        **{f"arm{s}": bones(((ARMS > .12) | (BG == 1)) & (BG < 2) & (BP[:, 0] * s > 0)) for s in (1, -1)},
        **{f"leg{s}": bones((ARMS < .3) & ((BG == 0) | (BG == 2)) & (BP[:, 0] * s > 0) & (BP[:, 2] < 1.0)) for s in (1, -1)}}


def follow(P, where="all", count=10, soft=.010):
    """Copies the way the nearby body moves. Cuffs copy the wrist closely, because it bends within a few centimetres."""
    if str(where).startswith("arm") and count > 4:
        near = smooth(.47, .55, np.abs(P[:, 0]))[:, None]
        if near.any():
            return copy_bones(P, where, count, soft) * (1 - near) + copy_bones(P, where, 4, .003) * near
    return copy_bones(P, where, count, soft)


def copy_bones(P, where, count, soft):
    k, ids = NEAR[where]
    W = np.zeros((len(P), 28))
    for i, p in enumerate(P):
        for _, j, d in k.find_n(Vector(p), count):
            W[i] += BW[ids[j]] / (d + soft) ** 2
    return W / W.sum(1, keepdims=True)


def skirt_weights(P, side=.10):
    """Loose cloth below the waist: hips, then thighs, then calves."""
    x, z = P[:, 0], P[:, 2]
    zs = [.33, .40, .50, .60, .70, .80, .90, 1.0, 1.12]
    calf = curve(z, zs, [.86, .68, .36, .10, .02, 0, 0, 0, 0])
    pelvis = curve(z, zs, [0, .02, .06, .12, .18, .30, .55, .60, .60])
    # The front moves with the thighs so knees do not come through it when riding.
    pelvis = pelvis * (1 - .62 * smooth(-.02, .09, P[:, 1]) * smooth(1.0, .84, z))
    spine = curve(z, zs, [0, 0, 0, 0, 0, 0, .04, .18, .40])
    thigh = np.maximum(0, 1 - calf - pelvis - spine)
    right = smooth(-side, side, x)
    W = np.zeros((len(P), 28))
    W[:, 0], W[:, 9] = pelvis, spine
    W[:, 1], W[:, 5], W[:, 2], W[:, 6] = thigh * (1 - right), thigh * right, calf * (1 - right), calf * right
    return W / W.sum(1, keepdims=True)


def cape_weights(P):
    """A cape hangs from the shoulders and follows the hips lower down."""
    z = P[:, 2]
    top = follow(P, "torso", 14, .03)
    W = np.zeros((len(P), 28))
    W[:, 11], W[:, 10], W[:, 0] = curve(z, [.3, .8, 1.1, 1.3], [.10, .25, .55, .8]), curve(z, [.3, .8, 1.1, 1.3], [.20, .35, .35, .2]), curve(z, [.3, .8, 1.1, 1.3], [.50, .40, .10, 0])
    k = curve(z, [.3, .75], [.2, 0]) if (z < .75).any() else 0 * z
    r = smooth(-.12, .12, P[:, 0])
    W[:, 1], W[:, 5] = k * (1 - r), k * r
    W /= W.sum(1, keepdims=True)
    m = smooth(1.12, 1.36, z)[:, None]
    return W * (1 - m) + top * m


def far_hit(tr, o, d, reach=.45, first=False):
    """Distance to the last (or first) surface along each ray, or nan."""
    O, D = np.broadcast_arrays(np.asarray(o, float), np.asarray(d, float))
    out = np.full(O.shape[:-1], np.nan)
    for i in np.ndindex(out.shape):
        a, v, run = Vector(O[i]), Vector(D[i]).normalized(), 0.0
        while run < reach:
            q = tr.ray_cast(a + v * run, v, reach - run)
            if q[0] is None:
                break
            run += q[3] + 1e-4
            out[i] = run
            if first:
                break
    return out


def patch(h, wrap):
    """Fills in rays that hit nothing from their neighbours."""
    h = h.copy()
    for _ in range(400):
        bad = ~np.isfinite(h)
        if not bad.any():
            break
        a = np.pad(h, 1, constant_values=np.nan)
        if wrap:
            a[1:-1, 0], a[1:-1, -1] = h[:, -2], h[:, 1]
        n = np.stack([a[:-2, 1:-1], a[2:, 1:-1], a[1:-1, :-2], a[1:-1, 2:]])
        c = np.isfinite(n).sum(0)
        h[bad & (c > 0)] = (np.nansum(n, 0) / np.maximum(c, 1))[bad & (c > 0)]
    return h


def blur(h, times=1, wrap=False, rows=True, cols=True):
    h = np.array(h, float)
    for _ in range(times):
        if rows:
            h[1:-1] = (h[:-2] + 2 * h[1:-1] + h[2:]) / 4
        if cols:
            if wrap:
                q = np.concatenate([h[:, -2:-1], h, h[:, 1:2]], 1)
                h = (q[:, :-2] + 2 * q[:, 1:-1] + q[:, 2:]) / 4
            else:
                h[:, 1:-1] = (h[:, :-2] + 2 * h[:, 1:-1] + h[:, 2:]) / 4
    return h


def drapey(h, times=4, wrap=True):
    """Cloth bridges over hollows instead of sinking into them."""
    for _ in range(times):
        h = np.maximum(h, blur(h, 2, wrap))
    return h


def nearest(tr, P):
    """The closest surface spot, its direction and how far outside it each point is."""
    Q, N, D = np.zeros_like(P), np.zeros_like(P), np.zeros(len(P))
    for i, p in enumerate(P):
        q, n, _, d = tr.find_nearest(Vector(p))
        Q[i], N[i] = q, n
        D[i] = d if (Vector(p) - q).dot(n) >= 0 else -d
    return Q, N, D


def clear(P, gap, tr=None, limit=.06):
    """Moves points out until they sit at least this far from a surface."""
    s = P.shape
    P = P.reshape(-1, 3).copy()
    gap = np.broadcast_to(gap, s[:-1]).ravel()
    for _ in range(3):
        _, N, D = nearest(tr or SKIN, P)
        P += N * np.clip(gap - D, 0, limit)[:, None]
    return P.reshape(s)


# ---------- grids round the body ----------

def turn(n, start=np.pi):
    """Angles once round, 0 is the front and it grows towards the wearer's right. Starts and ends at the back."""
    return np.linspace(-start, 2 * np.pi - start, n)


def torso_rays(rows, phi):
    """Rows up to 1.30 are heights. Above that they climb over the shoulders to the neck: 1.30 is level and 2.0 is straight up."""
    rows = np.asarray(rows, float)
    z = np.minimum(rows, 1.30)
    el = np.clip((rows - 1.30) / .70, 0, 1) * np.pi / 2
    y = curve(z, [.80, .95, 1.10, 1.30], [.0, .01, .035, .005]) - .02 * np.clip(el, 0, .6) / .6
    o = np.stack(np.broadcast_arrays(0.0, y[:, None], z[:, None] + 0 * phi), -1)
    d = np.stack(np.broadcast_arrays(np.sin(phi) * np.cos(el)[:, None], np.cos(phi) * np.cos(el)[:, None], np.sin(el)[:, None]), -1)
    return o, d


def round_torso(rows, phi, gap, tr=None, soft=4, wrap=True):
    """A layer wrapped round the chest and shoulders."""
    o, d = torso_rays(rows, phi)
    h = patch(far_hit(tr or TORSO, o, d), wrap)
    if soft:
        h = drapey(h, soft, wrap)
    return o + d * (h + gap)[..., None], o


def path(points, at):
    """Smoothly follows a list of points. Returns places and directions."""
    p = np.asarray(points, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    at = np.asarray(at, float) * s[-1]
    f = lambda q: np.stack([curve(np.clip(q, 0, s[-1]), s, p[:, k]) for k in range(3)], -1)
    d = f(at + .01) - f(at - .01)
    return f(at), d / np.linalg.norm(d, axis=-1, keepdims=True), s[-1]


ARM_LINE = [(.120, -.030, 1.450), (.186, -.034, 1.408), (.306, -.040, 1.330), (.427, -.044, 1.250), (.538, -.037, 1.180), (.650, -.030, 1.106), (.700, -.028, 1.070), (.735, -.026, 1.040)]
LEG_LINE = [(.090, .010, .930), (.108, .006, .780), (.124, -.004, .630), (.134, -.016, .500), (.147, -.036, .330), (.158, -.058, .200), (.164, -.070, .110)]


def round_limb(line, at, cols, gap, tr, soft=2, up=(0, 1.0, 0)):
    """A layer wrapped round an arm or leg. Column 0 faces away from `up` and the middle column faces it."""
    c, d, length = path(line, at)
    a = np.asarray(up, float) - d * (d @ np.asarray(up, float))[:, None]
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(d, a)
    t = np.linspace(-np.pi, np.pi, cols)
    R = np.cos(t)[None, :, None] * a[:, None] + np.sin(t)[None, :, None] * b[:, None]
    o = np.repeat(c[:, None], cols, 1)
    h = patch(far_hit(tr, o, R, .16), True)
    if soft:
        h = drapey(h, soft)
    return o + R * (h + gap)[..., None], o, length


# ---------- pieces ----------

class Part:
    """Some triangles with their place in a painted area."""
    def __init__(self, name, P, T, UV, region, item=None):
        self.name, self.P, self.T, self.UV, self.region, self.item = name, np.asarray(P, float), np.asarray(T, int), np.asarray(UV, float), region, item
        self.W = None
        self.C = np.zeros(len(self.P))
        self.baked = True
        self.shade()

    def shade(self):
        fn = np.cross(self.P[self.T[:, 1]] - self.P[self.T[:, 0]], self.P[self.T[:, 2]] - self.P[self.T[:, 0]])
        keep = np.linalg.norm(fn, axis=1) > 1e-11
        self.T, fn = self.T[keep], fn[keep]
        _, w = np.unique(np.round(self.P, 5), axis=0, return_inverse=True)
        w = w.ravel()
        n = np.zeros((w.max() + 1, 3))
        for k in range(3):
            np.add.at(n, w[self.T[:, k]], fn)
        n = n[w]
        self.N = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        return self

    def copy(self, **change):
        q = object.__new__(Part)
        q.__dict__.update({k: v.copy() if isinstance(v, np.ndarray) else v for k, v in self.__dict__.items()})
        q.__dict__.update(change)
        return q

    def flip(self):
        self.T, self.N = self.T[:, ::-1].copy(), -self.N
        return self

    def rig(self, how, **kw):
        self.W = how(self.P, **kw) if callable(how) else follow(self.P, how, **kw) if isinstance(how, str) else np.asarray(how)
        return self


REGIONS = {}


def region(name, wide, tall, weight=1.0, **fields):
    """A painted area. Sizes are in metres, weight gives it more or less detail."""
    assert name not in REGIONS, name
    assert np.isfinite([wide, tall]).all(), f"{name} has holes in it"
    REGIONS[name] = {"size": (wide, tall), "weight": weight, "fields": fields}


def triangles(r, c):
    i = np.arange(r * c).reshape(r, c)
    a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()
    q = (np.arange(len(a)) // (c - 1) + np.arange(len(a))) % 2 == 0
    return np.concatenate([np.stack([a, b, e], 1)[q], np.stack([a, e, d], 1)[q], np.stack([a, b, d], 1)[~q], np.stack([b, e, d], 1)[~q]])


def sheet(name, P, centre, area=None, weight=1.0, **fields):
    """A grid of points facing away from the centre, with its own painted area unless it shares one."""
    r, c = P.shape[:2]
    u, v = np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r))
    p = Part(name, P.reshape(-1, 3), triangles(r, c), np.stack([u.ravel(), v.ravel()], 1), area or name)
    if centre is not None:
        o = np.broadcast_to(np.asarray(centre, float), P.shape).reshape(-1, 3)
        if np.einsum("ij,ij->i", p.N, p.P - o).sum() < 0:
            p.flip()
    if (area or name) not in REGIONS:
        across, down = np.linalg.norm(np.diff(P, axis=1), axis=2), np.linalg.norm(np.diff(P, axis=0), axis=2)
        s = np.concatenate([np.zeros((r, 1)), np.cumsum(across, 1)], 1)
        s -= s[:, c // 2:c // 2 + 1]
        t = np.concatenate([np.zeros((1, c)), np.cumsum(down, 0)], 0)
        region(area or name, np.percentile(across.sum(1), 80), np.percentile(down.sum(0), 80), weight, P=P, S=s, D=t, **fields)
    p.grid = (r, c)
    return p


def tiled(name, P, centre, area, W, thick=0.0):
    """A grid of points covered with a repeating pattern, cut wherever the pattern starts again."""
    r, c = P.shape[:2]
    p = Part(name, P.reshape(-1, 3), triangles(r, c), np.zeros((r * c, 2)), area)
    o = np.broadcast_to(np.asarray(centre, float), P.shape).reshape(-1, 3)
    if np.einsum("ij,ij->i", p.N, p.P - o).sum() < 0:
        p.flip()
    s = np.concatenate([np.zeros((r, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
    s = s / np.maximum(s[:, -1:], 1e-9) * np.median(s[:, -1])
    t = np.concatenate([np.zeros((1, c)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
    p.UV = np.stack([s.ravel(), t.ravel()], 1)
    p.W = W(p.P) if callable(W) else follow(p.P, W) if isinstance(W, str) else W
    p.baked = False
    return p


def repeat(p):
    """Turns metres into places on the repeating picture. Done last, after any cutting."""
    w, h = REGIONS[p.region]["size"]
    out = []
    for i in range(int(np.floor(p.UV[:, 0].min() / w)), int(np.ceil(p.UV[:, 0].max() / w))):
        a = keep(p, p.UV[:, 0] - i * w, lambda q: (i + 1) * w - q.UV[:, 0])
        if a is None:
            continue
        for j in range(int(np.floor(a.UV[:, 1].min() / h)), int(np.ceil(a.UV[:, 1].max() / h))):
            b = keep(a, a.UV[:, 1] - j * h, lambda q: (j + 1) * h - q.UV[:, 1])
            if b is not None:
                b.UV = np.clip(b.UV / [w, h] - [i, j], .002, .998)
                out.append(b)
    q = join(p.name, out)
    q.baked = False
    return q


def keep(p, f, then=None):
    """Cuts by one line and then another. Returns nothing if nothing is left."""
    for g in (f, then):
        if g is None:
            continue
        g = g(p) if callable(g) else g
        g = np.where(np.abs(g) < 1e-6, 1e-6, g)
        if not (g[p.T] > 0).any():
            return None
        if not (g > 0).all():
            p = clip(p, g)
    return p


def mirror(p, name=None):
    """The same piece on the other side, sharing its picture."""
    q = p.copy(name=name or p.name + " left", baked=False)
    q.P, q.N, q.T = q.P * [-1, 1, 1], q.N * [-1, 1, 1], q.T[:, ::-1].copy()
    if q.W is not None:
        W = q.W.copy()
        for a, b in [(1, 5), (2, 6), (3, 7), (4, 8)] + [(k, k + 7) for k in range(14, 21)]:
            W[:, a], W[:, b] = q.W[:, b], q.W[:, a]
        q.W = W
    return q


def clip(p, f):
    """Cuts a piece cleanly along the line where f is 0 and keeps the side where it is positive."""
    f = np.where(np.abs(f) < 1e-6, 1e-6, f)
    ins = f[p.T] > 0
    n = ins.sum(1)
    T, new, made = [p.T[n == 3]], {}, []
    names = [k for k in ("P", "N", "UV", "W", "C") if getattr(p, k) is not None]

    def cross(a, b):
        key = (min(a, b), max(a, b))
        if key not in new:
            t = f[key[0]] / (f[key[0]] - f[key[1]])
            new[key] = len(p.P) + len(made)
            made.append((key[0], key[1], t))
        return new[key]

    extra = []
    for tri, s in zip(p.T[(n == 1) | (n == 2)], ins[(n == 1) | (n == 2)]):
        k = int(np.flatnonzero(s if s.sum() == 1 else ~s)[0])
        a, b, c = tri[k], tri[(k + 1) % 3], tri[(k + 2) % 3]
        ab, ac = cross(a, b), cross(a, c)
        extra += [(a, ab, ac)] if s.sum() == 1 else [(ab, b, c), (ab, c, ac)]
    q = p.copy()
    if made:
        i, j, t = np.array([m[0] for m in made]), np.array([m[1] for m in made]), np.array([m[2] for m in made])
        for k in names:
            A = getattr(p, k)
            w = t if A.ndim == 1 else t[:, None]
            setattr(q, k, np.concatenate([A, A[i] * (1 - w) + A[j] * w]))
        q.N /= np.maximum(np.linalg.norm(q.N, axis=1, keepdims=True), 1e-12)
        T.append(np.array(extra))
    T = np.concatenate(T)
    a, b, c = q.P[T[:, 0]], q.P[T[:, 1]], q.P[T[:, 2]]
    T = T[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 2e-9]
    use, back = np.unique(T, return_inverse=True)
    for k in names:
        setattr(q, k, getattr(q, k)[use])
    q.T = back.reshape(-1, 3)
    return q


def border(p):
    """The open edges of a piece as pairs of points."""
    _, w = np.unique(np.round(p.P, 5), axis=0, return_inverse=True)
    w = w.ravel()
    E = np.concatenate([p.T[:, [0, 1]], p.T[:, [1, 2]], p.T[:, [2, 0]]])
    have = set(map(tuple, w[E].tolist()))
    keep = np.array([(b, a) not in have and a != b for a, b in w[E].tolist()])
    return E[keep], w


def loops(p):
    """The open edges joined up into lines of points."""
    E, w = border(p)
    nxt = {}
    for a, b in E:
        nxt.setdefault(w[a], []).append((a, b))
    out = []
    while nxt:
        start = next(iter(nxt))
        at, line = start, []
        while at in nxt:
            a, b = nxt[at].pop()
            if not nxt[at]:
                del nxt[at]
            line.append(a)
            at = w[b]
            last = b
        out.append((np.array(line + [last]), at == start))
    return out


def edge(p, thick, inside=True, area=None, scale=1.0):
    """Gives cloth a visible thickness: a rim along its open edges and, if wanted, the inside face."""
    E, _ = border(p)
    a, b = E[:, 0], E[:, 1]
    P = np.concatenate([p.P[a], p.P[b], p.P[b] - p.N[b] * thick, p.P[a] - p.N[a] * thick])
    n = len(E)
    i = np.arange(n)
    rim = p.copy(name=p.name + " edge", P=P, UV=p.UV[np.concatenate([a, b, b, a])], C=p.C[np.concatenate([a, b, b, a])], T=np.concatenate([np.stack([i, i + 3 * n, i + n], 1), np.stack([i + n, i + 3 * n, i + 2 * n], 1)]), baked=False)
    rim.W = None if p.W is None else p.W[np.concatenate([a, b, b, a])]
    rim.shade()
    if not inside:
        return [rim]
    q = p.copy(name=p.name + " inside", baked=False)
    q.P = p.P - p.N * thick
    q.flip()
    if area:
        q.region = area
        q.UV = swatch_uv(area, q.P[:, 0] + q.P[:, 1] * .6, q.P[:, 2], scale)
    return [rim, q]


def inside(P, thick, area, W, name="inside", every=2, scale=1.0):
    """A plainer copy of a sheet that faces the other way, for looking at from below."""
    r, c = [np.unique(np.concatenate([np.arange(0, n, e), [n - 1]])) for n, e in zip(P.shape[:2], every if isinstance(every, tuple) else (every, every))]
    Q = P[np.ix_(r, c)]
    p = Part(name, Q.reshape(-1, 3), triangles(len(r), len(c)), np.zeros((len(r) * len(c), 2)), area)
    p.P = p.P - p.N * thick
    p.UV = swatch_uv(area, p.P[:, 0] + p.P[:, 1] * .6, p.P[:, 2], scale)
    p.baked = False
    p.grid = (r, c)
    return p.flip().rig(W)


def swatch_uv(name, s, t, scale=1.0):
    """Lays metres onto a plain painted area, folding back at its borders."""
    w, h = REGIONS[name]["size"]
    fold = lambda x: np.abs((x + 1) % 2 - 1)
    return np.stack([fold(np.asarray(s) * scale / w), fold(np.asarray(t) * scale / h)], -1) * .96 + .02


def tube(name, line, radius, area, sides=6, closed=False, W=None, flat=1.0, normal=None, twist=0.0, C=None):
    """A cord along a line of points."""
    L = np.asarray(line, float)
    d = np.gradient(L, axis=0)
    if closed:
        d[0] = d[-1] = L[1] - L[-2]
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    n = np.asarray(normal, float) if normal is not None else np.cross(d, [0.03, .02, 1.0])
    n = np.broadcast_to(n, L.shape)
    n = n - d * np.einsum("ij,ij->i", n, d)[:, None]
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    b = np.cross(d, n)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
    t = np.linspace(0, 2 * np.pi, sides + 1)[None] + twist * s[:, None]
    r = np.broadcast_to(radius, len(L))[:, None, None]
    P = L[:, None] + r * (np.cos(t)[..., None] * n[:, None] * flat + np.sin(t)[..., None] * b[:, None])
    p = Part(name, P.reshape(-1, 3), triangles(len(L), sides + 1), swatch_uv(area, np.repeat(np.linspace(0, 1, sides + 1)[None] * 6 * float(np.mean(radius)), len(L), 0).ravel(), np.repeat(s[:, None], sides + 1, 1).ravel()), area)
    if np.einsum("ij,ij->i", p.N, p.P - np.repeat(L, sides + 1, 0)).sum() < 0:
        p.flip()
    p.baked = False
    if W is not None:
        p.W = np.repeat(W, sides + 1, 0)
    if C is not None:
        p.C = np.repeat(C, sides + 1)
    return p


def piping(p, radius, area, out=.0, which=None, step=.020, sides=4, **kw):
    """A cord sewn along the open edges of a piece."""
    made = []
    for ids, closed in loops(p):
        P, N = p.P[ids] + p.N[ids] * out, p.N[ids]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        if s[-1] < .04 or (which and not which(P)):
            continue
        at = np.linspace(0, s[-1], max(8, int(s[-1] / step)))
        mix = lambda A: np.stack([np.interp(at, s, A[:, k]) for k in range(A.shape[1])], 1)
        Q = mix(P)
        if closed:
            Q[-1] = Q[0]
        Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
        made.append(tube(p.name + " trim", Q, radius, area, sides=sides, closed=closed, W=None if p.W is None else mix(p.W[ids]), normal=mix(N), C=np.interp(at, s, p.C[ids]), **kw))
    return made


def frame(n, up=(0, 0, 1.0)):
    n = np.asarray(n, float) / np.linalg.norm(n)
    u = np.asarray(up, float) - n * np.dot(up, n)
    u /= np.linalg.norm(u)
    return np.cross(u, n), u, n


def stud(at, normal, radius, height, area, sides=7, rings=((1.0, -.3), (.85, .55), (0, 1.0))):
    x, y, n = frame(normal, (0, .1, 1.0) if abs(normal[2]) < .9 * np.linalg.norm(normal) else (0, 1.0, 0))
    t = np.linspace(0, 2 * np.pi, sides + 1)
    P = np.stack([at + radius * r * (np.cos(t)[:, None] * x + np.sin(t)[:, None] * y) + n * height * h for r, h in rings])
    uv = np.stack([swatch_uv(area, .012 + radius * r * np.cos(t), .012 + radius * r * np.sin(t)) for r, h in rings])
    p = Part("stud", P.reshape(-1, 3), triangles(len(rings), sides + 1), uv.reshape(-1, 2), area)
    if (p.N @ n).sum() < 0:
        p.flip()
    p.baked = False
    return p


def plate(name, outline, at, normal, up, thick, area=None, bevel=.0015, bend=None, weight=1.0, layers=None):
    """A flat shape with bevelled sides, like a buckle or a badge. The outline is in metres and runs round once."""
    x, y, n = frame(normal, up)
    O = np.asarray(outline, float)
    c = O.mean(0)
    size = np.abs(O - c).max(0)
    rows = [(1.0, -.4 * thick), (1.0, thick - bevel), (None, thick)] if layers is None else layers
    rings, uvs = [], []
    for k, h in rows + [(0.0, rows[-1][1])]:
        q = O + (c - O) / np.maximum(np.linalg.norm(c - O, axis=1, keepdims=True), 1e-9) * bevel if k is None else c + (O - c) * k
        z = h + (0 if bend is None else bend(q))
        rings.append(at + q[:, :1] * x + q[:, 1:] * y + np.broadcast_to(z, len(q))[:, None] * n)
        uvs.append((q - c) / (2 * size) * .94 + .5)
    P, uv = np.stack(rings), np.stack(uvs)
    uv[..., 1] = 1 - uv[..., 1]
    p = Part(name, P.reshape(-1, 3), triangles(len(P), len(O)), uv.reshape(-1, 2), area or name)
    if (p.N @ n).sum() < 0:
        p.flip()
    if (area or name) not in REGIONS:
        region(area or name, 2 * size[0] / .94, 2 * size[1] / .94, weight)
    else:
        p.baked = False
    return p


def hoop(at, normal, big, small, area, sides=6, count=16, squash=(1.0, 1.0), up=(0, 0, 1.0)):
    x, y, n = frame(normal, up)
    t = np.linspace(0, 2 * np.pi, count + 1)
    L = np.asarray(at) + big * (np.cos(t)[:, None] * x * squash[0] + np.sin(t)[:, None] * y * squash[1])
    return tube("ring", L, small, area, sides, True, normal=n)


def strap(name, line, wide, thick, tr, area=None, cols=5, closed=False, lift=.0, weight=1.0, step=.018, sides=None, ends=True):
    """A flat strap laid over a surface. The line only has to be near it."""
    L = np.asarray(line, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
    at = np.linspace(0, s[-1], max(6, int(s[-1] / step)))
    L = np.stack([curve(at, s, L[:, k]) for k in range(3)], 1)
    Q, N, _ = nearest(tr, L)
    N = blur(N, 3, closed, rows=True, cols=False) if not closed else blur(N.T, 3, True, rows=False).T
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    d = np.gradient(Q, axis=0) + .05 * np.gradient(L, axis=0)
    if closed:
        d[0] = d[-1] = Q[1] - Q[-2]
    side = np.cross(d, N)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    wide = np.interp(np.linspace(0, 1, len(L)), np.linspace(0, 1, np.size(wide)), np.ravel(wide)) if np.ndim(wide) else np.full(len(L), wide)
    k = np.linspace(-1, 1, cols)
    base = Q[:, None] + side[:, None] * (k[None] * wide[:, None] / 2)[..., None]
    # Every strand is pushed out to the surface, then evened so the strap stays flat.
    h = far_hit(tr, base - N[:, None] * .03, np.repeat(N[:, None], cols, 1), .075)
    h = np.where(np.isfinite(h), h, .03) - .03
    h = np.maximum(h, blur(h, 2)) * .5 + h.max(1, keepdims=True) * .5
    h = blur(h, 2, cols=False)
    if closed:
        h[0] = h[-1] = (h[0] + h[-1]) / 2
    top = base + N[:, None] * (h + lift + thick)[..., None]
    low = lambda j: base[:, j:j + 1] + N[:, None] * (h[:, j:j + 1] + lift - .002)[..., None]
    P = np.concatenate([low(0), top, low(cols - 1)], 1)
    if closed:
        P[-1] = P[0]
    return sheet(name, np.swapaxes(P, 0, 1), np.swapaxes(np.repeat((Q - N * .05)[:, None], cols + 2, 1), 0, 1), area, weight)


def join(name, parts, item=None):
    """Puts pieces that share a picture into one piece."""
    n = np.cumsum([0] + [len(p.P) for p in parts])
    q = parts[0].copy(name=name, item=item or parts[0].item)
    for k in ("P", "N", "UV", "W", "C"):
        setattr(q, k, None if getattr(parts[0], k) is None else np.concatenate([getattr(p, k) for p in parts]))
    q.T = np.concatenate([p.T + s for p, s in zip(parts, n)])
    return q


# ---------- moving cloth ----------

def drape(P, pin, solids, frames=60, bend=6.0, gap=.006, mass=.35, wrap=False, goal=None, shrink=0.0, stiff=30, friction=8, selfhit=True, thick=.004):
    """Lets a sheet of cloth fall over other shapes. pin holds each row or point from 0 (free) to 1 (fixed)."""
    r, c = P.shape[:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)

    def add(name, V, F):
        m = bpy.data.meshes.new(name)
        m.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist())
        m.update()
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        return o

    i = np.arange(r * c).reshape(r, c)
    if wrap:
        i = i.copy()
        i[:, -1] = i[:, 0]
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    o = add("cloth", P.reshape(-1, 3), F)
    for k, (V, T) in enumerate(solids):
        s = add(f"solid{k}", V, T)
        s.modifiers.new("hit", "COLLISION")
        s.collision.thickness_outer = gap
        s.collision.cloth_friction = friction
    g = o.vertex_groups.new(name="pin")
    pin = np.broadcast_to(np.asarray(pin, float), (r, c)) if np.ndim(pin) == 2 else np.repeat(np.asarray(pin, float)[:, None], c, 1)
    for level in np.unique(pin.round(2)):
        if level > 0:
            g.add(i[pin.round(2) == level].ravel().tolist(), float(level), "REPLACE")
    m = o.modifiers.new("cloth", "CLOTH")
    s = m.settings
    s.quality, s.mass, s.air_damping = 8, mass, 2.0
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness, s.bending_damping = stiff / 3, bend, 1.0
    s.tension_damping = s.compression_damping = 10
    s.vertex_group_mass, s.pin_stiffness = "pin", 5
    s.shrink_min = shrink
    q = m.collision_settings
    q.collision_quality, q.distance_min, q.use_self_collision, q.self_distance_min = 4, thick, selfhit, thick
    m.point_cache.frame_end = frames
    sc = bpy.context.scene
    sc.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    Q = np.empty(len(e.vertices) * 3)
    e.vertices.foreach_get("co", Q)
    Q = Q.reshape(r, c, 3)
    if wrap:
        Q[:, -1] = Q[:, 0]
    return Q


def body_solid(arms=False, grow=0.0):
    keep = (FG != 3) if arms else ((FG != 1) & (FG != 3) & (FARM < .45))
    F = BF[keep]
    use, back = np.unique(F, return_inverse=True)
    P = BP[use]
    if grow:
        fn = np.cross(BP[BF[:, 1]] - BP[BF[:, 0]], BP[BF[:, 2]] - BP[BF[:, 0]])
        N = np.zeros_like(BP)
        for k in range(3):
            np.add.at(N, BF[:, k], fn)
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
        P = P + N[use] * grow
    return P, back.reshape(-1, 3)


# ---------- finishing ----------

def finish(name, items, size=2048, light=(.50, .22, .09), quick=False, swap=None):
    """Lays out the picture, works out the soft shadows, makes the far-away versions and saves everything.
    swap gives an item its own lighter pieces: the pieces they replace and a list for each distance."""
    swap = swap or {}
    place = pack({k: (v["size"], v["weight"]) for k, v in REGIONS.items()}, size)
    save = {"size": size, "body": np.array(BODY), "items": np.array(list(items)), "regions": np.array(list(REGIONS))}
    for k, v in REGIONS.items():
        save[f"box|{k}"], save[f"metres|{k}"] = np.array(place[k]), np.array(v["size"])
        for f, a in v["fields"].items():
            save[f"field|{k}|{f}"] = np.asarray(a, np.float32)
    every = []

    def settle(parts):
        """Joins pieces into the lists of points the game needs."""
        flat = []
        for p in parts:
            flat += p if isinstance(p, list) else [p]
        for p in flat:
            assert p.W is not None, f"{p.name} has no bones"
            x, y, w, h = place[p.region]
            p.fin = np.stack([(x + 2 + np.clip(p.UV[:, 0], 0, 1) * (w - 4)) / size, (y + 2 + np.clip(p.UV[:, 1], 0, 1) * (h - 4)) / size], 1)
        n = np.cumsum([0] + [len(p.P) for p in flat])
        g = lambda k: np.concatenate([getattr(p, k) for p in flat])
        W = g("W")
        W = np.where(W >= np.sort(W, axis=1)[:, -4:-3], W, 0)
        W[W < .02] = 0
        d = {"P": g("P"), "N": g("N"), "UV": g("fin"), "T": np.concatenate([p.T + s for p, s in zip(flat, n)]), "W": W / W.sum(1, keepdims=True), "C": np.clip(g("C"), 0, 1),
             "bake": np.concatenate([np.full(len(p.T), p.baked) for p in flat])}
        return d, flat
    for item, parts in items.items():
        d, flat = settle(parts)
        print(f"{item}: {len(d['T'])} triangles, z {d['P'][:, 2].min():.3f} to {d['P'][:, 2].max():.3f}")
        by = {}
        for p in flat:
            by[p.name] = by.get(p.name, 0) + len(p.T)
        print("   ", ", ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda q: -q[1])[:9]))
        every.append(d)
        for k, a in d.items():
            save[f"{item}|{k}"] = a
    old = os.path.join(HERE, "local", name + ".shadow.npy")
    if quick and os.path.exists(old):
        os.remove(old)
    if not quick:
        shadows(name, every, size)
        for item, d in zip(items, every):
            if item in swap:
                old = [id(p) for p in swap[item][0]]
                d = settle([p for p in items[item] if id(p) not in old])[0]
            for level, ratio in enumerate(light, 1):
                less = simpler(d, ratio)
                if item in swap:
                    more = settle(swap[item][1][level - 1])[0]
                    more["T"] = more["T"] + len(less["P"])
                    less = {k: np.concatenate([less[k], more[k]]) for k in less}
                    print(f"    with its own pieces: {len(less['T'])}")
                for k, a in less.items():
                    save[f"{item}.lod{level}|{k}"] = a
    np.savez(os.path.join(HERE, "local", name + ".shape.npz"), **save)


def simple_mesh(P, T, uv=None):
    m = bpy.data.meshes.new("m")
    m.from_pydata(P.tolist(), [], T.tolist())
    if uv is not None:
        m.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[T].astype(np.float32).ravel())
    m.shade_smooth()
    o = bpy.data.objects.new("m", m)
    bpy.context.collection.objects.link(o)
    return o


def shadows(name, every, size):
    """Bakes how much light reaches each spot into a picture."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 24, False
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.light_settings.distance = .10
    img = bpy.data.images.new("ao", size // 2, size // 2)
    img.generated_color = (1, 1, 1, 1)
    mat = bpy.data.materials.new("m")
    mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    mat.node_tree.nodes.active = node
    n = np.cumsum([0] + [len(d["P"]) for d in every])
    P, UV = np.concatenate([d["P"] for d in every]), np.concatenate([d["UV"] for d in every])
    T, on = np.concatenate([d["T"] + s for d, s in zip(every, n)]), np.concatenate([d["bake"] for d in every])
    UV = np.stack([UV[:, 0], 1 - UV[:, 1]], 1)
    simple_mesh(P, T[~on]) if (~on).any() else None
    simple_mesh(BP, BF)
    o = simple_mesh(P, T[on], UV)
    o.data.materials.append(mat)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.bake(type="AO", margin=6, use_clear=False)
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    np.save(os.path.join(HERE, "local", name + ".shadow.npy"), a.reshape(img.size[1], img.size[0], 4)[::-1, :, 0].astype(np.float16))


def simpler(d, ratio):
    P, back = np.unique(np.round(d["P"], 5), axis=0, return_inverse=True)
    back = back.ravel()
    W, C = np.zeros((len(P), 28)), np.zeros(len(P))
    W[back], C[back] = d["W"], d["C"]
    T = back[d["T"]]
    good = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    _, once = np.unique(np.sort(T, 1), axis=0, return_index=True)
    single = np.zeros(len(T), bool)
    single[once] = True
    T, src = T[good & single], d["T"][good & single]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = bpy.data.meshes.new("m")
    m.from_pydata(P.tolist(), [], T.tolist())
    m.uv_layers.new(name="UVMap").data.foreach_set("uv", d["UV"][src].astype(np.float32).ravel())
    o = bpy.data.objects.new("m", m)
    bpy.context.collection.objects.link(o)
    mod = o.modifiers.new("less", "DECIMATE")
    mod.ratio, mod.use_collapse_triangulate = ratio, True
    q = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    get = lambda src, what, n, kind=np.float32: (lambda a: (src.foreach_get(what, a), a)[1])(np.empty(len(src) * n, kind)).reshape(-1, n)
    p, no = get(q.vertices, "co", 3).astype(float), get(q.vertices, "normal", 3)
    idx, uv = get(q.loops, "vertex_index", 1, np.int32).ravel(), get(q.uv_layers[0].data, "uv", 2)
    k = KDTree(len(P))
    for i, v in enumerate(P):
        k.insert(Vector(v), i)
    k.balance()
    near = np.array([k.find(Vector(v))[1] for v in p])
    print(f"    lighter version: {len(idx) // 3}")
    return {"P": p[idx], "N": no[idx], "UV": np.clip(uv, 0, 1), "T": np.arange(len(idx)).reshape(-1, 3), "W": W[near][idx], "C": C[near][idx]}
