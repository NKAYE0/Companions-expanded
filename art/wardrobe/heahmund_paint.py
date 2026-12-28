"""Colours and patterns for Heahmund's armour."""
from paint import TAU, line, np, rgb, run, smooth, tri

BLACK, WORN, STEEL = rgb(31, 30, 30), rgb(70, 67, 64), (.34, .335, .32)
CLOTH = rgb(23, 22, 23)


def base(a, tone=BLACK, rough=.42):
    a.leather(tone, 1, 1.1, rough)
    a.paint(rgb(56, 50, 45), None, None, .20 * smooth(.2, 1.2, a.clouds(.05)))


def panels(a, x, y, size, mask, skip=None):
    """Square raised frames filled with a diamond lattice, divided by laced strips with studs."""
    i, j = np.floor(x / size), np.floor(y / size)
    u, v = (x / size - i - .5) * size, (y / size - j - .5) * size
    e = np.maximum(np.abs(u), np.abs(v))
    half = size / 2
    frame = smooth(half * .82, half * .77, e) * smooth(half * .52, half * .57, e)
    mitre = line(np.abs(u) - np.abs(v), .0011) * frame
    well = smooth(half * .56, half * .52, e)
    k = size / 9.5
    p, q = tri((u + v) / k), tri((u - v) / k)
    lat = np.minimum(p, q)
    a.height += mask * (.0022 * frame - .0006 * mitre + well * .0017 * lat)
    a.colour *= (1 - mask * (.45 * well * (1 - smooth(.05, .5, lat)) + .35 * mitre))[..., None]
    a.paint(WORN * 1.1, None, None, mask * .38 * well * smooth(.45, .95, lat))
    gap = smooth(half * .84, half * .90, e)
    cord = line(np.minimum(half - np.abs(u), half - np.abs(v)), .0045)
    a.height += mask * .0012 * cord
    a.shade *= 1 - mask * .45 * gap * (1 - cord)
    r = np.minimum(np.hypot(half - np.abs(u), half - np.abs(v)), np.hypot(np.abs(u) - half * .70, np.abs(v) - half * .70) * 1.35)
    dots(a, r, .0030, mask)


def dots(a, r, size, mask=1.0):
    m = smooth(size, size * .7, r) * mask
    a.paint(np.asarray(STEEL)[None, None] * (1.2 - .5 * np.clip(r / size, 0, 1) ** 2)[..., None], .30, 1, m)
    a.height += mask * .0011 * np.sqrt(np.clip(1 - (r / size) ** 2, 0, 1))
    a.shade *= 1 - .5 * mask * smooth(size * 1.8, size, r) * (1 - m)


def row(a, d, along, gap, size, mask=1.0):
    dots(a, np.hypot(d, ((along / gap) % 1 - .5) * gap), size, mask)


def chest(a):
    base(a)
    z = a.Z
    # Straight rows up to the chest, then plain scaled yoke.
    x = np.where(np.abs(a.s) < .5, a.s, a.s)
    top = 1.375 - .10 * smooth(.06, .17, np.abs(a.X)) * (a.Y > 0)
    m = smooth(-.001, .001, top - z) * smooth(1.050, 1.052, z)
    around = np.abs(a.X) < .150
    panels(a, x + .0325, z - 1.053, .065, m * around)
    yoke = smooth(.001, -.001, top - z + .008)
    q = a.scales(.0125, [BLACK * 1.0, BLACK * 1.35, WORN * .55], yoke, .9, .0014, rough=.42)
    a.paint(WORN * .9, None, None, .25 * yoke * smooth(.6, .95, q))
    edge = top - z + .004
    a.height += .0020 * line(edge, .0055)
    row(a, edge, a.s, .021, .0026)
    sides = smooth(.149, .152, np.abs(a.X)) * (z > 1.05) * (top - z > 0)
    a.height += .0014 * sides * smooth(.3, .7, tri(z / .034))
    row(a, (tri(z / .034) - .0) * .017, a.s, .03, .0022, sides)
    low = z - 1.043
    a.height += .0016 * line(low, .010) * smooth(.2, .8, tri(a.s / .008))
    a.carve(.004, 1.3, .7)


def skirt(a):
    base(a, BLACK * .95)
    x = a.f_side
    fold = .062
    n = smooth(.012, .014, x) * smooth(.012 + fold * 4 + .001, .012 + fold * 4 - .001, x)
    b = np.abs(a.s)
    back = smooth(.012 + fold * 2, .010 + fold * 2, b)
    panels(a, x - .012, a.t - .075, fold, n * (a.t > .075) * (a.t < .075 + fold * 9))
    panels(a, a.s + fold, a.t - .075, fold, back * (a.t > .075) * (a.t < .075 + fold * 9))
    rest = (1 - n) * (1 - back)
    a.cloth(CLOTH, rest * smooth(.262, .268, x))
    for q in (.0065, .012 + fold * 4 + .006):
        a.height += .0014 * line(x - q, .008)
        row(a, x - q, a.t, .024, .0024)
    pleat = tri((x - .27) / .05) * rest
    a.height += .0030 * pleat
    a.shade *= 1 - .35 * rest * (1 - smooth(0, .3, pleat))
    a.paint(rgb(62, 54, 46), .85, 0, .5 * smooth(.45, .62, a.t + .04 * a.clouds(.06)))
    a.carve(.004, 1.2, .7)


def collar(a):
    base(a, BLACK * 1.1, .38)
    v = a.Z
    ang = np.arctan2(a.X, a.Y + .01)
    low = np.interp(np.abs(ang), [0, .6, 1.5, 2.4, np.pi], [1.405, 1.425, 1.488, 1.455, 1.450])
    top = np.interp(np.abs(ang), [0, .5, 1.5, 2.4, np.pi], [1.478, 1.478, 1.522, 1.528, 1.528])
    k = np.clip((v - low) / (top - low), 0, 1)
    rib = smooth(.56, .60, k) * smooth(.92, .88, k)
    a.height += .0022 * rib * smooth(.15, .7, tri(a.s / .0095))
    a.height += .0015 * line(k - .55, .05) + .0014 * line(k - .16, .06)
    row(a, (k - .36) * .055, a.s, .020, .0027)
    a.carve(.004, 1.4, .8)


def segment(a, cap=False):
    base(a, BLACK * 1.05)
    m = smooth(.012, .014, a.tall - a.t)
    if cap:
        q = a.scales(.0135, [BLACK * 1.1, BLACK * 1.4, WORN * .55], m, .95, .0015, rough=.42)
        a.paint(WORN * .9, None, None, .25 * m * smooth(.6, .95, q))
    else:
        d = tri((a.s + a.t) / .012) + tri((a.s - a.t) / .012)
        a.height -= .0008 * m * line(d - 1, .22) * smooth(.006, .010, a.t)
    a.height += .0014 * line(a.tall - a.t - .012, .004)
    row(a, a.tall - a.t - .0065, a.s, .019, .0026)
    a.carve(.004, 1.3, .8)


def belt(a):
    base(a, rgb(56, 52, 48), .36)
    d = a.t - a.tall / 2
    k = .016
    x, y = a.s / k, d / (k * .866)
    best = np.full(x.shape, 9.0)
    for o in (0, 1):
        X = x - .5 * o
        Y = (y - o) / 2
        u, v = X - np.round(X), (Y - np.round(Y)) * 2 * .866
        best = np.minimum(best, np.maximum(np.abs(u), np.abs(u) * .5 + np.abs(v) * .866))
    m = smooth(.037, .035, np.abs(d))
    a.height += .0014 * m * smooth(.50, .36, best)
    a.colour *= (1 - .5 * m * smooth(.40, .49, best))[..., None]
    a.paint(rgb(120, 108, 92), .30, .25, .45 * m * smooth(.30, .12, best) * smooth(-.6, .8, a.clouds(.04)))
    row(a, np.abs(d) - .041, a.s, .022, .0024)
    a.carve(.004, 1.3, .9)


def sleeve(a):
    a.cloth(CLOTH, slub=.18, fade=.25)
    a.carve(.006, 1.0)


def trousers(a):
    a.cloth(rgb(34, 32, 32), slub=.15)
    a.paint(rgb(54, 46, 38), .95, 0, .5 * smooth(.50, .36, a.Z + .03 * a.clouds(.04)))


def guard(a):
    base(a, BLACK * 1.05)
    v = a.t / a.tall
    x = a.s / (a.wide / 14)
    rib = tri(x)
    m = smooth(.05, .07, v) * smooth(.95, .93, v)
    a.height += .0022 * m * smooth(.10, .55, rib)
    a.shade *= 1 - .4 * m * smooth(.16, .02, rib)
    every = (np.round(x - .5) % 2 == 0)
    row(a, (rib - 1) * a.wide / 28, a.t, .015, .0023, m * every)
    for q in (.030, .970):
        a.height += .0012 * line((v - q) * a.tall, .009)
        row(a, (v - q) * a.tall, a.s, .018, .0022)
    a.carve(.004, 1.3, .8)


def glove(a):
    a.leather(rgb(40, 37, 36), 1, .9, .74, .6)
    a.stitches(a.t - a.tall + .006, a.s, rgb(20, 18, 18), .005)
    a.carve(.004)


def baldric(a):
    base(a, rgb(40, 37, 35), .34)
    long, across = (a.s, a.t - a.tall / 2) if a.wide > a.tall else (a.t, a.s)
    a.stitches(np.abs(across) - .0145, long, rgb(26, 24, 22), .006)
    r = np.hypot(across, ((long / .034) % 1 - .5) * .034)
    a.paint([.004, .004, .004], .9, 0, smooth(.0030, .0024, r))
    a.height -= .0014 * smooth(.0032, .0022, r)
    a.carve(.004, 1.1, .6)


def strap(a):
    base(a, BLACK * 1.1, .38)
    across = a.t - a.tall / 2 if a.wide > a.tall else a.s
    long = a.s if a.wide > a.tall else a.t
    row(a, np.abs(across) - .0065, long, .018, .0018)
    a.carve(.004)


def wood(a):
    g = a.noise(.0035, .05) + .5 * a.noise(.0012, .03)
    a.paint(rgb(98, 58, 38) * (1 + .30 * g)[..., None], .62, 0)
    a.height += .0004 * g
    a.carve(.003)


def metal(tone, rough=.34):
    def go(a):
        a.steel(tone, rough=rough, rust=.4)
    return go


def trim(a):
    base(a, BLACK * .9, .40)


run("heahmund", {"chest": chest, "skirt": skirt, "collar": collar, "segment0": lambda a: segment(a, True), "segment1": segment, "segment2": segment, "belt": belt, "sleeve": sleeve, "trousers": trousers, "guard": guard, "glove": glove,
                 "baldric": baldric, "shoulder strap": strap, "wood": wood, "steel": metal((.30, .295, .28)), "brass": metal((.50, .36, .14), .30), "trim": trim, "thong": trim, "cloth": sleeve})
