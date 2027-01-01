"""Takes pictures of a finished weapon. Run: blender -b --python picture.py -- folder file picture-name "x,y,z,distance,turn,tilt[,roll]" ... [size=1100x800] [light=1] [pull=0..1] [bow=1] [parts=handle+blade] [solid=1]"""
import json
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

ART = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index("--") + 1:]
opts = dict(a.split("=", 1) for a in args if "=" in a)
folder, file, shot, *views = [a for a in args if "=" not in a]
stem = os.path.join(ART, folder, "output", file)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

m = bpy.data.materials.new("weapon")
m.use_nodes = True
t = m.node_tree
b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")


def pic(kind, raw):
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(f"{stem}_{kind}.png")
    n.image.colorspace_settings.name = "Non-Color" if raw else "sRGB"
    return n


c, n, s = pic("colour", False), pic("normal", True), pic("surface", True)
sep = t.nodes.new("ShaderNodeSeparateColor")
t.links.new(s.outputs[0], sep.inputs[0])
mul = t.nodes.new("ShaderNodeMix")
mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
mul.inputs["Factor"].default_value = .7
t.links.new(c.outputs[0], mul.inputs["A"])
t.links.new(sep.outputs[2], mul.inputs["B"])
t.links.new(mul.outputs["Result"], b.inputs["Base Color"])
t.links.new(sep.outputs[0], b.inputs["Metallic"])
inv = t.nodes.new("ShaderNodeMath")
inv.operation = "SUBTRACT"
inv.inputs[0].default_value = 1
t.links.new(sep.outputs[1], inv.inputs[1])
t.links.new(inv.outputs[0], b.inputs["Roughness"])
nm = t.nodes.new("ShaderNodeNormalMap")
t.links.new(n.outputs[0], nm.inputs["Color"])
t.links.new(nm.outputs[0], b.inputs["Normal"])
# Back faces are not drawn in the game, so they are see-through here too.
out = next(x for x in t.nodes if x.type == "OUTPUT_MATERIAL")
mix, clear, geo = t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeNewGeometry")
t.links.new(geo.outputs["Backfacing"], mix.inputs[0])
t.links.new(b.outputs[0], mix.inputs[1])
t.links.new(clear.outputs[0], mix.inputs[2])
t.links.new((b if "solid" in opts else mix).outputs[0], out.inputs[0])

for q in json.load(open(stem + ".json")):
    if q["name"] not in opts.get("parts", q["name"]).split("+"):
        continue
    P, N, uv, T = (np.array(q[k]).reshape(-1, w) for k, w in (("p", 3), ("n", 3), ("uv", 2), ("i", 3)))
    P = P.astype(float)
    pull = float(opts.get("pull", 0))
    if pull and "c" in q and "bow" in opts:
        # The same bending the game does when a bow is drawn.
        C = np.array(q["c"]).reshape(-1, 3)
        d, L, k = pull * 30, 51.5, np.clip(P[:, 2] / 51.5, -1, 1)
        bend = (abs(k) + .5) / 1.4
        P[:, 2] -= k * (L - np.sqrt(L * L - d * d)) * bend
        P[:, 0] += abs(k) * d * bend * .7 + (1 - abs(k)) * pull * 60 * C[:, 1]
    elif pull and "c" in q:
        # The same bending the game does when a crossbow is drawn.
        C = np.array(q["c"]).reshape(-1, 3)
        go, L = pull * C[:, 2], 35.0
        d, k = go * 12.5, np.clip(P[:, 0] / L, -1, 1)
        bend = (abs(k) + .5) / 1.4
        P[:, 0] -= k * (L - np.sqrt(L * L - d * d)) * bend
        P[:, 2] -= abs(k) * d * bend * .7 + (1 - abs(k)) * go * 25 * C[:, 1]
    me = bpy.data.meshes.new(q["name"])
    me.from_pydata((P / 100).tolist(), [], T.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.stack([uv[T.ravel(), 0], 1 - uv[T.ravel(), 1]], 1).astype(np.float32).ravel())
    me.shade_smooth()
    me.normals_split_custom_set_from_vertices((N / np.linalg.norm(N, axis=1, keepdims=True)).tolist())
    me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new(q["name"], me))

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
tree = w.node_tree
bg = tree.nodes["Background"]
bright = float(opts.get("light", 1))
# A soft studio: light from above, darker below. The camera sees plain grey.
co, sp, ramp = tree.nodes.new("ShaderNodeTexCoord"), tree.nodes.new("ShaderNodeSeparateXYZ"), tree.nodes.new("ShaderNodeValToRGB")
tree.links.new(co.outputs["Window" if False else "Generated"], sp.inputs[0])
lp, bg2, mx = tree.nodes.new("ShaderNodeLightPath"), tree.nodes.new("ShaderNodeBackground"), tree.nodes.new("ShaderNodeMixShader")
bg.inputs[0].default_value, bg.inputs[1].default_value = (.55, .60, .68, 1), .55 * bright
bg2.inputs[0].default_value, bg2.inputs[1].default_value = (.030, .037, .045, 1), 1
tree.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
tree.links.new(bg.outputs[0], mx.inputs[1])
tree.links.new(bg2.outputs[0], mx.inputs[2])
tree.links.new(mx.outputs[0], next(x for x in tree.nodes if x.type == "OUTPUT_WORLD").inputs[0])

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 70
cam.data.clip_start = .01
lamps = []
for place, size, power in (((-1.1, 1.3, 1.2), .9, 34), ((1.5, .4, .8), .5, 16), ((.2, -.9, 1.4), 1.0, 9), ((.4, 1.2, -1.2), .8, 22)):
    l = bpy.data.lights.new("l", "AREA")
    l.size, l.energy = size, power * bright
    o = bpy.data.objects.new("l", l)
    sc.collection.objects.link(o)
    lamps.append((o, Vector(place)))
sc.render.engine = "CYCLES"
sc.cycles.samples = int(opts.get("samples", 48))
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in opts.get("size", "1100x800").split("x"))
for i, v in enumerate(views):
    x, y, z, dist, turn, tilt, *roll = (float(q) for q in v.split(","))
    at = Vector((x, y, z)) / 100
    # Turn 0 and tilt 0 looks from +Z towards the middle with +Y up.
    R = Matrix.Rotation(math.radians(turn), 3, "Y") @ Matrix.Rotation(-math.radians(tilt), 3, "X") @ Matrix.Rotation(math.radians(roll[0] if roll else 0), 3, "Z")
    cam.matrix_world = Matrix.Translation(at + R @ Vector((0, 0, dist / 100))) @ R.to_4x4()
    for o, p in lamps:
        o.location = at + R @ p
        o.rotation_euler = (at - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{shot}_{i}.png"
    bpy.ops.render.render(write_still=True)
