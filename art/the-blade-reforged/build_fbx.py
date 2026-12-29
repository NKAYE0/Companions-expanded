"""Turns the finished sword and scabbard models into FBX files for the game's importer. Run: python build_fbx.py"""
import os
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
MODELS = ("ce_reforged_blade", "ce_reforged_scabbard")


def read_obj(path):
    """Reads each named part: points, picture positions, directions and triangles."""
    parts, name = {}, None
    for line in open(path):
        k, *v = line.split()
        if k == "o":
            name = v[0]
            parts[name] = {"v": [], "vt": [], "vn": [], "f": []}
        elif k in ("v", "vt", "vn"):
            parts[name][k].append([float(x) for x in v])
        elif k == "f":
            parts[name]["f"].append([int(x.split("/")[0]) for x in v])
    first = 1
    for p in parts.values():
        for k in ("v", "vt", "vn"):
            p[k] = np.array(p[k])
        p["f"] = np.array(p["f"]) - first
        first += len(p["v"])
    return parts


def numbers(a, digits=6):
    return ",".join(f"{x:.{digits}f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in np.asarray(a).ravel().tolist())


def array(name, a, pad="\t\t"):
    a = np.asarray(a)
    return f"{pad}{name}: *{a.size} {{\n{pad}\ta: {numbers(a)}\n{pad}}}\n"


def geometry(uid, p):
    # Points in the same place are shared, so the importer sees one joined surface.
    points, index = np.unique(np.round(p["v"], 6), axis=0, return_inverse=True)
    faces = index.ravel()[p["f"]].copy()
    faces[:, 2] = -faces[:, 2] - 1
    corner = p["f"].ravel()
    # Colours are only written for models that have them.
    colours = ""
    if "vc" in p:
        full = np.concatenate([p["vc"], np.ones((len(p["vc"]), 1))], 1)
        colours = ('\t\tLayerElementColor: 0 {\n\t\t\tVersion: 101\n\t\t\tName: "Col"\n\t\t\tMappingInformationType: "ByPolygonVertex"\n\t\t\tReferenceInformationType: "IndexToDirect"\n'
                   + array("Colors", full, "\t\t\t") + array("ColorIndex", corner, "\t\t\t") + "\t\t}\n")
    return (f'\tGeometry: {uid}, "Geometry::", "Mesh" {{\n' + array("Vertices", points) + array("PolygonVertexIndex", faces) + "\t\tGeometryVersion: 124\n"
            '\t\tLayerElementNormal: 0 {\n\t\t\tVersion: 101\n\t\t\tName: ""\n\t\t\tMappingInformationType: "ByPolygonVertex"\n\t\t\tReferenceInformationType: "Direct"\n'
            + array("Normals", p["vn"][corner], "\t\t\t") + "\t\t}\n"
            '\t\tLayerElementUV: 0 {\n\t\t\tVersion: 101\n\t\t\tName: "UVMap"\n\t\t\tMappingInformationType: "ByPolygonVertex"\n\t\t\tReferenceInformationType: "IndexToDirect"\n'
            + array("UV", p["vt"], "\t\t\t") + array("UVIndex", corner, "\t\t\t") + "\t\t}\n"
            + colours +
            '\t\tLayerElementMaterial: 0 {\n\t\t\tVersion: 101\n\t\t\tName: ""\n\t\t\tMappingInformationType: "AllSame"\n\t\t\tReferenceInformationType: "IndexToDirect"\n\t\t\tMaterials: *1 {\n\t\t\t\ta: 0\n\t\t\t}\n\t\t}\n'
            "\t\tLayer: 0 {\n\t\t\tVersion: 100\n" + "".join(f'\t\t\tLayerElement:  {{\n\t\t\t\tType: "{t}"\n\t\t\t\tTypedIndex: 0\n\t\t\t}}\n' for t in ("LayerElementNormal", "LayerElementMaterial", "LayerElementUV") + (("LayerElementColor",) if colours else ()))
            + "\t\t}\n\t}\n")


def write_fbx(path, parts, material):
    """One unit is one metre and Z points up, the same as the game."""
    n = len(parts)
    count = lambda kind, c: f'\tObjectType: "{kind}" {{\n\t\tCount: {c}\n\t}}\n'
    objects, links = "", ""
    for i, (name, p) in enumerate(parts.items()):
        mesh, model = 1000 + i, 2000 + i
        objects += geometry(mesh, p)
        objects += (f'\tModel: {model}, "Model::{name}", "Mesh" {{\n\t\tVersion: 232\n\t\tProperties70:  {{\n\t\t\tP: "Lcl Translation", "Lcl Translation", "", "A",0,0,0\n'
                    '\t\t\tP: "Lcl Rotation", "Lcl Rotation", "", "A",0,0,0\n\t\t\tP: "Lcl Scaling", "Lcl Scaling", "", "A",1,1,1\n\t\t}\n\t\tShading: T\n\t\tCulling: "CullingOff"\n\t}\n')
        links += f'\tC: "OO",{model},0\n\tC: "OO",{mesh},{model}\n\tC: "OO",3000,{model}\n'
    objects += (f'\tMaterial: 3000, "Material::{material}", "" {{\n\t\tVersion: 102\n\t\tShadingModel: "phong"\n\t\tMultiLayer: 0\n\t\tProperties70:  {{\n'
                '\t\t\tP: "DiffuseColor", "Color", "", "A",0.8,0.8,0.8\n\t\t}\n\t}\n')
    setting = lambda key, value, kind='"int", "Integer"': f'\t\tP: "{key}", {kind}, "",{value}\n'
    text = ("; FBX 7.4.0 project file\n; ----------------------------------------------------\n\n"
            'FBXHeaderExtension:  {\n\tFBXHeaderVersion: 1003\n\tFBXVersion: 7400\n\tCreator: "Companions Expanded"\n}\n'
            "GlobalSettings:  {\n\tVersion: 1000\n\tProperties70:  {\n"
            + setting("UpAxis", 2) + setting("UpAxisSign", 1) + setting("FrontAxis", 1) + setting("FrontAxisSign", -1) + setting("CoordAxis", 0) + setting("CoordAxisSign", 1)
            + setting("OriginalUpAxis", 2) + setting("OriginalUpAxisSign", 1) + setting("UnitScaleFactor", 100, '"double", "Number"') + setting("OriginalUnitScaleFactor", 100, '"double", "Number"')
            + "\t}\n}\n\n"
            'Documents:  {\n\tCount: 1\n\tDocument: 9000, "", "Scene" {\n\t\tRootNode: 0\n\t}\n}\n\nReferences:  {\n}\n\n'
            f"Definitions:  {{\n\tVersion: 100\n\tCount: {2 * n + 2}\n" + count("GlobalSettings", 1) + count("Geometry", n) + count("Model", n) + count("Material", 1) + "}\n\n"
            "Objects:  {\n" + objects + "}\n\nConnections:  {\n" + links + "}\n")
    with open(path, "w", newline="\n") as f:
        f.write(text)


def main():
    for model in MODELS:
        parts = read_obj(os.path.join(OUT, model + ".obj"))
        write_fbx(os.path.join(OUT, model + ".fbx"), parts, model)
        print(model + ".fbx", {k: len(p["f"]) for k, p in parts.items()})


if __name__ == "__main__":
    main()
