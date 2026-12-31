"""Bjarka the Seeress: her crown, layered dress, beads, arm wraps and shoes."""
import os
import sys
os.environ["CE_BODY"] = "body_female"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import *  # noqa: E402,F401,F403
from shapes import LEGS, SKIN  # noqa: E402
from seeress_crown import bead, cowrie, crown, light, near  # noqa: E402

QUICK = "quick" in sys.argv


def neck_hole(P, front, grow=0.0):
    """Positive outside a round opening for the neck that dips to `front` at the front."""
    ring = np.hypot(P[:, 0] / (.070 + grow), (P[:, 1] + .006) / (.066 + grow)) - 1
    away = np.where(P[:, 2] > 1.46, ring * .07, 1.0)
    return np.minimum(away, neckline(P, front, 1.60, 1.60, .010))


rng = np.random.default_rng(4)
region("thread", .05, .10, 1.2)
region("linen in", .16, .16, .7)
region("wool in", .16, .16, .7)
region("hide", .12, .12, 1.0)


def fringe(line, down, W, long=.040, gap=.0085, area="thread", wide=.0042, spread=.25, seed=1):
    """Loose threads along a hem. Each is a thin strip seen from both sides."""
    r = np.random.default_rng(seed)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    at = np.arange(gap / 2, s[-1], gap)
    at = at + r.uniform(-.3, .3, len(at)) * gap
    mix = lambda A: np.stack([np.interp(at, s, A[:, k]) for k in range(A.shape[1])], 1)
    L, w = mix(line), mix(W)
    along = mix(np.gradient(line, axis=0))
    along /= np.linalg.norm(along, axis=1, keepdims=True) + 1e-9
    down = np.broadcast_to(np.asarray(down, float), line.shape)
    d = mix(down)
    h = long * r.uniform(.55, 1.2, len(at))[:, None]
    way = d + along * r.normal(0, spread, len(at))[:, None]
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    up = L - d * .004
    P = np.stack([up - along * wide / 2, up + along * wide / 2, L + way * h + along * wide * .22, L + way * h - along * wide * .22], 1).reshape(-1, 3)
    i = np.arange(len(at))[:, None] * 4
    T = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]])
    x = r.random(len(at))[:, None]
    UV = np.stack([np.concatenate([x * .9, x * .9 + .1, x * .9 + .08, x * .9 + .02], 1), np.tile([0, 0, .98, .98], (len(at), 1))], -1).reshape(-1, 2)
    p = Part("threads", P, T, UV, area)
    p.baked = False
    p.W = np.repeat(w, 4, 0)
    return [p, p.copy(T=p.T[:, ::-1].copy(), N=-p.N)]


def hem_threads(p, which, **kw):
    """Threads along the part of a piece's border picked by `which`."""
    out = []
    for ids, _ in loops(p):
        on = which(p.P[ids])
        for run in np.split(np.arange(len(ids)), np.flatnonzero(np.diff(on.astype(int))) + 1):
            if on[run[0]] and len(run) > 2:
                out += fringe(p.P[ids[run]], [0, 0, -1.0], p.W[ids[run]], seed=len(out) + 1, **kw)
    return out


def panel(name, phi, wide, z0, z1, on, lift, rows=20, cols=7, flare=0.0, sway=0.0, ripple=.004, area=None, weight=1.0, tilt=0.0):
    """A strip of cloth that hangs from the belt over whatever is below it. phi is its direction, 0 is the front."""
    q, t = np.linspace(0, 1, rows)[:, None], np.linspace(-1, 1, cols)[None]
    z = z0 + (z1 - z0) * q + tilt * t * q
    half = wide / 2 * (1 + flare * q)
    mid = phi + sway * q ** 1.5
    size = .19 + .10 * q
    a = mid + t * half / size
    o = np.stack(np.broadcast_arrays(0.0, .012, z), -1)
    d = np.stack(np.broadcast_arrays(np.sin(a), np.cos(a), 0 * z), -1)
    h = patch(far_hit(on, o, d, .60), False)
    h = np.maximum(h, blur(h, 4))
    h = np.maximum.accumulate(h - .06 * q, 0) + .06 * q if False else h
    h = h + lift + ripple * q * np.sin(t * 5 + 2 * q + phi * 3) + .004 * q
    return sheet(name, o + d * h[..., None], o, area, weight).rig(skirt_weights)


# ---------- dress ----------

body = []
m, o = arm_part("sleeve", .128, .640, lambda x: curve(x, [.128, .20, .30, .40, .50, .58, .640], [.012, .016, .021, .022, .020, .015, .010]), 42, 21)
m = ribs(m, o, lambda t, a: .0036 * smooth(.04, .25, t) * smooth(1.0, .93, t) * np.sin(t * 105 + 2.0 * np.sin(a + 1) + 1.1 * np.sin(2 * a)) * (.6 + .4 * np.cos(a * 1.5)) + .003 * np.sin(t * 21 + 2 * a))
sleeve = sheet("sleeve", m, o, weight=1.0, wrap=1).rig("arm1")
body += both([sleeve] + edge(sleeve, .003, False))

rows = np.concatenate([np.linspace(1.98, 1.36, 12), np.linspace(1.29, 1.010, 14)])
# The bodice bulges over the belt, so there is no gap behind it.
g = curve(rows, [1.01, 1.045, 1.09, 1.14, 1.20, 1.3, 1.6, 1.95], [.006, .020, .045, .034, .019, .014, .013, .010])
m, o = torso(rows, g, 57, soft=6)
k = smooth(1.30, 1.05, m[..., 2])
m += (m - o) / np.linalg.norm(m - o, axis=2, keepdims=True) * (.0045 * k * np.sin(m[..., 2] * 80 + 3 * np.sin(np.arctan2(m[..., 0], m[..., 1]) * 2)))[..., None]
bodice = sheet("bodice", m, o, weight=1.25, wrap=1).rig("torso", count=12)
bodice = clip(bodice, np.minimum(armhole(bodice.P, .182, .088), neck_hole(bodice.P, 1.478)))
body += [bodice] + edge(bodice, .004, False) + piping(bodice, .0030, "cord", 0, lambda q: q[:, 2].min() > 1.2)
m, o = stand_collar(1.455, 1.522, lambda k: .010 + .024 * (1 - k) ** 2, rows=6, dip=.012)
m = ribs(m, o, lambda t, a: .0022 * np.sin(a * 17 + 3 * t) * smooth(0, .3, t))
neck = sheet("collar", m, o, "sleeve", wrap=1).rig(lambda P: follow(P, "torso", 14, .03) * (1 - .55 * smooth(1.47, 1.55, P[:, 2]))[:, None] + np.eye(28)[12] * (.55 * smooth(1.47, 1.55, P[:, 2]))[:, None])
neck.baked = False
body += [neck] + edge(neck, .003, True, "linen in")

frames = 18 if QUICK else 45
legs = solid([])if False else None
drop, _ = skirt(1.060, .235, cols=73, rows=20, waist=.004, frames=frames, flare=.120, folds=11, bend=3, ripple=.022, seed=2)
drop = clear(drop, .012, LEGS)
drop[:, -1] = drop[:, 0] = (drop[:, 0] + drop[:, -1]) / 2
low = drop * [0, 0, 1]
under = sheet("underskirt", drop, low, weight=.8, wrap=1).rig(skirt_weights)
hem = .262 + .010 * np.sin(np.arctan2(under.P[:, 0], under.P[:, 1]) * 9)
under = clip(under, under.P[:, 2] - hem)
body += [under] + edge(under, .003, True, "linen in")
body += hem_threads(under, lambda q: q[:, 2] < .29, long=.030, gap=.011)

# The darker overskirt is open at the front and shorter, with a ragged hem.
over, _ = skirt(1.064, .345, cols=73, rows=22, waist=.012, solids=[solid([under])], frames=frames, flare=.125, folds=9, bend=3, ripple=.024, seed=5, open_front=.05)
over = clear(over, .009, tree([under]))
along = np.concatenate([np.zeros((22, 1)), np.cumsum(np.linalg.norm(np.diff(over, axis=1), axis=2), 1)], 1)
S = np.minimum(along, along[:, -1:] - along)
down = np.concatenate([np.zeros((1, 73)), np.cumsum(np.linalg.norm(np.diff(over, axis=0), axis=2), 0)], 0)
low = over * [0, 0, 1]
top = sheet("overskirt", over, low, weight=.95, side=S).rig(skirt_weights)
a = np.arctan2(top.P[:, 0], top.P[:, 1])
hem = .405 + .030 * np.sin(a * 2.5 + 1) + .016 * np.sin(a * 11) + .010 * np.sin(a * 23 + 2)
gape = curve(down.ravel(), [0, .15, .40, .72], [.0, .020, .060, .090])
top = clip(top, np.minimum(top.P[:, 2] - hem, S.ravel() - gape))
top.shade()
body += [top] + edge(top, .004, True, "wool in")
body += hem_threads(top, lambda q: (q[:, 2] < .47), long=.052, gap=.0085)

# Strips and panels of different weaves hang over it from the belt.
hit = tree([under, top])
strips = []
for name, phi, wide, end, lift, kw in (
        ("panel left", -.95, .200, .520, .010, dict(flare=.35, weight=1.0, cols=11)), ("panel right", .98, .215, .470, .010, dict(flare=.35, weight=1.0, cols=11)),
        ("panel back", 3.05, .260, .500, .010, dict(flare=.30, weight=.9, cols=13)),
        ("band", .155, .080, .330, .013, dict(flare=.10, weight=1.7, sway=.10)), ("band dark", -.34, .078, .400, .012, dict(flare=.25, weight=1.4, sway=-.06, tilt=.012)), ("band dark right", .52, .070, .440, .014, dict(flare=.2, weight=1.4, area="band dark", tilt=-.010))):
    p = panel(name, phi, wide, 1.056, end, hit, lift, **kw)
    p.shade()
    if name == "band dark right":
        p.baked = False
    strips += [p] + edge(p, .003, True, "wool in" if name != "band" else "linen in")
    strips += hem_threads(p, lambda q, e=end: q[:, 2] < e + .025, long=.050 if name != "band" else .042, gap=.0065)
body += strips

# Belt with a cord, a tassel, a pouch, little bells and keys of bone.
hit = tree([bodice, top] + [p for p in strips if p.name.startswith(("panel", "band")) and p.name.count(" ") < 3 and "edge" not in p.name and "inside" not in p.name])
belt = strap("belt", waist_line(lambda a: 1.056 - .010 * np.cos(a), .02), .042, .005, hit, closed=True, weight=1.5, step=.03, lift=.003).rig("torso", count=14)
body += [belt] + edge(belt, .002, True, "wool in")
ring = tree([belt])
at, n = on_surface(ring, (.020, .2, 1.046), .003)
body.append(fixed(hoop(at + n * .002, n, .0235, .0030, "brass", 6, 18)))
body.append(fixed(tube("buckle pin", np.stack([at - [.026, 0, 0] + n * .004, at + n * .007, at + [.026, 0, 0] + n * .005]), .0024, "brass", 5)))
cordline = waist_line(lambda a: 1.030 - .014 * np.cos(a) + .006 * np.sin(2 * a), .03, 73)
Q, N, D = nearest(tree([bodice, top, belt] + strips[:1]), cordline)
rope = hit
h = far_hit(tree([belt, top, bodice] + strips), np.stack([0 * cordline[:, 0], .012 + 0 * cordline[:, 0], cordline[:, 2]], 1), cordline * [1, 1, 0] - [0, .012, 0], .5)
way = cordline * [1, 1, 0] - [0, .012, 0]
way /= np.linalg.norm(way, axis=1, keepdims=True)
h = blur(patch(np.stack([h] * 3), True), 2, True, rows=False)[1]
cordline = way * (h + .0055)[:, None] + [0, .012, 0] + cordline * [0, 0, 1]
cordline[-1] = cordline[0]
body.append(tube("waist cord", cordline, .0058, "cord", 6, True, normal=way).rig("torso", count=14))
cloth = tree([belt, top, bodice, under] + strips)
sway_bones = lambda P: skirt_weights(np.repeat(P.mean(0)[None], len(P), 0)) * .6 + .4 * np.repeat(follow(P.mean(0)[None], "torso", 14), len(P), 0)


def out_at(phi, z, lift):
    """The outermost spot in one direction round the hips."""
    o, d = np.array([0, .012, z]), np.array([np.sin(phi), np.cos(phi), 0])
    return o + d * (float(far_hit(cloth, o, d, .6)) + lift), d


# The tassel hangs in front.
p0, d = out_at(.03, 1.018, .010)
p1, _ = out_at(.03, .930, .013)
p1[1] = max(p0[1], p1[1])
body.append(tube("tassel cord", np.stack([p0, (p0 + p1) / 2 + [.002, .002, 0], p1]), .0026, "cord", 5).rig(sway_bones))
body.append(bead(p1 - [0, 0, .004], (0, 0, 1.0), .0095, .017, "bead", 8).rig(sway_bones))
body.append(tube("tassel head", np.stack([p1 - [0, 0, k] for k in (.012, .018, .030, .036)]), np.array([.005, .0105, .0095, .0080]), "thread", 9).rig(sway_bones))
t = np.linspace(0, 2 * np.pi, 25)
skirt_ring = np.stack([p1[0] + .0085 * np.cos(t), p1[1] + .0085 * np.sin(t), 0 * t + p1[2] - .030], 1)
tw = np.repeat(sway_bones(skirt_ring[:1]), 25, 0)
for q in range(3):
    body += fringe(skirt_ring * [1, 1, 1] - [0, 0, .002 * q], np.stack([.10 * np.cos(t), .10 * np.sin(t), -1 + 0 * t], 1), tw, long=.078, gap=.0016, wide=.0034, spread=.05, seed=30 + q)
body.append(tube("tassel core", np.stack([p1 - [0, 0, k] for k in (.032, .070, .092)]), np.array([.0085, .0105, .0085]), "thread", 9).rig(sway_bones))
# Bells and bone charms on short cords.
for i, (phi, drop_by) in enumerate(((-.62, .070), (-.72, .100), (-.52, .110), (.80, .085), (.90, .120), (1.02, .070))):
    p0, d = out_at(phi, 1.016, .008)
    p1, _ = out_at(phi, 1.016 - drop_by, .010)
    body.append(tube("charm cord", np.stack([p0, (p0 + p1) / 2 + d * .002, p1]), .0016, "cord", 4).rig(sway_bones))
    if i % 3 == 2:
        body.append(cowrie(p1 - [0, 0, .010], d, (0, 0, 1.0), 1.25).rig(sway_bones))
    else:
        z = p1 - [0, 0, .012]
        body.append(tube("bell", np.stack([z + [0, 0, k] for k in (.012, .009, .002, -.008, -.012, -.010)]), np.array([.002, .0065, .0085, .0100, .0125, .0095]), "brass", 9).rig(sway_bones))
        body.append(bead(z - [0, 0, .012], (0, 0, 1.0), .0032, .008, "dark bead", 5).rig(sway_bones))
# A soft hide pouch on her left hip.
p0, d = out_at(-1.35, .985, .004)
pouch = box("pouch", p0 - [0, 0, .035], d, (0, 0, 1.0), .098, .110, .042, "pouch", .012)
flap = box("pouch flap", p0 - [0, 0, .010] + d * .041, d, (0, 0, 1.0), .100, .062, .007, "pouch", .006)
flap.baked = False
body += [pouch.rig(sway_bones), flap.rig(sway_bones), bead(p0 - [0, 0, .036] + d * .050, d, .0085, .008, "bead", 8).rig(sway_bones)]
for k in (-.030, .030):
    x = np.cross([0, 0, 1.0], d) * k
    body.append(tube("pouch loop", np.stack([p0 + x + d * .010 + [0, 0, .078], p0 + x + d * .018 + [0, 0, .040], p0 + x + d * .034 + [0, 0, .012]]), .0050, "hide", 5, flat=.5).rig(sway_bones))

# ---------- mantle and beads ----------

worn = []
rows = np.linspace(1.98, 1.360, 14)
m, o = torso(rows, curve(rows, [1.36, 1.6, 1.98], [.026, .024, .018]), 65, soft=6)
mantle = sheet("mantle", m, o, weight=1.4, wrap=1)
P = mantle.P
a = np.arctan2(P[:, 0], P[:, 1] + .02)
rad = np.hypot(P[:, 0] * 1.0, (P[:, 1] + .02) * 1.05)
f = np.minimum(neck_hole(P, 1.488, .004), .182 + .012 * np.sin(a * 6) + .008 * np.sin(a * 15 + 1) - rad)
f = np.minimum(f, P[:, 2] - 1.330)
mantle.rig(lambda P: follow(P, "all", 18, .03))
mantle = clip(mantle, f)
mantle.P = clear(mantle.P, .009, tree([bodice, sleeve, mirror(sleeve)]))
mantle.shade()
worn += [mantle] + edge(mantle, .004, False) + piping(mantle, .0036, "cord", 0, lambda q: q[:, 2].mean() > 1.485)
# Rows of ragged strips and feathers round the shoulders.
for ids, closed in loops(mantle):
    q = mantle.P[ids]
    if q[:, 2].mean() < 1.485:
        c = q.mean(0) * [0, 1, 0]
        w = (q - c) * [1, 1, 0]
        w /= np.linalg.norm(w, axis=1, keepdims=True)
        # On top of the shoulders the strips lie along the sleeves instead of standing out.
        k = smooth(.10, .15, np.abs(q[:, :1])) * smooth(1.40, 1.44, q[:, 2:])
        w = w * (1 - .8 * k)
        for layer, (lng, sp) in enumerate(((.070, .020), (.052, .015))):
            worn += fringe(q + w * .003 * layer + [0, 0, .010 * layer], w * .45 * (1 - k) + k * np.sign(q[:, :1]) * [1.15, 0, 0] + (1 - .15 * k) * np.array([[0, 0, -1.0]]), mantle.W[ids], long=lng, gap=.0125 - .003 * layer, wide=.0120, spread=.22, area="feather" if layer == 0 else "thread", seed=50 + layer) if "feather" in REGIONS else (region("feather", .05, .10, 1.4), fringe(q + [0, 0, .004], w * .45 * (1 - k) + k * np.sign(q[:, :1]) * [1.15, 0, 0] + (1 - .15 * k) * np.array([[0, 0, -1.0]]), mantle.W[ids], long=lng, gap=.0125, wide=.0140, spread=.22, area="feather", seed=50))[1]

sleeves = tree([bodice, sleeve, mirror(sleeve)])
for p in worn:
    if p.name == "threads":
        p.P = clear(p.P, .005, sleeves, .03)
hit = tree([mantle, bodice, neck])


def necklace(drop, wide, sizes, seed, high=1.505, lift=.0, shells=0):
    """Beads of mixed sizes on a string that hangs from the neck."""
    r = np.random.default_rng(seed)
    t = np.linspace(-1, 1, 61)
    x = wide * np.sin(t * np.pi / 2 * 1.25) / np.sin(np.pi / 2 * 1.25) if False else wide * np.sign(t) * np.abs(t) ** .8
    z = high - (high - drop) * (1 - np.abs(t) ** 2.4)
    y = .035 + .16 * (1 - np.abs(t) ** 2.0)
    Q, N, _ = nearest(hit, np.stack([x, y, z], 1))
    L = Q + N * lift
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))])
    at, k, parts = .004, 0, []
    while at < s[-1] - .004:
        big = sizes[r.integers(len(sizes))]
        tall = big * r.uniform(1.0, 2.0)
        at += tall / 2
        i = np.array([np.interp(at, s, L[:, j]) for j in range(3)])
        d = np.array([np.interp(at + .006, s, L[:, j]) - np.interp(at - .006, s, L[:, j]) for j in range(3)])
        _, n = on_surface(hit, i)
        p = bead(i + n * big * .85, d, big, tall, ("bead", "stone", "stone", "bone")[r.integers(4)], 5, r.uniform(0, .02))
        parts.append(p.rig(lambda q, i=i: np.repeat(follow(i[None], "torso", 14, .03), len(q), 0)))
        at += tall / 2 + .0006
        k += 1
        if shells and k % shells == 0 and abs(i[0]) < wide * .92 and i[2] < high - .04:
            p, n = on_surface(hit, i - [0, 0, .016 + big], .004 + lift)
            parts.append(cowrie(p, n, (0, 0, 1.0), r.uniform(1.0, 1.25)).rig(lambda q, i=i: np.repeat(follow(i[None], "torso", 14, .03), len(q), 0)))
    return parts


region("stone", .05, .05, 1.2)
region("bone", .05, .05, 1.0)
for args in ((1.446, .078, (.0052, .0062), 1, 1.512, .001), (1.418, .092, (.0060, .0075, .0090), 2, 1.508, .003), (1.388, .104, (.0046, .0056), 3, 1.504, .002, 5), (1.352, .112, (.0065, .0085, .0100), 4, 1.500, .003), (1.306, .118, (.0050, .0060, .0075), 5, 1.496, .002, 6), (1.262, .124, (.0055, .0070), 6, 1.492, .002)):
    worn += necklace(*args)
# A bronze disc hangs from the longest string.
at, n = on_surface(hit, (0, .2, 1.236), .003)
worn.append(fixed(round_badge("disc", at, n, .026, .0045, "disc", 20, 3.0)))
worn.append(fixed(hoop(at + [0, 0, .030], (1.0, .2, 0), .0055, .0014, "brass", 4, 10)))

# ---------- arm wraps ----------

m, o = arm_part("wrap", .415, .652, lambda x: curve(x, [.415, .47, .55, .61, .652], [.028, .027, .021, .0145, .0130]), 26, 21)
turns = 6.5
m = ribs(m, o, lambda t, a: .0050 * ((t * turns + a / (2 * np.pi)) % 1) ** 1.5 + .0012 * np.sin(t * 40 + 3 * a))
wrap = sheet("wrap", m, o, weight=1.5, wrap=1).rig("arm1", count=10)
arms = both([wrap] + edge(wrap, .003, False))
for ids, closed in loops(wrap):
    q = wrap.P[ids]
    s = -1 if q[:, 0].mean() < .5 else 1
    way = np.array([.83, .03, -.55]) * s
    c = q.mean(0)
    w = (q - c) / np.linalg.norm(q - c, axis=1, keepdims=True)
    arms += both(fringe(q, way + w * (.45 if s < 0 else .10), wrap.W[ids], long=.034 if s < 0 else .018, gap=.0085, wide=.0045, seed=70 + s, spread=.2))
hit = tree([wrap])
for x in (.455, .530, .600):
    arms += both(ring_strap(f"wrap cord {x}", x, .0075, .0032, hit, "cord", lift=.0))
# A fleece lies over her left forearm.
q, t = np.linspace(0, 1, 13)[:, None], np.linspace(-np.pi, np.pi, 25)[None]
c, d, _ = path(ARM_LINE, arm_at(np.linspace(.330, .505, 13)))
u = np.cross(d, [0, 1.0, 0])
u /= np.linalg.norm(u, axis=1, keepdims=True)
u *= np.sign(u[:, 2:3])
v = np.cross(d, u)
fat = np.sin(np.pi * np.clip(q, .02, .98)) ** .55
r = .044 + fat * (.022 + .034 * smooth(.2, -1, np.cos(t)) + .007 * np.sin(t * 5 + q * 9) + .006 * np.sin(t * 8 - q * 17 + 1))
P = c[:, None] + r[..., None] * (np.cos(t)[..., None] * u[:, None] + np.sin(t)[..., None] * v[:, None])
P[:, -1] = P[:, 0]
fleece = sheet("fleece", P, np.repeat(c[:, None], 25, 1), weight=1.1, wrap=1).rig("arm1", count=12, soft=.02)
wool = [fleece]
pick = rng.integers(0, len(fleece.P), 300)
region("lock", .02, .05, 1.2)
for i in pick:
    p, n = fleece.P[i], fleece.N[i]
    w = n * .40 + [0, 0, -.90] + rng.normal(0, .22, 3)
    w /= np.linalg.norm(w)
    side = np.cross(w, n)
    side /= np.linalg.norm(side) + 1e-9
    big, bend = rng.uniform(.7, 1.35), rng.uniform(-1, 1)
    L = np.stack([p - n * .004, p + n * .005 + w * .018 * big - side * .003 * bend, p + n * .001 + w * .042 * big + side * .007 * bend])
    wool.append(tube("lock", L, np.array([.0052, .0050, .0004]) * big, "lock", 3, normal=n, W=np.repeat(fleece.W[i][None], 3, 0)))
arms += [mirror(p) for p in wool]
arms[-len(wool)].baked = True

# ---------- shoes ----------

shoes = boots(lambda k: curve(k, [0, .35, .6, 1], [.010, .009, .007, .006]), top=.37, area="shoe", sole=.015, weight=1.1, toe=.020)
# An inner sole, so nothing shows between the shoe and its sole.
f = shoes[0].P[shoes[0].P[:, 2] < .045]
ring = resample(hull(f[:, :2]), 25)
mid = ring[:-1].mean(0)
G = np.stack([np.c_[mid + (ring - mid) * k, np.full(25, .0105)] for k in (1.06, .5, .01)])
pad = Part("inner sole", G.reshape(-1, 3), triangles(3, 25), swatch_uv("hide", G[..., 0].ravel(), G[..., 1].ravel()), "hide")
pad.baked = False
if pad.N[:, 2].sum() < 0:
    pad.flip()
shoes += both(pad.rig("leg1", count=8))
on = tree([shoes[0]])
for z, tip, w in ((.335, .0, .016), (.270, .01, .016), (.205, .02, .016)):
    f = path(FOOT_LINE, [float(np.interp(-z, -path(FOOT_LINE, np.linspace(0, 1, 200))[0][:, 2], np.linspace(0, 1, 200)))])
    c = f[0][0]
    t = np.linspace(0, 2 * np.pi, 25)
    L = np.stack([c[0] + .075 * np.sin(t), c[1] + .085 * np.cos(t), z + tip * np.cos(t)], 1)
    shoes += both(strap(f"shoe strap {z}", L, w, .0035, on, "hide", 4, True, step=.02, lift=.001).rig("leg1", count=10))
for y, w in ((.020, .014), (.062, .013)):
    t = np.linspace(-1.75, 1.75, 17)
    L = np.stack([.170 + .06 * np.sin(t), y - .02 * np.abs(np.sin(t)), .035 + .065 * np.cos(t)], 1)
    s = strap(f"foot strap {y}", L, w, .0035, on, "hide", 4, step=.012, lift=.001).rig("leg1", count=10)
    p, n = on_surface(tree([s]), (.182, y + .01, .12), .001)
    shoes += both(s, fixed(stud(p, n, .0075, .0035, "brass", 8), "leg1", 8))
for ids, closed in loops(shoes[0]):
    q = shoes[0].P[ids]
    if q[:, 2].mean() > .3:
        c = q.mean(0)
        w = (q - c) / np.linalg.norm(q - c, axis=1, keepdims=True)
        shoes += both(fringe(q - [0, 0, .004], w * .55 + [0, 0, -.9], shoes[0].W[ids], long=.030, gap=.0085, wide=.0048, seed=90))

items = {"ce_seeress_crown": crown + near, "ce_seeress_dress": body, "ce_seeress_beads": worn, "ce_seeress_wraps": arms, "ce_seeress_boots": shoes}
finish("seeress", items, quick=QUICK, swap={"ce_seeress_crown": (near, light)})
