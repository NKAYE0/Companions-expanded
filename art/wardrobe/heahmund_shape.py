"""Bishop Heahmund's black leather armour with its forearm guards and gloves."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import *  # noqa: E402,F401,F403
from shapes import LEGS  # noqa: E402

QUICK = "quick" in sys.argv
region("trim", .10, .10, .9)
region("steel", .06, .06, 1.0)
region("brass", .06, .06, 1.2)
region("cloth", .20, .20, .8)
region("wood", .08, .08, 1.2)

body = []
legs = trousers(lambda z: curve(z, [.335, .42, .55, .70, .86], [.009, .013, .016, .016, .014]), top=.86, folds=lambda P, a: .003 * np.sin(a * 3 + 40 * P[..., 2]), weight=.55)
body += legs

# Sleeves of plain cloth, creased at the elbow.
m, o = arm_part("sleeve", .135, .640, lambda x: curve(x, [.135, .25, .40, .48, .60, .64], [.010, .011, .015, .014, .008, .006]), 30, 17)
m = ribs(m, o, lambda t, a: .0035 * smooth(.35, .52, t) * smooth(.75, .60, t) * np.sin(t * 95 + 1.2 * np.sin(a)) * (.6 + .4 * np.cos(a * 2)))
sleeve = sheet("sleeve", m, o, weight=.8, wrap=1).rig("arm1")
body += both(sleeve)

# Breast and back.
rows = np.concatenate([np.linspace(1.84, 1.36, 9), np.linspace(1.29, 1.035, 8)])
coat, axis = torso(rows, curve(rows, [1.03, 1.1, 1.3, 1.6, 1.84], [.021, .020, .021, .019, .017]), 61)
chest = sheet("chest", coat, axis, weight=1.5, wrap=1)
chest.rig("torso", count=12)
chest = clip(chest, np.minimum(armhole(chest.P, .180, .084), neckline(chest.P, 1.44, 1.51, 1.51)))
body += [chest] + edge(chest, .008, True, "cloth") + piping(chest, .0058, "trim", .0, lambda q: q[:, 2].min() > 1.10) + piping(chest, .0045, "trim", .0, lambda q: q[:, 2].max() < 1.10)

# The heavy collar.
rows = np.linspace(1.95, 1.47, 9)
m, o = torso(rows, curve(rows, [1.47, 1.55, 1.75, 1.95], [.028, .029, .026, .020]), 45)
low = lambda a: curve(np.abs(a), [0, .6, 1.5, 2.4, np.pi], [1.405, 1.425, 1.488, 1.455, 1.450])
g = sheet("collar", m, o, weight=1.9, wrap=1)
g.rig("torso", count=12)
a = np.arctan2(g.P[:, 0], g.P[:, 1] + .01)
g = clip(g, np.minimum(g.P[:, 2] - low(a), neckline(g.P, 1.478, 1.522, 1.528)))
body += [g] + edge(g, .008, False) + piping(g, .0042, "trim")

# Leather segments down the upper arm. Each one sits over the next.
for i, (x0, x1, g0, g1) in enumerate(((.168, .262, .021, .027), (.250, .300, .021, .026), (.288, .338, .020, .025))):
    m, o = arm_part("segment", x0, x1, lambda x: g0 + (g1 - g0) * (x - x0) / (x1 - x0), 7 if i == 0 else 4, 19)
    p = sheet(f"segment{i}", m, o, weight=1.35, wrap=1).rig("arm1", count=12, soft=.02)
    body += both([p] + edge(p, .004, False))

# Shoulder straps with small buckles.
hit = tree([chest])
for s in (1, -1):
    for x in (.160,):
        L = [(s * x, .085, 1.40), (s * x, .035, 1.49), (s * x, -.03, 1.51), (s * x, -.09, 1.46), (s * x, -.115, 1.40)]
        q = strap("shoulder strap", L, .028, .004, hit, "shoulder strap", 4, lift=.001, weight=1.2)
        body.append(q.rig("torso", count=12))
        at, n = on_surface(tree([q]), (s * x, .062, 1.455))
        body.append(fixed(buckle(at, n, (0, -1, 1.0), .038, .028, .0026, "steel")))

# The long skirt.
drop, _ = skirt(1.045, .395, cols=69, rows=22, waist=.004, solids=[solid(legs)], frames=20 if QUICK else 50, flare=.120, folds=7, bend=9, ripple=.022)
drop = clear(drop, .012, LEGS)
drop[1:-1] = blur(drop, 1)[1:-1]
low = drop * [0, 0, 1]
along = np.concatenate([np.zeros((22, 1)), np.cumsum(np.linalg.norm(np.diff(drop, axis=1), axis=2), 1)], 1)
side = np.minimum(along, along[:, -1:] - along)
down = np.concatenate([np.zeros((1, 69)), np.cumsum(np.linalg.norm(np.diff(drop, axis=0), axis=2), 0)], 0)
over = sheet("skirt", drop, low, weight=1.15, side=side, along=along)
over.P = over.P + over.N * (.010 * smooth(0, .03, down.ravel()))[:, None]
over.rig(skirt_weights)
over = clip(over, side.ravel() - curve(down.ravel(), [0, .1, .6], [.002, .006, .045]))
over.shade()
back = inside(drop, .0, "cloth", skirt_weights, every=(2, 1))
back = clip(back, (side - curve(down, [0, .1, .6], [.002, .006, .045]))[np.ix_(*back.grid)].ravel())
body += [over, back] + edge(over, .008, False) + piping(over, .0035, "trim", 0, lambda q: q[:, 2].min() < .7)

# Wide belt of pressed hexagons.
line = waist_line(lambda a: 1.006 - .008 * np.cos(a), .02)
belt = strap("belt", line, .092, .006, tree([chest, over]), closed=True, weight=1.5, step=.03, cols=6, lift=.004)
body.append(belt.rig("torso", count=14))
for w in (.050, -.050):
    r = np.concatenate([belt.P.reshape(*belt.grid, 3)[2 if w > 0 else -3]])
    body.append(tube("belt trim", r, .0042, "trim", 4, True, W=follow(r, "torso", 14)))

# Baldric, buckle, and the wooden cross.
hit = tree([chest, belt, g])
L = [(.060, -.135, 1.36), (.112, -.09, 1.49), (.122, -.01, 1.515), (.112, .075, 1.45), (.075, .15, 1.36), (.010, .175, 1.25), (-.070, .165, 1.14), (-.135, .115, 1.06), (-.165, .02, 1.02), (-.145, -.08, 1.05), (-.06, -.14, 1.18), (.060, -.135, 1.36)]
sling = strap("baldric", L, .036, .0045, hit, weight=1.3, lift=.001, closed=True)
body.append(sling.rig("torso", count=14))
at, n = on_surface(tree([sling]), (.032, .19, 1.285))
body.append(fixed(buckle(at, n, (.62, 0, .78), .054, .046, .0040, "brass")))
at, n = on_surface(tree([sling]), (-.022, .19, 1.205))
x, y, _ = frame(n, (.62, 0, .78))
hoop_line = np.array([at + x * (k * .021) + n * h for k, h in ((-1, -.002), (-1, .003), (0, .004), (1, .003), (1, -.002))])
body.append(fixed(tube("keeper", hoop_line, .004, "trim", 5, flat=.5, normal=n)))

hit = tree([chest, g, sling])
cross_at, n = on_surface(hit, (.006, .20, 1.185), .007)
w = .0058
o = [(-w, -.052), (w, -.052), (w, .012), (.028, .012), (.028, .012 + 2 * w), (w, .012 + 2 * w), (w, .044), (-w, .044), (-w, .012 + 2 * w), (-.028, .012 + 2 * w), (-.028, .012), (-w, .012)]
x, y, f = frame((0, 1, .02), (0, 0, 1.0))
o = np.array(o)


def bar(cx, cy, hx, hy, deep):
    c = np.array([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy)]) + [cx, cy]
    return plate("cross", c, cross_at, f, y, deep, "wood", .0012)


body.append(fixed(join("cross", [bar(0, -.004, w, .048, .008), bar(0, .018, .028, w, .0088)])))
for s in (1, -1):
    L = [cross_at + y * .044 + f * .004]
    for p in ((s * .012, .19, 1.30), (s * .035, .16, 1.40), (s * .060, .10, 1.475), (s * .070, .03, 1.515), (s * .062, -.03, 1.53)):
        q, m = on_surface(hit, p, .003)
        L.append(q)
    L = path(L, np.linspace(0, 1, 24))[0]
    L[1:] = [on_surface(hit, q, .002)[0] for q in L[1:]]
    body.append(tube("cord", L, .0014, "trim", 4, W=follow(L, "torso", 14)))

# ---------- arms ----------

m, o = arm_part("guard", .435, .652, lambda x: curve(x, [.435, .47, .55, .62, .652], [.026, .021, .015, .012, .014]), 13, 21)
t = np.linspace(-np.pi, np.pi, 21)
_, d, _ = path(ARM_LINE, arm_at(np.linspace(.435, .652, 13)))
m -= d[:, None] * (.022 * np.maximum(np.cos(t), 0)[None] * np.linspace(1, 0, 13)[:, None] ** 2)[..., None]
guard = sheet("guard", m, o, weight=1.6, wrap=1).rig("arm1", count=12, soft=.015)
mit = glove()
arms = both([guard] + edge(guard, .004, True, "cloth") + piping(guard, .0035, "trim") + [mit] + edge(mit, .002, True, "cloth"))
hit = tree([guard])
for x in (.505, .612):
    arms += both(ring_strap(f"guard strap {x}", x, .013, .003, hit, "thong"))

finish("heahmund", {"ce_heahmund_armour": body, "ce_heahmund_bracers": arms}, quick=QUICK)
