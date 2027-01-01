"""Builds the model and textures for The Sultan's Wrath and its scabbard. Run sculpt.py first, then: python build_sultans_wrath.py [--quick]"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE)]
import katana  # noqa: E402
from forge import Atlas, Canvas, blur, export, follow, grid, paint_all, smooth  # noqa: E402
from katana import UV, finish, oval, settings, sizes, tube  # noqa: E402
from scrolls import vine  # noqa: E402
from skin import Skin, piece  # noqa: E402

FILE = "ce_sultans_wrath"
OUT = os.path.join(HERE, "output")
K = settings(
    handle=14.0, blade=104.0, radius=1.0, lean=.26, hand=0.0,
    wide=3.5, wide_tip=3.0, thick=.34, point=16.0, groove=False, spread=.1, gloss=.2,
    grip=(1.6, 1.3), cap=0, fuchi=0, pitch=1, gap=1, cover=0, collar=1.5, guard="", guard_size=0, guard_thick=.3, sheath=(2.18, 1.02))
katana.BACK, katana.RIDGE = .05, .34
K.start, K.end = K.seat + .95, K.tip + 1.6
K.mouth, K.foot = 9.0, 13.0
K.half_round = K.sheath_around / 2
MOUNTS = (16.0, 43.0)

GOLD, OLD_GOLD = np.array([.90, .61, .20]), np.array([.30, .16, .045])
WHITE, INK = np.array([.90, .89, .85]), np.array([.004, .008, .020])
STONES = {1: (np.array([.002, .06, .065]), np.array([.02, .52, .50])), 2: (np.array([.003, .016, .15]), np.array([.04, .22, .95])), 3: (np.array([.002, .10, .03]), np.array([.02, .72, .26]))}

# The bend is gentle near the hilt and strongest in the middle of the blade.
_a = np.linspace(-30, 130, 3201)
_curve = smooth(K.seat - 4, K.seat + 42, _a) * (1 - .28 * smooth(K.seat + 62, K.tip, _a)) / 90.0
_turn = np.cumsum(_curve) * (_a[1] - _a[0])
_turn += -K.lean - np.interp(0, _a, _turn)
_x, _z = np.cumsum(np.sin(_turn)) * (_a[1] - _a[0]), np.cumsum(np.cos(_turn)) * (_a[1] - _a[0])
_x, _z = _x - np.interp(0, _a, _x), _z - np.interp(0, _a, _z)


def bend(k, P):
    P = np.asarray(P, float)
    q = np.interp(P[..., 2], _a, _turn)
    return np.stack([np.interp(P[..., 2], _a, _x) + np.cos(q) * P[..., 0], P[..., 1], np.interp(P[..., 2], _a, _z) - np.sin(q) * P[..., 0]], -1)


def width(k, a):
    """Slim all the way, then a long sweep up to a sharp point on the back."""
    f = np.clip((np.asarray(a, float) - k.seat) / k.blade, 0, 1)
    return k.wide * (1 - .16 * f) * (1 - np.clip((f - .50) / .50, 0, 1) ** 2.5)


katana.bend, katana.width = bend, width


def gold(c, stand=1.0, rough=.21, deep=26):
    """Polished gold, brown in the hollows."""
    cloud = c.clouds(1.6)
    peak = np.clip((c.height - blur(c.height, .07 * c.scale)) * deep, -1, 1)
    k = np.clip(.66 + .5 * peak + .07 * cloud, 0, 1)[..., None]
    c.paint(OLD_GOLD + (GOLD - OLD_GOLD) * k, rough=rough + .04 * cloud + .14 * (1 - k[..., 0]), metal=1, mask=stand)


# ---------- the blade ----------

def paint_blade(k):
    c = Canvas(k.blade + .5, k.wide + .4, k.px)
    a, v = c.s + k.seat - .3, c.t - .15
    w = np.maximum(width(k, a), .01)
    q, along = v / w, a - k.seat
    # Watered steel: fine pale threads that swirl through dark metal.
    flow = 1.5 * c.noise(3.2, .9) + .8 * c.noise(1.1, .45) + .35 * c.noise(.45, .2)
    thread = np.zeros_like(c.s)
    for turn, big in ((2.6, .5), (5.2, .32), (10.5, .22)):
        thread += big * np.abs(np.sin(np.pi * (flow * turn + c.t * turn * .8))) ** 2.2
    ladder = .5 + .5 * np.cos(2 * np.pi * (along + .25 * flow) / 5.2)
    tone = np.clip(.40 + .62 * (1 - thread) * (.75 + .35 * ladder) + .06 * c.noise(.15), .15, 1.15)
    c.paint(np.array([.50, .515, .55]) * tone[..., None], rough=.27 - .07 * tone, metal=1)
    c.height += .0012 * (1 - thread)
    edge = smooth(.24, .03, w - v)
    c.paint(np.array([.80, .82, .85]), rough=.15, mask=edge * .85)
    c.tint(1 + .25 * np.exp(-((q - .34) * w / .025) ** 2))
    # Gold laid into the steel: a long panel of vines with a sun at its foot, then a thin line along the back.
    begin, stop = k.collar + 2.1, 40.0
    top, low = .17, 2.35

    def inlay(pen):
        x0 = .3 + begin
        y = lambda s: .15 + s
        sun = (x0 + 1.9, y(1.26))
        for i in range(24):
            t = 2 * np.pi * i / 24
            d = np.array([np.cos(t), np.sin(t)])
            pen.stroke([np.array(sun) + d * .52, np.array(sun) + d * (.95 if i % 2 else .76)], .080, .022)
        pen.dot(*sun, .47)
        pen.dot(*sun, .40, 0)
        for i in range(8):
            t = 2 * np.pi * i / 8
            d, n = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)])
            o = np.array(sun)
            pen.polygon([o + d * .05, o + d * .19 + n * .075, o + d * .36, o + d * .19 - n * .075])
        pen.dot(*sun, .07)
        # Pointed frames, one after the other.
        for p, e in ((x0 + 3.4, x0 + 15.5), (x0 + 16.1, x0 + 26.5), (x0 + 27.1, .3 + stop)):
            mid, half = y(1.26), .98
            for s in (-1, 1):
                pen.stroke(follow([(p, mid), (p + .55, mid + s * half * .55), (p + 1.3, mid + s * half), (p + 2.5, mid + s * half), (e - 2.5, mid + s * half), (e - 1.3, mid + s * half), (e - .55, mid + s * half * .55), (e, mid)], 260), .070, .070)
            vine(pen, [(p + .8, mid), ((p * 2 + e) / 3, mid + .10), ((p + 2 * e) / 3, mid - .10), (e - .8, mid)], lambda f: .92 * (1 - .55 * np.abs(2 * f - 1) ** 5), .062, 255, 1.45)
            pen.dot(e + .30, mid, .11)
            for s in (-1, 1):
                pen.dot(e + .30, mid + s * .30, .055)
                vine(pen, [(e - 1.0, mid + s * .95), (e + .30, mid + s * .82), (e + 1.6, mid + s * .95)], lambda f: .26, .034)
        # The line along the back, with small leaves.
        line = np.linspace(.3 + stop + .6, .3 + 80, 300)
        pen.stroke(np.stack([line, 0 * line + y(.34)], 1), .070, .045)
        for i, x in enumerate(np.arange(.3 + stop + 1.2, 79, 1.05)):
            f = 1 - .5 * (x - stop) / 45
            pen.stroke(follow([(x, y(.34)), (x + .22, y(.34 + .16 * f)), (x + .55, y(.34 + .22 * f))], 8), .090 * f, .025)
            pen.dot(x + .62, y(.34 + .30 * f), .034 * f)
        tip = .3 + 80.4
        pen.dot(tip, y(.34), .10)
    art = c.mask(inlay)
    worn = 1 - .18 * smooth(.5, 1.2, c.noise(.9))
    c.height += .0055 * blur(art, 1)
    c.paint(GOLD * (.94 + .07 * c.noise(.3))[..., None], rough=.22, metal=1, mask=art * worn)
    c.shade *= 1 - .45 * np.clip(blur(art, .035 * c.scale) - art, 0, 1)
    marks = c.scratches(40, 2.0, .0004, 0, .5)
    c.rough += .04 * marks
    c.shade *= 1 - .5 * smooth(k.collar + .5, k.collar, along)
    return c


# ---------- the scabbard ----------

def train(s, t, wide, step, long):
    """Overlapping tail feathers. Gives the place along and across each feather, its number, and how near its rim each spot is."""
    u, v, rim, number = (np.zeros(s.shape) for _ in range(4))
    done = np.zeros(s.shape, bool)
    row = np.floor(s / step).astype(int)
    for back in range(int(np.ceil(long / step)), -1, -1):
        r = row - back
        p = s - r * step
        shift = .5 * (r % 2)
        q = (t / wide - shift + .5) % 1 - .5
        reach = np.sqrt((q / .5) ** 2 + np.clip((p - (long - wide * .62)) / (wide * .62), 0, None) ** 2)
        put = ~done & (reach < 1) & (p > 0)
        u, v, rim = np.where(put, p, u), np.where(put, q * wide, v), np.where(put, 1 - reach, rim)
        number = np.where(put, r * 7 + np.round(t / wide - shift), number)
        done |= put
    return u, v, rim, number


def paint_sheath(k):
    """Peacock feathers in blue, green and bronze lacquer, every one outlined in gold."""
    c = Canvas(k.end - k.start, k.half_round + .2, k.sheath_px)
    wide = k.half_round / 2
    long, step = 4.5, 2.05
    u, v, rim, number = train(c.s, c.t - .1, wide, step, long)
    heart = long - wide * .74
    e = np.hypot((u - heart) / 1.12, v) / (wide / 2)
    angle = np.arctan2(v, u - heart + 1.7)
    barb = .5 + .5 * np.cos(angle * 62 + 6 * e)
    fine = .5 + .5 * np.cos(angle * 150)
    shine = .5 + .5 * np.sin(number * 2.4) * .5
    teal, green, blue = np.array([.004, .20, .215]), np.array([.020, .235, .085]), np.array([.008, .050, .36])
    fade = smooth(.55, 1.5, e)
    base = teal + (blue - teal) * (fade * (.55 + .45 * shine))[..., None]
    c.paint(base * (.55 + .75 * barb)[..., None], rough=.24, metal=.62)
    c.paint(GOLD * .62, rough=.30, metal=.95, mask=smooth(.80, .98, barb) * smooth(.75, .95, e) * .60)
    c.height += .012 * barb * smooth(.60, .75, e) + .004 * fine
    # The eye of the feather.
    for far, colour, metal in ((.80, green * 1.15, .7), (.68, GOLD * np.array([.78, .58, .42]), .95), (.50, np.array([.006, .33, .37]), .6)):
        c.paint(colour * (.85 + .25 * fine)[..., None], rough=.17, metal=metal, mask=smooth(far + .02, far - .02, e))
    notch = np.hypot((u - heart + .10) / 1.0, v) / (wide / 2) - .13 * np.exp(-(v / .09) ** 2) * (u < heart)
    c.paint(np.array([.010, .022, .22]), rough=.12, metal=.45, mask=smooth(.32, .28, notch))
    c.paint(INK, rough=.08, metal=.2, mask=smooth(.17, .13, notch))
    for far in (.81, .505, .30):
        m = np.exp(-((e - far) / .020) ** 2)
        c.paint(GOLD, rough=.22, metal=1, mask=m * .9)
        c.height += .010 * m
    c.height += .035 * np.sqrt(np.clip(1 - (e / .80) ** 2, 0, 1))
    shaft = np.exp(-(v / .032) ** 2) * smooth(heart - wide * .38, heart - wide * .46, u)
    line = np.clip(smooth(.085, .055, rim) + shaft, 0, 1)
    c.height += .032 * line + .05 * smooth(0, .25, rim)
    c.shade *= .55 + .45 * smooth(.0, 1.25, u - step * .9) + .0
    c.shade = np.clip(c.shade, 0, 1)
    c.paint(GOLD, rough=.22, metal=1, mask=line)
    c.cavities(.08, 1.2)
    s = c.s
    for at in MOUNTS:
        c.shade *= 1 - .5 * smooth(2.4, 1.0, np.abs(s - at))
    c.shade *= .55 + .45 * smooth(k.mouth - .1, k.mouth + .35, s) * smooth(c.wide - k.foot + .1, c.wide - k.foot - .35, s)
    marks = c.scratches(40, 1.5, .0010, 0, 1.2)
    c.rough += .04 * marks
    return c


def paint_fitting(k, kind):
    """The gold ends of the scabbard, covered in raised vines over dark blue enamel."""
    long = k.mouth if kind == "mouth" else k.foot
    c = Canvas(long + 1.6, k.half_round + .2, k.fit_px)
    t, x = c.t - .1, c.s if kind == "mouth" else np.abs(long - c.s)
    tall = k.half_round
    lip, band, inner = .36, 1.20, long - .34
    flip = (lambda s: s) if kind == "mouth" else (lambda s: long - s)
    field = smooth(band + .22, band + .27, x) * smooth(inner - .12, inner - .17, x) * smooth(.14, .19, t) * smooth(tall - .14, tall - .19, t)

    def vines(pen):
        y = lambda f: .1 + tall * f
        for f, half in ((.5, 1.25), (.13, .66), (.87, .66)):
            vine(pen, [(flip(band + .4), y(f)), (flip(band + (inner - band) * .35), y(f) + .12), (flip(band + (inner - band) * .7), y(f) - .12), (flip(inner - .3), y(f))], lambda q, h=half: h, .075, 255, 1.42)
    leaf = c.mask(vines) * field
    c.paint(np.array([.004, .030, .17]) * (1 + .15 * c.noise(.3))[..., None], rough=.10, metal=.5)
    c.height += .070 * np.sqrt(np.clip(blur(leaf, .016 * c.scale), 0, 1))
    size = tall / 11
    far = np.hypot((t / size) % 1 - .5, (x - (lip + band) / 2 - .01) / size) / .42
    bead = np.sqrt(np.clip(1 - far ** 2, 0, 1)) * smooth(lip, lip + .04, x) * smooth(band, band - .04, x)
    c.height += .13 * bead
    frame = np.maximum.reduce([smooth(lip, lip - .04, x), smooth(.17, .13, np.abs(x - band - .07)), smooth(inner - .06, inner - .02, x), smooth(.13, .09, t), smooth(tall - .13, tall - .09, t)]) * (1 - smooth(.01, .1, bead))
    c.height = c.height * (1 - frame) + frame * .095
    gold(c, np.maximum(frame, smooth(.25, .6, leaf)))
    which = np.floor(t / size).astype(int) % 2
    for i, kind_ in ((0, 3), (1, 2)):
        deep, bright = STONES[kind_]
        c.paint(deep + (bright - deep) * np.clip(.30 + .55 * bead, 0, 1)[..., None] ** 1.5, rough=.05, metal=.35, mask=smooth(.05, .25, bead) * (which == i))
    c.cavities(.09, 1.6)
    c.scratches(20, .8, .0018, 0, 6.3)
    return c


def paint_collar(k):
    c = Canvas(k.collar + .6, k.wide + .5, 95)
    edge = smooth(k.collar - .30, k.collar - .24, c.s)
    c.height += .03 * edge + .012 * np.cos(2 * np.pi * c.t / .24) * (1 - edge)
    gold(c)
    c.cavities(.06, 2.0)
    return c


def paint_dark(k):
    c = Canvas(3, 1, 40)
    c.paint([.010, .008, .007], rough=.9, metal=0)
    return c


def paint_sculpt(k, name):
    """Colours for the sculpted parts, from the shadows and raised spots read off the clay."""
    c = Skin(OUT, name)
    grain = c.noise(6) * .5 + c.noise(14) * .5
    g = np.clip(.05 + .84 * c.open + .80 * c.proud + .06 * grain, 0, 1)
    c.paint(OLD_GOLD * .5 + (GOLD - OLD_GOLD * .5) * smooth(.15, .85, g)[..., None], rough=.19 + .16 * (1 - g), metal=1)
    for kind, (deep, bright) in STONES.items():
        spark = np.clip(.40 + .14 * c.noise(24) + .8 * (c.lean[..., 1] - c.lean[..., 0]), .05, 1)
        c.paint(deep + (bright - deep) * (spark ** 1.7)[..., None], rough=.05, metal=.35, mask=c.kinds[..., kind])
    c.paint(WHITE * (.5 + .5 * c.open)[..., None], rough=.13, metal=.2, mask=c.kinds[..., 4])
    c.shade = np.clip(.12 + 1.02 * c.open, 0, 1)
    return c


def slim(k, s):
    """The scabbard gets narrower with the blade. The back stays on the same line."""
    return 1 - .46 * np.clip(s / (k.end - k.start), 0, 1) ** 1.9


def shell(k, rows, name, sides=34):
    """A length of scabbard whose two faces share one picture. Rows are the place, how much it stands out, the place in the picture and how closed it is."""
    rx, ry = k.sheath
    ring, around = oval(rx, ry, sides)
    fold = np.minimum(np.linspace(0, 1, sides + 1), np.linspace(1, 0, sides + 1)) * around + .1
    P, spots = [], []
    for s, out, at, *shut in rows:
        f, size = slim(k, s), shut[0] if shut else 1.0
        x = ring[:, 0] * (rx * f + out) * size + rx * (1 - f)
        y = ring[:, 1] * (ry * (.5 + .5 * f) + out) * size
        P.append(np.stack([x, y, np.full(sides + 1, k.start + s)], 1))
        spots.append(UV[name](np.full(sides + 1, at), fold))
    P = np.array(P)
    return grid(P, np.array(spots), P.mean(1, keepdims=True))


def scabbard(k):
    long, m, parts = k.end - k.start, k.mouth, []
    body = np.linspace(m - .1, long - k.foot + .1, 61)
    cut = np.abs(body - long / 2).argmin()
    for name, some in (("sheath_a", body[:cut + 1]), ("sheath_b", body[cut:])):
        parts.append(shell(k, [(s, 0, s) for s in some], name))
    g = .12
    parts.append(shell(k, [(0, 0, 0), (.05, g, .05)] + [(s, g, s) for s in np.linspace(.34, m - .06, 7)] + [(m, -.02, m + .14)], "mouth"))
    base = long - k.foot
    rows = [(base, -.02, 0), (base + .04, g, .05)] + [(base + s, g, s) for s in np.linspace(.4, k.foot - 1.2, 8)]
    rows += [(base + k.foot - 1.2 + 1.2 * np.sin(q), g, k.foot - 1.2 + 1.2 * q, max(np.cos(q), .02)) for q in np.linspace(.2, np.pi / 2, 7)]
    parts.append(shell(k, rows, "foot"))
    # The slot the blade goes into.
    inner = (k.wide / 2 + .12, .40)
    parts.append(tube([(k.start, inner[0], inner[1], 0), (k.start, k.sheath[0], k.sheath[1], 0)], "dark", .8, k.sheath, 34, .05))
    P, spots, T = tube([(k.start, inner[0], inner[1], 0), (k.start + 4, inner[0], inner[1], 0), (k.start + 4, .02, .02, 0)], "dark", .8, k.sheath, 34, .05)
    parts.append((P, np.clip(spots, 0, 1), T[:, ::-1]))
    plain = sum(len(p[0]) for p in parts)
    for s in MOUNTS:
        P, spots, T = piece(OUT, "mount", UV["mount"])
        f = slim(k, s + P[:, 2])
        X = np.where(P[:, 0] > k.sheath[0], P[:, 0], P[:, 0] * f + k.sheath[0] * (1 - f))
        parts.append((np.stack([X, P[:, 1] * (.5 + .5 * f), P[:, 2] + k.start + s], 1), spots, T))
    P, uv, T = finish(k, parts, sum(sizes(k)) / 2)
    return P, uv, T, np.arange(len(P)) >= plain


def handle(k):
    P, uv, T = finish(k, [piece(OUT, "hilt", UV["hilt"], (0, 0, k.seat - .15))])
    return P, uv, T, np.ones(len(P), bool)


def main():
    k = K
    k.half = k.seat + k.blade / 2
    k.px, k.sheath_px, k.fit_px = 4000 / (k.blade / 2 + 1.5), 4070 / ((k.end - k.start) / 2 + 1), 86
    done = paint_all([("sheath", paint_sheath, k), ("blade", paint_blade, k), ("hilt", paint_sculpt, k, "hilt"), ("mouth", paint_fitting, k, "mouth"), ("foot", paint_fitting, k, "foot"),
                      ("mount", paint_sculpt, k, "mount"), ("collar", paint_collar, k), ("dark", paint_dark, k)], 5)
    atlas = Atlas(4096, 4096)
    mid, tall = k.blade / 2 + .3, done["blade"].tall * k.px
    UV["blade_a"] = atlas.place(done["blade"], 8, 8, 0, mid + 1)
    UV["blade_b"] = atlas.place(done["blade"], 8, 20 + tall, mid - 1)
    y = 34 + 2 * tall
    s, tall = done["sheath"], done["sheath"].tall * k.sheath_px
    cut = s.wide / 2
    UV["sheath_a"], UV["sheath_b"] = atlas.place(s, 8, y, 0, cut + 1), atlas.place(s, 8, y + tall + 12, cut - 1)
    y += 2 * tall + 26
    UV["hilt"] = atlas.place(done["hilt"], 8, y)
    x = 8 + done["hilt"].room + 14
    UV["mouth"] = atlas.place(done["mouth"], x, y)
    UV["collar"] = atlas.place(done["collar"], x + done["mouth"].room + 14, y)
    UV["dark"] = atlas.place(done["dark"], x + done["mouth"].room + done["collar"].room + 28, y)
    y += done["mouth"].tall * k.fit_px + 14
    UV["foot"] = atlas.place(done["foot"], x, y)
    y += done["foot"].tall * k.fit_px + 14
    UV["mount"] = atlas.place(done["mount"], x, y)
    atlas.save(OUT, FILE)
    low, high = sizes(k)
    place = {"handle": 0.0, "blade": (low + high) / 2, "scabbard": (low + high) / 2}
    export(OUT, FILE, "The Sultan's Wrath", {"handle": lambda: handle(k), "blade": lambda: katana.blade(k), "scabbard": lambda: scabbard(k)}, place)
    print(f"handle piece length {2 * low:.1f}, blade piece length {high - low:.1f}, reach from the middle of the handle {high:.1f}, the point lies {bend(k, [k.wide / 2, 0, k.tip])[0]:.1f} back")


if __name__ == "__main__":
    main()
