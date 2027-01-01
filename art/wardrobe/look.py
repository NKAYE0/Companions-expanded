"""Takes pictures of finished clothes on the game's body. Runs inside Blender: look.py -- outfit picture-name views... [pose=stride] [only=a,b] [extra=helm]"""
import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
args = sys.argv[sys.argv.index("--") + 1:]
opts = dict(a.split("=", 1) for a in args if "=" in a)
outfit, shot, *views = [a for a in args if "=" not in a]
VIEWS = {"front": (0, .92, 2.05), "back": (180, .92, 2.05), "left": (-90, .92, 2.05), "right": (90, .92, 2.05), "three": (32, .92, 2.05), "threeback": (148, .92, 2.05),
         "chest": (14, 1.30, .80), "chestback": (180, 1.30, .85), "belt": (0, 1.02, .55), "arm": (62, 1.25, .80), "legs": (25, .42, .95), "boots": (35, .20, .55), "neck": (20, 1.47, .45), "hand": (40, 1.10, .5), "armleft": (-62, 1.25, .8), "shoulder": (50, 1.42, .5), "head": (25, 1.62, .55), "face": (0, 1.66, .42), "crown": (0, 1.72, 1.0), "crownthree": (35, 1.72, 1.0), "crownback": (155, 1.70, 1.0), "crownside": (90, 1.72, 1.0), "bust": (20, 1.50, .95), "hem": (20, .30, .75), "tall": (0, 1.08, 2.45), "tallthree": (32, 1.08, 2.45), "tallback": (155, 1.08, 2.45), "tallside": (-80, 1.08, 2.45), "upper": (0, 1.28, 1.05), "upperback": (180, 1.22, 1.25), "upperside": (-55, 1.25, 1.1), "uppertop": (125, 1.32, 1.1)}
d = np.load(os.path.join(HERE, "local", outfit + ".shape.npz"))
body = np.load(os.path.join(HERE, "local", (str(d["body"]) if "body" in d else "body") + ".npz"))
J = body["J"]
PARENT = {0: None, 1: 0, 2: 1, 3: 2, 4: 3, 5: 0, 6: 5, 7: 6, 8: 7, 9: 0, 10: 9, 11: 10, 12: 11, 13: 12, 14: 11, 15: 14, 16: 15, 17: 16, 18: 17, 19: 18, 20: 19, 21: 11, 22: 21, 23: 22, 24: 23, 25: 24, 26: 25, 27: 26}


def R(x=0, y=0, z=0):
    x, y, z = np.radians([x, y, z])
    a = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    b = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    c = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    return c @ b @ a


POSES = {"rest": {}, "idle": {15: R(0, -38), 22: R(0, 38)},
         "relaxed": {15: R(8, -30), 22: R(8, 30), 17: R(18), 24: R(18)},
         "stride": {15: R(-25, -40), 22: R(25, 40), 1: R(32), 2: R(-12), 5: R(-28), 6: R(-25)},
         "ride": {15: R(20, -35), 22: R(20, 35), 17: R(55), 24: R(55), 1: R(62, 24), 5: R(62, -24), 2: R(-60), 6: R(-60)},
         "fight": {22: R(60, -30), 24: R(40), 15: R(30, -30), 17: R(70), 1: R(25, 8), 2: R(-20), 5: R(-15, -8), 6: R(-10), 9: R(0, 0, -15)}}
pose = POSES[opts.get("pose", "relaxed")]
MATS = {}
for k in range(28):
    r = pose.get(k, np.eye(3))
    L = np.eye(4)
    L[:3, :3], L[:3, 3] = r, J[k] - r @ J[k]
    MATS[k] = (MATS[PARENT[k]] if PARENT[k] is not None else np.eye(4)) @ L
MATS = np.stack([MATS[k] for k in range(28)])


def skin(P, W, N=None):
    M = np.einsum("nk,kij->nij", W, MATS)
    P = np.einsum("nij,nj->ni", M, np.c_[P, np.ones(len(P))])[:, :3]
    return (P, np.einsum("nij,nj->ni", M[:, :3, :3], N)) if N is not None else P


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def add(name, P, T, mat, uv=None, N=None):
    m = bpy.data.meshes.new(name)
    m.from_pydata(P.tolist(), [], T.tolist())
    if uv is not None:
        m.uv_layers.new(name="UVMap").data.foreach_set("uv", np.stack([uv[T.ravel(), 0], 1 - uv[T.ravel(), 1]], 1).astype(np.float32).ravel())
    m.shade_smooth()
    if N is not None:
        N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        m.normals_split_custom_set_from_vertices(N.tolist())
    o = bpy.data.objects.new(name, m)
    o.data.materials.append(mat)
    sc.collection.objects.link(o)
    return o


def plain(name, colour, rough=.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*colour, 1), rough
    return m


def painted(name, stem):
    m = plain(name, (1, 1, 1))
    t, b = m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

    def pic(kind, raw):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(stem + f"_{kind}.png")
        n.image.colorspace_settings.name = "Non-Color" if raw else "sRGB"
        return n
    c, n, s = pic("colour", False), pic("normal", True), pic("surface", True)
    sep = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(s.outputs[0], sep.inputs[0])
    mul = t.nodes.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = .6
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
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    mix, clear, geo = t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeNewGeometry")
    t.links.new(geo.outputs["Backfacing"], mix.inputs[0])
    t.links.new(b.outputs[0], mix.inputs[1])
    t.links.new(clear.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    return m


def pictured(name, file, rough, tone=None):
    """A simple picture on a surface. Hair uses the see-through part and its own colour."""
    m = plain(name, tone or (1, 1, 1), rough)
    t, b = m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(os.path.join(HERE, "local", file))
    t.links.new(n.outputs[1], b.inputs["Alpha"]) if tone else t.links.new(n.outputs[0], b.inputs["Base Color"])
    return m


items = [str(i) for i in d["items"]]
if "only" in opts:
    items = [i for i in items if any(o in i for o in opts["only"].split(","))]
bare = body["F"]
if "boots" in opts or any("boots" in i for i in items):
    bare = bare[body["G"][bare].max(1) != 2]
if opts.get("figure", "1") != "0":
    P = skin(body["P"], body["W"])
    face = body["G"][bare].max(1) == 3
    if "face" in opts:
        # Shows the painted face and hair of the person the clothes are made for.
        add("body", P, bare[~face], plain("skin", (.33, .22, .165), .55))
        f = np.load(os.path.join(HERE, "local", "face_female.npz"))
        add("face", P[f["I"]], f["F"], pictured("face", opts["face"] + ".png", .5), f["UV"])
        if "hair" in opts:
            h = np.load(os.path.join(HERE, "local", "hair_" + opts["hair"] + ".npz"))
            i = np.arange(h["F"].size)
            W = np.zeros((len(i), 28))
            W[:, 13] = 1
            add("hair", skin(h["P"][h["VI"][h["F"]].ravel()], W), i.reshape(-1, 3), pictured("hair", "hair.png", .5, (.035, .025, .02)), h["UV"][h["F"].ravel()])
    else:
        add("body", P, bare, plain("skin", (.25, .15, .105), .55))
stem = os.path.join(HERE, "output", outfit)
mat = painted("cloth", stem) if os.path.exists(stem + "_colour.png") and "clay" not in opts else plain("clay", (.45, .42, .38), .8)
lod = opts.get("lod", "")
for i in items:
    k = i + (f".lod{lod}" if lod else "")
    P, N = skin(d[k + "|P"], d[k + "|W"], d[k + "|N"])
    add(i, P, d[k + "|T"], mat, d[k + "|UV"], N)
if "boots" in opts:
    # Plain boots stand in when an outfit has none of its own.
    b = np.load(os.path.join(HERE, "local", "gomli.shape.npz"))
    k = "ce_gomli_boots"
    keep = b[k + "|P"][b[k + "|T"]][:, :, 2].max(1) < .5
    x, y, w, h = b["box|cuff"]
    u = b[k + "|UV"][b[k + "|T"]].mean(1) * int(b["size"])
    keep &= ~((u[:, 0] > x) & (u[:, 0] < x + w) & (u[:, 1] > y) & (u[:, 1] < y + h))
    P, N = skin(b[k + "|P"], b[k + "|W"], b[k + "|N"])
    add("boots", P, b[k + "|T"][keep], plain("boots", (.012, .010, .009), .45), None, N)
if "helm" in opts:
    # Shows a finished hat or helmet with the clothes.
    h = np.load(os.path.join(ART, opts["helm"] + ".npz"))
    W = np.zeros((len(h["P"]), 28))
    W[:, 13] = 1
    P, N = skin(h["P"].astype(float), W, h["N"].astype(float))
    add("helm", P, h["T"], painted("helm", os.path.join(ART, opts["helm"])), h["UV"], N)

if "coat" in opts:
    # Shows one of the game's own coats underneath.
    q = np.load(os.path.join(HERE, "local", f"coat_{opts['coat']}.npz"))
    add("coat", skin(q["P"], q["W"]), q["F"], plain("coat", (.075, .115, .17), .85))
if "sword" in opts:
    # Shows a sword where the game hangs it on the back.
    q = np.load(os.path.join(HERE, "local", opts["sword"] + "_on_back.npz"))
    steel = painted("sword", os.path.join(ART, opts["sword"].replace("_", "-").replace("-on-back", ""), "output", "ce_" + opts["sword"]))
    for k in ("handle", "scabbard"):
        W = np.zeros((len(q[k + "|P"]), 28))
        W[:, 10] = 1
        P, N = skin(q[k + "|P"], W, q[k + "|N"])
        add(k, P, q[k + "|T"], steel, q[k + "|UV"], N)

w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (.20, .22, .25, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = .9
rig = bpy.data.objects.new("rig", None)
sc.collection.objects.link(rig)
for place, power, size, tone in (((-2.2, 2.6, 2.6), 210, 1.6, (1, .96, .90)), ((2.8, 1.6, 1.5), 80, 1.8, (.85, .92, 1)), ((.8, -2.8, 2.6), 150, 1.4, (1, .97, .93)), ((-2.6, -1.4, 1.4), 60, 1.4, (.9, .95, 1))):
    q = bpy.data.lights.new("l", "AREA")
    q.energy, q.size, q.color = power, size, tone
    o = bpy.data.objects.new("l", q)
    o.location = place
    o.rotation_euler = (Vector((0, 0, 1.0)) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    o.parent = rig
    sc.collection.objects.link(o)
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = int(opts.get("samples", 24)), True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = float(opts.get("light", .1))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.type, cam.data.lens = "PERSP", 85
sc.render.resolution_y = int(opts.get("size", 900))
sc.render.resolution_x = int(sc.render.resolution_y * float(opts.get("wide", .72)))
for v in views:
    yaw, z, tall = VIEWS[v]
    yaw += float(opts.get("turn", 0))
    a = math.radians(yaw)
    way = Vector((math.sin(a), math.cos(a), .10)).normalized()
    aim = Vector((0, .02, z))
    if v in ("arm", "hand"):
        s = 1 if v == "arm" else 1
        aim = Vector(skin(np.array([[.45, -.04, 1.24]]), np.eye(28)[[24]])[0]) if v == "arm" else Vector(skin(np.array([[.62, -.03, 1.12]]), np.eye(28)[[25]])[0])
    if v == "armleft":
        aim = Vector(skin(np.array([[-.45, -.04, 1.24]]), np.eye(28)[[17]])[0])
    if v == "shoulder":
        aim = Vector((.2, .0, 1.38))
    cam.data.sensor_fit = "VERTICAL"
    cam.location = aim + way * (tall * 85 / 24)
    cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
    rig.rotation_euler = (0, 0, -a)
    sc.render.filepath = os.path.join(HERE, "local", f"{shot}_{v}.png")
    bpy.ops.render.render(write_still=True)
