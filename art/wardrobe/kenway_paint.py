"""Colours and patterns for Edward Kenway's outfit."""
from paint import TAU, line, np, rgb, run, smooth, tri

CREAM, BLUE, RED = rgb(196, 184, 160), rgb(66, 84, 93), rgb(98, 32, 29)
HIDE, DARK, THREAD = rgb(98, 74, 54), rgb(40, 36, 35), rgb(150, 122, 88)


def linen(a, tone=CREAM, dirt=.45, bump=1.0):
    a.cloth(tone, slub=.05, fade=.16, rough=.92, bump=1.2 * bump)
    a.paint(rgb(118, 98, 74), .95, 0, dirt * smooth(.25, 1.3, a.clouds(.09)))
    a.paint(rgb(80, 68, 56), .95, 0, dirt * .5 * smooth(.6, 1.4, a.clouds(.04)))


def worn_hide(a, tone=HIDE, rough=.62):
    a.leather(tone, 1, 1.4, rough, .9, .9)
    a.paint(np.asarray(tone) * 2.0, rough + .1, 0, .35 * smooth(.3, 1.2, a.clouds(.035)))


def waistcoat(a):
    linen(a)
    x = np.abs(a.s)
    blue = smooth(.046, .0475, x)
    b = 1 + .22 * a.clouds(.08) + .10 * a.noise(.0022, .05)
    a.paint(BLUE * b[..., None], .9, 0, blue)
    a.height += .0014 * line(x - .047, .003)
    for q in (.0415, .053):
        a.stitches(x - q, a.t, THREAD * .7, .006)
    front = 1 - blue
    for q in (1.330, 1.215, 1.165):
        a.height -= .0010 * np.exp(-((a.Z - q) / .0018) ** 2) * front
        a.shade *= 1 - .5 * np.exp(-((a.Z - q) / .0022) ** 2) * front
        a.stitches(np.where(front > .5, a.Z - q + .005, 9), a.s, THREAD * .6, .006)
    a.shade *= 1 - .6 * np.exp(-(a.s / .0016) ** 2) * (a.Z < 1.40)
    a.carve(.005, 1.0)


def vest(a):
    worn_hide(a)
    x, z, front = np.abs(a.X), a.Z, a.Y > 0
    gate = np.interp(z, [.98, 1.15, 1.30, 1.42, 1.50], [.060, .068, .074, .082, .092])
    d = np.where(front, x - gate - .009, 9)
    a.stitches(d, z, THREAD, .006)
    a.stitches(d - .005, z, THREAD, .006)
    # Straps with buttons, a chest pocket and seams at the back.
    for q in (1.205, 1.265, 1.325):
        m = smooth(.0095, .0085, np.abs(z - q)) * smooth(.052, .050, x - gate) * front
        a.height += .0018 * m
        a.shade *= 1 - .45 * front * (smooth(.013, .0095, np.abs(z - q)) * smooth(.056, .052, x - gate) - m).clip(0)
        a.stitches(np.where(m > .5, np.abs(z - q) - .0065, 9), a.s, THREAD, .005)
        r = np.where(front, np.hypot(x - gate - .044, z - q), 9)
        k = smooth(.0045, .0036, r)
        a.paint([.30, .27, .20], .36, 1, k)
        a.height += .0014 * k
    p = np.maximum(np.abs(x - .125) / .030, np.abs(z - 1.395) / .024)
    m = smooth(1.0, .97, p) * front
    a.height += .0014 * m
    a.stitches(np.where(front, (p - .88) * .027, 9), a.s + z, THREAD, .005)
    for d in (np.where(front, 9, x - .060), np.where(front, 9, a.X), np.where(front, 9, z - 1.40)):
        a.height -= .0010 * np.exp(-(d / .002) ** 2)
        a.shade *= 1 - .45 * np.exp(-(d / .0026) ** 2)
        a.stitches(d - .005, z + a.s, THREAD, .006)
    a.carve(.005, 1.2, .5)


def blue(a):
    a.cloth(BLUE, slub=.18, fade=.24, rough=.92, bump=1.2)
    a.paint(rgb(104, 124, 128), None, None, .30 * smooth(.2, 1.2, a.clouds(.07)))
    a.carve(.005)


def tails(a):
    blue(a)
    a.paint(rgb(70, 66, 60), .95, 0, .65 * smooth(.40, .54, a.t + .03 * a.clouds(.05)))
    a.height += .0012 * a.noise(.02, .16)
    a.tint(1 + .16 * a.noise(.02, .16))
    a.stitches(np.where(a.t > .05, a.f_side - np.interp(a.t, [0, .12, .30, .54], [.004, .030, .095, .170]) - .010, 9), a.t, rgb(120, 134, 134), .007)
    a.carve(.006)


def tabs(a):
    linen(a, dirt=.6)
    s = a.f_side
    a.paint(BLUE, .9, 0, smooth(.112, .114, s))
    a.height += .0012 * line(s - .113, .003)
    a.stitches(s - .107, a.t, THREAD * .7, .007)
    a.stitches(a.t - .245 + .22 * np.abs(s - .06) + .010, a.s, THREAD * .7, .007)
    a.height += .0008 * a.noise(.03, .12)
    a.carve(.005)


def flaps(a):
    worn_hide(a, HIDE * .85)
    s = a.f_side
    for q in (.170, .235, .30):
        a.stitches(s - q, a.t, THREAD, .007)
    a.height += .0014 * line(s - .235, .006)
    a.stitches(a.t - .222, a.s, THREAD, .007)
    for q in (.10, .16):
        m = smooth(.009, .008, np.abs(a.t - q)) * smooth(.028, .027, np.abs(s - .2025))
        a.height += .0018 * m
        a.shade *= 1 - .4 * (smooth(.013, .009, np.abs(a.t - q)) * smooth(.032, .028, np.abs(s - .2025)) - m).clip(0)
    a.carve(.005, 1.2, .5)


def sleeve(a):
    linen(a, dirt=.35)
    a.carve(.007, 1.0)


def sash(a):
    a.cloth(RED, slub=.22, fade=.26, rough=.90, bump=1.4)
    f = a.noise(.10, .009) + .5 * a.noise(.06, .005)
    a.height += .0022 * f
    a.tint(1 + .30 * f)
    a.carve(.005, 1.1)


def tail(a):
    a.cloth(RED, slub=.22, fade=.26, rough=.90, bump=1.2)
    a.paint(rgb(74, 34, 28), None, None, .4 * smooth(.2, 1.2, a.clouds(.08)))
    a.carve(.005)


def trousers(a):
    a.cloth(rgb(84, 74, 62), slub=.20, fade=.26, rough=.94, bump=1.3)
    a.paint(rgb(54, 46, 38), .95, 0, .6 * smooth(.56, .38, a.Z + .04 * a.clouds(.04)))
    a.stitches(a.u - .5 - .25, a.t, rgb(48, 42, 36), .007)
    a.carve(.006, 1.0)


def dark_strap(a, tone=DARK, rough=.46):
    a.leather(tone, 1, 1.3, rough, .8, .7)
    long, across, w = (a.s, a.t - a.tall / 2, a.tall) if a.wide > a.tall else (a.t, a.s, a.wide)
    a.stitches(np.abs(across) - w * .37, long, rgb(84, 72, 60), .006)
    a.carve(.004, 1.2, .6)


def pad(a):
    worn_hide(a, HIDE * .72, .58)
    x, half = a.s, a.wide / 2 * 1.30 / np.pi
    e = np.minimum(np.minimum(a.t, a.tall - a.t), half - np.abs(x))
    for q in (.008, .013):
        a.stitches(e - q, x + a.t, THREAD, .006)
    a.height += .0022 * smooth(.016, .024, e)
    a.shade *= 1 - .4 * np.exp(-((e - .018) / .004) ** 2)
    a.carve(.005, 1.3, .8)


def guard(a):
    a.leather(DARK, 1, 1.5, .44, .9, .8)
    a.paint(rgb(96, 88, 82), .55, 0, .35 * smooth(.3, 1.2, a.clouds(.03)))
    half = a.wide / 2 * 1.95 / np.pi
    e = half - np.abs(a.s)
    a.height += .0016 * smooth(.030, .026, e)
    a.stitches(e - .029, a.t, rgb(92, 80, 68), .006)
    for q in (.30, .66):
        a.height -= .0010 * np.exp(-((a.t - q * a.tall) / .002) ** 2)
        a.stitches(a.t - q * a.tall - .005, a.s, rgb(92, 80, 68), .006)
    a.rivets([(s * (half - .016), q * a.tall) for s in (-1, 1) for q in np.linspace(.12, .90, 6)], .0055, (.34, .33, .31), high=.0020)
    a.carve(.004, 1.3, .8)


def bracer(a):
    a.leather(DARK, 1, 1.5, .42, .9, .8)
    a.paint(rgb(98, 88, 80), .52, 0, .38 * smooth(.3, 1.2, a.clouds(.03)))
    for q in (.24, .50, .74):
        a.height += .0016 * smooth(.0015, -.0015, a.t - q * a.tall)
        a.shade *= 1 - .5 * np.exp(-((a.t - q * a.tall - .001) / .002) ** 2)
        a.stitches(a.t - q * a.tall + .006, a.s, rgb(92, 80, 68), .006)
    d = np.abs(a.u - .5) * a.wide
    a.shade *= 1 - .4 * line(d - .030, .003)
    a.stitches(d - .035, a.t, rgb(92, 80, 68), .006)
    a.carve(.004, 1.3, .8)


def frill(a):
    linen(a, rgb(206, 196, 174), .3)
    a.stitches(a.tall - a.t - .004, a.s, rgb(150, 138, 112), .004)
    a.shade *= .75 + .25 * smooth(0, .3, a.v)


def hood(a):
    linen(a, rgb(200, 190, 168), .45)
    d = a.X
    back = (a.Y < .05) | (a.Z > 1.80)
    a.height += .0016 * line(np.where(back, d, 9), .005)
    for k in (-1, 1):
        a.stitches(np.where(back, d - k * .006, 9), a.t, THREAD, .006)
    z = a.Z
    gate = np.interp(z, [1.40, 1.46, 1.52, 1.58, 1.65, 1.71, 1.755, 1.795], [.0, .030, .062, .084, .094, .076, .044, .0])
    rim = np.where((a.Y > .03) & (z < 1.80), np.abs(a.X) - gate, 9)
    a.stitches(rim - .012, z + a.s, THREAD, .006)
    a.stitches(a.tall - a.t - .012, a.s, THREAD, .006)
    a.paint(rgb(110, 92, 70), None, None, .45 * smooth(1.50, 1.42, z + .02 * a.clouds(.05)))
    a.carve(.006, 1.0)


def bone(a):
    a.paint(rgb(150, 146, 138) * (1 + .2 * a.clouds(.02))[..., None], .38, .8)
    a.carve(.003)


def metal(tone, rough=.32):
    return lambda a: a.steel(tone, rough=rough, rust=.5)


run("kenway", {"waistcoat": waistcoat, "vest": vest, "collar": blue, "blue": blue, "tails": tails, "tabs": tabs, "flaps": flaps, "sleeve": sleeve, "sash": sash, "sash tail": tail, "sash red": tail, "trousers": trousers,
               "belt": dark_strap, "slim belt": dark_strap, "bracer strap": dark_strap, "strap": lambda a: a.leather(DARK, 1, 1.2, .5), "sling": lambda a: dark_strap(a, HIDE * .55), "pad": pad, "sleeve guard": guard,
               "bracer": bracer, "frill": frill, "hood": hood, "cream": linen, "hide": worn_hide, "bone": bone, "steel": metal((.34, .33, .31)), "dark spot": lambda a: a.paint([.005, .005, .005], .9, 0)})
