"""Makes lighter copies of each weapon part for when it is far away. Run: blender -b --python simplify_weapons.py"""
import importlib.util
import os
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WEAPONS = {"ananyzapata": "ce_ananyzapata", "valyrian-arakh": "ce_valyrian_arakh", "dragon-slayer": "ce_dragon_slayer"}
RATIOS = (.45, .18, .06)

spec = importlib.util.spec_from_file_location("sword_fbx", os.path.join(HERE, "the-blade-reforged", "build_fbx.py"))
sword = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sword)

for folder, weapon in WEAPONS.items():
    out = os.path.join(HERE, folder, "output")
    parts = sword.read_obj(os.path.join(out, weapon + ".obj"))
    lighter = {}
    for name, d in parts.items():
        # Points that only differ in texture position are joined first, so the surface does not tear.
        P, back = np.unique(np.round(d["v"], 5), axis=0, return_inverse=True)
        T = back.ravel()[d["f"]]
        good = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
        T, src = T[good], d["f"][good]
        for level, ratio in enumerate(RATIOS, 1):
            ratio = max(ratio, min(1, 90 / len(T)))
            bpy.ops.wm.read_factory_settings(use_empty=True)
            m = bpy.data.meshes.new(name)
            m.from_pydata(P.tolist(), [], T.tolist())
            uv = m.uv_layers.new(name="UVMap")
            assert len(m.polygons) == len(T)
            uv.data.foreach_set("uv", d["vt"][src].ravel())
            o = bpy.data.objects.new(name, m)
            bpy.context.collection.objects.link(o)
            mod = o.modifiers.new("less", "DECIMATE")
            mod.ratio = ratio
            mod.use_collapse_triangulate = True
            q = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            p, idx = np.empty(len(q.vertices) * 3), np.empty(len(q.loops), int)
            q.vertices.foreach_get("co", p)
            q.loops.foreach_get("vertex_index", idx)
            t = np.empty(len(q.loops) * 2)
            q.uv_layers[0].data.foreach_get("uv", t)
            p, f = p.reshape(-1, 3)[idx], np.arange(len(idx)).reshape(-1, 3)
            # Shading comes from the surface itself, with corners kept crisp.
            face = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
            size = np.linalg.norm(face, axis=1)
            keep = size > 1e-12
            unit = np.repeat(face[keep] / size[keep][:, None], 3, 0)
            corners, spots = f[keep].ravel(), idx[f[keep].ravel()]
            n = np.empty((len(corners), 3))
            order = np.argsort(spots, kind="stable")
            for group in np.split(order, np.flatnonzero(np.diff(spots[order])) + 1):
                u = unit[group]
                n[group] = ((u @ u.T) > .75) @ u
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            lighter[f"{name}.lod{level}"] = {"v": p[corners], "vt": np.clip(t.reshape(-1, 2)[corners], 0, 1), "vn": n, "f": np.arange(len(corners)).reshape(-1, 3)}
    everything = {}
    for name in parts:
        everything[name] = parts[name]
        everything.update({k: v for k, v in lighter.items() if k.startswith(name + ".")})
    sword.write_fbx(os.path.join(out, weapon + ".fbx"), everything, weapon)
    print("FBX", weapon, {k.replace(weapon + "_", ""): len(v["f"]) for k, v in everything.items()})
