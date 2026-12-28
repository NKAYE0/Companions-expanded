"""Colours and patterns for the Black Swordsman's armour."""
from paint import TAU, line, np, rgb, run, smooth, tri

BLACK, HIDE = rgb(24, 23, 24), rgb(62, 43, 30)
IRON, BRIGHT = (.080, .079, .081), (.36, .36, .37)


def plate(a, tone=IRON, rivets=True, edge=.004):
    """Blackened steel, worn bright along its edges and scratched all over."""
    a.steel(tone, rough=.40, rust=.35, dents=1.3)
    e = np.minimum(np.minimum(a.t, a.tall - a.t), a.wide / 2 - np.abs(a.s))
    worn = smooth(-.7, .7, a.clouds(.03))
    a.paint(BRIGHT, .30, 1, .85 * smooth(edge, .0008, np.minimum(a.t, a.tall - a.t)) * worn)
    a.paint(BRIGHT, .32, 1, .45 * smooth(.012, .0, np.abs(a.s)) * worn)
    a.paint((.16, .16, .165), .34, 1, .5 * smooth(.3, 1.2, a.clouds(.05)))
    a.height += .0011 * line(a.tall - a.t - .007, .0035)
    if rivets:
        w = a.wide / 2
        a.rivets([(s * k * w, a.tall - .013) for s in (-1, 1) for k in (.44, .22)], .0032, (.24, .24, .25))
    a.carve(.004, 1.3, .9)


def chest(a):
    a.leather(BLACK, 1, .8, .46, .6, .7)
    # Shaped panels with double seams.
    x, z = np.abs(a.X), a.Z
    front = a.Y > 0
    for d in (np.where(front, z - (1.235 + .035 * smooth(0, .12, x)), z - 1.26), np.where(front, x - (.105 - .035 * smooth(1.23, 1.0, z)), x - .085), np.where(front & (z < 1.235), a.X, 9)):
        a.height -= .0016 * np.exp(-(d / .0022) ** 2)
        a.shade *= 1 - .5 * np.exp(-(d / .003) ** 2)
        for k in (-1, 1):
            a.stitches(d - k * .005, a.Z + a.s, rgb(12, 12, 13), .005, depth=.0003)
    a.tint(1 + .35 * a.noise(.06, .02) * .5)
    a.carve(.006, 1.0, .5)


def trousers(a):
    a.leather(rgb(27, 26, 28), 1, .7, .58, .5, .6)
    for q in (-.25, .25):
        a.stitches(a.u - .5 - q, a.t, rgb(12, 12, 13), .006, depth=.0003)
    a.height += .0010 * a.noise(.05, .012)
    a.carve(.006, 1.0)


def cloth(tone):
    def go(a):
        a.cloth(tone, slub=.25, fade=.28, rough=.95, weave=.0020, bump=1.6)
        a.height += .0008 * a.noise(.06, .008)
        a.tint(1 + .3 * a.noise(.05, .008))
        a.carve(.005)
    return go


def sling(a, wide=None, holes=True):
    a.leather(HIDE, 1, 1.2, .48, .8, .7)
    long, across, w = (a.s, a.t - a.tall / 2, a.tall) if a.wide > a.tall else (a.t, a.s, a.wide)
    d = np.abs(across)
    a.stitches(d - (w * .36), long, rgb(34, 22, 15), .006)
    a.height += .0010 * line(d - w * .42, .003)
    if holes:
        r = np.hypot(across, ((long / .042) % 1 - .5) * .042)
        m = smooth(.0042, .0032, r)
        a.paint(np.array([.24, .235, .22]), .34, 1, m)
        a.height += .0012 * m
    a.carve(.004, 1.2, .5)


def belt(a):
    a.leather(HIDE * .95, 1, 1.2, .46, .8, .7)
    d = np.abs(a.t - a.tall / 2)
    a.stitches(d - .0225, a.s, rgb(34, 22, 15), .006)
    u = ((a.s / .034) % 1 - .5) * .034
    for q in (-.010, .010):
        m = smooth(.0050, .0040, np.hypot(u, a.t - a.tall / 2 - q))
        a.paint(np.array([.27, .26, .245]), .32, 1, m)
        a.height += .0016 * m
    a.carve(.004, 1.2, .5)


def lacing(a):
    long, across = (a.s, a.t - a.tall / 2) if a.wide > a.tall else (a.t, (a.u - .5) * a.wide)
    long = long - long.min()
    a.leather(HIDE * .9, 1, 1.2, .50, .8, .7)
    k = .021
    x = np.minimum(np.abs(across / .013 - (tri(long / (2 * k)) * 2 - 1)), np.abs(across / .013 + (tri(long / (2 * k)) * 2 - 1)))
    m = smooth(.0145, .0135, np.abs(across)) * smooth(.012, .016, long) * smooth(.150, .146, long)
    a.shade *= 1 - .5 * m
    a.paint(rgb(18, 13, 10), .9, 0, .75 * smooth(.004, .002, np.abs(across)))
    c = smooth(.30, .16, x) * m
    a.paint(rgb(112, 84, 56), .75, 0, c)
    a.height += .0020 * c
    r = np.hypot(np.abs(across) - .0145, ((long / k) % 1 - .5) * k)
    a.paint([.24, .23, .21], .34, 1, smooth(.0036, .0026, r) * (long < .15))
    a.carve(.004, 1.2, .5)


def pouch(a):
    a.leather(HIDE * .9, 1, 1.2, .52, .8, .7)
    y = a.v
    flap = .56 - .10 * smooth(.35, 0, np.abs(a.u - .5))
    a.shade *= 1 - .6 * np.exp(-((y - flap - .015) / .02) ** 2)
    a.height += .0022 * smooth(flap + .008, flap - .008, y)
    a.stitches((y - flap + .05) * a.tall, a.s, rgb(34, 22, 15), .006)
    r = np.hypot(a.s, (y - flap + .10) * a.tall)
    m = smooth(.0060, .0048, r)
    a.paint([.28, .27, .25], .32, 1, m)
    a.height += .002 * m
    a.carve(.004, 1.2, .5)


def wrap(a):
    tone = rgb(150, 140, 122)
    d = (a.t + .22 * a.s * smooth(-1, 1, np.sin(a.t * 60))) / .017
    k = d % 1
    a.cloth(tone, slub=.22, fade=.22, rough=.95, weave=.0018, bump=1.8)
    a.colour *= (.62 + .45 * smooth(0, .35, k))[..., None]
    a.height += .0018 * (1 - k)
    a.shade *= 1 - .55 * smooth(.86, 1, k) - .2 * smooth(.12, 0, k)
    a.paint(rgb(92, 72, 54), .95, 0, .45 * smooth(.2, 1.2, a.clouds(.05)))
    a.carve(.004, 1.0)


def gauntlet(a):
    plate(a, (.115, .115, .122), False)
    w, v = a.wide, a.t / a.tall
    for q in (.10, .165, .865, .925):
        a.height += .0010 * line((v - q) * a.tall, .003)
        a.shade *= 1 - .3 * line((v - q) * a.tall - .003, .003)
    for x in (-.25, .25):
        d = np.where((v > .17) & (v < .86), np.abs(a.u - .5 - x) * w, 9)
        a.height -= .0018 * np.exp(-(d / .0016) ** 2)
        a.shade *= 1 - .6 * np.exp(-(d / .0022) ** 2)
    a.rivets([(x * w + s * .010, q * a.tall) for x in (-.25, .25) for s in (-1, 1) for q in np.linspace(.24, .80, 6)] + [(x, .132 * a.tall) for x in np.arange(-.44, .45, .11) * w], .0036, (.30, .30, .31))
    a.paint(BRIGHT, .30, 1, .5 * smooth(.010, 0, np.abs(a.s)) * smooth(-.4, .8, a.clouds(.03)))
    a.carve(.004, 1.2, .8)


def dark(a):
    a.leather(rgb(20, 19, 20), 1, .5, .62)


def metal(tone, rough=.34):
    return lambda a: a.steel(tone, rough=rough, rust=.3)


names = {f"greave{i}": plate for i in range(5)} | {f"small plate{i}": plate for i in range(3)} | {f"arm plate{i}": plate for i in range(5)} | {f"hand plate{i}": lambda a: plate(a, (.115, .115, .122), False) for i in range(4)}
run("swordsman", names | {"great plate": lambda a: plate(a, (.095, .095, .10), True, .006), "chest": chest, "trousers": trousers, "cap": trousers, "cowl": cloth(rgb(40, 39, 42)), "scarf": cloth(rgb(40, 39, 42)), "sling": sling, "sling thin": lambda a: sling(a, holes=False), "back sling": lambda a: sling(a, holes=False),
                          "belt": belt, "lacing": lacing, "pouch": pouch, "wrap": wrap, "wrap hand": wrap, "gauntlet": gauntlet, "iron glove": dark, "dark": dark, "strap": lambda a: a.leather(HIDE * .8, 1, 1, .5), "iron": metal((.13, .13, .14)), "steel": metal((.34, .34, .35), .28)})
