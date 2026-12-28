"""Gomli's armour: surcoat over mail, bracers and gloves, boots, and a plain travelling cape."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import *  # noqa: E402,F401,F403
from shapes import LEGS, SKIN  # noqa: E402

QUICK = "quick" in sys.argv
region("mail", .2208, .2208, 1.35)
region("suede", .16, .16, .8)
region("trim", .10, .10, .9)
region("gold", .06, .06, 1.2)
region("lining", .16, .16, .6)

# ---------- armour ----------

body = []
baggy = lambda z: curve(z, [.335, .37, .41, .455, .51, .60, .70, .85, .925], [.010, .012, .018, .040, .046, .034, .022, .016, .014])
legs = trousers(baggy, top=.86, folds=lambda P, a: .006 * smooth(.62, .42, P[..., 2]) * np.sin(a * 6 + 20 * P[..., 2]) + .003 * np.sin(a * 3 + 30 * P[..., 2]))
body += legs

rows = np.concatenate([np.linspace(1.84, 1.36, 9), np.linspace(1.29, .975, 9)])
coat, axis = torso(rows, curve(rows, [.98, 1.1, 1.3, 1.6, 1.84], [.020, .021, .021, .020, .018]), 61)
P, _ = coat, axis
upper = sheet("surcoat", coat, axis, weight=1.15, wrap=1)
upper.rig("torso", count=12)
f = np.minimum(armhole(upper.P, .178, .082), neckline(upper.P, 1.405, 1.50, 1.495, .035))
upper = clip(upper, f)
body += [upper] + edge(upper, .006, False) + piping(upper, .0042, "trim", .0, lambda q: q[:, 2].min() > 1.05)

# Mail shows at the neck and on the arms.
rows = np.linspace(1.92, 1.50, 7)
m, o = torso(rows, np.full(7, .009), 41)
collar = tiled("mail collar", m, o, "mail", "torso")
collar = clip(collar, neckline(collar.P, 1.475, 1.515, 1.518))
body += [repeat(collar)] + piping(collar, .004, "trim", 0, lambda q: q[:, 2].min() > 1.42)
m, o = arm_part("sleeve", .100, .468, lambda x: curve(x, [.100, .135, .20, .30, .42, .468], [.007, .010, .011, .013, .014, .012]), 14, 17)
sleeve = tiled("mail sleeve", m, o, "mail", "arm1")
s = repeat(sleeve)
hem = edge(sleeve, .004, False)[0]
hem.UV = swatch_uv("trim", hem.P[:, 0], hem.P[:, 1])
hem.region = "trim"
body += [s, mirror(s), hem, mirror(hem)]

# Patterned plates over the upper arms.
m, o = arm_part("plate", .165, .335, lambda x: curve(x, [.165, .22, .29, .335], [.022, .024, .029, .037]), 9, 19)
plates = sheet("armplate", m, o, weight=1.5)
plates.rig("arm1", count=12, soft=.02)
a = np.repeat(np.linspace(-np.pi, np.pi, 19)[None], 9, 0).ravel()
plates = clip(plates, 2.15 - np.abs(a + .12))
rim = edge(plates, .004, True, "lining")
cord = piping(plates, .0038, "trim", .001)
for p in [plates] + rim + cord:
    body += [p, mirror(p)]

# Skirts: one sheet of cloth is dropped over the legs, then cut into the coat and the mail under it.
drop, _ = skirt(1.035, .425, cols=69, rows=22, waist=.004, solids=[solid(legs)], frames=20 if QUICK else 55, flare=.125, folds=8, bend=5, ripple=.026, open_front=.0)
drop = clear(drop, .012, LEGS)
drop[1:-1] = blur(drop, 1)[1:-1]
low = np.full(drop.shape, 0.0) + [0, .0, 0]
low[..., 2] = drop[..., 2]
along = np.concatenate([np.zeros((22, 1)), np.cumsum(np.linalg.norm(np.diff(drop, axis=1), axis=2), 1)], 1)
side = np.minimum(along, along[:, -1:] - along)
down = np.concatenate([np.zeros((1, 69)), np.cumsum(np.linalg.norm(np.diff(drop, axis=0), axis=2), 0)], 0)
gapes = curve(down, [0, .10, .57], [.004, .014, .150])
hips = lambda q: skirt_weights(q)
under = tiled("mail skirt", drop, low, "mail", hips)
flat = lambda A: A.ravel()
under = clip(under, np.minimum(flat(side) - curve(flat(down), [0, .18, .57], [0, .004, .070]), np.maximum(flat(down) - .485, .21 - flat(side))))
body += [repeat(under)] + [edge(under, .003, False)[0].copy(name="mail hem")]
body[-1].UV, body[-1].region = swatch_uv("trim", body[-1].P[:, 0], body[-1].P[:, 1]), "trim"
over = sheet("skirt", drop, low, weight=1.0, side=side)
over.P = over.P + over.N * (.016 * smooth(0, .03, flat(down)))[:, None]
over.rig(hips)
over = clip(over, np.minimum(flat(side) - flat(gapes), .535 - flat(down)))
over.shade()
body += [over] + edge(over, .005, False) + [clip(q, (side - curve(down, [0, .18, .57], [0, .004, .070]))[np.ix_(*q.grid)].ravel()) for q in [inside(drop, .004, "lining", hips, every=(2, 1))]] + piping(over, .0032, "trim", 0, lambda q: q[:, 2].min() < .6)

# Tooled straps cross the chest and the belt holds everything in.
hit = tree([upper])
strapped = []
for s in (1, -1):
    line = [(s * .098, .02, 1.500), (s * .112, .10, 1.42), (s * .108, .17, 1.31), (s * .080, .17, 1.18), (s * .045, .165, 1.06)]
    q = strap(f"baldric{s}", line, .056, .005, hit, "baldric", lift=.001, weight=1.4)
    q.rig("torso", count=12)
    strapped.append(q)
    line = [(s * .098, .02, 1.500), (s * .105, -.05, 1.48), (s * .10, -.13, 1.38), (s * .075, -.14, 1.22), (s * .045, -.13, 1.06)]
    q = strap(f"back strap{s}", line, .050, .005, hit, "baldric", lift=.001)
    q.rig("torso", count=12)
    strapped.append(q)
body += strapped
hit = tree([upper, over] + strapped)
line = waist_line(lambda a: 1.035 - .012 * np.cos(a), .02)
belt = strap("belt", line, .066, .007, hit, closed=True, lift=.0, weight=1.4, step=.03)
belt.rig("torso", count=14)
body.append(belt)
front = belt.P[np.argmax(belt.P[:, 1] - 10 * np.abs(belt.P[:, 0]))]
wide = np.array([(-.052, -.020), (-.040, -.036), (.040, -.036), (.052, -.020), (.052, .020), (.040, .036), (-.040, .036), (-.052, .020)])
face = plate("buckle", np.concatenate([wide, wide[:1]])[::-1], np.array([0, front[1] + .001, 1.023]), (0, 1, .02), (0, 0, 1.0), .010, bevel=.003, bend=lambda q: -.9 * q[:, 0] ** 2 * 3, weight=2.6)
face.rig(lambda q: np.repeat(follow(np.array([[0, .13, 1.023]]), "torso", 20), len(q), 0))
body.append(face)
for x in (-.082, .082):
    q = np.array([x, .12, 1.024])
    _, n, _ = nearest(tree([belt]), q[None])
    p0 = nearest(tree([belt]), q[None])[0][0]
    body.append(stud(p0, n[0], .0085, .005, "gold", 8).rig("torso", count=14))

# ---------- arms ----------

arms = []
m, o = arm_part("bracer", .430, .640, lambda x: curve(x, [.43, .47, .55, .62, .64], [.027, .020, .012, .009, .011]), 12, 19)
bracer = sheet("bracer", m, o, weight=1.6, wrap=1).rig("arm1", count=12, soft=.015)
rim = edge(bracer, .005, True, "suede") + piping(bracer, .0040, "suede", .0)
mit = glove()
for p in [bracer] + rim + [mit] + edge(mit, .002, True, "suede"):
    arms += [p, mirror(p)]
hit = tree([bracer])
for x in (.470, .605):
    c, d, _ = path(ARM_LINE, [float(arm_at(x))])
    t = np.linspace(0, 2 * np.pi, 25)
    a = np.cross(d[0], [0, 1, 0]); a /= np.linalg.norm(a)
    b = np.cross(d[0], a)
    r = strap(f"bracer strap {x}", c[0] + .06 * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b), .017, .003, hit, "thong", 4, True, step=.018)
    r.rig("arm1", count=12, soft=.015)
    arms += [r, mirror(r)]

# ---------- boots ----------

feet = boots(lambda k: curve(k, [0, .2, .35, .5, .7, 1], [.016, .015, .016, .013, .010, .008]), .375, 24, 19, weight=1.3)
boot = feet[0]
m, o = leg_part(.410, .285, lambda z: curve(z, [.285, .30, .36, .410], [.034, .036, .032, .027]), 6, 19)
m[:, :, 2] += .006 * np.sin(np.linspace(-np.pi, np.pi, 19) * 2 + 1)[None] * np.linspace(0, 1, 6)[:, None]
fold = sheet("cuff", m, o, weight=1.1, wrap=1).rig("leg1", count=8)
for p in [fold] + edge(fold, .006, True, "suede"):
    feet += [p, mirror(p)]
hit = tree([boot])
for z, y in ((.150, -.02), (.118, .0)):
    t = np.linspace(0, 2 * np.pi, 25)
    r = strap(f"boot strap {z}", np.stack([.162 + .065 * np.sin(t), -.045 + .075 * np.cos(t), z + .022 * np.cos(t)], 1), .014, .003, hit, "thong2", 4, True)
    r.rig("leg1", count=8)
    feet += [r, mirror(r)]

# ---------- cape ----------

neck = [(-.085, .140, 1.405), (-.112, .095, 1.452), (-.135, .015, 1.492), (-.115, -.065, 1.505), (-.055, -.112, 1.492), (0, -.122, 1.486), (.055, -.112, 1.492), (.115, -.065, 1.505), (.135, .015, 1.492), (.112, .095, 1.452), (.085, .140, 1.405)]
edges = [(.085, .140, 1.405), (.175, .105, 1.430), (.228, .010, 1.440), (.255, -.095, 1.36), (.285, -.150, 1.18), (.330, -.200, .90), (.365, -.220, .62), (.390, -.220, .37)]
spine = [(0, -.122, 1.486), (0, -.165, 1.43), (0, -.185, 1.30), (0, -.200, 1.10), (0, -.255, .85), (0, -.300, .60), (0, -.320, .34)]
start, top = cape_sheet(neck, edges, spine, ripple=.036, folds=7)
fall = hang(start, frames=25 if QUICK else 50, bend=2.5, extra=[solid([over, upper])], tidy=.26, mid=.18)
mid = np.repeat(fall.mean(1, keepdims=True) * [0, 0, 1] + [0, .1, 0], 49, 1)
cape = sheet("cape", fall, mid, weight=.62)
if (cape.N[cape.P[:, 2] < .9] @ [0, 1.0, 0]).sum() > 0:
    cape.flip()
cape.rig(cape_weights)
cape.C = smooth(1.30, .40, cape.P[:, 2]) * .9
roll = tube("cape collar", top, .021, "capewool", 9, W=follow(top, "torso", 14, .03), flat=.75) if not region("capewool", .16, .16, .7) else None
worn = [cape] + edge(cape, .004, True, "capewool") + [roll]
on = tree([upper] + strapped)
spots = []
for s in (1, -1):
    p, n, _ = nearest(on, np.array([[s * .082, .16, 1.405]]))
    p, n = p[0] + n[0] * .016, n[0]
    spots.append(p)
    ring = [(np.cos(t) * .023, np.sin(t) * .023) for t in np.linspace(0, 2 * np.pi, 17)]
    worn.append(plate("clasp" if s == 1 else "clasp left", ring, p, n, (0, 0, 1.0), .006, "clasp", .003, weight=2.4).rig(lambda q: np.repeat(follow(p[None], "torso", 14, .03), len(q), 0)))
t = np.linspace(0, 1, 17)[:, None]
chain = spots[0] * (1 - t) + spots[1] * t - [0, 0, .030] * (1 - (2 * t - 1) ** 2)
q, n, _ = nearest(on, chain)
chain = q + n * .010
worn.append(tube("cape cord", chain, .0042, "gold", 6, W=follow(chain, "torso", 14, .03)))

finish("gomli", {"ce_gomli_armour": body, "ce_gomli_bracers": arms, "ce_gomli_boots": feet, "ce_gomli_cape": worn}, quick=QUICK)
