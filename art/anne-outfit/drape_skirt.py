"""Drapes the coat's skirt with Blender's cloth simulation. Run: blender -b --python drape_skirt.py"""
import os
import sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shape import FIT, edges, section

COLS, ROWS = 192, 64
TOP, LENGTH, FRAMES = 1.120, .750, 85
# Stiffness, fullness at the front, extra fullness at the back, how far the front opens, and the file name.
BEND, FRONT, BACK, OPEN, NAME = 30.0, .18, .30, .75, "skirt_drape"
if "--" in sys.argv:
    a = sys.argv[sys.argv.index("--") + 1:]
    BEND, FRONT, BACK, OPEN, NAME = *map(float, a[:4]), a[4]
bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh(name, P, F):
    m = bpy.data.meshes.new(name)
    m.from_pydata(P.tolist(), [], F.tolist())
    m.update()
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    return o


# The cloth starts as a wide bell, with most of the fullness at the back and sides.
r, l = edges(TOP)
u = np.linspace(0, 1, COLS + 1)
phi = r + (2 * np.pi + l - r) * u
back = (1 - np.cos(phi)) / 2
v = np.linspace(0, 1, ROWS + 1)
top = section(phi, TOP, .004)
top[:, :2] *= (1 - .0 * u)[:, None]
top[u > .965, :2] *= .965
out = np.stack([np.sin(phi), np.cos(phi), 0 * phi], -1)
P = []
pleat = np.where(back > .25, np.cos(phi * 11), 0) * np.clip((back - .25) * 4, 0, 1)
for k in v:
    s = k * LENGTH
    part = OPEN * k ** 1.5
    phi = (r + part) + (2 * np.pi + l - r - 2 * part) * u
    out = np.stack([np.sin(phi), np.cos(phi), 0 * phi], -1)
    top = section(phi, TOP, .004)
    top[u > .965, :2] *= .965
    flare = FRONT + BACK * back
    hip = .050 * np.minimum(1, s / .16) * np.sin(np.minimum(1, s / .16) * np.pi / 2)
    p = top + out * (hip + flare * s + .010 * pleat * min(1, k * 3))[:, None]
    p[:, 2] = TOP - s * np.cos(flare * .8)
    P.append(p)
P = np.array(P)
i = np.arange((ROWS + 1) * (COLS + 1)).reshape(ROWS + 1, COLS + 1)
F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
cloth = mesh("skirt", P.reshape(-1, 3), F)

# The body, slightly thicker to leave room for trousers.
b = np.load(os.path.join(HERE, "local", "body.npz"))
arms = b["W"][:, 14:].sum(1) > .3
keep = ~arms[b["F"]].any(1)
body = mesh("body", b["P"], b["F"][keep])
body.modifiers.new("smooth", "SUBSURF").levels = 1
hit = body.modifiers.new("hit", "COLLISION")
body.collision.thickness_outer = .012
body.collision.cloth_friction = 12

pin = cloth.vertex_groups.new(name="pin")
pin.add(i[0].tolist(), 1.0, "REPLACE")
pin.add(i[1].tolist(), .8, "REPLACE")
mod = cloth.modifiers.new("cloth", "CLOTH")
s = mod.settings
s.quality = 7
s.mass = .45
s.tension_stiffness = s.compression_stiffness = 40
s.shear_stiffness = 12
s.bending_stiffness = BEND
s.tension_damping = s.compression_damping = 12
s.bending_damping = 1.5
s.air_damping = 2.0
s.vertex_group_mass = "pin"
s.pin_stiffness = 5
c = mod.collision_settings
c.collision_quality = 4
c.distance_min = .003
c.use_self_collision = True
c.self_distance_min = .003
mod.point_cache.frame_end = FRAMES
scene = bpy.context.scene
scene.frame_end = FRAMES
for f in range(1, FRAMES + 1):
    scene.frame_set(f)
done = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
Q = np.empty(len(done.vertices) * 3)
done.vertices.foreach_get("co", Q)
Q = Q.reshape(ROWS + 1, COLS + 1, 3)
np.savez(os.path.join(HERE, "output", NAME + ".npz"), P=Q, start=P)
print("SKIRT", Q.reshape(-1, 3).min(0).round(3), Q.reshape(-1, 3).max(0).round(3), "hem", Q[-1, :, 2].min().round(3), Q[-1, :, 2].max().round(3), "around hem", np.linalg.norm(np.diff(Q[-1], axis=0), axis=1).sum().round(2))
