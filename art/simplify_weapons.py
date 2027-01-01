"""Makes lighter copies of each weapon part for when it is far away. Run: blender -b --python simplify_weapons.py -- folder-names"""
import importlib.util
import json
import os
import sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WEAPONS = {"ananyzapata": "ce_ananyzapata", "valyrian-arakh": "ce_valyrian_arakh", "dragon-slayer": "ce_dragon_slayer", "gomli-axe": "ce_gomli_axe",
           "afrars-tachi": "ce_afrar_tachi", "jojis-katana": "ce_joji_katana", "old-katana": "ce_old_katana", "serennos-blade": "ce_serenno_blade", "ashen-axe": "ce_ashen_axe",
           "guardian-shield": "ce_guardian_shield", "ragnar-axe": "ce_ragnar_axe", "daryl-crossbow": "ce_daryl_crossbow", "chaos-blades": "ce_chaos", "starred-orbs": "ce_star_orb", "red-death": "ce_red_death",
           "trunks-sword": "ce_trunks_sword", "sword-of-kings": "ce_sword_of_kings", "moon-tide": "ce_moon_tide", "trident": "ce_trident", "mjolnir": "ce_mjolnir",
           "sultans-wrath": "ce_sultans_wrath"}
RATIOS = (.45, .18, .06)

spec = importlib.util.spec_from_file_location("sword_fbx", os.path.join(HERE, "the-blade-reforged", "build_fbx.py"))
sword = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sword)


def lighten(name, v, vt, faces, ratio):
    """Returns a lighter copy of one model, shaded from its own surface with corners kept crisp."""
    # Points that only differ in texture position are joined first, so the surface does not tear.
    P, back = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    T = back.ravel()[faces]
    good = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    T, src = T[good], faces[good]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = bpy.data.meshes.new(name)
    m.from_pydata(P.tolist(), [], T.tolist())
    uv = m.uv_layers.new(name="UVMap")
    assert len(m.polygons) == len(T)
    uv.data.foreach_set("uv", vt[src].ravel())
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    mod = o.modifiers.new("less", "DECIMATE")
    mod.ratio = max(ratio, min(1, 90 / len(T)))
    mod.use_collapse_triangulate = True
    q = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    p, idx = np.empty(len(q.vertices) * 3), np.empty(len(q.loops), int)
    q.vertices.foreach_get("co", p)
    q.loops.foreach_get("vertex_index", idx)
    t = np.empty(len(q.loops) * 2)
    q.uv_layers[0].data.foreach_get("uv", t)
    p, f = p.reshape(-1, 3)[idx], np.arange(len(idx)).reshape(-1, 3)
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
    return {"v": p[corners], "vt": np.clip(t.reshape(-1, 2)[corners], 0, 1), "vn": n, "f": np.arange(len(corners)).reshape(-1, 3)}


def colour(parts, stem):
    """Gives each part the colours saved with the full model. Lighter copies take them from the nearest spot of the same painted area."""
    with open(stem + ".json") as f:
        saved = {os.path.basename(stem) + "_" + q["name"]: np.array(q["c"]).reshape(-1, 3) for q in json.load(f) if "c" in q}
    for name, p in parts.items():
        first = name.split(".")[0]
        if first not in saved:
            continue
        if name == first:
            assert len(saved[first]) == len(p["v"])
            p["vc"] = saved[first]
            continue
        full = np.concatenate([parts[first]["v"], parts[first]["vt"]], 1)
        mine = np.concatenate([p["v"], p["vt"]], 1)
        p["vc"] = np.array([saved[first][((full - q) ** 2).sum(1).argmin()] for q in mine])


def main():
    chosen = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else list(WEAPONS)
    for folder in chosen:
        weapon = WEAPONS[folder]
        out = os.path.join(HERE, folder, "output")
        everything = {}
        for name, d in sword.read_obj(os.path.join(out, weapon + ".obj")).items():
            everything[name] = d
            for level, ratio in enumerate(RATIOS, 1):
                everything[f"{name}.lod{level}"] = lighten(name, d["v"], d["vt"], d["f"], ratio)
        colour(everything, os.path.join(out, weapon))
        sword.write_fbx(os.path.join(out, weapon + ".fbx"), everything, weapon)
        print("FBX", weapon, {k.replace(weapon + "_", ""): len(v["f"]) for k, v in everything.items()})


if __name__ == "__main__":
    main()
