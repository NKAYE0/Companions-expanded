"""Colours and patterns for Count Serenno's clothes."""
from paint import TAU, line, np, rgb, run, smooth, tri

BLACK, BROWN, BRONZE = rgb(15, 14, 15), rgb(66, 47, 37), rgb(112, 72, 40)


def silk(a, tone=BLACK, sheen=.70):
    a.cloth(tone, slub=.10, fade=.22, rough=sheen, weave=.0012, bump=.35)
    # Soft creases caught by the light.
    f = a.noise(.10, .020) + .6 * a.noise(.05, .012)
    a.height += .0011 * f
    a.tint(1 + .22 * f)


def tunic(a):
    silk(a)
    front = a.Y > .0
    # The front closes with one long edge that starts at the collar and crosses the chest.
    x = a.X - (-.030 + .055 * smooth(1.46, 1.30, a.Z) + .010 * smooth(1.2, 1.0, a.Z))
    a.height += .0016 * smooth(.0015, -.0015, x) * front
    a.shade *= 1 - .5 * np.exp(-((x - .001) / .003) ** 2) * front
    a.stitches(np.where(front, x + .007, 9), a.Z, rgb(8, 8, 8), .005, depth=.0003)
    seam = np.where(front, 9, a.X)
    a.shade *= 1 - .35 * np.exp(-(seam / .002) ** 2)
    a.carve(.008, .9)


def sleeve(a):
    silk(a)
    a.stitches(a.tall - a.t - .014, a.s, rgb(8, 7, 7), .005, depth=.0003)
    a.carve(.008, .9)


def skirt(a):
    silk(a)
    a.stitches(a.tall - a.t - .016, a.s, rgb(8, 7, 7), .005, depth=.0003)
    a.carve(.008, .9)


def collar(a):
    silk(a)
    a.height += .0012 * np.sin(a.t / .012 * TAU + 1.5 * np.sin(a.s * 30)) * .5
    a.shade *= 1 - .4 * line(a.s + .010 - .1 * a.t, .003)
    a.carve(.006, .9)


def trousers(a):
    a.cloth(rgb(17, 16, 16), slub=.14, fade=.25)
    a.carve(.008, .9)


def belt(a):
    a.leather(rgb(70, 38, 26), 1, .8, .40, .2, .3)
    d = np.abs(a.t - a.tall / 2)
    a.height -= .0008 * line(d - .0225, .0016)
    a.stitches(d - .0225, a.s, rgb(52, 28, 18), .005)
    a.carve(.004, 1.0, .5)


def buckle(a):
    a.steel((.42, .39, .37), rough=.26, rust=.25, dents=.3)
    y = a.t - a.tall / 2
    m = smooth(.030, .029, np.abs(y)) * smooth(.040, .039, np.abs(a.s))
    r = tri(y / .0135 + .5)
    a.height += .0034 * m * np.sqrt(np.clip(r, 0, 1))
    a.colour *= (1 - .55 * m * smooth(.30, .02, r))[..., None]
    a.shade *= 1 - .6 * m * smooth(.25, .0, r)
    a.carve(.003, 1.2, .7)


def cloak(a):
    a.cloth(BROWN, slub=.18, fade=.18, rough=.93)
    # Quilted pleats over the shoulders.
    m = smooth(1.385, 1.405, a.Z + .012 * np.cos(a.X * 20)) * smooth(.05, .075, np.abs(a.X))
    d = np.abs(a.X) / .0165
    a.height += .0042 * m * np.sqrt(np.clip(tri(d), 0, 1))
    a.colour *= (1 - .42 * m * smooth(.30, 0, tri(d)))[..., None]
    a.shade *= 1 - .45 * m * smooth(.25, 0, tri(d))
    a.paint(rgb(38, 28, 23), None, None, .4 * smooth(.45, .15, a.Z + .06 * a.clouds(.1)))
    e = np.minimum(a.tall - a.t, a.wide / 2 - np.abs(a.s))
    a.stitches(np.where(a.t > .1, e - .014, 9), a.s + a.t, rgb(30, 21, 17), .007)
    a.carve(.006, .9)


def lining(a):
    a.cloth(BRONZE, slub=.12, fade=.20, rough=.60, weave=.0013, bump=.5)
    a.carve(.008)


def cloak_collar(a):
    a.cloth(BROWN, slub=.18, fade=.18, rough=.93)
    a.stitches(a.t - .006, a.s, rgb(30, 21, 17), .006)


def clasp(a):
    a.steel((.44, .43, .41), rough=.26, rust=.35, dents=.3)
    x, y = a.s, a.t - a.tall / 2
    r, g = np.hypot(x, y) / .025, np.arctan2(y, x)
    pet = np.abs(np.cos(4 * g))
    a.height += .0030 * smooth(.95, .5, r + .22 * (1 - pet)) * (.4 + .6 * pet) * smooth(.30, .42, r)
    a.height += .0030 * np.sqrt(np.clip(1 - (r / .30) ** 2, 0, 1))
    inner = np.abs(np.sin(4 * g))
    a.height += .0014 * smooth(.66, .50, r) * smooth(.32, .40, r) * inner
    a.carve(.0025, 1.8, .9)
    a.paint([.02, .018, .016], .7, .3, .7 * smooth(.9, .5, a.shade))


def silver(a):
    a.steel((.44, .43, .41), rough=.26, rust=.3)


run("serenno", {"tunic": tunic, "sleeve": sleeve, "skirt": skirt, "collar": collar, "trousers": trousers, "belt": belt, "buckle": buckle, "cloak": cloak, "cloak inside": lining, "cloak collar": cloak_collar,
                "clasp": clasp, "silver": silver, "lining": lining, "black": sleeve})
