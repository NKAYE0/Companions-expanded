"""Builds Anne's long coat with its shirt, belt and trousers. Run drape_skirt.py in Blender first, then: python build_coat.py"""
import os
import sys
import numpy as np
from kit import HERE, OUT, Atlas, Piece, curve, dome, export, leather, rgb, smooth, stitch
from shape import CLOSED_TO, body_samples, edges, section

SIZE = 2048
BROWN = rgb(80, 69, 57)
DARK = rgb(46, 39, 32)
BORDER = rgb(40, 34, 28)
GREEN = rgb(92, 88, 62)
THREAD = rgb(104, 92, 74)
SHIRT = rgb(62, 61, 60)
TROUSER = rgb(46, 42, 38)
METAL = rgb(150, 143, 128)

S, SN, SW = body_samples(os.path.join(HERE, "local", "body.npz"), 24000)
ARM = SW[:, [15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27]].sum(1)
b = np.load(os.path.join(HERE, "local", "body.npz"))
BODY = b["P"][b["F"]]
BODY_ARM = b["W"][:, [15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27]].sum(1)[b["F"]].mean(1)


# ---------- fitting ----------

def nearest(P, use, k=1):
    """The closest body points to each point."""
    A, out = S[use], []
    for c in np.array_split(P, max(1, len(P) // 250)):
        d = ((c[:, None] - A[None]) ** 2).sum(2)
        out.append(np.argpartition(d, k, axis=1)[:, :k])
    return np.flatnonzero(use)[np.concatenate(out)]


def clear(P, gap, use):
    """Moves points out until they sit at least this far from the skin."""
    shape = P.shape
    P = P.reshape(-1, 3).copy()
    for _ in range(3):
        i = nearest(P, use)[:, 0]
        d = np.einsum("ij,ij->i", P - S[i], SN[i])
        P += SN[i] * np.clip(gap - d, 0, .05)[:, None]
    return P.reshape(shape)


def follow(P, use):
    """Copies the way the nearby body moves."""
    i = nearest(P, use, 10)
    d = np.linalg.norm(S[i] - P[:, None], axis=2)
    w = 1 / (d + .008) ** 2
    W = (SW[i] * w[..., None]).sum(1)
    return W / W.sum(1, keepdims=True)


def cast(origin, direction, tris, closest=False):
    """Distance along each ray to the furthest (or closest) surface hit, or nan."""
    out = []
    a, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    for o, d in zip(origin.reshape(-1, 3), direction.reshape(-1, 3)):
        p = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, p)
        det = np.where(np.abs(det) < 1e-14, 1e-14, det)
        t = o - a
        u = np.einsum("ij,ij->i", t, p) / det
        q = np.cross(t, e1)
        v = (q @ d) / det
        r = np.einsum("ij,ij->i", e2, q) / det
        ok = (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6) & (r > 0) & (r < .4)
        out.append((r[ok].min() if closest else r[ok].max()) if ok.any() else np.nan)
    return np.array(out).reshape(origin.shape[:-1])


def outward(name, P, UV, centre):
    """Builds a piece with its visible side facing away from the centre."""
    p = Piece(name, P, UV)
    c = np.broadcast_to(centre, P.shape).reshape(-1, 3)
    if np.einsum("ij,ij->i", p.N, p.P - c).sum() < 0:
        p = Piece(name, P, UV, flip=True)
    return p


def lining(p, name, UV, gap=.0025):
    """The inside face of a piece."""
    q = object.__new__(Piece)
    q.name, q.P, q.UV, q.T, q.N, q.loop = name, p.P - p.N * gap, UV, p.T[:, ::-1], -p.N, False
    return q


def together(name, pieces):
    """Joins pieces so the light runs smoothly across them."""
    q = object.__new__(Piece)
    start = np.cumsum([0] + [len(p.P) for p in pieces])
    q.name, q.loop = name, False
    q.P, q.UV = np.concatenate([p.P for p in pieces]), np.concatenate([p.UV for p in pieces])
    q.T = np.concatenate([p.T + s for p, s in zip(pieces, start)])
    q.N = q.normals()
    return q


def skirt_weights(P):
    x, z = P[:, 0], P[:, 2]
    zs = [.33, .40, .50, .60, .70, .80, .90, 1.0, 1.12]
    calf = curve(z, zs, [.88, .72, .42, .13, .03, 0, 0, 0, 0])
    pelvis = curve(z, zs, [0, 0, .02, .06, .10, .18, .45, .55, .60])
    spine = curve(z, zs, [0, 0, 0, 0, 0, 0, .04, .18, .40])
    thigh = np.maximum(0, 1 - calf - pelvis - spine)
    right = smooth(-.10, .10, x)
    W = np.zeros((len(P), 28))
    W[:, 0], W[:, 9] = pelvis, spine
    W[:, 1], W[:, 5] = thigh * (1 - right), thigh * right
    W[:, 2], W[:, 6] = calf * (1 - right), calf * right
    return W / W.sum(1, keepdims=True)


# ---------- pieces ----------

ARM_X = np.array([.120, .18, .30, .42, .54, .60, .66])
ARM_Y = np.array([-.012, -.017, -.026, -.033, -.027, -.022, -.018])
ARM_Z = np.array([1.445, 1.415, 1.328, 1.256, 1.187, 1.155, 1.120])


def arm_ring(x, radius, sides, side):
    """A ring round the arm. The seam runs underneath."""
    c = lambda q: np.array([q, curve(q, ARM_X, ARM_Y), curve(q, ARM_X, ARM_Z)])
    mid, d = c(x), c(min(x + .004, .66)) - c(x - .004)
    d /= np.linalg.norm(d)
    a = np.array([0, 1.0, 0]) - d * d[1]
    a /= np.linalg.norm(a)
    up = np.cross(a, d)
    up *= np.sign(up[2])
    t = np.linspace(-np.pi, np.pi, sides + 1)
    r = radius(t) if callable(radius) else radius
    P = mid + (np.cos(t) * r)[:, None] * up + (np.sin(t) * r)[:, None] * a
    return P * [side, 1, 1], mid * [side, 1, 1]


def make_skirt(R):
    d = np.load(os.path.join(OUT, "skirt_drape.npz"))
    fine, pattern = d["P"], d["start"]
    fine = clear(fine, .021, (ARM < .3) & (S[:, 2] < 1.2) & (S[:, 2] > .25))
    rows = np.unique(np.round(np.linspace(0, fine.shape[0] - 1, 20)).astype(int))
    width = np.linalg.norm(np.diff(pattern, axis=1), axis=2)
    parts, shapes, x0 = [], [], .02
    cuts = np.linspace(0, fine.shape[1] - 1, 7).astype(int)
    down = np.arange(fine.shape[0]) / (fine.shape[0] - 1) * .75
    for a, c in zip(cuts, cuts[1:]):
        w = width[:, a:c].sum(1)
        mid = x0 + w.max() / 2
        cols = np.arange(a, c + 1, 2)
        k = (cols - a) / (c - a) - .5
        UV = np.stack([mid + k[None] * w[rows][:, None], np.repeat(down[rows][:, None], len(cols), 1) + .012], -1)
        parts.append(outward("panel", fine[np.ix_(rows, cols)], R["skirt"].uv(UV[..., 0] / R["skirt"].mw, UV[..., 1] / R["skirt"].mh), [0, .02, .7]))
        shapes.append((mid, w, a, c))
        x0 += w.max() + .03
    assert x0 < R["skirt"].mw + .02, f"skirt is too wide for its texture: {x0}"
    skirt = together("skirt", parts)
    flat = np.stack([skirt.P[:, 0] * .5 + .5, (skirt.P[:, 2] - .3) / .9], 1)
    return skirt, lining(skirt, "skirt lining", R["lining"].uv(flat[:, 0], flat[:, 1])), fine, shapes


def build(R):
    use_torso, use_arm = ARM < .35, ARM > .15
    everything = np.ones(len(S), bool)
    pieces = []

    def add(p, W):
        assert len(W) == len(p.P)
        p.W = W
        pieces.append(p)

    skirt, inner, fine, shapes = make_skirt(R)
    # The lap follows the thighs closely, so it stays covered when sitting on a horse.
    W = skirt_weights(skirt.P)
    lap = (smooth(-.02, .06, skirt.P[:, 1]) * smooth(.62, .80, skirt.P[:, 2]) * smooth(1.12, 1.06, skirt.P[:, 2]))[:, None] * .5
    W = W * (1 - lap) + follow(skirt.P, use_torso & (S[:, 2] < 1.15)) * lap
    add(skirt, W)
    add(inner, W)

    # Upper coat.
    zs = np.array([1.095, 1.14, 1.17, 1.20, 1.24, 1.28, 1.32, 1.35, CLOSED_TO, 1.40, 1.425, 1.45, 1.47, 1.488, 1.502, 1.513])
    u = np.linspace(0, 1, 57)
    P = []
    for z in zs:
        r, l = edges(z)
        phi = r + (2 * np.pi + l - r) * u
        ring = section(phi, z, .003 + .0015 * np.sin(phi * 7 + z * 40))
        ring[u > .97, :2] *= .975
        P.append(ring)
    P = clear(np.array(P), .010, use_torso)
    for _ in range(3):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        P[:, 1:-1] = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) / 4
    P = clear(P, .008, use_torso)
    upper = outward("upper", P, R["upper"].uv(np.repeat(u[None], len(zs), 0), np.repeat(((zs[-1] - zs) / (zs[-1] - zs[0]))[:, None], len(u), 1)), [0, 0, 1.3])
    add(upper, follow(upper.P, use_torso))
    back = lining(upper, "upper lining", R["lining"].uv(upper.P[:, 0] + .5, (upper.P[:, 2] - 1.0) * 1.5))
    front = (np.abs(back.P[back.T].mean(1)[:, 0]) < .19) & (back.P[back.T].mean(1)[:, 2] > 1.33)
    back.T = back.T[front]
    add(back, pieces[-1].W)

    # Standing collar.
    k = np.array([0, .3, .65, 1.0])
    r, l = edges(1.513)
    phi = r + .02 + (2 * np.pi + l - r - .04) * u
    base = P[-1]
    n = np.stack([np.sin(phi), np.cos(phi), 0 * phi], 1)
    height = .040 * (1 - .35 * np.abs(2 * u - 1) ** 6)
    C = np.array([base + n * (.001 + .006 * a) + np.outer(height * a, [0, 0, 1.0]) - [0, 0, .004] for a in k])
    collar = outward("collar", C, R["collar"].uv(np.repeat(u[None], 4, 0), 1 - np.repeat(k[:, None], len(u), 1)), [0, -.01, 1.53])
    add(collar, follow(collar.P, use_torso))
    cl = lining(collar, "collar lining", R["collar"].uv(np.repeat(u[None], 4, 0), 1 - np.repeat(k[:, None], len(u), 1)).reshape(-1, 2), .003)
    add(cl, pieces[-1].W)

    # Shirt seen in the open neck, following the body.
    zs = np.linspace(1.24, 1.485, 13)
    phi = np.linspace(-1.75, 1.75, 25)
    o = np.stack(np.broadcast_arrays(0.0, -.045, zs[:, None] + 0 * phi), -1)
    d = np.stack(np.broadcast_arrays(np.sin(phi)[None] + 0 * zs[:, None], np.cos(phi), 0.0), -1)
    hit = cast(o, d, BODY[BODY_ARM < .3])
    for row in hit:
        good = np.isfinite(row)
        row[:] = np.interp(np.arange(len(row)), np.flatnonzero(good), row[good]) if good.any() else .12
    hit = np.minimum(hit, .215)
    for _ in range(2):
        hit[1:-1, 1:-1] = np.maximum(hit[1:-1, 1:-1], (hit[:-2, 1:-1] + hit[2:, 1:-1] + hit[1:-1, :-2] + hit[1:-1, 2:]) / 4)
    Q = o + d * (hit + .005 + .0012 * np.sin(phi * 13 + zs[:, None] * 30))[..., None]
    shirt = outward("shirt", Q, R["shirt"].uv(np.repeat(np.linspace(0, 1, 25)[None], 13, 0), 1 - np.repeat(np.linspace(0, 1, 13)[:, None], 25, 1)), [0, -.045, 1.35])
    add(shirt, follow(shirt.P, use_torso))

    # Sleeves, then the wide cuffs over them.
    sleeves = []
    for side in (1, -1):
        xs = np.array([.125, .15, .175, .20, .23, .26, .29, .32, .35, .38, .405, .43, .455, .48, .51, .54, .57])
        rad = curve(xs, [.12, .16, .22, .30, .42, .50, .57], [.040, .062, .068, .064, .060, .0565, .055])
        rows, mids = [], []
        for x, q in zip(xs, rad):
            bunch = .0032 * np.exp(-((x - .39) / .07) ** 2)
            ring, mid = arm_ring(x, lambda t: q * (1 + .03 * np.cos(2 * t)) + bunch * np.sin(x * 150 + 1.6 * np.sin(t + .5)) + .0012 * np.sin(3 * t + x * 40), 22, side)
            rows.append(ring)
            mids.append(np.repeat(mid[None], 23, 0))
        G = np.array(rows)
        G[4:] = clear(G[4:], .009, use_arm)
        v = np.linspace(0, 1, 23)
        sl = outward("sleeve", G, R["sleeve"].uv(np.repeat(v[None], len(xs), 0), np.repeat(((xs - xs[0]) / np.ptp(xs))[:, None], 23, 1)), np.array(mids))
        sleeves.append(sl)
        add(sl, follow(sl.P, use_arm | (ARM > .02)))

        cx = np.array([.497, .500, .505, .54, .58, .612, .616])
        cr = np.array([.0555, .0620, .0640, .0665, .0700, .0735, .0715])
        rows, mids = zip(*[arm_ring(x, lambda t, q=q: q * (1 + .02 * np.cos(2 * t)) + .001 * np.sin(4 * t + x * 30), 24, side) for x, q in zip(cx, cr)])
        cuv = lambda k, n: R["cuff"].uv(np.repeat(np.linspace(0, 1, 25)[None], n, 0), np.repeat(np.asarray(k)[:, None], 25, 1))
        cuff = outward("cuff", np.array(rows), cuv([0, .03, .06, .33, .65, .97, 1], 7), np.array(mids)[:, None])
        add(cuff, follow(cuff.P, ARM > .15))
        rows, mids = zip(*[arm_ring(x, q, 24, side) for x, q in ((.616, .0715), (.600, .0660), (.555, .0480))])
        inside = outward("cuff inside", np.array(rows), R["lining"].uv(np.repeat(np.linspace(0, 1, 25)[None], 3, 0), np.repeat(np.array([.1, .3, .6])[:, None], 25, 1)), np.array(mids)[:, None])
        inside.T, inside.N = inside.T[:, ::-1], -inside.N
        add(inside, follow(inside.P, ARM > .15))
        # Two buttons on the back of the hand side.
        for t in (-.55, -.12):
            ring, mid = arm_ring(.522, .0655, 200, side)
            p = ring[int((t + np.pi) / (2 * np.pi) * 200)]
            bt = dome(p, p - mid, .0088, .0055, R["metal"].dot, "button", 9)
            add(bt, follow(bt.P, ARM > .15))

    # Shoulder patches laid over the coat and sleeve.
    for side, sl in zip((1, -1), sleeves):
        keep = upper.P[upper.T].mean(1)[:, 0] * side > .02
        tris = np.concatenate([upper.P[upper.T][keep], sl.P[sl.T]])
        a, e = np.array([.130, -.013, 1.418]), np.array([.292, -.026, 1.325])
        s = np.linspace(0, 1, 13)
        t = np.linspace(-1, 1, 17)
        reach = np.where(s < .52, 1.18 - .1 * s, (1.18 - .052) * np.sqrt(np.clip(1 - (s - .52) / .48, 0, 1)) * (1 - .25 * smooth(.52, 1, s)))
        reach[-1] = .02
        axis = (e - a) / np.linalg.norm(e - a)
        f = np.array([0, 1.0, 0])
        up = np.cross(f, axis)
        up *= np.sign(up[2])
        ang = reach[:, None] * t[None]
        o = (a + np.outer(s, e - a))[:, None].repeat(17, 1)
        d = np.cos(ang)[..., None] * up + np.sin(ang)[..., None] * f
        hit = cast(o * [side, 1, 1], d * [side, 1, 1], tris)
        good = np.isfinite(hit)
        for i in range(len(s)):
            hit[i] = np.interp(np.arange(17), np.flatnonzero(good[i]), hit[i][good[i]]) if good[i].any() else .075
        for _ in range(3):
            soft = hit.copy()
            soft[1:-1] = (hit[:-2] + 2 * hit[1:-1] + hit[2:]) / 4
            soft[:, 1:-1] = (soft[:, :-2] + 2 * soft[:, 1:-1] + soft[:, 2:]) / 4
            hit = np.maximum(hit, soft)
        lift = np.full(hit.shape, .0045)
        lift[:, [0, -1]] = lift[-1] = lift[0] = -.001
        Y = (o + d * (hit + lift)[..., None]) * [side, 1, 1]
        L = np.linalg.norm(e - a)
        uv = np.stack([np.repeat((s * L + .015)[:, None], 17, 1), .15 + ang * .078], -1)
        yoke = outward("shoulder patch", Y, R["yoke"].uv(uv[..., 0] / R["yoke"].mw, uv[..., 1] / R["yoke"].mh), o * [side, 1, 1])
        add(yoke, follow(yoke.P, everything))
    R["yoke"].outline = np.concatenate([np.stack([s * L + .015, .15 - reach * .078], 1), np.stack([s * L + .015, .15 + reach * .078], 1)[::-1]])

    # Belt and its crescent buckle.
    phi = np.linspace(-np.pi, np.pi, 49)
    zz, grow = np.array([1.094, 1.098, 1.120, 1.142, 1.146]), np.array([.006, .0115, .012, .0115, .006])
    B = np.array([section(phi, z, g) for z, g in zip(zz, grow)])
    B[..., 2] -= (.006 * np.cos(phi))[None]
    belt = outward("belt", B, R["belt"].uv(np.repeat(np.linspace(0, 1, 49)[None], 5, 0), np.repeat(np.array([0, .08, .5, .92, 1])[:, None], 49, 1)), [0, .03, 1.12])
    add(belt, follow(belt.P, use_torso))
    q = np.linspace(.62, 2 * np.pi - .62, 21)
    wide = .0010 + .0085 * np.sin((q - q[0]) / np.ptp(q) * np.pi) ** .8
    bx, bz = -.030, 1.115
    front_y = lambda x: np.interp(x, np.sort(section(np.linspace(-.6, .6, 60), 1.12, .012)[:, 0]), section(np.linspace(-.6, .6, 60), 1.12, .012)[:, 1])
    rows = []
    for off, out in ((-1, 0), (-.55, .0045), (.25, .0055), (1, 0)):
        rr = .0225 + wide * off
        x = bx - np.cos(q) * rr * -1
        z = bz + np.sin(q) * rr
        rows.append(np.stack([x, front_y(x) + .0005 + out, z], 1))
    m = R["metal"].dot
    buckle = outward("buckle", np.array(rows), np.stack([m[0] + m[2] * .8 * np.repeat(np.linspace(-1, 1, 21)[None], 4, 0), m[1] + m[2] * .5 * np.repeat(np.linspace(-1, 1, 4)[:, None], 21, 1)], -1), [bx, .10, bz])
    add(buckle, follow(buckle.P, use_torso))

    # Trousers: hips first, then each leg.
    ring = np.linspace(-np.pi, np.pi, 29)
    legs = BODY[BODY_ARM < .3]
    def loft(cx, cy, zs, gap, tris):
        o = np.stack(np.broadcast_arrays(cx[:, None], cy[:, None], zs[:, None] + 0 * ring), -1)
        d = np.stack(np.broadcast_arrays(np.sin(ring)[None] + 0 * zs[:, None], np.cos(ring), 0.0), -1)
        h = cast(o, d, tris)
        h = np.where(np.isfinite(h), h, np.nanmean(h))
        return o + d * (h + gap[:, None] + .0015 * np.sin(zs[:, None] * 90 + 2 * np.sin(ring)))[..., None], o
    zs = np.array([1.06, .98, .92, .86, .82])
    G, o = loft(0 * zs, 0 * zs + .01, zs, 0 * zs + .004, legs)
    tuv = lambda zs, n: R["trouser"].uv(np.repeat(np.linspace(0, 1, 29)[None], n, 0), np.repeat(((1.06 - zs) / (1.06 - .335))[:, None], 29, 1))
    hips = outward("hips", G, tuv(zs, len(zs)), o)
    add(hips, follow(hips.P, use_torso))
    for side in (1, -1):
        zs = np.array([.875, .83, .78, .72, .66, .60, .55, .51, .47, .43, .39, .355, .335])
        mine = legs[legs.mean(1)[:, 0] * side > .001]
        cx = curve(zs, [.335, .40, .52, .64, .76, .875], [.145, .143, .122, .117, .108, .098]) * side
        cy = curve(zs, [.335, .40, .52, .64, .76, .875], [-.038, -.036, -.010, .003, .018, .010])
        G, o = loft(cx, cy, zs, curve(zs, [.335, .45, .6, .9], [.005, .007, .007, .004]), mine)
        leg = outward("leg", G, tuv(zs, len(zs)), o)
        add(leg, follow(leg.P, (ARM < .35) & (S[:, 0] * side > 0)))

    # Keeps the trousers inside the skirt.
    for p in pieces:
        if p.name in ("hips", "leg"):
            o = np.stack([0 * p.P[:, 0], 0 * p.P[:, 0] + .02, p.P[:, 2]], 1)
            d = p.P - o
            far = np.linalg.norm(d, axis=1)
            limit = cast(o, d / far[:, None], skirt.P[skirt.T], closest=True) - .009
            p.P = o + d * np.where(np.isfinite(limit), np.minimum(1, limit / far), 1)[:, None]
            p.N = p.normals()

    # Studs down the front edge.
    hi = upper.P.reshape(16, 57, 3)[1:10, 1][::-1]
    for line, nn in ((fine[2:, 4], 25), (hi, 9)):
        at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        for w in np.linspace(.012, at[-1] - .012, nn):
            p = np.array([np.interp(w, at, line[:, j]) for j in range(3)])
            src = skirt if nn == 25 else upper
            n = src.N[((src.P - p) ** 2).sum(1).argmin()]
            st = dome(p + n * .0005, n, .0062, .0042, R["metal"].dot, "stud", 7)
            add(st, np.repeat((skirt_weights(p[None]) if nn == 25 else follow(p[None], use_torso)), len(st.P), 0))
    return pieces, fine, shapes


# ---------- painting ----------

def lozenge(s, t, size=.030):
    """Rows of nested diamonds pressed into the cloth. Returns ridge height from 0 to 1."""
    a, c = s / size, t / (size * 1.25)
    d = np.abs((a + c) % 1 - .5) * 2, np.abs((a - c) % 1 - .5) * 2
    edge = np.maximum(d[0], d[1])
    lines = np.exp(-((edge % .36 - .18) / .075) ** 2)
    return lines


def cloth(R, base, s=None, t=None, strength=1.0):
    s, t = R.s if s is None else s, R.t if t is None else t
    big, mid, fine = R.clouds(.10), R.noise(.012), R.noise(.0016)
    weave = np.sin(s * 2 * np.pi / .0024 + t * 2 * np.pi / .0024)
    ridge = lozenge(s, t) * smooth(-.9, .3, big + .4 * mid) * strength
    c = np.asarray(base) * (1 + .22 * big + .10 * mid + .10 * fine + .05 * weave)[..., None]
    R.put(c * (1 - .20 * strength + .34 * ridge)[..., None], height=1.15 * ridge + .45 * fine + .25 * weave, rough=.88 - .06 * ridge, shade=1 - .12 * strength * (1 - ridge))


def leather_patch(R, points, base=None):
    """A diamond of old green-gold leather sewn on."""
    m = R.polygon(points)
    k = R.clouds(.03)
    R.put(np.asarray(GREEN if base is None else base) * (1 + .3 * k + .15 * R.noise(.003))[..., None], rough=.62, mask=m)
    R.bump(1.6 * m + .5 * m * R.noise(.0025))
    R.tint(1 - .45 * R.line(points, .003, True))
    mid = np.mean(points, 0)
    stitch(R, [tuple(mid + (np.array(p) - mid) * .84) for p in points], THREAD, .0012, .005, True)


def regions(A):
    return {"skirt": A.region(4, 4, 2040, 700, 2.72, .775), "upper": A.region(4, 716, 1060, 440, 1.06, .42), "sleeve": A.region(1076, 716, 400, 500, .39, .54),
            "yoke": A.region(1488, 716, 400, 420, .28, .30), "cuff": A.region(4, 1170, 620, 190, .42, .128), "collar": A.region(4, 1372, 900, 72, .60, .044),
            "belt": A.region(4, 1456, 1060, 64, 1.03, .052), "shirt": A.region(636, 1170, 428, 190, .52, .245), "trouser": A.region(1076, 1230, 560, 700, .52, .725),
            "lining": A.region(1650, 1230, 390, 390, .50, .50), "metal": A.region(1650, 1640, 128, 128, .02, .02)}


def paint(R, fine, shapes):
    r = R["skirt"]
    cloth(r, BROWN * .82, strength=.8)
    # Darkens the inside of each fold, using the draped shape.
    nrm = np.cross(np.gradient(fine, axis=1), np.gradient(fine, axis=0))
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True) + 1e-12
    if (nrm * (fine - [0, .02, .7])).sum() < 0:
        nrm = -nrm
    wide = sum(np.roll(fine, k, 1) for k in (-5, -3, 3, 5)) / 4
    dip = np.einsum("ijk,ijk->ij", wide - fine, nrm)
    dip[:, :5] = dip[:, -5:] = 0
    hollow = np.clip(dip / .010, -1, 1)
    rows = np.clip((r.t - .012) / .75, 0, 1) * (fine.shape[0] - 1)
    for k, (mid, w, a, c) in enumerate(shapes):
        here = np.interp(rows, np.arange(len(w)), w)
        x = r.s - mid
        near = np.abs(x) < here / 2 + .012
        col = np.clip((x / here + .5) * (c - a) + a, a, c)
        h = hollow[np.round(rows).astype(int), np.round(col).astype(int)]
        r.tint(np.where(near, 1 - .45 * np.clip(h, 0, 1) + .22 * np.clip(-h, 0, 1), 1))
        r.put(shade=1 - .55 * np.clip(h, 0, 1), mask=.8 * near)
        for sgn in (-1, 1):
            pts = lambda inset: [(mid + sgn * (w[i] / 2 - inset), i / (len(w) - 1) * .75 + .012) for i in range(0, len(w), 3)]
            line = r.line(pts(.001), .003)
            r.bump(-2.5 * line)
            r.tint(1 - .45 * line)
            if (k, sgn) in ((0, -1), (5, 1)):
                # A strip of dark leather along the front edges, under the studs.
                band = r.line(pts(.010), .024)
                r.put(DARK * (1 + .3 * r.noise(.004))[..., None], rough=.62, mask=band)
                r.bump(1.4 * band)
                stitch(r, pts(.024), THREAD)
            else:
                stitch(r, pts(.007), THREAD * .8, .0011, .0058)
        # Diamond patches at the sides, as in the pictures.
        if k in (1, 4):
            for y, q in ((.40, .034), (.475, .011), (.525, .024)):
                x1 = mid + .012
                leather_patch(r, [(x1, y - q * 1.35), (x1 + q, y), (x1, y + q * 1.35), (x1 - q, y)], None if q > .02 else BORDER * 1.6)
    hem = smooth(.60, .76, r.t + .03 * r.noise(.03))
    r.tint(1 - .30 * hem)
    r.put(rgb(118, 104, 84), rough=.94, mask=.35 * smooth(.66, .765, r.t + .03 * r.noise(.02)))
    stitch(r, [(x, .744) for x in np.linspace(0, r.mw, 60)], THREAD * .8)

    r = R["upper"]
    cloth(r, BROWN)
    z = 1.513 - r.t / r.mh * (1.513 - 1.095)
    for f in (.015, .985):
        x = f * r.mw
        band = 1 - smooth(.012, .0135, np.abs(r.s - x))
        r.put(DARK * (1 + .3 * r.noise(.004))[..., None], rough=.62, mask=band)
        r.bump(1.4 * band)
        stitch(r, [(x + (.0165 if f < .5 else -.0165), 0), (x + (.0165 if f < .5 else -.0165), r.mh)], THREAD)
    # Curved seams from the shoulders to the waist, front and back.
    for f in (.13, .37, .63, .87):
        pts = [((f + .022 * np.sin(np.pi * v) * (1 if f < .5 else -1)) * r.mw, v * r.mh) for v in np.linspace(.1, 1, 30)]
        line = r.line(pts, .003)
        r.bump(-2.5 * line)
        r.tint(1 - .45 * line)
        stitch(r, [(x + .006, y) for x, y in pts], THREAD * .85, .0011, .0056)
    line = r.line([(.5 * r.mw, 0), (.5 * r.mw, r.mh)], .003)
    r.bump(-2.5 * line)
    r.tint(1 - .45 * line)
    r.tint(1 - .35 * smooth(1.17, 1.12, z))
    r.put(shade=.6, mask=smooth(1.17, 1.13, z))

    r = R["sleeve"]
    cloth(r, BROWN * 1.05)
    v = r.t / r.mh
    # Two curved seams crossing the forearm.
    for y0, bend in ((.655, .125), (.715, .085)):
        pts = [(x * r.mw, (y0 + bend * np.sin((x - .30) * 2 * np.pi)) * r.mh) for x in np.linspace(.0, 1, 40)]
        band = r.line(pts, .006)
        r.put(BORDER * 1.4, rough=.8, mask=.45 * band)
        r.bump(1.3 * band)
        stitch(r, pts, THREAD, .0012, .0052)
    r.tint(1 - .18 * smooth(.3, 1, np.sin(v * .45 * 150 + 1.6 * np.sin(r.s / r.mw * 2 * np.pi - np.pi + .5)) * -np.exp(-((v * .445 + .125 - .39) / .07) ** 2)))
    r.tint(1 - .35 * smooth(.80, .87, v))
    for x in (.004, r.mw - .004):
        stitch(r, [(x, 0), (x, r.mh)], THREAD * .8)

    r = R["yoke"]
    leather(r, GREEN * .8, .0020, .2)
    # Patchwork of small diamonds in different greens and golds.
    q = .027
    # Slightly crooked, as if cut by hand.
    ds, dt = .0035 * r.noise(.03), .0035 * r.noise(.03)
    ps, pt = r.s + ds, r.t + dt
    a, c = np.floor((ps + pt) / q).astype(int), np.floor((ps - pt) / q).astype(int)
    pick = np.random.default_rng(5).random((60, 60))[a % 60, c % 60]
    tones = np.array([rgb(78, 72, 50), rgb(92, 82, 58), rgb(84, 88, 66), rgb(70, 61, 45), rgb(86, 78, 54), rgb(118, 120, 92)])
    r.tint((tones[np.minimum(pick * 5.4, 5).astype(int)] / (GREEN * .8)))
    fa, fc = np.abs((ps + pt) / q % 1 - .5) * 2, np.abs((ps - pt) / q % 1 - .5) * 2
    seam = smooth(.86, .97, np.maximum(fa, fc) + .05 * r.noise(.004))
    r.bump(-2.2 * seam + .8 * (pick - .5))
    r.tint(1 - .5 * seam)
    r.tint(1 + .35 * r.clouds(.03) + .2 * r.noise(.005))
    worn = smooth(.1, 1.0, r.clouds(.05))
    r.put(BROWN, rough=.85, mask=.45 * worn)
    o = R["yoke"].outline
    band = r.line(o.tolist(), .034, True)
    r.put(BORDER * (1 + .3 * r.noise(.003))[..., None], rough=.66, mask=band)
    r.bump(1.8 * band)
    mid = o.mean(0)
    for f in (.955, .885):
        stitch(r, (mid + (o - mid) * f)[::1].tolist(), THREAD, .0013, .0055, True)

    r = R["cuff"]
    leather(r, rgb(62, 56, 42), .0020, .2)
    for y in (.007, .012, r.mh - .008):
        stitch(r, [(0, y), (r.mw, y)], THREAD)
    # Embroidered bars under the two buttons, as on the real cuff.
    for turn in (-.55, -.12):
        x = (turn + np.pi) / (2 * np.pi) * r.mw
        for off in (-.007, 0, .007):
            pts = [(x + off, .034), (x + off, .078 - abs(off) * 1.4)]
            groove = r.line(pts, .0042)
            r.put(BORDER, rough=.8, mask=groove)
            r.bump(2.2 * groove * (1 + .4 * np.sin(r.t * 2 * np.pi / .0022)))
        stitch(r, [(x - .013, .026), (x - .013, .080), (x, .096), (x + .013, .080), (x + .013, .026)], THREAD, .0012, .005)
    r.put(rgb(120, 112, 88), rough=.8, mask=.4 * smooth(.92, 1, r.t / r.mh + .04 * r.noise(.006)))

    r = R["collar"]
    cloth(r, BROWN * .8, strength=.6)
    for y in (.006, r.mh - .007):
        stitch(r, [(0, y), (r.mw, y)], THREAD)
    r = R["belt"]
    leather(r, rgb(58, 45, 33), .0022, .3)
    for y in (.0065, r.mh - .0065):
        stitch(r, [(0, y), (r.mw, y)], THREAD * .8)
    r.put(rgb(26, 21, 17), rough=.85, mask=.6 * (smooth(.004, 0, r.t) + smooth(r.mh - .004, r.mh, r.t)))
    r = R["shirt"]
    crease = r.noise(.02, .09)
    r.put(SHIRT * (1 + .2 * r.clouds(.06) + .15 * crease + .06 * np.sin(r.s * 2 * np.pi / .0025))[..., None], height=1.5 * crease + .4 * r.noise(.0016), rough=.92, shade=.9)
    slit = r.line([(r.mw / 2, 0), (r.mw / 2, .11)], .004)
    r.put(rgb(24, 23, 22), mask=slit)
    r.bump(-3 * slit)
    stitch(r, [(0, .007), (r.mw, .007)], rgb(90, 88, 84))
    r = R["trouser"]
    leather(r, TROUSER, .0024, .25)
    r.bump(.5 * r.noise(.10, .03))
    line = r.line([(r.mw * .75, 0), (r.mw * .75, r.mh)], .003)
    r.bump(-2.5 * line)
    r.tint(1 - .4 * line)
    r = R["lining"]
    r.put(rgb(44, 37, 30) * (1 + .2 * r.clouds(.08) + .1 * np.sin((r.s + r.t) * 2 * np.pi / .004))[..., None], height=.4 * r.noise(.002), rough=.93, shade=.55)
    r = R["metal"]
    r.put(METAL * (1 + .12 * r.noise(.002) + .12 * r.clouds(.006))[..., None], height=.4 * r.noise(.0012), rough=.42 + .08 * r.noise(.002), metal=1.0)


def main():
    A = Atlas(SIZE)
    R = regions(A)
    m = R["metal"]
    m.dot = ((m.x + 64) / SIZE, (m.y + 64) / SIZE, 52 / SIZE)
    pieces, fine, shapes = build(R)
    if "--shape" not in sys.argv:
        paint(R, fine, shapes)
        A.save("ce_anne_coat")
    export("ce_anne_coat", pieces)


if __name__ == "__main__":
    main()
