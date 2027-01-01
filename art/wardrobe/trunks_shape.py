"""Trunks' green shoulder strap with its steel buckle, fitted over the coats he is most likely to wear."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuts import *  # noqa: E402,F401,F403
from shapes import FARM, NEAR, TORSO  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402
from mathutils import Vector  # noqa: E402
import shapes  # noqa: E402

QUICK = "quick" in sys.argv
COATS = [np.load(os.path.join(shapes.HERE, "local", f"coat_{n}.npz")) for n in ("padded_coat_d", "padded_coat_c", "walker_costume_b", "armor_roman_padded_leather_shirt")]
region("steel", .05, .05, 1.0)
region("webbing", .06, .16, .6)
region("belt", .42, .053, 1.0)

# One smooth surface that lies outside all the coats and the body.
P, T, n = [BP], [BF[(BG[BF].max(1) == 0) & (FARM < .35)]], len(BP)
for c in COATS:
    arms = c["W"][:, 15:21].sum(1) + c["W"][:, 22:28].sum(1)
    P.append(c["P"])
    T.append(c["F"][arms[c["F"]].mean(1) < .45] + n)
    n += len(c["P"])
outer = tree(np.concatenate(P), np.concatenate(T))
rows = np.concatenate([np.linspace(1.84, 1.36, 13), np.linspace(1.29, .92, 14)])
m, o = torso(rows, np.zeros(len(rows)), 73, soft=2, tr=outer)
under = sheet("under", m, o, area="steel")
base = tree([under])

# The strap copies the way the coats move.
KT = KDTree(sum(len(c["P"]) for c in COATS))
KW = np.concatenate([c["W"] for c in COATS])
KP = np.concatenate([c["P"] for c in COATS])
for i, p in enumerate(KP):
    KT.insert(Vector(p), i)
KT.balance()


def with_coats(Q, count=24):
    W = np.zeros((len(Q), 28))
    for i, p in enumerate(Q):
        for _, j, d in KT.find_n(Vector(p), count):
            W[i] += KW[j] / (d + .02) ** 2
    W[:, 14:28] *= .35     # arms pull on the strap only a little
    return W / W.sum(1, keepdims=True)


FRONT = [(.110, -.030, 1.540), (.116, .050, 1.500), (.098, .125, 1.420), (.060, .180, 1.330), (.008, .205, 1.240), (-.055, .195, 1.155), (-.118, .150, 1.085), (-.168, .060, 1.045)]
# Down the back the strap runs straight under the scabbard, past both of its green loops, then turns to the hip.
BACK = [(-.180, .010, 1.032), (-.160, -.060, 1.036), (-.118, -.112, 1.060), (-.076, -.135, 1.098), (-.046, -.145, 1.148), (-.015, -.150, 1.220), (.014, -.155, 1.300), (.043, -.160, 1.380), (.070, -.150, 1.455), (.092, -.105, 1.512)]
LINE = np.array(FRONT + BACK + FRONT[:1])
WIDE = .044
parts = []
belt = strap("belt", LINE, WIDE, .0045, base, cols=7, closed=True, weight=1.5, step=.016, lift=.004)
# Buttons and folds that stick out lift the strap over them. It sits closer under the sword's handle.
g, w = belt.P.reshape(*belt.grid, 3), belt.N.reshape(*belt.grid, 3)
out = w[1:-1].mean(0)
out /= np.linalg.norm(out, axis=1, keepdims=True)
lift = np.zeros(belt.grid[1])
for i in range(len(lift)):
    for q in g[:, i]:
        for s in (0, .003, -.003):
            q2 = Vector(q + s * np.roll(out[i], 1))
            h = outer.ray_cast(q2, Vector(out[i]), .022)
            lift[i] = max(lift[i], h[3] + .003 if h[0] is not None and h[1].dot(Vector(out[i])) > -.2 else 0)
for _ in range(3):
    c = np.r_[lift[-2], lift, lift[1]]
    lift = np.maximum(lift, (c[:-2] + 2 * c[1:-1] + c[2:]) / 4)
lift += .0022 * smooth(.02, .10, g[3, :, 1]) + .0010
lift -= .0055 * smooth(-.13, -.145, g[3, :, 1]) * smooth(1.33, 1.38, g[3, :, 2])
belt.P = (g + out[None] * lift[None, :, None]).reshape(-1, 3)
belt.shade()
belt.rig(with_coats)
# The woven pattern repeats four times round the strap, so it stays sharp.
woven = belt.copy()
woven.UV = belt.UV * [4 * REGIONS["belt"]["size"][0], REGIONS["belt"]["size"][1]]
parts.append(repeat(woven))

# The loose end lies on top of the strap below the buckle.
AT = .47       # where the buckle sits along the front
on = tree([belt])
front = np.array(FRONT)
c, d, _ = path(front, [AT])
end, _, _ = path(front, np.linspace(AT + .015, AT + .33, 12))
tail = strap("tail", end, np.concatenate([[WIDE * .90] * 10, [WIDE * .80, WIDE * .34]]), .0032, on, "tail", cols=5, weight=1.5, step=.014, lift=.0006)
parts.append(tail.rig(with_coats))
hit = tree([belt, tail])


def across(k):
    """A place on the strap, which way it faces and which way it runs."""
    p, w, _ = path(front, [k])
    q, n = on_surface(hit, p[0])
    w = w[0] - n * (w[0] @ n)
    return q, n, w / np.linalg.norm(w)


def frame_bar(q, n, w, wide, tall, bar, deep):
    """A square buckle with flat, bevelled bars that bend slightly with the chest."""
    x = np.cross(w, n)
    s = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)], float)
    # Outside top, outside bottom, inside bottom and inside top edges of the frame.
    k = [(1.0, -.6), (1.0, .55), (.0, 1.0), (.75, 1.0), (1.0, .7), (1.0, -.6)]
    ins = [0, 0, .22, .78, 1.0, 1.0]
    high = [-.6, .6, 1.0, 1.0, .6, -.6]
    G = []
    for a, h in zip(ins, high):
        ring = np.stack([s[:, 0] * (wide / 2 - a * bar), s[:, 1] * (tall / 2 - a * bar)], 1)
        fine = np.concatenate([ring[i] + (ring[i + 1] - ring[i]) * np.linspace(0, 1, 5)[:-1, None] for i in range(4)] + [ring[:1]])
        G.append(q + fine[:, :1] * x + fine[:, 1:] * w + n * (deep * h - .9 * fine[:, :1] ** 2)[:])
    G = np.array(G)
    uv = swatch_uv("steel", .02 + ((G - q) @ x).ravel(), .02 + ((G - q) @ w).ravel())
    p = Part("frame", G.reshape(-1, 3), triangles(*G.shape[:2]), uv, "steel")
    middle = G.mean(0, keepdims=True).repeat(len(G), 0).reshape(-1, 3)
    if ((p.P - middle) * p.N).sum() < 0:
        p.flip()
    # Flat faces with crisp edges.
    F = p.T.ravel()
    p.P, p.UV, p.C = p.P[F], p.UV[F], p.C[F]
    p.T = np.arange(len(F)).reshape(-1, 3)
    f = np.cross(p.P[1::3] - p.P[::3], p.P[2::3] - p.P[::3])
    keep = np.linalg.norm(f, axis=1) > 1e-12
    p.T = p.T[keep]
    p.N = np.repeat(f / np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-12), 3, 0)
    p.baked = False
    return p


q, n, w = across(AT)
parts.append(fixed(frame_bar(q + n * .0025, n, w, .064, .054, .0095, .0036)))
x = np.cross(w, n)
bar = np.array([q + n * .0050 - x * .029, q + n * .0066, q + n * .0050 + x * .029])
parts.append(fixed(tube("middle bar", bar, .0036, "steel", 6, flat=.7)))
# The keeper that holds the loose end down.
q, n, w = across(AT + .20)
keeper = strap("keeper", np.array([q + np.cross(w, n) * v for v in np.linspace(-WIDE / 2 - .003, WIDE / 2 + .003, 7)]), .013, .0030, hit, "webbing", cols=4, step=.008, lift=.0010)
keeper.UV = swatch_uv("webbing", keeper.UV[:, 1] * .013, keeper.UV[:, 0] * .05)
parts.append(keeper.rig(with_coats))

finish("trunks", {"ce_trunks_strap": parts}, size=1024, light=(.50, .24, .12), quick=QUICK)
