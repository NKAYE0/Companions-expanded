"""The Seeress's crown: a patterned cap with a fan of barley, shells that hang over the eyes and brass rings."""
from cuts import *  # noqa: F401,F403
from cuts import HEAD
import numpy as np

rng = np.random.default_rng(11)
head = lambda P: np.repeat(np.eye(28)[13][None], len(P), 0)
MID = np.array([0, .020, 1.712])  # the middle of the fan

region("cord", .10, .10, 1.1)
region("brass", .06, .06, 1.2)
region("bead", .05, .05, 1.1)
region("dark bead", .04, .04, 1.1)
region("shell", .030, .040, 2.6)
region("ear", .030, .110, 2.2)
region("straw", .20, .20, 1.0)
region("cap in", .16, .16, .6)


# ---------- cap ----------

def cap():
    """Built from half outlines that run from the top of the head down to the jaw, one behind the other."""
    lines = [[(0, .158, 1.749), (.045, .149, 1.745), (.078, .124, 1.729), (.100, .092, 1.700), (.108, .072, 1.660), (.103, .060, 1.622)],
             [(0, .118, 1.803), (.050, .110, 1.796), (.088, .088, 1.768), (.110, .058, 1.725), (.115, .042, 1.670), (.109, .032, 1.620)],
             [(0, .040, 1.834), (.052, .036, 1.823), (.092, .026, 1.786), (.113, .014, 1.732), (.117, .006, 1.672), (.111, -.002, 1.618)],
             [(0, -.060, 1.796), (.048, -.056, 1.786), (.084, -.046, 1.755), (.103, -.036, 1.712), (.108, -.030, 1.664), (.103, -.034, 1.616)],
             [(0, -.110, 1.716), (.040, -.105, 1.712), (.070, -.092, 1.698), (.088, -.076, 1.676), (.092, -.066, 1.645), (.089, -.063, 1.615)],
             [(0, -.112, 1.622), (.028, -.108, 1.621), (.050, -.099, 1.619), (.067, -.087, 1.617), (.077, -.076, 1.615), (.084, -.066, 1.613)]]
    half = np.stack([path(np.array(q), np.linspace(0, 1, 17))[0] for q in lines])
    full = np.concatenate([half[:, :0:-1] * [-1, 1, 1], half], 1)
    P = np.stack([path(full[:, j], np.linspace(0, 1, 23))[0] for j in range(full.shape[1])], 1)
    return clear(P, .010, HEAD, .02)


C = cap()
shell_cap = sheet("cap", C, MID, weight=1.5).rig(head)
crown = [shell_cap, inside(C[:, ::-1], .003, "cap in", head)]
rim = C[0]
front = np.gradient(rim, axis=0)
front /= np.linalg.norm(front, axis=1, keepdims=True)
out = rim - MID
out -= front * np.einsum("ij,ij->i", out, front)[:, None]
out /= np.linalg.norm(out, axis=1, keepdims=True)
# A twisted cord of two strands along the edge of the face.
n = 64
at = np.linspace(0, 1, n)
L, d, long = path(rim, at)
o = np.stack([np.interp(at, np.linspace(0, 1, len(out)), out[:, k]) for k in range(3)], 1)
b = np.cross(d, o)
for k in (0, np.pi):
    t = at * long / .025 * 2 * np.pi + k
    crown.append(tube("edge cord", L + (np.cos(t)[:, None] * o + np.sin(t)[:, None] * b) * .0034, .0037, "cord", 4, W=head(L), normal=o))
crown.append(tube("edge cord low", np.concatenate([C[0, -1:], C[:, -1], C[-1, ::-1], C[::-1, 0], C[0, :1]]), .0030, "cord", 4, W=head(np.zeros((2 * 23 + 33 + 2, 3)))))

# The stiff cloth collar that stands out from the cap in front of the barley.
i = 6
root = C[i]
away = root - MID
away[:, 1] = 0
away /= np.linalg.norm(away, axis=1, keepdims=True)
turn_up = np.abs(np.linspace(-1, 1, 33))
tall = .050 - .012 * smooth(.45, 1, turn_up)
k = np.linspace(0, 1, 6)[:, None, None]
F = root + away * (tall[None, :, None] * k) + np.array([0, 1.0, 0]) * (.004 + .016 * k - .030 * k ** 2) - away * .004
collar = sheet("halo", F, None, weight=1.5)
if (collar.N[:, 1]).sum() < 0:
    collar.flip()
collar.rig(head)
crown += [collar] + edge(collar, .004, True, "cap in") + piping(collar, .0026, "cord", 0, lambda q: True)

# ---------- barley ----------


def fan_dir(a, lean):
    """a turns from straight up to the sides, lean tips forwards."""
    a, lean = np.asarray(a, float), np.asarray(lean, float)
    return np.stack([np.sin(a) * np.cos(lean), np.sin(lean) + 0 * a, np.cos(a) * np.cos(lean)], -1)


def root_at(a):
    return MID + np.stack([.094 * np.sin(a), 0 * a, .092 * np.cos(a)], -1)


WIDE = 2.06  # how far round the fan reaches on each side
for name, lean, far in (("fan front", -.10, .275), ("fan back", -.50, .285)):
    a = np.linspace(-WIDE, WIDE, 97)
    ragged = far + .022 * rng.uniform(-1, 1, 97) + .018 * (np.arange(97) % 2)
    r = np.linspace(0, 1, 7)[:, None]
    base = root_at(a)
    P = base + fan_dir(a, lean) * ((ragged - .094) * r)[..., None]
    P += np.array([0, 1.0, 0]) * (.0045 * np.sin(a * 41) * r * (1 - .3 * r))[..., None]
    p = sheet(name, P, None, "straw fan", 1.1)
    if p.N[:, 1].sum() * (1 if name == "fan front" else -1) < 0:
        p.flip()
    p.baked = name == "fan front"
    crown.append(p.rig(head))


def ear(root, way, far, size, turn_by, detail=0):
    """One stalk with its ear and whiskers. Less detail is used far away."""
    x = np.cross(way, [0, 1.0, .01])
    x /= np.linalg.norm(x)
    y = np.cross(way, x)
    c, s = np.cos(turn_by), np.sin(turn_by)
    x, y = x * c + y * s, y * c - x * s
    long = .078 * size
    start = far - long
    parts = []
    sides = 3
    rings = [(0, .3), (.22, 1.05), (.68, .95), (1.0, .06)] if detail == 0 else [(0, .3), (.35, 1.1), (1.0, .06)]
    t = np.linspace(0, 2 * np.pi, sides + 1)
    P = np.stack([root + way * (start + long * h) + .0056 * size * r * (np.cos(t)[:, None] * x * 1.15 + np.sin(t)[:, None] * y * .85) for h, r in rings])
    uv = np.stack([np.stack([np.linspace(.02, .98, sides + 1), np.full(sides + 1, 1 - (.02 + .68 * h))], 1) for h, r in rings])
    p = Part("ear", P.reshape(-1, 3), triangles(len(rings), sides + 1), uv.reshape(-1, 2), "ear")
    if np.einsum("ij,ij->i", p.N, p.P - np.repeat(P.mean(1), sides + 1, 0)).sum() < 0:
        p.flip()
    parts.append(p)
    r = .0013 if detail == 0 else .0018
    a0 = .165
    if start > a0 and detail < 2:
        q = tube("stalk", np.stack([root + way * a0, root + way * (start + .004)]), r, "straw", 3)
        parts.append(q)
    if detail < 2:
        # Whiskers grow from the sides of the ear and reach past its tip.
        for g in ((0, .4, .8, 1.2, 1.6) if detail == 0 else (0, 1)):
            v = np.cos(g * np.pi) * x + np.sin(g * np.pi) * y
            w = np.cross(way, v)
            a = root + way * (start + long * .45) + v * .0052 * size
            tip = root + way * (far + .046 * size) + v * .014 * size
            T = np.array([[0, 1, 2], [2, 1, 0]])
            q = Part("whisker", np.stack([a - w * .0010, a + w * .0010, tip]), T[:1], np.array([[.40, .22], [.60, .22], [.5, .02]]), "ear")
            parts += [q, q.copy(T=T[1:], N=-q.N)]
    for p in parts:
        p.baked = False
    return parts


def barley(count, detail=0, seed=5, big=1.0):
    r = np.random.default_rng(seed)
    out = []
    # Evenly spread round the fan with small differences, in layers from front to back.
    for i in range(count):
        a = -WIDE + 2 * WIDE * ((i * .6180339887) % 1)
        layer = (i * .7548776662) % 1
        lean = .20 - .78 * layer + r.normal(0, .03)
        a += r.normal(0, .015)
        shape = .385 + .012 * np.cos(2 * a) - .020 * smooth(1.6, 2.06, abs(a))
        far = (shape - .165 * r.random() ** 1.1) * (1 - .10 * layer) - .05
        out += ear(root_at(np.array(a)), fan_dir(a, lean), far, r.uniform(.88, 1.15) * big, r.uniform(0, 6.28), detail)
    q = join("barley", [p.copy(region="ear") for p in out if p.region == "ear"])
    s = [p for p in out if p.region != "ear"]
    parts = [q.rig(head)]
    if s:
        parts.append(join("stalks", s).rig(head))
    return parts


# ---------- shells, beads and rings ----------

def bead(at, along, r, tall, area="bead", sides=6, spot=0.0):
    """A rounded bead with its hole along a direction."""
    x, y, n = frame(along, (0, 1.0, .1))
    t = np.linspace(0, 2 * np.pi, sides + 1)
    P = np.stack([at + n * tall * h + r * k * (np.cos(t)[:, None] * x + np.sin(t)[:, None] * y) for h, k in (((-.5, .35), (-.28, .92), (.28, .92), (.5, .35)) if sides > 5 else ((-.5, .55), (0, 1.0), (.5, .55)))])
    uv = np.stack([swatch_uv(area, spot + r * t, np.full(sides + 1, spot + tall * h + .01)) for h in np.linspace(0, 1, len(P))])
    p = Part("bead", P.reshape(-1, 3), triangles(len(P), sides + 1), uv.reshape(-1, 2), area)
    if np.einsum("ij,ij->i", p.N, p.P - at).sum() < 0:
        p.flip()
    p.baked = False
    return p


def cowrie(at, normal, up, size=1.0):
    """A small shell with its toothed slit in front."""
    x, y, n = frame(normal, up)
    t = np.linspace(0, 2 * np.pi, 13)
    wide = .0072 * size * (1 + .16 * np.sin(t))
    O = np.stack([np.cos(t) * wide, np.sin(t) * .0112 * size], 1)
    lay = [(.45, -.0032), (.85, -.0022), (1.0, 0), (.82, .0030), (.45, .0044), (0, .0046)]
    P = np.stack([at + O[:, :1] * k * x + O[:, 1:] * k * y + n * h * size for k, h in lay])
    uv = np.stack([.5 + np.stack([np.cos(t) * .46, -np.sin(t) * .46], 1) * k if h >= 0 else .5 + np.stack([np.cos(t) * .46, -np.sin(t) * .46], 1) * .97 for k, h in lay])
    p = Part("cowrie", P.reshape(-1, 3), triangles(len(lay), 13), uv.reshape(-1, 2), "shell")
    if (p.N[-26:] @ n).sum() < 0:
        p.flip()
    p.baked = False
    return p


for x, drop, y in ((0, .000, .1660), (.0335, -.010, .1600), (-.0335, -.010, .1600)):
    top = np.array([x, np.interp(abs(x), [0, .045], [.166, .158]), np.interp(abs(x), [0, .045], [1.752, 1.748])])
    eye = np.array([x * 1.02, y, 1.692 + drop])
    fall = np.stack([top, (top + eye) / 2 + [0, .002, .004], eye, eye - [0, 0, .024]])
    L, d, long = path(fall, np.linspace(0, 1, 7))
    hang_parts = [tube("shell cord", L, .0013, "cord", 4)]
    for h in range(4):
        q = eye + [0, 0, .0165 + .0066 * h]
        hang_parts.append(bead(np.array([q[0], np.interp(q[2], L[::-1, 2], L[::-1, 1]), q[2]]), (0, 0, 1.0), .0038, .0062, spot=.012 * h))
    hang_parts.append(cowrie(eye + [0, .0030, 0], (0, 1.0, 0), (0, 0, 1.0), 1.18))
    hang_parts.append(bead(eye - [0, 0, .0185], (0, 0, 1.0), .0064, .0118, "dark bead", 8))
    crown += [p.rig(head) for p in hang_parts]

# On her right two rings joined by bars, on her left a hoop with a coil inside.
side = lambda s, z: np.array([s * np.interp(z, [1.60, 1.66, 1.70], [.117, .121, .114]), np.interp(z, [1.60, 1.66, 1.70], [.066, .078, .098]), z])
look = np.array([.75, .62, 0])
p = side(1, 1.690) + [.004, .010, 0]
crown += [q.rig(head) for q in (
    tube("ring cord", np.stack([side(1, 1.722) + [-.004, .010, 0], p + [0, 0, .015]]), .0022, "cord", 4),
    hoop(p, look, .0175, .0018, "brass", 5, 18), hoop(p - [0, 0, .068], look, .0200, .0019, "brass", 5, 18),
    *[tube("ring bar", np.stack([p + [g * .62, -g * .75, -.014], p + [g * .62, -g * .75, -.051]]), .0017, "brass", 4) for g in (-.0042, 0, .0042)])]
look = np.array([-.75, .62, 0])
p = side(-1, 1.672) + [-.004, .010, 0]
X, Y, N = frame(look)
t = np.linspace(0, 2 * np.pi * 3.2, 46)
coil = p - [0, 0, .007] + (np.cos(t)[:, None] * X + np.sin(t)[:, None] * Y) * (.0025 + .0135 * t[:, None] / t[-1])
crown += [q.rig(head) for q in (
    tube("ring cord", np.stack([side(-1, 1.722) + [.004, .010, 0], p + [0, 0, .025]]), .0022, "cord", 4),
    hoop(p, look, .0285, .0018, "brass", 5, 22), tube("coil", coil, .0016, "brass", 4, normal=N))]

near = barley(370, big=1.04)
light = [barley(230, 1, big=1.22), barley(130, 2, big=1.5), barley(70, 2, big=1.9)]
