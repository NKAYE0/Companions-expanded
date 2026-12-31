"""Turns the finished outfits into FBX files with the game's own skeleton. Run: python build_fbx.py [outfit ...]"""
import importlib.util
import os
import shutil
import sys
import tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("coat_fbx", os.path.join(HERE, "..", "anne-outfit", "build_fbx.py"))
fbx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fbx)

OUTFITS = ("gomli", "heahmund", "serenno", "swordsman", "kenway", "trunks", "seeress")
CAPES = {"ce_gomli_cape": "cape", "ce_serenno_cloak": "cloak"}
EVEN = {"ce_serenno_cloak": 29}  # capes whose moving sheet gets this many evenly spread columns
REACH = .45  # how far, in metres, the loosest part of a cape may swing

plain = fbx.geometry


def geometry(uid, d):
    """Adds the movement amount to a cape as vertex colour alpha."""
    text, W = plain(uid, d)
    if "C" in d:
        a = np.clip(d["C"][d["T"].ravel()] * REACH, 0, 1).astype(float)
        colour = np.stack([np.ones_like(a)] * 3 + [a], 1)
        layer = ('\t\tLayerElementColor: 0 {\n\t\t\tVersion: 101\n\t\t\tName: "colour"\n\t\t\tMappingInformationType: "ByPolygonVertex"\n\t\t\tReferenceInformationType: "IndexToDirect"\n'
                 + fbx.array("Colors", colour, "\t\t\t") + fbx.array("ColorIndex", np.arange(len(a)), "\t\t\t") + "\t\t}\n")
        text = text.replace("\t\tLayer: 0 {\n\t\t\tVersion: 100\n", layer + '\t\tLayer: 0 {\n\t\t\tVersion: 100\n\t\t\tLayerElement:  {\n\t\t\t\tType: "LayerElementColor"\n\t\t\t\tTypedIndex: 0\n\t\t\t}\n')
    return text, W


fbx.geometry = geometry


def four_bones(W):
    """The game reads at most four bones a point."""
    W = np.array(W, float)
    np.put_along_axis(W, np.argsort(W, 1)[:, :-4], 0, 1)
    W[W < .004] = 0
    return W / W.sum(1, keepdims=True)


def simple_cape(d, item, field):
    """A light single sheet of the cape for the game to simulate."""
    G = d[f"field|{field}|P"].astype(float)
    if item in EVEN:
        # The points are spread evenly along every row and slightly smoothed, because thin slivers crash the kit.
        for _ in range(2):
            G[:, 1:-1] = (G[:, :-2] + 2 * G[:, 1:-1] + G[:, 2:]) / 4
        step = np.concatenate([np.zeros((len(G), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1)
        G = np.stack([np.stack([np.interp(np.linspace(0, s[-1], EVEN[item]), s, g[:, k]) for k in range(3)], 1) for g, s in zip(G, step)])
    else:
        G = G[np.unique(np.r_[0:len(G) - 1:2, len(G) - 1])]
    r, c = G.shape[:2]
    P = G.reshape(-1, 3)
    i = (np.arange(r - 1)[:, None] * c + np.arange(c - 1)).ravel()
    T = np.concatenate([np.stack([i, i + 1, i + c], 1), np.stack([i + 1, i + c + 1, i + c], 1)])
    face = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    middle = P[T].mean(1)
    if (face[:, 1] * (middle[:, 1] - .02)).sum() < 0:
        T, face = T[:, ::-1], -face
    N = np.zeros_like(P)
    np.add.at(N, T.ravel(), np.repeat(face, 3, 0))
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    Q, W, C = d[item + "|P"], d[item + "|W"], d[item + "|C"]
    D = np.linalg.norm(P[:, None] - Q[None], axis=2)
    near = np.argsort(D, 1)[:, :4]
    k = 1 / (np.take_along_axis(D, near, 1) + 1e-4)
    k /= k.sum(1, keepdims=True)
    UV = np.stack(np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r)), -1).reshape(-1, 2)
    return {"P": P, "N": N, "UV": UV, "T": T, "W": (W[near] * k[..., None]).sum(1), "C": (C[near] * k).sum(1)}


def main():
    bones = fbx.read_skeleton(fbx.SKELETON)
    with tempfile.TemporaryDirectory() as work:
        fbx.OUT = work
        for outfit in sys.argv[1:] or OUTFITS:
            d = np.load(os.path.join(HERE, "local", outfit + ".shape.npz"))
            names = []
            for item in map(str, d["items"]):
                for lod in ("", ".lod1", ".lod2", ".lod3"):
                    part = {k: d[f"{item}{lod}|{k}"] for k in ("P", "N", "UV", "T", "W")}
                    part["W"] = four_bones(part["W"])
                    if item in CAPES:
                        part["C"] = d[f"{item}{lod}|C"]
                    np.savez(os.path.join(work, item + lod + ".npz"), **part)
                names.append(item)
                if item in CAPES:
                    sheet = simple_cape(d, item, CAPES[item])
                    sheet["W"] = four_bones(sheet["W"])
                    np.savez(os.path.join(work, item + "_sim.npz"), **sheet)
                    names.append(item + "_sim")
            name = f"ce_{outfit}_outfit"
            fbx.write(name, bones, names)
            shutil.move(os.path.join(work, name + ".fbx"), os.path.join(HERE, "output", name + ".fbx"))


if __name__ == "__main__":
    main()
