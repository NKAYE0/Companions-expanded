"""Colours and patterns for Gomli's armour."""
from paint import TAU, line, np, rgb, run, smooth, tri

WINE, WINE_DARK, HIDE, RUST = rgb(76, 28, 26), rgb(48, 20, 20), rgb(74, 46, 32), rgb(116, 68, 42)
STEEL, GOLD, BRONZE = (.215, .205, .190), np.array([.46, .30, .10]), np.array([.30, .205, .085])
THREAD = rgb(128, 84, 50)


def dwarf_band(a, d, along, half, period, base, high):
    """A leather band with woven knotwork on it."""
    m = smooth(half + .004, half + .002, np.abs(d))
    a.leather(base, m, 1.2, .55)
    weave = a.braid(d, along, half * .90, period, 5, .17)
    a.height += m * .0019 * weave
    a.paint(high * (1 + .25 * a.noise(.02))[..., None] * (.45 + .75 * weave)[..., None], .50, 0, m * smooth(.05, .30, weave))
    a.shade *= 1 - .6 * m * (1 - smooth(0, .3, weave))
    for s in (-1, 1):
        a.stitches(d - s * (half + .0035), along, THREAD, .006)
        a.height += .0016 * line(d - s * half, .0022)


def surcoat(a):
    a.cloth(WINE, slub=.16, fade=.30)
    a.paint(WINE_DARK, None, None, .35 * smooth(.2, 1.2, a.clouds(.09)))
    # Scaled leather panels over the shoulders and upper chest.
    x, z = np.abs(a.X), a.Z
    d = np.minimum(np.minimum(x - .046, .168 - x), z - 1.155 - (x - .046) * .7)
    m = smooth(0, .0025, d)
    a.scales(.019, [HIDE * 1.0, rgb(98, 58, 38), rgb(84, 40, 30), rgb(72, 40, 28), rgb(60, 36, 26)], m, .95, .0024, a.X if a.wrap else None, -z * 1.02)
    a.height += .0022 * m
    a.stitches(d + .004, a.t + a.s, THREAD, .007)
    a.shade *= 1 - .4 * np.exp(-(d / .004) ** 2) * (1 - m)
    a.carve(.006, 1.0)


def skirt(a):
    a.cloth(WINE, slub=.16, fade=.30)
    a.paint(WINE_DARK, None, None, .30 * smooth(.2, 1.2, a.clouds(.10)))
    a.paint(rgb(58, 40, 32), .95, 0, .55 * smooth(.42, .56, a.t + .03 * a.clouds(.05)))
    low = a.t - .435
    dwarf_band(a, low, a.s, .027, .110, HIDE * .6, RUST * .85)
    a.stitches(a.t - .522, a.s, THREAD, .007)
    a.carve(.006, .9)


def trousers(a):
    a.cloth(WINE * .62, slub=.14, fade=.28)
    a.paint(rgb(52, 36, 28), .95, 0, .5 * smooth(.50, .36, a.Z + .03 * a.clouds(.04)))
    a.carve(.006, .8)


def mail(a):
    a.mail(.0092, (.40, .375, .335))
    a.carve(.004, .6)


def armplate(a):
    a.steel((.24, .23, .21), rust=.45, dents=.7)
    # Small overlapping bronze shields inside a plain border.
    e = np.minimum(np.minimum(a.t, a.tall - a.t), a.wide / 2 - np.abs(a.s))
    m = smooth(.020, .022, a.tall - a.t) * smooth(.010, .012, a.t)
    q = a.scales(.027, [(.21, .20, .175), (.25, .215, .15), (.19, .18, .16), (.27, .22, .13)], m, .86, .0020, metal=1, rough=.34)
    i, j = a.s / .027, a.t / (.027 * .86)
    flower = np.cos(TAU * i) * np.cos(np.pi * j)
    a.height += m * .0008 * smooth(.1, .8, flower) * q
    a.paint(GOLD, .30, 1, m * .35 * smooth(.35, .8, np.abs(flower)) * smooth(-.6, .6, a.clouds(.05)))
    band = a.tall - a.t - .0115
    a.paint((.10, .085, .07), .5, 1, smooth(.0085, .0070, np.abs(band)))
    key = np.maximum(line(tri(a.s / .020) - .5 + (band / .014), .16), line(tri(a.s / .020) - .5 - (band / .014), .16))
    a.paint(GOLD, .30, 1, key * smooth(.0070, .0055, np.abs(band)))
    a.height += .0008 * key * smooth(.0070, .0055, np.abs(band)) + .0013 * line(np.abs(band) - .0085, .0018)
    a.shade *= 1 - .3 * smooth(.004, 0, e)
    a.carve(.004, 1.3, .7)


def tooled(a, tone, high, size=.030, border=.006, wide=None):
    """Leather pressed with nested diamonds."""
    half = (wide or a.wide) / 2
    a.leather(tone, 1, 1.1, .46)
    x, y = a.s / size, a.t / (size * 1.25)
    d = np.maximum(tri(x), 0) + tri(y)
    cut = np.maximum.reduce([line(d - .62, .10), line(d - 1.0, .10), line(d - 1.40, .10)])
    dot = smooth(1.82, 1.90, d)
    m = smooth(half - border - .0025, half - border - .004, np.abs(a.s))
    a.height -= .0011 * cut * m
    a.height += .0010 * dot * m
    a.colour *= (1 - .55 * cut * m)[..., None]
    a.paint(high, .42, 0, .38 * m * smooth(.70, .82, d) * smooth(.98, .90, d) + .5 * dot * m)
    return m


def baldric(a):
    # The strap runs down the picture, so its width is the short way.
    s, t, w, h = a.s, a.t, a.wide, a.tall
    if w > h:
        a.s, a.t, a.wide, a.tall = t - h / 2, s + w / 2, h, w
    tooled(a, HIDE * .60, rgb(150, 70, 60), .021, .008, .056)
    for k in (-1, 1):
        a.stitches(a.s - k * .0225, a.t, THREAD, .006)
    a.s, a.t, a.wide, a.tall = s, t, w, h
    a.carve(.004, 1.2, .6)


def belt(a):
    d = a.t - a.tall / 2
    a.leather(HIDE * .55, 1, 1.2, .42)
    a.height += .0016 * line(np.abs(d) - .0265, .0032)
    a.stitches(np.abs(d) - .0215, a.s, THREAD * .8, .007)
    m = smooth(.0185, .0175, np.abs(d))
    z = np.maximum(line(d / .0165 - (tri(a.s / .045) * 2 - 1), .20), line(d / .0165 + (tri(a.s / .045) * 2 - 1), .20))
    a.height -= .0009 * z * m
    a.colour *= (1 - .5 * z * m)[..., None]
    a.carve(.004, 1.2, .6)


def buckle(a):
    x, y = a.s, a.t - a.tall / 2
    a.steel(tuple(BRONZE * .85), rough=.34, rust=.5)
    out = np.maximum(np.maximum(np.abs(x) / .052, np.abs(y) / .036), (np.abs(x) / .052 + np.abs(y) / .036) / 1.62)
    a.height += .0022 * smooth(.97, .92, out) * smooth(.74, .79, out)
    a.height += .0010 * line(out - .855, .03) * -1
    f = smooth(.74, .70, out)
    a.paint([.035, .028, .020], .6, .6, f)
    X, Y = x / .034, y / .024

    def star(p):
        c = (a.wide / 2, a.tall / 2)
        g = lambda pts: [(c[0] + u * .034, c[1] + v * .024) for u, v in pts]
        w = .0032
        p.line(g([(-1, 0), (0, -1), (1, 0), (0, 1), (-1, 0)]), w)
        p.line(g([(-.95, -.8), (.95, .8)]), w)
        p.line(g([(-.95, .8), (.95, -.8)]), w)
        p.line(g([(-.45, 0), (0, -.5), (.45, 0), (0, .5), (-.45, 0)]), w)
        p.line(g([(-1.0, -.85), (-1.0, .85)]), w)
        p.line(g([(1.0, -.85), (1.0, .85)]), w)
    k = a.draw(star, 4) * f
    a.height += .0022 * k
    a.paint(GOLD * (1 + .2 * a.noise(.01))[..., None], .28, 1, np.maximum(k, .8 * smooth(.74, .79, out)))
    a.shade *= 1 - .5 * f * (1 - k)
    a.carve(.003, 1.3, .8)


def bracer(a):
    a.leather(HIDE * .72, 1, 1.2, .46)
    a.paint(RUST * .8, None, None, .30 * smooth(.1, 1.1, a.clouds(.06)))
    v = a.t / a.tall
    panel = smooth(.13, .15, v) * smooth(.87, .85, v)
    x, y = a.s / (a.wide / 6), (v - .5) * a.tall / .052
    d = tri(x) + tri(y + .5)
    cut = np.maximum.reduce([line(d - .45, .07), line(d - .72, .07), line(d - 1.0, .07), line(d - 1.28, .07), line(d - 1.55, .07)])
    twist = line(tri(x * 2) - tri(y * 2), .12) * smooth(.98, .86, np.abs(d - 1.0) * 2 + .5)
    a.height -= .0012 * np.maximum(cut, .6 * twist) * panel
    a.colour *= (1 - .55 * np.maximum(cut, .6 * twist) * panel)[..., None]
    for q in (.065, .935):
        b = (v - q) * a.tall
        a.height += .0013 * a.braid(b, a.s, .010, .024, 2, .30)
        a.stitches(np.abs(b) - .0115, a.s, THREAD, .006)
    a.carve(.004, 1.3, .8)


def glove(a):
    a.leather(rgb(96, 58, 34), 1, .8, .78, .5)
    a.stitches(a.t - a.tall + .006, a.s, rgb(80, 42, 20), .005)
    a.carve(.004, 1.0)


def boot(a):
    a.leather(rgb(88, 70, 52), 1, .9, .84, .8)
    a.paint(rgb(58, 46, 36), .9, 0, .75 * smooth(.16, .02, a.Z + .03 * a.clouds(.05)))
    a.paint(rgb(126, 104, 78), None, None, .35 * smooth(.1, 1.0, a.clouds(.045)))
    f = np.exp(-((a.Z - .13) / .05) ** 2)
    a.height += .0022 * f * a.noise(.05, .009)
    m = smooth(.115, .100, a.Z)
    a.stitches(np.where(a.Y > -.02, np.abs(a.X - .172) - .030, 9), a.Y, rgb(60, 44, 30), .008, mask=m)
    a.carve(.005, 1.2)


def cuff(a):
    a.leather(rgb(98, 76, 55), 1, .9, .86, .6)
    for q in (.012, a.tall - .012):
        a.stitches(a.t - q, a.s, rgb(64, 46, 30), .008)
    a.carve(.005, 1.0)


def cape(a):
    a.cloth(rgb(82, 82, 70), slub=.20, fade=.22, rough=.95)
    a.paint(rgb(64, 60, 50), None, None, .45 * smooth(.2, 1.2, a.clouds(.13)))
    a.paint(rgb(56, 46, 36), .97, 0, .6 * smooth(.62, .42, a.Z + .05 * a.clouds(.07)))
    a.height += .0004 * a.noise(.004)
    e = np.minimum(a.tall - a.t, a.wide / 2 - np.abs(a.s))
    a.stitches(np.where(a.t > .05, e - .012, 9), a.s + a.t, rgb(120, 112, 90), .008)
    a.carve(.006, .8)


def capewool(a):
    a.cloth(rgb(80, 80, 68), slub=.2, fade=.2, rough=.95)


def clasp(a):
    a.steel(tuple(BRONZE), rough=.34)
    x, y = a.s, a.t - a.tall / 2
    r, g = np.hypot(x, y) / .021, np.arctan2(y, x)
    a.height += .0014 * line(r - .88, .13)
    k = np.maximum(line(np.abs(np.sin(3 * g)) * .62 + .10 - r, .10), line(r - .30, .10)) * smooth(.80, .74, r)
    a.paint([.03, .025, .018], .6, .5, smooth(.80, .76, r) * (1 - k))
    a.paint(GOLD, .28, 1, np.maximum(k, line(r - .88, .13)))
    a.height += .0016 * k
    a.carve(.003, 1.3, .8)


def small(tone, rough=.5, metal=False):
    def go(a):
        a.steel(tuple(tone), rough=rough, rust=.4) if metal else a.leather(np.asarray(tone), 1, 1, rough)
        a.carve(.003)
    return go


def lining(a):
    a.cloth(rgb(58, 34, 28), slub=.2)


run("gomli", {"surcoat": surcoat, "skirt": skirt, "trousers": trousers, "mail": mail, "armplate": armplate, "baldric": baldric, "back strap1": baldric, "back strap-1": baldric, "belt": belt, "buckle": buckle,
              "bracer": bracer, "glove": glove, "boot": boot, "cuff": cuff, "cape": cape, "capewool": capewool, "clasp": clasp, "suede": small(rgb(88, 54, 33), .8), "trim": small(HIDE * .7, .55),
              "gold": small(GOLD * .9, .32, True), "lining": lining, "thong": small(HIDE * .55), "thong2": small(rgb(66, 48, 34), .7), "sole": small(rgb(44, 34, 27), .8)})
