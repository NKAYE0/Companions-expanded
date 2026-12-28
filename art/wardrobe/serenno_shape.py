"""Count Serenno's black tunic and his long brown cloak."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import *  # noqa: E402,F401,F403
from shapes import LEGS  # noqa: E402

QUICK = "quick" in sys.argv
region("silver", .06, .06, 1.2)
region("lining", .20, .20, .8)
region("black", .16, .16, .8)

body = []
loose = lambda z: curve(z, [.335, .38, .43, .50, .60, .72, .86], [.006, .007, .013, .032, .034, .026, .018])
legs = trousers(loose, top=.86, folds=lambda P, a: .006 * smooth(.35, .5, P[..., 2]) * np.sin(a * 5 + 3) + .004 * np.sin(a * 2 + 35 * P[..., 2]) * smooth(.62, .45, P[..., 2]), weight=.8)
body += legs

m, o = arm_part("sleeve", .130, .652, lambda x: curve(x, [.13, .20, .30, .42, .55, .652], [.012, .014, .018, .022, .024, .024]), 32, 19)
m = ribs(m, o, lambda t, a: .0026 * smooth(.05, .3, t) * np.sin(t * 60 + 1.6 * np.sin(a + 1)) * (.55 + .45 * np.cos(a)) + .002 * np.sin(t * 23 + 2 * a))
sleeve = sheet("sleeve", m, o, weight=1.0, wrap=1).rig("arm1")
body += both([sleeve] + edge(sleeve, .003, False))
# The lining sits right behind the last part of the sleeve, so the open cuff is never see-through.
r = 13
n = sleeve.N.reshape(32, 19, 3)[-r:]
m = sleeve.P.reshape(32, 19, 3)[-r:] - n * .003
q = Part("sleeve in", m.reshape(-1, 3), triangles(r, 19), swatch_uv("black", m[..., 0].ravel(), m[..., 1].ravel()), "black")
if (q.N * n.reshape(-1, 3)).sum() > 0:
    q.flip()
q.baked = False
q.W = sleeve.W.reshape(32, 19, -1)[-r:].reshape(r * 19, -1).copy()
body += both(q)

rows = np.concatenate([np.linspace(1.93, 1.36, 11), np.linspace(1.29, .985, 11)])
coat, axis = torso(rows, curve(rows, [.98, 1.1, 1.3, 1.6, 1.93], [.016, .018, .017, .014, .010]), 57)
k = smooth(1.30, 1.0, coat[..., 2])
coat += (coat - axis) / np.linalg.norm(coat - axis, axis=2, keepdims=True) * (.004 * k * np.sin(coat[..., 2] * 90 + 3 * np.sin(np.arctan2(coat[..., 0], coat[..., 1]) * 2)))[..., None]
upper = sheet("tunic", coat, axis, weight=1.25, wrap=1).rig("torso", count=12)
upper = clip(upper, np.minimum(armhole(upper.P, .188, .086), neckline(upper.P, 1.500, 1.540, 1.545)))
body += [upper]
m, o = stand_collar(1.462, 1.578, lambda k: .012 + .024 * (1 - k) ** 2, dip=.030, rows=7)
neck = sheet("collar", m, o, weight=1.3, wrap=1).rig(lambda P: follow(P, "torso", 14, .03) * smooth(1.60, 1.48, P[:, 2])[:, None] + np.eye(28)[12] * (1 - smooth(1.60, 1.48, P[:, 2]))[:, None])
rim = edge(neck, .004, True, "black")
body += [neck] + rim

# The short skirt of the tunic closes over itself at the front.
drop, _ = skirt(1.045, .690, cols=61, rows=14, waist=.002, solids=[solid(legs)], frames=20 if QUICK else 45, flare=.050, folds=8, bend=4, ripple=.020)
drop = clear(drop, .012, LEGS)
low = drop * [0, 0, 1]
along = np.concatenate([np.zeros((14, 1)), np.cumsum(np.linalg.norm(np.diff(drop, axis=1), axis=2), 1)], 1)
side = np.minimum(along, along[:, -1:] - along)
down = np.concatenate([np.zeros((1, 61)), np.cumsum(np.linalg.norm(np.diff(drop, axis=0), axis=2), 0)], 0)
over = sheet("skirt", drop, low, weight=1.1)
over.P = over.P + over.N * (.012 * smooth(0, .03, down.ravel()))[:, None]
over.rig(skirt_weights)
slit = curve(down, [0, .16, .36], [.0, .001, .030])
over = clip(over, (side - slit).ravel())
over.shade()
back = inside(drop, .0, "black", skirt_weights, every=(2, 1))
back = clip(back, (side - slit)[np.ix_(*back.grid)].ravel())
body += [over, back] + edge(over, .006, False)

line = waist_line(lambda a: 1.028 - .008 * np.cos(a), .02)
belt = strap("belt", line, .058, .006, tree([upper, over]), closed=True, weight=1.4, step=.03, lift=.003)
body.append(belt.rig("torso", count=14))
at, n = on_surface(tree([belt]), (0, .2, 1.020), .003)
box = np.array([(-.044, -.030), (-.036, -.034), (.036, -.034), (.044, -.030), (.044, .030), (.036, .034), (-.036, .034), (-.044, .030), (-.044, -.030)])
body.append(fixed(plate("buckle", box, at, (0, 1.0, 0), (0, 0, 1.0), .010, bevel=.003, bend=lambda q: -2.2 * q[:, 0] ** 2, weight=2.2)))

# ---------- cloak ----------

neckpts = [(-.082, .148, 1.420), (-.108, .098, 1.462), (-.122, .020, 1.512), (-.104, -.060, 1.528), (-.055, -.102, 1.522), (0, -.114, 1.518), (.055, -.102, 1.522), (.104, -.060, 1.528), (.122, .020, 1.512), (.108, .098, 1.462), (.082, .148, 1.420)]
edges = [(.082, .148, 1.420), (.155, .130, 1.425), (.232, .062, 1.425), (.268, -.045, 1.345), (.285, -.130, 1.12), (.318, -.185, .80), (.340, -.205, .48), (.355, -.210, .15)]
spine = [(0, -.114, 1.518), (0, -.165, 1.44), (0, -.190, 1.30), (0, -.205, 1.10), (0, -.240, .82), (0, -.268, .48), (0, -.282, .13)]
start, top = cape_sheet(neckpts, edges, spine, rows=32, cols=57, ripple=.024, folds=9, gap=.036)
fall = hang(start, frames=25 if QUICK else 50, bend=2.0, extra=[solid([over, upper])], tidy=.10)
# Below the hips the edges are gathered in, so the sword at the side hangs next to the cloak and not through it.
room = curve(fall[..., 2], [.13, .30, .50, .85, 1.05], [.285, .278, .258, .226, .240])
wide = np.maximum(np.abs(fall[..., 0]).max(1, keepdims=True), 1e-6)
fall[..., 0] *= 1 - (1 - np.minimum(room / wide, 1)) * smooth(1.12, .88, fall[..., 2])
free = smooth(1.40, 1.28, fall[..., 2])[..., None]
fall = fall * (1 - free) + off_cape_body(fall, .008) * free
mid = np.repeat(fall.mean(1, keepdims=True) * [0, 0, 1] + [0, .1, 0], 57, 1)
cloak = sheet("cloak", fall, mid, weight=.72)
if (cloak.N[cloak.P[:, 2] < .9] @ [0, 1.0, 0]).sum() > 0:
    cloak.flip()
cloak.rig(cape_weights)
# The shoulders of the cloak sink with the arms, so the sleeves stay under it.
k = (.65 * smooth(.13, .24, np.abs(cloak.P[:, 0])) * smooth(1.20, 1.36, cloak.P[:, 2]))[:, None]
cloak.W = cloak.W * (1 - k) + follow(cloak.P, "all", 14, .03) * k
cloak.C = smooth(1.28, .42, cloak.P[:, 2]) * .95
inner = cloak.copy(name="cloak inside", region="cloak inside", baked=True)
far = np.abs(np.linspace(-1, 1, cloak.grid[1]))[None] + 0 * cloak.P[:, 0].reshape(cloak.grid)
inner.P = cloak.P - cloak.N * (.005 - .002 * smooth(.6, .85, far).reshape(-1, 1))
inner.flip()
region("cloak inside", REGIONS["cloak"]["size"][0], REGIONS["cloak"]["size"][1], .42, **REGIONS["cloak"]["fields"])
worn = [cloak, inner] + edge(cloak, .005, False)
lift = np.stack([np.sign(top[:, 0]) * .004 * smooth(0, .05, np.abs(top[:, 0])), 0 * top[:, 0] - .004 * smooth(.02, -.06, top[:, 1]), .050 * smooth(.150, .02, top[:, 1]) + .002], 1)
away = np.stack([top[:, 0], top[:, 1] - .02, 0 * top[:, 0]], 1)
away /= np.linalg.norm(away, axis=1, keepdims=True)
stand = np.stack([top + lift, top + lift * .5 + away * .003, top + away * .004 - [0, 0, .012]])
s = sheet("cloak collar", stand, np.repeat((top * [0, 0, 1] + [0, .02, 0])[None], 3, 0), weight=1.2).rig("torso", count=14, soft=.03)
worn += [s] + edge(s, .005, True, "lining")
hit = tree([upper, neck])
spots = []
for s in (1, -1):
    p, n = on_surface(hit, (s * .080, .17, 1.408), .022)
    spots.append(p)
    worn.append(fixed(round_badge("clasp" if s == 1 else "clasp left", p, n, .025, .008, "clasp")))
L = [spots[0] - [.022, 0, 0], (spots[0] + spots[1]) / 2 - [0, -.004, .018], spots[1] + [.022, 0, 0]]
worn.append(fixed(chain("chain", L, 11, .0062, .0014, "silver", hit, .007)))

finish("serenno", {"ce_serenno_tunic": body, "ce_serenno_cloak": worn}, quick=QUICK)
