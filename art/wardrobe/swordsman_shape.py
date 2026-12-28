"""The Black Swordsman's armour and his two very different arms."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import *  # noqa: E402,F401,F403
from shapes import LEGS  # noqa: E402

QUICK = "quick" in sys.argv
region("iron", .08, .08, 1.0)
region("steel", .06, .06, 1.0)
region("strap", .12, .12, 1.0)
region("scarf", .22, .22, .9)
region("dark", .16, .16, .7)
left = lambda *parts: [mirror(q) for p in parts for q in (p if isinstance(p, list) else [p])]


def lame(name, P, o, limit=None, thick=.004, bones="arm1", weight=1.3, rim=True, off=0.0, corner=0.0):
    """One overlapping plate with a rolled lower edge."""
    p = sheet(name, P, o, weight=weight).rig(bones, count=12, soft=.02)
    if limit:
        a = np.repeat(np.linspace(-np.pi, np.pi, P.shape[1])[None], len(P), 0).ravel()
        # Rounded corners, so nothing sharp digs into the cloth beside it.
        t = np.repeat(np.linspace(0, 1, P.shape[0])[:, None], P.shape[1], 1).ravel()
        p = clip(p, limit - corner * smooth(.45, 0, t) ** 2 - np.abs(a - off))
    return [p] + edge(p, thick, True, "dark") + (piping(p, .0022, "iron", .0005, step=.03) if rim else [])


body = []
# Close-fitting black leather, front and back.
rows = np.concatenate([np.linspace(1.86, 1.36, 9), np.linspace(1.29, .845, 15)])
coat, axis = torso(rows, curve(rows, [.845, 1.0, 1.15, 1.3, 1.6, 1.86], [.013, .013, .012, .012, .011, .010]), 61, soft=1)
chest = sheet("chest", coat, axis, weight=1.25, wrap=1).rig("torso", count=8)
# Round the armholes the leather stretches with the skin, so none shows when an arm is raised.
near = smooth(.110, .045, armhole(chest.P, .196, .080))[:, None]
chest.W = chest.W * (1 - near) + follow(chest.P, "all", 4, .004) * near
chest = clip(chest, np.minimum(armhole(chest.P, .216, .066), neckline(chest.P, 1.46, 1.51, 1.51)))
body += [chest] + edge(chest, .004, True, "dark") + piping(chest, .0034, "dark", 0, lambda q: q[:, 2].min() > 1.1)

# Short sleeves under the shoulder plates cover the armpits when an arm is raised.
m, o = arm_part("cap", .135, .272, lambda x: curve(x, [.135, .20, .272], [.011, .012, .008]), 9, 21)
cap = sheet("cap", m, o, weight=1.0, wrap=1).rig("arm1")
body += both([cap] + edge(cap, .003, True, "dark") + piping(cap, .0026, "dark"))

legs = trousers(lambda z: curve(z, [.335, .42, .55, .70, .90, .93], [.008, .011, .013, .012, .010, .009]), top=.93, folds=lambda P, a: .0025 * np.sin(a * 2 + 46 * P[..., 2]) * smooth(.50, .60, P[..., 2]), weight=.8)
body += legs

# Plates on the thighs, knees and shins.
for i, (z0, z1, g0, g1, lim) in enumerate(((.800, .560, .018, .022, 1.75), (.585, .475, .030, .031, 1.55), (.492, .438, .027, .031, 1.6), (.450, .398, .025, .030, 1.65), (.410, .352, .023, .028, 1.7))):
    m, o = leg_part(z0, z1, lambda z: g0 + (g1 - g0) * (z0 - z) / (z0 - z1), 9 if i == 0 else 6 if i == 1 else 4, 19)
    a = np.linspace(-np.pi, np.pi, 19)[None]
    t = np.linspace(0, 1, len(m))[:, None]
    # A ridge down the middle, and a point on the knee.
    m = ribs(m, o, lambda t, a: (.006 if i == 0 else .008) * np.maximum(0, 1 - np.abs(a) / .9) + (.014 * np.exp(-(a / .55) ** 2) * np.sin(np.pi * t) if i == 1 else 0))
    if i == 0:
        m[..., 2] += .055 * smooth(.2, 1.6, a) * (1 - t) - .02 * smooth(-.4, -1.6, a) * (1 - t)
    body += both(lame(f"greave{i}", m, o, lim, bones="leg1", weight=1.2, off=.25 if i == 0 else .1))
on = tree(legs[:1])
for z in (.735, .625, .455):
    t = np.linspace(0, 2 * np.pi, 25)
    c = path(LEG_LINE, [float(leg_at(z))])[0][0]
    r = strap(f"leg strap", np.stack([c[0] + .1 * np.sin(t), c[1] - .1 * np.cos(t), z + 0 * t], 1), .022, .003, on, "strap", 4, True, step=.03)
    body += both(r.rig("leg1", count=12))

# Shoulders. Three small plates on the right, a full run of plates down the left.
for i, (x0, x1, g0, g1) in enumerate(((.160, .232, .030, .034), (.218, .268, .025, .031), (.256, .304, .022, .027))):
    m, o = arm_part("pauldron", x0, x1, lambda x: g0 + (g1 - g0) * (x - x0) / (x1 - x0), 5 if i == 0 else 4, 17)
    m = ribs(m, o, lambda t, a: .007 * np.maximum(0, 1 - np.abs(a) / 1.0))
    body += lame(f"small plate{i}", m, o, 1.45, weight=1.4, corner=.55 if i == 0 else 0)
m, o = arm_part("pauldron", .150, .262, lambda x: curve(x, [.15, .20, .262], [.034, .040, .046]), 8, 21)
m = ribs(m, o, lambda t, a: .013 * np.maximum(0, 1 - np.abs(a) / .9) * smooth(0, .4, t) + .006 * np.exp(-((t - .45) / .10) ** 2))
body += left(lame("great plate", m, o, 1.75, thick=.005, weight=1.8, corner=.75))
for i in range(5):
    x0 = .248 + i * .034
    m, o = arm_part("lame", x0, x0 + .050, lambda x: .026 + .007 * (x - x0) / .05 - i * .0012, 4, 19)
    m = ribs(m, o, lambda t, a: .007 * np.maximum(0, 1 - np.abs(a) / .8))
    body += left(lame(f"arm plate{i}", m, o, 2.05, weight=1.3))

# A strap round the bare right arm, just under the plates.
body.append(ring_strap("arm strap", .325, .020, .004, tree(BP, BF[(FG < 2) & (MID[:, 0] > .1)]), "strap", lift=.003, step=.012))

# Straps across the chest, with the throwing knives.
hit = tree([chest])
L1 = [(.105, -.05, 1.475), (.118, .03, 1.475), (.108, .11, 1.41), (.060, .17, 1.31), (-.010, .175, 1.19), (-.080, .15, 1.09), (-.120, .11, 1.035)]
L2 = [(-.105, -.05, 1.475), (-.118, .03, 1.475), (-.110, .11, 1.41), (-.066, .17, 1.31), (.005, .175, 1.19), (.080, .15, 1.09), (.125, .11, 1.035)]
s2 = strap("sling two", L2, .030, .004, hit, "sling thin", weight=1.2, lift=.001).rig("torso", count=12)
s1 = strap("sling", L1, .050, .005, tree([chest, s2]), "sling", weight=1.4, lift=.002).rig("torso", count=12)
body += [s2, s1]
backs = []
for s in (1, -1):
    L = [(s * .105, -.05, 1.475), (s * .100, -.12, 1.40), (s * .050, -.14, 1.26), (-s * .040, -.13, 1.12), (-s * .074, -.12, 1.044)]
    backs.append(strap(f"back sling{s}", L, .036, .004, hit, "back sling", lift=.001 + .004 * (s > 0)).rig("torso", count=12))
body += backs
hit = tree([chest, s1, s2])
for i in range(4):
    k = .43 + i * .098
    c, d, _ = path(L1, [k])
    at, n = on_surface(hit, c[0] + [0, .05, 0], .001)
    w = np.cross(n, d[0])
    w = w / np.linalg.norm(w) + np.array([0, 0, .25])
    x, y, f = frame(n, w)
    blade = np.array([(-.0075, -.052), (0, -.074), (.0075, -.052), (.0065, .006), (-.0065, .006), (-.0075, -.052)])
    grip = np.array([(-.0045, .006), (.0045, .006), (.0055, .046), (0, .052), (-.0055, .046), (-.0045, .006)])
    loop = np.array([(-.0125, -.012), (.0125, -.012), (.0125, .004), (-.0125, .004), (-.0125, -.012)])
    knife = [plate("knife", q, at, f, y, deep, area, .0012) for q, deep, area in ((blade, .0042, "steel"), (grip, .0066, "strap"), (loop, .0080, "strap"))]
    body += [fixed(q, "torso", 14) for q in knife]

# Ragged scarf: a cowl on the chest and thick rolls round the neck.
rows = np.linspace(1.94, 1.32, 17)
m, o = torso(rows, .021 + .004 * np.sin(rows * 60), 61)
a = np.arctan2(m[..., 0], m[..., 1])
m = m + (m - o) / np.linalg.norm(m - o, axis=2, keepdims=True) * (.004 * np.sin(m[..., 2] * 130 + 2.0 * np.cos(a * 2) + np.abs(a) * 4))[..., None]
under = tree([chest, s1, s2] + backs)
for gap in (.012, .012, .010, .009):
    m[2:] = clear(m[2:], gap, under)
    k = smooth(1, 4, np.arange(len(m)))[:, None, None]
    soft = np.stack([blur(m[..., j], 1) for j in range(3)], -1)
    soft[:, 0] = soft[:, -1] = (soft[:, 0] + soft[:, -1]) / 2
    m = m * (1 - .6 * k) + soft * .6 * k
m[2:] = clear(m[2:], .008, under)
cowl = sheet("cowl", m, o, weight=1.1, wrap=1).rig("torso", count=14)
a = np.arctan2(cowl.P[:, 0], cowl.P[:, 1] + .01)
low = curve(np.abs(a), [0, .5, 1.1, 1.8, 2.6, np.pi], [1.375, 1.395, 1.445, 1.475, 1.440, 1.430]) + .006 * np.sin(a * 13) + .004 * np.sin(a * 29 + 1)
cowl = clip(cowl, np.minimum(cowl.P[:, 2] - low, neckline(cowl.P, 1.500, 1.545, 1.545)))
# Stops short of the shoulder plates.
cowl = clip(cowl, .168 - np.abs(cowl.P[:, 0]))
body += [cowl] + edge(cowl, .004, False)
t = np.linspace(-np.pi, np.pi, 45)
for k, (r, h, lean, back, wide) in enumerate(((.100, 1.512, -.034, 1.535, .025), (.092, 1.545, -.030, 1.566, .025), (.115, 1.490, -.042, 1.516, .026))):
    f = (1 + np.cos(t)) / 2
    L = np.stack([r * 1.05 * np.sin(t), -.018 + (r + .012 * f) * np.cos(t), back * (1 - f) + (h + lean) * f + .005 * np.sin(3 * t + k)], 1)
    L[-1] = L[0]
    w = wide * (1 + .16 * np.sin(5 * t + k * 2) + .10 * np.sin(11 * t + k))
    w[-1] = w[0]
    roll = tube("scarf roll", L, w, "scarf", 9, True, W=follow(L, "torso", 14, .03), flat=.85, twist=0)
    body.append(roll)

# Belts, pouches and the laced front.
hit = tree([chest] + legs)
flap = strap("lacing", [(0, .14, 1.02), (0, .15, .97), (0, .14, .92), (0, .13, .875), (0, .12, .845)], curve(np.linspace(0, 1, 11), [0, .6, 1], [.118, .092, .048]), .005, hit, weight=1.6, cols=7, step=.0185, lift=.002)
body.append(flap.rig("torso", count=20, soft=.03))
hit = tree([chest, flap, s1, s2] + backs)
belt = strap("belt", waist_line(lambda a: 1.040 - .008 * np.cos(a), .014), .056, .007, hit, closed=True, weight=1.4, step=.03, lift=.001).rig("torso", count=14)
low = strap("low belt", waist_line(lambda a: .985 - .020 * np.cos(a) - .012 * np.sin(a), .014), .032, .005, hit, "sling thin", closed=True, step=.03, lift=.001).rig("torso", count=14)
body += [belt, low]
hit = tree([belt])
at, n = on_surface(hit, (.030, .2, 1.033), .003)
body.append(fixed(hoop(at, n, .024, .0038, "steel", 6, 18)))
body.append(fixed(tube("pin", np.array([at + [-.026, 0, 0], at + [0, .004, 0], at + [.026, 0, 0]]), .0026, "steel", 5)))
hit = tree([low, chest] + legs)
for x, y, z, w, h, d in ((.175, .03, .955, .070, .085, .034), (-.178, .02, .950, .062, .080, .032), (-.160, -.075, .960, .060, .070, .030)):
    at, n = on_surface(hit, (x * 1.3, y * 1.2, z), .001)
    p = box("pouch", at, (n[0], n[1], 0), (0, 0, 1.0), w, h, d, "pouch", .006)
    body.append(fixed(p.rig("torso"), "torso", 24))

# ---------- arms ----------

arms = []
m, o = arm_part("wrap", .505, .640, lambda x: curve(x, [.505, .57, .64], [.0045, .005, .0050]), 12, 17)
m = ribs(m, o, lambda t, a: .0016 * np.sin(t * 34 + a))
wrap = sheet("wrap", m, o, weight=1.3, wrap=1).rig("arm1", count=8)
hand = glove(.0050, area="wrap hand")
arms += [wrap] + edge(wrap, .002, False) + [hand] + edge(hand, .002, True, "scarf")

m, o = arm_part("gauntlet", .425, .650, lambda x: curve(x, [.425, .455, .50, .60, .650], [.025, .021, .019, .016, .019]), 14, 21)
m = ribs(m, o, lambda t, a: .004 * smooth(.03, .0, np.abs(t - .13)) + .003 * smooth(.03, .0, np.abs(t - .90)) + .0035 * np.maximum(0, 1 - np.abs(a) / .5))
iron = sheet("gauntlet", m, o, weight=1.7, wrap=1).rig("arm1", count=12, soft=.015)
arms += left([iron] + edge(iron, .004, True, "dark") + piping(iron, .0032, "iron"))
mit = glove(.0055, area="iron glove")
arms += left([mit] + edge(mit, .002, True, "dark"))
from cuts import HAND_LINE  # noqa: E402
from shapes import ARM  # noqa: E402
for i, (k0, k1) in enumerate(((.02, .40), (.34, .62), (.56, .84), (.78, .98))):
    P, o, _ = round_limb(HAND_LINE, np.linspace(k0, k1, 4), 21, 0, ARM[1], 1, (0, 0, 1.0))
    d = P - o
    r = np.linalg.norm(d, axis=2, keepdims=True)
    P = o + d / r * (np.minimum(r, .050) + .0100 + .004 * np.linspace(0, 1, 4)[:, None, None])
    arms += left(lame(f"hand plate{i}", P, o, 1.30, .003, weight=1.6))
hit = tree([iron])
for x, y in ((.470, .07), (.560, .06)):
    at, n = on_surface(hit, path(ARM_LINE, [float(arm_at(x))])[0][0] + [0.02, y, .02], .0)
    arms += left(fixed(box("hinge", at, n, (.83, 0, -.56), .022, .040, .008, "iron", .002), "arm1", 14))

finish("swordsman", {"ce_swordsman_armour": body, "ce_swordsman_bracers": arms}, quick=QUICK)
