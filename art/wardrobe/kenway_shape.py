"""Edward Kenway's hood, shoulder guards, coat and bracers."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import *  # noqa: E402,F401,F403
from cuts import HEAD  # noqa: E402
from shapes import LEGS, SKIN  # noqa: E402

QUICK = "quick" in sys.argv
region("strap", .12, .12, 1.0)
region("steel", .06, .06, 1.0)
region("bone", .06, .06, 1.0)
region("cream", .20, .20, .9)
region("blue", .20, .20, .8)
region("hide", .14, .14, .8)

# ---------- coat ----------

body = []
legs = trousers(lambda z: curve(z, [.335, .38, .43, .49, .58, .70, .86], [.006, .007, .012, .024, .022, .018, .015]), top=.86, folds=lambda P, a: .005 * smooth(.60, .46, P[..., 2]) * np.sin(80 * P[..., 2] + 2 * np.sin(a)) + .003 * np.sin(a * 3 + 20 * P[..., 2]), weight=.8)
body += legs

m, o = arm_part("sleeve", .135, .600, lambda x: curve(x, [.135, .22, .34, .42, .47, .60], [.011, .014, .020, .024, .014, .009]), 28, 19)
m = ribs(m, o, lambda t, a: .0045 * smooth(.12, .4, t) * smooth(.76, .64, t) * np.sin(t * 62 + 2.2 * np.sin(a + .6)) * (.6 + .4 * np.cos(a)) + .002 * np.sin(a * 5 + t * 9))
sleeve = sheet("sleeve", m, o, weight=1.0, wrap=1).rig("arm1")
body += both(sleeve)

rows = np.concatenate([np.linspace(1.86, 1.36, 9), np.linspace(1.29, .985, 10)])
gap = curve(rows, [.98, 1.1, 1.3, 1.6, 1.86], [.013, .014, .013, .012, .010])
m, o = torso(rows, gap, 57)
shirt = sheet("waistcoat", m[:, 14:43], o[:, 14:43], weight=1.3).rig("torso", count=12)
shirt = clip(shirt, np.minimum(armhole(shirt.P, .16, .10), neckline(shirt.P, 1.385, 1.505, 1.52, .055)))
body += [shirt] + edge(shirt, .004, True, "blue") + piping(shirt, .0028, "blue", .0, lambda q: q[:, 2].min() > 1.2)

# The leather vest over it, open down the front.
m2, o = torso(rows, gap + .0085, 57)
vest = sheet("vest", m2, o, weight=1.35, wrap=1).rig("torso", count=12)
x, z = np.abs(vest.P[:, 0]), vest.P[:, 2]
open_front = np.where(vest.P[:, 1] > 0, x - curve(z, [.98, 1.15, 1.30, 1.42, 1.50], [.060, .068, .074, .082, .092]), 1.0)
vest = clip(vest, np.minimum(np.minimum(armhole(vest.P, .186, .084), neckline(vest.P, 1.52, 1.52, 1.515)), open_front))
body += [vest] + edge(vest, .006, True, "hide") + piping(vest, .0036, "hide", 0)

# Blue collar, open at the throat.
m, o = stand_collar(1.462, 1.560, lambda k: .016 + .020 * (1 - k) ** 2 + .010 * k, dip=.020, rows=6)
neck = sheet("collar", m, o, weight=1.3, wrap=1).rig(lambda P: follow(P, "torso", 14, .03) * smooth(1.60, 1.48, P[:, 2])[:, None] + np.eye(28)[12] * (1 - smooth(1.60, 1.48, P[:, 2]))[:, None])
a = np.abs(np.arctan2(neck.P[:, 0], neck.P[:, 1]))
neck = clip(neck, a - .62 - (neck.P[:, 2] - 1.46) * 3.5)
body += [neck] + edge(neck, .005, True, "blue") + piping(neck, .0024, "cream")

# Coat tails.
drop, _ = skirt(1.040, .455, cols=73, rows=20, waist=.006, solids=[solid(legs)], frames=20 if QUICK else 50, flare=.145, folds=8, bend=2.5, ripple=.034)
drop = clear(drop, .014, LEGS)
low = drop * [0, 0, 1]
along = np.concatenate([np.zeros((20, 1)), np.cumsum(np.linalg.norm(np.diff(drop, axis=1), axis=2), 1)], 1)
side = np.minimum(along, along[:, -1:] - along)
down = np.concatenate([np.zeros((1, 73)), np.cumsum(np.linalg.norm(np.diff(drop, axis=0), axis=2), 0)], 0)
S, D = side.ravel(), down.ravel()
tails = sheet("tails", drop, low, weight=1.0, side=side).rig(skirt_weights)
gapes = lambda d: curve(d, [0, .12, .30, .54], [.004, .030, .095, .170])
hem = .535 + .035 * smooth(.45, .12, S) + .010 * np.sin(S * 38)
tails = clip(tails, np.minimum(S - gapes(D), hem - D))
back = inside(drop, .005, "blue", skirt_weights, every=(2, 1))
i = np.ix_(*back.grid)
back = clip(back, np.minimum(side[i].ravel() - gapes(down[i].ravel()), hem.reshape(side.shape)[i].ravel() - down[i].ravel()))
body += [tails, back] + edge(tails, .005, False)
# Shorter panels on top: cream at the front, leather at the sides and back.
for name, f, off, w in (("tabs", np.minimum(np.minimum(S - .004 - .10 * np.maximum(D - .10, 0), .150 - S), .245 - .22 * np.abs(S - .06) - D), .010, 1.2), ("flaps", np.minimum(S - .158, .235 - .02 * np.cos(S * 20) - D), .014, 1.1)):
    p = sheet(name, drop, low, weight=w, side=side)
    p.P = p.P + p.N * (off * smooth(0, .03, D))[:, None]
    p = clip(p.rig(skirt_weights), f)
    p.shade()
    body += [p] + edge(p, .006, True, "cream" if name == "tabs" else "hide")
    if name == "tabs":
        tabs = p
    else:
        flaps = p

# One strap across the chest.
hit = tree([vest, shirt])
L = [(.130, -.05, 1.475), (.138, .03, 1.475), (.120, .115, 1.40), (.060, .17, 1.29), (-.020, .175, 1.18), (-.090, .145, 1.112)]
sling = strap("sling", L, .034, .005, hit, weight=1.3, lift=.002).rig("torso", count=12)
body.append(sling)
L = [(.130, -.05, 1.475), (.115, -.12, 1.38), (.050, -.14, 1.25), (-.054, -.125, 1.115)]
body.append(strap("back sling", L, .034, .005, hit, "sling", lift=.002).rig("torso", count=12))
at, n = on_surface(tree([sling]), (.066, .18, 1.295), .0)
body.append(fixed(buckle(at, n, (.62, 0, .75), .042, .036, .0030, "steel")))

# Belts, sash and buckles.
hit = tree([vest, shirt, sling])
high = strap("high belt", waist_line(lambda a: 1.118 - .006 * np.cos(a), .014), .046, .006, hit, "belt", closed=True, weight=1.4, step=.03, lift=.001).rig("torso", count=14)
body.append(high)
at, n = on_surface(tree([high]), (0, .2, 1.112), .001)
body.append(fixed(buckle(at, (0, 1.0, 0), (0, 0, 1.0), .066, .056, .0040, "steel")))
hit = tree([vest, shirt, tabs, flaps])
ring = waist_line(lambda a: 1.030 + .010 * np.sin(a), .016)[:-1]
ring = np.roll(ring, len(ring) // 2, 0)
sash = strap("sash", np.concatenate([ring, ring[:1]]), .098, .010, hit, closed=True, weight=1.3, step=.022, cols=11, lift=.0)
g = sash.P.reshape(*sash.grid, 3)
n = sash.N.reshape(*sash.grid, 3)
q, t = np.linspace(0, 1, sash.grid[0])[:, None], np.linspace(0, 2 * np.pi, sash.grid[1])[None]
sash.P = (g + n * ((.0055 * np.sin(q * 21 + 2.2 * np.sin(t + .5) + .7 * np.sin(3 * t)) + .003 * np.sin(q * 9 - 2 * t)) * np.sin(np.pi * q) ** .5)[..., None]).reshape(-1, 3)
body.append(sash.shade().rig("torso", count=14))
hit = tree([sash, tabs, flaps, vest])
slim = strap("slim belt", waist_line(lambda a: 1.028 - .016 * np.cos(a) + .012 * np.sin(a), .02), .026, .005, hit, "slim belt", closed=True, step=.03, lift=.005).rig("torso", count=14)
body.append(slim)
at, n = on_surface(tree([slim]), (.055, .2, 1.015), .008)
body.append(fixed(hoop(at, n, .017, .0026, "steel", 5, 16)))
end, _ = on_surface(hit, (-.17, .06, .935))
L = [at, (at + end) / 2 + [0, .05, -.035], end]
hung = strap("hanging strap", L, .018, .003, tree([sash, tabs, flaps]), "slim belt", 4, lift=.007, step=.02)
body.append(hung.rig(lambda P: skirt_weights(P) * smooth(1.02, .96, P[:, 2])[:, None] + follow(P, "torso", 14) * (1 - smooth(1.02, .96, P[:, 2]))[:, None]))

# The loose end of the sash hangs at the back.
hit = tree([flaps, tails, sash])
q, t = np.linspace(0, 1, 18)[:, None], np.linspace(-1, 1, 13)[None]
x = .050 + .045 * q + t * (.030 + .055 * q)
z = 1.045 - .565 * q - .035 * q * t + 0 * x
start = np.stack([x, 0 * x - .08, z], -1)
h = far_hit(hit, start, np.broadcast_to([0, -1.0, 0], start.shape), .5)
h = np.where(np.isfinite(h), h, np.nan)
for i in range(len(h)):
    h[i] = np.where(np.isnan(h[i]), h[i - 1] + .004, h[i])
h = np.maximum(h, blur(h, 4)) + .010 + .012 * q * (1 + np.sin(t * 7 + 1.5 * q))
region("sash tail", .17, .57, 1.0)
tail = sheet("sash tail", np.stack([x, -.08 - h, z], -1), np.stack([x, 0 * x, z], -1), weight=1.0)
tail.shade().rig(skirt_weights)
body += [tail] + edge(tail, .003, True, "sash red") if "sash red" in REGIONS else (region("sash red", .16, .16, .7), [tail] + edge(tail, .003, True, "sash red"))[1]

# ---------- shoulders ----------

worn = []
m, o = arm_part("pad", .142, .234, lambda x: curve(x, [.142, .17, .234], [.043, .043, .045]), 8, 19)
m = ribs(m, o, lambda t, a: .003 * np.sin(np.pi * t))
pad = sheet("pad", m, o, weight=1.7).rig("arm1", count=16, soft=.03)
# The inner edge stays with the chest so it does not dig into the hood when an arm is raised.
k = np.repeat(smooth(-.35, .75, np.linspace(0, 1, 8))[:, None], 19, 1).reshape(-1, 1)
pad.W = pad.W * k + follow(pad.P, "torso", 14, .03) * (1 - k)
a = np.repeat(np.linspace(-np.pi, np.pi, 19)[None], 8, 0).ravel()
t = np.repeat(np.linspace(0, 1, 8)[:, None], 19, 1).ravel()
pad = clip(pad, 1.30 - .45 * smooth(.45, 0, t) ** 2 - np.abs(a))
m, o = arm_part("guard", .196, .412, lambda x: curve(x, [.196, .30, .412], [.030, .032, .036]), 12, 21)
guard = sheet("sleeve guard", m, o, weight=1.4).rig("arm1", count=12, soft=.02)
a = np.repeat(np.linspace(-np.pi, np.pi, 21)[None], 12, 0).ravel()
guard = clip(guard, 1.95 - np.abs(a))
worn += both([pad] + edge(pad, .008, True, "hide") + piping(pad, .0040, "hide"), [guard] + edge(guard, .005, True, "hide") + piping(guard, .0032, "strap"))
under = tree([sleeve])
for x in (.265, .385):
    c, d, _ = path(ARM_LINE, [float(arm_at(x))])
    t = np.linspace(0, 2 * np.pi, 25)
    u = np.cross(d[0], [0, 1.0, 0])
    v = np.cross(d[0], u)
    P = c[0] + .078 * (np.cos(t)[:, None] * u / np.linalg.norm(u) + np.sin(t)[:, None] * v / np.linalg.norm(v))
    r = strap("arm strap", P, .018, .003, under, "strap", 4, True, step=.02, lift=.001)
    worn += both(r.rig("arm1", count=12, soft=.02))
# Bands that hold the guards together across the chest and back.
hit = tree([vest, shirt, sling, neck])
for L in ([(-.165, .055, 1.44), (-.120, .12, 1.405), (0, .18, 1.375), (.120, .12, 1.405), (.165, .055, 1.44)], [(-.165, -.085, 1.43), (-.09, -.15, 1.41), (0, -.16, 1.405), (.09, -.15, 1.41), (.165, -.085, 1.43)]):
    worn.append(strap("band", L, .026, .004, hit, "slim belt", lift=.002).rig("torso", count=14))
hit = tree([vest, worn[-2], sling])
# Skull and spikes on the right side of the chest.
at, n = on_surface(hit, (.104, .16, 1.412), .003)
x, y, n = frame(n)
skull = [tube("skull", at + n * .008 + np.array([y * v for v in (-.004, 0, .006, .014, .020, .023)]), np.array([.0095, .0135, .0155, .0135, .008, .001]), "bone", 9), tube("jaw", at + n * .010 + np.array([y * v for v in (-.016, -.014, -.008, -.003)]), np.array([.002, .0075, .0085, .009]), "bone", 8, flat=.9)]
for s in (1, -1):
    skull.append(stud(at + n * .021 + x * s * .0058 + y * .003, n, .0040, .0012, "dark spot", 6) if "dark spot" in REGIONS else (region("dark spot", .02, .02, .5), stud(at + n * .021 + x * s * .0058 + y * .003, n, .0040, .0012, "dark spot", 6))[1])
for k in range(8):
    g = k * np.pi / 4 + .39
    way = x * np.cos(g) + y * np.sin(g)
    skull.append(tube("spike", np.array([at + n * .005 + way * .008, at + n * .005 + way * .020, at + n * .004 + way * (.040 if k % 2 else .032)]), np.array([.0042, .0032, .0003]), "steel", 5))
W = follow(at[None], "torso", 16, .03)
worn += [p.rig(lambda q: np.repeat(W, len(q), 0)) for p in skull]

# ---------- hood ----------

T = np.array([  # height, middle, half width, front, back, how round the front is
    (1.842, .035, .004, .040, .030, 2.0), (1.839, .035, .030, .080, .004, 1.9), (1.827, .035, .058, .130, -.034, 1.7), (1.804, .036, .078, .170, -.058, 1.45), (1.775, .037, .090, .192, -.074, 1.32), (1.742, .037, .096, .184, -.084, 1.4),
    (1.705, .036, .098, .166, -.089, 1.5), (1.660, .033, .098, .148, -.091, 1.7), (1.615, .028, .097, .133, -.091, 1.9), (1.575, .022, .098, .123, -.095, 2.0), (1.540, .014, .107, .123, -.107, 2.0), (1.508, .008, .126, .134, -.124, 2.0),
    (1.478, .004, .149, .150, -.142, 2.0), (1.448, .004, .170, .167, -.157, 2.0), (1.420, .004, .180, .177, -.167, 2.0)])
t = turn(49)
s = np.abs(np.sin(t))
P = np.zeros((len(T), 49, 3))
for i, (z, c, a, f, b, k) in enumerate(T):
    front = np.clip(1 - s ** k, 0, 1) ** (1 / 1.9)
    P[i] = np.stack([a * np.sin(t), np.where(np.cos(t) > 0, c + (f - c) * front, c + (c - b) * np.cos(t)), z + 0 * t], 1)
k = smooth(1.60, 1.44, P[..., 2])
P[..., 2] += -.030 * k * np.cos(t)[None] ** 2 - .016 * smooth(1.70, 1.78, P[..., 2]) * smooth(.10, .19, P[..., 1])
mid = np.stack([0 * P[..., 0], .02 + 0 * P[..., 0], P[..., 2]], -1)
way = (P - mid) / np.maximum(np.linalg.norm(P - mid, axis=2, keepdims=True), 1e-6)
P += way * (.006 * k * np.sin(t * 7 + 1)[None] + .0045 * smooth(1.66, 1.56, P[..., 2]) * np.sin(P[..., 2] * 150 + 3 * np.cos(t)[None]) * smooth(1.44, 1.50, P[..., 2]))[..., None]
# The opening is marked before the cloth is moved off the chin, so nothing is left floating in front of the face.
opening = lambda P: np.where(P[..., 1] > .03, np.abs(P[..., 0]) - curve(P[..., 2], [1.40, 1.46, 1.52, 1.58, 1.64, 1.69, 1.73, 1.768], [.0, .028, .052, .068, .076, .070, .046, .0]) + 9 * (P[..., 2] > 1.768), 1.0)
face = opening(P)
P[10:] = clear(P[10:], .030, SKIN)
# Room for the ears, evened out so the sides stay smooth and match.
push = clear(P[3:11], .008, HEAD) - P[3:11]
push = np.stack([np.maximum(np.abs(push[..., 0]), blur(np.abs(push[..., 0]), 3, True)) * np.sign(P[3:11, :, 0]), blur(push[..., 1], 3, True), 0 * push[..., 2]], -1)
P[3:11] += (push + push[:, ::-1] * [-1, 1, 1]) / 2
P[9:] = clear(P[9:], .015, tree([vest, sling, neck]))
hood = sheet("hood", P, mid, weight=1.25, wrap=1)
z = hood.P[:, 2]
W = np.zeros((len(z), 28))
up = smooth(1.52, 1.62, z)
W[:, 13] = up
hood.W = W + (1 - up)[:, None] * (follow(hood.P, "torso", 16, .03) * (1 - .45 * smooth(1.46, 1.55, z))[:, None] + np.eye(28)[12] * (.45 * smooth(1.46, 1.55, z))[:, None])
hood = clip(hood, np.minimum(face.ravel(), opening(hood.P)))
x, y, z = hood.P.T
hood = clip(hood, z - np.where(y > -.02, 1.396 + .062 * smooth(.02, .13, np.abs(x)) * smooth(-.02, .05, y), 0))
cover = [hood] + edge(hood, .007, True, "blue") + piping(hood, .0032, "cream")

# ---------- bracers ----------

m, o = arm_part("bracer", .418, .618, lambda x: curve(x, [.418, .45, .53, .60, .618], [.031, .026, .017, .013, .015]), 12, 19)
bracer = sheet("bracer", m, o, weight=1.6, wrap=1).rig("arm1", count=12, soft=.015)
arms = both([bracer] + edge(bracer, .005, True, "hide") + piping(bracer, .0036, "strap"))
hit = tree([bracer])
for x, w in ((.450, .020), (.520, .016), (.585, .022)):
    arms += both(ring_strap(f"bracer strap {x}", x, w, .004, hit, "bracer strap", lift=.001))
m, o = arm_part("frill", .598, .672, .010, 6, 49)
t, a = np.linspace(0, 1, 6)[:, None], np.linspace(-np.pi, np.pi, 49)[None]
d = m - o
r = np.linalg.norm(d, axis=2, keepdims=True)
m = o + d / r * (np.minimum(r[..., 0], .034 + .018 * t) + .010 * t + .0085 * smooth(.1, .9, t) * np.sin(a * 12) + .002)[..., None]
m = clear(m, .004, SKIN)
m[:, -1] = m[:, 0]
frill = sheet("frill", m, o, weight=1.5, wrap=1).rig("arm1", count=10)
arms += both([frill] + edge(frill, .002, True, "cream"))

finish("kenway", {"ce_kenway_hood": cover, "ce_kenway_shoulders": worn, "ce_kenway_coat": body, "ce_kenway_bracers": arms}, quick=QUICK)
