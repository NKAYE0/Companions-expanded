"""Makes the helmet's lighter far-away copies and its FBX. Run: blender -b --python build_fbx.py"""
import importlib.util
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "ce_gomli_helm"


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", *path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


simplify, clothes = load("simplify_weapons", "simplify_weapons.py"), load("clothes_fbx", "anne-outfit", "build_fbx.py")
clothes.OUT = os.path.join(HERE, "output")
d = np.load(os.path.join(clothes.OUT, NAME + ".npz"))
head = int(d["W"][0].argmax())
for level, ratio in enumerate((.45, .18, .07), 1):
    m = simplify.lighten(NAME, d["P"], d["UV"], d["T"], ratio)
    W = np.zeros((len(m["v"]), 28))
    W[:, head] = 1
    np.savez_compressed(os.path.join(clothes.OUT, f"{NAME}.lod{level}.npz"), P=m["v"], N=m["vn"], UV=m["vt"], T=m["f"], W=W)
    print("LOD", level, len(m["f"]))
clothes.write(NAME, clothes.read_skeleton(clothes.SKELETON))
