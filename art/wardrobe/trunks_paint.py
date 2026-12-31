"""Colours and patterns for Trunks' shoulder strap."""
from paint import TAU, line, np, rgb, run, smooth

OLIVE = np.array([.076, .104, .027])


def webbing(a, along=None, across=None, half=None):
    """Thick woven strapping with slanted ribs and a stitched border."""
    long, side = (a.s, a.t) if along is None else (along, across)
    rib = np.sin(TAU * (long / .0026 + np.abs((side / .0060) % 1 - .5) * 1.0))
    a.paint(OLIVE * (1 + .20 * a.clouds(.05) + .14 * rib + .10 * a.noise(.0012))[..., None], .88, 0)
    a.height += .00016 * rib + .00005 * a.noise(.001)
    a.paint([.040, .046, .018], None, None, .45 * smooth(.3, 1.2, a.clouds(.06)))
    a.paint([.165, .190, .070], None, None, .30 * smooth(.4, 1.2, a.clouds(.035)))
    if half:
        d = half - np.abs(side)
        a.stitches(d - .0045, long, rgb(150, 156, 96), .0045, wide=.0009)
        a.height += .0004 * smooth(.003, 0, d)
        a.paint([.200, .215, .100], None, None, .45 * smooth(.0016, 0, d) * smooth(-.3, .8, a.noise(.012)))


def strap(a):
    # The outer rows of the picture are the strap's thin sides.
    side = (a.v - .5) * a.tall
    webbing(a, a.s, side, a.tall / 2 - .004)
    a.carve(.0025, 1.0)


def tail(a):
    side = (a.v - .5) * a.tall
    webbing(a, a.s, side, a.tall / 2 - .003)
    for k in range(5):
        r = np.hypot(a.s - (-.30 + .15 * k) * a.wide, side)
        a.paint([.30, .30, .31], .4, 1, smooth(.0046, .0042, r))
        a.paint([.006, .006, .005], .9, 0, smooth(.0026, .0022, r))
        a.height += .0004 * smooth(.0048, .0040, r) * smooth(.0022, .0030, r)
    a.carve(.0025, 1.0)


def steel(a):
    a.steel((.215, .215, .222), rough=.36, rust=.12, dents=.4)


run("trunks", {"belt": strap, "tail": tail, "webbing": webbing, "steel": steel})
