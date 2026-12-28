"""Turns the finished models into FBX files with the game's own skeleton. Run: python build_fbx.py [path to human_skeleton.fbx]"""
import glob
import importlib.util
import os
import struct
import sys
import zlib
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
SKELETON = r"C:\Program Files (x86)\Steam\steamapps\common\Mount & Blade II Bannerlord\modding_resources\skeletons\human_skeleton.fbx"


# ---------- reading the skeleton ----------

def read_binary(path):
    """Reads a binary FBX into (name, values, children) nodes."""
    d = open(path, "rb").read()
    simple = {"Y": "<h", "C": "<b", "I": "<i", "F": "<f", "D": "<d", "L": "<q"}

    def node(o):
        end, n, _, length = struct.unpack("<IIIB", d[o:o + 13])
        o += 13
        if end == 0:
            return None, o
        name, o, props, kids = d[o:o + length].decode(), o + length, [], []
        for _ in range(n):
            t = chr(d[o])
            o += 1
            if t in simple:
                size = struct.calcsize(simple[t])
                props.append(struct.unpack(simple[t], d[o:o + size])[0])
                o += size
            elif t in "fdlib":
                c, packed, size = struct.unpack("<III", d[o:o + 12])
                raw = d[o + 12:o + 12 + size]
                props.append(struct.unpack(f"<{c}" + {"l": "q"}.get(t, t), zlib.decompress(raw) if packed else raw))
                o += 12 + size
            else:
                size = struct.unpack("<I", d[o:o + 4])[0]
                raw = d[o + 4:o + 4 + size]
                props.append(raw.decode("latin1") if t == "S" else raw)
                o += 4 + size
        while o < end:
            k, o = node(o)
            if k is None:
                break
            kids.append(k)
        return (name, props, kids), end

    o, nodes = 27, {}
    while True:
        k, o = node(o)
        if k is None:
            return nodes
        nodes[k[0]] = k


def turn(degrees):
    x, y, z = np.radians(degrees)
    c, s = np.cos, np.sin
    X = np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]])
    Y = np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]])
    Z = np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]])
    return Z @ Y @ X


def read_skeleton(path):
    """Returns each bone in order: id, name, kind, parent, settings and its place in the world."""
    f = read_binary(path)
    models = [k for k in f["Objects"][2] if k[0] == "Model"]
    parent = {c[1][1]: c[1][2] for c in f["Connections"][2]}
    ids = {m[1][0] for m in models}
    bones = {}
    for m in models:
        props = next(k for k in m[2] if k[0] == "Properties70")[2]
        assert not any(p[1][0] in ("RotationPivot", "ScalingPivot", "PostRotation", "RotationOffset") and any(p[1][4:]) for p in props), "unexpected bone setting"
        v = {p[1][0]: p[1][4:] for p in props}
        M = np.eye(4)
        M[:3, :3] = turn(v.get("PreRotation", (0, 0, 0))) @ turn(v.get("Lcl Rotation", (0, 0, 0)))
        M[:3, :3] = M[:3, :3] * np.array(v.get("Lcl Scaling", (1, 1, 1)))
        M[:3, 3] = v.get("Lcl Translation", (0, 0, 0))
        bones[m[1][0]] = {"name": m[1][1].split("\0")[0], "kind": m[1][2], "props": props, "local": M, "parent": parent[m[1][0]] if parent.get(m[1][0]) in ids else 0}
    place = lambda i: (place(bones[i]["parent"]) if bones[i]["parent"] else np.eye(4)) @ bones[i]["local"]
    for i in bones:
        bones[i]["world"] = place(i)
    return bones


# ---------- writing ----------

def num(x):
    if isinstance(x, (float, np.floating)):
        return f"{x:.8f}".rstrip("0").rstrip(".") if abs(x) > 1e-9 else "0"
    return str(x)


def array(name, a, pad="\t\t"):
    a = np.asarray(a)
    return f"{pad}{name}: *{a.size} {{\n{pad}\ta: {','.join(num(x) for x in a.ravel().tolist())}\n{pad}}}\n"


def matrix(name, M, pad="\t\t"):
    return array(name, np.asarray(M, float).T, pad)


def geometry(uid, d):
    # Points in the same place are shared, so the importer sees one joined surface.
    P, first, back = np.unique(np.round(d["P"], 6), axis=0, return_index=True, return_inverse=True)
    corner = d["T"].ravel()
    faces = back.ravel()[d["T"]].copy()
    faces[:, 2] = -faces[:, 2] - 1
    uv = np.stack([d["UV"][:, 0], 1 - d["UV"][:, 1]], 1)
    layer = lambda kind, body: f'\t\t{kind}: 0 {{\n\t\t\tVersion: 101\n\t\t\tName: ""\n{body}\t\t}}\n'
    how = lambda a, b: f'\t\t\tMappingInformationType: "{a}"\n\t\t\tReferenceInformationType: "{b}"\n'
    text = (f'\tGeometry: {uid}, "Geometry::", "Mesh" {{\n' + array("Vertices", P) + array("PolygonVertexIndex", faces) + "\t\tGeometryVersion: 124\n"
            + layer("LayerElementNormal", how("ByPolygonVertex", "Direct") + array("Normals", d["N"][corner].astype(float), "\t\t\t"))
            + layer("LayerElementUV", how("ByPolygonVertex", "IndexToDirect") + array("UV", uv.astype(float), "\t\t\t") + array("UVIndex", corner, "\t\t\t"))
            + layer("LayerElementMaterial", how("AllSame", "IndexToDirect") + "\t\t\tMaterials: *1 {\n\t\t\t\ta: 0\n\t\t\t}\n")
            + "\t\tLayer: 0 {\n\t\t\tVersion: 100\n" + "".join(f'\t\t\tLayerElement:  {{\n\t\t\t\tType: "{t}"\n\t\t\t\tTypedIndex: 0\n\t\t\t}}\n' for t in ("LayerElementNormal", "LayerElementMaterial", "LayerElementUV"))
            + "\t\t}\n\t}\n")
    return text, d["W"][first]


def write(name, bones, models=None):
    """One file can hold several models that share a material."""
    files = [(m + (f".lod{k}" if k else ""), path) for m in models or [name] for k, path in enumerate([os.path.join(OUT, m + ".npz")] + sorted(glob.glob(os.path.join(OUT, m + ".lod*.npz"))))]
    order = {int(b["name"].rsplit("_", 1)[1]): i for i, b in bones.items() if b["name"].rsplit("_", 1)[1].isdigit()}
    assert sorted(order) == list(range(28)), sorted(order)
    new = {i: 5000 + k for k, i in enumerate(bones)}
    objects, links, count = "", "", {"Model": 0, "Geometry": 0, "NodeAttribute": 0, "Deformer": 0, "Material": 1, "Pose": 1}
    pose = ""

    for i, b in bones.items():
        kind = "Null" if b["kind"] == "Null" else "LimbNode"
        lines = "".join('\t\t\tP: ' + ", ".join(f'"{x}"' for x in p[1][:4]) + "," + ",".join(f'"{x}"' if isinstance(x, str) else num(x) for x in p[1][4:]) + "\n" for p in b["props"] if len(p[1]) > 4)
        objects += f'\tNodeAttribute: {new[i] + 1000}, "NodeAttribute::", "{kind}" {{\n' + ('\t\tProperties70:  {\n\t\t\tP: "Size", "double", "Number", "",1.66666666666667\n\t\t}\n\t\tTypeFlags: "Skeleton"\n' if kind == "LimbNode" else '\t\tTypeFlags: "Null"\n') + "\t}\n"
        objects += f'\tModel: {new[i]}, "Model::{b["name"]}", "{kind}" {{\n\t\tVersion: 232\n\t\tProperties70:  {{\n{lines}\t\t}}\n\t\tShading: Y\n\t\tCulling: "CullingOff"\n\t}}\n'
        links += f'\tC: "OO",{new[i]},{new.get(b["parent"], 0)}\n\tC: "OO",{new[i] + 1000},{new[i]}\n'
        pose += f"\t\tPoseNode:  {{\n\t\t\tNode: {new[i]}\n" + matrix("Matrix", b["world"], "\t\t\t") + "\t\t}\n"
        count["Model"] += 1
        count["NodeAttribute"] += 1

    for k, (label, path) in enumerate(files):
        mesh, model, skin = 1000 + k, 2000 + k, 10000 + 100 * k
        text, W = geometry(mesh, np.load(path))
        objects += text
        objects += (f'\tModel: {model}, "Model::{label}", "Mesh" {{\n\t\tVersion: 232\n\t\tProperties70:  {{\n\t\t\tP: "Lcl Translation", "Lcl Translation", "", "A",0,0,0\n'
                    '\t\t\tP: "Lcl Rotation", "Lcl Rotation", "", "A",0,0,0\n\t\t\tP: "Lcl Scaling", "Lcl Scaling", "", "A",1,1,1\n\t\t}\n\t\tShading: T\n\t\tCulling: "CullingOff"\n\t}\n')
        objects += f'\tDeformer: {skin}, "Deformer::", "Skin" {{\n\t\tVersion: 101\n\t\tLink_DeformAcuracy: 50\n\t}}\n'
        links += f'\tC: "OO",{model},0\n\tC: "OO",{mesh},{model}\n\tC: "OO",3000,{model}\n\tC: "OO",{skin},{mesh}\n'
        pose += f"\t\tPoseNode:  {{\n\t\t\tNode: {model}\n" + matrix("Matrix", np.eye(4), "\t\t\t") + "\t\t}\n"
        for b in range(28):
            use = np.flatnonzero(W[:, b] > 0)
            if not len(use):
                continue
            world = bones[order[b]]["world"]
            objects += (f'\tDeformer: {skin + 1 + b}, "SubDeformer::", "Cluster" {{\n\t\tVersion: 100\n\t\tUserData: "", ""\n' + array("Indexes", use) + array("Weights", W[use, b].astype(float))
                        + matrix("Transform", np.linalg.inv(world)) + matrix("TransformLink", world) + "\t}\n")
            links += f'\tC: "OO",{skin + 1 + b},{skin}\n\tC: "OO",{new[order[b]]},{skin + 1 + b}\n'
            count["Deformer"] += 1
        count["Deformer"] += 1
        count["Geometry"] += 1
        count["Model"] += 1
        print(f"{label}: {len(np.load(path)['T'])} triangles, {(W > 0).any(0).sum()} bones")

    objects += (f'\tMaterial: 3000, "Material::{name}", "" {{\n\t\tVersion: 102\n\t\tShadingModel: "phong"\n\t\tMultiLayer: 0\n\t\tProperties70:  {{\n'
                '\t\t\tP: "DiffuseColor", "Color", "", "A",0.8,0.8,0.8\n\t\t}\n\t}\n')
    objects += f'\tPose: 4000, "Pose::BindPose", "BindPose" {{\n\t\tType: "BindPose"\n\t\tVersion: 100\n\t\tNbPoseNodes: {len(bones) + len(files)}\n{pose}\t}}\n'
    setting = lambda key, value, kind='"int", "Integer"': f'\t\tP: "{key}", {kind}, "",{value}\n'
    text = ("; FBX 7.4.0 project file\n; ----------------------------------------------------\n\n"
            'FBXHeaderExtension:  {\n\tFBXHeaderVersion: 1003\n\tFBXVersion: 7400\n\tCreator: "Companions Expanded"\n}\n'
            "GlobalSettings:  {\n\tVersion: 1000\n\tProperties70:  {\n"
            + setting("UpAxis", 2) + setting("UpAxisSign", 1) + setting("FrontAxis", 1) + setting("FrontAxisSign", -1) + setting("CoordAxis", 0) + setting("CoordAxisSign", 1)
            + setting("OriginalUpAxis", 2) + setting("OriginalUpAxisSign", 1) + setting("UnitScaleFactor", 100, '"double", "Number"') + setting("OriginalUnitScaleFactor", 100, '"double", "Number"')
            + "\t}\n}\n\n"
            'Documents:  {\n\tCount: 1\n\tDocument: 9000, "", "Scene" {\n\t\tRootNode: 0\n\t}\n}\n\nReferences:  {\n}\n\n'
            f"Definitions:  {{\n\tVersion: 100\n\tCount: {sum(count.values()) + 1}\n" + "".join(f'\tObjectType: "{k}" {{\n\t\tCount: {c}\n\t}}\n' for k, c in [("GlobalSettings", 1), *count.items()]) + "}\n\n"
            "Objects:  {\n" + objects + "}\n\nConnections:  {\n" + links + "}\n")
    with open(os.path.join(OUT, name + ".fbx"), "w", newline="\n") as f:
        f.write(text)


def write_weapon(name, models):
    """Weapons have no bones, so they use the sword's FBX writer."""
    spec = importlib.util.spec_from_file_location("sword_fbx", os.path.join(OUT, "..", "..", "the-blade-reforged", "build_fbx.py"))
    sword = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sword)
    parts = {}
    for model in models:
        for k, path in enumerate([os.path.join(OUT, model + ".npz")] + sorted(glob.glob(os.path.join(OUT, model + ".lod*.npz")))):
            d = np.load(path)
            uv = np.stack([d["UV"][:, 0], 1 - d["UV"][:, 1]], 1)
            parts[model + (f".lod{k}" if k else "")] = {"v": d["P"].astype(float), "vt": uv.astype(float), "vn": d["N"].astype(float), "f": d["T"]}
    sword.write_fbx(os.path.join(OUT, name + ".fbx"), parts, name)
    print(name, {k: len(p["f"]) for k, p in parts.items()})


def main():
    bones = read_skeleton(sys.argv[1] if len(sys.argv) > 1 else SKELETON)
    for name in ("ce_anne_hat", "ce_anne_coat", "ce_jack_hat"):
        write(name, bones)
    write_weapon("ce_anne_knife", ("ce_anne_knife", "ce_anne_knife_sheathed", "ce_anne_knife_sheath"))


if __name__ == "__main__":
    main()
