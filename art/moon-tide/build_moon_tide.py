"""Builds the model and textures for the blue katana and its scabbard. Run sculpt.py first, then: python build_moon_tide.py [--quick]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path[:0] = [ART, os.path.join(ART, "red-death")]
import katana  # noqa: E402
import build_red_death as base  # noqa: E402
from build_red_death import Relief, scabbard, serpent  # noqa: E402
from forge import Atlas, Canvas, blur, export, follow, paint_all, smooth  # noqa: E402
from katana import UV, finish, oval, settings, sizes, tube, width, wrap_field  # noqa: E402
from patterns import scales  # noqa: E402
from skin import Skin, piece  # noqa: E402

FILE = "ce_moon_tide"
OUT = os.path.join(HERE, "output")
katana.BACK, katana.RIDGE = .07, .66
BACK, RIDGE = katana.BACK, katana.RIDGE

K = settings(
    handle=31.0, blade=89.0, radius=205.0, lean=.14, hand=5.5,
    wide=3.45, wide_tip=3.0, thick=.38, point=5.6, groove=False, spread=.1, gloss=.17,
    grip=(1.95, 1.42), pitch=1.30, gap=1.36, cover=.30, collar=2.6, collar_metal=((.80, .53, .18), .25, 1), fancy=1,
    guard="", guard_size=7.7, guard_thick=.68, fuchi=1.3, cap=1.8, sheath=(2.05, 1.24))
K.lotus = -K.handle / 2 + 3.1                     # where the pommel's own zero sits
K.wrap_low, K.fuchi_low = K.lotus + .62 + .55, K.guard_low - .62
K.start, K.end = K.seat + .06, K.tip + 1.5
K.mouth, K.foot = 5.2, 7.0
K.half_round = K.sheath_around / 2

GOLD, OLD_GOLD = np.array([.88, .59, .19]), np.array([.34, .18, .05])
DEEP, NAVY, COBALT, SKY = np.array([.002, .005, .024]), np.array([.005, .014, .085]), np.array([.012, .055, .48]), np.array([.16, .40, .95])
WHITE, PEARL = np.array([.88, .91, .96]), np.array([.86, .89, .93])


# ---------- drawing ----------

BACK_LINE = follow([(-1.7, 0), (-1.0, .10), (-.45, .40), (-.05, .86), (.28, 1.10), (.60, 1.10), (.82, .92), (.80, .66)], 60)
FRONT_LINE = follow([(.85, 0), (.40, .10), (.21, .32), (.23, .60), (.40, .81), (.60, .83), (.74, .76), (.80, .66)], 60)


def wave(pen, x, y, size, way=1, body=0, line=255, foam=255, thin=.05, claws=9):
    """One great wave, breaking towards "way". It covers whatever was drawn before it."""
    at = lambda q: [(x + way * size * a, y - size * b) for a, b in q]
    edge = np.concatenate([BACK_LINE, FRONT_LINE[::-1]])
    pen.polygon(at(edge), body)
    for k in (.18, .36, .54, .72, .88):
        q = BACK_LINE * (1 - k) + FRONT_LINE * k
        last = int(58 - 16 * abs(k - .5))
        pen.stroke(at(q[3:last]), thin * .70, thin * .85, line)
    pen.stroke(at(BACK_LINE[::3]), thin, thin * 1.5, line)
    pen.stroke(at(FRONT_LINE[::3]), thin * .9, thin * .8, line)
    # Claws of foam along the front of the curl.
    go = np.gradient(FRONT_LINE, axis=0)
    go /= np.linalg.norm(go, axis=1, keepdims=True)
    out = np.stack([go[:, 1], -go[:, 0]], 1)
    for i, f in enumerate(np.linspace(.40, 1.0, claws)):
        j = min(int(f * 59), 59)
        p, n, g, b = FRONT_LINE[j], out[j], go[j], .75 + .25 * np.sin(i * 2.3)
        claw = [p - n * .02, p + n * .10 * b, p + n * .19 * b + g * .05, p + n * .20 * b + g * .15 * b, p + n * .13 * b + g * .19 * b]
        pen.stroke(at(follow(claw, 9)), min(thin * 1.9, size * .055), thin * .6, foam)
        for s in (-.045, .05):
            pen.dot(*at([p + g * s + n * .04])[0], size * .030, foam)
    for i in range(7):
        j = 40 + i * 3
        pen.dot(*at([BACK_LINE[min(j, 59)]])[0], size * (.035 + .012 * (i % 2)), foam)
    for a, b, r in ((1.02, .78, .030), (1.10, .56, .022), (.96, 1.05, .026), (1.16, .92, .018), (.62, 1.30, .020), (1.25, .70, .014)):
        pen.dot(*at([(a, b)])[0], size * r, foam)


def crane(pen, x, y, size, tilt=0.0, way=1, fill=255, gap=0):
    """A flying crane seen from the side, with its feathers cut apart."""
    R = np.array([[np.cos(tilt), -np.sin(tilt)], [np.sin(tilt), np.cos(tilt)]])
    at = lambda q: [(x + way * size * a, y - size * b) for a, b in np.asarray(q, float) @ R.T]
    for root, tip, n, droop in (((.02, .06), (-.55, 1.0), 9, .18), ((.16, .05), (.42, .92), 8, .12)):
        bone = follow([root, np.add(root, tip) * [.35, .62], tip], 30)
        for i in range(n):
            a = bone[int(29 * (i + 1) / n)]
            long = .30 + .34 * np.sin(np.pi * (i + 1.5) / (n + 2))
            e = a + np.array([-.62 * long, -.10 * long - droop * i / n])
            pen.stroke(at(follow([a, (a + e) / 2 + [0, .035], e], 8)), size * .085, size * .035, fill)
            pen.stroke(at([a + [0, -.045], e + [.05, -.05]]), size * .016, size * .010, gap)
        pen.stroke(at(bone[::3]), size * .07, size * .05, fill)
    pen.stroke(at(follow([(-.52, -.10), (-.20, -.03), (.10, .0), (.34, .02)], 14)), size * .07, size * .16, fill)
    pen.stroke(at(follow([(.30, .03), (.52, .10), (.72, .06), (.90, .12)], 12)), size * .09, size * .04, fill)
    pen.stroke(at([(.90, .12), (1.14, .13)]), size * .04, size * .008, fill)
    for b in (-.10, -.15):
        pen.stroke(at([(-.45, b), (-1.05, b - .05)]), size * .022, size * .014, fill)


def sea(u, v, size):
    """The old pattern of overlapping half rings. Returns how high each spot stands, from 0 to 1."""
    best = np.zeros(np.broadcast(u, v).shape)
    done = np.zeros(best.shape, bool)
    row = np.floor(v / (size / 2)).astype(int)
    for back in (2, 1, 0, -1):
        r = row + back
        cu = (np.round(u / size - .5 * (r % 2)) + .5 * (r % 2)) * size
        d = np.hypot(u - cu, v - (r + 1) * size / 2 + size * .5) / (size / 2)
        put = (d < 1) & ~done
        best = np.where(put, .5 + .5 * np.cos(2 * np.pi * d * 3.0), best)
        done |= put
    return best


def gold(c, stand, rough=.22, deep=34):
    """Polished gold, brown in the hollows."""
    cloud = c.clouds(1.6)
    peak = np.clip((c.height - blur(c.height, .06 * c.scale)) * deep, -1, 1)
    k = np.clip(.66 + .5 * peak + .08 * cloud, 0, 1)[..., None]
    c.paint(OLD_GOLD + (GOLD - OLD_GOLD) * k, rough=rough + .05 * cloud + .14 * (1 - k[..., 0]), metal=1, mask=stand)


# ---------- the blade ----------

def paint_blade(k):
    c = Canvas(k.blade + .5, k.wide + .4, k.px)
    a, v = c.s + k.seat - .3, c.t - .15
    w = np.maximum(width(k, a), .01)
    e, q, turn = w - v, v / w, k.tip - k.point
    flat = smooth(RIDGE + .004, RIDGE - .004, q)
    brushed = .6 * c.noise(2.2, .014) + .4 * c.noise(.7, .012)
    flow = 1.3 * c.noise(8.0, 1.0) + .7 * c.noise(3.0, .5) + .2 * c.noise(.9, .25) + .6 * c.t
    layers, hair = .5 + .5 * np.sin(2 * np.pi * flow * 2.2), .5 + .5 * np.sin(2 * np.pi * flow * 8)
    # Night blue along the back, a brighter blue below the ridge and a pale edge.
    c.paint(NAVY * (.55 + .55 * layers + .12 * hair)[..., None], rough=.27 - .06 * layers, metal=1)
    down = smooth(RIDGE, 1.0, q)
    c.paint((COBALT * .62 + (COBALT * 1.15 - COBALT * .62) * down[..., None]) * (.88 + .20 * layers + .07 * brushed)[..., None], rough=k.gloss + .03 * hair, mask=1 - flat)
    wave_ = .40 + .10 * np.sin(2 * np.pi * a / 7.3) + .11 * np.abs(np.sin(np.pi * a / 2.45 + .6 * np.sin(a / 6.1))) + .02 * c.noise(.5, 9)
    wave_ = wave_ * np.clip(w / k.wide_tip, .3, 1)
    mist = smooth(-.10, .13, wave_ - e + .03 * c.noise(.12)) * (1 - flat)
    c.paint(SKY * (1 + .06 * brushed)[..., None], rough=k.gloss + .05, mask=mist * .78)
    c.tint(1 + .55 * np.exp(-((wave_ - e) / .030) ** 2) * (1 - flat))
    c.paint(WHITE, rough=.15, mask=smooth(.075, .01, e) * .9)
    line = np.exp(-((a - turn - .02) / .022) ** 2) * (q > RIDGE)
    c.tint(1 + .35 * line)
    c.height += .004 * smooth(-.03, .03, a - turn) * (q > RIDGE) + .0004 * brushed
    # The engraved picture: a stormy sea at the guard, cranes over calm water, and the moon near the point.
    top, low = BACK * w + .06, RIDGE * w - .08
    begin, finish_ = k.seat + k.collar + .35, k.tip - 3.4 + 2.0 * (1 - q / RIDGE)
    room = np.minimum(np.minimum(v - top, low - v), np.minimum(a - begin, finish_ - a) * .8)
    frame, panel = smooth(.0, .012, room) * smooth(.050, .038, room), smooth(.050, .065, room)
    bottom = lambda s: .15 + RIDGE * float(width(k, s + k.seat - .3)) - .06
    r = np.random.default_rng(12)
    moon = (k.blade * .855, .98, .60)

    def picture(pen):
        # Thin bands of mist.
        for i in range(46):
            x, y, l = r.uniform(k.blade * .34, k.blade - 3), r.uniform(.45, 1.85), r.uniform(1.2, 4.2)
            if abs(x + l / 2 - moon[0]) < l / 2 + 1.0 and i % 3:
                continue
            pen.stroke(follow([(x, y), (x + l * .3, y + .03), (x + l * .7, y - .02), (x + l, y + .01)], 70), .026, .014)
            pen.stroke(follow([(x + l * .25, y + .10), (x + l * .6, y + .08), (x + l * 1.15, y + .11)], 60), .020, .011)
        pen.dot(*moon)
        for dx, dy, l in ((-.8, .16, 1.5), (-.3, .32, 1.2), (-.9, -.20, .9)):
            pen.stroke(follow([(moon[0] + dx, moon[1] + dy), (moon[0] + dx + l, moon[1] + dy)], 60), .036, .022, 0)
            pen.stroke(follow([(moon[0] + dx - .5, moon[1] + dy + .07), (moon[0] + dx + l * .9, moon[1] + dy + .07)], 60), .022, .014)
        for i in range(120):
            x = r.uniform(k.blade * .40, k.blade - 2.6)
            pen.dot(x, r.uniform(.42, 1.7), r.uniform(.008, .022))
        for x, y, size, tilt in ((k.blade * .530, 1.30, .92, .16), (k.blade * .612, 1.18, .84, .02), (k.blade * .700, 1.38, .98, .22), (k.blade * .770, 1.10, .74, .08)):
            crane(pen, x, y, size, tilt)
        # Waves, far ones first. They shrink towards the point.
        x = k.blade * .93
        while x > 1.5:
            f = x / k.blade
            size = np.interp(f, [0, .30, .50, .70, 1], [1.72, 1.55, 1.0, .55, .30])
            wave(pen, x, bottom(x) + .02, size * .66, 1, thin=.026, claws=6)
            wave(pen, x - size * 1.0, bottom(x) + .10 * size, size * (.98 + .12 * np.sin(x * 1.7)), 1, thin=.034, claws=7)
            x -= size * 2.05
    art = np.clip(np.maximum(c.mask(picture) * panel, frame), 0, 1)
    worn = 1 - .12 * smooth(.5, 1.2, c.noise(1.1))
    c.paint(WHITE * (.94 + .08 * brushed)[..., None], rough=.25, metal=.85, mask=art * worn)
    c.height -= .0060 * blur(art, 1)
    c.shade *= 1 - .50 * np.clip(blur(art, .03 * c.scale) - art, 0, 1)
    c.tint(1 + .55 * np.exp(-((q - RIDGE) * w / .020) ** 2))
    c.tint(1 + .25 * np.exp(-((q - BACK) * w / .020) ** 2))
    marks = c.scratches(40, 2.2, .0004, 0, .5)
    c.rough += .04 * marks
    c.shade *= 1 - .5 * smooth(k.seat + k.collar + .5, k.seat + k.collar, a)
    return c


# ---------- the scabbard ----------

def koi(c, R, path, size, seed):
    """A raised carp with wide fins. Gold, with white patches."""
    shape = lambda f: size * np.interp(f, [0, .05, .16, .36, .62, .86, 1], [.20, .48, .80, 1.0, .74, .34, .26])
    u, d, r, long = serpent(c, path, shape)
    f, run = u / long, np.linspace(0, 1, len(path))
    way = np.gradient(path, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    out = np.stack([way[:, 1], -way[:, 0]], 1)
    spot = lambda q, side: path[int(q * (len(path) - 1))] + out[int(q * (len(path) - 1))] * side
    go = lambda q: way[int(q * (len(path) - 1))]
    # Tail and side fins, spread like silk.
    e, g, n = path[-1], way[-1], out[-1]
    for y in np.linspace(-1, 1, 11):
        l = size * (2.1 + .9 * abs(y)) * (1 - .12 * (abs(y) > .9))
        R.limb([e - g * size * .25, e + g * l * .45 + n * y * size * .75, e + g * l * .8 + n * y * size * 1.45, e + g * l + n * y * size * 1.75], (.10 * size, .17 * size, .15 * size, .03), .13, 3)
    for side in (-1, 1):
        for i, y in enumerate(np.linspace(.15, 1.15, 7)):
            a, b = spot(.24, side * size * .75), go(.24)
            t = b * np.cos(y) + out[int(.24 * (len(path) - 1))] * side * np.sin(y)
            l = size * (1.75 - .5 * abs(y - .6))
            R.limb([a, a + t * l * .5, a + t * l + b * size * .15], (.10 * size, .15 * size, .03), .12, 3)
        for i, y in enumerate(np.linspace(.1, .8, 4)):
            a, b = spot(.66, side * size * .5), go(.66)
            t = b * np.cos(y) + out[int(.66 * (len(path) - 1))] * side * np.sin(y)
            R.limb([a, a + t * size * .85], (.10 * size, .03), .10, 3)
    fin = size * .55 * np.sqrt(np.clip(np.sin(np.pi * np.clip((f - .22) / .50, 0, 1) ** .7), 0, 1)) + .01
    R.put(.13 - .05 * np.clip((d - r) / fin, 0, 1) + .018 * np.sin((u + .5 * d) * 15 / size), 3, (d > r * .85) & (d < r + fin) & (f > .22) & (f < .72))
    dome = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
    h = scales(d * 1.05, -u, .36 * size, .38 * size)
    body = .05 + .33 * dome * (r / size) ** .5 + .055 * h * smooth(.17, .24, f) * smooth(.98, .85, f) * smooth(.95, .7, np.abs(d) / r)
    gill = np.exp(-((f - .185 - .03 * (d / r) ** 2) / .010) ** 2) * (np.abs(d) < r * .85)
    body = body - .07 * gill + .03 * np.exp(-(d / (.10 * size)) ** 2) * smooth(.25, .35, f) * smooth(.95, .7, f)
    on = (np.abs(d) < r) & (f >= 0) & (f <= 1)
    q = np.random.default_rng(seed)
    patch = sum(np.exp(-((f - a) / b) ** 2 - ((d / size - s) / .7) ** 2) for a, b, s in zip(q.uniform(.12, .95, 5), q.uniform(.05, .10, 5), q.uniform(-.7, .7, 5)))
    R.put(body, 1, on)
    R.kind = np.where((R.kind == 1) & on & (patch > .55), 2, R.kind)
    R.put(body + .03, 2, on & (f < .10))
    for side in (-1, 1):
        p = spot(.095, side * size * .30)
        far = np.hypot(c.s - p[0], c.t - p[1]) / size
        R.put(body + .07 * np.sqrt(np.clip(1 - (far / .17) ** 2, 0, 1)), 1, far < .17)
        R.put(body + .10, 5, far < .095)
        m = spot(.01, side * size * .22)
        R.limb([m, m - go(0) * size * .35 + out[0] * side * size * .30, m - go(0) * size * .30 + out[0] * side * size * .70], (.07 * size, .05 * size, .015), .10, 3)


def paint_sheath(k):
    c = Canvas(k.end - k.start, k.half_round + .2, k.sheath_px)
    s, t = c.s, c.t - .1
    tall, r = k.half_round, np.random.default_rng(5)
    # Deep blue lacquer, sprinkled with gold dust that gathers towards the back.
    c.paint((DEEP + (NAVY * .9 - DEEP) * smooth(-.2, tall, t)[..., None]) * (1 + .18 * c.clouds(5))[..., None], rough=.13 + .03 * c.clouds(3), metal=.15)
    c.height += .0012 * c.noise(.9)

    def dust(pen):
        for x, y, l in zip(r.uniform(0, c.wide, 5200), tall * r.beta(1.0, 2.6, 5200), r.uniform(.006, .026, 5200)):
            pen.dot(x, y + .1, l)
    c.paint(GOLD, rough=.3, metal=1, mask=c.mask(dust) * .85)
    spots = []
    x = k.mouth - 1.0
    while x < c.wide - k.foot + 3:
        big = 1.9 + .55 * np.sin(x * .36 + 1) + .25 * np.sin(x * 1.3)
        spots.append((x, tall + .35, big))
        x += big * 1.18

    def waves(body, line, foam):
        def draw(pen):
            for i, (x, y, big) in enumerate(spots):
                wave(pen, x + big * .7, y, big * .80, -1, body, line, foam, .060)
            for i, (x, y, big) in enumerate(spots):
                wave(pen, x, y + .30, big * 1.02, -1, body, line, foam, .070)
        return c.mask(draw)
    body, lines, foam = waves(255, 255, 255), waves(0, 255, 0), waves(0, 0, 255)
    c.paint(NAVY * 1.5 + COBALT * .22, rough=.17, metal=.45, mask=body * .95)
    c.height += .035 * blur(body, .02 * c.scale) + .020 * blur(lines, 1) + .050 * np.sqrt(np.clip(blur(foam, .012 * c.scale), 0, 1))
    c.paint(SKY * .62, rough=.20, metal=.85, mask=lines * .92)
    c.paint(WHITE * .95, rough=.24, metal=.35, mask=foam)
    # Three carp swim up against the sea.
    R = Relief(c)
    for i, (at, size, bend_, lean) in enumerate(((k.mouth + 5.2, .92, .55, .10), (k.mouth + 27.5, 1.0, -.62, -.16), (k.mouth + 51.0, .90, .58, .12))):
        q = np.linspace(0, 1, 240)
        path = np.stack([at + q * size * 8.6, 2.25 + (q - .4) * lean * 7 + bend_ * np.sin(np.pi * 1.7 * q + .3)], 1)
        koi(c, R, path, size, 31 + i)
    solid = (R.h > .001).astype(float)
    halo = blur(solid, .07 * c.scale)
    c.height = c.height * (1 - smooth(.02, .25, halo)) * (1 - solid) + R.h * solid
    clean = blur(R.h, .012 * c.scale)
    grime = np.clip(.5 + np.clip((clean - blur(clean, .07 * c.scale)) * 26, -1, 1) * .85, 0, 1)
    shine = lambda a, b: a + (b - a) * smooth(.10, .75, grime)[..., None]
    for kind, colour, rough, metal in ((1, shine(OLD_GOLD, GOLD), .24, 1), (3, shine(OLD_GOLD * 1.1, GOLD * 1.05), .28, 1), (2, shine(WHITE * .28, WHITE), .22, .35), (5, np.array([.004, .006, .02]), .08, .2)):
        c.paint(colour, rough=rough, metal=metal, mask=blur((R.kind == kind).astype(float) * solid, 1))
    c.shade *= 1 - .55 * np.clip(halo * 1.6, 0, 1) * (1 - solid)
    c.cavities(.10, 1.3)
    marks = c.scratches(50, 1.6, .0010, 0, 1.2)
    c.rough += .04 * marks
    c.shade *= .55 + .45 * smooth(k.mouth - .1, k.mouth + .35, s) * smooth(c.wide - k.foot + .1, c.wide - k.foot - .35, s)
    c.push = blur(R.h, .10 * c.scale)
    return c


def paint_fitting(k, kind):
    """The gold ends of the scabbard: rings of sea over blue enamel, pearls, and plain borders."""
    long = k.mouth if kind == "mouth" else k.foot
    c = Canvas(long + 1.6, k.half_round + .2, k.fit_px)
    t, x = c.t - .1, c.s if kind == "mouth" else np.abs(long - c.s)
    lip, band, inner = .34, 1.05, long - .34
    n = round(k.half_round / .78)
    rings = sea(t, x - band, k.half_round / n)
    field = smooth(band + .14, band + .19, x) * smooth(inner - .08, inner - .13, x)
    c.paint(NAVY * 1.6, rough=.10, metal=.5)
    stand = smooth(.35, .65, rings) * field
    c.height += .060 * np.sqrt(stand)
    size = k.half_round / 14
    far = np.hypot((t / size) % 1 - .5, (x - (lip + band) / 2 - .02) / size) / .44
    bead = np.sqrt(np.clip(1 - far ** 2, 0, 1)) * smooth(lip, lip + .04, x) * smooth(band, band - .04, x)
    c.height += .11 * bead
    rim = np.maximum.reduce([smooth(lip, lip - .04, x), smooth(.13, .09, np.abs(x - band - .04)), smooth(inner - .04, inner, x)])
    c.height = c.height * (1 - rim) + rim * .085
    gold(c, np.maximum(rim, smooth(.2, .6, stand)))
    c.paint(PEARL, rough=.14, metal=.25, mask=smooth(.05, .25, bead))
    c.cavities(.09, 1.6)
    c.scratches(20, .8, .0018, 0, 6.3)
    return c


# ---------- the handle ----------

def paint_grip(k):
    """Gold silk crossed over blue rings of sea, with a silver carp under the wrap on each side."""
    c = Canvas(k.fuchi_low - k.wrap_low + .3, k.around, k.grip_px, wrap=True)
    a = c.s + k.wrap_low - .1
    f = wrap_field(k, a, c.t)
    h, u, d = f["height"], f["u"], f["d"]
    rings = sea(c.t, a, k.around / 16)
    c.height += .040 * rings
    c.paint(NAVY * .8 + (COBALT * .8 - NAVY * .8) * smooth(.3, .8, rings)[..., None], rough=.18, metal=.75)
    for face, at in ((.25, k.wrap_low + k.pitch * 5.0), (.75, k.fuchi_low - k.pitch * 5.0)):
        p, r = a - at, c.t - face * k.around
        side = r - .12 * np.sin(p * 1.9)
        half = .34 * np.interp(p, [-1.7, -1.4, -.7, .4, 1.1, 1.5], [.1, .6, 1, .75, .3, .2])
        body = np.sqrt(np.clip(1 - (side / half) ** 2, 0, 1)) * (np.abs(p + .1) < 1.6)
        tail = smooth(.03, -.03, np.abs(side) - .42 * smooth(1.2, 2.3, p)) * (p > 1.2) * (p < 2.3)
        m = smooth(.05, .25, np.maximum(body, tail))
        c.height = c.height * (1 - m) + (.05 + .09 * body + .02 * scales(side, p, .17, .18) + .012 * tail * np.sin(side * 60)) * m
        peak = np.clip(.6 + (c.height - blur(c.height, .05 * c.scale, True)) * 24, .2, 1)
        c.paint(WHITE * peak[..., None], rough=.22, metal=.9, mask=m)
    on = 1 - f["bare"]
    lane = d * 2
    tilt = np.abs((lane % 1) - .5) * 2
    stitch = .5 + .5 * np.cos(2 * np.pi * (u * f["way"] / .12 + tilt * .8))
    seam = np.exp(-(((lane + .5) % 1 - .5) / .16) ** 2)
    fold = np.sqrt(np.clip(1 - np.abs(d) ** 3, 0, 1))
    c.height = c.height * (1 - on) + on * (h + .018 * stitch - .014 * seam)
    tone = .66 + .40 * stitch - .24 * seam + .07 * c.noise(.9)
    c.paint(np.array([.64, .345, .060]) * (tone * (.50 + .50 * fold))[..., None], rough=.38 + .08 * stitch, metal=.72, mask=on)
    c.shade *= 1 - .55 * smooth(.0, .5, blur(on, .10 * c.scale, True)) * f["bare"]
    c.shade *= 1 - .45 * smooth(.80, 1.0, np.abs(d)) * on
    c.cavities(.09, 1.5)
    c.shade *= .5 + .5 * smooth(0, .3, c.s) * smooth(c.wide, c.wide - .3, c.s)
    return c


def paint_band(k):
    """The gold collars at both ends of the grip."""
    around = 11.2
    c = Canvas(1.9, around, 95, wrap=True)
    x = c.s - .95
    far = np.hypot((c.t / around * 20) % 1 - .5, x / (around / 20)) / .40
    bead = np.sqrt(np.clip(1 - far ** 2, 0, 1))
    edge = smooth(.33, .36, np.abs(x)) * smooth(.52, .49, np.abs(x))
    c.height += .10 * bead + .04 * edge
    c.paint(NAVY * 1.6, rough=.12, metal=.5)
    gold(c, smooth(.30, .33, np.abs(x)))
    c.paint(PEARL, rough=.14, metal=.25, mask=smooth(.05, .25, bead))
    c.cavities(.06, 1.8)
    return c


def paint_collar(k):
    """The gold sleeve at the foot of the blade."""
    c = Canvas(k.collar + .6, k.wide + .5, 95)
    x = c.s
    field = smooth(.20, .24, x) * smooth(k.collar - .16, k.collar - .20, x)
    c.height += .030 * smooth(.3, .7, sea(c.t, -x, .62)) * field + .03 * (1 - field)
    gold(c, 1.0, .22)
    c.cavities(.06, 2.0)
    return c


def paint_sculpt(k, name):
    """Colours for the guard and the pommel, from the shadows and raised spots read off the clay."""
    c = Skin(OUT, name)
    grain = c.noise(6) * .5 + c.noise(14) * .5
    g = np.clip(.10 + .80 * c.open + .75 * c.proud + .06 * grain, 0, 1)
    c.paint(OLD_GOLD * .6 + (GOLD - OLD_GOLD * .6) * smooth(.15, .85, g)[..., None], rough=.20 + .14 * (1 - g), metal=1)
    c.paint(WHITE * (.30 + .70 * smooth(.15, .75, c.open + .3 * c.proud))[..., None], rough=.20, metal=.55, mask=c.kinds[..., 1])
    swirl = c.noise(70) * .6 + c.noise(25) * .3
    if name == "guard":
        c.paint(PEARL * (1 + .05 * swirl)[..., None] * np.array([1, 1, 1.03]), rough=.10, metal=.20, mask=c.kinds[..., 2])
    else:
        deep = smooth(-3.1, -1.5, c.z + .25 * swirl)
        c.paint(SKY * .75 * (1 - deep)[..., None] + NAVY * 1.6 * deep[..., None], rough=.05, metal=.30, mask=c.kinds[..., 2])
    c.paint(NAVY * 1.3 * (.4 + .6 * c.open)[..., None], rough=.16, metal=.5, mask=c.kinds[..., 3])
    c.shade = np.clip(.15 + 1.0 * c.open, 0, 1)
    return c


def handle(k):
    rx, ry = k.grip
    guard = piece(OUT, "guard", UV["guard"], (0, 0, k.guard_low + k.guard_thick / 2))
    lotus = piece(OUT, "lotus", UV["lotus"], (0, 0, k.lotus))
    rows = np.linspace(k.wrap_low - .1, k.fuchi_low + .1, int(round((k.fuchi_low - k.wrap_low) / k.pitch)) * 2 + 1)
    sides = 24
    t = np.linspace(0, 1, sides + 1) * k.around
    lift = wrap_field(k, np.broadcast_to(rows[:, None], (len(rows), sides + 1)), np.broadcast_to(t[None], (len(rows), sides + 1)))["height"] * .75
    f = (rows - rows[0]) / (rows[-1] - rows[0])
    waist = 1 + .055 * (2 * f - 1) ** 2 - .02
    parts = [guard, lotus, tube(np.stack([rows, rx * waist, ry * waist, rows * 0], 1), "wrap", k.around, k.grip, sides, 0, lift)]
    for low, high in ((k.lotus + .62 - .14, k.wrap_low + .12), (k.fuchi_low - .12, k.guard_low + .05)):
        X, Y, m, n = 2.30, 1.76, (low + high) / 2, (high - low) / 2
        parts.append(tube([(low, X - .5, Y - .5, 0), (low, X - .10, Y - .10, 0), (low + .10, X, Y, 0), (high - .10, X, Y, 0), (high, X - .10, Y - .10, 0), (high, X - .5, Y - .5, 0)], "band", 11.2, k.grip, 32, .95 - n - .54))
    P, uv, T = finish(k, parts)
    round_ = np.zeros(len(P), bool)
    round_[:len(guard[0]) + len(lotus[0])] = True
    return P, uv, T, round_


def main():
    k = K
    k.half = k.seat + k.blade / 2
    k.px, k.sheath_px, k.grip_px, k.fit_px = min(4000 / (k.blade / 2 + 1.5), 92), 4070 / ((k.end - k.start) / 2 + 1), 76, 92
    done = paint_all([("sheath", paint_sheath, k), ("blade", paint_blade, k), ("wrap", paint_grip, k), ("guard", paint_sculpt, k, "guard"), ("mouth", paint_fitting, k, "mouth"), ("foot", paint_fitting, k, "foot"),
                      ("lotus", paint_sculpt, k, "lotus"), ("band", paint_band, k), ("collar", paint_collar, k), ("dark", base.paint_dark, k)], 5)
    atlas = Atlas(4096, 4096)
    mid, tall = k.blade / 2 + .3, done["blade"].tall * k.px
    UV["blade_a"] = atlas.place(done["blade"], 8, 8, 0, mid + 1)
    UV["blade_b"] = atlas.place(done["blade"], 8, 20 + tall, mid - 1)
    y = 34 + 2 * tall
    s, tall = done["sheath"], done["sheath"].tall * k.sheath_px
    cut = s.wide / 2
    UV["sheath_a"], UV["sheath_b"] = atlas.place(s, 8, y, 0, cut + 1), atlas.place(s, 8, y + tall + 12, cut - 1)
    y += 2 * tall + 26
    UV["guard"] = atlas.place(done["guard"], 8, y)
    x = 8 + done["guard"].room + 14
    UV["wrap"] = atlas.place(done["wrap"], x, y)
    UV["band"] = atlas.place(done["band"], x + done["wrap"].room + 14, y)
    y += done["wrap"].tall * k.grip_px + 14
    UV["mouth"] = atlas.place(done["mouth"], x, y)
    UV["foot"] = atlas.place(done["foot"], x + done["mouth"].room + 14, y)
    y += done["foot"].tall * k.fit_px + 14
    UV["lotus"] = atlas.place(done["lotus"], x, y)
    UV["collar"] = atlas.place(done["collar"], x + done["lotus"].room + 14, y)
    UV["dark"] = atlas.place(done["dark"], x + done["lotus"].room + 340, y)
    atlas.save(OUT, FILE)
    low, high = sizes(k)
    place = {"handle": 0.0, "blade": (low + high) / 2, "scabbard": (low + high) / 2}
    export(OUT, FILE, "Moon Tide", {"handle": lambda: handle(k), "blade": lambda: katana.blade(k), "scabbard": lambda: scabbard(k, s)}, place)
    print(f"handle piece length {2 * low:.1f}, blade piece length {high - low:.1f}, reach from the middle of the handle {high:.1f}")


if __name__ == "__main__":
    main()
