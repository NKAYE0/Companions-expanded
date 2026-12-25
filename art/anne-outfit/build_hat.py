"""Builds Anne's hat. Run: python build_hat.py"""
import numpy as np
from kit import Atlas, Piece, curve, export, leather, rgb, smooth, stitch

SIZE = 2048
COLS = 52
# The ring where the hat meets the head: centre, half width, half length and height.
CX, CY, RX, RY, Z0 = 0.0, .044, .1035, .1290, 1.716
TILT = -.045
BRIM = .100

DARK = rgb(47, 47, 43)
CLOTH = rgb(60, 60, 54)
THREAD = rgb(96, 92, 78)


def ring(phi, scale, z, grow=0.0):
    """A circle around the head. phi 0 is the front. grow adds the same width all round."""
    x, y = RX * scale * np.sin(phi), RY * scale * np.cos(phi)
    n = np.stack([np.sin(phi) / RX, np.cos(phi) / RY], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    x, y = x + n[..., 0] * grow, y + n[..., 1] * grow
    return np.stack([CX + x, CY + y, Z0 + z + TILT * y], -1)


def brim_shape(phi, k):
    """How far the brim reaches and how it bends. k is 0 at the head and 1 at the edge."""
    side = np.abs(np.sin(phi)) ** 1.6
    bend, k = k, max(k, 0)
    reach = BRIM * (1 + .05 * np.sin(2 * phi + .6) + .025 * np.sin(5 * phi + 1) + .012 * np.sin(11 * phi))
    left, right = .036, .060
    lift = np.where(np.sin(phi) > 0, right, left) * side
    z = lift * k ** 3.2 - .016 * (1 - side) * k ** 1.3 + .004 * np.sin(3 * phi + .5) * k ** 2 + .0025 * np.sin(7 * phi) * k ** 3
    return reach * bend * (1 - .20 * side * k ** 3), z


def build(A, R):
    phi = np.linspace(-np.pi, np.pi, COLS + 1)
    u = np.linspace(0, 1, COLS + 1)
    pieces = []

    # Crown: soft folds of cloth round the lower part, then the stiff top that leans outwards.
    v = np.array([0, .05, .10, .20, .25, .34, .42, .47, .57, .64, .68, .80, .92, .97, 1.0])
    out = curve(v, [0, .05, .10, .20, .25, .34, .42, .47, .57, .64, .68, .80, .92, .97, 1.0],
                [.001, .0065, .0075, .0065, .0030, .0065, .0055, .0025, .0055, .0050, .0004, .0002, .0026, .0032, .0012])
    height = .114
    P = np.stack([ring(phi, 1, height * k - .005 * (k == 0) + (.0035 * np.sin(2 * phi + 1) + .002 * np.sin(5 * phi)) * k, g + (.0012 * np.sin(9 * phi + 14 * k) if k < .66 else 0) - .0022 * np.sin(np.pi * k) * (k > .1)) for k, g in zip(v, out)])
    pieces.append(Piece("crown", P, R["crown"].uv(u[None].repeat(len(v), 0), 1 - v[:, None].repeat(COLS + 1, 1)), flip=True))

    # Flat top, slightly sunken.
    k = np.array([1, .93, .84, .5, 0])
    dip = np.array([0, .0004, -.0045, -.0075, -.0085])
    edge = P[-1]
    mid = edge[:-1].mean(0)
    Q = np.stack([mid + (edge - mid) * a + [0, 0, d] for a, d in zip(k, dip)])
    flat = np.stack([(Q[..., 0] - CX) / .30 + .5, .5 - (Q[..., 1] - CY) / .30], -1)
    pieces.append(Piece("top", Q, R["top"].uv(flat[..., 0], flat[..., 1]), flip=True))

    # Brim, top side, rolled edge and underside.
    k = np.array([-.05, .16, .36, .56, .74, .88, .965])
    grid = lambda ks, dz: np.stack([ring(phi, 1, brim_shape(phi, a)[1] + b, brim_shape(phi, a)[0]) for a, b in zip(ks, dz)])
    place = lambda G, name: R[name].uv((G[..., 0] - CX) / .50 + .5, .5 - (G[..., 1] - CY) / .53)
    top = grid(k, [.0018, .0018, .0018, .0018, .0018, .002, .0026])
    pieces.append(Piece("brim top", top, place(top, "brim_top"), flip=True))
    rim = grid([.965, .995, 1.0, .985, .955], [.0026, .0016, -.0004, -.0024, -.0026])
    pieces.append(Piece("brim edge", rim, R["edge"].uv(u[None].repeat(5, 0), np.linspace(0, 1, 5)[:, None].repeat(COLS + 1, 1)), flip=True))
    low = grid(k[::-1] - [.01, 0, 0, 0, 0, 0, 0], [-.0026, -.002, -.0018, -.0018, -.0018, -.0018, -.0018])
    pieces.append(Piece("brim under", low, place(low, "brim_low"), flip=True))
    # A short sweatband inside, so there is no gap when seen from below.
    band = np.stack([ring(phi, 1, z, g) for z, g in ((-.0018, 0), (.012, -.003), (.035, -.006))])
    pieces.append(Piece("sweatband", band, R["band"].uv(u[None].repeat(3, 0), np.array([0, .4, 1])[:, None].repeat(COLS + 1, 1))))
    return pieces


def paint(A):
    R = {"brim_top": A.region(8, 8, 1000, 1060, .50, .53), "brim_low": A.region(1024, 8, 1000, 1060, .50, .53),
         "crown": A.region(8, 1084, 2032, 330, .742, .120), "top": A.region(8, 1430, 590, 590, .30, .30),
         "edge": A.region(612, 1430, 1428, 40, 1.35, .010), "band": A.region(612, 1486, 1428, 80, .742, .040)}

    for name in ("brim_top", "brim_low"):
        r = R[name]
        leather(r, DARK, wear=.30)
        x, y = r.s - .25, .265 - r.t
        a = np.arctan2(x / RX, y / RY)
        d = np.hypot(x / (RX + .05), y / (RY + .05))
        shape = np.hypot(x, y) - np.hypot((RX) * np.sin(a), (RY) * np.cos(a))
        # Rows of stitching following the brim, then a pattern of crossed lines between them.
        t = np.linspace(-np.pi, np.pi, 200)
        for g in (.014, .020, .046, .072, .078, .090):
            pts = np.stack([.25 + RX * np.sin(t) * (1 + g / .115), .265 - RY * np.cos(t) * (1 + g / .115)], 1)
            stitch(r, pts.tolist(), THREAD * .75, .0011, .0052)
        n = 30
        zig = []
        for i in range(n * 2 + 1):
            b = -np.pi + i * np.pi / n
            g = .024 if i % 2 else .068
            zig.append((.25 + RX * np.sin(b) * (1 + g / .115), .265 - RY * np.cos(b) * (1 + g / .115)))
        stitch(r, zig, THREAD * .7, .0011, .0050)
        crease = r.clouds(.05)
        r.tint(1 + .15 * crease)
        r.put(shade=smooth(-.004, .030, shape) * .5 + .5)
        r.tint(.72 + .28 * smooth(0, .03, shape))
        if name == "brim_low":
            r.tint(.72)
        # Dusty, worn outer edge.
        worn = smooth(.080, .098, shape + .006 * r.noise(.012))
        r.put(rgb(98, 94, 80), rough=.86, mask=.45 * worn)

    r = R["crown"]
    leather(r, DARK, wear=.35)
    v = 1 - r.t / r.mh
    # The wrapped cloth: three uneven folds with a coarse weave.
    cloth = 1 - smooth(.655, .675, v + .010 * r.noise(.05, .2))
    weave = np.sin(r.s * 2 * np.pi / .0021) * np.sin(r.t * 2 * np.pi / .0021)
    fold = sum(np.exp(-((v - c - .012 * np.sin(r.s * 16 + c * 30) - .006 * r.noise(.06, .3)) / .013) ** 2) for c in (.235, .455, .655))
    thin = sum(np.exp(-((v - c - .015 * np.sin(r.s * 21 + c * 50)) / .007) ** 2) for c in (.13, .34, .55))
    c = CLOTH * (1 + .22 * r.clouds(.05) + .10 * weave)[..., None]
    r.put(c * (1 - .62 * fold - .25 * thin)[..., None], height=1.2 * weave - 5 * fold - 2.5 * thin + .8 * r.noise(.004), rough=.88, shade=1 - .5 * fold, mask=cloth)
    for h in (.10, .30, .52):
        t = np.linspace(0, r.mw, 160)
        stitch(r, [(x, (1 - h - .010 * np.sin(x * 16 + h * 9)) * r.mh) for x in t], THREAD * .8, .0011, .0056)
    for h in (.76, .79, .945):
        stitch(r, [(x, (1 - h) * r.mh) for x in np.linspace(0, r.mw, 100)], THREAD * .8, .0011, .0050)
    # The seam up the back.
    for x in (.0035, r.mw - .0035):
        stitch(r, [(x, 0), (x, r.mh * .33)], THREAD * .8)
    r.put(shade=.45, mask=.7 * (1 - smooth(0, .06, v)))
    r.tint(.6 + .4 * smooth(0, .07, v))
    r.put(rgb(104, 100, 86), rough=.85, mask=.4 * smooth(.95, 1, v + .02 * r.noise(.01)))

    r = R["top"]
    leather(r, DARK, wear=.45)
    t = np.linspace(0, 2 * np.pi, 120)
    for g in (.80, .88):
        stitch(r, [(.15 + RX * 1.02 * g * np.sin(b), .15 - RY * 1.02 * g * np.cos(b)) for b in t], THREAD * .8, .0011, .005)
    r = R["edge"]
    leather(r, DARK * 1.25, wear=.6)
    r.bump(2.2 * np.sin(r.s * 2 * np.pi / .0050 + r.t * 500))
    r.put(rgb(110, 104, 88), rough=.9, mask=.35 * smooth(.2, .9, r.noise(.006)))
    # Old, dry leather with hardly any shine, and dust in patches.
    for r in R.values():
        dust = smooth(.0, 1.2, r.clouds(.07))
        r.put(rgb(92, 87, 76), mask=.30 * dust)
        A.rough[r.box] = np.clip(A.rough[r.box] + .16, 0, .94)
    leather(R["band"], rgb(38, 33, 27), wear=.1)
    return R


def main():
    A = Atlas(SIZE)
    R = paint(A)
    A.save("ce_anne_hat")
    export("ce_anne_hat", build(A, R), lambda P: np.eye(28)[np.full(len(P), 13)])


if __name__ == "__main__":
    main()
