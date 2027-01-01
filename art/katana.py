"""Shared builder for curved Japanese-style swords and their scabbards. Each sword gives its own settings."""
import os
from types import SimpleNamespace
import numpy as np
from forge import Atlas, Canvas, blur, export, grid, join, paint_all, smooth

# Everything is built straight and then bent along one arc. Along the sword is "a", with 0 at the middle of the handle.
# Across is "v": plus is the back of the blade, minus is the cutting edge.
UV = {}


def settings(**own):
    k = SimpleNamespace(**dict(dict(rust=0, spread=0), **own))
    k.seat = k.handle / 2                 # where the blade leaves the guard
    k.tip = k.seat + k.blade
    k.guard_low = k.seat - .14 - k.guard_thick
    k.fuchi_top = k.guard_low - .14
    k.fuchi_low = k.fuchi_top - k.fuchi
    k.wrap_low = -k.handle / 2 + k.cap
    k.around = oval(k.grip[0], k.grip[1], 400)[1]
    k.sheath_around = oval(k.sheath[0], k.sheath[1], 400)[1]
    return k


def oval(rx, ry, sides, square=.93):
    """Evenly spaced points round an oval that is slightly squared off. Also gives the distance round it."""
    q = np.linspace(0, 2 * np.pi, 2001)
    c, s = np.cos(q), np.sin(q)
    x, y = np.sign(c) * np.abs(c) ** square, np.sign(s) * np.abs(s) ** square
    run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x * rx), np.diff(y * ry)))])
    at = np.linspace(0, run[-1], sides + 1)
    return np.stack([np.interp(at, run, x), np.interp(at, run, y)], 1), run[-1]


# ---------- bending ----------

def bend(k, P):
    """Moves straight points onto the arc. The hand's spot stays on the middle line."""
    P = np.asarray(P, float)
    q = (P[..., 2] - k.hand) / k.radius - k.lean
    x = k.radius * (np.cos(k.lean) - np.cos(q)) + np.cos(q) * P[..., 0]
    z = k.radius * (np.sin(q) + np.sin(k.lean)) + k.hand - np.sin(q) * P[..., 0]
    return np.stack([x, P[..., 1], z], -1)


def sizes(k):
    """The heights of the guard seat and the tip once the sword is bent."""
    low = bend(k, [0, 0, k.seat])[2]
    high = bend(k, [k.wide / 2, 0, k.tip])[2]
    return low, high


def finish(k, parts, shift=0.0):
    P, uv, T = join(parts)
    return bend(k, P) - [0, 0, shift], uv, T


# ---------- parts ----------

def tube(rows, name, around, base, sides=28, s0=0.0, push=None):
    """A length of oval tube. Each row is its place along the sword, its two half widths and a sideways shift."""
    rows = np.asarray(rows, float)
    ring, _ = oval(base[0], base[1], sides)
    x = ring[None, :, 0] * rows[:, 1:2] + rows[:, 3:4]
    y = ring[None, :, 1] * rows[:, 2:3]
    z = np.broadcast_to(rows[:, :1], x.shape)
    if push is not None:
        size = np.hypot(ring[:, 0] / rows[0, 1], ring[:, 1] / rows[0, 2])
        x = x + push * ring[None, :, 0] / rows[:, 1:2] / size
        y = y + push * ring[None, :, 1] / rows[:, 2:3] / size
    P = np.stack([x, y, z], -1)
    run = s0 + np.concatenate([[0], np.cumsum(np.hypot(np.diff(rows[:, 0]), np.diff(rows[:, 1])))])
    t = np.linspace(0, 1, sides + 1)[None] * around
    middle = np.stack([np.broadcast_to(rows[:, 3:4], x.shape), np.zeros_like(x), z], -1)
    return grid(P, UV[name](run[:, None], t), middle)


def width(k, a):
    """How wide the blade is: a gentle taper, then the sweep up to the point."""
    a = np.asarray(a, float)
    w = k.wide - (k.wide - k.wide_tip) * np.clip((a - k.seat) / (k.blade - k.point), 0, 1)
    q = np.clip((a - (k.tip - k.point)) / k.point, 0, 1)
    return w * (1 - q ** 2.05)


def groove(k, a):
    """How deep the groove is, from 0 to 1."""
    if not k.groove:
        return np.zeros_like(np.asarray(a, float))
    end = k.tip - k.point - 1.2
    return smooth(end, end - 1.6, a)


BACK, RIDGE = .10, .36  # the peaked back and the ridge, as shares of the width


def blade(k):
    turn = k.tip - k.point
    a = np.concatenate([[k.seat - .3], np.linspace(k.seat + 2, turn - 3.2, 30), np.linspace(turn - 2.7, turn - .1, 7),
                        turn + k.point * np.array([0, .10, .2, .3, .4, .5, .6, .69, .77, .84, .90, .945, .975, .995])])
    back = k.wide / 2
    P, spot = [], []
    for at in a:
        w, d = float(width(k, at)), float(groove(k, at))
        t = (k.thick - .30 * k.thick * (at - k.seat) / k.blade) * min(1, (w / k.wide_tip) ** .8)
        n = .06 * min(1, w)
        g0, g1 = .40 - .22 * d - k.spread, .42 + .22 * d + k.spread
        ridge = RIDGE * w
        span = ridge - BACK * w
        line = lambda q: t * (.84 + .16 * (q - BACK * w) / span)
        v = np.array([0, BACK * w, BACK * w + n * .5, BACK * w + span * g0, BACK * w + span * g0 + n * .6, BACK * w + span * g1 - n * .6, BACK * w + span * g1, ridge - n * .6, ridge + n * .6, ridge + (w - ridge) * .5, w - min(.10, w * .1), w])
        slope = lambda q: t * (1 - (q - ridge) / (w - ridge)) ** .92
        y = np.array([0, line(v[1]), line(v[2]), line(v[3]), line(v[4]) - .075 * d, line(v[5]) - .075 * d, line(v[6]), line(v[7]), slope(v[8]), slope(v[9]), slope(v[10]), 0])
        front = np.stack([back - v, y, np.full(12, at)], 1)
        P.append(np.concatenate([front, front[-2::-1] * [1, -1, 1]]))
        t2 = np.concatenate([v, v[-2::-1]]) + .15
        spot.append((at, t2))
    P = np.array(P)
    # Each half of the blade has its own strip in the picture.
    cut = np.abs(a - k.half).argmin()
    parts = []
    for name, rows in (("blade_a", slice(0, cut + 1)), ("blade_b", slice(cut, len(a)))):
        spots = np.array([UV[name](np.full(23, at - k.seat + .3), t) for at, t in spot[rows]])
        q = P[rows]
        parts.append(grid(q, spots, (q[:, :1] + q[:, 11:12]) / 2 * [1, 0, 1]))
    parts.append(collar(k))
    return finish(k, parts, sum(sizes(k)) / 2)


def collar(k):
    """The metal sleeve at the foot of the blade."""
    back, w = k.wide / 2 + .10, k.wide + .17
    v = np.array([0, .10, .32, w * RIDGE, w * (RIDGE + (1 - RIDGE) * .61), w - .10, w])
    y = np.array([.16, .34, .42, k.thick + .11, .30, .17, .06])
    ring = np.concatenate([np.stack([back - v, y], 1), np.stack([back - v, -y], 1)[::-1]])
    ring = np.concatenate([ring, ring[:1]])
    run = np.concatenate([v, v[::-1], v[:1]])
    rows, spots = [], []
    for at, grow, s in ((k.seat - .2, 0, 0), (k.seat + k.collar - .14, -.01, k.collar), (k.seat + k.collar - .03, -.03, k.collar + .12), (k.seat + k.collar, -.08, k.collar + .2), (k.seat + k.collar, -.30, k.collar + .4)):
        size = np.array([1 + grow / (w / 2), 1 + grow / .45])
        q = ring * np.maximum(size, .12)
        rows.append(np.stack([q[:, 0], q[:, 1], np.full(len(q), at)], 1))
        spots.append(UV["collar"](.05 + s, .1 + run))
    P = np.array(rows)
    return grid(P, np.array(spots), P * [0, 0, 1])


def guard_outline(k, n=160):
    """The edge of the guard, seen from above."""
    q = np.linspace(0, 2 * np.pi, n + 1)
    if k.guard == "square":
        # Four sides that curve inwards and end in sharp corners.
        side = np.linspace(-1, 1, n // 4 + 1)[:-1]
        half = k.guard_size / 2
        dip = half - .44 * (1 - side ** 2)
        x = side * half
        ends = np.stack([dip, x], 1)
        turned = [ends, np.stack([-ends[:, 1], ends[:, 0]], 1), -ends, np.stack([ends[:, 1], -ends[:, 0]], 1)]
        line = np.concatenate(turned)
        return np.concatenate([line, line[:1]])
    # An oval with four soft lobes.
    r = k.guard_size / 2 * (1 - .045 * np.cos(4 * q) ** 2 * (np.cos(4 * q) > 0) - .02 * np.sin(2 * q) ** 2)
    r = k.guard_size / 2 * (1 - .055 * np.exp(-((np.abs(np.sin(2 * q))) / .22) ** 2))
    return np.stack([r * np.cos(q) * 1.03, r * np.sin(q) * .97], 1)


def guard(k):
    edge = guard_outline(k, 48)
    n = len(edge)
    # The hole follows the grip but starts at the same place as each edge point.
    turn = np.arctan2(edge[:, 1], edge[:, 0])
    hole = np.stack([np.cos(turn) * 1.2, np.sin(turn) * .8], 1)
    lo, hi = k.guard_low, k.guard_low + k.guard_thick
    b = .07
    rings = [(hole, lo), (edge * (1 - b / k.guard_size * 2.4), lo), (edge, lo + b), (edge, hi - b), (edge * (1 - b / k.guard_size * 2.4), hi), (hole, hi)]
    parts = []
    mid = np.zeros(3) + [0, 0, (lo + hi) / 2]
    c = k.guard_size / 2 + .2
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    for i, j, flat in ((0, 1, 1), (1, 4, 0), (4, 5, 1)):
        rows = rings[i:j + 1]
        P = np.array([np.concatenate([q, np.full((n, 1), z)], 1) for q, z in rows])
        if flat:
            spots = np.array([UV["guard"](c + q[:, 0], c + q[:, 1]) for q, _ in rows])
        else:
            spots = np.array([UV["rim"](.1 + z - lo, .1 + run / run[-1] * 9.6) for _, z in rows])
        out = P * [1, 1, 0] + [0, 0, (lo + hi) / 2 if not flat else (hi if i == 0 else lo)]
        parts.append(grid(P, spots, mid if not flat else out))
    return join(parts)


def washer(k, low, high):
    """A thin brass plate with a toothed rim, either side of the guard."""
    rx, ry = k.grip[0] + .16, k.grip[1] + .16
    m = (low + high) / 2
    return tube([(low, .3, .2, 0), (low, rx - .03, ry - .03, 0), (m, rx, ry, 0), (high, rx - .03, ry - .03, 0), (high, .3, .2, 0)], "washer", 9.6, k.grip, 32, .02)


def handle(k):
    rx, ry = k.grip
    parts = []
    # The wrapped grip. Crossings stand up and the gaps between them sit lower.
    rows = np.linspace(k.wrap_low - .1, k.fuchi_low + .1, int(round((k.fuchi_low - k.wrap_low) / k.pitch)) * 2 + 1)
    sides = 24
    t = np.linspace(0, 1, sides + 1) * k.around
    push = wrap_field(k, np.broadcast_to(rows[:, None], (len(rows), sides + 1)), np.broadcast_to(t[None], (len(rows), sides + 1)))["height"] * .75
    waist = 1 - .035 * np.sin(np.pi * (rows - rows[0]) / (rows[-1] - rows[0]))
    parts.append(tube(np.stack([rows, rx * waist, ry * waist, rows * 0], 1), "wrap", k.around, k.grip, sides, 0, push))
    # The sleeve next to the guard.
    lo, hi, g = k.fuchi_low, k.fuchi_top, .12
    parts.append(tube([(lo, rx - .3, ry - .3, 0), (lo, rx + g - .04, ry + g - .04, 0), (lo + .07, rx + g, ry + g, 0), (hi, rx + g + .05, ry + g + .05, 0)], "fuchi", k.around, k.grip, 28, .02))
    parts.append(washer(k, k.fuchi_top - .01, k.guard_low + .01))
    parts.append(washer(k, k.guard_low + k.guard_thick - .01, k.seat))
    parts.append(guard(k))
    # The end cap.
    parts.append(tube(dome(k) + [(k.wrap_low - .04, rx + .08, ry + .08, 0), (k.wrap_low + .03, rx + .03, ry + .03, 0), (k.wrap_low + .03, rx - .3, ry - .3, 0)], "cap", k.around, k.grip, 28, .02))
    if k.ring:
        parts.append(ring(k))
    return finish(k, parts)


def dome(k):
    """The rounded end of the cap, from the very end up."""
    q = np.linspace(0, np.pi / 2, 9)[::-1]
    size = np.maximum(.02, np.cos(q) ** k.cap_flat)
    return [(-k.handle / 2 + (1 - np.sin(x)) * (k.cap - .25), (k.grip[0] + .07) * w, (k.grip[1] + .07) * w, 0) for x, w in zip(q, size)]


def ring(k):
    """The wire ring that goes through the wrap near the end."""
    at = k.wrap_low + k.pitch * 1.5
    q, r = np.linspace(0, 2 * np.pi, 33), np.linspace(0, 2 * np.pi, 9)
    big_x, big_y, wire = 1.62, 1.95, .085
    centre = np.array([-1.35, 0, at])
    out = np.stack([np.cos(q) * big_y, np.sin(q) * big_x, np.zeros_like(q)], 1)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    path = centre + np.stack([np.cos(q) * big_x, np.sin(q) * big_y, .30 * np.cos(q)], 1)
    P = path[:, None] + out[:, None] * np.cos(r)[None, :, None] * wire + np.array([0, 0, 1.0]) * np.sin(r)[None, :, None] * wire
    return grid(P, UV["wire"](.1 + q[:, None] * 1.1, .05 + r[None] * .085), path[:, None])


def scabbard(k):
    rx, ry = k.sheath
    start, end = k.seat + .06, k.tip + 1.7
    m = k.mouth
    parts = []
    a = np.concatenate([np.linspace(start + m - .1, end - 3.5, 26), end - np.array([2.6, 1.8, 1.1, .55])])
    taper = 1 - .10 * np.clip((a - start) / (end - start), 0, 1)
    rows = [(x, rx * q, ry * q, 0.0) for x, q in zip(a, taper)]
    last = rows[-1]
    for step, shrink in ((.20, .035), (.36, .12), (.47, .27), (.53, .50)):
        rows.append((last[0] + step, last[1] - shrink, last[2] - shrink, 0))
    rows.append((last[0] + .55, .02, .02, 0))
    P, spots, T = tube(rows, "sheath_b", k.sheath_around, k.sheath, 24)
    # The front and back share one picture, split into two lengths.
    around = np.tile(np.linspace(0, 1, 25), len(rows)) * k.sheath_around
    fold = np.minimum(around, k.sheath_around - around)
    along = np.repeat([r[0] for r in rows], 25)
    along[-125:] = np.minimum(along[-125:], end - .1)
    spots = np.empty((len(P), 2))
    cut = 14 * 25
    s = along - start
    # The end is cut at a slant: the back runs on, the edge side is rounded off.
    push = smooth(end - 4.5, end - .5, P[:, 2]) * (P[:, 0] / rx * k.slant - .55 * np.clip(-P[:, 0] / rx, 0, 1) ** 2)
    P = P + np.stack([0 * push, 0 * push, push], 1)
    for name, part in (("sheath_a", slice(0, cut + 25)), ("sheath_b", slice(cut, None))):
        n = len(P[part]) // 25
        q = P[part].reshape(n, 25, 3)
        parts.append(grid(q, UV[name](s[part], fold[part] + .1).reshape(n, 25, 2), q.mean(1, keepdims=True)))
    # The ridged mouth, open so the empty scabbard looks right.
    zs = np.linspace(0, m, k.mouth_rings * 6 + 1)
    bump = np.abs(np.sin(np.pi * zs / m * k.mouth_rings)) ** .55 * .11 if k.mouth_rings > 1 else np.zeros_like(zs)
    grow = .10 + bump
    body = [(start + z, rx + g, ry + g, 0) for z, g in zip(zs, grow)]
    inner = (k.wide / 2 + .16, .60)
    parts.append(tube([(start, inner[0], inner[1], 0), (start, rx + .06, ry + .06, 0)] + body[1:] + [(start + m, rx - .3, ry - .3, 0)], "mouth", k.sheath_around, k.sheath, 28, .02))
    P, spots, T = tube([(start, inner[0], inner[1], 0), (start + 5, inner[0], inner[1], 0), (start + 5, .02, .02, 0)], "dark", .8, k.sheath, 28, .05)
    parts.append((P, np.clip(spots, 0, 1), T[:, ::-1]))
    return finish(k, parts, sum(sizes(k)) / 2)


# ---------- the wrap ----------

def wrap_field(k, a, t):
    """The crossed ribbons of the grip: how high they stand, which spots are bare, and directions for the weave."""
    # Distance from the middle of the nearer flat side.
    quarter = k.around / 4
    u = np.abs(np.abs(t - k.around / 2) - quarter)
    side = np.sign((np.abs(t - k.around / 2) - quarter))
    full = quarter
    p = k.pitch
    spread = np.clip(u / k.gap, 0, 1)
    G = p / 4 * (1 - (1 - spread) ** 1.7)
    share = k.cover + (.56 - k.cover) * smooth(0, 1.05, u / k.gap)
    # Closed wraps at both ends of the grip.
    lo, hi = k.wrap_low, k.fuchi_low
    closed = np.maximum(smooth(lo + .75 * p, lo + .35 * p, a), smooth(hi - .40 * p, hi - .15 * p, a))
    share = np.maximum(share, .56 * closed + share * (1 - closed))
    base = (a - lo) / p
    best = np.full(np.shape(a), -1.0)
    out = {}
    for which, sign in ((0, side), (1, -side)):
        q = base - (G / p) * sign
        turn = np.floor(q + .5)
        d = (q - turn) / (share / 2)
        body = np.sqrt(np.clip(1 - np.abs(d) ** 4.5, 0, 1))
        over = np.where((turn + which) % 2 == 0, 1.0, .72)
        rise = body * (.13 + .055 * np.exp(-(u / (k.gap * .55)) ** 2) * over) * (np.abs(d) < 1)
        better = rise > best
        out["d"] = np.where(better, d, out.get("d", d))
        out["way"] = np.where(better, sign, out.get("way", sign))
        out["turn"] = np.where(better, turn, out.get("turn", turn))
        best = np.where(better, rise, best)
    out.update(height=best, u=u, bare=smooth(.055, .02, best), full=full, share=share)
    return out


# ---------- painting ----------

def age(c, amount, near=0.0):
    """Covers metal in rust: a thin brown film, rough orange patches and dark pits. "near" adds more rust in chosen spots."""
    broad = c.clouds(3.2) + near
    film = smooth(-.75, .55, broad + .35 * c.noise(.35) + amount - .5)
    crust = smooth(.25, .75, broad + .55 * c.clouds(.8) + amount - .5)
    pits = smooth(.70, 1.15, c.specks(.07) + .5 * c.specks(.18)) * smooth(-.1, .6, broad + amount - .5)
    grain = c.noise(.05)
    old = c.metal > .3
    c.paint(c.colour * [.62, .50, .40], rough=np.maximum(c.rough, .50), metal=c.metal * .85, mask=film * .85 * old)
    tone = (1 + .30 * grain + .25 * c.noise(.3))[..., None]
    c.paint(np.array([.150, .058, .022]) * tone, rough=.86, metal=.12, mask=crust * .92 * old)
    c.paint(np.array([.245, .098, .030]) * tone, rough=.90, metal=.05, mask=crust * smooth(.2, 1.0, c.clouds(.7)) * .65 * old)
    c.paint([.030, .016, .011], rough=.92, metal=.1, mask=pits * .85 * old)
    c.height += (.004 * crust * (1 + .8 * grain) - .008 * pits) * old


def paint_blade(k):
    c = Canvas(k.blade + .5, k.wide + .4, k.px)
    a, v = c.s + k.seat - .3, c.t - .15
    w = np.maximum(width(k, a), .01)
    e = w - v  # distance from the cutting edge
    q = v / w
    turn = k.tip - k.point
    brushed = .6 * c.noise(2.2, .014) + .4 * c.noise(.7, .012)
    cloud, fine = c.clouds(5), c.noise(.05, .03)
    grain = np.sin(2 * np.pi * (1.4 * c.noise(5, .35) + .7 * c.noise(1.6, .16)))
    # The body is darker steel. The hardened edge is pale and misty with a bright line where they meet.
    c.paint(np.array(k.steel) * (1 + .05 * cloud + .05 * brushed + .045 * grain)[..., None], rough=k.gloss + .02 * brushed + .02 * cloud + .02 * grain, metal=1)
    flat = smooth(RIDGE + .004, RIDGE - .004, q)
    c.tint(1 - .16 * flat)
    c.rough -= .03 * flat
    if k.temper == "waves":
        wave = .95 + .27 * np.sin(2 * np.pi * a / 5.1 + .8 * np.sin(a / 6.3)) + .13 * np.sin(2 * np.pi * a / 2.35 + 1.0) + .05 * c.noise(.6, 9)
    else:
        wave = .60 + .05 * np.sin(2 * np.pi * a / 7.0) + .035 * c.noise(1.2, 9)
    wave = wave * np.clip(w / k.wide_tip, .25, 1)
    mist = smooth(-.07, .10, wave - e + .035 * c.noise(.12))
    c.paint(np.array(k.edge) * (1 + .05 * cloud + .05 * c.specks(.06))[..., None], rough=k.gloss + .13 + .03 * c.specks(.05), mask=mist * k.temper_show * (1 - flat))
    c.tint(1 + .34 * k.temper_show * np.exp(-((wave - e) / .035) ** 2) * (1 - flat))
    # The ridge, the line where the point begins and the very edge catch the light.
    c.tint(1 + .30 * np.exp(-((q - RIDGE) * w / .022) ** 2))
    line = np.exp(-((a - turn - .02) / .022) ** 2) * (q > RIDGE)
    c.tint(1 + .35 * line)
    c.height += .004 * smooth(-.03, .03, a - turn) * (q > RIDGE)
    c.rough -= .04 * smooth(-.02, .02, a - turn) * (q > RIDGE)
    c.tint(1 + .25 * smooth(.07, .015, e))
    if k.groove:
        d = groove(k, a)
        lo, hi = BACK + (RIDGE - BACK) * (.40 - .22 * d), BACK + (RIDGE - BACK) * (.42 + .22 * d)
        inside = smooth(-.01, .012, (q - lo) * w) * smooth(-.01, .012, (hi - q) * w) * (d > .02)
        c.tint(1 - .30 * inside)
        c.rough += .05 * inside
        c.shade *= 1 - .35 * inside * np.exp(-((q - lo) * w / .05) ** 2)
        for g in (lo, hi):
            c.tint(1 + .30 * np.exp(-((q - g) * w / .016) ** 2) * (d > .02))
    c.height += .0005 * brushed
    marks = c.scratches(k.wear, 2.4, .0016, 0, .5 if k.wear < 300 else 2.2)
    c.tint(1 + .10 * marks)
    c.rough += .04 * marks
    if k.stain:
        spot = smooth(.55, 1.25, c.clouds(2.4)) * smooth(-.2, .8, c.noise(.25))
        c.paint([.17, .145, .115], rough=.45, metal=.8, mask=spot * k.stain)
    if k.rust:
        # Most of it grows from the collar, along the back and at the point. The cutting edge has small bites out of its shine.
        near = .55 * np.exp(-(a - k.seat - k.collar) / 7) + .35 * np.exp(-(k.tip - a) / 5) + .30 * smooth(.35, 1.0, q) - .25
        age(c, k.rust, near)
        bite = smooth(.75, 1.1, c.noise(.35, 9)) * smooth(.13, .02, e)
        c.paint([.045, .026, .018], rough=.85, metal=.3, mask=bite * .8)
    c.shade *= 1 - .5 * smooth(k.seat + k.collar + .5, k.seat + k.collar, a)
    return c


def paint_wrap(k):
    c = Canvas(k.fuchi_low - k.wrap_low + .3, k.around, k.grip_px, wrap=True)
    a = c.s + k.wrap_low - .1
    f = wrap_field(k, a, c.t)
    h, u, d = f["height"], f["u"], f["d"]
    # Rayskin under the ribbons: packed round grains, some larger.
    size = .115
    rows = np.floor(c.t / (size * .87))
    x = (c.s / size + .5 * (rows % 2)) % 1 - .5
    y = (c.t / (size * .87)) % 1 - .5
    jitter = .72 + .28 * np.sin(rows * 12.9898 + np.floor(c.s / size + .5 * (rows % 2)) * 78.233)
    node = np.sqrt(np.clip(1 - (x ** 2 + y ** 2) / (.25 * jitter), 0, 1))
    c.paint(np.array(k.skin) * (.62 + .42 * node + .05 * c.noise(.8))[..., None], rough=.42 - .10 * node, metal=0)
    c.height += .020 * node
    # A dark metal ornament held under the wrap.
    for face, at in ((.25, k.wrap_low + k.pitch * k.charm), (.75, k.fuchi_low - k.pitch * (k.charm + 1))):
        if not k.charm:
            break
        p, r = a - at, c.t - face * k.around
        body = np.clip(1 - (p / 1.75) ** 2 - (r / .52) ** 2, 0, 1) ** .5
        lumps = .5 + .5 * np.sin(p * 7.5 + 1.8 * np.sin(r * 8)) * np.cos(r * 6)
        m = smooth(.10, .30, body)
        c.height = c.height * (1 - m) + (.07 * body + .035 * lumps) * m
        c.paint(np.array([.055, .050, .046]) * (.5 + 1.1 * lumps)[..., None], rough=.36, metal=.9, mask=m)
    # The braid runs across each ribbon in little V shaped stitches.
    on = 1 - f["bare"]
    s = u * f["way"]
    lane = d * k.lanes / 2
    tilt = np.abs((lane % 1) - .5) * 2
    stitch = .5 + .5 * np.cos(2 * np.pi * (s / k.stitch + tilt * .8))
    seam = np.exp(-(((lane + .5) % 1 - .5) / .16) ** 2)
    tone = .70 + .34 * stitch - .20 * seam + .09 * c.noise(.9) + .05 * c.noise(.05)
    fold = np.sqrt(np.clip(1 - np.abs(d) ** 3, 0, 1))
    c.height = c.height * (1 - on) + on * (h * 1.0 + k.braid * stitch - k.braid * .8 * seam)
    c.paint(np.array(k.cloth) * (tone * (.55 + .45 * fold))[..., None], rough=k.cloth_rough + .06 * stitch, metal=0, mask=on)
    worn = smooth(.4, 1.3, c.clouds(2.2)) * smooth(.13, .17, h)
    c.paint(np.array(k.cloth_worn), rough=k.cloth_rough + .05, mask=on * worn * .45)
    # Shadow where the ribbons drop to the skin.
    c.shade *= 1 - .55 * smooth(.0, .5, blur(on, .10 * c.scale, True)) * f["bare"]
    c.shade *= 1 - .45 * smooth(.80, 1.0, np.abs(d)) * on
    c.cavities(.09, 1.5)
    c.shade *= .5 + .5 * smooth(0, .3, c.s) * smooth(c.wide, c.wide - .3, c.s)
    return c


def paint_metal(k, kind, wide, tall):
    """The small metal and horn parts."""
    c = Canvas(wide, tall, 72 if kind in ("guard", "collar", "wire", "dark") else 708 / max(tall, 9.6), wrap=kind in ("fuchi", "cap", "washer", "mouth"))
    look = {"fuchi": k.fittings, "cap": k.fittings, "mouth": k.horn, "washer": k.brass, "collar": k.collar_metal, "wire": k.brass, "rim": k.iron, "guard": k.iron, "dark": ((.004, .004, .004), .9, 0)}[kind]
    colour, rough, metal = look
    cloud, fine = c.clouds(1.4), c.noise(.05)
    c.paint(np.array(colour) * (1 + .13 * cloud + .05 * fine)[..., None], rough=rough + .05 * cloud + .02 * fine, metal=metal)
    if kind == "dark":
        c.shade *= .3
        return c
    c.height += .0025 * c.noise(.35) + .0006 * fine
    if kind == "washer":
        n = round(tall / .155)
        c.height += .06 * k.fancy * np.sqrt(np.clip(1 - (((c.t / tall * n) % 1 - .5) / .5) ** 2, 0, 1))
        c.cavities(.06, 2.2)
    if kind == "collar":
        # Slanting file marks with a plain border.
        field = smooth(.18, .22, c.s) * smooth(k.collar - .12, k.collar - .18, c.s)
        cut = np.abs(np.sin(np.pi * (c.s * 4.6 + c.t * 3.0))) ** 6
        c.height -= .014 * cut * field * k.fancy + .01 * np.exp(-((c.s - .20) / .02) ** 2)
        c.tint(1 - .20 * cut * field * k.fancy)
        c.cavities(.06, 1.6)
    if kind == "guard":
        x, y = c.s - wide / 2, c.t - wide / 2
        edge = guard_outline(k)
        half = k.guard_size / 2
        hammer = c.noise(.55) * .6 + c.noise(.28) * .4
        c.height += .004 * hammer
        if k.guard == "square":
            # Two knife cuts run in from every side.
            cuts = c.mask(lambda pen: [pen.polygon([tuple(np.array([wide / 2, wide / 2]) + np.array(m) @ np.array(p)) for p in
                    ((half + .1, at + .06), (half - .55, at + tilt * .5 + .045), (half - long, at + tilt), (half - .55, at + tilt * .5 - .045), (half + .1, at - .06))])
                    for m, row in zip((((1, 0), (0, 1)), ((0, -1), (1, 0)), ((-1, 0), (0, -1)), ((0, 1), (-1, 0))),
                                      (((-1.5, 1.45, .10), (1.3, 1.1, -.12)), ((-1.2, 1.2, .14), (1.7, 1.5, .05)), ((-1.6, 1.1, -.10), (1.2, 1.5, .12)), ((-1.3, 1.5, -.05), (1.5, 1.2, .12))))
                    for at, long, tilt in row])
            c.height -= .075 * blur(cuts, .02 * c.scale)
            c.paint([.004, .004, .004], rough=.8, mask=cuts * .9)
        else:
            # A raised rim and a plain sunken field.
            r = np.hypot(x / 1.03, y / .97)
            turn = np.arctan2(y, x)
            size = half * (1 - .055 * np.exp(-((np.abs(np.sin(2 * turn))) / .22) ** 2))
            rim = smooth(size - .42, size - .32, r)
            c.height += .050 * rim + .008 * hammer
            c.paint(np.array(k.rim_worn), rough=.40, metal=.9, mask=rim * smooth(-.5, .8, c.clouds(1.0)) * .75)
        near = np.hypot(x / (k.grip[0] + .30), y / (k.grip[1] + .30))
        c.shade *= 1 - .45 * smooth(1.25, 1.0, near)
        c.cavities(.08, 1.8)
    if kind == "cap" and k.knot:
        # The cord passes through a beaded eye on each flat side of the cap.
        d = np.array(dome(k))
        edge = .02 + np.hypot(np.diff(d[:, 0]), np.diff(d[:, 1])).sum() + .2
        for face in (.25, .75):
            x, y = edge - c.s, (c.t - face * tall)
            far, turn = np.hypot(x / .80, y / .62), np.arctan2(y / .62, x / .80)
            cord = smooth(1.0, .90, far)
            strand = .5 + .5 * np.cos(2 * np.pi * (x * 5.5 + np.abs((y * 3) % 1 - .5) * 1.4))
            c.height += cord * (.05 + .05 * np.sqrt(np.clip(1 - far ** 2, 0, 1)) + .012 * strand)
            c.paint(np.array(k.cloth) * (.62 + .45 * strand)[..., None], rough=k.cloth_rough, metal=0, mask=cord)
            c.shade *= 1 - .5 * np.exp(-((y - .22 * np.sin(x * 4)) / .035) ** 2) * cord
            bead = np.clip(1 - ((far - 1.13) / .13) ** 2 - (((turn / (2 * np.pi) * 30) % 1 - .5) / .5) ** 2, 0, 1)
            c.height += .07 * np.sqrt(bead) * (x > -.1)
    if kind in ("fuchi", "cap", "mouth", "wire", "rim"):
        c.cavities(.08, 1.4)
    c.scratches(int((5 + k.wear / 25) * wide * tall ** .5), .8, .0025, 0, 6.3)
    if k.wear > 300 and metal > .5 and kind != "guard":
        c.paint(np.array(colour) * .32, rough=.6, mask=smooth(.1, 1.0, c.clouds(1.0)) * .6)
        c.tint(1 + .3 * smooth(.3, 1.2, c.noise(.5)))
    if k.rust and metal > .5:
        age(c, k.rust)
    return c


def paint_sheath(k):
    c = Canvas(k.blade + 2.4, k.sheath_around / 2 + .2, k.sheath_px)
    if k.wood:
        # Grain seen through clear red lacquer.
        broad = c.noise(26, .55) * .7 + c.noise(11, .22) * .5
        line = np.sin(2 * np.pi * (c.t * 1.5 + 1.1 * c.noise(24, 1.6) + .18 * c.noise(6, .4)))
        pores = np.clip(c.noise(1.1, .022) - .55, 0, 1)
        tone = 1 + .16 * broad + .13 * line - .34 * pores
        c.paint(np.array(k.lacquer) * np.stack([tone, tone ** 1.7, tone ** 1.9], -1), rough=.15 + .025 * c.clouds(4), metal=0)
        c.height += .0010 * line + .0006 * c.noise(.6)
        c.height -= .0020 * pores
    else:
        c.paint(np.array(k.lacquer) * (1 + .12 * c.clouds(5))[..., None], rough=.24 + .05 * c.clouds(3), metal=0)
        c.height += .0016 * c.noise(.8)
        rub = smooth(.5, 1.5, c.clouds(3.5)) * smooth(-.2, .8, c.noise(1.6, .1))
        c.paint([.030, .017, .011], rough=.5, mask=rub * .75)
        if k.rust:
            # Lacquer flaked away down to dry grey wood, and dull where it is left.
            c.rough += .22
            lost = c.clouds(4) + .6 * c.noise(5, .25) + .4 * c.noise(.5, .08)
            chip = smooth(.62, .70, lost)
            grain = c.noise(7, .06)
            c.paint(np.array([.115, .078, .050]) * (1 + .30 * grain + .15 * c.clouds(2))[..., None], rough=.85, mask=chip)
            c.shade *= 1 - .5 * np.exp(-((lost - .64) / .05) ** 2)
            c.height -= .012 * chip - .003 * grain * chip
    marks = c.scratches(k.wear, 2.0, .0016, 0, .9)
    c.rough += .05 * marks
    c.shade *= .55 + .45 * smooth(k.mouth - .1, k.mouth + .35, c.s)
    return c


def build(folder, name, title, k):
    """Paints the pictures, then writes the sword and its scabbard, which share them."""
    k.half = k.seat + k.blade / 2
    k.px = min(3960 / (k.blade / 2 + 1.4), 328 / (k.wide + .4))
    k.sheath_px, k.grip_px = 298 / (k.sheath_around / 2 + .2), 716 / k.around
    g = k.guard_size + .4
    row = [("mouth", k.mouth + 1.5, k.sheath_around), ("fuchi", k.fuchi + .7, k.around), ("cap", k.cap + 3.0, k.around), ("washer", 3.9, 9.6), ("rim", .9, 9.8)]
    corner = [("guard", g, g), ("collar", k.collar + .6, k.wide + .5), ("wire", 7.2, .7), ("dark", 1, 1)]
    done = paint_all([("blade", paint_blade, k), ("wrap", paint_wrap, k), ("sheath", paint_sheath, k)] + [(n, paint_metal, k, n, w, t) for n, w, t in row + corner])
    atlas = Atlas(4096, 2048)
    mid, tall = k.blade / 2 + .3, done["blade"].tall * k.px
    UV["blade_a"] = atlas.place(done["blade"], 8, 8, 0, mid + 1)
    UV["blade_b"] = atlas.place(done["blade"], 8, 20 + tall, mid - 1)
    y = 32 + 2 * tall
    s, tall = done["sheath"], done["sheath"].tall * k.sheath_px
    cut = s.wide / 2
    UV["sheath_a"] = atlas.place(s, 8, y, 0, cut + 1.8)
    UV["sheath_b"] = atlas.place(s, 8, y + tall + 12, cut - 1.8)
    x = 8 + (cut + 1.8) * k.sheath_px + 16
    UV["guard"] = atlas.place(done["guard"], x, y)
    x += done["guard"].room + 16
    UV["collar"] = atlas.place(done["collar"], x, y)
    UV["wire"] = atlas.place(done["wire"], x, y + 330)
    UV["dark"] = atlas.place(done["dark"], x, y + 410)
    x, y = 8, y + 2 * tall + 26
    for n in ["wrap"] + [r[0] for r in row]:
        UV[n] = atlas.place(done[n], x, y)
        x += done[n].room + 16
    os.makedirs(folder, exist_ok=True)
    atlas.save(folder, name)
    low, high = sizes(k)
    place = {"handle": 0.0, "blade": (low + high) / 2, "scabbard": (low + high) / 2}
    pieces = {"handle": lambda: handle(k), "blade": lambda: blade(k), "scabbard": lambda: scabbard(k)}
    export(folder, name, title, pieces, place)
    print(f"handle piece length {2 * low:.1f}, blade piece length {high - low:.1f}, reach from the middle of the handle {high:.1f}")
