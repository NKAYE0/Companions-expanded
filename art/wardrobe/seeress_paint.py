"""Colours and patterns for the Seeress's clothes."""
from paint import TAU, line, np, rgb, run, smooth, soften, tri  # noqa: F401

BONE, DARK, BLUE, STRAW = rgb(176, 166, 146), rgb(40, 35, 33), rgb(84, 86, 86), rgb(150, 138, 84)
BROWN, EARTH, LINEN = rgb(74, 58, 46), rgb(98, 78, 58), rgb(158, 146, 124)


def crosses(a, s, t, size, tone, mask=1.0):
    """Rows of small woven crosses with four squares between them."""
    j = np.floor(t / size)
    x, y = (s / size + .5 * (j % 2)) % 1 - .5, (t / size) % 1 - .5
    step = lambda q: np.round(q * 14) / 14
    x, y = step(x), step(y)
    arm = (np.minimum(np.abs(x), np.abs(y)) < .075) & (np.maximum(np.abs(x), np.abs(y)) < .30)
    foot = (np.maximum(np.abs(x), np.abs(y)) > .21) & (np.maximum(np.abs(x), np.abs(y)) < .30) & (np.minimum(np.abs(x), np.abs(y)) < .15)
    q = np.maximum(np.abs(np.abs(x) - .42), np.abs(np.abs(y) - .42)) < .05
    m = (arm | foot | q).astype(float) * mask
    a.paint(tone, .92, 0, .88 * m)
    a.height += .00035 * m
    return m


def cap(a):
    a.cloth(BLUE * 1.05, slub=.16, fade=.22)
    crosses(a, a.s, a.t, .030, DARK * .8, np.maximum(smooth(-.055, -.030, a.Y), smooth(1.73, 1.76, a.Z)))
    a.stitches(a.t - .010, a.s, BONE * .7, .006)
    a.paint(rgb(60, 50, 42), None, None, .35 * smooth(.1, 1, a.clouds(.08)))
    a.carve(.006, .9)


def halo(a):
    a.cloth(BLUE * 1.15, slub=.16, fade=.20)
    crosses(a, a.s, a.t - .006, .0245, DARK * .7)
    e = np.minimum(a.t, a.tall - a.t)
    a.stitches(e - .006, a.s, BONE, .005)
    a.carve(.005, .9)


def cord(a):
    a.cloth(rgb(92, 84, 76), slub=.2, fade=.25, weave=.0018)
    a.height += .0006 * np.sin(TAU * (a.t + a.s * .8) / .0042)
    a.tint(1 + .35 * np.sin(TAU * (a.t + a.s * .8) / .0042))


def brass(a):
    a.steel((.36, .27, .13), rough=.36, rust=.8, dents=.3)


def bead(a):
    a.paint(rgb(24, 40, 30) * (1 + .5 * a.clouds(.02))[..., None], .28, 0)
    a.height += .0001 * a.noise(.002)


def dark_bead(a):
    a.steel((.085, .085, .095), rough=.24, rust=.3, dents=.2)


def shell(a):
    x, y = a.s / (a.wide * .46), (a.t - a.tall / 2) / (a.tall * .46)
    r = np.hypot(x, y)
    a.paint(rgb(214, 206, 188) * (1 + .10 * a.clouds(.01))[..., None], .30, 0)
    a.paint(rgb(170, 150, 120), None, None, .6 * smooth(.65, 1.0, r))
    slit = .10 + .05 * np.cos(y * 2.2)
    d = np.abs(x - .05 * np.sin(y * 2.4))
    m = smooth(slit, slit * .5, d) * smooth(.86, .78, np.abs(y))
    teeth = smooth(.34, .26, d) * smooth(.80, .72, np.abs(y)) * (np.sin(TAU * y * 5.5) > .35)
    a.paint(rgb(56, 40, 30), .6, 0, np.maximum(m, .85 * teeth))
    a.height -= .0012 * m + .0004 * teeth
    a.carve(.002, 1.2)


def ear(a):
    """The top quarter is whiskers and the rest is plump grains that lean outwards."""
    y = 1 - a.v
    green = rgb(122, 126, 84)
    a.paint(green * (1 + .16 * a.clouds(.02))[..., None], .62, 0)
    k = a.u * 4 % 1
    g = (y * 13 - 1.1 * np.abs(k - .5)) % 1
    grain = np.sqrt(np.clip(1 - (2 * k - 1) ** 2 * .8, 0, 1)) * smooth(0, .25, g) * smooth(1, .72, g)
    a.tint(.42 + .85 * grain)
    a.paint(rgb(186, 180, 132), None, None, .45 * smooth(.55, .95, grain) * smooth(.2, .7, y))
    a.height += .0010 * grain
    top = smooth(.70, .74, y)
    a.paint(rgb(160, 156, 112) * (1 + .3 * np.sin(a.u * 60))[..., None], .6, 0, top)


def straw(a, tone=STRAW, across=None):
    x = a.s if across is None else across
    f = .5 + .5 * np.sin(TAU * x / .0032 + 2.5 * a.noise(.02, .08))
    a.paint(np.asarray(tone) * (.35 + .8 * f + .25 * a.noise(.004, .06))[..., None], .75, 0)
    a.height += .0008 * f


def straw_fan(a):
    """Straw that runs from the middle outwards, darker towards the middle."""
    x = a.u * 400
    f = .5 + .5 * np.sin(TAU * x / 2 + 2.2 * a.noise(.008, .10))
    g = a.noise(.006, .12)
    a.paint(rgb(86, 88, 58) * (.22 + .75 * f + .30 * g)[..., None], .8, 0)
    a.tint(.30 + .85 * smooth(.05, .95, a.v))
    a.height += .0010 * f


def grime(a, z0=.55, z1=.22, k=.55):
    """Mud and wear that grow towards the ground."""
    m = smooth(z0, z1, a.Z + .05 * a.clouds(.08))
    a.paint(rgb(52, 42, 32), .95, 0, k * m)


def patches(a, tones, count, big=.12):
    """Sewn-on patches of other cloth."""
    for i in range(count):
        x, y = a.rng.uniform(-.5, .5) * a.wide, a.rng.uniform(.08, .92) * a.tall
        w, h, g = a.rng.uniform(.5, 1, 2).tolist() + [a.rng.uniform(-.2, .2)]
        u = (a.s - x) * np.cos(g) + (a.t - y) * np.sin(g)
        v = (a.t - y) * np.cos(g) - (a.s - x) * np.sin(g)
        d = np.maximum(np.abs(u) - w * big / 2, np.abs(v) - h * big / 2) + .002 * a.noise(.02)
        m = smooth(.0010, -.0010, d)
        tone = np.asarray(tones[i % len(tones)])
        a.paint(tone * (1 + .18 * a.noise(.03) + .12 * np.sin(TAU * (u + v) / .006))[..., None], .92, 0, m)
        a.height += .0009 * m
        a.shade *= 1 - .4 * np.exp(-((d - .002) / .003) ** 2)
        a.stitches(d + .005, u + v, BONE * .7, .007, wide=.0011, mask=m)


def coarse(a, tone, size=.0042, slub=.25):
    """Thick homespun with threads you can see."""
    a.cloth(tone, slub=slub, fade=.26, weave=size, rough=.94, bump=2.2)
    x = np.sin(TAU * a.s / size) * np.sin(TAU * a.t / size)
    a.tint(1 + .18 * x)


def sleeve(a):
    a.cloth(LINEN, slub=.2, fade=.24, weave=.0020, bump=1.2)
    # Woven bands on the upper arm and above the wrist.
    for y in (.17, .60, .80):
        d = a.v - y
        m = smooth(.030, .027, np.abs(d))
        a.paint(BROWN * .8, None, None, .85 * m)
        z = tri(a.s / .014)
        a.paint(BONE, None, None, .8 * m * smooth(.25, .15, np.abs(np.abs(d) / .027 - z * .8)))
        a.paint(rgb(112, 58, 40), None, None, .8 * line(np.abs(d) - .033, .003))
    a.paint(rgb(98, 84, 64), None, None, .45 * smooth(.2, 1.1, a.clouds(.08)))
    a.carve(.008, 1.0)


def bodice(a):
    coarse(a, rgb(60, 54, 50))
    front = a.Y > .02
    # A laced opening down the front with a woven band on each side.
    x = np.abs(a.X)
    m = smooth(.030, .028, x) * front
    a.paint(rgb(104, 92, 74), None, None, .9 * m)
    z = tri(a.Z / .022)
    a.paint(DARK * .8, None, None, .85 * m * smooth(.0030, .0014, np.abs(x - .008 - .015 * z)))
    a.shade *= 1 - .5 * np.exp(-(x / .003) ** 2) * front
    a.paint(rgb(110, 60, 42), None, None, .8 * line(x - .031, .003) * front)
    patches(a, [rgb(88, 74, 58), rgb(52, 56, 58), rgb(76, 60, 48)], 7, .10)
    a.paint(rgb(96, 82, 64), None, None, .25 * smooth(.3, 1.1, a.clouds(.07)))
    a.carve(.008, 1.0)


def underskirt(a):
    coarse(a, rgb(112, 97, 78), .0036)
    f = a.noise(.012, .25)
    a.tint(1 + .20 * f)
    a.height += .0012 * f
    for y in (.215, .245):
        a.paint(BROWN * .7, None, None, .8 * line(a.Z - y - .085, .005))
    grime(a)
    a.carve(.008, 1.0)


def overskirt(a):
    coarse(a, rgb(66, 57, 50), .0048)
    a.paint(rgb(96, 82, 62), None, None, .45 * smooth(.35, .55, tri(a.s / .058)) * smooth(-.4, .8, a.noise(.03)))
    patches(a, [rgb(92, 80, 62), rgb(48, 52, 54), rgb(82, 58, 44)], 9, .13)
    grime(a, .62, .36, .5)
    a.carve(.008, 1.0)


def diamond(a, base, ink, size):
    """A woven panel covered in nested diamonds."""
    coarse(a, base, .0040)
    x, y = a.s / size, a.t / (size * 1.25)
    r = np.abs((x % 1) - .5) + np.abs((y % 1) - .5)
    m = smooth(.32, .60, tri(r * 3.0 + .15))
    a.paint(ink, None, None, .70 * m * smooth(-1.1, .1, a.noise(.02)))
    a.height += .0006 * m
    for q in (.012, .020):
        a.paint(rgb(116, 64, 44), None, None, .75 * line(a.wide / 2 - np.abs(a.s) - q, .0028))
    grime(a, .66, .42, .45)
    a.carve(.006, 1.0)


def chevrons(a, base, ink):
    coarse(a, base, .0040)
    y = (a.t + .8 * np.abs(a.s)) / .030
    a.paint(ink, None, None, .72 * smooth(.42, .58, tri(y)))
    a.paint(DARK * .7, None, None, .75 * smooth(.88, .95, tri(y)))
    grime(a, .66, .42, .45)
    a.carve(.006, 1.0)


def band(a):
    """The pale embroidered strip down the front."""
    a.cloth(rgb(172, 160, 136), slub=.16, fade=.18, weave=.0020, bump=1.2)
    e = a.wide / 2 - np.abs(a.s)
    for q, w in ((.0045, .0024), (.0095, .0012)):
        a.paint(DARK, None, None, .85 * line(e - q, w))
    crosses(a, a.s, a.t, .036, DARK * .75, smooth(.010, .012, e))
    y = tri(a.t / .018)
    a.paint(rgb(120, 62, 42), None, None, .7 * smooth(.0022, .0010, np.abs(e - .0145 - .003 * y)))
    grime(a, .58, .30, .5)
    a.carve(.004, 1.0)


def band_dark(a):
    a.cloth(rgb(62, 56, 58), slub=.2, fade=.22, weave=.0026, bump=1.4)
    e = a.wide / 2 - np.abs(a.s)
    x, y = a.s / .024, a.t / .030
    r = np.abs((x + .5) % 1 - .5) + np.abs(y % 1 - .5)
    a.paint(rgb(142, 128, 102), None, None, .75 * (line(r - .42, .10) + smooth(.14, .09, r)) * smooth(.010, .012, e))
    a.paint(rgb(132, 120, 98), None, None, .8 * line(e - .006, .0026))
    grime(a, .62, .36, .45)
    a.carve(.004, 1.0)


def belt(a):
    a.leather(rgb(62, 42, 30), 1, 1.0, .46, 1.2, 1)
    d = np.abs(a.t - a.tall / 2)
    a.stitches(d - .0165, a.s, BONE * .6, .006)
    x = np.abs((a.s / .034) % 1 - .5) * .034
    ring = np.abs(np.hypot(x, d) - .0085)
    a.height -= .0010 * line(ring, .0022) + .0010 * line(np.hypot(x, d) - .003, .0022)
    a.carve(.004, 1.4, .5)


def pouch(a):
    a.leather(rgb(104, 76, 52), 1, 1.0, .62, .8, 1)
    a.paint(rgb(70, 50, 36), None, None, .6 * smooth(.030, .055, np.hypot(a.s, a.t - a.tall / 2)))
    a.carve(.006, 1.2, .4)


def hide(a):
    a.leather(rgb(66, 46, 33), 1, .8, .55, .6, 1)


def thread(a):
    f = np.sin(TAU * a.s / .0011 + a.t * 260)
    a.paint(rgb(120, 106, 84) * (1 + .20 * f + .35 * np.sin(a.s * 700))[..., None], .92, 0)
    a.height += .0002 * f


def feather(a):
    """Ragged dark strips and feathers with a pale rib."""
    x = (a.u * 10) % 1 - .5
    a.paint(rgb(46, 40, 38) * (1 + .5 * np.sin(np.floor(a.u * 10) * 2.7))[..., None], .75, 0)
    f = np.sin(TAU * (a.t * 260 + np.abs(x) * 5))
    a.tint(1 + .35 * f)
    a.paint(BONE * .8, None, None, .7 * line(x, .10))
    a.height += .0003 * f


def mantle(a):
    a.cloth(rgb(58, 50, 46), slub=.3, fade=.3, weave=.0050, bump=2.4)
    f = a.noise(.006, .05) + .6 * a.noise(.003, .02)
    a.tint(1 + .35 * f)
    a.height += .0016 * f
    patches(a, [rgb(84, 70, 54), rgb(54, 58, 60)], 6, .08)
    a.carve(.006, 1.1)


def stone(a):
    """Dull beads of many colours."""
    tones = np.array([rgb(70, 74, 78), rgb(108, 92, 72), rgb(54, 40, 34), rgb(42, 56, 62), rgb(132, 118, 98), rgb(88, 48, 34)])
    i = (np.floor(a.u * 5) + 2 * np.floor(a.v * 5)).astype(int) % 6
    a.paint(tones[i] * (1 + .3 * a.clouds(.012))[..., None], .40, 0)
    a.height += .0001 * a.noise(.003)


def bone(a):
    a.paint(rgb(166, 150, 122) * (1 + .22 * a.clouds(.015))[..., None], .5, 0)
    c = np.exp(-(a.noise(.006, .003) / .10) ** 2)
    a.tint(1 - .4 * c)


def disc(a):
    a.steel((.30, .20, .10), rough=.42, rust=1.0, dents=.6)
    x, y = a.s, a.t - a.tall / 2
    r, g = np.hypot(x, y) / .026, np.arctan2(y, x)
    a.height += .0022 * line(r - .88, .10) + .0018 * line(((r * 3.2 - g / TAU) % 1) - .5, .30) * smooth(.80, .74, r)
    a.carve(.003, 1.8, .9)


def wrap(a):
    """Strips of cloth wound round and round the arm."""
    a.cloth(LINEN * .95, slub=.25, fade=.28, weave=.0024, bump=1.6)
    f = (a.v * 6.5 + a.u - .5) % 1
    a.shade *= 1 - .6 * np.exp(-(np.minimum(f, 1 - f) / .06) ** 2)
    a.paint(BROWN * .8, None, None, .8 * line(f - .80, .05) + .7 * line(f - .66, .03))
    a.paint(rgb(92, 78, 58), None, None, .45 * smooth(.2, 1.1, a.clouds(.05)))
    a.carve(.005, 1.1)


def fleece(a, k=1.0):
    f = a.noise(.010) + .7 * a.noise(.004) + .5 * a.noise(.012, .004)
    a.paint(rgb(158, 148, 128) * k * (1 + .22 * f)[..., None], .97, 0)
    a.height += .0030 * f
    a.carve(.005, 1.3)


def lock(a):
    a.paint(None, .97)
    f = np.sin(TAU * a.s / .0016 + 3 * np.sin(a.t * 90))
    a.paint(rgb(170, 160, 138) * (1 + .16 * f)[..., None] * (.60 + .5 * a.v)[..., None], .97, 0)
    a.height += .0004 * f


def shoe(a):
    a.leather(rgb(50, 37, 29), 1, 1.0, .56, 1.0, 1.2)
    a.paint(rgb(70, 60, 46), .9, 0, .45 * smooth(.10, .02, a.Z) + .2 * smooth(.3, 1, a.clouds(.05)))
    a.stitches(np.where(a.Z < .16, a.X - .176, 9), a.t, BONE * .6, .008)
    a.carve(.006, 1.2, .4)


run("seeress", {"cap": cap, "halo": halo, "cord": cord, "brass": brass, "bead": bead, "dark bead": dark_bead, "shell": shell, "ear": ear, "straw": straw, "straw fan": straw_fan, "cap in": lambda a: a.cloth(BLUE * .5),
                "sleeve": sleeve, "bodice": bodice, "underskirt": underskirt, "overskirt": overskirt, "linen in": lambda a: a.cloth(LINEN * .5, slub=.2), "wool in": lambda a: a.cloth(rgb(80, 68, 56), slub=.2),
                "panel left": lambda a: diamond(a, rgb(74, 66, 60), rgb(136, 120, 94), .052), "panel right": lambda a: chevrons(a, rgb(84, 74, 62), rgb(52, 46, 44)), "panel back": lambda a: diamond(a, rgb(66, 60, 58), rgb(118, 104, 84), .065),
                "band": band, "band dark": band_dark, "belt": belt, "pouch": pouch, "hide": hide, "thread": thread, "feather": feather, "mantle": mantle, "stone": stone, "bone": bone, "disc": disc,
                "wrap": wrap, "fleece": fleece, "lock": lock, "shoe": shoe, "sole": hide})
