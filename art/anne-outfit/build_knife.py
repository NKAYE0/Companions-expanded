"""Builds Anne's knife and its sheath. Run: python build_knife.py

The middle of the grip is at zero, the tip points up (+Z) and the hand guard faces -X, which is the knuckle side in both hands."""
import numpy as np
from kit import Atlas, Piece, curve, dome, export, leather, rgb, smooth, stitch

SIZE = 2048
PX = .00071  # metres for each pixel of the reference photo
BLADE0, TIP0, TIP = .0735, .372, .4530
HALF, THICK = .0183, .0030

STEEL = rgb(158, 160, 162)
BRASS = rgb(158, 132, 92)
WOOD = rgb(44, 40, 38)
SHEATH = rgb(43, 35, 29)


def ref(points):
    """Turns positions measured on the photo into (x, z)."""
    p = np.array(points, float)
    return np.stack([(p[:, 1] - 294) * PX, (p[:, 0] - 146) * PX], 1)


def spline(P, n):
    """Evenly spaced points on a smooth line through the given ones."""
    P = np.asarray(P, float)
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    out = []
    for a, b, c, d in zip(Q[:-3], Q[1:-2], Q[2:-1], Q[3:]):
        t = np.linspace(0, 1, 30, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.concatenate(out + [P[-1:]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    at = np.linspace(0, s[-1], n)
    return np.stack([np.interp(at, s, out[:, k]) for k in range(out.shape[1])], 1), s[-1]


# ---------- shapes ----------

def half_width(z):
    t = np.clip((z - TIP0) / (TIP - TIP0), 0, 1)
    return HALF * (1 - .03 * smooth(BLADE0, .25, z) + .02 * smooth(.25, TIP0, z)) * np.clip(1 - t ** 2.15, 0, 1) ** .86


def section(z):
    """Half of the blade's outline at one height, from the middle to the edge: how far out and how thick."""
    w = float(half_width(z))
    thin = 1 - .45 * float(smooth(.30, TIP, z))
    end = 1 - float(smooth(.350, .405, z))
    t = THICK * thin * min(1, w / .006)
    return [(0, t * (1 - .50 * end)), (.075, t * (1 - .46 * end)), (.135, t), (.20, t), (.27, t * (1 - .18 * end)), (.50, t * (.80 - .10 * end)), (.74, t * .74), (1, .00008)], w


BLADE_Z = np.concatenate([[BLADE0, .10], np.linspace(.15, .345, 6), [.360, TIP0, .385, .398, .410, .420, .429, .437, .4435, .4485, .4515, TIP]])


def blade(R):
    pieces = []
    for side, area in ((1, "blade_a"), (-1, "blade_b")):
        rows = [section(z) for z in BLADE_Z]
        for half in (1, -1):
            # Each flat of the blade is its own piece, so the lines between them stay sharp.
            for first, last, name in ((0, 3, "groove"), (3, 6, "flat"), (6, 7, "bevel")):
                P, UV = [], []
                for z, (cut, w) in zip(BLADE_Z, rows):
                    part = cut[first:last + 1]
                    P.append([(half * u * w, side * t, z) for u, t in part])
                    UV.append([((z - BLADE0) / (TIP - BLADE0), .5 + half * u * w / .040) for u, t in part])
                UV = np.array(UV)
                pieces.append(Piece(f"blade {name}", np.array(P), R[area].uv(UV[..., 0], UV[..., 1]), flip=side * half > 0))
    return pieces


def lathe(name, rows, area, cols=20, power=2.0, wave=None, flip=False, v=None):
    """A turned part. rows: (z, half width across the edges, half width across the flats)."""
    a = np.linspace(0, 2 * np.pi, cols + 1)
    c, s = np.cos(a), np.sin(a)
    r = (np.abs(c) ** power + np.abs(s) ** power) ** (-1 / power)
    P = np.array([np.stack([x * c * r, y * s * r, np.full(cols + 1, z)], 1) for z, x, y in rows])
    if wave is not None:
        P[..., 2] += np.array([[w * f for f in np.cos(4 * a)] for w in wave])
    if v is None:
        d = np.concatenate([[0], np.cumsum([np.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(rows[:-1], rows[1:])])])
        v = d / d[-1]
    return Piece(name, P, area.uv((a / (2 * np.pi))[None].repeat(len(rows), 0), 1 - np.asarray(v)[:, None].repeat(cols + 1, 1)), flip=flip)


GROOVES = [(p - 146) * PX for p in (92, 114, 136, 159, 181, 203)]
GRIP0, GRIP1 = (60 - 146) * PX, (233 - 146) * PX


def grip_radius(z):
    return curve(z, [GRIP0, -.040, -.005, .030, GRIP1], [.0148, .0163, .0176, .0170, .0152])


def grip(R):
    edges = [GRIP0, *GROOVES, GRIP1]
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        h = hi - lo
        for t, cut in ((0, .0021), (.10, .0003), (.5, -.0004), (.90, .0003)):
            z = lo + t * h
            r = float(grip_radius(z)) - cut
            rows.append((z, r, r * .76))
    rows.append((GRIP1, float(grip_radius(GRIP1)) - .001, (float(grip_radius(GRIP1)) - .001) * .76))
    z = np.array([r[0] for r in rows])
    return [lathe("grip", rows, R["grip"], 18, v=(z - GRIP0) / (GRIP1 - GRIP0))]


def fittings(R):
    pieces = []
    # Brass collars with wavy lips at both ends of the grip.
    top = [(GRIP1 - .0035, .0155, .0119), (GRIP1 - .0032, .0171, .0133), (GRIP1 - .0010, .0178, .0140), (GRIP1 + .0010, .0170, .0132), (GRIP1 + .0085, .0174, .0136), (GRIP1 + .0098, .0184, .0146), (GRIP1 + .0125, .0186, .0148), (GRIP1 + .0138, .0176, .0138)]
    pieces.append(lathe("top collar", top, R["collar"], 24, 2.3, [-.0016, -.0016, -.0013, -.0008, 0, 0, 0, 0]))
    low = [(GRIP0 - .0125, .0166, .0136), (GRIP0 - .0112, .0178, .0146), (GRIP0 - .0092, .0178, .0146), (GRIP0 - .0080, .0168, .0137), (GRIP0 - .0008, .0165, .0131), (GRIP0 + .0012, .0172, .0138), (GRIP0 + .0032, .0164, .0129), (GRIP0 + .0036, .0149, .0113)]
    pieces.append(lathe("low collar", low, R["collar"], 24, 2.3, [0, 0, 0, 0, .0008, .0013, .0016, .0016]))
    # Pommel: a squared cap that swells a little and ends in a flat face with a small rivet.
    base = GRIP0 - .0120
    cap = [(-.0260, 0, 0), (-.0260, .0085, .0080), (-.0252, .0128, .0118), (-.0225, .0152, .0140), (-.0150, .0163, .0148), (-.0070, .0158, .0140), (-.0020, .0148, .0126), (0, .0150, .0126)]
    pieces.append(lathe("pommel", [(base + z, x, y) for z, x, y in cap], R["pommel"], 24, 3.0))
    spot = (*R["mount"].uv(.5, .5), .060)
    plain = (*R["pommel"].uv(.5, .5), .010)
    pieces.append(dome(np.array([0, 0, base - .0258]), np.array([0, 0, -1.0]), .0042, .0018, plain, "rivet", 10))
    # Small oval mounts on both flats of each collar, with a pin on the narrow sides.
    for z in (GRIP1 + .0046, GRIP0 - .0044):
        for y in (1, -1):
            d = dome(np.array([0, y * .0131, z]), np.array([0, y * 1.0, 0]), .0036, .0018, spot, "mount", 16)
            d.P[:, 0] *= 1.5
            d.N = d.normals()
            pieces.append(d)
        pieces.append(dome(np.array([.0168, 0, z]), np.array([1.0, 0, 0]), .0022, .0016, plain, "pin", 8))
    return pieces


# Guard: one strip of brass that curls at the end, crosses under the blade and bows over the knuckles.
HOOK = [(277, 352), (277, 358), (271, 361), (264, 357), (258, 347), (255, 334)]
CROSS = [(253.5, 318), (253, 294), (253.5, 272), (257, 254)]
BOW = [(260, 236), (257, 215), (244, 192), (220, 173), (190, 161), (155, 156), (122, 162), (92, 178), (68, 202), (52, 232), (46, 258), (46, 276)]


def guard(R):
    path, length = spline(ref(HOOK + CROSS + BOW), 2000)
    s = np.concatenate([np.linspace(0, .024, 20), np.linspace(.024, length, 62)[1:]])
    path = path[np.round(s / length * 1999).astype(int)]
    go = np.gradient(path, s, axis=0)
    go /= np.linalg.norm(go, axis=1, keepdims=True)
    out = np.stack([go[:, 1], -go[:, 0]], 1)  # away from the hand
    middle = ref([(253, 294)])[0]
    near = np.linalg.norm(path - middle, axis=1)
    wide = np.interp(s, [0, .010, .030, .045], [.0018, .0030, .0052, .0072])
    wide = np.maximum(wide * (1 - .10 * smooth(.09, length, s)), .0135 * (1 - smooth(.010, .032, near)))
    thick = np.interp(s, [0, .012, .035, length], [.0010, .0014, .0017, .0014])
    pieces = []
    corner = [(-1, .55), (-.86, 1), (.86, 1), (1, .55), (1, -.55), (.86, -1), (-.86, -1), (-1, -.55), (-1, .55)]
    for a, b, area, name in ((0, 3, "strip_out", "guard outside"), (3, 4, "strip_edge", "guard side"), (4, 7, "strip_in", "guard inside"), (7, 8, "strip_edge", "guard side")):
        part = corner[a:b + 1]
        P = np.array([[(p[0] + o[0] * h * t, y * w, p[1] + o[1] * h * t) for y, h in part] for p, o, w, t in zip(path, out, wide, thick)])
        across = np.array([.5 + .5 * y for y, h in part]) if b - a > 1 else np.array([0, 1.0])
        UV = np.stack(np.broadcast_arrays((s / length)[:, None], across[None]), 2)
        pieces.append(Piece(name, P, R[area].uv(UV[..., 0], UV[..., 1])))
    for at, sign in ((0, -1), (-1, 1)):
        ring = np.array([(path[at][0] + out[at][0] * h * thick[at], y * wide[at], path[at][1] + out[at][1] * h * thick[at]) for y, h in corner])
        P = np.stack([ring, np.repeat(ring[:-1].mean(0)[None], 9, 0)])
        pieces.append(Piece("guard end", P, R["strip_edge"].uv(np.full((2, 9), .01), np.full((2, 9), .5)), flip=sign < 0))

    # The twisted cord along the outside of the bow.
    keep = s > np.interp(1, [0, 1], [0, s[np.argmin(np.linalg.norm(path - ref([(256, 256)])[0], axis=1))]])
    line, rope = spline(np.stack([path[keep][:, 0], path[keep][:, 1]], 1), 121)
    go = np.gradient(line, axis=0)
    go /= np.linalg.norm(go, axis=1, keepdims=True)
    out = np.stack([go[:, 1], -go[:, 0]], 1)
    q = np.linspace(0, rope, len(line))
    a = np.linspace(0, 2 * np.pi, 9)
    ends = np.minimum(smooth(-.001, .008, q), smooth(-.001, .008, rope - q))
    twist = 30 * 2 * np.pi * q / rope
    P = []
    for p, o, e, t in zip(line, out, ends, twist):
        r = .0029 * (.45 + .55 * e) * (1 + .20 * np.cos(2 * (a - t / 2)))
        h = .0024 + r * np.cos(a)
        P.append(np.stack([p[0] + o[0] * h, r * 1.15 * np.sin(a), p[1] + o[1] * h], 1))
    UV = np.stack(np.broadcast_arrays((q / rope)[:, None], (a / (2 * np.pi))[None]), 2)
    pieces.append(Piece("cord", np.array(P), R["cord"].uv(UV[..., 0], UV[..., 1])))
    return pieces


def plug(R):
    """Closes the end of the blade where it enters the guard."""
    P = np.array([[(x, y, BLADE0) for x in (-HALF, 0, HALF)] for y in (-.003, .003)])
    return [Piece("blade end", P, R["strip_edge"].uv(np.full((2, 3), .5), np.full((2, 3), .5)), flip=True)]


def sheath(R, open_top=True):
    """A plain leather sheath with a brass mouth and tip."""
    z = np.array([.0815, .100, .14, .18, .22, .26, .30, .34, .372, .395, .415, .432, .446, .458, .466])
    w = np.maximum(half_width(np.minimum(z, TIP - .0005)), 0) + .0034 + .0008 * np.exp(-(z - .0815) / .02)
    w[-3:] = [.0100, .0062, .0022]
    d = curve(z, [.0815, .10, .30, .43, .466], [.0072, .0064, .0056, .0046, .0018])
    pieces = [lathe("sheath", list(zip(z, w, d)), R["sheath"], 18, 1.75, v=(z - z[0]) / (z[-1] - z[0]))]
    ring = [(.0800, .0188, .0052), (.0790, .0222, .0076), (.0800, .0238, .0090), (.0840, .0238, .0089), (.0900, .0233, .0085), (.0912, .0220, .0070)]
    pieces.append(lathe("sheath mouth", ring, R["collar"], 18, 1.9))
    if open_top:
        inner = [(.0800, .0188, .0052), (.110, .0176, .0044)]
        pieces.append(lathe("sheath inside", inner, R["sheath_in"], 18, 1.75, flip=True))
        pieces.append(lathe("sheath floor", [(.110, .0176, .0044), (.1101, 0, 0)], R["sheath_in"], 18, 1.75))
    k = z >= .43
    tip = [(a, b + .0008, c + .0008) for a, b, c in zip(z[k], w[k], d[k])]
    tip = [(tip[0][0], tip[0][1] - .0011, tip[0][2] - .0011)] + [(tip[0][0] + .0005, tip[0][1] + .0004, tip[0][2] + .0004)] + tip[1:-1] + [(.4668, .0030, .0026), (.4690, .0034, .0030), (.4715, .0022, .0020), (.4722, 0, 0)]
    pieces.append(lathe("sheath tip", tip, R["collar"], 18, 1.8))
    # A small brass stud and a belt loop on the side that faces out and in.
    pieces.append(dome(np.array([0, .0094, .098]), np.array([0, 1.0, .02]), .0050, .0026, (*R["pommel"].uv(.5, .5), .010), "frog stud", 10))
    return pieces


# ---------- textures ----------

def steel(r, clean=1.0):
    fine, mid, big = r.noise(.0009, .0030), r.noise(.004), r.clouds(.05)
    r.put(STEEL * (1 + .10 * big + .06 * mid)[..., None], height=.10 * fine + .25 * mid, rough=.43 + .07 * big + .05 * mid, metal=.96)
    # Polishing marks along the blade and dark spots of old rust.
    r.bump(.22 * r.noise(.05, .0004))
    spots = smooth(.75, 1.25, r.noise(.0016) + .55 * r.clouds(.03))
    r.put(rgb(74, 66, 58), rough=.72, metal=.55, mask=.55 * spots * clean)
    r.bump(-1.3 * spots * clean)
    haze = smooth(.1, 1.1, r.clouds(.035))
    r.put(rgb(112, 110, 108), rough=.55, mask=.38 * haze)


def brass(r, wear=.5):
    fine, mid, big = r.noise(.0010), r.noise(.0032), r.clouds(.018)
    r.put(BRASS * (1 + .13 * big + .08 * mid)[..., None], height=.4 * fine + .9 * mid, rough=.46 + .08 * big, metal=.95)
    dull = smooth(-.1, 1.0, big + .4 * mid)
    r.put(rgb(92, 74, 52), rough=.62, metal=.80, mask=.55 * dull * wear * 1.4)
    pits = smooth(.9, 1.4, r.noise(.0012))
    r.put(rgb(52, 40, 28), rough=.8, mask=.5 * pits)
    r.bump(-1.2 * pits)


def dirt(r, mask, strength=.7):
    r.put(rgb(40, 31, 22), rough=.82, metal=.45, shade=.55, mask=np.clip(mask * strength, 0, 1))


def paint(A):
    long_ = TIP - BLADE0
    R = {"blade_a": A.region(8, 8, 2032, 216, long_, .040), "blade_b": A.region(8, 232, 2032, 216, long_, .040),
         "sheath": A.region(8, 456, 760, 1140, .100, .385), "grip": A.region(784, 456, 620, 790, .100, .123),
         "collar": A.region(1420, 456, 620, 200, .100, .022), "pommel": A.region(1420, 672, 620, 420, .100, .045),
         "strip_out": A.region(8, 1612, 2032, 110, .40, .018), "strip_in": A.region(8, 1730, 2032, 110, .40, .018),
         "strip_edge": A.region(8, 1848, 2032, 40, .40, .004), "cord": A.region(8, 1896, 2032, 130, .30, .019),
         "sheath_in": A.region(784, 1262, 300, 200, .1, .03), "mount": A.region(1100, 1262, 260, 260, .013, .013)}

    for name in ("blade_a", "blade_b"):
        r = R[name]
        steel(r)
        z = BLADE0 + r.s
        w = np.maximum(half_width(z), 1e-4)
        u = np.abs(r.t - .020) / w
        end = 1 - smooth(.350, .405, z)
        line = lambda at, wide: np.exp(-((u - at) * w / wide) ** 2)
        # Dark lines where the grooves are cut, grime in the middle groove.
        cut = line(.135, .00035) + line(.20, .00030) * .8 + .8 * line(0, .00045)
        r.put(rgb(58, 54, 50), rough=.62, metal=.75, shade=.6, mask=np.clip(cut * end, 0, 1) * (.62 + .25 * r.noise(.02, .004)).clip(0, 1))
        r.bump(-1.6 * cut * end)
        r.put(rgb(96, 93, 90), rough=.5, mask=.35 * (u < .13) * end)
        # A brighter ground edge with small nicks.
        edge = smooth(.73, .77, u)
        r.put(STEEL * 1.18, rough=.36, metal=1, mask=.60 * edge)
        r.bump(.12 * edge * r.noise(.0012, .006))
        nick = smooth(.955, 1.0, u) * smooth(.9, 1.3, r.noise(.0035, .01))
        r.put(rgb(60, 54, 48), rough=.7, mask=.7 * nick)
        # Grime close to the guard.
        dirt(r, (1 - smooth(0, .012, r.s + .003 * r.noise(.004))), .6)

    r = R["grip"]
    v = GRIP0 + (1 - r.t / r.mh) * (GRIP1 - GRIP0)
    fibre = r.noise(.0009, .02)
    r.put(WOOD * (1 + .30 * fibre + .22 * r.clouds(.03))[..., None], height=.9 * fibre + .4 * r.noise(.002), rough=.56 + .08 * r.clouds(.02), metal=0)
    split = smooth(.95, 1.3, r.noise(.0012, .025))
    r.tint(1 - .6 * split)
    r.bump(-2.0 * split)
    near = np.min([np.abs(v - g) for g in GROOVES], axis=0)
    ring = np.exp(-(near / .0011) ** 2)
    r.put(rgb(14, 12, 11), rough=.85, shade=.45, mask=.85 * ring)
    lip = np.exp(-((near - .0026) / .0008) ** 2)
    r.put(rgb(92, 84, 76), rough=.46, mask=.30 * lip * smooth(-.3, .8, r.noise(.006)))
    worn = smooth(.2, 1.1, r.clouds(.03))
    r.put(rgb(74, 67, 61), rough=.50, mask=.35 * worn)

    r = R["collar"]
    brass(r)
    v = r.t / r.mh
    dirt(r, np.exp(-((v - .30) / .045) ** 2) + np.exp(-((v - .72) / .045) ** 2) + smooth(.93, 1, v) + 1 - smooth(0, .05, v), .75)
    # Fine lines engraved round the collars.
    r.bump(-1.0 * (np.exp(-((v - .40) / .02) ** 2) + np.exp(-((v - .62) / .02) ** 2)))

    r = R["pommel"]
    brass(r, .7)
    v = 1 - r.t / r.mh
    dirt(r, smooth(.90, 1, v), .8)
    for x in np.linspace(0, r.mw, 5)[:-1] + r.mw / 8:
        q = np.exp(-(((r.s - x) / .0012) ** 2)) * smooth(.45, .52, v) * (1 - smooth(.86, .9, v))
        dirt(r, q, .6)
        r.bump(-1.8 * q)

    # Oval mount: a rim round a dark slot.
    r = R["mount"]
    brass(r, .4)
    q = np.hypot(r.s - r.mw / 2, r.t - r.mh / 2) / (r.mw / 2)
    ring, slot = np.exp(-((q - .66) / .10) ** 2), 1 - smooth(.22, .38, q)
    dirt(r, np.maximum(ring, slot), .8)
    r.bump(-3 * ring - 2.5 * slot)
    for name in ("strip_out", "strip_in"):
        r = R[name]
        brass(r, .55)
        v = np.abs(r.t / r.mh - .5) * 2
        # A shallow engraved border.
        q = np.exp(-((v - .72) / .06) ** 2)
        dirt(r, q, .55)
        r.bump(-1.6 * q)
    brass(R["strip_edge"], .8)

    r = R["cord"]
    brass(r, .35)
    # The cord's strands: slanted ridges with dark lines between them.
    phase = (r.s / r.mw * 30 - 2 * r.t / r.mh / 2) * 2
    strand = np.abs(np.sin(np.pi * phase))
    r.bump(5.0 * strand ** .6)
    r.put(rgb(40, 30, 20), rough=.8, metal=.5, shade=.45, mask=.85 * (1 - smooth(.10, .45, strand)))
    r.put(rgb(182, 156, 112), rough=.34, metal=1, mask=.50 * smooth(.80, 1, strand))

    r = R["sheath"]
    leather(r, SHEATH, .0016, .30)
    # Stitching up the middle of the back.
    x = .75 * r.mw
    stitch(r, [(x - .0022, .012), (x - .0022, r.mh - .015)], rgb(106, 90, 66), .0009, .0045)
    stitch(r, [(x + .0022, .012), (x + .0022, r.mh - .015)], rgb(106, 90, 66), .0009, .0045)
    seam = np.exp(-((r.s - x) / .0007) ** 2)
    r.tint(1 - .7 * seam)
    r.bump(-3 * seam)
    for c in (.25,):
        for k in (-.0095, .0095):
            q = np.exp(-(((r.s - c * r.mw - k) / .0006) ** 2)) * smooth(.02, .03, r.t) * (1 - smooth(.33, .35, r.t))
            r.tint(1 - .45 * q)
            r.bump(-1.6 * q)
    A.rough[r.box] = np.clip(A.rough[r.box] + .06, 0, .92)
    leather(R["sheath_in"], SHEATH * .5, wear=0)
    for name in ("grip", "collar", "pommel", "sheath"):
        R[name].join()
    return R


def main():
    A = Atlas(SIZE)
    R = paint(A)
    A.save("ce_anne_knife")
    none = lambda P: np.eye(28)[np.full(len(P), 26)]
    knife = blade(R) + plug(R) + grip(R) + fittings(R) + guard(R)
    export("ce_anne_knife", knife, none)
    # What hangs on the belt: the knife in its sheath, and the empty sheath.
    hilt = grip(R) + fittings(R) + guard(R)
    export("ce_anne_knife_sheathed", hilt + sheath(R, False), none)
    export("ce_anne_knife_sheath", sheath(R), none)


if __name__ == "__main__":
    main()
