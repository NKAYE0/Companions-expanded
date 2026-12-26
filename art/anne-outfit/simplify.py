"""Makes lighter copies of each model for when it is far away. Run: blender -b --python simplify.py"""
import os
import bpy
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
LEVELS = {"ce_anne_coat": (.50, .22, .08), "ce_anne_hat": (.45, .18, .08), "ce_jack_hat": (.45, .18, .07),
          "ce_anne_knife": (.45, .18, .06), "ce_anne_knife_sheathed": (.45, .18, .06), "ce_anne_knife_sheath": (.50, .25, .12)}

for name, ratios in LEVELS.items():
    d = np.load(os.path.join(OUT, name + ".npz"))
    # Points that only differ in texture position are joined first, so the surface does not tear.
    P, back = np.unique(np.round(d["P"], 5), axis=0, return_inverse=True)
    back = back.ravel()
    W = np.zeros((len(P), 28))
    W[back] = d["W"]
    T = back[d["T"]]
    good = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    T, src = T[good], d["T"][good]
    for level, ratio in enumerate(ratios, 1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        m = bpy.data.meshes.new(name)
        m.from_pydata(P.tolist(), [], T.tolist())
        uv = m.uv_layers.new(name="UVMap")
        assert len(m.polygons) == len(T)
        uv.data.foreach_set("uv", d["UV"][src].ravel())
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        mod = o.modifiers.new("less", "DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        q = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        p = np.empty(len(q.vertices) * 3)
        q.vertices.foreach_get("co", p)
        p = p.reshape(-1, 3)
        idx = np.empty(len(q.loops), int)
        q.loops.foreach_get("vertex_index", idx)
        t = np.empty(len(q.loops) * 2)
        q.uv_layers[0].data.foreach_get("uv", t)
        n = np.empty(len(q.vertices) * 3)
        q.vertices.foreach_get("normal", n)
        near = np.concatenate([((c[:, None] - P[None]) ** 2).sum(2).argmin(1) for c in np.array_split(p, len(p) // 200 + 1)])
        np.savez_compressed(os.path.join(OUT, f"{name}.lod{level}.npz"), P=p[idx], N=n.reshape(-1, 3)[idx], UV=np.clip(t.reshape(-1, 2), 0, 1), T=np.arange(len(idx)).reshape(-1, 3), W=W[near][idx])
        print("LOD", name, level, len(idx) // 3)
