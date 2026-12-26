"""Builds Jack's three-cornered hat. Run: python build_jack_hat.py"""
import numpy as np
from kit import Atlas, Piece, dome, export, leather, rgb, smooth

SIZE = 2048
# The ring where the hat meets the head: centre, half width, half length and height.
CX, CY, RX, RY, Z0 = 0.0, .040, .1110, .1370, 1.697
# Lower at the back than the front, to cover the top of the hair.
TILT = .083
CROWN = .133
# The crown height the texture picture was painted for.
PAINTED = .107
HALF_THICK = .0017
# The crown's outline from the head ring to the middle of the top, and the distance over the surface to the middle.
CROWN_HEIGHT = np.array([-.036, .090, .250, .482, .696, .830, .920, .964, .988, .996, 1.0]) * CROWN
CROWN_SCALE = np.array([1.0, 1.012, 1.005, .985, .955, .90, .80, .64, .44, .21, 0])
CROWN_ARC = np.concatenate([np.cumsum(np.hypot(np.diff(CROWN_HEIGHT) * PAINTED / CROWN, np.diff(CROWN_SCALE) * .117)[::-1])[::-1], [0]])

FELT = rgb(76, 72, 62)
BRAID = rgb(162, 152, 128)

# The brim folds up along three straight lines: front right, front left and back.
SIDES = [np.radians(58), np.radians(-58), np.pi]
REAR = np.radians(121)


def around(phi):
    """A point on the head ring and the direction straight out from it. phi 0 is the front."""
    q = np.stack([RX * np.sin(phi), RY * np.cos(phi)], -1)
    n = np.stack([np.sin(phi) / RX, np.cos(phi) / RY], -1)
    return q, n / np.linalg.norm(n, axis=-1, keepdims=True)


def place(phi, out, z):
    q, n = around(phi)
    p = q + n * np.asarray(out)[..., None]
    return np.stack([CX + p[..., 0], CY + p[..., 1], Z0 + z + TILT * p[..., 1]], -1)


def corners(phi):
    """How close each angle is to the front corner and to the two back corners, from 0 to 1."""
    front = np.exp(-np.abs(phi / .115) ** 2.8)
    rear = np.exp(-np.abs((np.abs(phi) - REAR) / .33) ** 2)
    return front, rear


def fold(phi):
    """Distance from the head to the fold."""
    q, n = around(phi)
    near = []
    for side in SIDES:
        m = np.array([np.sin(side), np.cos(side)])
        reach = np.hypot(RX * m[0], RY * m[1]) + .017
        go = n @ m
        near.append(np.where(go > .15, (reach - q @ m) / np.maximum(go, .15), 1.0))
    near.append(.060 + .030 * smooth(.35, 1.2, np.abs(phi)))
    return -np.log(np.sum(np.exp(-np.array(near) / .007), 0)) * .007


def brim(phi, n=160):
    """The curve of the brim from the head to its edge, for every angle: distance out, height and slope."""
    front, rear = corners(phi)
    f = np.maximum(fold(phi), .014)
    length = .121 - .016 * front + .004 * rear + .021 * np.exp(-((np.abs(phi) - .36) / .34) ** 2) + .0025 * np.sin(3 * phi + .8) + .0015 * np.sin(7 * phi)
    turn = 1.60 * (1 - .74 * front) * (1 - .50 * rear) + .05 * np.sin(4 * phi + .4)
    k = np.linspace(0, 1, n)
    s = k[:, None] * length
    slope = -.12 + turn * smooth(0, 1, (s - f + .016) / .034) + .10 * smooth(.6, 1, k)[:, None] * np.sin(5 * phi + 1)
    step = length / (n - 1)
    out = np.concatenate([np.zeros((1, len(phi))), np.cumsum((np.cos(slope[1:]) + np.cos(slope[:-1])) / 2 * step, 0)])
    z = np.concatenate([np.zeros((1, len(phi))), np.cumsum((np.sin(slope[1:]) + np.sin(slope[:-1])) / 2 * step, 0)])
    return k, out, z, slope, s


def at(table, k, rows):
    return np.stack([np.array([np.interp(r, k, table[:, c]) for c in range(table.shape[1])]) for r in rows])


def columns():
    """Angles around the head, closer together at the three corners."""
    a = np.linspace(-np.pi, np.pi, 4001)
    front, rear = corners(a)
    dense = 1 + 3.6 * np.exp(-(a / .21) ** 2) + .9 * rear
    c = np.concatenate([[0], np.cumsum((dense[1:] + dense[:-1]) / 2)])
    return np.interp(np.linspace(0, c[-1], 77), c, a)


def build(R):
    phi = columns()
    cols = len(phi)
    u = (phi + np.pi) / (2 * np.pi)
    pieces = []
    spread = lambda rows: np.broadcast_to(np.asarray(rows)[:, None], (len(rows), cols))

    # Crown: nearly straight sides, a soft shoulder and a low round top.
    P = []
    for h, k in zip(CROWN_HEIGHT, CROWN_SCALE):
        q, n = around(phi)
        dent = .0030 * np.sin(2 * phi + .7) + .0016 * np.sin(5 * phi + 2)
        p = q * (k + dent[:, None] * 6 * k * (h / CROWN))
        z = h + (.004 * np.sin(phi + .9) + .0025 * np.sin(3 * phi)) * (h / CROWN) * k
        P.append(np.stack([CX + p[:, 0], CY + p[:, 1], Z0 + z + TILT * p[:, 1]], -1))
    P = np.array(P)
    r = CROWN_ARC
    UV = R["crown"].uv(.5 + r[:, None] * np.sin(phi) / .50, .5 - r[:, None] * np.cos(phi) / .50)
    pieces.append(Piece("crown", P, UV, flip=True))

    # Brim: the side facing the crown, the bound edge and the side facing out.
    k, out, z, slope, s = brim(phi)
    rows = np.array([0, .10, .20, .30, .40, .50, .62, .76, .89, .975])

    def layer(rows, lift):
        o, h, t = at(out, k, rows), at(z, k, rows), at(slope, k, rows)
        lift = np.asarray(lift)[:, None] * HALF_THICK
        return np.array([place(phi, a, b) for a, b in zip(o - np.sin(t) * lift, h + np.cos(t) * lift)])

    ones = np.ones(len(rows))
    pieces.append(Piece("brim inside", layer(rows, ones), R["brim_in"].uv(u[None].repeat(len(rows), 0), spread(rows))))
    edge = np.array([.975, .985, .996, 1.0, .996, .985, .975])
    lift = np.array([1, 1.35, 1.0, 0, -1.0, -1.35, -1])
    pieces.append(Piece("brim edge", layer(edge, lift), R["edge"].uv(u[None].repeat(7, 0), spread(np.linspace(0, 1, 7)))))
    pieces.append(Piece("brim outside", layer(rows[::-1], -ones), R["brim_out"].uv(u[None].repeat(len(rows), 0), spread(rows[::-1]))))

    # A sweatband and lining inside, so the hat is closed when seen from below.
    band = [place(phi, np.full(cols, g), np.full(cols, h)) for h, g in ((-.0018, 0), (.012, -.003), (.048, -.006))]
    q, _ = around(phi)
    for h, k in ((.099, .90), (.115, .72), (.121, 0)):
        band.append(np.stack([CX + q[:, 0] * k, CY + q[:, 1] * k, Z0 + h + TILT * q[:, 1] * k], -1))
    pieces.append(Piece("lining", np.array(band), R["band"].uv(u[None].repeat(6, 0), spread([0, .2, .5, .8, .9, 1]))))

    # On his left side: a button near the top of the fold with a loop of braid up to the edge.
    here = np.array([-.62, -.62 + .02])
    kk, o, h, t, _ = brim(here)

    def spot(row, away, along=0.0):
        a0, b0, c0 = (np.interp(row, kk, q[:, 0]) for q in (o, h, t))
        p = place(here[:1], np.array([a0 + np.sin(c0) * away]), np.array([b0 - np.cos(c0) * away]))[0]
        return p + side * along

    side = place(here[1:], np.zeros(1), np.zeros(1))[0] - place(here[:1], np.zeros(1), np.zeros(1))[0]
    side /= np.linalg.norm(side)
    button = spot(.60, HALF_THICK + .0004)
    facing = spot(.60, .02) - spot(.60, 0)
    facing /= np.linalg.norm(facing)
    for shift in (-.0042, .0042):
        line = [spot(q, HALF_THICK + .0008 + lift, shift * w) for q, lift, w in ((.60, .0004, .45), (.68, .0006, 1), (.80, .0004, 1), (.92, .0004, .95), (.985, .0010, .8), (1.0, -.0012, .75))]
        L = np.array(line)
        go = np.gradient(L, axis=0)
        go /= np.linalg.norm(go, axis=1, keepdims=True)
        across = np.cross(go, facing)
        across /= np.linalg.norm(across, axis=1, keepdims=True)
        up = np.cross(across, go)
        ang = np.linspace(0, 2 * np.pi, 7)
        tube = np.array([[p + (x * np.cos(q) * .0021 + y * np.sin(q) * .0013) for q in ang] for p, x, y in zip(L, across, up)])
        pieces.append(Piece("loop", tube, R["loop"].uv(np.linspace(0, 1, len(L))[:, None].repeat(7, 1), (ang / (2 * np.pi))[None].repeat(len(L), 0)), flip=True))
    pieces.append(dome(button, facing, .0072, .0042, (*R["button"].uv(.5, .5), .060), "button", 14))
    return pieces


def felt(r, tone=1.0):
    fuzz, mid, big = r.noise(.0010, .0014), r.noise(.0045), r.clouds(.055)
    r.put(FELT * tone * (1 + .10 * big + .07 * mid + .06 * fuzz)[..., None], height=.40 * fuzz + .16 * mid, rough=.95 + .02 * mid, metal=0)
    # Patches rubbed pale by sun and salt, and darker stains.
    pale = smooth(.1, 1.3, r.clouds(.07) + .35 * r.noise(.010))
    r.put(rgb(106, 101, 88), mask=.30 * pale)
    stain = smooth(.35, 1.3, r.clouds(.05) + .25 * r.noise(.008))
    r.put(rgb(45, 41, 34), mask=.42 * stain)


def braid(r, v, lo, hi):
    """A woven strip between two distances from the edge."""
    d = r.t if v is None else v
    q = np.clip((d - lo) / (hi - lo), 0, 1)
    on = smooth(lo, lo + .0005, d) * (1 - smooth(hi - .0005, hi, d))
    # Small arrow-shaped stitches.
    wave = np.sin(2 * np.pi * (r.s / .0052 + np.abs(q - .5) * 1.3))
    old = smooth(.0, 1.1, r.clouds(.03) + .5 * r.noise(.006))
    r.put(BRAID * (1 + .22 * wave + .08 * r.noise(.0012))[..., None], height=2.0 * wave + 1.5, rough=.58, metal=.30, mask=on)
    r.put(rgb(92, 80, 58), rough=.8, metal=.1, mask=.50 * on * old)
    for e in (lo, hi):
        line = np.exp(-((d - e) / .0006) ** 2)
        r.tint(1 - .45 * line)
        r.bump(-2.0 * line)


def paint(A):
    R = {"brim_in": A.region(8, 8, 2032, 330, 1.10, .121), "brim_out": A.region(8, 354, 2032, 330, 1.10, .121),
         "crown": A.region(8, 700, 1100, 1100, .50, .50), "edge": A.region(8, 1816, 2032, 40, 1.10, .010),
         "band": A.region(8, 1872, 2032, 80, .742, .040), "loop": A.region(1124, 700, 300, 60, .05, .010),
         "button": A.region(1124, 776, 260, 260, .016, .016)}

    for name in ("brim_in", "brim_out"):
        r = R[name]
        felt(r, 1.0 if name == "brim_out" else .82)
        d = r.mh - r.t
        # Creases where the brim is folded, and shade close to the crown.
        crease = r.noise(.016, .05)
        r.bump(.7 * crease)
        r.tint(1 + .05 * crease)
        braid(r, d, -.002, .0095)
        r.put(rgb(120, 112, 92), mask=.20 * (1 - smooth(.012, .034, d)) * smooth(-.2, .8, r.noise(.008)) * smooth(.0100, .0110, d))
        r.tint(.62 + .38 * smooth(0, .035, r.t))
        r.put(shade=.55 + .45 * smooth(0, .040, r.t))

    r = R["edge"]
    r.put(BRAID * (1 + .16 * np.sin(2 * np.pi * r.s / .0026))[..., None], height=1.8 * np.sin(2 * np.pi * r.s / .0026), rough=.6, metal=.3)
    r.put(rgb(84, 74, 54), rough=.85, metal=.1, mask=.55 * smooth(.0, 1.0, r.clouds(.03) + .5 * r.noise(.006)))

    r = R["crown"]
    felt(r)
    x, y = r.s - .25, .25 - r.t
    d = np.hypot(x, y)
    top = CROWN_ARC[0]
    # A plain ribbon round the bottom, mostly hidden by the brim, and dust on the top.
    ribbon = smooth(top - .026, top - .0255, d)
    r.put(rgb(46, 42, 35), rough=.75, height=1.2 * np.sin(d * 2 * np.pi / .0016), mask=ribbon)
    r.tint(1 - .55 * smooth(top - .045, top, d))
    r.put(shade=1 - .5 * smooth(top - .050, top, d))
    r.put(rgb(122, 115, 97), mask=.26 * (1 - smooth(.03, .10, d + .03 * r.clouds(.04))))
    dent = r.clouds(.045)
    r.tint(1 + .06 * dent)

    for name in ("brim_in", "brim_out", "edge"):
        R[name].join(.04)

    leather(R["band"], rgb(40, 32, 25), wear=.1)
    r = R["loop"]
    r.put(BRAID * .92 * (1 + .25 * np.sin(2 * np.pi * (r.s / .0035 + r.t / .010)))[..., None], height=2 * np.sin(2 * np.pi * (r.s / .0035 + r.t / .010)), rough=.6, metal=.3)
    r = R["button"]
    q = np.hypot(r.s - r.mw / 2, r.t - r.mh / 2) / (r.mw / 2)
    r.put(rgb(150, 126, 84) * (1 + .12 * r.clouds(.004))[..., None], height=.6 * r.noise(.0008), rough=.46, metal=.9)
    line = np.exp(-((q - .62) / .06) ** 2)
    r.put(rgb(60, 48, 32), rough=.8, metal=.5, mask=.7 * line)
    r.bump(-2.5 * line)
    return R


def main():
    A = Atlas(SIZE)
    R = paint(A)
    A.save("ce_jack_hat")
    export("ce_jack_hat", build(R), lambda P: np.eye(28)[np.full(len(P), 13)])


if __name__ == "__main__":
    main()
