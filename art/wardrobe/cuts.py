"""Ready-made garment pieces built from the tools in shapes.py."""
from shapes import *  # noqa: F401,F403
from shapes import ARM, ARM_LINE, BF, BP, FG, LEG, LEG_LINE, MID, TORSO
import numpy as np

_a = np.linspace(0, 1, 400)
ARM_X, LEG_Z = path(ARM_LINE, _a)[0][:, 0], path(LEG_LINE, _a)[0][:, 2]
arm_at = lambda x: np.interp(x, ARM_X, _a)
leg_at = lambda z: np.interp(-np.asarray(z), -LEG_Z, _a)
# The foot path bends from the shin down to the toes.
FOOT_LINE = [(.134, -.020, .470), (.147, -.036, .330), (.156, -.056, .210), (.162, -.062, .140), (.166, -.034, .082), (.172, .024, .052), (.178, .085, .042), (.182, .135, .034), (.184, .168, .030)]


def torso(rows, gap, cols=49, soft=4, tr=None, start=np.pi):
    """Points of a layer round the chest. Rows run from the neck down."""
    gap = np.asarray(gap, float)
    return round_torso(rows, turn(cols, start), gap[:, None] if gap.ndim == 1 else gap, tr, soft)


def armhole(P, at=.172, r=.080, s=None):
    """Positive on the chest side of the armholes."""
    f = np.full(len(P), np.inf)
    for side in ((1, -1) if s is None else (s,)):
        a = np.array([.83 * side, 0, -.555])
        c = np.array([at * side, -.033, 1.418])
        along = (P - c) @ a
        across = np.linalg.norm(P - c - along[:, None] * a, axis=1)
        f = np.minimum(f, np.maximum(-along, across - r))
    return f


def neckline(P, front, side, back, deep=.0):
    """Positive outside a neck opening. Front, side and back are heights where the edge sits."""
    a = np.arctan2(P[:, 0], P[:, 1] + .01)
    h = curve(np.abs(a), [0, .5, 1.5, 2.4, np.pi], [front, front + deep, side, back, back])
    return h - P[:, 2]


def arm_part(name, x0, x1, gap, rows=9, cols=15, soft=2, bell=None, tr=None, up=(0, 0, 1.0), **kw):
    """A tube on the right arm. Gap can change along its length."""
    x = np.linspace(x0, x1, rows)
    g = np.asarray(gap(x) if callable(gap) else np.full(rows, gap), float)[:, None]
    P, o, _ = round_limb(ARM_LINE, arm_at(x), cols, g, tr or ARM[1], soft, up)
    return P, o


def leg_part(z0, z1, gap, rows=16, cols=19, soft=2):
    z = np.linspace(z0, z1, rows)
    g = np.asarray(gap(z) if callable(gap) else np.full(rows, gap), float)
    P, o, _ = round_limb(LEG_LINE, leg_at(z), cols, g[:, None] if g.ndim == 1 else g, LEG[1], soft, (0, 1.0, 0))
    return P, o


def trousers(gap, top=.925, low=.335, rows=20, cols=21, folds=None, area="trousers", weight=.8):
    """Both legs. They meet in the middle and the skirt or belt hides the top."""
    P, o = leg_part(top, low, gap, rows, cols)
    if folds is not None:
        d = P - o
        n = d / np.linalg.norm(d, axis=2, keepdims=True)
        P = P + n * folds(P, np.linspace(-np.pi, np.pi, cols)[None])[..., None]
    P[..., 0] = np.maximum(P[..., 0], -.004 + .0 * P[..., 0])
    p = sheet(area, P, o, weight=weight, wrap=1)
    p.rig("legs")
    return [p, mirror(p)]


def boots(gap, top=.40, rows=22, cols=17, area="boot", sole=.013, weight=1.0, toe=.012, shaft=None):
    """A boot built along a path from the shin to the toes."""
    f = path(FOOT_LINE, _a)[0]
    first = np.interp(-top, -f[:, 2], _a)
    at = np.concatenate([np.linspace(first, .60, rows // 2, endpoint=False), np.linspace(.60, .985, rows - rows // 2)])
    g = np.asarray(gap(at) if callable(gap) else np.full(rows, gap), float)
    P, o, _ = round_limb(FOOT_LINE, at, cols, g[:, None], LEG[1], 2, (0, 1.0, 1.0))
    P[-1] = P[-1] * .96 + P[-1].mean(0) * .04
    # Close the toe with two shrinking rings.
    c = P[-1].mean(0)
    P = np.concatenate([P, [c + (P[-1] - c) * .72 + [0, toe * .75, 0], c + (P[-1] - c) * .30 + [0, toe, 0], c + (P[-1] - c) * .01 + [0, toe, 0]]])
    o = np.concatenate([o, np.repeat(o[-1:], 3, 0)])
    foot = P[..., 2] < .10
    P[..., 2] = np.where(foot, np.maximum(P[..., 2], -.002), P[..., 2])
    if shaft is not None:
        P = shaft(P, o)
    p = sheet(area, P, o, weight=weight, wrap=1)
    p.rig("leg1", count=8)
    parts = [p, mirror(p)]
    if sole:
        parts += [q for q in soles(p, sole)]
    return parts


def hull(p):
    """The outline of a set of flat points."""
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    turn2 = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    half = []
    for q in (p, p[::-1]):
        h = []
        for v in q:
            while len(h) > 1 and turn2(h[-2], h[-1], v) <= 0:
                h.pop()
            h.append(v)
        half += h[:-1]
    return np.array(half + half[:1])


def resample(line, n):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    at = np.linspace(0, s[-1], n)
    return np.stack([np.interp(at, s, line[:, k]) for k in range(line.shape[1])], 1)


def soles(boot, high, out=.006, area="sole"):
    """A flat sole that follows the outline of the boot."""
    P = boot.P[(boot.P[:, 2] < .045)]
    ring = resample(hull(P[:, :2]), 33)
    n, c = 32, ring[:-1].mean(0)
    d = ring - c
    ring = ring + d / np.linalg.norm(d, axis=1, keepdims=True) * out
    lay = [(1, high), (1.0, -.004), (.93, -.005), (0, -.005)]
    G = np.stack([np.concatenate([c + (ring - c) * k, np.full((n + 1, 1), z)], 1) for k, z in lay])
    G = np.concatenate([np.concatenate([c + (ring - c) * .90, np.full((n + 1, 1), high - .005)], 1)[None], G])
    if area not in REGIONS:
        region(area, .10, .10, .8)
    p = Part("sole", G.reshape(-1, 3), triangles(len(G), n + 1), swatch_uv(area, G[..., 0].ravel() * 1.0 + .02, G[..., 1].ravel()), area)
    if (p.N * (p.P - [c[0], c[1], .02])).sum() < 0:
        p.flip()
    p.baked = False
    p.rig("leg1", count=8)
    return [p, mirror(p)]


HAND_LINE = [(.590, -.035, 1.147), (.620, -.031, 1.126), (.650, -.018, 1.109), (.680, -.010, 1.077), (.700, -.007, 1.055), (.722, -.005, 1.033)]


def glove(gap=.0055, start=.10, end=.90, cols=25, rows=13, area="glove", weight=1.2, thumb=.054):
    """Covers the hand up to the knuckles and leaves the fingers free, so every grip in the game still works."""
    P, o, _ = round_limb(HAND_LINE, np.linspace(start, end, rows), cols, 0, ARM[1], 0, (0, 0, 1.0))
    d = P - o
    r = np.linalg.norm(d, axis=2)
    # The thumb goes through a hole instead of being wrapped.
    lim = np.minimum(r, thumb)
    lim = np.maximum(lim, blur(lim, 1, True))
    P = o + d / r[..., None] * (lim + gap)[..., None]
    P = clear(P, gap, ARM[1], .012)
    P[:, -1] = P[:, 0]
    p = sheet(area, P, o, weight=weight, wrap=1)
    p.rig("arm1", count=5, soft=.004)
    # The hole follows the thumb.
    a, b = np.array([.668, .022, 1.085]), np.array([.703, .072, 1.022])
    d = (b - a) / np.linalg.norm(b - a)
    t = (p.P - a) @ d
    return clip(p, np.linalg.norm(p.P - a - np.maximum(t, 0)[:, None] * d, axis=1) - .026)


def skirt(top, low, wide=1.35, cols=73, rows=22, open_front=.02, waist=None, solids=(), bend=8, frames=50, flare=.10, folds=9, seed=1, mass=.4, gap=.008, pinned=2, tr=None, ripple=.016):
    """A skirt that hangs from the waist and is open at the front. It is dropped over the body so it falls like cloth."""
    phi = turn(cols, 0) * (1 - open_front / np.pi) + open_front
    z = np.linspace(top, low, rows)
    from shapes import LEGS, TORSO
    base = round_torso([top], phi, waist if waist is not None else .02, tr or TORSO, 3, True)[0][0]
    k = (z - top) / (low - top)
    c = np.array([0, .01, 0])
    dr = base - [0, 0, top] - c
    size = np.linalg.norm(dr[:, :2], axis=1)
    size = np.where(np.isfinite(size), size, np.nanmedian(size))
    way = np.stack([np.sin(phi), np.cos(phi)], 1)
    rng = np.random.default_rng(seed)
    wave = sum(np.sin(phi * n + rng.random() * 6.28) * a for n, a in ((folds, .6), (folds * 1.6, .3), (folds * .5, .4)))
    r = size[None] + flare * k[:, None] + smooth(.0, .5, k)[:, None] * ripple * wave[None] + .012 * smooth(0, .15, k)[:, None]
    P = np.stack([c[0] + r * way[:, 0], c[1] + r * way[:, 1], np.repeat(z[:, None], cols, 1)], -1)
    pin = np.where(np.arange(rows) < pinned, 1.0, 0)
    body = body_solid(grow=.004)
    Q = drape(P, pin, [body, *solids], frames, bend, gap, mass)
    return Q, P


def solid(parts):
    """Joins pieces into something cloth can fall on."""
    n = np.cumsum([0] + [len(p.P) for p in parts])
    P = np.concatenate([p.P for p in parts])
    P, back = np.unique(np.round(P, 5), axis=0, return_inverse=True)
    T = back.ravel()[np.concatenate([p.T + s for p, s in zip(parts, n)])]
    return P, T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]


def waist_line(z, gap=.02, count=61, start=0.0, end=2 * np.pi, tr=None):
    """Points round the waist, starting at the front. z can change with the angle."""
    a = np.linspace(start, end, count)
    h = z(a) if callable(z) else np.full(count, z)
    out = []
    for t, q in zip(a, h):
        out.append(round_torso([q], np.array([t, t + .02]), gap, tr, 0, False)[0][0, 0])
    P = np.array(out)
    bad = ~np.isfinite(P).all(1)
    if bad.any():
        for k in range(3):
            P[bad, k] = np.interp(a[bad], a[~bad], P[~bad, k])
    return P


def cape_sheet(neck, edge_line, back_line, rows=28, cols=49, folds=6, gap=.040, seed=3, ripple=.020, neat=1.0):
    """The starting shape of a cape. It runs from a line round the neck, over the shoulders and down behind the arms."""
    n, k, u = np.asarray(neck, float), np.linspace(0, 1, rows), np.linspace(-1, 1, cols)
    top, _, _ = path(n, (u + 1) / 2)
    e, _, _ = path(edge_line, k)
    c, _, _ = path(back_line, k)
    rng = np.random.default_rng(seed)
    ang = rng.random(4) * 6.28
    f = np.sin(np.abs(u) * np.pi / 2 * neat) / np.sin(np.pi / 2 * neat)
    P = np.zeros((rows, cols, 3))
    for r, q in enumerate(k):
        g = np.stack([np.sign(u) * f * e[r, 0], c[r, 1] + (e[r, 1] - c[r, 1]) * np.abs(u) ** 2.2, c[r, 2] + (e[r, 2] - c[r, 2]) * np.abs(u) ** 1.6], 1)
        g[:, 1] += ripple * (1 - np.abs(u) ** 5) * smooth(.15, .6, q) * (np.cos(u * folds * np.pi + 1) + .5 * np.cos(np.abs(u) * folds * 1.7 * np.pi + ang[1]))
        m = smooth(0, .13, q)
        P[r] = top * (1 - m) + g * m
    for _ in range(8):
        Q = blur(P, 2)
        P = np.where((np.arange(rows) < 14)[:, None, None], Q, P)
        P[1:14] = clear(P[1:14], gap * smooth(0, .12, k[1:14])[:, None] + .012)
    return P, top


def hang(P, pinned=1, frames=50, bend=4.0, gap=.012, mass=.35, grow=.026, extra=(), even=1.0, iron=8, over=None, tidy=0.0, mid=.40, **kw):
    """Lets a cape settle. The two halves are evened out so it hangs straight, with small differences left in."""
    pin = np.where(np.arange(len(P)) < pinned, 1.0, 0)
    Q = drape(P, pin, [body_solid(True, grow), *extra], frames, bend, gap, mass, friction=30, **kw)
    Q = Q * (1 - even / 2) + Q[:, ::-1] * [-1, 1, 1] * even / 2
    # Irons out kinks over the shoulders while keeping clear of the body.
    m = (smooth(.46, .22, np.linspace(0, 1, len(P))) * (np.arange(len(P)) >= pinned))[:, None, None]
    for _ in range(iron):
        Q = Q * (1 - m) + blur(Q, 3) * m
        r = int((m > 0).sum()) + 1
        Q[pinned:r] = clear(Q[pinned:r], grow * m[pinned:r, :, 0] + .010, tr=over)
    # The front edges hang straight instead of curling into themselves.
    e = smooth(.68, .92, np.abs(np.linspace(-1, 1, P.shape[1])))[None, :, None] * smooth(.34, .55, np.linspace(0, 1, len(P)))[:, None, None]
    for _ in range(iron):
        Q = Q * (1 - e) + blur(Q, 2) * e
    if tidy:
        # Both front edges are laid out by hand: outwards, then curving a little forwards.
        n = P.shape[1]
        u = np.linspace(-1, 1, n)
        i, j = np.searchsorted(u, -mid), n - 1 - np.searchsorted(u, -mid)
        down = np.linspace(0, 1, len(P))
        m = smooth(.26, .46, down)
        for side, c in ((-1, i), (1, j)):
            s = np.clip((u * side - mid) / (1 - mid), 0, 1)
            wide = tidy * (.45 + .55 * smooth(.3, 1, down))[:, None]
            base = np.stack([np.convolve(np.pad(Q[:, c, k], 4, 'edge'), np.ones(9) / 9, 'valid') for k in range(3)], 1)[:, None]
            goal = base + np.stack([side * wide * np.sin(s * 1.25)[None], wide * (((1 - np.cos(s * 1.25)) * 1.1)[None] + .12 * down[:, None] * np.sin(s * 14)[None]), 0 * wide * s[None]], -1)
            goal[..., 2] = Q[..., 2] * .3 + base[..., 2] * .7
            w = (m[:, None] * smooth(0, .15, s)[None])[..., None]
            Q = Q * (1 - w) + goal * w
        r = int(len(P) * .26)
        Q[r:] = clear(Q[r:], .030)
    k = smooth(.25, 1, np.linspace(0, 1, len(P)))[:, None]
    Q[..., 1] += k * .008 * np.sin(Q[..., 0] * 17 + 2 * k + 1)
    Q[..., 2] += k * .010 * np.sin(Q[..., 0] * 7 + .6)
    return Q


def both(*parts):
    """Every piece together with its copy on the other side."""
    out = []
    for p in parts:
        for q in p if isinstance(p, list) else [p]:
            out += [q, mirror(q)]
    return out


def ring_strap(name, x, wide, thick, on, area, line=ARM_LINE, reach=.06, cols=4, tilt=0.0, bones="arm1", step=.018, lift=.0):
    """A strap round the right arm at one spot along it."""
    c, d, _ = path(line, [float(arm_at(x))])
    t = np.linspace(0, 2 * np.pi, 25)
    a = np.cross(d[0], [0, 1.0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(d[0], a)
    r = strap(name, c[0] + reach * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b) + tilt * np.cos(t)[:, None] * d[0], wide, thick, on, area, cols, True, step=step, lift=lift)
    return r.rig(bones, count=12, soft=.015)


def on_surface(tr, p, out=0.0):
    """The spot on a surface closest to a point, and which way it faces."""
    q, n, _ = nearest(tr, np.asarray(p, float)[None])
    return q[0] + n[0] * out, n[0]


def fixed(p, where="torso", count=16):
    """Moves a whole piece as one with the body near its middle."""
    return p.rig(lambda P: np.repeat(follow(P.mean(0)[None], where, count, .03), len(P), 0))


def buckle(at, normal, up, wide, tall, bar, area, pin=True):
    """A square buckle frame with its pin."""
    x, y, n = frame(normal, up)
    o = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])
    line = []
    for k in range(4):
        a, b = o[k], o[(k + 1) % 4]
        line += [a * .88 + b * .12, a * .5 + b * .5, a * .12 + b * .88]
    line = np.array(line + line[:1])
    L = at + n * bar + line[:, :1] * wide / 2 * x + line[:, 1:] * tall / 2 * y
    parts = [tube("buckle ring", L, bar, area, 5, True, normal=n)]
    if pin:
        parts.append(tube("buckle pin", np.array([at + n * bar * 1.7 - x * wide * .5, at + n * bar * 2.1, at + n * bar * 1.7 + x * wide * .54]), bar * .7, area, 4))
    return join("buckle", parts)


def ribs(P, o, waves):
    """Pushes a tube in and out along its length and round it."""
    d = P - o
    n = d / np.linalg.norm(d, axis=2, keepdims=True)
    r, c = P.shape[:2]
    return P + n * waves(np.linspace(0, 1, r)[:, None], np.linspace(-np.pi, np.pi, c)[None])[..., None]


HEAD = tree(BP, BF[(FG == 3) | ((FG == 0) & (MID[:, 2] > 1.40) & (np.abs(MID[:, 0]) < .2))])  # noqa: F405


def stand_collar(z0, z1, gap, cols=33, rows=5, y=(-.012, .012), dip=.0):
    """A collar that stands up round the neck. y is the middle of the neck at the bottom and the top."""
    t = turn(cols)
    P = np.zeros((rows, cols, 3))
    o = np.zeros_like(P)
    for i, k in enumerate(np.linspace(1, 0, rows)):
        z = z0 + (z1 - z0) * k - dip * k * smooth(1.2, 0, np.abs(t))
        c = np.stack([0 * t, y[0] + (y[1] - y[0]) * k + 0 * t, z], 1)
        d = np.stack([np.sin(t), np.cos(t), 0 * t], 1)
        h = far_hit(HEAD, c, d, .12)
        h = np.where(np.isfinite(h) & (h < .085), h, np.nan)
        h = patch(np.stack([h, h, h]), True)[1]
        P[i] = c + d * (h + (gap(k) if callable(gap) else gap))[:, None]
        o[i] = c
    P = drapey_rows(P, o)
    return P, o


def drapey_rows(P, o):
    r = np.linalg.norm(P - o, axis=2)
    q = np.maximum(r, blur(r, 2, True))
    return o + (P - o) / r[..., None] * q[..., None]


def chain(name, points, count, big, small, area, on=None, out=.003):
    """Linked rings along a line. Every second one is turned on its side."""
    P, d, _ = path(points, np.linspace(0, 1, count))
    parts = []
    for i in range(count):
        n = np.array([0, 1.0, .1])
        if on is not None:
            P[i], n = on_surface(on, P[i], out)
        s = np.cross(n, d[i])
        n = n if i % 2 == 0 else n * .35 + s / np.linalg.norm(s) * .93
        parts.append(hoop(P[i], n, big, small, area, 4, 10, (1.0, 1.30), d[i]))
    return join(name, parts)


def round_badge(name, at, normal, r, thick, area, count=16, weight=2.4):
    ring = [(np.cos(t) * r, np.sin(t) * r) for t in np.linspace(0, 2 * np.pi, count + 1)]
    return plate(name, ring, at, normal, (0, 0, 1.0), thick, area, .003, weight=weight)


def box(name, at, normal, up, wide, tall, deep, area, round_off=.004):
    """A pouch with soft corners."""
    c, w, h = round_off * 1.6, wide / 2, tall / 2
    o = np.array([(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c), (-w + c, -h)])
    return plate(name, o, at, normal, up, deep, area, round_off)


# The body shape the game uses to keep capes off the wearer: both ends of each capsule and how thick it is there.
CAPE_BODY = [
    ((-0.1, 0.009, 0.916), (-0.116, -0.004, 0.717), 0.19, 0.18),
    ((0.1, 0.001, 0.915), (0.116, -0.012, 0.716), 0.19, 0.18),
    ((0.0, 0.022, 0.912), (0.0, 0.017, 1.112), 0.22, 0.21),
    ((0.0, 0.048, 1.03), (0.0, 0.051, 1.11), 0.25, 0.24),
    ((-0.086, -0.027, 1.43), (-0.184, -0.027, 1.408), 0.12, 0.12),
    ((0.091, -0.014, 1.437), (0.188, -0.013, 1.412), 0.12, 0.12),
    ((0.132, -0.007, 0.497), (0.155, -0.042, 0.21), 0.16, 0.14),
    ((-0.133, -0.007, 0.498), (-0.156, -0.042, 0.211), 0.16, 0.14),
    ((0.0, 0.044, 1.306), (0.0, 0.04, 1.476), 0.23, 0.18)]


def off_cape_body(P, gap, times=12):
    """Moves a cape backwards until it starts outside the game's cape body, so the game does not have to push it out."""
    P = P.copy()
    for _ in range(times):
        lack = np.zeros(P.shape[:-1])
        for a, b, r, s in CAPE_BODY:
            a, b = np.array(a), np.array(b)
            t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            lack = np.maximum(lack, gap + r + (s - r) * t - np.linalg.norm(P - a - t[..., None] * (b - a), axis=-1))
        lack = np.maximum(lack, blur(lack[..., None], 2)[..., 0])
        P[..., 1] -= lack
    return P
